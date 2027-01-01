"""Previewed, import-scoped removal without touching unrelated later work."""
import hashlib
import json
from datetime import datetime, timezone
from uuid import UUID
from fastapi import Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from . import recipe_versions
from .json_import import immutable


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


class Undo(BaseModel):
    model_config=ConfigDict(extra='forbid')
    token:str=Field(pattern=r'^[a-f0-9]{64}$')


def install(app, db, auth, details, data_dir):
    def receipt(c, id):
        row=c.execute('SELECT payload FROM json_import_batches WHERE id=?',(str(id),)).fetchone()
        if not row:raise HTTPException(404,'Import not found')
        saved=json.loads(row['payload'])
        if saved.get('status') not in ('completed','undone'):raise HTTPException(409,'Import is still being processed')
        if not isinstance(saved.get('entry_ids'),list) and not saved.get('entry_id'):raise HTTPException(422,'This import has no removable entry batch')
        return saved

    def plan(c,id):
        saved=receipt(c,id)
        if saved['status']=='undone':return {'id':str(id),'status':'undone',**saved['undo']},None
        ids=saved.get('entry_ids') or [saved['entry_id']]
        entries=[];skipped=[]
        for entry_id in ids:
            row=c.execute('SELECT payload FROM entries WHERE id=?',(entry_id,)).fetchone()
            if not row:continue
            e=json.loads(row['payload'])
            if e.get('import_context',{}).get('batch_id')!=str(id):skipped.append(entry_id);continue
            entries.append(e)
        recipe=None;children=[];prefs=None;buttons=[];action='none';reason=None;later=0;plans=0
        if saved.get('kind')=='recipe_intake_import':
            row=c.execute('SELECT payload FROM recipes WHERE id=?',(saved['recipe_id'],)).fetchone()
            if row:
                recipe=json.loads(row['payload'])
                children=[json.loads(r['payload']) for r in c.execute("SELECT payload FROM entries WHERE json_extract(payload,'$.recipe_id')=?",(recipe['id'],))]
                current=details(recipe,ingredients=children,connection=c)
                own_ids={e['id'] for e in entries}
                later=sum(r['id'] not in own_ids for r in c.execute("SELECT id FROM entries WHERE json_extract(payload,'$.source.recipe_id')=?",(recipe['id'],)))
                plans=c.execute("SELECT count(*) FROM planning_records WHERE kind='plan' AND json_extract(payload,'$.recipe_id')=?",(recipe['id'],)).fetchone()[0]
                expected=saved.get('recipe_fingerprint')
                if not expected or recipe_versions.fingerprint(current)!=expected:action,reason='keep','modified'
                elif later or plans:action,reason='keep','used_elsewhere'
                else:action='delete'
                if action=='delete':
                    entries.extend(children)
                    row=c.execute('SELECT payload FROM preferences WHERE id=1').fetchone()
                    if row:
                        prefs=json.loads(row['payload'])
                        buttons=[b['id'] for b in prefs['buttons'] if b['entry'].get('type')=='recipe' and b['entry'].get('recipe_id')==recipe['id']]
            else:action='missing'
        # Only the planned entries/definition are removed. Changed definitions,
        # later diary uses, nested uses and saved plans remain independent.
        claimed=any(e['health_status']=='claimed' for e in entries)
        state={'saved':saved,'entries':entries,'recipe':recipe,'children':children,'action':action,'reason':reason,
               'later':later,'plans':plans,'prefs':prefs,'buttons':buttons,'skipped':skipped}
        public={'id':str(id),'status':'completed','token':digest(state),'can_undo':not claimed,'active_health_claim':claimed,
                'diary_count':sum(not e.get('recipe_id') for e in entries),'ingredient_count':sum(bool(e.get('recipe_id')) for e in entries),
                'entries':[{'id':e['id'],'name':e.get('description') or (e.get('food') or {}).get('name_de') or e.get('barcode') or e['type'],
                            'timestamp':e['timestamp'],'quantity':e.get('quantity'),'ingredient':bool(e.get('recipe_id'))} for e in entries],
                'recipe_id':recipe['id'] if recipe else saved.get('recipe_id'),'recipe_name':recipe['name'] if recipe else None,
                'recipe_action':action,'keep_reason':reason,'later_uses':later,'plans':plans,'removed_buttons':len(buttons),
                'skipped_entries':len(skipped),'health_correction_required':any(e['health_status']!='pending' for e in entries)}
        return public,state

    @app.get('/imports',dependencies=[Depends(auth)])
    async def history(limit:int=Query(default=20,ge=1,le=100),offset:int=Query(default=0,ge=0,le=1_000_000_000)):
        where="json_extract(payload,'$.status') IN ('completed','undone') AND (json_type(payload,'$.entry_ids')='array' OR json_type(payload,'$.entry_id')='text')"
        with db() as c:
            c.execute('BEGIN')
            total=c.execute('SELECT count(*) FROM json_import_batches WHERE '+where).fetchone()[0]
            rows=c.execute('SELECT id,payload FROM json_import_batches WHERE '+where+' ORDER BY rowid DESC LIMIT ? OFFSET ?',(limit,offset)).fetchall()
            result=[]
            for row in rows:
                saved=json.loads(row['payload']);ids=saved.get('entry_ids') or [saved['entry_id']]
                first=c.execute('SELECT payload FROM entries WHERE id=?',(ids[0],)).fetchone() if ids else None
                entry=json.loads(first['payload']) if first else {}
                title=saved.get('name') or entry.get('import_context',{}).get('title') or entry.get('description')
                result.append({'id':row['id'],'kind':saved.get('kind','json_import'),'status':saved['status'],
                               'name':title,'timestamp':saved.get('timestamp') or saved.get('first_timestamp') or entry.get('timestamp'),
                               'count':len(ids),'recipe_id':saved.get('recipe_id'),'undo':saved.get('undo')})
        return {'imports':result,'total':total,'offset':offset,'next_offset':offset+limit if offset+limit<total else None}

    @app.get('/imports/{id}/undo-preview',dependencies=[Depends(auth)])
    async def preview(id:UUID):
        with db() as c:
            c.execute('BEGIN');return plan(c,id)[0]

    @app.post('/imports/{id}/undo',dependencies=[Depends(auth)])
    async def undo(id:UUID,body:Undo):
        with db() as c:
            c.execute('BEGIN IMMEDIATE');preview,state=plan(c,id)
            if preview['status']=='undone':return preview
            if preview['token']!=body.token:raise HTTPException(409,'Import or related data changed; reload the undo preview before confirming')
            if not preview['can_undo']:raise HTTPException(409,'Health export in progress; finish or release it before undoing')
            archive={key:state[key] for key in ('saved','entries','recipe','children','action','buttons')}
            immutable(data_dir()/'originals'/f'import-undo-{id}-{body.token[:12]}.json',json.dumps(archive,sort_keys=True,ensure_ascii=False))
            c.executemany('DELETE FROM entries WHERE id=?',[(e['id'],) for e in state['entries']])
            if state['action']=='delete':
                recipe=state['recipe'];c.execute('DELETE FROM recipes WHERE id=?',(recipe['id'],))
                if state['buttons']:
                    prefs=state['prefs'];prefs['buttons']=[b for b in prefs['buttons'] if b['id'] not in state['buttons']];prefs['version']+=1
                    c.execute('UPDATE preferences SET payload=? WHERE id=1',(json.dumps(prefs),))
                    c.executemany('DELETE FROM button_images WHERE id=?',[(key,) for key in state['buttons']])
            result={key:preview[key] for key in ('diary_count','ingredient_count','recipe_id','recipe_name','recipe_action','keep_reason','removed_buttons','skipped_entries','health_correction_required')}
            result['undone_at']=datetime.now(timezone.utc).isoformat()
            first=next(iter(state['entries']),{})
            saved={**state['saved'],'status':'undone','undo':result}
            if not saved.get('name'):saved['name']=first.get('import_context',{}).get('title') or first.get('description')
            if not saved.get('first_timestamp'):saved['first_timestamp']=first.get('timestamp')
            c.execute('UPDATE json_import_batches SET payload=?,lease=0 WHERE id=?',(json.dumps(saved),str(id)))
        return {'id':str(id),'status':'undone',**result}
