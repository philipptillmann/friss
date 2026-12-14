const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync('app/static/app.js','utf8');
const code=source.slice(source.indexOf('let refreshSequence='),source.indexOf('\nfunction nutrient('));
const els={day:{value:'2026-12-14'},dashboard:{hidden:false}},requests=[],homes=[],events=[],messages=[];let renders=0;
const context=vm.createContext({$:id=>els[id],rows:['old'],recipeRows:['old'],Date,encodeURIComponent,Event,
 loadHome:()=>new Promise(resolve=>homes.push(resolve)),api:path=>new Promise((resolve,reject)=>requests.push({path,resolve,reject})),
 renderRecipes(){},render(){renders++},window:{dispatchEvent:event=>events.push(event.type)},message:value=>messages.push(value),t:key=>key});
vm.runInContext(code,context);const tick=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 const first=vm.runInContext('refresh()',context);assert.equal(homes.length,1);assert.equal(requests.length,2,'recipes and diary start while Home is still loading');assert.equal(requests[0].path,'/recipes?include_raw=false');
 requests[0].resolve(['recipes1']);requests[1].resolve(['entry1']);await tick();assert.deepEqual(context.rows,['old'],'keep old display until the refresh completes');homes[0]();await first;assert.equal(context.rows[0],'entry1');
 const slow=vm.runInContext('refresh()',context),latest=vm.runInContext('refresh()',context);
 requests[4].resolve(['recipes3']);requests[5].resolve(['entry3']);homes[2]();await latest;requests[2].resolve(['recipes2']);requests[3].resolve(['entry2']);homes[1]();await slow;assert.equal(context.rows[0],'entry3','older refresh cannot overwrite newer saved data');
 const moved=vm.runInContext('refresh()',context);els.day.value='2026-12-15';requests[6].resolve([]);requests[7].resolve(['wrong date']);homes[3]();await moved;assert.equal(context.rows[0],'entry3');
 const logout=vm.runInContext('refresh()',context);els.dashboard.hidden=true;requests[8].resolve([]);requests[9].resolve(['private late data']);homes[4]();await logout;assert.equal(context.rows[0],'entry3');assert.equal(events.length,2);
 console.log('Refresh UI: concurrent independent requests, compact recipes, atomic display, latest response and date/logout guards passed');
})().catch(error=>{console.error(error);process.exitCode=1});
