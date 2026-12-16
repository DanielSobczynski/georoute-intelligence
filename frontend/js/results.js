import {validCoordinates, COLORS} from './assessment.js';
export const METRICS = [
  {key:'accessible_population', label:'Accessible population', unit:'people'},
  {key:'mean_travel_time_s', label:'Mean travel time', unit:'min'},
  {key:'competitor_count', label:'Competitors', unit:'POI'},
];
const nonnegative = v => typeof v === 'number' && Number.isFinite(v) && v >= 0;
const ring = r => Array.isArray(r) && r.length >= 4 && r.every(validCoordinates) && r[0][0] === r.at(-1)[0] && r[0][1] === r.at(-1)[1];
const polygon = p => Array.isArray(p) && p.length > 0 && p.every(ring);
export function validGeometry(g) {
  return g?.type === 'Point' ? validCoordinates(g.coordinates) : g?.type === 'Polygon' ? polygon(g.coordinates) : g?.type === 'MultiPolygon' ? Array.isArray(g.coordinates) && g.coordinates.length > 0 && g.coordinates.every(polygon) : false;
}
export function validateResults(response, expected) {
  const rows=response?.results;
  if (!response?.assessment_id || !Array.isArray(rows) || rows.length !== expected.length) throw new Error('Unexpected assessment response.');
  const ids=new Set(expected.map(c=>c.id));
  for(const r of rows) {
    if (!ids.delete(r?.candidate?.id) || !Object.hasOwn(COLORS,r.candidate.id) || typeof r.candidate.name !== 'string' || !validCoordinates(r.candidate.coordinates) || !validCoordinates(r.snapped_coordinates) || !validGeometry(r.accessibility_geometry) || !nonnegative(r.snap_distance_m) || !Number.isInteger(r.rank) || r.rank<1 || !nonnegative(r.score) || r.score>100 || !Number.isInteger(r.indicators?.accessible_population) || r.indicators.accessible_population<0 || !(r.indicators.mean_travel_time_s===null || nonnegative(r.indicators.mean_travel_time_s)) || !(r.indicators.competitor_count===null || (Number.isInteger(r.indicators.competitor_count) && r.indicators.competitor_count>=0))) throw new Error('Invalid candidate result received.');
  }
  return [...rows].sort((a,b)=>a.rank-b.rank || a.candidate.id.localeCompare(b.candidate.id));
}
const num = new Intl.NumberFormat('en-GB');
export function formatMetric(key,value) {
  if(value===null || value===undefined) return 'N/A';
  return key==='mean_travel_time_s' ? (value/60).toFixed(2) : num.format(value);
}
export function metricBars(rows,key) {
  const max=Math.max(0,...rows.map(r=>r.indicators[key]??0));
  return rows.map(r=>({id:r.candidate.id,value:formatMetric(key,r.indicators[key]),width:r.indicators[key]===null?null:max?100*r.indicators[key]/max:0}));
}
