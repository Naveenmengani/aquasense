"use strict";
const icons={
 overview:'<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/>',
 lab:'<path d="M9 3h6m-5 0v7L4 20h16l-6-10V3M7 15h10"/>',
 models:'<path d="M3 20h18M6 16v-4m6 4V5m6 11V8"/>',
 data:'<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/>',
 history:'<path d="M3 12a9 9 0 1 0 3-7L3 8m0-5v5h5m4-1v6l4 2"/>',
 book:'<path d="M3 4h7l2 2 2-2h7v15h-7l-2 2-2-2H3zM12 6v15"/>',
 drop:'<path d="M12 2C8 9 4 12 4 16a8 8 0 0 0 16 0c0-4-4-7-8-14Z"/>',
 target:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
 layers:'<path d="m12 3 9 5-9 5-9-5 9-5ZM3 12l9 5 9-5M3 16l9 5 9-5"/>',
 alert:'<path d="m12 3 10 18H2zM12 9v5m0 3v1"/>',
 arrow:'<path d="M4 12h16m-6-6 6 6-6 6"/>'
};
const icon=k=>'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">'+icons[k]+'</svg>';
const pages=[['overview','Overview'],['lab','Prediction lab'],['models','Model evaluation'],['data','Dataset explorer'],['history','Run history'],['book','Methodology']];
const el=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct=n=>(n*100).toFixed(1)+'%';
let data, page='overview', batch=[], runs=[];
const storageKey='aquasense:runs:v1';
function readRuns(){try{return JSON.parse(localStorage.getItem(storageKey)||'[]')}catch{return []}}
async function saveRun(values,p){
  if(window.AQUA_SERVER){
    const response=await fetch('/api/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(values)});
    if(!response.ok)throw Error('The server rejected these measurements.');
    const record=await response.json();
    runs=[record,...runs].slice(0,200);
    return record;
  }
  const record={id:crypto.randomUUID(),created:new Date().toISOString(),values,probability:p};
  runs=[record,...runs].slice(0,200);
  try{localStorage.setItem(storageKey,JSON.stringify(runs))}catch{toast('Browser storage is full. This run is available until reload.')}
  return record;
}
let timer;
function toast(s){el('toast').textContent=s;el('toast').style.display='block';clearTimeout(timer);timer=setTimeout(()=>el('toast').style.display='none',3500)}
function predict(values){return scoreSample(data.model,data.features,values)}
const warn='<div class="notice">Educational estimates only. A model score cannot certify drinking-water safety. Use accredited laboratory testing and local guidance.</div>';
function art(){return '<svg class="hero-art" viewBox="0 0 420 250" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><linearGradient id="water" x2=".8" y2="1"><stop stop-color="#a5fff0"/><stop offset="1" stop-color="#1ab5b4"/></linearGradient><radialGradient id="orb"><stop stop-color="#4de3cc" stop-opacity=".36"/><stop offset="1" stop-color="#4de3cc" stop-opacity="0"/></radialGradient></defs><circle cx="232" cy="126" r="150" fill="url(#orb)"/><g fill="none" stroke="#72e3d5" opacity=".38"><ellipse cx="236" cy="203" rx="123" ry="27"/><ellipse cx="236" cy="203" rx="91" ry="18"/><ellipse cx="236" cy="203" rx="57" ry="10"/></g><path d="M237 29C213 72 178 105 178 145a59 59 0 0 0 118 0c0-40-36-78-59-116Z" fill="url(#water)" opacity=".92"/><path d="M194 145c2 22 12 35 30 41" stroke="#d5fff3" stroke-width="5" fill="none" stroke-linecap="round"/><g fill="#8af5df"><circle cx="129" cy="62" r="4"/><circle cx="329" cy="92" r="6"/><circle cx="310" cy="37" r="3"/><circle cx="149" cy="132" r="3"/></g><path d="M100 227q90-30 160 0t160-5" fill="none" stroke="#5ee8d1" opacity=".4"/></svg>'}
function kpi(label,value,caption,ico){return '<div class="card kpi"><div class="kpi-head"><span>'+label+'</span><span class="iconbox">'+icon(ico)+'</span></div><strong>'+value+'</strong><small>'+caption+'</small></div>'}
function hero(){return '<section class="hero">'+art()+'<div class="hero-copy"><div class="eyebrow">WATER QUALITY WORKSPACE</div><h1>Water quality, in focus.</h1><p>Explore measurements, compare models and evaluate new samples in one research workspace.</p><button class="primary" data-page="lab">Analyse a sample '+icon('arrow')+'</button></div></section>'}
function scatter(){
  const dots=data.samples.map((s,i)=>'<circle cx="'+(38+i*13.1)+'" cy="'+(174-s.probability*145)+'" r="4.5" fill="'+(s.label?'#078c80':'#d58a43')+'" opacity=".85"><title>'+s.id+' · score '+pct(s.probability)+'</title></circle>').join('');
  return '<svg class="chart" viewBox="0 0 580 220" role="img" aria-label="Model scores for held-out samples">'+[0,.25,.5,.75,1].map(v=>'<path d="M38 '+(174-v*145)+'H565" stroke="#dce7e9" stroke-dasharray="4 4"/><text x="30" y="'+(178-v*145)+'" text-anchor="end" font-size="11" fill="#607886">'+Math.round(v*100)+'</text>').join('')+dots+'<text x="300" y="208" text-anchor="middle" fill="#607886" font-size="12">Held-out sample index</text></svg>';
}
function confusion(){
  const [[tn,fp],[fn,tp]]=data.metrics.confusion, total=tn+fp+fn+tp, acc=(tn+tp)/total;
  const circumference=2*Math.PI*59;
  return '<div style="display:flex;align-items:center;gap:20px;flex-wrap:wrap;justify-content:center"><svg viewBox="0 0 160 160" width="155" role="img" aria-label="Accuracy '+pct(acc)+'"><circle cx="80" cy="80" r="59" fill="none" stroke="#e3edef" stroke-width="17"/><circle cx="80" cy="80" r="59" fill="none" stroke="#07988a" stroke-width="17" stroke-dasharray="'+(circumference*acc)+' '+circumference+'" transform="rotate(-90 80 80)"/><text x="80" y="79" text-anchor="middle" font-weight="750" font-size="24" fill="#183342">'+pct(acc)+'</text><text x="80" y="98" text-anchor="middle" font-size="11" fill="#607886">Accuracy</text></svg><div><p><b>'+ (tn+tp) +'</b> correct predictions</p><p><b>'+(fp+fn)+'</b> incorrect predictions</p></div></div>';
}
function sampleTable(items,mode){
  return '<div class="table-wrap"><table><thead><tr><th>Sample</th><th>pH</th><th>Turbidity</th><th>Model score</th><th>'+(mode?'Recorded label':'Action')+'</th></tr></thead><tbody>'+items.map((s,i)=>'<tr><td><b>'+esc(s.id)+'</b></td><td>'+(s.values.ph?.toFixed(2)??'Missing')+'</td><td>'+(s.values.Turbidity?.toFixed(2)??'Missing')+'</td><td>'+pct(s.probability)+'</td><td>'+(mode?(s.label?'Positive':'Negative'):'<button class="secondary" data-load="'+i+'">Open</button>')+'</td></tr>').join('')+'</tbody></table></div>';
}
function overview(){
 const m=data.metrics,s=data.stats;
 return hero()+'<section class="kpis">'+kpi('Dataset records',s.rows.toLocaleString(),'Public labelled observations','data')+kpi('Test accuracy',pct(m.accuracy),'Held-out test set','target')+kpi('F1 score',m.f1.toFixed(3),'Positive class performance','models')+kpi('Input features',s.features,'Water measurements','layers')+'</section>'+
 '<div class="grid"><section class="card panel"><div class="panel-head"><div><h3>Prediction score distribution</h3><p>First 40 held-out observations · score (%)</p></div><span class="pill">TEST SET</span></div>'+scatter()+'<div class="legend"><span><i style="background:#078c80"></i>Positive label</span><span><i style="background:#d58a43"></i>Negative label</span></div></section>'+
 '<section class="card panel"><div class="panel-head"><div><h3>Model performance</h3><p>'+esc(data.model.name)+' · '+m.test_count+' test records</p></div></div>'+confusion()+'<button class="secondary" data-page="models">Explore evaluation '+icon('arrow')+'</button></section></div>'+
 '<div class="section-head"><div><h2>Test observations</h2><p>Examples from the held-out dataset</p></div><button class="secondary" data-page="data">Explore data</button></div><section class="card">'+sampleTable(data.samples.slice(0,5),true)+'</section>'+warn;
}
function lab(values={}){
 const fields=data.features.map(f=>'<label>'+esc(f.label)+(f.unit?' ('+esc(f.unit)+')':'')+'<input name="'+f.key+'" type="number" step="any" min="'+f.low+'" max="'+f.high+'" required value="'+esc(values[f.key]??f.default)+'"></label>').join('');
 return '<div class="page-head"><h1>Prediction lab</h1><p>Enter nine measurements to explore the selected model.</p></div>'+warn+
 '<form id="predict-form" class="card panel"><div class="panel-head"><div><h3>Sample measurements</h3><p>Input limits validate format and range only.</p></div><span class="pill">MANUAL</span></div><div class="fields">'+fields+'</div><div class="actions"><button class="primary" type="submit">Run prediction '+icon('arrow')+'</button><button class="secondary" type="reset">Reset inputs</button></div><div id="result" class="result"></div></form>'+
 '<section class="card panel" style="margin-top:18px"><h3>Batch analysis</h3><p>Upload a CSV with the nine feature column names. Up to 500 rows, processed in your browser.</p><div class="actions"><button id="template" class="secondary">Download CSV template</button><label>Choose CSV<input id="csv" type="file" accept=".csv,text/csv"></label></div><div id="batch-result"></div></section>';
}
function stressTest(){
  if(!data.external) return '<p>External report unavailable. <a href="https://github.com/Naveenmengani/aquasense/blob/main/docs/EXTERNAL-EVALUATION.md">Read the report</a></p>';
  const {TTP,UDI}=data.external;
  const groups=[['Treatment and transport',TTP],['Distribution',UDI]];
  const rows=groups.map(([label,g])=>{
    const r=g.primary;
    return `<tr><td>${label}</td><td>${r.n.toLocaleString('en-US')}</td><td><b>${pct(r.agreement)}</b></td>
      <td>${pct(r.always_compliant)}</td><td>${pct(r.balanced_agreement)}</td></tr>`;
  }).join('');
  return `<section class="card panel comparison external">
    <div class="panel-head"><h3>External stress test</h3><span class="pill">FRANCE · 2025</span></div>
    <p>How often did the frozen model agree with laboratory compliance flags? These samples had five or six matching measurements. Training medians filled the gaps. The labels differ from potability, so this test cannot validate the original accuracy.</p>
    <div class="table-wrap"><table><thead><tr><th>Sample group</th><th>Records</th><th>Agreement</th>
      <th>Always compliant</th><th>Balanced agreement</th></tr></thead><tbody>${rows}</tbody></table></div>
    <p>The majority baseline calls every sample compliant. Balanced agreement gives each class equal weight. The model fell below the majority baseline in both groups.</p>
    <div class="notice">Sulfate fell outside the model’s clipping limits in ${TTP.beyond_clip.Sulfate.toLocaleString('en-US')} of ${TTP.primary.n.toLocaleString('en-US')} treatment records. Predictions transfer poorly to this setting.</div>
    <p><a href="https://github.com/Naveenmengani/aquasense/blob/main/docs/EXTERNAL-EVALUATION.md" target="_blank" rel="noreferrer">Methods and error counts ↗</a> · <a href="./external.json" download>Download summary</a></p>
    <p>Source · French Ministry of Health, SISE-Eaux 2025</p>
  </section>`;
}

function models(){
  const m=data.metrics, b=data.baseline, [[tn,fp],[fn,tp]]=m.confusion;
  const delta=((m.accuracy-b.accuracy)*100).toFixed(1);
  const comparisons=[
    ['Accuracy', 'accuracy', pct], ['Positive recall', 'recall', pct],
    ['Precision', 'precision', pct], ['F1', 'f1', n=>n.toFixed(3)], ['ROC AUC','auc',n=>n.toFixed(3)]
  ].map(([label,key,format])=>`<tr><td>${label}</td><td>${format(b[key])}</td><td><b>${format(m[key])}</b></td></tr>`).join('');
  const rows=data.comparison.map((c,i)=>`<tr>
    <td>${i+1}</td><td>${esc(c.name)}</td><td>${c.threshold.toFixed(2)}</td>
    <td><b>${pct(c.accuracy)}</b></td><td>${pct(c.precision)}</td><td>${pct(c.recall)}</td>
    <td>${c.f1.toFixed(3)}</td><td>${c.auc.toFixed(3)}</td></tr>`).join('');
  return `<div class="page-head"><h1>Model evaluation</h1>
    <p>${esc(data.model.name)} · ${m.test_count} held-out observations · decision threshold ${m.threshold.toFixed(2)}</p></div>
    <div class="kpis">
      ${kpi('Accuracy',pct(m.accuracy),(delta>0?'+':'')+delta+' points vs v1','target')}
      ${kpi('Positive recall',pct(m.recall),tp+' of '+(tp+fn)+' positives found','models')}
      ${kpi('Precision',pct(m.precision),tp+' of '+(tp+fp)+' positive calls correct','layers')}
      ${kpi('F1 score',m.f1.toFixed(3),'ROC AUC · '+m.auc.toFixed(3),'data')}
    </div>
    <div class="grid">
      <section class="card panel"><h3>Release comparison</h3><p>Both models used the same test rows.</p>
        <div class="table-wrap"><table><thead><tr><th>Metric</th><th>v1 forest</th><th>v2 SVM</th></tr></thead>
        <tbody>${comparisons}</tbody></table></div>
      </section>
      <section class="card panel"><h3>Confusion matrix</h3><p>Rows show the dataset labels.</p>
        <div class="table-wrap"><table class="matrix"><thead><tr><th>Actual</th><th>Pred. 0</th><th>Pred. 1</th></tr></thead>
        <tbody><tr><th>0 · Negative</th><td class="hit">${tn}</td><td>${fp}</td></tr>
        <tr><th>1 · Positive</th><td>${fn}</td><td class="hit">${tp}</td></tr></tbody></table></div>
        <div class="notice">Missed positives changed from ${b.confusion[1][0]} to ${fn}. False positives changed from ${b.confusion[0][1]} to ${fp}. A positive result cannot establish safety.</div>
      </section>
    </div>
    <section class="card panel comparison"><h3>Five-fold validation</h3>
      <p>Ranked by accuracy across ${data.stats.development.toLocaleString()} development rows. Each candidate had to find at least ${pct(data.min_recall)} of positive examples. These scores guided model selection.</p>
      <details><summary>Compare all ${data.comparison.length} configurations</summary>
        <p>C controls the penalty for errors, γ sets the kernel width and w scales the final four inputs.</p>
        <div class="table-wrap"><table><thead><tr><th>Rank</th><th>Configuration</th><th>Cutoff</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1</th><th>AUC</th></tr></thead>
        <tbody>${rows}</tbody></table></div>
      </details>
    </section>${stressTest()}${warn}`;
}

function explorer(){
 return '<div class="page-head"><h1>Dataset explorer</h1><p>'+data.stats.rows.toLocaleString()+' labelled records in the source · showing 40 held-out examples.</p></div><section class="card panel"><div class="panel-head"><h3>Held-out observations</h3><select id="filter" style="width:auto"><option value="all">All labels</option><option value="1">Positive label</option><option value="0">Negative label</option></select></div><div id="explore-table"></div></section>'+warn;
}
function history(){
 return '<div class="page-head"><h1>Run history</h1><p>Predictions saved '+(window.AQUA_SERVER?'on the local server':'in this browser')+', newest first. Older scores may come from v1.</p></div><section class="card panel"><div class="panel-head"><h3>Saved runs</h3><button id="export-runs" class="secondary">Export CSV</button></div>'+
 (runs.length?'<div class="table-wrap"><table><thead><tr><th>Created</th><th>Score</th><th>pH</th><th>Action</th></tr></thead><tbody>'+runs.map((r,i)=>'<tr><td>'+esc(new Date(r.created).toLocaleString())+'</td><td>'+pct(r.probability)+'</td><td>'+r.values.ph+'</td><td><button class="secondary" data-run="'+i+'">Open</button></td></tr>').join('')+'</tbody></table></div>':'<p>No saved runs yet. Start a prediction in the lab.</p><div class="actions"><button class="primary" data-page="lab">Open lab</button></div>')+'</section>';
}
function book(){
 const s=data.stats,m=data.model;
 return `<div class="page-head"><h1>Methodology</h1><p>How a sample becomes a score</p></div>
 <section class="card panel method">
 <h3>1 · Prepare the data</h3>
 <p>The public dataset has ${s.rows.toLocaleString()} rows, nine measurements and a binary Potability label. Seed ${data.seed} keeps the original ${s.test} test rows separate. The dataset contains ${s.missing.toLocaleString()} missing readings. Every fold learns its own medians, means and standard deviations. Standardized values are capped at ±${m.clip} to limit extreme readings.</p>
 <h3>2 · Choose the model</h3>
 <p>Each of the ${s.development.toLocaleString()} development rows receives a prediction from a model trained on the other four folds. We compare ${data.comparison.length} configurations and cutoffs from 0.20 to 0.70. The highest accuracy with at least ${pct(data.min_recall)} positive recall wins. F1 and ROC AUC break ties.</p>
 <h3>3 · Score a sample</h3>
 <p>The selected support vector machine uses all nine inputs. It scales conductivity, organic carbon, trihalomethanes and turbidity by ${m.weights[5]} after standardization. It compares the sample with ${m.vectors.length.toLocaleString()} support vectors using a radial basis function. A sigmoid converts the decision margin to a score. Scores at or above ${m.threshold} receive label 1.</p>
 <h3>4 · Interpret the results</h3>
 <p>The final model was refitted on all development rows. The original test set allows a direct comparison with v1. The French stress test uses partial inputs and a different outcome. Full external validation still requires independent potability labels and all nine measurements. The displayed score is uncalibrated.</p>
 <p><a href="https://github.com/alisaqi/WaterQualityDataset" target="_blank" rel="noreferrer">Dataset source ↗</a> · <a href="https://github.com/Naveenmengani/aquasense/blob/main/docs/LEARNING-GUIDE.md" target="_blank" rel="noreferrer">Learning guide ↗</a></p></section>${warn}`;
}
function render(next,values){
 page=pages.some(p=>p[0]===next)?next:'overview';
 el('crumb').textContent=pages.find(p=>p[0]===page)[1];
 el('navigation').innerHTML=pages.map(([id,label])=>'<a href="#'+id+'" '+(id===page?'aria-current="page"':'')+'>'+icon(id)+label+'</a>').join('');
 el('content').innerHTML=({overview,lab:()=>lab(values),models,data:explorer,history,book}[page])();
 if(page==='data')fillExplore('all');
 if(page==='lab')el('predict-form').addEventListener('submit',async e=>{
   e.preventDefault();const vals=Object.fromEntries([...new FormData(e.target)].map(([k,v])=>[k,Number(v)]));
   let p=predict(vals);
   try{p=(await saveRun(vals,p)).probability}catch(err){el('result').textContent=err.message;return}
   const clipped=clippedInputs(data.model,data.features,vals);
   const caution=clipped.length?'<div class="notice caution"><b>Outside the model’s usual range</b><br>'+clipped.map(f=>esc(f.label)).join(', ')+'. The model caps these inputs, so the score may be unreliable.</div>':'';
   el('result').innerHTML=caution+'<div class="notice"><b>Model score · '+pct(p)+'</b><div class="meter"><i style="width:'+p*100+'%"></i></div>Predicted class '+(p>=data.model.threshold?'positive':'negative')+' at threshold '+data.model.threshold+'. Saved to run history.</div>';
 });
}
function fillExplore(filter){
 el('explore-table').innerHTML=sampleTable(data.samples.map((s,i)=>({...s,id:s.id})).filter(s=>filter==='all'||s.label===Number(filter)),true);
}
function download(name,content){const url=URL.createObjectURL(new Blob([content],{type:'text/csv'}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function template(){return data.features.map(f=>f.key).join(',')+'\n'+data.features.map(f=>f.default).join(',')+'\n'}
function parseCSV(text){
 const lines=text.trim().split(/\r?\n/);const keys=lines.shift().replace(/^\uFEFF/,'').split(',').map(s=>s.trim());
 if(lines.length>500||!lines.length||keys.length!==9||new Set(keys).size!==9||!data.features.every(f=>keys.includes(f.key)))throw Error('Use the template with nine named columns and 1–500 rows.');
 return lines.map((line,i)=>{
   const cells=line.split(',').map(s=>s.trim());if(cells.length!==9)throw Error('Invalid column count at row '+(i+2));
   const values={};for(const f of data.features){const raw=cells[keys.indexOf(f.key)],v=Number(raw);if(!raw||!Number.isFinite(v)||v<f.low||v>f.high)throw Error('Invalid '+f.label+' at row '+(i+2));values[f.key]=v}return values;
 });
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.dataset.page){location.hash=b.dataset.page;return}
 if(b.dataset.run!==undefined){const r=runs[Number(b.dataset.run)];location.hash='lab';render('lab',r.values);return}
 if(b.id==='template')download('aquasense-template.csv',template());
 if(b.id==='export-runs')download('aquasense-runs.csv',data.features.map(f=>f.key).join(',')+',score,created\n'+runs.map(r=>data.features.map(f=>r.values[f.key]).concat(r.probability,r.created).join(',')).join('\n'));
});
document.addEventListener('change',async e=>{
 if(e.target.id==='filter')fillExplore(e.target.value);
 if(e.target.id==='csv'){
   const file=e.target.files[0];if(!file)return;
   try{
     if(file.size>1000000)throw Error('CSV must be under 1 MB.');
     batch=parseCSV(await file.text()).map(v=>({values:v,probability:predict(v)}));
     const count=batch.filter(r=>clippedInputs(data.model,data.features,r.values).length).length;
     const warning=count?'<div class="notice caution">The model capped at least one input in '+count+' rows. Review the clipped_inputs column in the export.</div>':'';
     el('batch-result').innerHTML=warning+'<div class="notice">Processed '+batch.length+' samples. Mean score '+pct(batch.reduce((a,b)=>a+b.probability,0)/batch.length)+'.</div><button class="secondary" id="export-batch">Export results</button>';
   }catch(err){el('batch-result').innerHTML='<div class="notice">'+esc(err.message)+'</div>'}
 }
});
document.addEventListener('click',e=>{if(e.target.id==='export-batch')download('aquasense-batch.csv',data.features.map(f=>f.key).join(',')+',score,prediction,threshold,clipped_inputs\n'+batch.map(r=>data.features.map(f=>r.values[f.key]).concat(r.probability,Number(r.probability>=data.model.threshold),data.model.threshold,clippedInputs(data.model,data.features,r.values).map(f=>f.key).join('|')).join(',')).join('\n'))});
el('help').onclick=()=>el('about').showModal();el('close-about').onclick=()=>el('about').close();
window.addEventListener('hashchange',()=>{if(data)render(location.hash.slice(1))});
fetch('./model.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(async d=>{
 data=d;
 try{
   const response=await fetch('./external.json',{cache:'no-cache'});
   if(response.ok)data.external=await response.json();
 }catch{data.external=null}
 if(window.AQUA_SERVER){const r=await fetch('/api/runs');if(!r.ok)throw Error();runs=await r.json()}
 else runs=readRuns();
 render(location.hash.slice(1));
}).catch(()=>{el('content').innerHTML='<div class="notice">Could not load the workspace. Check the server connection.</div>';el('help').disabled=true});
