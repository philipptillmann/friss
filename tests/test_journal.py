import json
import unittest
from uuid import uuid4

import test_api as support
from app import main


class AllDatesJournalTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = support.ApiTests.asyncSetUp
    asyncTearDown = support.ApiTests.asyncTearDown

    def insert(self, **fields):
        entry = {'id': str(uuid4()), 'type': 'text', 'timestamp': '2020-01-01T12:00:00Z',
                 'description': 'Old meal', 'status': 'needs_review', 'health_status': 'pending',
                 'revision': 1, 'quantity': None, 'nutrients': {}, **fields}
        with main.db() as connection:
            connection.execute('INSERT INTO entries VALUES(?,?,?)', (entry['id'], entry['id'], json.dumps(entry)))
        return entry

    async def test_all_dates_paginate_beyond_1000_and_exclude_recipe_ingredients(self):
        oldest = self.insert(description='Ancient breakfast')
        with main.db() as connection:
            for i in range(1005):
                entry = {**oldest, 'id': str(uuid4()), 'description': 'Recent meal', 'timestamp': '2026-11-28T12:00:00Z'}
                connection.execute('INSERT INTO entries VALUES(?,?,?)', (entry['id'], entry['id'], json.dumps(entry)))
        self.insert(description='Recipe definition only', recipe_id=str(uuid4()))
        seen = set()
        offset = 0
        while True:
            result = (await self.client.get('/journal/entries', params={'limit': 100, 'offset': offset})).json()
            self.assertEqual(result['total'], 1006)
            ids = {entry['id'] for entry in result['entries']}
            self.assertFalse(seen & ids)
            seen |= ids
            if result['next_offset'] is None:
                self.assertEqual(result['entries'][-1]['id'], oldest['id'])
                break
            offset = result['next_offset']
        self.assertEqual(len(seen), 1006)
        search = (await self.client.get('/journal/entries?q=ancient')).json()
        self.assertEqual([entry['id'] for entry in search['entries']], [oldest['id']])

    async def test_search_names_notes_barcodes_literal_characters_and_chronological_order(self):
        old = self.insert(food={'name_de': 'Müsli Äpfel', 'name_en': 'Apple cereal'},
                          import_context={'original_message': 'Breakfast during flight'},
                          timestamp='2026-11-28T12:00:00+02:00')
        new = self.insert(type='barcode', description='100% _ special', barcode='4316268448871',
                          food={'product_name': '<script>alert(1)</script>'},
                          timestamp='2026-11-28T10:30:00Z')
        for query, expected in [('APFEL MUSLI', old), ('cereal apple', old), ('flight', old),
                                ('4316268448871', new), ('100%', new), ('_', new)]:
            result = (await self.client.get('/journal/entries', params={'q': query})).json()
            self.assertEqual([entry['id'] for entry in result['entries']], [expected['id']], query)
        all_entries = (await self.client.get('/journal/entries')).json()['entries']
        self.assertEqual([entry['id'] for entry in all_entries], [new['id'], old['id']])
        self.assertEqual((await self.client.get('/journal/entries?q=no-such-food')).json()['total'], 0)

    async def test_edit_delete_reflected_auth_validation_and_small_snapshot(self):
        entry = self.insert(type='manual', food={'name_de': 'Lunch', 'nutrients': {'huge': 'private raw data'}},
                            nutrients={'dietaryEnergyConsumed': {'value': 123, 'unit': 'kcal'},
                                       'dietaryProtein': {'value': 5, 'unit': 'g'}},
                            status='processed', notes='my note')
        result = (await self.client.get('/journal/entries?q=note')).json()
        self.assertEqual(result['entries'][0]['nutrients'], {'dietaryEnergyConsumed': {'value': 123, 'unit': 'kcal'}})
        self.assertNotIn('nutrients', result['entries'][0]['food'])
        updated = await self.client.patch('/entries/'+entry['id']+'/time', json={'timestamp': '2019-01-01T10:00:00Z'})
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual((await self.client.get('/journal/entries')).json()['entries'][0]['timestamp'], '2019-01-01T10:00:00+00:00')
        await self.client.delete('/entries/'+entry['id'])
        empty = (await self.client.get('/journal/entries?offset=100')).json()
        self.assertEqual((empty['total'], empty['offset'], empty['entries']), (0, 0, []))
        for query in ['limit=0', 'limit=101', 'offset=-1', 'q='+'x'*201]:
            self.assertEqual((await self.client.get('/journal/entries?'+query)).status_code, 422)
        self.assertEqual((await self.client.get('/journal/entries', headers={'Authorization': 'Bearer wrong'})).status_code, 401)

    async def test_paging_clamps_after_deletions_and_whitespace_search(self):
        for i in range(4):
            self.insert(description=f'Lunch {i}')
        page = (await self.client.get('/journal/entries?limit=3&offset=99&q=%20%20')).json()
        self.assertEqual((page['total'], page['offset'], len(page['entries']), page['next_offset']), (4, 3, 1, None))
