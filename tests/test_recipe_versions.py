import io
import hashlib
import json
import unittest
from uuid import uuid4
import zipfile

import test_api as support
from app import main, recipe_versions, health_days


class RecipeVersionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = support.ApiTests.asyncSetUp
    asyncTearDown = support.ApiTests.asyncTearDown
    payload = support.ApiTests.payload

    async def recipe(self):
        food = {'id': str(uuid4()), 'version': 0, 'name_de': 'Flour', 'nutrients': {'dietaryEnergyConsumed': {'value': 200, 'unit': 'kcal'}}}
        await self.client.post('/manual-ingredients', json=food)
        definition = {'id': str(uuid4()), 'name': 'My recipe', 'servings': 2, 'finished_weight_g': 200}
        self.assertEqual((await self.client.post('/recipes', json=definition)).status_code, 201)
        ingredient = self.payload(type='manual', drink=None, manual_id=food['id'], recipe_id=definition['id'], quantity={'value': 100, 'unit': 'g'})
        self.assertEqual((await self.client.post('/entries', json=ingredient)).status_code, 201)
        return definition, ingredient, food

    async def log(self, recipe, **extra):
        body = {'id': str(uuid4()), 'timestamp': '2026-10-04T12:00:00+02:00', 'unit': 'portion', 'amount': 1, **extra}
        response = await self.client.post('/recipes/'+recipe['id']+'/intake', json=body)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json(), body

    async def history(self, recipe):
        return (await self.client.get('/recipes/'+recipe['id']+'/versions')).json()

    async def snapshot(self, recipe, version):
        return (await self.client.get('/recipes/'+recipe['id']+'/versions/'+str(version))).json()

    async def test_freeze_once_new_draft_noop_retry_and_older_version(self):
        recipe, ingredient, food = await self.recipe()
        self.assertEqual((await self.history(recipe))['current'], {'version': 1, 'frozen': False})
        first, request = await self.log(recipe)
        frozen = await self.snapshot(recipe, 1)
        self.assertEqual(first['recipe_version'], 1)
        self.assertEqual(first['nutrients']['dietaryEnergyConsumed']['value'], 100)
        await self.log(recipe)
        self.assertEqual(len((await self.history(recipe))['versions']), 1)
        await self.client.put('/recipes/'+recipe['id'], json=recipe)
        self.assertEqual((await self.history(recipe))['current'], {'version': 1, 'frozen': True})
        changed = {**recipe, 'servings': 4, 'notes': 'Changed after first meal'}
        await self.client.put('/recipes/'+recipe['id'], json=changed)
        self.assertEqual((await self.history(recipe))['current'], {'version': 2, 'frozen': False})
        changed['notes'] = 'More draft edits'
        await self.client.put('/recipes/'+recipe['id'], json=changed)
        self.assertEqual((await self.history(recipe))['current']['version'], 2)
        self.assertEqual(await self.snapshot(recipe, 1), frozen)
        second, _ = await self.log(recipe)
        self.assertEqual((second['recipe_version'], second['nutrients']['dietaryEnergyConsumed']['value']), (2, 50))
        old, _ = await self.log(recipe, version=1, unit='g', amount=100)
        self.assertEqual((old['recipe_version'], old['nutrients']['dietaryEnergyConsumed']['value']), (1, 100))
        retried = await self.client.post('/recipes/'+recipe['id']+'/intake', json=request)
        self.assertEqual(retried.json(), first)
        self.assertEqual((await self.client.get('/entries/'+first['id'])).json()['recipe_version'], 1)
        self.assertEqual((await self.client.post('/recipes/'+recipe['id']+'/intake', json={**request, 'id': str(uuid4()), 'version': 999})).status_code, 404)
        # Reverting content creates a new version, rather than silently moving back.
        await self.client.put('/recipes/'+recipe['id'], json=recipe)
        third, _ = await self.log(recipe)
        self.assertEqual(third['recipe_version'], 3)
        self.assertEqual(len((await self.history(recipe))['versions']), 3)
        self.assertEqual(await self.snapshot(recipe, 1), frozen)

    async def test_ingredient_edits_deletes_frozen_logging_and_copy(self):
        recipe, ingredient, _ = await self.recipe()
        first, _ = await self.log(recipe)
        frozen = await self.snapshot(recipe, 1)
        edited = await self.client.patch('/entries/'+ingredient['id']+'/amount', json={'quantity': {'value': 200, 'unit': 'g'}, 'revision': 1})
        self.assertEqual(edited.status_code, 200)
        self.assertEqual((await self.history(recipe))['current'], {'version': 2, 'frozen': False})
        await self.client.delete('/entries/'+ingredient['id'])
        old, _ = await self.log(recipe, version=1)
        self.assertEqual(old['nutrients'], first['nutrients'])
        self.assertEqual(await self.snapshot(recipe, 1), frozen)
        copy = await self.client.post('/entries/'+first['id']+'/copy', json={'id': str(uuid4()), 'timestamp': '2026-10-05T12:00:00Z'})
        self.assertEqual(copy.status_code, 201)
        self.assertEqual(copy.json()['recipe_version'], 1)
        self.assertEqual(copy.json()['recipe_snapshot'], frozen)
        self.assertEqual((await self.client.put('/recipes/'+recipe['id']+'/versions/1', json=frozen)).status_code, 405)
        self.assertEqual((await self.client.get('/recipes/'+recipe['id']+'/versions', headers={'Authorization': 'bad'})).status_code, 401)

    async def test_explicit_corrections_keep_old_archives_and_reassign_meals(self):
        recipe, _, food = await self.recipe()
        first, _ = await self.log(recipe)
        frozen = await self.snapshot(recipe, 1)
        changed = {**recipe, 'servings': 4, 'amend_existing': True}
        response = await self.client.put('/recipes/'+recipe['id'], json=changed)
        self.assertEqual(response.status_code, 200, response.text)
        amended = (await self.client.get('/entries/'+first['id'])).json()
        self.assertEqual((amended['recipe_version'], amended['nutrients']['dietaryEnergyConsumed']['value']), (2, 50))
        self.assertEqual(await self.snapshot(recipe, 1), frozen)
        corrected = await self.client.put('/manual-ingredients/'+food['id'], json={**food, 'amend_existing': True, 'nutrients': {'dietaryEnergyConsumed': {'value': 300, 'unit': 'kcal'}}})
        self.assertEqual(corrected.status_code, 200, corrected.text)
        amended = (await self.client.get('/entries/'+first['id'])).json()
        self.assertEqual(amended['recipe_version'], 3)
        self.assertEqual(amended['recipe_snapshot']['recipe_version'], 3)
        self.assertEqual(await self.snapshot(recipe, 1), frozen)
        new, _ = await self.log(recipe)
        self.assertEqual(new['recipe_version'], 3)
        self.assertEqual(len((await self.history(recipe))['versions']), 3)

    async def test_nested_snapshots_freeze_only_when_consumed_and_remain_independent(self):
        child, child_ingredient, _ = await self.recipe()
        parent = {'id': str(uuid4()), 'name': 'Parent', 'servings': 1}
        await self.client.post('/recipes', json=parent)
        component = {'id': str(uuid4()), 'timestamp': '2026-10-04T12:00:00Z', 'recipe_id': child['id'], 'amount': 1, 'unit': 'portion'}
        response = await self.client.post('/recipes/'+parent['id']+'/ingredients/recipe', json=component)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertFalse((await self.history(child))['versions'])
        first, _ = await self.log(parent)
        self.assertEqual(first['recipe_snapshot']['ingredients'][0]['recipe_version'], 1)
        self.assertEqual(len((await self.history(child))['versions']), 1)
        await self.client.patch('/entries/'+child_ingredient['id']+'/amount', json={'quantity': {'value': 200, 'unit': 'g'}, 'revision': 1})
        child_second, _ = await self.log(child)
        self.assertEqual(child_second['recipe_version'], 2)
        again, _ = await self.log(parent)
        self.assertEqual(again['recipe_version'], 1)
        self.assertEqual(again['nutrients'], first['nutrients'])
        self.assertEqual(again['recipe_snapshot']['ingredients'][0]['recipe_version'], 1)

    async def test_late_plan_archives_its_saved_definition_and_duplicate_starts_fresh(self):
        recipe, _, _ = await self.recipe()
        plan = await self.client.put('/planning/meals/'+str(uuid4()), json={'day': '2026-10-05', 'recipe_id': recipe['id'], 'amount': 1, 'unit': 'portion'})
        self.assertEqual(plan.status_code, 200, plan.text)
        await self.client.put('/recipes/'+recipe['id'], json={**recipe, 'servings': 4})
        current, _ = await self.log(recipe)
        self.assertEqual(current['recipe_version'], 1)
        eaten = await self.client.post('/planning/meals/'+plan.json()['id']+'/eat', json={'timestamp': '2026-10-05T12:00:00Z'})
        self.assertEqual(eaten.status_code, 200, eaten.text)
        historical = (await self.client.get('/entries/'+eaten.json()['entry_id'])).json()
        self.assertEqual((historical['recipe_version'], historical['nutrients']['dietaryEnergyConsumed']['value']), (2, 100))
        self.assertEqual((await self.history(recipe))['current'], {'version': 1, 'frozen': True})
        duplicate = await self.client.post('/recipes/'+recipe['id']+'/duplicate', json={'id': str(uuid4()), 'name': 'Copy'})
        self.assertEqual(duplicate.status_code, 201)
        self.assertEqual(duplicate.json()['version_info'], {'version': 1, 'frozen': False})

    async def test_migration_backup_and_restart_preserve_values_and_archives(self):
        recipe, _, _ = await self.recipe()
        first, _ = await self.log(recipe)
        await self.client.put('/recipes/'+recipe['id'], json={**recipe, 'servings': 4})
        second, _ = await self.log(recipe)
        archive = (await self.client.get('/backups/export')).content
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            document = json.loads(zipped.read('backup.json'))
        self.assertEqual(len(document['tables']['recipe_versions']), 2)
        self.assertEqual((await self.client.post('/backups/restore', content=archive, headers={'X-Friss-Restore': 'replace'})).status_code, 200)
        self.assertEqual(len((await self.history(recipe))['versions']), 2)
        # Recover old installations using only snapshots that really exist.
        def strip(value):
            if isinstance(value, dict):
                return {k: strip(v) for k, v in value.items() if k not in ('recipe_version', 'version_info')}
            if isinstance(value, list):
                return [strip(v) for v in value]
            return value
        with main.db() as c:
            c.execute('DELETE FROM recipe_versions')
            for table in ('recipes', 'entries'):
                for row in c.execute('SELECT id,payload FROM '+table).fetchall():
                    c.execute('UPDATE '+table+' SET payload=? WHERE id=?', (json.dumps(strip(json.loads(row['payload']))), row['id']))
            recipe_versions.migrate(c)
        for expected in [first, second]:
            actual = (await self.client.get('/entries/'+expected['id'])).json()
            self.assertEqual(actual['nutrients'], expected['nutrients'])
            self.assertEqual(actual['timestamp'], expected['timestamp'])
            self.assertEqual(actual['revision'], expected['revision'])
            self.assertEqual(actual['recipe_version'], expected['recipe_version'])
            self.assertEqual(strip(actual),strip(expected))
            old=strip(expected)
            old_hash=hashlib.sha256(json.dumps([{k:v for k,v in old.items() if k not in ('health_status','export_token')}],sort_keys=True).encode()).hexdigest()
            self.assertEqual(health_days.fingerprint([actual]),old_hash)
        before = await self.snapshot(recipe, 1)
        with main.db() as c:recipe_versions.migrate(c)
        self.assertEqual(await self.snapshot(recipe, 1), before)

    async def test_old_zip_without_version_table_recovers_real_snapshots(self):
        recipe, _, _ = await self.recipe()
        entry, _ = await self.log(recipe)
        raw=(await self.client.get('/backups/export')).content
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            members={name:archive.read(name) for name in archive.namelist()}
        document=json.loads(members['backup.json']);document['tables'].pop('recipe_versions')
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as archive:
            for name,data in members.items():
                archive.writestr(name,json.dumps(document) if name=='backup.json' else data)
        response=await self.client.post('/backups/restore',content=out.getvalue(),headers={'X-Friss-Restore':'replace'})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(len((await self.history(recipe))['versions']),1)
        self.assertEqual((await self.client.get('/entries/'+entry['id'])).json()['nutrients'],entry['nutrients'])
