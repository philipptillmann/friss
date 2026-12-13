"""Immutable, numbered recipe content; working definitions remain editable."""
import copy
from datetime import datetime, timezone
import hashlib
import json
from uuid import UUID

from fastapi import Depends, HTTPException

FIELDS = {'name': '', 'category': 'food', 'servings': 1, 'finished_weight_g': None,
          'finished_volume_ml': None, 'alcohol_abv': None, 'notes': '',
          'added_water_ml': 0, 'added_caffeine_mg': 0, 'added_ethanol_g': 0}
IGNORED = {'timestamp', 'finished_at', 'original_timestamp', 'health_status', 'export_token',
           'revision', 'version', 'recipe_version', 'version_info', 'updated_at', 'imported_at',
           'warnings', 'reason', 'status', 'copied_from', 'assumed_zero_nutrients'}


def clean(value):
    if isinstance(value, dict):
        return {key: (content(item) if key == 'recipe_snapshot' else clean(item))
                for key, item in value.items() if key not in IGNORED}
    if isinstance(value, list):
        return [clean(item) for item in value]
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return value


def content(snapshot):
    ingredients = snapshot.get('raw_ingredients', snapshot.get('ingredients', []))
    return {**{key: clean(snapshot.get(key, default)) for key, default in FIELDS.items()},
            'ingredients': [clean(item) for item in sorted(ingredients, key=lambda item: item['id'])]}


def fingerprint(snapshot):
    value={'content':content(snapshot),'nutrients':clean(snapshot.get('raw_nutrients',snapshot.get('nutrients',{}))),
           'ethanol_g':clean(snapshot.get('ethanol_g',0)),'drinking_water_ml':clean(snapshot.get('drinking_water_ml',0)),
           'health_blocked':snapshot.get('health_blocked',False)}
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     allow_nan=False).encode()).hexdigest()


def describe(connection, snapshot):
    digest = fingerprint(snapshot)
    head = snapshot.get('recipe_version', 1)
    rows = connection.execute('SELECT version,fingerprint FROM recipe_versions WHERE recipe_id=? ORDER BY version DESC',
                              (snapshot['id'],)).fetchall()
    for row in rows:
        if row['version'] >= head and row['fingerprint'] == digest:
            return {'version': row['version'], 'frozen': True}
    return {'version': rows[0]['version'] + 1 if rows else 1, 'frozen': False}


def get(connection, recipe_id, version):
    row = connection.execute('SELECT payload FROM recipe_versions WHERE recipe_id=? AND version=?',
                             (str(recipe_id), version)).fetchone()
    if not row:
        raise HTTPException(404, 'Recipe version not found')
    return json.loads(row['payload'])


def details(snapshot):
    """Rehydrate frozen raw totals without consulting today's recipe/food data."""
    return {**snapshot, 'raw_nutrients': snapshot['nutrients'],
            'raw_ingredients': snapshot['ingredients']}


