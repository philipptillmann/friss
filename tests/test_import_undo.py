import json
import unittest
from unittest.mock import patch
from uuid import uuid4
import test_api as support
import test_recipe_intake_import as bundle_support
import test_bls_api as bls_support
from app import main,import_undo


class ImportUndoTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=support.ApiTests.asyncSetUp
    asyncTearDown=support.ApiTests.asyncTearDown
    seed=bundle_support.RecipeIntakeImportTests.seed
    bundle=bundle_support.RecipeIntakeImportTests.body

    async def create(self,body=None):
        response=await self.client.post('/bls/recipe-intake-import',json=body or self.bundle())
        self.assertEqual(response.status_code,201,response.text);return response.json()

    async def preview(self,id):
        response=await self.client.get('/imports/'+id+'/undo-preview')
        self.assertEqual(response.status_code,200,response.text);return response.json()

    async def undo(self,id,preview=None):
        p=preview or await self.preview(id)
        response=await self.client.post('/imports/'+id+'/undo',json={'token':p['token']})
        self.assertEqual(response.status_code,200,response.text);return response.json()

    async def test_complete_recipe_import_undo_and_quick_button_cleanup(self):
        self.seed();body=self.bundle();saved=await self.create(body)
        settings=(await self.client.get('/settings')).json();button_id=str(uuid4())
        settings['buttons'].append({'id':button_id,'label':'Recipe button','entry':{'type':'recipe','recipe_id':saved['recipe_id'],'quantity':{'value':1,'unit':'portion'}}})
        settings=(await self.client.put('/settings',json=settings)).json()
        with main.db() as c:c.execute('INSERT INTO button_images VALUES(?,?)',(button_id,b'image'))
        p=await self.preview(saved['id']);self.assertEqual(p['recipe_action'],'delete')
        self.assertEqual((p['diary_count'],p['ingredient_count'],p['removed_buttons']),(1,2,1))
        result=await self.undo(saved['id'],p)
        self.assertEqual((await self.client.get('/entries')).json(),[]);self.assertEqual((await self.client.get('/recipes')).json(),[])
        self.assertEqual((await self.client.get('/recipes/'+saved['recipe_id']+'/versions/1')).status_code,200)
        self.assertTrue(list((main.DATA/'originals').glob('import-undo-*.json')))
        self.assertEqual((await self.client.get('/settings')).json()['version'],settings['version']+1)
        with main.db() as c:self.assertIsNone(c.execute('SELECT id FROM button_images WHERE id=?',(button_id,)).fetchone())
        self.assertEqual((await self.client.post('/bls/recipe-intake-import',json=body)).status_code,409)
        self.assertEqual(await self.preview(saved['id']),{'id':saved['id'],'status':'undone',**{k:v for k,v in result.items() if k not in ('id','status')}})
        self.assertEqual((await self.client.post('/imports/'+saved['id']+'/undo',json={'token':p['token']})).json(),result)
        history=(await self.client.get('/imports')).json();self.assertEqual(history['imports'][0]['status'],'undone')

    async def test_modified_recipe_is_kept_and_only_own_meal_removed(self):
        self.seed();saved=await self.create()
        await self.client.put('/recipes/'+saved['recipe_id'],json={'name':'Keep my later edits','servings':8})
        p=await self.preview(saved['id']);self.assertEqual(p['recipe_action'],'keep');self.assertEqual(p['keep_reason'],'modified')
        self.assertEqual(p['ingredient_count'],0)
        await self.undo(saved['id'],p)
        self.assertEqual((await self.client.get('/entries')).json(),[])
        recipe=(await self.client.get('/recipes/'+saved['recipe_id'])).json()
        self.assertEqual(recipe['name'],'Keep my later edits');self.assertEqual(len(recipe['ingredients']),2)

    async def test_later_meals_and_plans_keep_recipe_and_other_entries(self):
        self.seed();saved=await self.create()
        later={'id':str(uuid4()),'timestamp':'2027-01-02T12:00:00+01:00','unit':'portion','amount':2}
        response=await self.client.post('/recipes/'+saved['recipe_id']+'/intake',json=later)
        self.assertEqual(response.status_code,201)
        cfg=(await self.client.get('/planning/settings')).json();cfg['planning_enabled']=True;await self.client.put('/planning/settings',json=cfg)
        plan_id=str(uuid4())
        response=await self.client.put('/planning/meals/'+plan_id,json={'version':0,'day':'2027-01-03','recipe_id':saved['recipe_id'],'amount':1,'unit':'portion'})
        self.assertEqual(response.status_code,200,response.text)
        p=await self.preview(saved['id']);self.assertEqual(p['recipe_action'],'keep');self.assertEqual(p['keep_reason'],'used_elsewhere')
        self.assertEqual(p['later_uses'],1);self.assertEqual(p['plans'],1)
        await self.undo(saved['id'],p)
        self.assertEqual((await self.client.get('/entries/'+later['id'])).status_code,200)
        self.assertEqual((await self.client.get('/recipes/'+saved['recipe_id'])).status_code,200)
        self.assertEqual(len((await self.client.get('/planning/meals',params={'start':'2027-01-03','end':'2027-01-03'})).json()),1)

    async def test_preview_races_active_health_and_exported_warning(self):
        self.seed();saved=await self.create();p=await self.preview(saved['id'])
        e=main.load_entry(saved['entry_id'])
        await self.client.patch('/entries/'+e['id']+'/amount',json={'revision':e['revision'],'quantity':{'value':2,'unit':'portion'}})
        response=await self.client.post('/imports/'+saved['id']+'/undo',json={'token':p['token']})
        self.assertEqual(response.status_code,409)
        claimed=(await self.client.post('/health-export/'+e['id']+'/claim')).json()
        p=await self.preview(saved['id']);self.assertFalse(p['can_undo']);self.assertTrue(p['active_health_claim'])
        self.assertEqual((await self.client.post('/imports/'+saved['id']+'/undo',json={'token':p['token']})).status_code,409)
        token=claimed.get('export_token') or claimed.get('token')
        response=await self.client.post('/health-export/'+e['id']+'/ack',json={'export_token':token,'success':True})
        self.assertEqual(response.status_code,200,response.text)
        p=await self.preview(saved['id']);self.assertTrue(p['health_correction_required']);self.assertTrue(p['can_undo'])
        self.assertTrue((await self.undo(saved['id'],p))['health_correction_required'])

    async def test_direct_and_legacy_bls_meal_imports_do_not_replay_after_undo(self):
        self.seed()
        named={'entries':[{'timestamp':'2027-01-01T12:00:00Z','grams':100,'bls_name':'Whole milk'},
                          {'timestamp':'2027-01-01T13:00:00Z','grams':20,'bls_name':'Unknown'}]}
        saved=(await self.client.post('/bls/name-import',json=named)).json()
        copy=(await self.client.post('/entries/'+saved['entry_ids'][0]+'/copy',json={'id':str(uuid4()),'timestamp':'2027-01-03T12:00:00Z'}))
        self.assertEqual(copy.status_code,201,copy.text)
        await self.undo(saved['id']);self.assertEqual((await self.client.post('/bls/name-import',json=named)).status_code,409)
        self.assertEqual((await self.client.get('/entries/'+copy.json()['id'])).status_code,200)
        meal={'timestamp':'2027-01-01T17:00:00Z','items':[{'bls_code':'MILK','grams':100}]}
        saved=(await self.client.post('/bls/meals',json=meal)).json()
        await self.undo(saved['id']);self.assertEqual((await self.client.post('/bls/meals',json=meal)).status_code,409)

    async def test_auth_history_pagination_rollback_backup_and_ownership(self):
        self.seed();saved=await self.create()
        self.assertEqual((await self.client.get('/imports',headers={'Authorization':'bad'})).status_code,401)
        self.assertEqual((await self.client.get('/imports?offset=-1')).status_code,422)
        self.assertEqual((await self.client.get('/imports/'+str(uuid4())+'/undo-preview')).status_code,404)
        self.assertEqual((await self.client.post('/imports/'+saved['id']+'/undo',json={'token':'bad'})).status_code,422)
        p=await self.preview(saved['id'])
        with patch.object(import_undo,'immutable',side_effect=RuntimeError('synthetic file error')):
            with self.assertRaises(RuntimeError):await self.client.post('/imports/'+saved['id']+'/undo',json={'token':p['token']})
        self.assertEqual((await self.client.get('/entries/'+saved['entry_id'])).status_code,200)
        await self.undo(saved['id'],p)
        archive=await self.client.get('/backups/export')
        response=await self.client.post('/backups/restore',content=archive.content,headers={'Content-Type':'application/zip','X-Friss-Restore':'replace'})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual((await self.client.post('/bls/recipe-intake-import',json=self.bundle())).status_code,409)
        history=(await self.client.get('/imports',params={'limit':1,'offset':0})).json();self.assertEqual(history['total'],1)

    async def test_conflicting_entry_ownership_is_not_removed(self):
        self.seed();saved=await self.create()
        entry=main.load_entry(saved['entry_id']);entry['import_context']['batch_id']=str(uuid4())
        with main.db() as c:c.execute('UPDATE entries SET payload=? WHERE id=?',(json.dumps(entry),entry['id']))
        preview=await self.preview(saved['id'])
        self.assertEqual(preview['skipped_entries'],1);self.assertEqual(preview['diary_count'],0)
        self.assertEqual(preview['recipe_action'],'keep')
        await self.undo(saved['id'],preview)
        self.assertEqual((await self.client.get('/entries/'+entry['id'])).status_code,200)
        self.assertEqual((await self.client.get('/recipes/'+saved['recipe_id'])).status_code,200)

    async def test_generic_recipe_ingredient_import_undo_preserves_logged_snapshots(self):
        self.seed();recipe_id=str(uuid4())
        await self.client.post('/recipes',json={'id':recipe_id,'name':'Existing recipe','servings':2})
        own={'id':str(uuid4()),'type':'item','recipe_id':recipe_id,'bls_code':'FLOUR','timestamp':'2027-01-01T12:00:00Z','quantity':{'value':100,'unit':'g'}}
        await self.client.post('/entries',json=own)
        item={'name':'Whole milk','bls_code':'MILK','quantity':{'value':100,'unit':'g'}}
        raw=json.dumps({'schema':'friss-meal-v1','items':[item]})
        request={'id':str(uuid4()),'raw':raw,'timestamp':'2027-01-01T12:00:00Z','recipe_id':recipe_id,'items':[item]}
        response=await self.client.post('/json-import/commit',json=request)
        self.assertEqual(response.status_code,201,response.text);saved=response.json()
        meal=(await self.client.post('/recipes/'+recipe_id+'/intake',json={'id':str(uuid4()),'timestamp':'2027-01-01T12:00:00Z','amount':1,'unit':'portion'})).json()
        self.assertEqual(meal['nutrients']['dietaryEnergyConsumed']['value'],182)
        preview=await self.preview(saved['id']);self.assertEqual(preview['ingredient_count'],1)
        self.assertEqual(preview['recipe_action'],'none')
        await self.undo(saved['id'],preview)
        self.assertEqual(main.load_entry(meal['id'])['nutrients']['dietaryEnergyConsumed']['value'],182)
        self.assertEqual(len((await self.client.get('/recipes/'+recipe_id)).json()['ingredients']),1)
        self.assertEqual((await self.client.post('/json-import/commit',json=request)).status_code,409)
