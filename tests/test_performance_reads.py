import asyncio
from datetime import datetime
import json
import unittest
from unittest.mock import patch
from uuid import uuid4

import test_api as support
from app import main, entry_queries, alcohol


class FastReadTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = support.ApiTests.asyncSetUp
    asyncTearDown = support.ApiTests.asyncTearDown

    def insert(self, **fields):
        value = {'id': str(uuid4()), 'type': 'drink', 'drink': 'water', 'status': 'processed',
                 'health_status': 'pending', 'revision': 1, 'timestamp': '2020-01-01T12:00:00Z',
                 'quantity': {'value': 100, 'unit': 'ml'}, 'nutrients': {'dietaryWater': {'value': 100, 'unit': 'ml'}}, **fields}
        with main.db() as c:
            c.execute('INSERT INTO entries VALUES(?,?,?)', (value['id'], value['id'], json.dumps(value)))
        return value

    async def test_recipe_and_day_reads_do_not_decode_unrelated_history(self):
        for i in range(120):
            self.insert(description='UNRELATED_OLD_RECORD')
        recipe = {'id': str(uuid4()), 'name': 'Only ingredients', 'servings': 2}
        await self.client.post('/recipes', json=recipe)
        component = self.insert(recipe_id=recipe['id'], timestamp='2026-01-01T12:00:00Z')
        current = self.insert(timestamp='2026-01-01T13:00:00Z')
        original = json.loads
        decoded = []
        def loads(value, *args, **kwargs):
            if isinstance(value, str) and 'UNRELATED_OLD_RECORD' in value:
                decoded.append(value)
            return original(value, *args, **kwargs)
        with patch.object(json, 'loads', loads):
            full = await self.client.get('/recipes')
            compact = await self.client.get('/recipes?include_raw=false')
            daily = await self.client.get('/entries?start=2026-01-01T00:00:00Z&end=2026-01-02T00:00:00Z')
            summary = await self.client.get('/home-summary?start=2026-01-01T00:00:00Z&end=2026-01-02T00:00:00Z')
        self.assertEqual(decoded, [])
        self.assertEqual(full.status_code, 200)
        self.assertEqual(summary.status_code, 200)
        self.assertEqual([e['id'] for e in daily.json()], [current['id']])
        self.assertEqual(compact.json(), [{k: v for k, v in full.json()[0].items() if k not in ('raw_nutrients', 'raw_ingredients')}])
        self.assertEqual(compact.json()[0]['ingredients'][0]['id'], component['id'])

    async def test_exact_microseconds_offsets_and_legacy_timezone_filtering(self):
        start = datetime.fromisoformat('2026-01-02T00:00:00.000001+01:00')
        end = datetime.fromisoformat('2026-01-02T00:00:00.000003+01:00')
        before = self.insert(timestamp='2026-01-02T00:00:00+01:00')
        first = self.insert(timestamp=start.isoformat())
        second = self.insert(timestamp='2026-01-01T23:00:00.000002Z')
        last = self.insert(timestamp=end.isoformat())
        legacy = self.insert(timestamp='2026-01-02T00:00:30.000001+01:00:30')
        with main.db() as c:
            expected = [first['id'], second['id'], legacy['id']]
            self.assertEqual([e['id'] for e in entry_queries.diary(c, start, end)], expected)
        response = await self.client.get('/entries', params={'start': start.isoformat(), 'end': end.isoformat()})
        self.assertEqual([e['id'] for e in response.json()], list(reversed(expected)))

    async def test_bac_uses_all_historical_alcohol_with_exact_original_floats(self):
        profile = {'mass_kg': 80, 'distribution': .7, 'elimination_percent_per_hour': 0, 'absorption_per_hour': 1}
        records = [self.insert(drink='alcohol', ethanol_g=31.123456789012345), self.insert()]
        records.append(self.insert(recipe_id=str(uuid4()), drink='alcohol', ethanol_g=1000))
        now = datetime.fromisoformat('2026-01-01T12:00:00Z')
        with main.db() as c:
            projected = entry_queries.alcohol(c)
            full = entry_queries.alcohol(c, full=True)
        self.assertEqual(len(projected), 1)
        self.assertEqual(projected[0]['ethanol_g'], records[0]['ethanol_g'])
        self.assertEqual(alcohol.current(projected, profile, now), alcohol.current(records, profile, now))
        self.assertEqual(full, [records[0]])
        self.assertGreater(alcohol.current(projected, profile, now)['percent'], 0)
        self.insert(drink='alcohol', status='needs_review', ethanol_g=0)
        with main.db() as c:
            self.assertEqual(alcohol.current(entry_queries.alcohol(c), profile, now)['reason'], 'unresolved_alcohol')

    async def test_large_read_compression_and_zip_bypass(self):
        entry = self.insert(food={'name_de': 'Large source snapshot', 'raw': 'nutrition '*25000})
        response = await asyncio.wait_for(self.client.get('/entries'), timeout=5)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get('content-encoding'), 'gzip')
        self.assertIn('accept-encoding', response.headers.get('vary', '').lower())
        self.assertEqual(response.json(), [entry])
        self.assertLess(response.num_bytes_downloaded, len(response.content)/10)
        plain = await self.client.get('/entries', headers={'Accept-Encoding': 'identity'})
        self.assertNotIn('content-encoding', plain.headers)
        self.assertEqual(plain.json(), response.json())
        backup = await self.client.get('/backups/export')
        self.assertEqual(backup.status_code, 200)
        self.assertNotIn('content-encoding', backup.headers)
        self.assertEqual(backup.headers['content-type'], 'application/zip')
