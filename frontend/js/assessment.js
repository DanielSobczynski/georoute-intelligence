// Pure client-side request preparation. The API remains authoritative for spatial validation.
export const MAX_CANDIDATES = 5;
export const CRITERIA = ['accessible_population', 'mean_travel_time', 'competitor_count'];
export const DEFAULT_WEIGHTS = Object.freeze({accessible_population: 60, mean_travel_time: 40, competitor_count: 0});
export const COLORS = Object.freeze({A:'#286da8', B:'#21846e', C:'#a76a22', D:'#8855a5', E:'#b94d61'});
export const exampleCandidates = () => [
  {id:'A', name:'Western Krakow', coordinates:[19.9100,50.0600]},
  {id:'B', name:'Southern Krakow', coordinates:[19.9300,50.0200]},
  {id:'C', name:'Nowa Huta', coordinates:[20.0370,50.0720]},
];
export function validCoordinates(c) {
  return Array.isArray(c) && c.length === 2 && c.every(Number.isFinite) && Math.abs(c[0]) <= 180 && Math.abs(c[1]) <= 90;
}
export function nextCandidate(candidates, coordinates) {
  if (!validCoordinates(coordinates)) throw new Error('Invalid coordinates.');
  const id = Object.keys(COLORS).find(id => !candidates.some(c => c.id === id));
  if (!id || candidates.length >= MAX_CANDIDATES) throw new Error('A maximum of five candidates is allowed.');
  return {id, name:`Candidate ${id}`, coordinates:[...coordinates]};
}
export function normaliseWeights(weights) {
  const values = CRITERIA.map(key => weights[key]);
  if (values.some(v => !Number.isFinite(v) || v < 0 || v > 100)) throw new Error('Enter weights between 0 and 100.');
  if (values[0] + values[1] <= 0) throw new Error('Population or travel time must have a positive weight.');
  const total = values.reduce((a,b) => a+b, 0);
  return Object.fromEntries(CRITERIA.map((key,i) => [key, values[i] / total]));
}
export function buildRequest(candidates, minutes, direction, weights, competitionAvailable) {
  if (candidates.length < 2 || candidates.length > 5) throw new Error('Add two to five candidates.');
  if (new Set(candidates.map(c => c.id)).size !== candidates.length) throw new Error('Candidate IDs must be unique.');
  if (candidates.some(c => !c.name.trim() || c.name.trim().length > 120 || !validCoordinates(c.coordinates))) throw new Error('Each candidate needs a valid name and coordinates.');
  if (!Number.isInteger(minutes) || minutes < 1 || minutes > 30) throw new Error('Choose a travel time from 1 to 30 minutes.');
  if (!['inbound','outbound'].includes(direction)) throw new Error('Invalid analysis direction.');
  normaliseWeights(weights);
  if (!competitionAvailable && weights.competitor_count > 0) throw new Error('Competition data unavailable; set its weight to zero.');
  return {candidates:candidates.map(c => ({id:c.id,name:c.name.trim(),coordinates:[...c.coordinates]})), travel_time_s:minutes*60, direction, profile:'driving', weights:{...weights}};
}
// Ray crossing with explicit boundary handling; no GIS dependency in browser.
function ringRelation(point, ring) {
  const [x,y] = point; let inside=false;
  for(let i=0,j=ring.length-1;i<ring.length;j=i++) {
    const [ax,ay]=ring[j], [bx,by]=ring[i];
    const dx=bx-ax,dy=by-ay,len2=dx*dx+dy*dy;
    if(len2>0) {
      const t=((x-ax)*dx+(y-ay)*dy)/len2;
      if(t>=0 && t<=1 && Math.hypot(x-ax-t*dx,y-ay-t*dy)<=1e-10) return 0;
    }
    if ((ay>y)!==(by>y) && x < (bx-ax)*(y-ay)/(by-ay)+ax) inside=!inside;
  }
  return inside?1:-1;
}
export function coversStudyArea(point, geometry) {
  if (!validCoordinates(point) || !geometry) return false;
  const polys=geometry.type==='Polygon'?[geometry.coordinates]:geometry.type==='MultiPolygon'?geometry.coordinates:[];
  return polys.some(([outer,...holes]) => ringRelation(point,outer)>=0 && !holes.some(ring=>ringRelation(point,ring)===1));
}
