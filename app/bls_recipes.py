"""Atomic saved recipes from validated local BLS references."""
import hashlib
import json
from datetime import datetime
from typing import Literal
from uuid import NAMESPACE_URL, uuid5

from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .json_import import MAX_BYTES, immutable


class BLSRecipeItem(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    bls_code: str = Field(min_length=1, max_length=100)
    grams: float = Field(gt=0, allow_inf_nan=False, strict=True)
    name: str | None = Field(default=None, min_length=1, max_length=1000)
    notes: str = Field(default='', max_length=2000)


class BLSRecipe(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(min_length=1, max_length=200)
    timestamp: datetime
    servings: float = Field(default=1, gt=0, allow_inf_nan=False, strict=True)
    category: Literal['food', 'drink'] = 'food'
    finished_weight_g: float | None = Field(default=None, gt=0, allow_inf_nan=False, strict=True)
    finished_volume_ml: float | None = Field(default=None, gt=0, allow_inf_nan=False, strict=True)
    notes: str = Field(default='', max_length=10000)
    original_message: str = Field(default='', max_length=10000)
    items: list[BLSRecipeItem] = Field(min_length=1, max_length=100)

    @model_validator(mode='after')
    def valid(self):
        self.name = self.name.strip()
        if not self.name:
            raise ValueError('Recipe name required')
        if self.timestamp.utcoffset() is None:
            raise ValueError('Timestamp requires timezone offset')
        return self


def install(app, db, auth, Entry, process, details, data_dir, Recipe):
    @app.post('/bls/recipes', status_code=201, dependencies=[Depends(auth)])
    async def create(body: BLSRecipe):
        payload = body.model_dump(mode='json')
        text = json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if len(text.encode()) > MAX_BYTES:
            raise HTTPException(413, 'BLS recipe exceeds 256 KiB')
        fingerprint = hashlib.sha256(text.encode()).hexdigest()
        recipe_id = uuid5(NAMESPACE_URL, 'friss-bls-recipe:'+fingerprint)
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            previous = c.execute('SELECT recipe_id FROM bls_recipe_requests WHERE fingerprint=?', (fingerprint,)).fetchone()
            if previous:
                saved = c.execute('SELECT payload FROM recipes WHERE id=?', (previous['recipe_id'],)).fetchone()
                if not saved:
                    raise HTTPException(409, 'The recipe created by this request was deleted; use a new timestamp to create it again')
                return {**details(json.loads(saved['payload']), connection=c), 'saved': True, 'created': False, 'diary_logged': False}
            if c.execute('SELECT 1 FROM recipes WHERE id=?', (str(recipe_id),)).fetchone():
                raise HTTPException(409, 'Recipe ID already used')
            foods = []
            # Validate the entire batch before processing or writing any files.
            for index, item in enumerate(body.items):
                row = c.execute('SELECT payload FROM foods WHERE code=?', (item.bls_code,)).fetchone()
                if not row:
                    raise HTTPException(422, f'items[{index}]: unknown BLS code {item.bls_code}; search /bls/search first')
                food = json.loads(row['payload'])
                if item.name is not None and item.name not in (food['name_de'].strip(), food['name_en'].strip()):
                    raise HTTPException(422, f'items[{index}]: name does not match BLS code {item.bls_code}; copy name or name_de/name_en from /bls/search, or omit name')
                foods.append(food)
            recipe = Recipe(id=recipe_id, name=body.name, servings=body.servings, category=body.category,
                            finished_weight_g=body.finished_weight_g, finished_volume_ml=body.finished_volume_ml,
                            notes=body.notes).model_dump(mode='json')
            recipe['import_source'] = {'provider': 'BLS API', 'original_message': body.original_message,
                                       'timestamp': payload['timestamp']}
            recipe['import_request_fingerprint'] = fingerprint
            prepared = []
            for index, (item, food) in enumerate(zip(body.items, foods)):
                native = Entry(id=uuid5(recipe_id, str(index)), type='item', recipe_id=recipe_id,
                               timestamp=body.timestamp, bls_code=item.bls_code, description=food['name_de'],
                               quantity={'value': item.grams, 'unit': 'g'}).model_dump(mode='json')
                entry = {**native, 'status': 'unprocessed', 'health_status': 'pending', 'revision': 1,
                         'import_context': {'title': body.name, 'original_message': body.original_message, 'notes': item.notes, 'method': 'bls_recipe_api'}}
                # Explicit local BLS references cannot invoke an external food service.
                await process(entry)
                prepared.append((native, entry))
            result = details(recipe, ingredients=[e for _, e in prepared], connection=c)
            immutable(data_dir()/'originals'/f'bls-recipe-{recipe_id}.json', text)
            for native, entry in prepared:
                if c.execute('SELECT 1 FROM entries WHERE id=?', (entry['id'],)).fetchone():
                    raise HTTPException(409, 'Ingredient ID already used')
                raw = json.dumps({**native, 'import_context': entry['import_context']}, sort_keys=True, ensure_ascii=False)
                immutable(data_dir()/'originals'/f"{entry['id']}.json", raw)
                digest = hashlib.sha256(json.dumps(native, sort_keys=True).encode()).hexdigest()
                c.execute('INSERT INTO entries VALUES(?,?,?)', (entry['id'], digest, json.dumps(entry)))
            c.execute('INSERT INTO recipes VALUES(?,?)', (str(recipe_id), json.dumps(recipe)))
            c.execute('INSERT INTO bls_recipe_requests VALUES(?,?)', (fingerprint, str(recipe_id)))
        return {**result, 'saved': True, 'created': True, 'diary_logged': False}
