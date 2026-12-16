import {validCoordinates,coversStudyArea} from './assessment.js';
export function buildRouteRequest(points,optimisation,studyArea){
  if(!studyArea)throw new Error('Wait for the study area to load.');
  if(!validCoordinates(points.origin)||!validCoordinates(points.destination))throw new Error('Select origin and destination.');
  if(![points.origin,points.destination].every(c=>coversStudyArea(c,studyArea)))throw new Error('Both endpoints must be inside the study area.');
  if(!['time','distance'].includes(optimisation))throw new Error('Invalid optimisation.');
  return {origin:[...points.origin],destination:[...points.destination],optimisation,profile:'driving'};
}
export function validateRoute(r,request){
  const g=r?.geometry;
  const valid=g?.type==='Point'?validCoordinates(g.coordinates):g?.type==='LineString'&&Array.isArray(g.coordinates)&&g.coordinates.length>=2&&g.coordinates.every(validCoordinates);
  if(!valid||r.optimisation!==request.optimisation||!validCoordinates(r.snapped_origin)||!validCoordinates(r.snapped_destination)||!['distance_m','travel_time_s','origin_snap_distance_m','destination_snap_distance_m'].every(k=>typeof r[k]==='number'&&Number.isFinite(r[k])&&r[k]>=0))throw new Error('Invalid route response.');
  return r;
}
