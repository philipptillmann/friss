import json
import unittest
from unittest.mock import patch
from uuid import uuid4
import test_api as support
import test_bls_api as bls_support
from app import main


class BLSRecipeApiTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = support.ApiTests.asyncSetUp
    asyncTearDown = support.ApiTests.asyncTearDown
    seed = bls_support.BLSApiTests.seed

    def body(self):
        return {'name':'Milk recipe', 'timestamp':'2026-12-26T12:15:00+01:00', 'servings':2,
                'finished_weight_g':152, 'original_message':'  150 g milk and 2 g salt  ',
                'items':[{'bls_code':'MILK','name':'Whole milk','grams':150,'notes':'Weighed'},
                         {'bls_code':'SALT','name':'Speisesalz','grams':2}]}

    async def test_real_search_to_saved_recipe_to_intake(self):
        self.seed()
        found=(await self.client.get('/bls/search',params={'q':'milk','lang':'en'})).json()['results'][0]
        body=self.body();body['items'][0].update(bls_code=found['bls_code'],name=found['name'])
        response=await self.client.post('/bls/recipes',json=body)
        self.assertEqual(response.status_code,201,response.text)
        r=response.json();self.assertTrue(r['created']);self.assertTrue(r['saved']);self.assertFalse(r['diary_logged'])
        self.assertEqual(r['status'],'ready');self.assertEqual(r['servings'],2)
        self.assertEqual(r['nutrients']['dietaryEnergyConsumed']['value'],96)
        self.assertNotIn('dietarySodium',r['nutrients'], 'Unknown sodium in milk keeps recipe sodium incomplete')
        self.assertEqual(r['ingredients'][1]['nutrients']['dietarySodium']['value'],780)
        self.assertEqual(r['ingredients'][0]['food']['name_de'],'Vollmilch')
        self.assertNotIn('dietaryVitaminC',r['nutrients'])
        self.assertTrue(r['ingredients'][0]['warnings'])
        self.assertEqual(r['ingredients'][0]['import_context']['notes'],'Weighed')
        self.assertEqual(r['import_source']['original_message'],body['original_message'])
        self.assertEqual((await self.client.get('/entries')).json(),[])
        self.assertEqual((await self.client.get('/health-export/pending')).json(),[])
        self.assertEqual(len((await self.client.get('/recipes/'+r['id'])).json()['ingredients']),2)
        self.assertTrue((main.DATA/'originals'/f"bls-recipe-{r['id']}.json").exists())
        intake={'id':str(uuid4()),'timestamp':body['timestamp'],'unit':'portion','amount':1}
        eaten=(await self.client.post('/recipes/'+r['id']+'/intake',json=intake)).json()
        self.assertEqual(eaten['nutrients']['dietaryEnergyConsumed']['value'],48)
        self.assertEqual(eaten['recipe_version'],1)

    async def test_retry_after_edits_source_removal_and_deletion(self):
        self.seed();body=self.body()
        first=(await self.client.post('/bls/recipes',json=body)).json()
        again=(await self.client.post('/bls/recipes',json=body)).json()
        self.assertEqual(again['id'],first['id']);self.assertFalse(again['created'])
        self.assertEqual(len((await self.client.get('/recipes')).json()),1)
        await self.client.put('/recipes/'+first['id'],json={'name':'Edited title','servings':3})
        ingredient=first['ingredients'][0]['id'];await self.client.delete('/entries/'+ingredient)
        with main.db() as c:c.execute('DELETE FROM foods')
        replay=(await self.client.post('/bls/recipes',json=body)).json()
        self.assertEqual(replay['name'],'Edited title');self.assertEqual(len(replay['ingredients']),1)
        self.assertEqual(replay['import_source']['original_message'],body['original_message'])
        await self.client.delete('/recipes/'+first['id'])
        self.assertEqual((await self.client.post('/bls/recipes',json=body)).status_code,409)
        self.assertEqual((await self.client.get('/recipes')).json(),[])

    async def test_validation_auth_atomic_no_files_and_only_canonical_names(self):
        self.seed();body=self.body()
        self.assertEqual((await self.client.post('/bls/recipes',json=body,headers={'Authorization':'bad'})).status_code,401)
        for update in [{'items':[body['items'][0],{'bls_code':'invented','grams':1}]},
                       {'items':[{'bls_code':'MILK','name':'Milk invented by the model','grams':1}]},
                       {'items':[{'bls_code':'MILK','name':'Vollmilch','grams':0}]},
                       {'items':[{'bls_code':'MILK','grams':True}]},
                       {'items':[{'bls_code':'MILK','grams':1,'nutrients':{}}]},
                       {'items':[{'bls_code':'MILK','grams':1,'unit':'ml'}]},
                       {'items':[]},{'servings':0},{'servings':True},{'name':' '},
                       {'timestamp':'2026-12-26T12:00:00'},{'nutrition':{}},{'finished_weight_g':0}]:
            response=await self.client.post('/bls/recipes',json={**body,**update})
            self.assertEqual(response.status_code,422,response.text)
        self.assertEqual((await self.client.get('/recipes')).json(),[])
        self.assertEqual((await self.client.get('/entries')).json(),[])
        oversized={**body,'items':[{'bls_code':'MILK','grams':1,'name':'x'*1000,'notes':'x'*2000} for _ in range(100)]}
        self.assertEqual((await self.client.post('/bls/recipes',json=oversized)).status_code,413)
        self.assertEqual(list((main.DATA/'originals').iterdir()),[])
        with main.db() as c:self.assertEqual(c.execute('SELECT count(*) FROM bls_recipe_requests').fetchone()[0],0)
        # Names may be omitted: the server always obtains official names by code.
        for item in body['items']:item.pop('name')
        body.update(category='drink',finished_volume_ml=160)
        r=(await self.client.post('/bls/recipes',json=body)).json()
        self.assertEqual(r['category'],'drink');self.assertEqual(r['ingredients'][0]['description'],'Vollmilch')

    async def test_backup_keeps_receipt_and_old_backup_without_table_supported(self):
        import io,zipfile
        self.seed();body=self.body();saved=(await self.client.post('/bls/recipes',json=body)).json()
        archive=await self.client.get('/backups/export')
        self.assertEqual(archive.status_code,200)
        with zipfile.ZipFile(io.BytesIO(archive.content)) as z:
            document=json.loads(z.read('backup.json'))
            self.assertEqual(document['tables']['bls_recipe_requests'][0]['recipe_id'],saved['id'])
            old={**document,'tables':{k:v for k,v in document['tables'].items() if k!='bls_recipe_requests'}}
            target=io.BytesIO()
            with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as out:
                for name in z.namelist():out.writestr(name,json.dumps(old) if name=='backup.json' else z.read(name))
        self.assertEqual((await self.client.post('/backups/inspect',content=target.getvalue())).status_code,200)
        await self.client.delete('/recipes/'+saved['id'])
        response=await self.client.post('/backups/restore',content=archive.content,headers={'Content-Type':'application/zip','X-Friss-Restore':'replace'})
        self.assertEqual(response.status_code,200,response.text)
        replay=(await self.client.post('/bls/recipes',json=body)).json()
        self.assertEqual(replay['id'],saved['id']);self.assertFalse(replay['created'])
        self.assertEqual(len(replay['ingredients']),2)

    async def test_file_failure_rolls_back_without_partial_recipe(self):
        self.seed()
        from app import bls_recipes
        original_immutable=bls_recipes.immutable
        def failed_write(path,text):
            if str(path).endswith('.json'):raise RuntimeError('synthetic file failure')
            return original_immutable(path,text)
        with patch.object(bls_recipes,'immutable',failed_write):
            with self.assertRaises(RuntimeError):await self.client.post('/bls/recipes',json=self.body())
        self.assertEqual((await self.client.get('/recipes')).json(),[])
        with main.db() as c:
            self.assertEqual(c.execute('SELECT count(*) FROM entries').fetchone()[0],0)
            self.assertEqual(c.execute('SELECT count(*) FROM bls_recipe_requests').fetchone()[0],0)
        self.assertEqual(list((main.DATA/'originals').iterdir()),[])
        self.assertEqual((await self.client.post('/bls/recipes',json=self.body())).status_code,201)
