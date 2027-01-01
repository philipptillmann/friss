"""Read-only, paginated search of the complete consumed-food diary."""
import json

from fastapi import Depends, Query

from . import home, nutrient_policy


def searchable(payload, normalize):
    entry = json.loads(payload)
    food = entry.get('food') or {}
    context = entry.get('import_context') or {}
    recipe = entry.get('recipe_snapshot') or {}
    values = [entry.get(key) for key in ('description', 'notes', 'barcode', 'bls_code')]
    values += [food.get(key) for key in ('name_de', 'name_en', 'product_name', 'bls_code')]
    values += [context.get(key) for key in ('title', 'notes', 'original_message')]
    values += [recipe.get('name'), (entry.get('source') or {}).get('provider')]
    return normalize(' '.join(value for value in values if isinstance(value, str)))


def brief(entry, missing_as_zero):
    entry = home.interpreted_entry(entry, missing_as_zero)
    keys = ('id', 'type', 'timestamp', 'description', 'barcode', 'drink', 'quantity',
            'status', 'health_status', 'reason', 'bls_code', 'manual_id', 'source',
            'off_nutrition_empty', 'bls_name_import', 'recipe_import_pending', 'revision', 'recipe_version')
    result = {key: entry[key] for key in keys if key in entry}
    food = entry.get('food') or {}
    result['food'] = {key: food[key] for key in ('name_de', 'name_en', 'product_name', 'bls_code') if key in food}
    result['nutrients'] = {key: value for key, value in entry.get('nutrients', {}).items() if key == 'dietaryEnergyConsumed'}
    if entry.get('imported_nutrition') is not None:
        result['imported_nutrition'] = True
    if entry.get('recipe_snapshot'):
        snapshot = entry['recipe_snapshot']
        result['recipe_snapshot'] = {key: snapshot[key] for key in ('id', 'category') if key in snapshot}
    return result


def install(app, db, auth, normalize):
    @app.get('/journal/entries', dependencies=[Depends(auth)])
    async def search(q: str = Query(default='', max_length=200),
                     limit: int = Query(default=50, ge=1, le=100),
                     offset: int = Query(default=0, ge=0, le=1_000_000_000)):
        terms = normalize(q).split()
        where = "coalesce(json_extract(payload, '$.recipe_id'), '') = ''"
        parameters = []
        for term in terms:
            where += ' AND instr(friss_journal_text(payload), ?) > 0'
            parameters.append(term)
        missing_as_zero = nutrient_policy.enabled(db)
        with db() as connection:
            connection.create_function('friss_journal_text', 1, lambda value: searchable(value, normalize), deterministic=True)
            # Keep the total and this page consistent if another request changes data.
            connection.execute('BEGIN')
            total = connection.execute('SELECT count(*) FROM entries WHERE ' + where, parameters).fetchone()[0]
            offset = min(offset, ((total - 1) // limit) * limit) if total else 0
            rows = connection.execute(
                'SELECT payload FROM entries WHERE ' + where +
                " ORDER BY julianday(json_extract(payload, '$.timestamp')) DESC, rowid DESC LIMIT ? OFFSET ?",
                [*parameters, limit, offset]).fetchall()
        return {'entries': [brief(json.loads(row['payload']), missing_as_zero) for row in rows],
                'total': total, 'offset': offset, 'limit': limit,
                'next_offset': offset + limit if offset + limit < total else None}
