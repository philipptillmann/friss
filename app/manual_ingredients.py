"""Own foods with per-100-g/ml nutrient units and unique barcode links."""
import json
from datetime import datetime,timezone
from typing import Literal
from uuid import UUID
from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field,model_validator
from . import fooddata_import,fddb_import
from .home import ALL_NUTRIENTS

NUTRIENTS={'dietary'+n for n in ALL_NUTRIENTS}|{'dietaryCaffeine'}
class Nutrient(BaseModel):
    value:float=Field(ge=0,allow_inf_nan=False)
    unit:Literal['kcal','g','mg','mcg','ml']

class SourceValue(BaseModel):
    name:str=Field(max_length=250)
    value:float|str|None
    unit:str=Field(max_length=32)

class CarbohydrateConversion(BaseModel):
    method:Literal['us_total_minus_fibre']
    status:Literal['converted','missing_fibre','invalid_fibre']
    total_g:float=Field(ge=0,allow_inf_nan=False)
    fibre_g:float|None=Field(default=None,ge=0,allow_inf_nan=False)
    result_g:float|None=Field(default=None,ge=0,allow_inf_nan=False)

class ImportSource(BaseModel):
    provider:Literal['FoodData Explorer','FDDB','Bakery']
    bakery_name:str|None=Field(default=None,max_length=100)
    url:str=Field(max_length=2000)
    imported_at:datetime
    basis_g:Literal[100]|None=100
    basis_ml:Literal[100]|None=None
    values:list[SourceValue]=Field(max_length=1000)
    carbohydrate_conversion:CarbohydrateConversion|None=None
    @model_validator(mode='after')
    def valid(self):
        if self.provider=='Bakery':
            from .bakery import source_url
            self.url=source_url(self.url)
            self.bakery_name=(self.bakery_name or '').strip()
            if not self.bakery_name:raise ValueError('Bakery name required')
            if self.basis_g!=100 or self.basis_ml is not None:raise ValueError('Bakery nutrition requires per 100 g')
        else:self.url=(fddb_import if self.provider=='FDDB' else fooddata_import).canonical_url(self.url)
        if (self.basis_g is None)==(self.basis_ml is None):raise ValueError('Exactly one source basis required')
        if self.imported_at.utcoffset() is None:raise ValueError('Import timestamp requires timezone')
        return self

class ManualEdit(BaseModel):
    name_de:str=Field(min_length=1,max_length=200)
    name_en:str=Field(default='',max_length=200)
    basis_unit:Literal['g','ml']='g'
    notes:str=Field(default='',max_length=10000)
    nutrients:dict[str,Nutrient]
    source:ImportSource|None=None
    ethanol_g_per100:float|None=Field(default=None,ge=0,le=100,allow_inf_nan=False)
    version:int=Field(ge=0)
    barcodes:list[str]=Field(default_factory=list,max_length=50)
    @model_validator(mode='after')
    def valid(self):
        if self.source and self.source.basis_ml and 'basis_unit' not in self.model_fields_set:self.basis_unit='ml'
        if self.source and self.source.provider=='Bakery' and self.basis_unit!='g':raise ValueError('Bakery nutrition requires per 100 g')
        if len(set(self.barcodes))!=len(self.barcodes):raise ValueError('Duplicate barcode')
        if any(not b.isascii() or not b.isdigit() or not 8<=len(b)<=14 for b in self.barcodes):raise ValueError('Barcodes need 8–14 digits; preserve leading zeros')
        self.name_de=self.name_de.strip();self.name_en=self.name_en.strip() or self.name_de
        if not self.name_de:raise ValueError('Name required')
        if not self.nutrients and self.ethanol_g_per100 is None:raise ValueError('Enter at least one nutrient')
        for key,n in self.nutrients.items():
            if key not in NUTRIENTS:raise ValueError('Unknown nutrition identifier')
            allowed={'kcal'} if key=='dietaryEnergyConsumed' else {'g','ml'} if key=='dietaryWater' else {'g','mg','mcg'}
            if n.unit not in allowed:raise ValueError('Invalid nutrient unit')
        return self

class ManualCorrection(ManualEdit):
    amend_existing:bool=False

class Manual(ManualEdit):
    id:UUID

def load(db,id):
    with db() as c:row=c.execute('SELECT payload FROM manual_ingredients WHERE id=?',(str(id),)).fetchone()
    if not row:raise HTTPException(404,'Manual ingredient not found')
    return json.loads(row['payload'])

def find_barcode(c,barcode):
    for row in c.execute('SELECT payload FROM manual_ingredients'):
        item=json.loads(row['payload'])
        if barcode in item.get('barcodes',[]):return item
    return None

