const fs=require('fs'),vm=require('vm'),assert=require('assert');
const elements=new Map(),listeners={};
function element(){return {hidden:false,disabled:false,open:false,textContent:'',children:[],append(...items){this.children.push(...items)},replaceChildren(...items){this.children=items},setAttribute(){},addEventListener(name,fn){this[name]=fn},showModal(){this.open=true},close(){this.open=false}}}
const $=id=>{if(!elements.has(id))elements.set(id,element());return elements.get(id)};
let requests=[],delayPreview=false,resolvePreview,delayHistory=false,resolveHistory,failUndo=false,refreshes=0;
const preview={id:'batch',status:'completed',token:'a'.repeat(64),can_undo:true,diary_count:1,ingredient_count:2,removed_buttons:0,recipe_action:'delete',recipe_name:'Soup',entries:[{name:'Soup',timestamp:'2027-01-01T12:00:00Z',quantity:{value:1,unit:'portion'}}]};
const context=vm.createContext({$,words:{en:{},de:{}},lang:'en',t:k=>k,formatNumber:String,currentPage:'meals',document:{createElement:element,documentElement:{}},window:{addEventListener:(name,fn)=>listeners[name]=fn},MutationObserver:class{observe(){}},translate(){},message(){},refresh:async()=>{refreshes++},api:async(path,options)=>{requests.push({path,body:options?.body?JSON.parse(options.body):null});if(path.includes('undo-preview'))return delayPreview?new Promise(resolve=>resolvePreview=resolve):preview;if(path.endsWith('/undo')){if(failUndo)throw Error('Network failed');return {id:'batch',status:'undone',health_correction_required:false}}if(path.startsWith('/imports?'))return delayHistory?new Promise(resolve=>resolveHistory=resolve):{imports:[{id:'batch',kind:'recipe_intake_import',status:'completed',name:'Soup',timestamp:'2027-01-01T12:00:00Z',count:1}],total:1,next_offset:null};throw Error(path);}});
vm.runInContext(fs.readFileSync('app/static/import-undo.js','utf8'),context);
(async()=>{
 listeners['friss-import-completed']({detail:{id:'batch',kind:'recipe_intake_import'}});assert.equal($('recipeLogUndo').hidden,false);
 await vm.runInContext('showImportUndo("batch")',context);assert.equal(requests.length,1);assert.equal(requests[0].body,null,'opening the preview does not delete anything');assert.equal($('importUndoConfirm').disabled,false);
 $('importUndoClose').onclick();assert.equal(requests.length,1,'closing is cancellation');
 await vm.runInContext('showImportUndo("batch")',context);failUndo=true;await $('importUndoConfirm').onclick();assert.equal($('importUndoConfirm').disabled,true,'failure requires a fresh preview');assert($('importUndoStatus').textContent.includes('Network failed'));
 failUndo=false;await $('importUndoReload').onclick();await $('importUndoConfirm').onclick();assert.equal(requests.filter(r=>r.path.endsWith('/undo')).at(-1).body.token,'a'.repeat(64));assert.equal(refreshes,1);assert.equal($('recipeLogUndo').hidden,true);
 // A response arriving after cancellation cannot enable a hidden confirmation.
 delayPreview=true;const late=vm.runInContext('showImportUndo("batch")',context);$('importUndoClose').onclick();resolvePreview(preview);await late;assert.equal($('importUndoConfirm').disabled,true);delayPreview=false;
 // A completed removal discovered after a lost response still refreshes the diary.
 preview.status='undone';await vm.runInContext('showImportUndo("batch")',context);assert.equal(refreshes,2);assert.equal($('importUndoConfirm').disabled,true);
 $('importHistory').open=true;delayHistory=true;const history=$('importHistoryRefresh').onclick();listeners['friss-logout']();resolveHistory({imports:[{id:'secret',status:'completed'}],total:1,next_offset:null});await history;await new Promise(resolve=>setImmediate(resolve));assert.equal($('importHistoryList').children.length,0);assert.equal($('recipeLogUndo').hidden,true);
 console.log('Import undo UI: preview/confirmation separation, cancel, token-bound removal, failure reload, completed retry and stale history/logout guards passed');
})().catch(error=>{console.error(error);process.exitCode=1});