def capture(connection, snapshot, depth=0):
    if depth > 8:
        raise HTTPException(422, 'Recipe nesting is limited to 8 levels')
    snapshot = copy.deepcopy(snapshot)
    snapshot.pop('version_info', None)
    snapshot.pop('raw_nutrients', None)
    snapshot.pop('raw_ingredients', None)
    for entry in snapshot.get('ingredients', []):
        if entry.get('recipe_snapshot'):
            child = capture(connection, entry['recipe_snapshot'], depth + 1)
            entry['recipe_snapshot'] = child
            entry['recipe_version'] = child['recipe_version']
            entry.setdefault('source', {})['recipe_version'] = child['recipe_version']
    digest = fingerprint(snapshot)
    requested = snapshot.get('recipe_version')
    row = connection.execute('SELECT version,payload FROM recipe_versions WHERE recipe_id=? AND version=? AND fingerprint=?',
                             (snapshot['id'], requested, digest)).fetchone() if requested else None
    current = connection.execute('SELECT payload FROM recipes WHERE id=?', (snapshot['id'],)).fetchone()
    recipe = json.loads(current['payload']) if current else None
    head = recipe.get('recipe_version', 1) if recipe else 1
    if not row:
        # A correction or late planned meal may already have archived this new
        # content. Do not duplicate it, but a deliberate revert below the head
        # becomes a new version instead of silently moving the head backwards.
        row = connection.execute('SELECT version,payload FROM recipe_versions WHERE recipe_id=? AND fingerprint=? AND version>=? ORDER BY version DESC LIMIT 1',
                                 (snapshot['id'], digest, head)).fetchone()
    if row:
        snapshot = json.loads(row['payload'])
        version = row['version']
    else:
        version = connection.execute('SELECT coalesce(max(version),0)+1 FROM recipe_versions WHERE recipe_id=?', (snapshot['id'],)).fetchone()[0]
        if requested and not connection.execute('SELECT 1 FROM recipe_versions WHERE recipe_id=? AND version=?',(snapshot['id'],requested)).fetchone():
            version=requested
        snapshot['recipe_version'] = version
        connection.execute('INSERT INTO recipe_versions VALUES(?,?,?,?,?)',
                           (snapshot['id'], version, digest, json.dumps(snapshot, ensure_ascii=False), datetime.now(timezone.utc).isoformat()))
    if recipe and version >= head:
        ingredients = [json.loads(row['payload']) for row in connection.execute(
            "SELECT payload FROM entries WHERE json_extract(payload,'$.recipe_id')=?", (snapshot['id'],))]
        if content({**recipe, 'ingredients': ingredients}) == content(snapshot):
            recipe['recipe_version'] = version
            connection.execute('UPDATE recipes SET payload=? WHERE id=?', (json.dumps(recipe), recipe['id']))
    return snapshot


def pin(connection,entry):
    snapshot=capture(connection,entry['recipe_snapshot'])
    def label(original,frozen):
        original['recipe_version']=frozen['recipe_version']
        children={item['id']:item for item in frozen.get('ingredients',[]) if item.get('recipe_snapshot')}
        for item in original.get('ingredients',[]):
            if item.get('recipe_snapshot') and item['id'] in children:
                child=children[item['id']]
                item['recipe_version']=child['recipe_version']
                item.setdefault('source',{})['recipe_version']=child['recipe_version']
                label(item['recipe_snapshot'],child['recipe_snapshot'])
    # Migration adds labels without replacing per-entry capture metadata or
    # changing any previously stored values/ingredient ordering.
    label(entry['recipe_snapshot'],snapshot)
    entry['recipe_version']=snapshot['recipe_version']
    entry.setdefault('source',{})['recipe_version']=snapshot['recipe_version']
    return entry


def migrate(connection):
    """Recover existing history from actual meal snapshots, never from guesses."""
    for row in connection.execute("SELECT id,payload FROM entries WHERE json_extract(payload,'$.type')='recipe' AND coalesce(json_extract(payload,'$.recipe_id'),'')='' ORDER BY rowid").fetchall():
        entry = json.loads(row['payload'])
        if not entry.get('recipe_snapshot'):
            continue
        if not entry.get('recipe_version') or not connection.execute('SELECT 1 FROM recipe_versions WHERE recipe_id=? AND version=?',(entry['recipe_snapshot']['id'],entry.get('recipe_version'))).fetchone():
            pin(connection,entry)
            connection.execute('UPDATE entries SET payload=? WHERE id=?', (json.dumps(entry), row['id']))


def install(app, db, auth, load_recipe, recipe_details):
    @app.get('/recipes/{id}/versions', dependencies=[Depends(auth)])
    async def history(id: UUID):
        recipe = recipe_details(load_recipe(id))
        with db() as connection:
            versions = []
            for row in connection.execute('SELECT version,created_at,payload FROM recipe_versions WHERE recipe_id=? ORDER BY version DESC', (str(id),)):
                snapshot = json.loads(row['payload'])
                versions.append({'version': row['version'], 'created_at': row['created_at'],
                                 'name': snapshot['name'], 'servings': snapshot['servings'],
                                 'ingredients': len(snapshot['ingredients'])})
        return {'recipe_id': str(id), 'current': recipe['version_info'], 'versions': versions}

    @app.get('/recipes/{id}/versions/{version}', dependencies=[Depends(auth)])
    async def version(id: UUID, version: int):
        with db() as connection:
            return get(connection, id, version)
