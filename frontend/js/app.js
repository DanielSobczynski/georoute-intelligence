import {getHealth, getDataset, runAssessment, runRoute} from './api.js';
import {MAX_CANDIDATES, COLORS, DEFAULT_WEIGHTS, exampleCandidates, nextCandidate, normaliseWeights, buildRequest, coversStudyArea} from './assessment.js';
import {initializeMap} from './map.js';
import {validateResults,formatMetric,metricBars,METRICS} from './results.js';
import {buildRouteRequest,validateRoute} from './routing.js';
import {assessmentCsv,assessmentGeoJson,routeCsv,routeGeoJson,downloadFile} from './exports.js';

const $ = id => document.getElementById(id);
let map = null;
let busy = false;
let mapWarning = '';
let dataset = null;
let candidates = [];
let adding = true;
let running = false;
let lastAssessment = null;
let mode='assessment', routeRunning=false, routePick='origin';
let routePoints={origin:null,destination:null}, lastRoute=null;
function routeRequest(){return buildRouteRequest(routePoints,$('route-optimisation').value,dataset?.study_area);}
function invalidateRoute(){lastRoute=null;map?.clearRoute();$('route-result').hidden=true;$('route-status').textContent='Select endpoints and calculate a route.';}
function updateRouteControls(){
  const locked=busy||running||routeRunning||!dataset||!map;
  for(const id of ['pick-origin','pick-destination','route-example','route-optimisation'])$(id).disabled=Boolean(locked);
  $('route-swap').disabled=Boolean(locked||!routePoints.origin||!routePoints.destination);
  $('route-clear').disabled=Boolean(locked||(!routePoints.origin&&!routePoints.destination));
  for(const key of ['origin','destination']){$(`${key}-coords`).textContent=routePoints[key]?.map(v=>v.toFixed(5)).join(', ')??'Not selected';$('pick-'+key).setAttribute('aria-pressed',String(routePick===key));}
  let hint='';try{routeRequest();}catch(e){hint=e.message;}
  $('run-route').disabled=Boolean(locked||hint);$('run-route').textContent=routeRunning?'Calculating route…':'Calculate route';$('route-hint').textContent=routeRunning?'Calculating network route…':hint||'Ready to submit.';
  $('fit-route').disabled=!lastRoute;
  map?.syncRouteEndpoints(routePoints);
}
function setMode(next){
  if(busy||running||routeRunning)return;
  mode=next;const assessment=mode==='assessment';
  for(const id of ['candidate-panel','settings-panel','assessment-actions','assessment-workspace','fit-results'])$(id).hidden=!assessment;
  for(const id of ['route-panel','route-actions','route-workspace','fit-route'])$(id).hidden=assessment;
  $('mode-assessment').setAttribute('aria-pressed',String(assessment));$('mode-routing').setAttribute('aria-pressed',String(!assessment));
  $('jump-results').href=assessment?'#assessment-workspace':'#route-workspace';
  $('route-legend').hidden=assessment; $('assessment-legend').hidden=!assessment;
  map?.setWorkspace(mode);showMessage('');updateControls();
}
function setRoutePoint(key,coordinates){routePoints={...routePoints,[key]:coordinates};invalidateRoute();updateControls();}
async function submitRoute(){
  if(busy||running||routeRunning||mode!=='routing')return;
  let payload;try{payload=routeRequest();}catch(e){showMessage(e.message,true);return;}
  invalidateRoute();routeRunning=true;showMessage('');$('route-status').textContent='Calculating route…';updateControls();const started=performance.now();
  try{const response=validateRoute(await runRoute(payload),payload);map.showRoute(response,routePoints);lastRoute={response,payload};$('route-distance').textContent=`${(response.distance_m/1000).toFixed(3)} km`;$('route-time').textContent=`${(response.travel_time_s/60).toFixed(2)} min`;$('route-mode-label').textContent=response.optimisation==='time'?'Fastest':'Shortest';$('route-snaps').textContent=`Origin snap: ${response.origin_snap_distance_m.toFixed(1)} m · Destination snap: ${response.destination_snap_distance_m.toFixed(1)} m`;$('route-elapsed').textContent=`Elapsed: ${((performance.now()-started)/1000).toFixed(3)} s`;listText('route-warnings',response.metadata?.warnings??[],'No warnings reported.');$('route-result').hidden=false;$('route-status').textContent='Route calculation complete.';routePick=null;map.fitRoute();}
  catch(e){invalidateRoute();$('route-status').textContent='Route calculation failed.';showMessage([e.code,e.message].filter(Boolean).join(' — '),true);}
  finally{routeRunning=false;updateControls();}
}

