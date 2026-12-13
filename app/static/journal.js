Object.assign(words.en,{journal:'Journal',journalTitle:'All diary entries',journalHint:'Your complete diary across all dates, newest first. Search saved food names, descriptions, notes or barcodes. Recipe ingredients are shown in their recipes.',journalSearch:'Search diary entries',journalPlaceholder:'Food name, description, notes or barcode',journalClear:'Clear search',journalLoading:'Searching your diary …',journalEmpty:'No diary entries yet.',journalNoMatches:'No entries match this search.',journalPrevious:'Previous',journalNext:'Next',journalOf:'of',journalResults:'entries',journalBack:'Back to journal'});
Object.assign(words.de,{journal:'Tagebuch',journalTitle:'Alle Tagebucheinträge',journalHint:'Dein gesamtes Tagebuch über alle Tage, neueste Einträge zuerst. Suche nach gespeicherten Lebensmittelnamen, Beschreibungen, Notizen oder Barcodes. Rezeptzutaten stehen bei ihren Rezepten.',journalSearch:'Tagebucheinträge suchen',journalPlaceholder:'Lebensmittelname, Beschreibung, Notizen oder Barcode',journalClear:'Suche leeren',journalLoading:'Tagebuch wird durchsucht …',journalEmpty:'Noch keine Tagebucheinträge.',journalNoMatches:'Keine Einträge für diese Suche.',journalPrevious:'Zurück',journalNext:'Weiter',journalOf:'von',journalResults:'Einträge',journalBack:'Zurück zum Tagebuch'});
(function(){
 let data=null,offset=0,generation=0,timer=null;
 const active=()=>currentPage==='journal'&&!$('dashboard').hidden;
 function paging(busy=false){$('journalPrevious').disabled=busy||!data||data.offset===0;$('journalNext').disabled=busy||data?.next_offset==null;}
 function render(){
  $('journalSearch').placeholder=t('journalPlaceholder');$('journalList').replaceChildren();paging();
  if(!data)return;
  $('journalCount').textContent=data.total?`${data.offset+1}–${data.offset+data.entries.length} ${t('journalOf')} ${formatNumber(data.total)} ${t('journalResults')}`:'0 '+t('journalResults');
  if(!data.entries.length){const empty=document.createElement('p');empty.className='note';empty.textContent=t($('journalSearch').value.trim()?'journalNoMatches':'journalEmpty');$('journalList').append(empty);}
  for(const entry of data.entries){
   const item=document.createElement('article');item.className='entry journalEntry';
   const body=document.createElement('div');body.className='journalEntryBody';
   const link=document.createElement('a');link.className='entryNameLink';link.href='#entry/'+entry.id;
   link.textContent=entry.food?.['name_'+lang]||entry.food?.name_de||entry.food?.name_en||entry.food?.product_name||entry.description||entry.barcode||t(entry.drink||entry.type);
   const badges=document.createElement('div');badges.className='journalBadges';badges.append(entrySourceBadge(entry));
   if(typeof offWarningButton==='function'){const warning=offWarningButton(entry);if(warning)badges.append(warning);}
   const meta=document.createElement('p');const quantity=entry.quantity?formatNumber(entry.quantity.value)+' '+t(entry.quantity.unit==='portion'?'portions':entry.quantity.unit==='fraction'?'fraction':entry.quantity.unit):'—';
   const energy=entry.nutrients?.dietaryEnergyConsumed;
   meta.textContent=new Date(entry.timestamp).toLocaleString(lang,{year:'numeric',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'})+' · '+quantity+(energy?.value!=null?' · '+formatNumber(energy.value)+' kcal':'');
   const health=document.createElement('p');health.textContent=t(entry.health_status);
   body.append(link,badges,meta,health);if(entry.recipe_version){const version=document.createElement('span');version.className='badge recipeVersionBadge';version.textContent='v'+entry.recipe_version;link.after(version);}
   if(entry.reason){const reason=document.createElement('p');reason.textContent=entry.reason;body.append(reason);}
   const status=document.createElement('span');status.className='badge'+(entry.status==='processed'?'':' open');status.textContent=t(entry.status);
   item.append(body,status);$('journalList').append(item);
  }
 }
 async function load(){
  clearTimeout(timer);const mine=++generation;if(!active())return;
  data=null;$('journalList').replaceChildren();$('journalCount').textContent='';$('journalStatus').textContent=t('journalLoading');paging(true);
  try{const result=await api('/journal/entries?q='+encodeURIComponent($('journalSearch').value.trim())+'&offset='+offset+'&limit=50');if(mine!==generation||!active())return;data=result;offset=result.offset;$('journalStatus').textContent='';render();}
  catch(error){if(mine===generation&&active()){$('journalStatus').textContent=t('loadError')+' '+error.message;paging();}}
 }
 $('journalSearch').oninput=()=>{generation++;offset=0;data=null;$('journalList').replaceChildren();$('journalCount').textContent='';$('journalStatus').textContent=t('journalLoading');paging(true);clearTimeout(timer);timer=setTimeout(load,300);};
 $('journalSearchForm').onsubmit=event=>{event.preventDefault();offset=0;load();};
 $('journalClear').onclick=()=>{$('journalSearch').value='';offset=0;load();$('journalSearch').focus();};
 $('journalRefresh').onclick=load;
 $('journalPrevious').onclick=()=>{if(data&&offset>0){offset=Math.max(0,offset-data.limit);load();}};
 $('journalNext').onclick=()=>{if(data?.next_offset!=null){offset=data.next_offset;load();}};
 window.addEventListener('friss-page',event=>{if(event.detail==='journal')load();else{generation++;clearTimeout(timer);}});
 window.addEventListener('friss-data-updated',()=>{if(active())load();});
 window.addEventListener('friss-logout',()=>{generation++;clearTimeout(timer);data=null;offset=0;window.entryReturnPage=null;$('journalSearch').value='';$('journalList').replaceChildren();$('journalCount').textContent='';$('journalStatus').textContent='';paging();});
 new MutationObserver(render).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
 translate();render();if(active())load();
})();
