const fs=require('fs'),vm=require('vm'),assert=require('assert');
const elements=new Map(),listeners={},timers=new Map(),requests=[];let timerId=0;
function element(){return {children:[],textContent:'',value:'',hidden:false,disabled:false,append(...nodes){this.children.push(...nodes)},replaceChildren(...nodes){this.children=nodes},focus(){this.focused=true}};}
const $=id=>{if(!elements.has(id))elements.set(id,element());return elements.get(id)};
const context=vm.createContext({$,words:{en:{},de:{}},lang:'en',currentPage:'journal',formatNumber:String,
 t:key=>context.words[context.lang][key]||key,translate(){},document:{documentElement:{},createElement:element},
 window:{entryReturnPage:'journal',addEventListener(name,fn){listeners[name]=fn}},
 MutationObserver:class{observe(){}},entrySourceBadge:()=>element(),
 setTimeout:fn=>{timers.set(++timerId,fn);return timerId},clearTimeout:id=>timers.delete(id),
 api:(path)=>new Promise((resolve,reject)=>requests.push({path,resolve,reject}))});
const tick=()=>new Promise(resolve=>setImmediate(resolve));
const result=(name,total=1,offset=0)=>({entries:[{id:'one',type:'manual',food:{name_en:name,name_de:'Deutsch'},timestamp:'2020-01-01T12:00:00Z',status:'processed',health_status:'pending',quantity:{value:1.239,unit:'g'}}],total,offset,limit:50,next_offset:offset+50<total?offset+50:null});
function runTimer(){const [id,fn]=timers.entries().next().value;timers.delete(id);fn();}
function shownName(){return $('journalList').children[0].children[0].children[0].textContent;}
vm.runInContext(fs.readFileSync('app/static/journal.js','utf8'),context);
(async()=>{
 assert.equal(requests.length,1);requests[0].resolve(result('<img src=x onerror=alert(1)>',120));await tick();
 assert.equal(shownName(),'<img src=x onerror=alert(1)>');assert.equal($('journalPrevious').disabled,true);assert.equal($('journalNext').disabled,false);
 $('journalNext').onclick();assert.ok(requests[1].path.includes('offset=50'));requests[1].resolve(result('Page two',120,50));await tick();assert.equal($('journalCount').textContent,'51–51 of 120 entries');
 $('journalSearch').value='old %';$('journalSearch').oninput();runTimer();assert.ok(requests[2].path.includes('q=old%20%25'));
 $('journalSearch').value='new';$('journalSearch').oninput();runTimer();requests[3].resolve(result('New match'));await tick();requests[2].resolve(result('Stale match'));await tick();assert.equal(shownName(),'New match');
 $('journalRefresh').onclick();context.currentPage='entry';listeners['friss-page']({detail:'entry'});requests[4].resolve(result('Wrong page'));await tick();assert.equal($('journalList').children.length,0);
 context.currentPage='journal';listeners['friss-page']({detail:'journal'});assert.ok(requests[5].path.includes('q=new'));requests[5].resolve(result('Back to search'));await tick();assert.equal(shownName(),'Back to search');
 $('journalRefresh').onclick();listeners['friss-logout']();$('dashboard').hidden=true;requests[6].resolve(result('Private late response'));await tick();assert.equal($('journalList').children.length,0);assert.equal($('journalSearch').value,'');assert.equal($('journalCount').textContent,'');assert.equal(context.window.entryReturnPage,null);
 console.log('Journal UI: pagination, literal safe names, encoded search, stale query/page responses, return state and logout clearing passed');
})().catch(error=>{console.error(error);process.exitCode=1});