const weightFields = {accessible_population:'weight-pop', mean_travel_time:'weight-time', competitor_count:'weight-comp'};
const editableIds = ['direction','cutoff','weight-pop','weight-time','weight-comp','reset-weights'];
function readWeights() {
  return Object.fromEntries(Object.entries(weightFields).map(([key,id]) => [key, $(id).valueAsNumber]));
}
function prepareRequest() {
  if (!dataset || !map) throw new Error('Wait for the study area to load.');
  if (candidates.some(c => !coversStudyArea(c.coordinates,dataset.study_area))) throw new Error('All candidates must be inside the study area.');
  return buildRequest(candidates, Number($('cutoff').value), $('direction').value, readWeights(), dataset.competition_available);
}
function invalidateResult() {
  lastAssessment = null;
  map?.clearResults(); $('fit-results').disabled=true;
  $('ranking-body').replaceChildren(); $('comparison').replaceChildren();
  $('assessment-result').hidden = true;
  $('assessment-json').textContent = '';
  $('assessment-status').textContent = 'Inputs changed. Run an assessment to obtain current results.';
}
function updateControls() {
  const locked = busy || running || routeRunning || !dataset || !map;
  for(const id of ['mode-assessment','mode-routing'])$(id).disabled=Boolean(busy||running||routeRunning);
  $('candidate-count').textContent = `${candidates.length} / ${MAX_CANDIDATES}`;
  $('add-mode').disabled = Boolean(locked);
  $('add-mode').setAttribute('aria-pressed', String(adding));
  $('add-mode').textContent = adding ? 'Adding points' : 'Add points';
  $('candidate-hint').textContent = !dataset ? 'Waiting for the study area.' : running ? 'Assessment in progress.' : adding ? (candidates.length >= MAX_CANDIDATES ? 'Five candidates added. Remove one to add another.' : 'Click inside Krakow to add a candidate. Drag markers to adjust.') : 'Inspection mode. Enable Add points to place candidates.';
  $('load-demo').disabled = Boolean(locked);
  $('clear-candidates').disabled = Boolean(locked || !candidates.length);
  $('refresh').disabled = busy || running || routeRunning;
  for(const id of editableIds) $(id).disabled = Boolean(locked || (id==='weight-comp' && !dataset?.competition_available));
  for(const field of $('candidate-list').querySelectorAll('input,button')) field.disabled=Boolean(locked);
  $('cutoff-label').textContent = `${$('cutoff').value} min`;
  try { const w=normaliseWeights(readWeights()); $('weight-summary').textContent=`Normalised: ${(100*w.accessible_population).toFixed(1)}% / ${(100*w.mean_travel_time).toFixed(1)}% / ${(100*w.competitor_count).toFixed(1)}%`; }
  catch(error) { $('weight-summary').textContent=error.message; }
  let hint='';
  try { prepareRequest(); } catch(error) { hint=error.message; }
  $('run-assessment').disabled = Boolean(locked || hint);
  $('assessment-workspace').setAttribute('aria-busy',String(running));
  $('route-workspace').setAttribute('aria-busy',String(routeRunning));
  $('coord-lon').disabled=Boolean(locked); $('coord-lat').disabled=Boolean(locked);
  $('apply-coordinates').disabled=Boolean(locked || (mode==='assessment'?candidates.length>=MAX_CANDIDATES:!routePick));
  $('apply-coordinates').textContent=mode==='assessment'?'Add candidate':routePick?`Set ${routePick}`:'Choose an endpoint first';
  $('run-assessment').textContent = running ? 'Running assessment…' : 'Run assessment';
  $('run-hint').textContent=running?'Computing accessibility and ranking…':hint || 'Ready to submit.';
  map?.setAddMode(Boolean(!locked && (mode==='routing'?routePick:adding && candidates.length<MAX_CANDIDATES)));
  map?.syncCandidates(candidates,COLORS,moveCandidate,Boolean(locked||mode!=='assessment'));
  updateRouteControls();
}
function renderCandidates() {
  const list=$('candidate-list'); list.replaceChildren();
  for(const c of candidates) {
    const row=document.createElement('div'); row.className='candidate-row';
    const badge=document.createElement('span'); badge.className='candidate-id'; badge.style.background=COLORS[c.id]; badge.textContent=c.id;
    const content=document.createElement('div');
    const input=document.createElement('input'); input.type='text'; input.maxLength=120; input.value=c.name; input.setAttribute('aria-label',`Name of candidate ${c.id}`);
    input.addEventListener('input',()=>{ c.name=input.value; invalidateResult(); updateControls(); });
    const coords=document.createElement('div'); coords.className='candidate-coords'; coords.textContent=c.coordinates.map(v=>v.toFixed(5)).join(', ');
    content.append(input,coords);
    const remove=document.createElement('button'); remove.type='button'; remove.className='candidate-remove'; remove.textContent='×'; remove.setAttribute('aria-label',`Remove candidate ${c.id}`);
    remove.addEventListener('click',()=>{ candidates=candidates.filter(item=>item.id!==c.id); changedCandidates(); });
    row.append(badge,content,remove); list.append(row);
  }
  updateControls();
}
function changedCandidates() { invalidateResult(); renderCandidates(); }
function moveCandidate(id, coordinates) {
  if (running || routeRunning || busy || mode!=='assessment' || !dataset || !coversStudyArea(coordinates,dataset.study_area)) {
    showMessage('Candidate must remain inside the study area.',true); updateControls(); return;
  }
  const candidate=candidates.find(c=>c.id===id);
  if(candidate) { candidate.coordinates=coordinates; showMessage(''); changedCandidates(); }
}
function onMapClick(longitude,latitude) {
  $('coordinates').textContent=`Lon ${longitude.toFixed(5)} · Lat ${latitude.toFixed(5)}`;
  if(mode==='routing'){
    if(!routePick||running||routeRunning||busy||!dataset)return;
    const coords=[longitude,latitude];if(!coversStudyArea(coords,dataset.study_area)){showMessage('Choose a point inside the Krakow study area.',true);return;}
    const key=routePick;routePick=key==='origin'&&!routePoints.destination?'destination':null;setRoutePoint(key,coords);showMessage('');return;
  }
  if (!adding || running || routeRunning || busy || !dataset) return;
  const coordinates=[longitude,latitude];
  if(!coversStudyArea(coordinates,dataset.study_area)) { showMessage('Choose a point inside the Krakow study area.',true); return; }
  try { candidates.push(nextCandidate(candidates,coordinates)); showMessage(''); changedCandidates(); }
  catch(error) { showMessage(error.message,true); }
}
function selectResult(id, zoom=false) {
  if(!lastAssessment) return;
  map.selectResult(id,zoom);
  for(const row of $('ranking-body').rows){const selected=row.dataset.id===id; row.classList.toggle('selected',selected); row.querySelector('button').setAttribute('aria-pressed',String(selected));}
  $('clear-selection').disabled=id===null;
  const selected=lastAssessment.results.find(r=>r.candidate.id===id);
  $('result-selection').textContent=selected?`Selected: ${selected.candidate.name} · snapping offset ${selected.snap_distance_m.toFixed(1)} m`:'All candidates shown.';
}
function renderAssessment(response, elapsed) {
  const rows=validateResults(response,candidates);
  const best=rows.filter(item=>item.rank===1).map(item=>`${item.candidate.name} (${item.score.toFixed(2)})`).join(', ');
  $('assessment-id').textContent=response.assessment_id;
  $('assessment-elapsed').textContent=`${(elapsed/1000).toFixed(2)} s`;
  $('assessment-best').textContent=best || '—';
  $('result-parameters').textContent=`${response.parameters.travel_time_s/60} min · ${response.parameters.direction}`;
  const warnings=response.metadata?.warnings ?? [];
  $('result-warning-count').textContent=`(${warnings.length})`;
  listText('assessment-warnings',warnings,'No warnings reported.');
  $('assessment-json').textContent=JSON.stringify(response,null,2);
  const tbody=$('ranking-body');tbody.replaceChildren();
  for(const r of rows){
    const tr=document.createElement('tr');tr.dataset.id=r.candidate.id;
    function cell(text){const td=document.createElement('td');td.textContent=text;tr.append(td);return td;}
    cell(r.rank);
    const td=cell('');const button=document.createElement('button');button.type='button';button.className='candidate-link';button.setAttribute('aria-pressed','false');
    const dot=document.createElement('span');dot.className='result-dot';dot.style.background=COLORS[r.candidate.id];
    button.append(dot,document.createTextNode(`${r.candidate.id} · ${r.candidate.name}`));button.addEventListener('click',()=>selectResult(r.candidate.id,true));td.append(button);
    for(const m of METRICS)cell(formatMetric(m.key,r.indicators[m.key]));cell(r.snap_distance_m.toFixed(1));cell(r.score.toFixed(2));tbody.append(tr);
  }
  const comparison=$('comparison');comparison.replaceChildren();
  for(const m of METRICS){const card=document.createElement('section');card.className='metric-card';const h=document.createElement('h4');h.textContent=`${m.label} (${m.unit})`;card.append(h);
    for(const b of metricBars(rows,m.key)){const row=document.createElement('div');row.className='metric-row';const label=document.createElement('div');label.className='metric-label';const name=document.createElement('span');name.textContent=b.id;const value=document.createElement('strong');value.textContent=b.value;label.append(name,value);row.append(label);
      if(b.width!==null){const track=document.createElement('div');track.className='metric-track';const fill=document.createElement('div');fill.className='metric-fill';fill.style.width=`${b.width}%`;fill.style.background=COLORS[b.id];track.append(fill);row.append(track);}card.append(row);}
    const note=document.createElement('div');note.className='metric-note';note.textContent='Raw values · scaled to largest value';card.append(note);comparison.append(card);
  }
  map.showResults(rows,COLORS,selectResult);
  lastAssessment=response;
  $('fit-results').disabled=false;selectResult(null);map.fitResults();
  $('assessment-result').hidden=false;
  $('assessment-status').textContent=`Assessment complete · ${rows.length} candidates.`;
  adding=false;
}
async function submitAssessment() {
  if(running || routeRunning || busy || mode!=='assessment') return;
  let payload;
  try { payload=prepareRequest(); } catch(error) { showMessage(error.message,true); return; }
  invalidateResult(); running=true; showMessage('');
  $('assessment-status').textContent='Running assessment…'; updateControls();
  const started=performance.now();
  try { renderAssessment(await runAssessment(payload),performance.now()-started); }
  catch(error) { invalidateResult(); $('assessment-status').textContent='Assessment failed. No ranking is available.'; const details=Array.isArray(error.details)?error.details.map(d=>`${d.field?d.field+': ':''}${d.message}`).join('; '):''; showMessage([error.code,error.message,details].filter(Boolean).join(' — '),true); }
  finally { running=false; updateControls(); }
}


