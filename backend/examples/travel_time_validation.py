"""TD-03: collect static-model predictions and compare independently acquired reference observations."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, median
from datetime import datetime, timezone
import httpx
from backend.examples.api_contract_demo import ASSESSMENT, SNAPSHOT

ROOT=Path(__file__).resolve().parents[2]
POINTS={c['id']:c for c in ASSESSMENT['candidates']}
FIELDS=['sample_id','origin_id','destination_id','origin_lon','origin_lat','destination_lon','destination_lat','snapshot_id','model_time_s','model_distance_m','origin_snap_m','destination_snap_m','reference_kind','reference_source','observed_at','reference_time_s','reference_distance_m','route_comparability','notes']
KINDS={'observed','external_estimate'}


def error_metrics(pairs):
    errors=[m-r for m,r in pairs]
    return {'samples':len(pairs),'mean_signed_error_s':mean(errors),
            'mae_s':mean(map(abs,errors)),'rmse_s':math.sqrt(mean(e*e for e in errors)),
            'mape_pct':100*mean(abs(m-r)/r for m,r in pairs),
            'median_model_reference_ratio':median(m/r for m,r in pairs)}


def collect(path,base_url):
    if path.exists(): raise FileExistsError(f'{path} exists; use another --csv path to avoid losing observations')
    rows=[]
    with httpx.Client(base_url=base_url,timeout=120) as c:
        d=c.get('/api/v1/datasets');d.raise_for_status()
        if d.json()['metadata']['snapshot_id']!=SNAPSHOT:raise ValueError('Unexpected snapshot')
        for a,b in [('A','B'),('B','A'),('A','C'),('C','A'),('B','C'),('C','B')]:
            # Snap first, then use exactly those network endpoints for the validation request.
            payload={'origin':POINTS[a]['coordinates'],'destination':POINTS[b]['coordinates'],'optimisation':'time','profile':'driving'}
            r=c.post('/api/v1/routes',json=payload);r.raise_for_status();r=r.json()
            row=dict(zip(FIELDS,['']*len(FIELDS)))
            row.update(sample_id=f'{a}-{b}',origin_id=a,destination_id=b,
                       origin_lon=r['snapped_origin'][0],origin_lat=r['snapped_origin'][1],
                       destination_lon=r['snapped_destination'][0],destination_lat=r['snapped_destination'][1],
                       snapshot_id=r['metadata']['snapshot_id'],model_time_s=r['travel_time_s'],model_distance_m=r['distance_m'],
                       origin_snap_m=r['origin_snap_distance_m'],destination_snap_m=r['destination_snap_distance_m'])
            if row['snapshot_id']!=SNAPSHOT or row['model_time_s']<=0:raise ValueError('Invalid prediction')
            rows.append(row)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
    print('Predictions exported:',path)
    print('Fill reference_kind, reference_source, observed_at, reference_time_s, route_comparability (same/different/unknown), optionally reference_distance_m and notes. No reference data has been generated.')


def compare(path):
    with path.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    if not rows:raise ValueError('No samples')
    groups={k:[] for k in KINDS};same_route={k:[] for k in KINDS};missing=[];comparisons=[];seen=set()
    for r in rows:
        sid=r['sample_id']
        if not sid or sid in seen:raise ValueError('Missing or duplicate sample ID')
        seen.add(sid)
        if r['snapshot_id']!=SNAPSHOT:raise ValueError(f'{sid}: unexpected snapshot')
        if not r['reference_time_s'].strip():missing.append(sid);continue
        kind=r['reference_kind'].strip();route=r['route_comparability'].strip()
        if kind not in KINDS or route not in {'same','different','unknown'} or not r['reference_source'].strip() or not r['observed_at'].strip():
            raise ValueError(f'{sid}: missing reference provenance or route comparability')
        m=float(r['model_time_s']);ref=float(r['reference_time_s'])
        if not all(math.isfinite(x) and x>0 for x in (m,ref)):raise ValueError(f'{sid}: invalid time')
        groups[kind].append((m,ref))
        if route=='same':same_route[kind].append((m,ref))
        comparisons.append({'sample_id':sid,'reference_kind':kind,'reference_source':r['reference_source'],'observed_at':r['observed_at'],'route_comparability':route,'model_time_s':m,'reference_time_s':ref,'signed_error_s':m-ref,'absolute_percentage_error':100*abs(m-ref)/ref})
    report={'generated_utc':datetime.now(timezone.utc).isoformat(),'snapshot_id':SNAPSHOT,'samples':comparisons,'missing_reference_ids':missing,'metrics_all_routes':{k:error_metrics(v) for k,v in groups.items() if v},'metrics_same_route_only':{k:error_metrics(v) for k,v in same_route.items() if v},'status':'reference_comparison_available' if comparisons else 'reference_data_pending','limitations':'External estimates are not observed ground truth. Different routes confound speed-model validation. Small sample; no accuracy acceptance threshold defined.'}
    target=path.parent/'travel_time_validation_report.json';target.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(report['metrics_all_routes'],indent=2));print('Missing reference samples:',len(missing));print('Status:',report['status']);print('Evidence:',target)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['collect','compare']);p.add_argument('--base-url',default='http://127.0.0.1:8000');p.add_argument('--csv',type=Path,default=ROOT/'data/processed/travel_time_validation.csv');a=p.parse_args()
    if a.action=='collect':collect(a.csv,a.base_url)
    else:compare(a.csv)

if __name__=='__main__':main()
