"""Direct diary batches by exact BLS name; never guess unresolved identities."""
import hashlib
import json
import math
from datetime import datetime
import unicodedata
from uuid import NAMESPACE_URL, uuid5

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from . import nutrient_policy
from .json_import import MAX_BYTES, immutable


def name_key(value):
    return unicodedata.normalize('NFC', value).strip().casefold()


def name_index(connection):
    names = {}
    for row in connection.execute("SELECT code,json_extract(payload,'$.name_de') AS de,json_extract(payload,'$.name_en') AS en FROM foods"):
        for name in (row['de'], row['en']):
            if isinstance(name, str) and name.strip():
                names.setdefault(name_key(name), set()).add(row['code'])
    return names


class NamedEntry(BaseModel):
    model_config = ConfigDict(extra='forbid')
    timestamp: datetime
    grams: float = Field(gt=0, allow_inf_nan=False, strict=True)
    bls_name: str = Field(min_length=1, max_length=1000)

    @model_validator(mode='after')
    def valid(self):
        if self.timestamp.utcoffset() is None:
            raise ValueError('timestamp requires a timezone offset')
        self.bls_name.encode('utf-8')
        if not self.bls_name.strip():
            raise ValueError('bls_name must not be blank')
        return self


class NamedBatch(BaseModel):
    model_config = ConfigDict(extra='forbid')
    entries: list[NamedEntry] = Field(min_length=1, max_length=100)


def install(app, db, auth, Entry, process, data_dir):
    @app.post('/bls/name-import', status_code=201, dependencies=[Depends(auth)])
    async def direct(body: NamedBatch, request: Request):
        raw = await request.body()
        if len(raw) > MAX_BYTES:
            raise HTTPException(413, 'BLS name import exceeds 256 KiB')
        def unique(pairs):
            value = {}
            for key, item in pairs:
                if key in value:raise ValueError('Duplicate JSON key: '+key)
                value[key] = item
            return value
        try:
            json.loads(raw, object_pairs_hook=unique)
            original = raw.decode('utf-8')
        except (ValueError, UnicodeError) as exc:
            raise HTTPException(422, 'Invalid JSON: '+str(exc)[:200])
        canonical = json.dumps(body.model_dump(mode='json'), sort_keys=True, ensure_ascii=False, allow_nan=False)
        fingerprint = hashlib.sha256(canonical.encode()).hexdigest()
        batch_id = uuid5(NAMESPACE_URL, 'friss-bls-name-import:'+fingerprint)
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            old = c.execute('SELECT fingerprint,payload FROM json_import_batches WHERE id=?', (str(batch_id),)).fetchone()
            if old:
                if old['fingerprint'] != fingerprint:raise HTTPException(409, 'Import ID already used')
                saved=json.loads(old['payload'])
                if saved.get('status')=='undone':raise HTTPException(409, 'This import was undone; it cannot be replayed')
                return saved
            # Select names only: build a deduplicated bilingual map once per batch.
            names = name_index(c)
            prepared = []
            for index, item in enumerate(body.entries):
                codes = names.get(name_key(item.bls_name), set())
                status = 'matched' if len(codes) == 1 else 'ambiguous' if codes else 'not_found'
                code = next(iter(codes)) if len(codes) == 1 else None
                native = Entry(id=uuid5(batch_id, str(index)), type='item' if code else 'text', timestamp=item.timestamp,
                               description=item.bls_name.strip(), quantity={'value': item.grams, 'unit': 'g'},
                               bls_code=code, capture_method='json_import').model_dump(mode='json')
                entry = {**native, 'health_status': 'pending', 'revision': 1,
                         'bls_name_import': {'requested_name': item.bls_name, 'match_status': status, 'candidate_count': len(codes)},
                         'import_context': {'batch_id': str(batch_id), 'index': index, 'method': 'bls_name_import', 'original_name': item.bls_name}}
                if code:
                    await process(entry)
                    if any(not math.isfinite(n['value']) for n in entry.get('nutrients',{}).values()):
                        raise HTTPException(422, 'Gram amount is too large to calculate')
                else:
                    entry.update(status='needs_review', nutrients={}, warnings=[], source={'provider': 'BLS name import'},
                                 reason='BLS name matches multiple foods; select the intended food' if codes else 'Exact BLS name not found; select the intended food')
                prepared.append((native, entry))
            missing_as_zero = nutrient_policy.enabled(connection=c)
            result = {'id': str(batch_id), 'kind': 'bls_name_import', 'status': 'completed', 'count': len(prepared),
                      'matched': sum(e['bls_name_import']['match_status'] == 'matched' for _, e in prepared),
                      'unmatched': sum(e['bls_name_import']['match_status'] != 'matched' for _, e in prepared),
                      'needs_review': sum(not nutrient_policy.ready(e) if missing_as_zero else e['status'] != 'processed' for _, e in prepared),
                      'first_timestamp': prepared[0][1]['timestamp'], 'entry_ids': [e['id'] for _, e in prepared],
                      'entries': [{'id': e['id'], 'timestamp': e['timestamp'], 'grams': e['quantity']['value'],
                                   'bls_name': e['bls_name_import']['requested_name'], 'match_status': e['bls_name_import']['match_status'],
                                   'bls_code': e.get('bls_code'), 'status': e['status']} for _, e in prepared]}
            immutable(data_dir()/'originals'/f'bls-name-import-{batch_id}.json', original)
            for native, entry in prepared:
                source = json.dumps({**native, 'bls_name_import': entry['bls_name_import'], 'import_context': entry['import_context']}, sort_keys=True, ensure_ascii=False)
                immutable(data_dir()/'originals'/f"{entry['id']}.json", source)
                digest = hashlib.sha256(json.dumps(native, sort_keys=True).encode()).hexdigest()
                c.execute('INSERT INTO entries VALUES(?,?,?)', (entry['id'], digest, json.dumps(entry)))
            c.execute('INSERT INTO json_import_batches VALUES(?,?,?,?,?)', (str(batch_id), fingerprint, json.dumps(result), '', 0))
        return result
