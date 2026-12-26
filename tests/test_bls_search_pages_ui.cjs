const fs=require('fs'),vm=require('vm'),assert=require('assert');
const elements=new Map(),listeners={},timers=[];
function element(){return {value:'',hidden:false,disabled:false,textContent:'',children:[],append(...items){this.children.push(...items)},replaceChildren(...items){this.children=items},setAttribute(){},addEventListener(){},focus(){},scrollIntoView(){this.scrolled=true},click(){return this.onclick?.()}}}
const $=id=>{if(!elements.has(id))elements.set(id,element());return elements.get(id)};
const food=i=>({source:'bls',id:'B'+i,label:i===35?'Long food with Speisesalz inside':'Salz '+i,selection_token:'proof'+i,favorite:i===35});
const initial={results:Array.from({length:15},(_,i)=>food(i)),bls:{total:50,offset:0,next_offset:15},warnings:[]};
let calls=[],remoteResolve,pageResolve,deferPage=false,failPage=false;
const context=vm.createContext({$,words:{de:{},en:{}},lang:'en',editing:null,attempt:null,selected:null,reusedVia:null,recipePage:()=>false,currentPage:'meals',activeRecipe:'',location:{hash:''},Event,
 t:key=>key==='blsSearchCount'?'BLS {loaded}/{total}':key,document:{createElement:element,documentElement:{}},MutationObserver:class{observe(){}},window:{addEventListener:(name,fn)=>listeners[name]=fn},clearTimeout(){timers.length=0},setTimeout:fn=>{timers.push(fn)},
 api:async(path,options)=>{calls.push({path,body:options?.body?JSON.parse(options.body):null});if(path.startsWith('/search/bls?')){if(failPage)throw Error('Offline');if(deferPage)return new Promise(resolve=>pageResolve=resolve);const offset=Number(new URL('http://test'+path).searchParams.get('offset'));const count=Math.min(30,50-offset);return {results:Array.from({length:count},(_,i)=>food(offset+i)),total:50,offset,next_offset:offset+count<50?offset+count:null};}if(path.includes('remote=true'))return new Promise(resolve=>remoteResolve=resolve);if(path.startsWith('/search?'))return initial;return {};},
 uuid:()=> 'selection-id',kindChange(){},renderMealRecipeChoices(){},updateMealRecipeInfo(){},captureAmountUnit:()=> 'g',message(){},translate(){},useReusable(){},showPage(){},sourceLabel:()=> 'BLS',sourceBadge:()=> element()});
vm.runInContext(fs.readFileSync('app/static/unified-search.js','utf8'),context);
const tick=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 $('kind').value='item';$('search').value='salz';$('search').oninput();await tick();
 assert.equal($('blsSearchCount').textContent,'BLS 15/50');assert.equal($('blsSearchMore').hidden,false);
 const remote=timers[0]();await $('blsSearchMore').click();assert.equal($('results').children.length,45);assert.equal($('blsSearchCount').textContent,'BLS 45/50');assert.equal($('results').children[15].scrolled,true);
 remoteResolve({...initial,results:[...initial.results,{source:'off',id:'barcode',label:'OFF salt'}]});await remote;
 assert.equal($('results').children.length,46,'late remote must keep additional BLS pages');assert.equal($('blsSearchCount').textContent,'BLS 45/50');
 await $('blsSearchMore').click();assert.equal($('results').children.length,51);assert.equal($('blsSearchMore').hidden,true);assert.equal($('blsSearchCount').textContent,'BLS 50/50');
 const long=$('results').children.find(button=>button.children[1]?.textContent==='Long food with Speisesalz inside');assert(long);assert.equal(long.children[2].textContent,'★');long.click();await tick();
 assert.equal(context.selected.id,'B35');assert.equal(calls.find(c=>c.path==='/search/selections').body.query,'salz');assert.equal(calls.find(c=>c.path==='/search/selections').body.token,'proof35');assert.equal($('blsSearchMore').hidden,true);
 $('search').oninput();await tick();failPage=true;await $('blsSearchMore').click();assert.equal($('results').children.length,15);assert.equal($('blsSearchMore').disabled,false);failPage=false;
 deferPage=true;const late=$('blsSearchMore').click();await $('blsSearchMore').click();assert.equal(calls.filter(c=>c.path.includes('/search/bls?')).length,4,'double click must not send a second page');
 $('search').value='cheese';$('search').oninput();await tick();pageResolve({results:[food(35)],total:50,offset:15,next_offset:45});await late;assert.equal($('results').children.length,15,'old-query page discarded');
 const logout=$('blsSearchMore').click();$('dashboard').hidden=true;listeners['friss-logout']();pageResolve({results:[food(35)],total:50,offset:15,next_offset:45});await logout;assert.equal($('results').children.length,0);assert.equal($('blsSearchCount').hidden,true);
 console.log('BLS pagination UI: counts, all substring pages, remote merge, favorite/learning, retry and stale query/logout guards passed');
})().catch(error=>{console.error(error);process.exitCode=1});
