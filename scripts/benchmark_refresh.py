"""Synthetic local refresh benchmark. Never opens the user's Friss data directory.

Run with the project's Python dependencies installed:
    python3 scripts/benchmark_refresh.py
"""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
import time
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import httpx
from app import main


async def benchmark():
    with tempfile.TemporaryDirectory(prefix='friss-benchmark-') as directory:
        main.DATA = Path(directory)
        main.KEY = 'synthetic-benchmark-' + 'x'*32
        async with main.lifespan(main.app):
            nutrients = {'dietaryEnergyConsumed': {'value': 200, 'unit': 'kcal'},
                         'dietaryProtein': {'value': 10, 'unit': 'g'},
                         'dietaryCarbohydrates': {'value': 25, 'unit': 'g'},
                         'dietaryFatTotal': {'value': 6, 'unit': 'g'}}
            template = {'type': 'manual', 'manual_id': str(uuid4()), 'status': 'processed',
                        'health_status': 'pending', 'revision': 1, 'timestamp': '2020-01-01T12:00:00Z',
                        'quantity': {'value': 100, 'unit': 'g'}, 'nutrients': nutrients,
                        'food': {'name_de': 'Test food', 'name_en': 'Test food'}, 'source': {'provider': 'Manual'},
                        'manual_snapshot': {'name_de': 'Test food', 'name_en': 'Test food', 'version': 0,
                                            'notes': 'source '*400, 'basis_unit': 'g', 'nutrients': nutrients}}
            with main.db() as connection:
                for index in range(12000):
                    entry = {**template, 'id': str(uuid4()),
                             'timestamp': '2026-12-14T12:00:00Z' if index >= 11985 else template['timestamp']}
                    connection.execute('INSERT INTO entries VALUES(?,?,?)', (entry['id'], entry['id'], json.dumps(entry)))
                for index in range(40):
                    recipe = main.Recipe(id=uuid4(), name='Recipe '+str(index), servings=4, finished_weight_g=800).model_dump(mode='json')
                    connection.execute('INSERT INTO recipes VALUES(?,?)', (recipe['id'], json.dumps(recipe)))
                    for _ in range(8):
                        entry = {**template, 'id': str(uuid4()), 'recipe_id': recipe['id']}
                        connection.execute('INSERT INTO entries VALUES(?,?,?)', (entry['id'], entry['id'], json.dumps(entry)))
            paths = ['/home-summary?start=2026-12-14T00:00:00Z&end=2026-12-15T00:00:00Z', '/recipes',
                     '/entries?limit=1000&start=2026-12-14T00:00:00Z&end=2026-12-15T00:00:00Z']
            if 'include_raw' in main.recipes.__annotations__:
                paths.append('/recipes?include_raw=false')
            timings = {}
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url='http://benchmark',
                                         headers={'Authorization': 'Bearer '+main.KEY}) as client:
                for path in paths:
                    started = time.perf_counter()
                    response = await asyncio.wait_for(client.get(path), timeout=120)
                    response.raise_for_status()
                    timings[path] = {'seconds': round(time.perf_counter()-started, 4),
                                     'decoded_bytes': len(response.content), 'encoded_bytes': response.num_bytes_downloaded}
            print(json.dumps({'entries': 12320, 'recipes': 40, 'timings': timings}, indent=2))


if __name__ == '__main__':
    asyncio.run(benchmark())
