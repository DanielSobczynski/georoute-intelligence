// CSV uses raw SI units, invariant decimal separators and empty cells for nulls.
// Prefix spreadsheet-formula-like text (including candidate names) to prevent execution.
export function csvCell(value){
  if(value===null||value===undefined)return '';
  let s=String(value);
  if(typeof value==='string' && /^[\s\u0000-\u001f]*[=+\-@\t\r\n]/.test(s))s="'"+s;
  return '"'+s.replaceAll('"','""')+'"';
}
function csv(rows){return '\uFEFF'+rows.map(row=>row.map(csvCell).join(',')).join('\r\n')+'\r\n';}
function context(response){const p=response.parameters;return {assessment_id:response.assessment_id,snapshot_id:response.metadata?.snapshot_id??null,methodology_version:response.metadata?.methodology_version??null,direction:p.direction,profile:p.profile,cutoff_s:p.travel_time_s,weight_population:response.normalised_weights.accessible_population,weight_time:response.normalised_weights.mean_travel_time,weight_competition:response.normalised_weights.competitor_count};}
function assessmentProperties(response,r){return {...context(response),candidate_id:r.candidate.id,candidate_name:r.candidate.name,longitude:r.candidate.coordinates[0],latitude:r.candidate.coordinates[1],snapped_longitude:r.snapped_coordinates[0],snapped_latitude:r.snapped_coordinates[1],snap_distance_m:r.snap_distance_m,...r.indicators,score_population:r.criterion_scores?.accessible_population??null,score_time:r.criterion_scores?.mean_travel_time??null,score_competition:r.criterion_scores?.competitor_count??null,score:r.score,rank:r.rank};}
function table(objects){const keys=Object.keys(objects[0]);return csv([keys,...objects.map(r=>keys.map(k=>r[k]))]);}
export function assessmentCsv(response){return table(response.results.map(r=>assessmentProperties(response,r)));}
export function assessmentGeoJson(response){return {type:'FeatureCollection',metadata:response.metadata,parameters:response.parameters,normalised_weights:response.normalised_weights,features:response.results.map(r=>({type:'Feature',id:r.candidate.id,geometry:r.accessibility_geometry,properties:assessmentProperties(response,r)}))};}
function routeProperties(r,p){return {snapshot_id:r.metadata?.snapshot_id??null,methodology_version:r.metadata?.methodology_version??null,profile:p.profile,optimisation:r.optimisation,distance_m:r.distance_m,travel_time_s:r.travel_time_s,origin_longitude:p.origin[0],origin_latitude:p.origin[1],destination_longitude:p.destination[0],destination_latitude:p.destination[1],snapped_origin_longitude:r.snapped_origin[0],snapped_origin_latitude:r.snapped_origin[1],snapped_destination_longitude:r.snapped_destination[0],snapped_destination_latitude:r.snapped_destination[1],origin_snap_distance_m:r.origin_snap_distance_m,destination_snap_distance_m:r.destination_snap_distance_m};}
export function routeCsv(r,p){return table([routeProperties(r,p)]);}
export function routeGeoJson(r,p){return {type:'FeatureCollection',metadata:r.metadata,features:[{type:'Feature',geometry:r.geometry,properties:routeProperties(r,p)}]};}
export function downloadFile(content,name,type){const url=URL.createObjectURL(new Blob([content],{type}));const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
