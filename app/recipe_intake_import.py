"""One JSON handoff saves an editable BLS recipe and its consumed portion."""
import hashlib
import json
import math
from datetime import datetime
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from . import recipe_versions
from .bls_name_import import name_index, name_key
from .json_import import MAX_BYTES, immutable


class BundleIngredient(BaseModel):
    model_config = ConfigDict(extra='forbid')
    bls_name: str | None = Field(default=None, min_length=1, max_length=1000)
    bls_code: str | None = Field(default=None, min_length=1, max_length=100)
    grams: float = Field(gt=0, allow_inf_nan=False, strict=True)
    notes: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def reference(self):
        if (self.bls_name is None) == (self.bls_code is None):
            raise ValueError('Provide exactly one of bls_name or bls_code')
        value = self.bls_name if self.bls_name is not None else self.bls_code
        value.encode('utf-8');self.notes.encode('utf-8')
        if not value.strip():raise ValueError('BLS reference must not be blank')
        return self


def finite(values):
    if any(not math.isfinite(value) for value in values):
        raise HTTPException(422, 'Amounts are too large to calculate')


def install(app, db, auth, Entry, process, details, make_entry, RecipeFields, RecipeIntake, data_dir):
    class RecipeSpec(RecipeFields):
        model_config = ConfigDict(extra='forbid')
        ingredients: list[BundleIngredient] = Field(min_length=1, max_length=100)

        @model_validator(mode='after')
        def title(self):
            self.name = self.name.strip()
            self.name.encode('utf-8');self.notes.encode('utf-8')
            if not self.name:raise ValueError('Recipe name required')
            return self

    class IntakeSpec(BaseModel):
        model_config = ConfigDict(extra='forbid')
        timestamp: datetime
        finished_at: datetime | None = None
        amount: float = Field(gt=0, allow_inf_nan=False, strict=True)
        unit: Literal['portion', 'fraction', 'g', 'ml'] = 'portion'

        @model_validator(mode='after')
        def valid(self):
            RecipeIntake(id=UUID(int=0), **self.model_dump())
            return self

    class Bundle(BaseModel):
        model_config = ConfigDict(extra='forbid')
        recipe: RecipeSpec
        intake: IntakeSpec
        original_message: str = Field(default='', max_length=10000)

        @model_validator(mode='after')
        def basis(self):
            self.original_message.encode('utf-8')
            if self.intake.unit == 'g' and not self.recipe.finished_weight_g:
                raise ValueError('Set finished_weight_g before logging grams')
            if self.intake.unit == 'ml' and not self.recipe.finished_volume_ml:
                raise ValueError('Set finished_volume_ml before logging ml')
            return self

    @app.post('/bls/recipe-intake-import', status_code=201, dependencies=[Depends(auth)])
    async def create(body: Bundle, request: Request):
        raw = await request.body()
        if len(raw) > MAX_BYTES:raise HTTPException(413, 'Recipe intake import exceeds 256 KiB')
        def unique(pairs):
            out = {}
            for key, value in pairs:
                if key in out:raise ValueError('Duplicate JSON key: '+key)
                out[key] = value
            return out
        try:
            json.loads(raw, object_pairs_hook=unique)
            original = raw.decode('utf-8')
        except (ValueError, UnicodeError) as exc:
            raise HTTPException(422, 'Invalid JSON: '+str(exc)[:200])
        canonical = json.dumps(body.model_dump(mode='json'), sort_keys=True, ensure_ascii=False, allow_nan=False)
        fingerprint = hashlib.sha256(canonical.encode()).hexdigest()
        batch_id = uuid5(NAMESPACE_URL, 'friss-recipe-intake-import:'+fingerprint)
        recipe_id, entry_id = uuid5(batch_id, 'recipe'), uuid5(batch_id, 'intake')
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            old = c.execute('SELECT fingerprint,payload FROM json_import_batches WHERE id=?', (str(batch_id),)).fetchone()
            if old:
                if old['fingerprint'] != fingerprint:raise HTTPException(409, 'Import ID already used')
                saved=json.loads(old['payload'])
                if saved.get('status')=='undone':raise HTTPException(409, 'This import was undone; it cannot be replayed')
                return saved
            if c.execute('SELECT 1 FROM recipes WHERE id=?', (str(recipe_id),)).fetchone():raise HTTPException(409, 'Recipe ID already used')
            recipe = {'id': str(recipe_id), **body.recipe.model_dump(mode='json', exclude={'ingredients'})}
            recipe.update(import_source={'provider': 'BLS recipe/intake JSON', 'original_message': body.original_message,
                                         'timestamp': body.intake.timestamp.isoformat()}, import_request_fingerprint=fingerprint)
            names, prepared, unresolved = name_index(c), [], []
            for index, item in enumerate(body.recipe.ingredients):
                requested = item.bls_name if item.bls_name is not None else item.bls_code
                if item.bls_code is not None:
                    codes = {item.bls_code} if c.execute('SELECT 1 FROM foods WHERE code=?', (item.bls_code,)).fetchone() else set()
                else:codes = names.get(name_key(item.bls_name), set())
                match = 'matched' if len(codes) == 1 else 'ambiguous' if codes else 'not_found'
                code = next(iter(codes)) if len(codes) == 1 else None
                native = Entry(id=uuid5(batch_id, 'ingredient:'+str(index)), type='item' if code else 'text',
                               recipe_id=recipe_id, timestamp=body.intake.timestamp, description=requested.strip(),
                               bls_code=code, quantity={'value': item.grams, 'unit': 'g'}, capture_method='json_import').model_dump(mode='json')
                e = {**native, 'health_status': 'pending', 'revision': 1,
                     'bls_name_import': {'requested_name': requested, 'match_status': match, 'candidate_count': len(codes)},
                     'import_context': {'batch_id': str(batch_id), 'method': 'recipe_intake_import', 'title': recipe['name'],
                                        'original_message': body.original_message, 'notes': item.notes, 'original_name': requested}}
                if code:
                    await process(e);finite(n['value'] for n in e['nutrients'].values())
                else:
                    e.update(status='needs_review', nutrients={}, warnings=[], source={'provider': 'BLS name import'},
                             reason='Exact BLS reference needs a confirmed food selection')
                    unresolved.append({'id': e['id'], 'bls_reference': requested, 'match_status': match})
                prepared.append((native, e))
            # Everything below is in one transaction, including immutable version capture.
            c.execute('INSERT INTO recipes VALUES(?,?)', (str(recipe_id), json.dumps(recipe)))
            for native, e in prepared:
                digest = hashlib.sha256(json.dumps(native, sort_keys=True).encode()).hexdigest()
                c.execute('INSERT INTO entries VALUES(?,?,?)', (e['id'], digest, json.dumps(e)))
            r = details(recipe, ingredients=[e for _, e in prepared], connection=c)
            finite([n['value'] for n in r['raw_nutrients'].values()] + [r['ethanol_g'], r['drinking_water_ml']])
            intake = RecipeIntake(id=entry_id, **body.intake.model_dump())
            if r['status'] == 'ready':
                meal = make_entry(r, intake, connection=c)
                meal['recipe_import_pending'] = False
            else:
                snapshot = {**{k:v for k,v in r.items() if k not in ('raw_ingredients','raw_nutrients','version_info')},
                            'ingredients': r['raw_ingredients'], 'nutrients': r['raw_nutrients']}
                snapshot = recipe_versions.capture(c, snapshot)
                version = snapshot['recipe_version']
                meal = {'id': str(entry_id), 'type': 'recipe', 'timestamp': body.intake.timestamp.isoformat(),
                        'finished_at': body.intake.finished_at.isoformat() if body.intake.finished_at else None,
                        'description': recipe['name'], 'quantity': {'value': intake.amount, 'unit': intake.unit},
                        'status': 'needs_review', 'health_status': 'pending', 'revision': 1, 'recipe_import_pending': True,
                        'recipe_snapshot': snapshot, 'recipe_version': version,
                        'source': {'provider': 'Recipe', 'recipe_id': str(recipe_id), 'recipe_version': version},
                        'nutrients': {}, 'warnings': ['Resolve the recipe ingredients, then save and correct existing entries'],
                        'reason': 'Imported recipe needs review before its intake can be calculated'}
            finite([n['value'] for n in meal['nutrients'].values()] + [meal.get(k, 0) for k in ('ethanol_g','drinking_water_ml')])
            meal['import_context'] = {'batch_id': str(batch_id), 'method': 'recipe_intake_import', 'original_message': body.original_message}
            c.execute('INSERT INTO entries VALUES(?,?,?)', (str(entry_id), fingerprint, json.dumps(meal)))
            result = {'id': str(batch_id), 'kind': 'recipe_intake_import', 'status': 'completed', 'recipe_id': str(recipe_id),
                      'entry_id': str(entry_id), 'timestamp': meal['timestamp'], 'name': recipe['name'], 'intake_status': meal['status'],
                      'recipe_version': meal['recipe_version'], 'recipe_fingerprint': recipe_versions.fingerprint(r), 'ingredients': len(prepared), 'unresolved': unresolved,
                      'pending': meal['status'] != 'processed'}
            immutable(data_dir()/'originals'/f'recipe-intake-import-{batch_id}.json', original)
            for native, e in prepared:
                immutable(data_dir()/'originals'/f"{e['id']}.json", json.dumps({**native, 'bls_name_import': e['bls_name_import'], 'import_context': e['import_context']}, sort_keys=True, ensure_ascii=False))
            immutable(data_dir()/'originals'/f'{entry_id}.json', canonical)
            c.execute('INSERT INTO json_import_batches VALUES(?,?,?,?,?)', (str(batch_id), fingerprint, json.dumps(result), '', 0))
        return result
