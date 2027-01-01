const fs=require('fs'),vm=require('vm'),assert=require('assert');
const elements=new Map(),listeners={};
function element(){return {value:'',hidden:false,disabled:false,textContent:'',children:[],append(...items){this.children.push(...items)},replaceChildren(...items){this.children=items},setAttribute(name,value){this[name]=value}}}
const $=id=>{if(!elements.has(id))elements.set(id,element());return elements.get(id)};
let mode='failure',requests=[],finish,refreshFailure=false;
const response={count:2,matched:1,unmatched:1,needs_review:1,first_timestamp:'2027-01-01T12:00:00Z',entries:[{id:'one',timestamp:'2027-01-01T12:00:00Z',grams:100,bls_name:'Whole milk',match_status:'matched'},{id:'two',timestamp:'2027-01-01T13:00:00Z',grams:20,bls_name:'Typo',match_status:'not_found'}]};
const context=vm.createContext({$,words:{en:{},de:{}},lang:'en',t:k=>k,TextEncoder,Date,currentPage:'meals',formatNumber:String,localDate:()=> '2027-01-01',document:{createElement:element,documentElement:{}},MutationObserver:class{observe(){}},window:{addEventListener:(name,fn)=>listeners[name]=fn},navigator:{clipboard:{writeText:async()=>{}}},confirm:()=>true,translate(){},refresh:async()=>{if(refreshFailure)throw Error('Refresh failed')},api:async(path,options)=>{requests.push({path,body:options.body});if(mode==='failure')throw Error('Lost response');if(mode==='pending')return new Promise(resolve=>finish=resolve);return response;}});
vm.runInContext(fs.readFileSync('app/static/bls-name-import.js','utf8'),context);
(async()=>{
 $('blsNameTemplate').onclick();const sample=JSON.parse($('blsNameRaw').value);assert.equal(sample.entries.length,2);assert.deepEqual(Object.keys(sample.entries[0]).sort(),['bls_name','grams','timestamp']);
 const raw=JSON.stringify(sample);$('blsNameRaw').value=raw;await $('blsNameImportForm').onsubmit({preventDefault(){}});assert.equal($('blsNameRaw').disabled,true);assert.equal($('blsNameSubmit').disabled,false);
 // Retrying keeps the exact request even if the textarea is changed programmatically.
 $('blsNameRaw').value='changed';mode='success';await $('blsNameImportForm').onsubmit({preventDefault(){}});assert.equal(requests[0].body,requests[1].body);assert.equal($('blsNameResults').children.length,2);assert.equal($('blsNameResults').children[1].children[1].textContent,'!');assert.equal($('day').value,'2027-01-01');assert.equal($('blsNameRaw').value,'');
 refreshFailure=true;$('blsNameRaw').value=raw;await $('blsNameImportForm').onsubmit({preventDefault(){}});assert(!$('blsNameStatus').textContent.includes('blsNameUncertain'),'A confirmed save followed by refresh failure is still saved');assert.equal($('blsNameRaw').disabled,false);refreshFailure=false;
 mode='pending';$('blsNameRaw').value=raw;const late=$('blsNameImportForm').onsubmit({preventDefault(){}});await $('blsNameImportForm').onsubmit({preventDefault(){}});assert.equal(requests.length,4,'block double submits');listeners['friss-logout']();finish(response);await late;assert.equal($('blsNameResults').children.length,0);assert.equal($('blsNameRaw').value,'');
 let read;mode='success';$('blsNameFile').files=[{size:100,text:()=>new Promise(resolve=>read=resolve)}];const file=$('blsNameFile').onchange();$('blsNameRaw').value='new typing';$('blsNameRaw').oninput();read(raw);await file;assert.equal($('blsNameRaw').value,'new typing');
 // The common source tag supplies the same warning in Meals, Journal, audit and details.
 const source=fs.readFileSync('app/static/app.js','utf8');const c=vm.createContext({document:{createElement:element},t:k=>k,recipeRows:[],location:{hash:''}});vm.runInContext(source.slice(source.indexOf('// Shared source badges'),source.indexOf('// End shared source badges')),c);
 const unresolved={id:'two',type:'text',source:{provider:'BLS name import'},bls_name_import:{match_status:'not_found'}};
 c.entry=unresolved;const badge=vm.runInContext('entrySourceBadge(entry)',c);assert.equal(badge.children[1].textContent,'!');badge.children[1].onclick({preventDefault(){},stopPropagation(){}});assert.equal(c.location.hash,'entry/two');
 c.entry={...unresolved,bls_code:'MILK',source:{provider:'BLS'}};assert.equal(vm.runInContext('blsNameUnresolved(entry)',c),false);assert.equal(vm.runInContext('entrySourceBadge(entry)',c).className,'sourceBadge source-bls');
 // Correcting identity without changing visible time must retain imported microseconds.
 Object.assign(context,{editing:'two',attempt:null,selected:{source:'bls',id:'MILK'},reusedVia:null,uuid:()=> 'unused',recipePage:()=>false,captureAmountUnit:()=> 'g',message(){},reset(){context.attempt=null;}});
 $('kind').value='item';$('amount').value='20';$('time').value='2027-01-01T12:30:00.123Z';$('time').blsNameTimestamp='2027-01-01T12:30:00.123456+00:00';$('entryFinish').value='';
 vm.runInContext(source.slice(source.indexOf("$('entryForm').onsubmit="),source.indexOf("$('day').value=localDate")),context);
 await $('entryForm').onsubmit({preventDefault(){}});assert.equal(JSON.parse(requests.at(-1).body).timestamp,'2027-01-01T12:30:00.123456+00:00');
 $('time').value='2027-01-01T12:31:00.123Z';await $('entryForm').onsubmit({preventDefault(){}});assert.equal(JSON.parse(requests.at(-1).body).timestamp,'2027-01-01T12:31:00.123Z');
 console.log('Direct BLS-name import UI: minimal template, stable retry, warnings/correction, confirmed-save refresh failure, stale upload/logout and duplicate submit passed');
})().catch(error=>{console.error(error);process.exitCode=1});
