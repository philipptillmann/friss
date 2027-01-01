import io
import json
import unittest
import zipfile
from unittest.mock import patch
import test_api as support
from app import main,recipe_intake_import


class RecipeIntakeImportTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=support.ApiTests.asyncSetUp
    asyncTearDown=support.ApiTests.asyncTearDown

    def seed(self):
        foods=[('MILK','Vollmilch','Whole milk',64),('FLOUR','Mehl','Flour',300)]
        with main.db() as c:
            for code,de,en,kcal in foods:
                food={'bls_code':code,'name_de':de,'name_en':en,'nutrients':{'dietaryEnergyConsumed':kcal,'dietaryProtein':10}}
                c.execute('INSERT INTO foods VALUES(?,?,?)',(code,json.dumps(food),main.normalize(de+' '+en)))

    def body(self):
        return {'recipe':{'name':'Milk recipe','servings':4,'finished_weight_g':800,'notes':'Test preparation',
                          'ingredients':[{'bls_name':'Whole milk','grams':600},{'bls_code':'FLOUR','grams':200,'notes':'weighed'}]},
                'intake':{'timestamp':'2027-01-01T12:30:00.123456+01:00','amount':1,'unit':'portion'},
                'original_message':'600 g milk and 200 g flour; ate one quarter'}

    async def create(self,body=None):
        response=await self.client.post('/bls/recipe-intake-import',json=body or self.body())
        self.assertEqual(response.status_code,201,response.text)
        return response.json()

    async def test_complete_recipe_one_diary_entry_scaled_and_versioned(self):
        self.seed();body=self.body();raw=json.dumps(body,ensure_ascii=False,indent=2)
        response=await self.client.post('/bls/recipe-intake-import',content=raw,headers={'Content-Type':'application/json'})
        self.assertEqual(response.status_code,201,response.text);r=response.json()
        self.assertFalse(r['pending']);self.assertEqual(r['recipe_version'],1)
        recipe=(await self.client.get('/recipes/'+r['recipe_id'])).json()
        self.assertEqual(len(recipe['ingredients']),2);self.assertEqual(recipe['notes'],'Test preparation')
        self.assertEqual(recipe['nutrients']['dietaryEnergyConsumed']['value'],984)
        entries=(await self.client.get('/entries')).json();self.assertEqual(len(entries),1)
        e=entries[0];self.assertEqual(e['type'],'recipe');self.assertEqual(e['nutrients']['dietaryEnergyConsumed']['value'],246)
        self.assertEqual(e['source']['recipe_id'],r['recipe_id']);self.assertEqual(e['timestamp'],body['intake']['timestamp'])
        self.assertEqual(e['recipe_snapshot']['ingredients'][1]['import_context']['notes'],'weighed')
        self.assertEqual((await self.client.get('/health-export/pending')).json()[0]['id'],e['id'])
        self.assertEqual((main.DATA/'originals'/f"recipe-intake-import-{r['id']}.json").read_text(),raw)
        self.assertEqual((await self.client.get('/recipes/'+r['recipe_id']+'/versions/1')).status_code,200)
        # Default future-only editing keeps the imported meal's original version.
        await self.client.put('/recipes/'+r['recipe_id'],json={**body['recipe'],'ingredients':None,'servings':8})
        self.assertEqual(main.load_entry(e['id'])['nutrients']['dietaryEnergyConsumed']['value'],246)

    async def test_grams_fraction_and_drink_duration_scaling(self):
        self.seed()
        for unit,amount in [('g',200),('fraction',.25)]:
            body=self.body();body['intake'].update(unit=unit,amount=amount)
            saved=await self.create(body)
            self.assertEqual(main.load_entry(saved['entry_id'])['nutrients']['dietaryEnergyConsumed']['value'],246)
        body=self.body();body['recipe'].update(category='drink',finished_volume_ml=800,alcohol_abv=10,added_water_ml=400,added_caffeine_mg=80)
        body['intake'].update(unit='ml',amount=200,timestamp='2027-01-01T23:30:00+01:00',finished_at='2027-01-02T00:30:00+01:00')
        saved=await self.create(body);e=main.load_entry(saved['entry_id'])
        self.assertAlmostEqual(e['ethanol_g'],15.78);self.assertEqual(e['drinking_water_ml'],100)
        self.assertEqual(e['nutrients']['dietaryCaffeine']['value'],20)
        self.assertEqual(e['finished_at'],body['intake']['finished_at'])
        self.assertEqual(e['recipe_snapshot']['category'],'drink')

    async def test_unknown_reference_pending_then_explicit_amend_preserves_old_archive(self):
        self.seed();body=self.body();body['recipe']['ingredients'][1]={'bls_name':'Flour typo','grams':200}
        r=await self.create(body);self.assertTrue(r['pending']);self.assertEqual(len(r['unresolved']),1)
        meal=main.load_entry(r['entry_id']);self.assertEqual(meal['nutrients'],{});self.assertTrue(meal['recipe_import_pending'])
        self.assertEqual((await self.client.get('/health-export/pending')).json(),[])
        archived=(await self.client.get('/recipes/'+r['recipe_id']+'/versions/1')).json()
        settings=(await self.client.get('/settings')).json();settings['missing_nutrients_as_zero']=True;await self.client.put('/settings',json=settings)
        self.assertEqual((await self.client.get('/entries/'+r['entry_id'])).json()['status'],'needs_review')
        ingredient=r['unresolved'][0]['id']
        response=await self.client.post('/entries/'+ingredient+'/resolve',json={'bls_code':'FLOUR','quantity':{'value':200,'unit':'g'}})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(main.load_entry(r['entry_id'])['status'],'needs_review','Ingredient editing does not silently amend old intake')
        recipe=(await self.client.get('/recipes/'+r['recipe_id'])).json()
        updated=await self.client.put('/recipes/'+r['recipe_id'],json={'name':recipe['name'],'servings':recipe['servings'],'finished_weight_g':recipe['finished_weight_g'],'amend_existing':True})
        self.assertEqual(updated.status_code,200,updated.text);self.assertEqual(updated.json()['amended_entries'],1)
        meal=main.load_entry(r['entry_id']);self.assertFalse(meal['recipe_import_pending']);self.assertEqual(meal['status'],'processed')
        self.assertEqual(meal['recipe_version'],2);self.assertEqual(meal['timestamp'],body['intake']['timestamp'])
        self.assertEqual(meal['nutrients']['dietaryEnergyConsumed']['value'],246)
        self.assertEqual((await self.client.get('/recipes/'+r['recipe_id']+'/versions/1')).json(),archived)
        self.assertEqual((await self.client.post('/bls/recipe-intake-import',json=body)).json(),r)
        self.assertEqual(main.load_entry(r['entry_id'])['recipe_version'],2)

    async def test_retries_deletions_source_changes_and_backup(self):
        self.seed();body=self.body();first=await self.create(body)
        self.assertEqual(await self.create(body),first)
        self.assertEqual(len((await self.client.get('/recipes')).json()),1)
        with main.db() as c:c.execute('DELETE FROM foods')
        self.assertEqual(await self.create(body),first)
        archive=await self.client.get('/backups/export')
        self.assertEqual((await self.client.post('/backups/inspect',content=archive.content)).status_code,200)
        await self.client.delete('/entries/'+first['entry_id']);await self.client.delete('/recipes/'+first['recipe_id'])
        self.assertEqual(await self.create(body),first)
        self.assertEqual((await self.client.get('/entries')).json(),[]);self.assertEqual((await self.client.get('/recipes')).json(),[])
        response=await self.client.post('/backups/restore',content=archive.content,headers={'Content-Type':'application/zip','X-Friss-Restore':'replace'})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(await self.create(body),first)
        self.assertEqual(main.load_entry(first['entry_id'])['recipe_version'],1)

    async def test_validation_auth_atomic_failure_and_duplicate_keys(self):
        self.seed();body=self.body()
        self.assertEqual((await self.client.post('/bls/recipe-intake-import',json=body,headers={'Authorization':'bad'})).status_code,401)
        invalid=[]
        for change in [{'amount':0},{'amount':True},{'unit':'fraction','amount':2},{'timestamp':'2027-01-01T12:00:00'},
                       {'finished_at':'2027-01-01T11:00:00+01:00'},{'amount':1e308}]:
            invalid.append({**body,'intake':{**body['intake'],**change}})
        invalid += [{**body,'recipe':{**body['recipe'],'servings':0}},
                    {**body,'recipe':{**body['recipe'],'finished_weight_g':None},'intake':{**body['intake'],'unit':'g'}},
                    {**body,'recipe':{**body['recipe'],'ingredients':[]}},
                    {**body,'recipe':{**body['recipe'],'ingredients':[{'bls_name':'Whole milk','bls_code':'MILK','grams':1}]}},
                    {**body,'recipe':{**body['recipe'],'ingredients':[{'bls_name':'Whole milk','grams':True}]}}]
        for item in invalid:
            response=await self.client.post('/bls/recipe-intake-import',json=item)
            self.assertEqual(response.status_code,422,response.text)
        duplicate=json.dumps(body).replace('"amount": 1','"amount": 2, "amount": 1')
        self.assertEqual((await self.client.post('/bls/recipe-intake-import',content=duplicate,headers={'Content-Type':'application/json'})).status_code,422)
        self.assertEqual((await self.client.post('/bls/recipe-intake-import',content=' '*262145+json.dumps(body),headers={'Content-Type':'application/json'})).status_code,413)
        with patch.object(recipe_intake_import,'immutable',side_effect=RuntimeError('synthetic file error')):
            with self.assertRaises(RuntimeError):await self.client.post('/bls/recipe-intake-import',json=body)
        with main.db() as c:
            for table in ('recipes','entries','recipe_versions','json_import_batches'):
                self.assertEqual(c.execute('SELECT count(*) FROM '+table).fetchone()[0],0)
        self.assertEqual(list((main.DATA/'originals').iterdir()),[])
        self.assertFalse((await self.create(body))['pending'])
