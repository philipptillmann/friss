import json
import unittest
from uuid import uuid4
import test_api as support
from app import main


class BLSSearchPageTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = support.ApiTests.asyncSetUp
    asyncTearDown = support.ApiTests.asyncTearDown

    def seed(self):
        foods=[]
        for index in range(45):
            foods.append({'bls_code': 'PREFIX'+str(index), 'name_de': 'Salz Produkt '+str(index), 'name_en': 'Salt product '+str(index), 'nutrients': {}})
        foods.extend([
            {'bls_code': 'MIDDLE', 'name_de': 'Ein sehr langes Lebensmittel mit Speisesalz als Bestandteil', 'name_en': 'A very long food with table salt as an ingredient', 'nutrients': {}},
            {'bls_code': 'END', 'name_de': 'Ein anderes sehr langes Produkt mit Speisesalz', 'name_en': 'Another very long food containing salt', 'nutrients': {}},
            {'bls_code': 'OTHER', 'name_de': 'Käse pur', 'name_en': 'Plain cheese', 'nutrients': {}},
        ])
        with main.db() as c:
            c.executemany('INSERT INTO foods VALUES(?,?,?)', [(f['bls_code'], json.dumps(f), main.normalize(f['name_de']+' '+f['name_en'])) for f in foods])
        return {f['bls_code'] for f in foods if f['bls_code']!='OTHER'}

    async def test_complete_substrings_across_pages_apis_and_languages(self):
        expected=self.seed()
        for query,lang in [('Salz','de'),('salt','en')]:
            initial=(await self.client.get('/search', params={'q':query,'lang':lang,'remote':False})).json()
            self.assertEqual(initial['bls'], {'total':47,'offset':0,'next_offset':15})
            ids=[f['id'] for f in initial['results'] if f['source']=='bls']
            self.assertNotIn('MIDDLE', ids, 'Reproduces a long substring hidden behind short prefix results')
            offset=initial['bls']['next_offset']
            while offset is not None:
                page=(await self.client.get('/search/bls', params={'q':query,'lang':lang,'offset':offset,'limit':17})).json()
                self.assertEqual(page['total'],47)
                ids += [f['id'] for f in page['results']]
                offset=page['next_offset']
            self.assertEqual(len(ids),len(set(ids)))
            self.assertEqual(set(ids),expected)
            foods=(await self.client.get('/foods', params={'q':query,'lang':lang,'offset':45,'limit':10})).json()
            self.assertEqual({f['bls_code'] for f in foods}, {'MIDDLE','END'})
            api=(await self.client.get('/bls/search', params={'q':query,'lang':lang,'offset':45,'limit':10})).json()
            self.assertEqual(api['total'],47);self.assertEqual(api['offset'],45);self.assertIsNone(api['next_offset'])
            self.assertEqual({f['bls_code'] for f in api['results']}, {'MIDDLE','END'})
        beyond=(await self.client.get('/search/bls',params={'q':'Salz','offset':1000})).json()
        self.assertEqual(beyond['results'],[]);self.assertIsNone(beyond['next_offset'])

    async def test_later_page_favorites_and_query_bound_learning(self):
        self.seed()
        favorite={'id':str(uuid4()),'version':0,'label':'Long salt food','entry':{'type':'item','bls_code':'MIDDLE','quantity':{'value':12,'unit':'g'}}}
        self.assertEqual((await self.client.post('/favorites',json=favorite)).status_code,201)
        page=(await self.client.get('/search/bls',params={'q':'Salz','offset':15,'limit':100})).json()
        selected=next(f for f in page['results'] if f['id']=='MIDDLE')
        self.assertTrue(selected['favorite']);self.assertEqual(selected['default_quantity'],{'value':12,'unit':'g'})
        proof={'id':str(uuid4()),'query':'Salz','lang':'de','token':selected['selection_token']}
        self.assertEqual((await self.client.post('/search/selections',json={**proof,'query':'Milk'})).status_code,422)
        self.assertEqual((await self.client.post('/search/selections',json=proof)).status_code,200)
        again=(await self.client.get('/search',params={'q':'Salz','remote':False})).json()
        self.assertEqual(again['results'][0]['id'],'MIDDLE')
        self.assertEqual((await self.client.get('/foods',params={'q':'Salz','limit':1})).json()[0]['bls_code'],'MIDDLE')
        synonym={'id':str(uuid4()),'version':0,'query':'Gewürz','lang':'de','bls_code':'OTHER'}
        self.assertEqual((await self.client.post('/food-search/synonyms',json=synonym)).status_code,201)
        alias=(await self.client.get('/search/bls',params={'q':'gewurz'})).json()
        self.assertEqual(alias['total'],1);self.assertEqual(alias['results'][0]['id'],'OTHER')

    async def test_first_bls_page_cannot_be_hidden_by_other_sources(self):
        self.seed()
        with main.db() as c:
            for i in range(70):
                own={'id':str(uuid4()),'version':0,'name_de':'Salz '+str(i),'name_en':'Salt '+str(i),'nutrients':{}}
                c.execute('INSERT INTO manual_ingredients VALUES(?,?)',(own['id'],json.dumps(own)))
        data=(await self.client.get('/search',params={'q':'salz','remote':False})).json()
        self.assertEqual(len([r for r in data['results'] if r['source']=='bls']),15)
        self.assertEqual(data['bls']['next_offset'],15)

    async def test_paged_validation_literal_matching_and_auth(self):
        self.seed()
        self.assertEqual((await self.client.get('/search/bls',params={'q':'salt'},headers={'Authorization':'bad'})).status_code,401)
        for params in [{'q':'salt','offset':-1},{'q':'salt','limit':101},{'q':'salt','limit':0},{'q':'  '}]:
            self.assertEqual((await self.client.get('/search/bls',params=params)).status_code,422)
        for literal in ('%','_'):
            self.assertEqual((await self.client.get('/search/bls',params={'q':literal})).json()['total'],0)
        accents=(await self.client.get('/search/bls',params={'q':'kase'})).json()
        self.assertEqual(accents['results'][0]['id'],'OTHER')