def check_barcodes(c,value):
    source=value.get('source') or {}
    if source.get('provider')=='Bakery':
        for row in c.execute('SELECT payload FROM manual_ingredients'):
            other=json.loads(row['payload'])
            if other['id']!=value['id'] and (other.get('source') or {}).get('provider')=='Bakery' and other['source'].get('url')==source['url']:
                raise HTTPException(409,'This bakery product is already saved; edit or refresh the existing product')
    for code in value.get('barcodes',[]):
        linked=find_barcode(c,code)
        if linked and linked['id']!=value['id']:raise HTTPException(409,'Barcode '+code+' already belongs to '+linked['name_de'])

def install(app,db,auth,amend=None):
    @app.get('/barcodes/{barcode}',dependencies=[Depends(auth)])
    async def barcode_lookup(barcode:str):
        if not barcode.isascii() or not barcode.isdigit() or not 8<=len(barcode)<=14:raise HTTPException(422,'Barcode needs 8–14 digits')
        with db() as c:food=find_barcode(c,barcode)
        return {'barcode':barcode,'source':'manual' if food else 'off','food':food}
    @app.get('/manual-ingredients/schema',dependencies=[Depends(auth)])
    async def schema():
        macros={'dietaryProtein','dietaryCarbohydrates','dietaryFiber','dietarySugar','dietaryFatTotal','dietaryFatSaturated','dietaryFatMonounsaturated','dietaryFatPolyunsaturated'}
        micro={'dietaryVitaminA','dietaryVitaminD','dietaryVitaminK','dietaryVitaminB12','dietaryFolate','dietaryBiotin','dietaryChromium','dietaryIodine','dietaryMolybdenum','dietarySelenium'}
        return [{'key':key,'unit':'kcal' if key=='dietaryEnergyConsumed' else 'ml' if key=='dietaryWater' else 'g' if key in macros else 'mcg' if key in micro else 'mg','units':['kcal'] if key=='dietaryEnergyConsumed' else ['ml','g'] if key=='dietaryWater' else ['g','mg','mcg']} for key in sorted(NUTRIENTS)]
    @app.get('/manual-ingredients',dependencies=[Depends(auth)])
    async def listing():
        with db() as c:return [json.loads(r['payload']) for r in c.execute('SELECT payload FROM manual_ingredients ORDER BY rowid DESC')]
    @app.post('/manual-ingredients',status_code=201,dependencies=[Depends(auth)])
    async def add(body:Manual):
        value=body.model_dump(mode='json')
        if value['version']!=0:raise HTTPException(422,'New ingredient requires version 0')
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT payload FROM manual_ingredients WHERE id=?',(str(body.id),)).fetchone()
            if row:
                old=json.loads(row['payload'])
                if any(old.get(k,[] if k=='barcodes' else None)!=v for k,v in value.items()):raise HTTPException(409,'ID already used')
                return old
            check_barcodes(c,value)
            value['updated_at']=datetime.now(timezone.utc).isoformat()
            c.execute('INSERT INTO manual_ingredients VALUES(?,?)',(value['id'],json.dumps(value)))
        return value
    @app.put('/manual-ingredients/{id}',dependencies=[Depends(auth)])
    async def edit(id:UUID,body:ManualCorrection):
        value=body.model_dump(mode='json',exclude={'amend_existing'})
        counts={'amended_entries':0,'amended_direct_entries':0,'amended_recipe_entries':0}
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT payload FROM manual_ingredients WHERE id=?',(str(id),)).fetchone()
            if not row:raise HTTPException(404,'Manual ingredient not found')
            old=json.loads(row['payload'])
            if 'barcodes' not in body.model_fields_set:value['barcodes']=old.get('barcodes',[])
            if old['version']!=body.version:raise HTTPException(409,'Ingredient changed; reload first')
            value.update(id=str(id),version=body.version+1,updated_at=datetime.now(timezone.utc).isoformat())
            check_barcodes(c,value)
            if body.amend_existing:
                if amend is None:raise HTTPException(503,'Retrospective correction unavailable')
                counts=await amend(c,value)
            c.execute('UPDATE manual_ingredients SET payload=? WHERE id=?',(json.dumps(value),str(id)))
        return {**value,**counts}
    @app.delete('/manual-ingredients/{id}',dependencies=[Depends(auth)])
    async def remove(id:UUID,version:int):
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT payload FROM manual_ingredients WHERE id=?',(str(id),)).fetchone()
            if not row:raise HTTPException(404,'Manual ingredient not found')
            if json.loads(row['payload'])['version']!=version:raise HTTPException(409,'Ingredient changed; reload first')
            c.execute('DELETE FROM manual_ingredients WHERE id=?',(str(id),))
        return {'deleted':True}