function showMessage(message, error = false) {
  $('message').textContent = message;
  $('message').classList.toggle('error', error);
  $('message').hidden = !message;
}
function setStatus(message, state = '') {
  $('api-status').textContent = message;
  $('api-status').className = `status ${state}`;
}
function listText(id, items, fallback) {
  const ul = $(id); ul.replaceChildren();
  for (const text of items.length ? items : [fallback]) {
    const li = document.createElement('li'); li.textContent = text; ul.append(li);
  }
}
function showSources(sources) {
  const list = $('sources'); list.replaceChildren();
  if (!sources.length) { listText('sources', [], 'No source provenance available.'); return; }
  for (const source of sources) {
    const li = document.createElement('li');
    let url;
    try { url = new URL(source.url); } catch { /* Invalid URLs remain plain text. */ }
    if (url && ['https:', 'http:'].includes(url.protocol)) {
      const a = document.createElement('a'); a.href = url.href; a.textContent = source.name; a.target = '_blank'; a.rel = 'noopener noreferrer'; li.append(a);
    } else { li.append(document.createTextNode(source.name)); }
    const details = document.createElement('div'); details.className = 'muted small';
    details.textContent = `Version: ${source.version ?? 'Not recorded'} · Licence: ${source.licence ?? 'Not verified'} · Acquired: ${source.acquired_on ?? 'Not recorded'}`;
    li.append(details); list.append(li);
  }
}
function renderDataset(data) {
  const m = data.metadata;
  $('snapshot').textContent = m.snapshot_id;
  $('methodology').textContent = m.methodology_version;
  $('travel-model').textContent = m.travel_time_model;
  $('profiles').textContent = data.supported_profiles.join(', ');
  $('snap-tolerance').textContent = `${m.snap_tolerance_m} m`;
  $('competition').textContent = data.competition_available ? 'Available' : 'Unavailable';
  $('warning-count').textContent = `(${m.warnings.length})`;
  listText('warnings', m.warnings, 'No dataset warnings reported.');
  listText('assumptions', m.assumptions, 'No assumptions reported.');
  showSources(m.sources);
}
function clearDataset() {
  for (const id of ['snapshot','methodology','travel-model','profiles','snap-tolerance','competition','warning-count']) $(id).textContent = '—';
  listText('warnings', [], 'Dataset not loaded.');
  $('assumptions').replaceChildren(); $('sources').replaceChildren();
  map?.clearStudyArea(); $('fit-area').disabled = true;
}
async function refreshDataset() {
  if (busy || running || routeRunning) return;
  busy = true; dataset=null; invalidateResult(); invalidateRoute(); updateControls(); $('refresh').disabled = true; $('fit-area').disabled = true;
  clearDataset(); setStatus('Connecting…'); showMessage(mapWarning, Boolean(mapWarning));
  try {
    const health = await getHealth();
    if (health.status !== 'ready') throw new Error('API is not ready.');
    const loaded = await getDataset();
    renderDataset(loaded);
    setStatus('API ready', 'ready');
    if (map) {
      try { map.setStudyArea(loaded.study_area); dataset=loaded; if (!dataset.competition_available) $('weight-comp').value='0'; $('fit-area').disabled = false; }
      catch (error) { showMessage(`Dataset loaded, but the boundary cannot be displayed: ${error.message}`, true); }
    }
  } catch (error) {
    clearDataset(); setStatus('Dataset unavailable', 'error');
    showMessage(`${error.message}${mapWarning ? ` ${mapWarning}` : ''}`, true);
  } finally { busy = false; updateControls(); }
}
try {
  map = initializeMap($('map'), onMapClick, notice => {
    $('basemap-notice').textContent = notice;
    $('basemap-notice').hidden = !notice;
  });
} catch (error) { mapWarning = error.message; showMessage(mapWarning, true); }
$('refresh').addEventListener('click', refreshDataset);
$('map-size').addEventListener('click',()=>{
  const expanded=$('map').classList.toggle('map-expanded');
  $('map-size').setAttribute('aria-pressed',String(expanded));
  $('map-size').textContent=expanded?'Compact map':'Expand map';
  map?.map.invalidateSize({pan:false});
});
$('coordinate-form').addEventListener('submit',event=>{
  event.preventDefault();
  if($('apply-coordinates').disabled || !dataset || !map) return;
  const lon=$('coord-lon').valueAsNumber, lat=$('coord-lat').valueAsNumber;
  if(!coversStudyArea([lon,lat],dataset.study_area)){showMessage('Enter valid coordinates inside the Krakow study area.',true);return;}
  if(mode==='assessment') adding=true;
  onMapClick(lon,lat);
  $('coordinate-form').reset();
});
$('fit-area').addEventListener('click', () => map?.fitStudyArea());
$('fit-results').addEventListener('click',()=>map?.fitResults());
$('clear-selection').addEventListener('click',()=>selectResult(null));
$('add-mode').addEventListener('click',()=>{adding=!adding;updateControls();});
$('load-demo').addEventListener('click',()=>{ if(candidates.length && !confirm('Replace existing candidates with the three example locations?')) return; const demo=exampleCandidates(); if(!demo.every(c=>coversStudyArea(c.coordinates,dataset?.study_area))) {showMessage('Example locations are outside the current study area.',true);return;} candidates=demo; showMessage(''); changedCandidates(); });
$('clear-candidates').addEventListener('click',()=>{ candidates=[];showMessage('');changedCandidates(); });
for(const id of ['direction','cutoff',...Object.values(weightFields)]) $(id).addEventListener('input',()=>{invalidateResult();updateControls();});
$('reset-weights').addEventListener('click',()=>{for(const [key,id] of Object.entries(weightFields)) $(id).value=DEFAULT_WEIGHTS[key];invalidateResult();updateControls();});
$('run-assessment').addEventListener('click',submitAssessment);
$('mode-assessment').addEventListener('click',()=>setMode('assessment'));
$('mode-routing').addEventListener('click',()=>setMode('routing'));
for(const key of ['origin','destination'])$('pick-'+key).addEventListener('click',()=>{routePick=routePick===key?null:key;updateControls();});
$('route-example').addEventListener('click',()=>{const demo=exampleCandidates();routePoints={origin:demo[0].coordinates,destination:demo[2].coordinates};routePick=null;invalidateRoute();updateControls();});
$('route-clear').addEventListener('click',()=>{routePoints={origin:null,destination:null};routePick='origin';invalidateRoute();updateControls();});
$('route-swap').addEventListener('click',()=>{routePoints={origin:routePoints.destination,destination:routePoints.origin};routePick=null;invalidateRoute();updateControls();});
$('route-optimisation').addEventListener('change',()=>{invalidateRoute();updateControls();});
$('run-route').addEventListener('click',submitRoute);$('fit-route').addEventListener('click',()=>map?.fitRoute());
$('export-assessment-csv').addEventListener('click',()=>{if(lastAssessment)downloadFile(assessmentCsv(lastAssessment),'assessment.csv','text/csv;charset=utf-8');});
$('export-assessment-geojson').addEventListener('click',()=>{if(lastAssessment)downloadFile(JSON.stringify(assessmentGeoJson(lastAssessment),null,2),'assessment.geojson','application/geo+json');});
$('export-route-csv').addEventListener('click',()=>{if(lastRoute)downloadFile(routeCsv(lastRoute.response,lastRoute.payload),'route.csv','text/csv;charset=utf-8');});
$('export-route-geojson').addEventListener('click',()=>{if(lastRoute)downloadFile(JSON.stringify(routeGeoJson(lastRoute.response,lastRoute.payload),null,2),'route.geojson','application/geo+json');});
refreshDataset();
