import sqlite3
import unittest
from uuid import uuid4
from app import main
import test_recipes as recipes_support
import test_api as support


class RecipeDeletionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = support.ApiTests.asyncSetUp
    asyncTearDown = support.ApiTests.asyncTearDown
    setup_recipe = recipes_support.RecipeTests.setup_recipe

    async def test_delete_food_and_drink_keeps_meals_versions_nested_uses_and_plans(self):
        for category in ('food', 'drink'):
            with self.subTest(category=category):
                recipe, ingredient = await self.setup_recipe()
                await self.client.patch('/recipes/'+recipe['id']+'/category', json={'category': category})
                parent, _ = await self.setup_recipe()
                nested = {'id': str(uuid4()), 'timestamp': ingredient['timestamp'], 'unit': 'portion', 'amount': 1, 'recipe_id': recipe['id']}
                result = await self.client.post('/recipes/'+parent['id']+'/ingredients/recipe', json=nested)
                self.assertEqual(result.status_code, 201, result.text)
                intake = {'id': str(uuid4()), 'timestamp': ingredient['timestamp'], 'unit': 'portion', 'amount': 1}
                meal = (await self.client.post('/recipes/'+recipe['id']+'/intake', json=intake)).json()
                version = (await self.client.get('/recipes/'+recipe['id']+'/versions/1')).json()
                await self.client.post('/health-export/'+meal['id']+'/claim')
                before = (await self.client.get('/entries/'+meal['id'])).json()
                parent_before = (await self.client.get('/recipes/'+parent['id'])).json()
                cfg = (await self.client.get('/planning/settings')).json()
                cfg['planning_enabled'] = True
                await self.client.put('/planning/settings', json=cfg)
                pid = str(uuid4())
                plan = {'version': 0, 'day': '2026-10-10', 'slot': 'Dinner', 'recipe_id': recipe['id'], 'amount': 1, 'unit': 'portion'}
                response = await self.client.put('/planning/meals/'+pid, json=plan)
                self.assertEqual(response.status_code, 200, response.text)
                response = await self.client.delete('/recipes/'+recipe['id'])
                self.assertEqual(response.json(), {'deleted': 1, 'deleted_ingredients': 1, 'removed_buttons': 0})
                self.assertEqual((await self.client.get('/recipes/'+recipe['id'])).status_code, 404)
                self.assertEqual((await self.client.get('/entries/'+ingredient['id'])).status_code, 404)
                self.assertEqual((await self.client.get('/entries/'+meal['id'])).json(), before)
                self.assertEqual((await self.client.get('/recipes/'+recipe['id']+'/versions/1')).json(), version)
                self.assertEqual((await self.client.get('/recipes/'+parent['id'])).json(), parent_before)
                self.assertTrue((main.DATA/'originals'/f"{ingredient['id']}.json").exists())
                self.assertTrue((main.DATA/'originals'/f"{meal['id']}.json").exists())
                self.assertEqual((await self.client.post('/recipes/'+recipe['id']+'/intake', json={**intake, 'id': str(uuid4())})).status_code, 404)
                self.assertEqual((await self.client.post('/recipes/'+recipe['id']+'/intake', json=intake)).json(), main.load_entry(meal['id']), 'An already logged request remains retry-safe')
                self.assertEqual((await self.client.put('/planning/meals/'+pid, json={**plan, 'version': 1, 'amount': 2})).status_code, 200)
                eaten = await self.client.post('/planning/meals/'+pid+'/eat', json={'timestamp': ingredient['timestamp']})
                self.assertEqual(eaten.status_code, 200, eaten.text)
                logged = (await self.client.get('/entries/'+eaten.json()['entry_id'])).json()
                self.assertEqual(logged['nutrients']['dietaryEnergyConsumed']['value'], 300)
                search = (await self.client.get('/search', params={'q': 'Test meal', 'remote': False})).json()
                self.assertNotIn(recipe['id'], [r['id'] for r in search['results']])

    async def test_linked_quick_buttons_images_and_settings_conflict(self):
        recipe, _ = await self.setup_recipe()
        settings = (await self.client.get('/settings')).json()
        keep = settings['buttons'][0]['id']
        ids = [str(uuid4()), str(uuid4())]
        settings['buttons'] += [{'id': key, 'label': 'Recipe', 'entry': {'type': 'recipe', 'recipe_id': recipe['id'], 'quantity': {'value': 1, 'unit': 'portion'}}} for key in ids]
        saved = (await self.client.put('/settings', json=settings)).json()
        with main.db() as c:
            c.executemany('INSERT INTO button_images VALUES(?,?)', [(key, b'image') for key in [keep, *ids]])
        response = await self.client.delete('/recipes/'+recipe['id'])
        self.assertEqual(response.json()['removed_buttons'], 2)
        current = (await self.client.get('/settings')).json()
        self.assertEqual(current['version'], saved['version']+1)
        self.assertNotIn(ids[0], [b['id'] for b in current['buttons']])
        self.assertIn(keep, [b['id'] for b in current['buttons']])
        with main.db() as c:
            self.assertEqual([r['id'] for r in c.execute('SELECT id FROM button_images')], [keep])
        self.assertEqual((await self.client.put('/settings', json=saved)).status_code, 404, 'Stale settings cannot restore a dangling recipe button')
        for key in ids:
            response = await self.client.post('/quick-buttons/'+key+'/intake', json={'id': str(uuid4()), 'timestamp': '2026-10-10T12:00:00Z'})
            self.assertEqual(response.status_code, 404)

    async def test_auth_missing_empty_and_backup_restore(self):
        empty = {'id': str(uuid4()), 'name': 'Accidental empty drink', 'category': 'drink', 'servings': 1}
        await self.client.post('/recipes', json=empty)
        url = '/recipes/'+empty['id']
        self.assertEqual((await self.client.delete(url, headers={'Authorization': 'bad'})).status_code, 401)
        self.assertEqual((await self.client.get(url)).status_code, 200)
        self.assertEqual((await self.client.delete(url)).json()['deleted_ingredients'], 0)
        self.assertEqual((await self.client.delete(url)).status_code, 404)
        recipe, ingredient = await self.setup_recipe()
        body = {'id': str(uuid4()), 'timestamp': ingredient['timestamp'], 'unit': 'portion', 'amount': 1}
        meal = (await self.client.post('/recipes/'+recipe['id']+'/intake', json=body)).json()
        await self.client.delete('/recipes/'+recipe['id'])
        archive = await self.client.get('/backups/export')
        self.assertEqual(archive.status_code, 200)
        self.assertEqual((await self.client.post('/backups/inspect', content=archive.content)).status_code, 200)
        result = await self.client.post('/backups/restore', content=archive.content, headers={'Content-Type': 'application/zip', 'X-Friss-Restore': 'replace'})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual((await self.client.get('/recipes')).json(), [])
        self.assertEqual((await self.client.get('/entries/'+meal['id'])).json()['recipe_snapshot'], meal['recipe_snapshot'])
        self.assertEqual((await self.client.get('/recipes/'+recipe['id']+'/versions/1')).status_code, 200)
        self.assertEqual((await self.client.get('/entries/'+ingredient['id'])).status_code, 404)

    async def test_delete_is_atomic_on_database_failure(self):
        recipe, ingredient = await self.setup_recipe()
        settings = (await self.client.get('/settings')).json()
        key = str(uuid4())
        settings['buttons'].append({'id': key, 'label': 'Recipe', 'entry': {'type': 'recipe', 'recipe_id': recipe['id'], 'quantity': {'value': 1, 'unit': 'portion'}}})
        saved = (await self.client.put('/settings', json=settings)).json()
        with main.db() as c:
            c.execute('INSERT INTO button_images VALUES(?,?)', (key, b'image'))
            c.execute("CREATE TRIGGER reject_recipe_delete BEFORE DELETE ON recipes BEGIN SELECT RAISE(ABORT,'test failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            await self.client.delete('/recipes/'+recipe['id'])
        self.assertEqual((await self.client.get('/recipes/'+recipe['id'])).status_code, 200)
        self.assertEqual((await self.client.get('/entries/'+ingredient['id'])).status_code, 200)
        with main.db() as c:
            self.assertEqual(c.execute('SELECT content FROM button_images WHERE id=?', (key,)).fetchone()[0], b'image')
        self.assertEqual((await self.client.get('/settings')).json()['version'], saved['version'])
