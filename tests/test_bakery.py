import io
import json
from pathlib import Path
import unittest
from unittest.mock import AsyncMock, patch
from uuid import uuid4
import zipfile

import httpx
from fastapi import HTTPException
import test_api as support
from app import bakery, main

URL = 'https://baeckerei-moss.de/produkt/dinkel-kaiser/'
HTML = (Path(__file__).parent / 'fixtures/moss-dinkel.html').read_text()


class BakeryTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = support.ApiTests.asyncSetUp
    asyncTearDown = support.ApiTests.asyncTearDown
    payload = support.ApiTests.payload

    async def enable(self, enabled=True):
        value = (await self.client.get('/settings')).json()
        result = await self.client.put('/settings', json={**value, 'bakery_enabled': enabled})
        self.assertEqual(result.status_code, 200, result.text)

    def food(self):
        return {**bakery.parse(HTML, URL), 'id': str(uuid4()), 'version': 0}

    async def test_real_moss_markup_units_fibre_components_and_unknowns(self):
        result = bakery.parse(HTML, URL)
        self.assertEqual(result['name_de'], 'Dinkel Kaiser')
        values = result['nutrients']
        self.assertEqual(values['dietaryEnergyConsumed'], {'value': 234, 'unit': 'kcal'})
        self.assertEqual(values['dietarySodium'], {'value': 680, 'unit': 'mg'})
        self.assertEqual(values['dietaryFiber']['value'], 2.4)
        self.assertEqual(values['dietaryCarbohydrates']['value'], 45.2)
        self.assertNotIn('dietaryVitaminC', values)
        self.assertIn('DINKELMEHL', result['notes'])
        extended = HTML.replace('Ballaststoffe 2,4 g', 'Ballaststoffe 2,4 g, Lösliche Ballaststoffe 0,1 g, Unlösliche Ballaststoffe 0,3 g')
        self.assertEqual(bakery.parse(extended, URL)['nutrients']['dietaryFiber']['value'], 2.4)
        bounded = bakery.parse(HTML.replace('234 kcal', '< 234 kcal').replace('Fett 1,5 g', 'Fett < 1,5 g'), URL)
        self.assertNotIn('dietaryEnergyConsumed', bounded['nutrients'])
        self.assertNotIn('dietaryFatTotal', bounded['nutrients'])
        for invalid in [HTML.replace('pro 100g', 'pro Portion'), HTML.replace('pro 100g', 'pro 100ml')]:
            with self.assertRaises(HTTPException):
                bakery.parse(invalid, URL)

    async def test_disabled_no_remote_requests_and_read_only_preview(self):
        self.assertFalse((await self.client.get('/settings')).json()['bakery_enabled'])
        with patch.object(bakery, 'fetch', AsyncMock(return_value=HTML)) as fetch:
            self.assertEqual((await self.client.post('/bakeries/import', json={'url': URL})).status_code, 409)
            self.assertEqual((await self.client.get('/bakeries/moss/catalogue')).status_code, 409)
            fetch.assert_not_awaited()
            await self.enable()
            response = await self.client.post('/bakeries/import', json={'url': URL})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual((await self.client.get('/manual-ingredients')).json(), [])
            self.assertEqual((await self.client.get('/entries')).json(), [])
            for url in ['http://127.0.0.1/product', 'https://baeckerei-moss.de.evil.test/produkt/brot/', 'https://baeckerei-moss.de:8443/produkt/brot/', 'https://user@baeckerei-moss.de/produkt/brot/', 'https://baeckerei-moss.de/wp/wp-admin/']:
                self.assertEqual((await self.client.post('/bakeries/import', json={'url': url})).status_code, 422)
        self.assertEqual((await self.client.post('/bakeries/import', json={'url': URL}, headers={'Authorization': 'bad'})).status_code, 401)

    async def test_catalogue_cache_dedup_and_partial_failure(self):
        bakery.cache = None
        data = [{'name': 'Dinkel &amp; Kaiser', 'permalink': URL, 'attributes': [
            {'name': 'Nährwerte', 'terms': [{'name': 'Fett 1,5 g, Salz 1,7 g'}]},
            {'name': 'Brennwert kcal', 'terms': [{'name': '234'}]}]}]
        with patch.object(bakery, 'fetch', AsyncMock(return_value=json.dumps(data))) as fetch:
            result = await bakery.catalogue()
            self.assertEqual(len(result['products']), 1)
            self.assertEqual(result['products'][0]['name'], 'Dinkel & Kaiser')
            self.assertEqual(result['products'][0]['nutrients']['dietarySodium']['value'], 680)
            await bakery.catalogue()
            self.assertEqual(fetch.await_count, 2)
        bakery.cache = None
        with patch.object(bakery, 'fetch', AsyncMock(side_effect=[json.dumps(data), '{}'])):
            result = await bakery.catalogue()
            self.assertEqual(len(result['products']), 1)
            self.assertTrue(result['warnings'])
        bakery.cache = None

    async def test_meal_recipe_search_snapshots_and_backup_roundtrip(self):
        await self.enable()
        food = self.food()
        created = await self.client.post('/manual-ingredients', json=food)
        self.assertEqual(created.status_code, 201, created.text)
        duplicate = await self.client.post('/manual-ingredients', json={**food, 'id': str(uuid4())})
        self.assertEqual(duplicate.status_code, 409)
        meal = self.payload(type='manual', drink=None, manual_id=food['id'], quantity={'value': 60, 'unit': 'g'})
        logged = (await self.client.post('/entries', json=meal)).json()
        self.assertAlmostEqual(logged['nutrients']['dietaryEnergyConsumed']['value'], 140.4)
        self.assertEqual(logged['source']['provider'], 'Bakery')
        search = (await self.client.get('/search?q=moss&remote=false')).json()['results']
        self.assertEqual(search[0]['source'], 'manual')
        self.assertEqual(search[0]['category'], 'bakery')
        self.assertEqual(search[0]['brand'], bakery.NAME)
        self.assertEqual((await self.client.post('/search/selections', json={'id': str(uuid4()), 'query': 'moss', 'lang': 'de', 'token': search[0]['selection_token']})).status_code, 200)
        recipe = {'id': str(uuid4()), 'name': 'Bread meal', 'servings': 2}
        await self.client.post('/recipes', json=recipe)
        await self.client.post('/entries', json={**meal, 'id': str(uuid4()), 'recipe_id': recipe['id']})
        serving = (await self.client.post('/recipes/'+recipe['id']+'/intake', json={'id': str(uuid4()), 'timestamp': meal['timestamp'], 'unit': 'portion', 'amount': 1})).json()
        self.assertAlmostEqual(serving['nutrients']['dietaryEnergyConsumed']['value'], 70.2)
        changed = {**food, 'nutrients': {**food['nutrients'], 'dietaryEnergyConsumed': {'value': 200, 'unit': 'kcal'}}}
        self.assertEqual((await self.client.put('/manual-ingredients/'+food['id'], json=changed)).status_code, 200)
        self.assertAlmostEqual((await self.client.get('/entries/'+meal['id'])).json()['nutrients']['dietaryEnergyConsumed']['value'], 140.4)
        changed['version'] = 1
        changed['amend_existing'] = True
        self.assertEqual((await self.client.put('/manual-ingredients/'+food['id'], json=changed)).status_code, 200)
        self.assertEqual((await self.client.get('/entries/'+meal['id'])).json()['nutrients']['dietaryEnergyConsumed']['value'], 120)
        await self.enable(False)
        self.assertTrue((await self.client.get('/search?q=moss&remote=false')).json()['results'])
        archive = (await self.client.get('/backups/export')).content
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            doc = json.loads(zipped.read('backup.json'))
        self.assertEqual(len(doc['tables']['manual_ingredients']), 1)
        self.assertFalse(json.loads(doc['tables']['preferences'][0]['payload'])['bakery_enabled'])
        restore = await self.client.post('/backups/restore', content=archive, headers={'X-Friss-Restore': 'replace'})
        self.assertEqual(restore.status_code, 200, restore.text)
        self.assertEqual((await self.client.get('/manual-ingredients')).json()[0]['source']['bakery_name'], bakery.NAME)

    async def test_other_bakery_manual_source_and_unit_validation(self):
        food = self.food()
        food['source'].update(bakery_name='Another bakery', url='https://example.org/bread')
        self.assertEqual((await self.client.post('/manual-ingredients', json=food)).status_code, 201)
        for change in [{'basis_unit': 'ml'}, {'source': {**food['source'], 'url': 'javascript:alert(1)'}}, {'source': {**food['source'], 'bakery_name': ''}}]:
            self.assertEqual((await self.client.post('/manual-ingredients', json={**food, 'id': str(uuid4()), **change})).status_code, 422)

    async def test_remote_redirect_revalidated_and_size_limit(self):
        transport = httpx.MockTransport(lambda request: httpx.Response(302, headers={'location': 'http://127.0.0.1/secret'}))
        original = httpx.AsyncClient
        with patch.object(bakery.httpx, 'AsyncClient', lambda **kwargs: original(transport=transport, **kwargs)):
            with self.assertRaises(HTTPException):
                await bakery.fetch(URL, product=True)
        transport = httpx.MockTransport(lambda request: httpx.Response(200, content=b'x'*20, headers={'content-type': 'text/html'}))
        with patch.object(bakery.httpx, 'AsyncClient', lambda **kwargs: original(transport=transport, **kwargs)), patch.object(bakery, 'MAX_BYTES', 10):
            with self.assertRaises(HTTPException):
                await bakery.fetch(URL, product=True)
