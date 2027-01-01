import io
import json
import unittest
import zipfile
from unittest.mock import patch
import test_api as support
from app import main,bls_name_import


class BLSNameImportTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=support.ApiTests.asyncSetUp
    asyncTearDown=support.ApiTests.asyncTearDown

    def seed(self):
        foods=[('MILK','Vollmilch','Whole milk',{'dietaryEnergyConsumed':64,'dietaryProtein':3.3,'dietaryVitaminC':'TR'}),
               ('CHEESE','Käse','Cheese',{'dietaryEnergyConsumed':200}),
               ('ONE','Doppelname','Ambiguous',{'dietaryEnergyConsumed':1}),
               ('TWO','Doppelname','Another food',{'dietaryEnergyConsumed':2})]
        with main.db() as c:
            for code,de,en,n in foods:
                food={'bls_code':code,'name_de':de,'name_en':en,'nutrients':n}
                c.execute('INSERT INTO foods VALUES(?,?,?)',(code,json.dumps(food),main.normalize(de+' '+en)))

    def body(self):
        return {'entries':[{'timestamp':'2027-01-01T12:30:00+01:00','grams':150,'bls_name':'Whole milk'},
                           {'timestamp':'2026-12-31T23:59:59.123456-03:00','grams':20,'bls_name':'Typo food'},
                           {'timestamp':'2027-01-02T00:01:00Z','grams':1,'bls_name':'Doppelname'}]}

    async def test_mixed_times_names_nutrients_and_persistent_unmatched(self):
        self.seed();body=self.body();raw=json.dumps(body,ensure_ascii=False,indent=2)
        response=await self.client.post('/bls/name-import',content=raw,headers={'Content-Type':'application/json'})
        self.assertEqual(response.status_code,201,response.text)
        r=response.json();self.assertEqual((r['count'],r['matched'],r['unmatched'],r['needs_review']),(3,1,2,2))
        entries=[main.load_entry(id) for id in r['entry_ids']]
        self.assertEqual(entries[0]['nutrients']['dietaryEnergyConsumed'],{'value':96,'unit':'kcal'})
        self.assertEqual(entries[0]['food']['name_de'],'Vollmilch')
        self.assertNotIn('dietaryVitaminC',entries[0]['nutrients'])
        self.assertEqual(entries[1]['timestamp'],body['entries'][1]['timestamp'])
        self.assertEqual(entries[1]['quantity'],{'value':20,'unit':'g'})
        self.assertEqual(entries[1]['status'],'needs_review');self.assertEqual(entries[1]['nutrients'],{})
        self.assertEqual(entries[1]['bls_name_import']['match_status'],'not_found')
        self.assertEqual(entries[2]['bls_name_import']['match_status'],'ambiguous')
        self.assertEqual(entries[2]['bls_name_import']['candidate_count'],2)
        self.assertEqual((main.DATA/'originals'/f"bls-name-import-{r['id']}.json").read_text(),raw)
        journal=(await self.client.get('/journal/entries')).json()['entries']
        unknown=next(e for e in journal if e['id']==entries[1]['id']);self.assertIn('bls_name_import',unknown)
        audit=(await self.client.get('/statistics/day',params={'day':'2027-01-01','tz':'UTC'})).json()
        self.assertTrue(any(row['bls_name_import'] for row in audit['rows']))
        pending=(await self.client.get('/health-export/pending')).json()
        self.assertNotIn(entries[1]['id'],[e['id'] for e in pending])
        settings=(await self.client.get('/settings')).json();settings['missing_nutrients_as_zero']=True
        await self.client.put('/settings',json=settings)
        self.assertEqual((await self.client.get('/entries/'+entries[1]['id'])).json()['status'],'needs_review')
        # Explicit resolution retains original amount/time and clears the warning's identity condition.
        resolved=await self.client.post('/entries/'+entries[1]['id']+'/resolve',json={'bls_code':'MILK','quantity':entries[1]['quantity']})
        self.assertEqual(resolved.status_code,200)
        e=resolved.json();self.assertEqual(e['source']['provider'],'BLS');self.assertEqual(e['timestamp'],entries[1]['timestamp'])
        self.assertEqual(e['nutrients']['dietaryEnergyConsumed']['value'],12.8)
        # Retrying the identical batch does not replace that correction.
        self.assertEqual((await self.client.post('/bls/name-import',json=body)).json(),r)
        self.assertEqual(main.load_entry(entries[1]['id'])['bls_code'],'MILK')

    async def test_exact_unicode_case_whitespace_without_fuzzy_synonym_or_prefix(self):
        self.seed()
        names=[' whole MILK ','Ka\u0308se','Kase','Voll','Doppelname','%','_']
        b={'entries':[{'timestamp':'2027-01-01T12:00:00Z','grams':1,'bls_name':name} for name in names]}
        r=(await self.client.post('/bls/name-import',json=b)).json()
        self.assertEqual([e['match_status'] for e in r['entries']],['matched','matched','not_found','not_found','ambiguous','not_found','not_found'])
        # A same-name bilingual record counts as one food, not two matches.
        with main.db() as c:
            food={'bls_code':'SAME','name_de':'Same','name_en':'Same','nutrients':{'dietaryEnergyConsumed':2}}
            c.execute('INSERT INTO foods VALUES(?,?,?)',('SAME',json.dumps(food),'same same'))
        same=await self.client.post('/bls/name-import',json={'entries':[{'timestamp':'2027-01-01T12:00:00Z','grams':1,'bls_name':'Same'}]})
        self.assertEqual(same.json()['matched'],1)

    async def test_auth_validation_duplicate_keys_and_atomic_rejection(self):
        self.seed();body=self.body()
        self.assertEqual((await self.client.post('/bls/name-import',json=body,headers={'Authorization':'bad'})).status_code,401)
        for entry in [{'timestamp':'2027-01-01T12:00:00','grams':1,'bls_name':'Whole milk'},
                      {'timestamp':'2027-01-01T12:00:00Z','grams':0,'bls_name':'Whole milk'},
                      {'timestamp':'2027-01-01T12:00:00Z','grams':True,'bls_name':'Whole milk'},
                      {'timestamp':'2027-01-01T12:00:00Z','grams':'1','bls_name':'Whole milk'},
                      {'timestamp':'2027-01-01T12:00:00Z','grams':1,'bls_name':' '},
                      {'timestamp':'2027-01-01T12:00:00Z','grams':1,'bls_name':'Whole milk','nutrients':{}}]:
            response=await self.client.post('/bls/name-import',json={'entries':[body['entries'][0],entry]})
            self.assertEqual(response.status_code,422,response.text)
        huge=await self.client.post('/bls/name-import',json={'entries':[{'timestamp':'2027-01-01T12:00:00Z','grams':1e308,'bls_name':'Whole milk'}]})
        self.assertEqual(huge.status_code,422)
        duplicate='{"entries":[{"timestamp":"2027-01-01T12:00:00Z","grams":1,"grams":2,"bls_name":"Whole milk"}]}'
        self.assertEqual((await self.client.post('/bls/name-import',content=duplicate,headers={'Content-Type':'application/json'})).status_code,422)
        self.assertEqual((await self.client.post('/bls/name-import',json={'entries':[]})).status_code,422)
        self.assertEqual((await self.client.post('/bls/name-import',content=' '*262145+json.dumps(body),headers={'Content-Type':'application/json'})).status_code,413)
        self.assertEqual((await self.client.get('/entries')).json(),[])
        self.assertEqual(list((main.DATA/'originals').iterdir()),[])

    async def test_retry_after_source_and_entry_deletion_and_backup(self):
        self.seed();body=self.body();saved=(await self.client.post('/bls/name-import',json=body)).json()
        await self.client.delete('/entries/'+saved['entry_ids'][0])
        with main.db() as c:c.execute('DELETE FROM foods')
        self.assertEqual((await self.client.post('/bls/name-import',json=body)).json(),saved)
        self.assertEqual((await self.client.get('/entries/'+saved['entry_ids'][0])).status_code,404)
        archive=await self.client.get('/backups/export')
        self.assertEqual((await self.client.post('/backups/inspect',content=archive.content)).status_code,200)
        result=await self.client.post('/backups/restore',content=archive.content,headers={'Content-Type':'application/zip','X-Friss-Restore':'replace'})
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual((await self.client.post('/bls/name-import',json=body)).json(),saved)
        self.assertEqual(main.load_entry(saved['entry_ids'][1])['bls_name_import']['requested_name'],'Typo food')
        with zipfile.ZipFile(io.BytesIO(archive.content)) as z:self.assertTrue(any('bls-name-import-' in name for name in z.namelist()))

    async def test_file_failure_and_no_implicit_substring_resolution(self):
        self.seed();body=self.body()
        with patch.object(bls_name_import,'immutable',side_effect=RuntimeError('synthetic file failure')):
            with self.assertRaises(RuntimeError):await self.client.post('/bls/name-import',json=body)
        self.assertEqual((await self.client.get('/entries')).json(),[])
        with main.db() as c:self.assertEqual(c.execute('SELECT count(*) FROM json_import_batches').fetchone()[0],0)
        body['entries'][1]['bls_name']='Whole'
        saved=(await self.client.post('/bls/name-import',json=body)).json()
        e=main.load_entry(saved['entry_ids'][1])
        await main.process(e)
        self.assertEqual(e['status'],'needs_review');self.assertEqual(e['nutrients'],{})
        self.assertFalse(e.get('food'),'Reprocessing an unresolved name must never silently use substring matching')
