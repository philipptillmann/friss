const fs=require('fs'),vm=require('vm'),assert=require('assert');
const elements=new Map(),listeners={},requests=[];let observer;
function element(){return {children:[],textContent:'',value:'',hidden:false,open:false,options:[],append(...nodes){this.children.push(...nodes);this.options=this.children},after(){},replaceChildren(...nodes){this.children=nodes;this.options=nodes},setAttribute(){},addEventListener(){},showModal(){this.open=true},close(){this.open=false},querySelectorAll(){return []}};}
const $=id=>{if(!elements.has(id))elements.set(id,element());return elements.get(id)};
const recipe={id:'recipe',name:'Bread',servings:2,version_info:{version:2,frozen:false}};
const context=vm.createContext({$,words:{en:{},de:{}},lang:'en',currentPage:'recipes',activeRecipe:'recipe',recipeRows:[recipe],rows:[],detailedEntry:null,
 t:key=>context.words.en[key]||key,translate(){},recipePage:()=>context.currentPage==='recipes',formatNumber:String,nutrientLabel:k=>k,compareHomeNutrients:()=>0,
 document:{createElement:element,documentElement:{}},window:{addEventListener:(name,fn)=>listeners[name]=fn},
 MutationObserver:class{constructor(fn){observer=fn}observe(){}},updateMealRecipeInfo(){},renderEntryDetails(){},detailMetadata:()=>element(),render(){},tableRow(){},message(){},
 api:path=>new Promise((resolve,reject)=>requests.push({path,resolve,reject}))});
vm.runInContext(fs.readFileSync('app/static/recipe-versions.js','utf8'),context);
const tick=()=>new Promise(resolve=>setImmediate(resolve));
const history={recipe_id:'recipe',current:{version:2,frozen:false},versions:[{version:1,name:'Bread',servings:2,ingredients:1,created_at:'2026-10-04T12:00:00Z'}]};
(async()=>{
 listeners['friss-page']();assert.equal(requests[0].path,'/recipes/recipe/versions');requests[0].resolve(history);await tick();assert.ok($('recipeVersionCurrent').textContent.includes('v2'));
 const row=$('recipeVersionList').children[0];row.children[1].onclick();assert.equal(requests[1].path,'/recipes/recipe/versions/1');requests[1].resolve({id:'recipe',name:'Frozen Bread',recipe_version:1,servings:2,notes:'<img src=x>',ingredients:[],nutrients:{}});await tick();assert.equal($('recipeVersionTitle').textContent,'Frozen Bread · v1');assert.equal($('recipeVersionNotes').textContent,'<img src=x>');
 // Changing the selected recipe while a history response is pending must discard it.
 listeners['friss-page']();context.activeRecipe='other';requests[2].resolve(history);await tick();assert.equal($('recipeVersionList').children.length,0);
 context.activeRecipe='recipe';$('mealRecipe').value='recipe';listeners['friss-page']();assert.equal(requests[4].path,'/recipes/recipe/versions');requests[3].resolve(history);requests[4].resolve(history);await tick();
 $('intakeRecipeVersion').value='1';$('intakeRecipeVersion').onchange();assert.equal(requests[5].path,'/recipes/recipe/versions/1');requests[5].resolve({id:'recipe',name:'Frozen Bread',recipe_version:1,servings:2,status:'ready',nutrients:{}});await tick();assert.equal(vm.runInContext('selectedIntakeVersionNumber()',context),1);assert.equal(vm.runInContext('selectedIntakeVersionRecipe().name',context),'Frozen Bread');
 $('intakeRecipeVersion').onchange();listeners['friss-logout']();$('dashboard').hidden=true;requests[6].resolve({id:'recipe',name:'Private late response',servings:2});await tick();assert.equal($('recipeVersionTitle').textContent,'');assert.equal($('recipeVersionSummary').textContent,'');assert.equal($('recipeVersionList').children.length,0);assert.equal(vm.runInContext('frozenIntakeRecipe',context),null);
 console.log('Recipe version UI: immutable history view, safe notes, stale recipe selection, archived intake and logout guards passed');
})().catch(error=>{console.error(error);process.exitCode=1});
