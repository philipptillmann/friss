Object.assign(words.en,{blsNameImportTitle:'Import exact BLS names from JSON',blsNameImportHint:'Enter timestamp (with timezone), grams and the exact German or English BLS name for each entry. Unique matches are saved directly to the diary. Unknown or ambiguous names are saved with ! for correction; they add no nutrients until resolved. This does not create a recipe.',blsNameTemplate:'Insert template',blsNameCopy:'Copy template',blsNameSubmit:'Import directly',blsNameRetry:'Retry the same import',blsNameSaving:'Importing …',blsNameSaved:'Saved {count} entries · {unmatched} names need correction · {review} entries need review.',blsNameMissing:'Exact BLS name not found. Open this entry to select the correct food.',blsNameAmbiguous:'Several BLS foods have this exact name. Open this entry to select the intended food.',blsNameRequested:'Originally supplied BLS name',blsNameReplace:'Replace the current JSON with this template/file?',blsNameUncertain:'Transfer uncertain. Retry the same import; the request is retained to avoid duplicates.',blsNameDiscard:'Discard this uncertain request? The server may already have saved it. Check the diary before submitting changed data.',blsNameCopied:'Template copied. Replace the placeholder names with exact names from your installed BLS data.',blsNameCopyFallback:'Copying is unavailable. Use Insert template and copy the text manually.'});
Object.assign(words.de,{blsNameImportTitle:'BLS-Namen direkt als JSON importieren',blsNameImportHint:'Je Eintrag Zeitpunkt (mit Zeitzone), Gramm und den exakten deutschen oder englischen BLS-Namen angeben. Eindeutige Treffer werden direkt ins Tagebuch geschrieben. Unbekannte oder mehrdeutige Namen bleiben mit ! zur Korrektur erhalten und liefern bis zur Zuordnung keine Nährwerte. Es entsteht kein Rezept.',blsNameTemplate:'Vorlage einfügen',blsNameCopy:'Vorlage kopieren',blsNameSubmit:'Direkt importieren',blsNameRetry:'Denselben Import wiederholen',blsNameSaving:'Import läuft …',blsNameSaved:'{count} Einträge gespeichert · {unmatched} Namen zuordnen · {review} Einträge nachbearbeiten.',blsNameMissing:'Exakter BLS-Name nicht gefunden. Eintrag öffnen und das richtige Lebensmittel auswählen.',blsNameAmbiguous:'Mehrere BLS-Lebensmittel haben diesen exakten Namen. Eintrag öffnen und das gewünschte auswählen.',blsNameRequested:'Ursprünglich übergebener BLS-Name',blsNameReplace:'Aktuelles JSON durch diese Vorlage/Datei ersetzen?',blsNameUncertain:'Übertragung unklar. Denselben Import wiederholen; die Anfrage bleibt erhalten, damit keine Duplikate entstehen.',blsNameDiscard:'Unklare Anfrage verwerfen? Der Server könnte sie bereits gespeichert haben. Vor geändertem Import das Tagebuch prüfen.',blsNameCopied:'Vorlage kopiert. Platzhalter durch exakte Namen aus deinem installierten BLS-Bestand ersetzen.',blsNameCopyFallback:'Kopieren nicht verfügbar. Vorlage einfügen und den Text manuell kopieren.'});
(function(){
 let busy=false,pending=null,session=0,fileSequence=0;
 const ids=['blsNameRaw','blsNameFile','blsNameTemplate','blsNameCopy'];
 function lock(){for(const id of ids)$(id).disabled=busy||pending!==null;$('blsNameSubmit').disabled=busy;$('blsNameSubmit').textContent=t(busy?'blsNameSaving':pending!==null?'blsNameRetry':'blsNameSubmit');$('blsNameCancel').hidden=pending===null;$('blsNameCancel').disabled=busy;}
 function template(){return JSON.stringify({entries:[{timestamp:new Date().toISOString(),grams:150,bls_name:lang==='de'?'EXAKTER BLS-NAME 1':'EXACT BLS NAME 1'},{timestamp:new Date().toISOString(),grams:2,bls_name:lang==='de'?'EXAKTER BLS-NAME 2':'EXACT BLS NAME 2'}]},null,2);}
 $('blsNameTemplate').onclick=()=>{if(busy||pending!==null)return;if($('blsNameRaw').value&&!confirm(t('blsNameReplace')))return;fileSequence++;$('blsNameRaw').value=template();$('blsNameFile').value='';$('blsNameStatus').textContent='';$('blsNameResults').replaceChildren();};
 $('blsNameCopy').onclick=async()=>{try{await navigator.clipboard.writeText(template());$('blsNameStatus').textContent=t('blsNameCopied');}catch{$('blsNameStatus').textContent=t('blsNameCopyFallback');}};
 $('blsNameRaw').oninput=()=>{fileSequence++;};
 $('blsNameFile').onchange=async()=>{
  if(busy||pending!==null)return;const file=$('blsNameFile').files[0];if(!file)return;
  if(file.size>262144){$('blsNameStatus').textContent=t('jsonFileLarge');return;}
  if($('blsNameRaw').value&&!confirm(t('blsNameReplace')))return;
  const sequence=++fileSequence,mine=session;
  try{const raw=await file.text();if(sequence!==fileSequence||mine!==session||busy||pending!==null||$('dashboard').hidden)return;$('blsNameRaw').value=raw;$('blsNameStatus').textContent='';$('blsNameResults').replaceChildren();}catch(error){if(mine===session)$('blsNameStatus').textContent=error.message;}
 };
 $('blsNameImportForm').onsubmit=async event=>{
  event.preventDefault();if(busy)return;
  if(pending===null)pending=$('blsNameRaw').value;
  if(new TextEncoder().encode(pending).length>262144){pending=null;$('blsNameStatus').textContent=t('jsonFileLarge');return;}
  const mine=session;let saved=false;fileSequence++;busy=true;lock();
  try{
   const result=await api('/bls/name-import',{method:'POST',body:pending});if(mine!==session||$('dashboard').hidden)return;
   window.dispatchEvent?.(new CustomEvent('friss-import-completed',{detail:{id:result.id,kind:"bls_name_import"}}));
   saved=true;pending=null;$('blsNameRaw').value='';$('blsNameFile').value='';$('blsNameResults').replaceChildren();
   for(const entry of result.entries){const row=document.createElement('p');row.className='blsNameImportResult';const link=document.createElement('a');link.href='#entry/'+entry.id;link.textContent=entry.bls_name+' · '+formatNumber(entry.grams)+' g · '+new Date(entry.timestamp).toLocaleString(lang);row.append(link);if(entry.match_status!=='matched'){const warning=document.createElement('span');warning.className='offNutritionWarning';warning.textContent='!';warning.title=t(entry.match_status==='ambiguous'?'blsNameAmbiguous':'blsNameMissing');row.append(warning);}$('blsNameResults').append(row);}
   $('blsNameStatus').textContent=t('blsNameSaved').replace('{count}',result.count).replace('{unmatched}',result.unmatched).replace('{review}',result.needs_review);
   if(currentPage==='meals')$('day').value=localDate(new Date(result.first_timestamp));
   await refresh();
  }catch(error){if(mine===session&&!$('dashboard').hidden){if(saved){$('blsNameStatus').textContent+=' '+t('loadError')+' '+error.message;}else if([400,401,403,404,409,413,422].includes(error.status)){pending=null;$('blsNameStatus').textContent=error.message;}else $('blsNameStatus').textContent=t('blsNameUncertain')+' '+error.message;}}
  finally{if(mine===session){busy=false;lock();}}
 };
 $('blsNameCancel').onclick=()=>{if(busy)return;if(pending!==null&&!confirm(t('blsNameDiscard')))return;pending=null;lock();};
 window.addEventListener('friss-page',()=>{fileSequence++;});
 window.addEventListener('friss-logout',()=>{session++;fileSequence++;busy=false;pending=null;$('blsNameRaw').value='';$('blsNameFile').value='';$('blsNameStatus').textContent='';$('blsNameResults').replaceChildren();$('blsNameImporter').open=false;lock();});
 new MutationObserver(lock).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});translate();lock();
})();
