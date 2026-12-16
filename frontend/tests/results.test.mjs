import {test} from 'node:test';
import assert from 'node:assert/strict';
import {validGeometry,validateResults,formatMetric,metricBars} from '../js/results.js';
import {exampleCandidates} from '../js/assessment.js';
const candidates=exampleCandidates();
const ring=[[19.9,50],[20,50],[20,50.1],[19.9,50]];
const polygon={type:'Polygon',coordinates:[ring]};
function result(c,rank,score){return {candidate:c,rank,score,snapped_coordinates:c.coordinates,snap_distance_m:0,accessibility_geometry:polygon,indicators:{accessible_population:100,mean_travel_time_s:120,competitor_count:0}};}
const fixture=()=>({assessment_id:'test',results:[result(candidates[0],3,0),result(candidates[1],1,100),result(candidates[2],2,50)]});
test('supports all contract geometry types',()=>{assert.ok(validGeometry(polygon));assert.ok(validGeometry({type:'MultiPolygon',coordinates:[[ring],[ring]]}));assert.ok(validGeometry({type:'Point',coordinates:[19.9,50]}));});
test('rejects invalid rings and coordinates',()=>{assert.equal(validGeometry({type:'Polygon',coordinates:[ring.slice(0,3)]}),false);assert.equal(validGeometry({type:'Point',coordinates:[NaN,50]}),false);assert.equal(validGeometry({type:'LineString',coordinates:ring}),false);});
test('ranking is sorted without mutating server response',()=>{const r=fixture();assert.deepEqual(validateResults(r,candidates).map(x=>x.candidate.id),['B','C','A']);assert.equal(r.results[0].candidate.id,'A');});
test('ties preserve shared rank and deterministic candidate order',()=>{const r=fixture();r.results[2].rank=1;r.results[2].score=100;assert.deepEqual(validateResults(r,candidates).map(x=>x.rank),[1,1,3]);});
test('reject incomplete duplicate or unexpected candidates',()=>{const a=fixture();a.results.pop();assert.throws(()=>validateResults(a,candidates));const b=fixture();b.results[2]=b.results[0];assert.throws(()=>validateResults(b,candidates));});
test('reject invalid score, missing indicator or geometry',()=>{for(const modify of [r=>r.score=101,r=>delete r.indicators.competitor_count,r=>r.accessibility_geometry=null]){const data=fixture();modify(data.results[0]);assert.throws(()=>validateResults(data,candidates));}});
test('null is not zero; time is converted to minutes',()=>{assert.equal(formatMetric('mean_travel_time_s',null),'N/A');assert.equal(formatMetric('competitor_count',0),'0');assert.equal(formatMetric('mean_travel_time_s',90),'1.50');});
test('comparison bars handle zero, missing and relative magnitude',()=>{const r=fixture().results;r[0].indicators.competitor_count=null;r[1].indicators.competitor_count=0;r[2].indicators.competitor_count=5;assert.deepEqual(metricBars(r,'competitor_count').map(b=>b.width),[null,0,100]);r[2].indicators.competitor_count=0;assert.deepEqual(metricBars(r,'competitor_count').map(b=>b.width),[null,0,0]);});
