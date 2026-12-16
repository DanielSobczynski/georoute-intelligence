"""TD-02: sequential live HTTP benchmark on the original MVP snapshot."""
import argparse
import itertools
import json
import math
from pathlib import Path
from statistics import median
from time import perf_counter
from datetime import datetime, timezone

import httpx
from shapely.geometry import shape, Point
from backend.examples.api_contract_demo import ASSESSMENT, SNAPSHOT, operations, validate_json

ROOT = Path(__file__).resolve().parents[2]
# Three baseline points plus two previously exercised in the WebGIS.
CANDIDATES = ASSESSMENT['candidates'] + [
    {'id': 'D', 'name': 'West test location', 'coordinates': [19.84800, 50.08314]},
    {'id': 'E', 'name': 'Southwest test location', 'coordinates': [19.89731, 50.03720]},
]


def percentile(values, p):
    values = sorted(values)
    if not values or not 0 <= p <= 100:
        raise ValueError('Invalid percentile input')
    index = (len(values)-1)*p/100
    lo, hi = math.floor(index), math.ceil(index)
    return values[lo] + (values[hi]-values[lo])*(index-lo)


def stats(values):
    return dict(samples=len(values), min_ms=min(values), median_ms=median(values),
                p95_ms=percentile(values,95), max_ms=max(values))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8000')
    parser.add_argument('--assessment-runs', type=int, default=3, choices=range(2,11))
    args = parser.parse_args()
    output = ROOT/'data/processed/api_performance_report.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    report = {'started_utc':datetime.now(timezone.utc).isoformat(), 'snapshot_id':SNAPSHOT,
              'candidates':CANDIDATES,'routes':[], 'assessments':[], 'errors':[],
              'conditions':'Sequential loopback HTTP; includes response transfer, excludes browser rendering and client JSON validation. Initial cache state unknown unless server restarted immediately before test.'}
    try:
        with httpx.Client(base_url=args.base_url, timeout=120) as c:
            h=c.get('/api/v1/health');h.raise_for_status()
            if h.json()['status']!='ready': raise RuntimeError('Server not ready')
            d=c.get('/api/v1/datasets');d.raise_for_status(); d=d.json()
            if d['metadata']['snapshot_id']!=SNAPSHOT: raise RuntimeError('Unexpected snapshot')
            boundary=shape(d['study_area'])
            if not all(boundary.covers(Point(*v['coordinates'])) for v in CANDIDATES):
                raise RuntimeError('Benchmark points must be inside the study area')
            s=c.get('/openapi.json');s.raise_for_status(); schema=s.json(); ops=operations(schema)
            def post(path,payload):
                op=ops[(path,'post')];validate_json(schema,op,payload)
                t=perf_counter();r=c.post(path,json=payload);ms=(perf_counter()-t)*1000
                r.raise_for_status();body=r.json();validate_json(schema,op,body,200)
                if body['metadata']['snapshot_id']!=SNAPSHOT: raise AssertionError('Snapshot mismatch')
                return body,ms,len(r.content)
            for a,b in itertools.permutations(CANDIDATES,2):
                for mode in ('distance','time'):
                    payload={'origin':a['coordinates'],'destination':b['coordinates'],'optimisation':mode,'profile':'driving'}
                    body,ms,size=post('/api/v1/routes',payload)
                    report['routes'].append(dict(origin=a['id'],destination=b['id'],optimisation=mode,elapsed_ms=ms,response_bytes=size,distance_m=body['distance_m'],travel_time_s=body['travel_time_s']))
            report['route_summary']=stats([r['elapsed_ms'] for r in report['routes']]);print('Routes:',report['route_summary'])
            payload={**ASSESSMENT,'candidates':CANDIDATES}
            previous=None
            for i in range(args.assessment_runs):
                body,ms,size=post('/api/v1/assessments',payload)
                rows=body['results']; ids={r['candidate']['id'] for r in rows}
                if ids!={r['id'] for r in CANDIDATES} or len(rows)!=5: raise AssertionError('Incomplete ranking')
                for r in rows:
                    if not shape(r['accessibility_geometry']).is_valid: raise AssertionError('Invalid geometry')
                stable=[(r['candidate']['id'],r['indicators'],r['score'],r['rank']) for r in rows]
                if previous is not None and stable!=previous: raise AssertionError('Repeated ranking differs')
                previous=stable
                report['assessments'].append(dict(run=i+1,elapsed_ms=ms,response_bytes=size,ranking=[r['candidate']['id'] for r in rows]))
                print(f'Assessment {i+1}: {ms/1000:.3f} s, {size:,} bytes')
            report['assessment_summary']=stats([r['elapsed_ms'] for r in report['assessments']])
    except Exception as exc:
        report['errors'].append(str(exc));print(f'[FAIL] {exc}')
    finally:
        report['route_target_met']=len(report['routes'])==40 and max(r['elapsed_ms'] for r in report['routes'])<=2000
        report['assessment_target_met']=len(report['assessments'])==args.assessment_runs and max(r['elapsed_ms'] for r in report['assessments'])<=15000
        report['passed']=not report['errors'] and report['route_target_met'] and report['assessment_target_met']
        output.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
        print('Route target:', 'PASS' if report['route_target_met'] else 'FAIL')
        print('Assessment target:', 'PASS' if report['assessment_target_met'] else 'FAIL')
        print('Evidence:',output)
    return 0 if report['passed'] else 1

if __name__=='__main__': raise SystemExit(main())
