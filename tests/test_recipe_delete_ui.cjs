const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync('app/static/app.js','utf8');
const code=source.slice(source.indexOf('// Delete working recipes/drinks;'),source.indexOf("$('destination').parentElement.querySelector"));
const elements=new Map(),listeners={},controls=[];
const $=id=>{if(!elements.has(id))elements.set(id,{disabled:false,hidden:false,value:'',querySelectorAll:()=>[]});return elements.get(id)};
$('dashboard').hidden=false;
let confirmed=false,confirmation='',calls=[],events=[],messages=[],refreshes=0,mode='ok',pending;
const recipe={id:'recipe',name:'Cappuccino'};
const context=vm.createContext({$,words:{de:{},en:{}},t:k=>k==='confirmDeleteRecipe'?'Delete {name}?':k,
 activeRecipe:recipe.id,recipeRows:[recipe],recipeDraft:null,intakeAttempt:null,selected:null,attempt:null,recipeDuplicateBusy:false,recipeDuplicateAttempt:null,recipeDeleteBusy:false,recipeDeleteGeneration:0,refreshSequence:0,
 confirm:text=>{confirmation=text;return confirmed},document:{querySelectorAll:()=>controls},Event,
 api:async(path,options)=>{calls.push({path,method:options.method});if(mode==='error')throw Error('Network failed');if(mode==='missing')throw Object.assign(Error('Missing'),{status:404});if(mode==='pending')await new Promise(resolve=>pending=resolve);return {deleted:1}},
 window:{addEventListener:(name,fn)=>listeners[name]=fn,dispatchEvent:event=>events.push(event.type)},
 reset(){},chooseRecipe(){},refresh:async()=>{refreshes++},renderRecipes(){},message:(...args)=>messages.push(args)});
vm.runInContext(code,context);
(async()=>{
 await $('deleteRecipe').onclick();assert.equal(calls.length,0);assert(confirmation.includes('Cappuccino'));
 confirmed=true;context.attempt={};await $('deleteRecipe').onclick();assert.equal(calls.length,0,'block uncertain entry writes');context.attempt=null;
 mode='error';await $('deleteRecipe').onclick();assert.equal(context.activeRecipe,'recipe');assert.equal(context.recipeRows.length,1);assert.equal(context.recipeDeleteBusy,false);assert.equal(refreshes,0);
 mode='missing';await $('deleteRecipe').onclick();assert.equal(calls.at(-1).method,'DELETE');assert.equal(calls.at(-1).path,'/recipes/recipe');assert.equal(context.recipeRows.length,0);assert.equal(context.activeRecipe,'');assert.equal(refreshes,1);assert(events.includes('friss-recipes-deleted'));
 // A response arriving after logout must not clear a newly logged-in editor.
 context.activeRecipe='recipe';context.recipeRows=[recipe];mode='pending';const deletion=$('deleteRecipe').onclick();assert.equal(context.recipeDeleteBusy,true);await $('deleteRecipe').onclick();assert.equal(calls.length,3,'no duplicate delete while waiting');
 listeners['friss-logout']();context.activeRecipe='new session recipe';context.recipeRows=[{id:'new session recipe'}];pending();await deletion;
 assert.equal(context.activeRecipe,'new session recipe');assert.equal(refreshes,1);assert.equal(context.recipeDeleteBusy,false);
 console.log('Recipe delete UI: confirmation, pending save guard, failure/retry, already deleted and stale logout response passed');
})().catch(error=>{console.error(error);process.exitCode=1});

// A deleted recipe is available only while editing an existing plan snapshot.
{
 const planning=fs.readFileSync('app/static/planning.js','utf8');
 const select={value:'old',children:[],replaceChildren(){this.children=[]},append(o){this.children.push(o)}};
 const c=vm.createContext({$:()=>select,recipes:[{id:'current',name:'Current',category:'food'}],planEdit:{id:'plan',recipe_id:'old',name:'Old'},document:{createElement:()=>({})},t:k=>k});
 vm.runInContext(planning.slice(planning.indexOf(' function planRecipeChoices('),planning.indexOf(' function resetPlan()')),c);
 vm.runInContext('planRecipeChoices()',c);assert.equal(select.value,'old');assert.equal(select.children.length,2);assert(select.children[1].textContent.includes('planDeletedRecipe'));
 c.planEdit={id:'new',version:0};vm.runInContext("planRecipeChoices('')",c);assert.equal(select.children.length,1);
}
