"""Read-only snapshot audit for TD-04; never repairs or modifies data."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID
import os
import math

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = '94852227-18a3-4a53-a532-125ce034d984'
BASELINE = dict(nodes=21467, edges=47886, demand_points=33657, matched_demand=29007,
                total_population=1162391, matched_population=1117747,
                poi=11073, matched_poi=10664, competitors=131, matched_competitors=129)


def coverage(matched, total):
    return 100 * matched / total if total else None


def evaluate(counts, invalid, status, warning_accepted, original):
    checks = {f'baseline_{key}': counts[key] == expected for key, expected in BASELINE.items()} if original else {}
    checks.update({f'zero_{key}': value == 0 for key, value in invalid.items()})
    checks['snapshot_eligible'] = status == 'validated' or (status == 'validated_with_warnings' and warning_accepted is True)
    checks['nonempty_network_and_population'] = all(counts[k] > 0 for k in ('nodes','edges','demand_points','total_population'))
    rates = {name: coverage(counts[a],counts[b]) for name,a,b in [
        ('population','matched_population','total_population'),('demand','matched_demand','demand_points'),
        ('poi','matched_poi','poi'),('competitors','matched_competitors','competitors')]}
    targets = dict(population=95,demand=90,poi=90,competitors=95)
    warnings = [f'{key} coverage {rates[key]:.2f}% below {target}%' if rates[key] is not None else f'{key} coverage unavailable'
                for key,target in targets.items() if rates[key] is None or rates[key] < target]
    return checks, rates, warnings


def main():
    import psycopg
    from dotenv import load_dotenv
    load_dotenv(ROOT/'.env')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot-id',type=UUID,default=UUID(os.getenv('GEOROUTE_SNAPSHOT_ID') or SNAPSHOT))
    args=p.parse_args(); sid=args.snapshot_id
    output=ROOT/'data/processed/data_quality_audit.json'; output.parent.mkdir(parents=True,exist_ok=True)
    report={'snapshot_id':str(sid),'created_utc':datetime.now(timezone.utc).isoformat(),'passed':False}
    try:
        with psycopg.connect(host=os.environ['POSTGRES_HOST'],port=os.environ['POSTGRES_PORT'],dbname=os.environ['POSTGRES_DB'],user=os.environ['POSTGRES_USER'],password=os.environ['POSTGRES_PASSWORD'],connect_timeout=10) as conn:
            conn.read_only=True
            conn.isolation_level=psycopg.IsolationLevel.REPEATABLE_READ
            with conn.cursor() as cur:
                def query(sql, *params):
                    cur.execute(sql,params); return cur.fetchone()
                row=query('SELECT status, metadata, ST_IsValid(coverage) AND NOT ST_IsEmpty(coverage) AND ST_SRID(coverage)=4326 FROM public.dataset_snapshot WHERE snapshot_id=%s',sid)
                if row is None: raise LookupError('Snapshot missing')
                status,metadata,valid_extent=row
                counts={}; invalid={}
                counts['nodes'],invalid['node_geometry']=query('''SELECT count(*), count(*) FILTER (WHERE geom IS NULL OR ST_IsEmpty(geom) OR NOT ST_IsValid(geom) OR ST_SRID(geom)<>4326 OR ST_X(geom) NOT BETWEEN -180 AND 180 OR ST_Y(geom) NOT BETWEEN -90 AND 90) FROM public.road_node WHERE snapshot_id=%s''',sid)
                counts['edges'],invalid['edge_geometry'],invalid['edge_cost']=query('''SELECT count(*), count(*) FILTER (WHERE geom IS NULL OR ST_IsEmpty(geom) OR NOT ST_IsValid(geom) OR ST_SRID(geom)<>4326 OR ST_Length(geom)<=0), count(*) FILTER (WHERE length_m IS NULL OR speed_kph IS NULL OR travel_time_s IS NULL OR NOT (length_m>0 AND length_m<'Infinity'::float8 AND speed_kph>0 AND speed_kph<'Infinity'::float8 AND travel_time_s>0 AND travel_time_s<'Infinity'::float8)) FROM public.road_edge WHERE snapshot_id=%s''',sid)
                counts['demand_points'],counts['matched_demand'],counts['total_population'],counts['matched_population'],invalid['demand_values']=query('''SELECT count(*),count(node_id),coalesce(sum(population),0),coalesce(sum(population) FILTER (WHERE node_id IS NOT NULL),0),count(*) FILTER (WHERE population IS NULL OR population<0 OR geom IS NULL OR ST_IsEmpty(geom) OR NOT ST_IsValid(geom) OR ST_SRID(geom)<>4326 OR snap_distance_m IS NULL OR NOT (snap_distance_m>=0 AND snap_distance_m<'Infinity'::float8)) FROM public.demand_point WHERE snapshot_id=%s''',sid)
                counts['poi'],counts['matched_poi'],counts['competitors'],counts['matched_competitors'],invalid['poi_values']=query('''SELECT count(*),count(node_id),count(*) FILTER (WHERE category='fitness_centre'),count(node_id) FILTER (WHERE category='fitness_centre'),count(*) FILTER (WHERE geom IS NULL OR ST_IsEmpty(geom) OR NOT ST_IsValid(geom) OR ST_SRID(geom)<>4326 OR snap_distance_m IS NULL OR NOT (snap_distance_m>=0 AND snap_distance_m<'Infinity'::float8)) FROM public.poi WHERE snapshot_id=%s''',sid)
                invalid['coverage_geometry']=0 if valid_extent else 1
                invalid['edge_reference']=query('''SELECT count(*) FROM public.road_edge e LEFT JOIN public.road_node a ON a.snapshot_id=e.snapshot_id AND a.node_id=e.u LEFT JOIN public.road_node b ON b.snapshot_id=e.snapshot_id AND b.node_id=e.v WHERE e.snapshot_id=%s AND (a.node_id IS NULL OR b.node_id IS NULL)''',sid)[0]
                for table in ('demand_point','poi'):
                    invalid[table+'_reference']=query(f'''SELECT count(*) FROM public.{table} p LEFT JOIN public.road_node n ON p.snapshot_id=n.snapshot_id AND p.node_id=n.node_id WHERE p.snapshot_id=%s AND p.node_id IS NOT NULL AND n.node_id IS NULL''',sid)[0]
                invalid['competitor_view_mismatch']=abs(query('SELECT count(*) FROM public.competitor WHERE snapshot_id=%s',sid)[0]-counts['competitors'])
                # Exclude invalid weights from diagnostics; the hard check above still fails.
                speeds=query('''SELECT min(speed_kph), percentile_cont(ARRAY[0.05,0.5,0.95]) WITHIN GROUP (ORDER BY speed_kph), max(speed_kph),count(*) FILTER (WHERE speed_kph>140),count(*) FILTER (WHERE abs(travel_time_s-length_m*3.6/speed_kph)>1.0) FROM public.road_edge WHERE snapshot_id=%s AND length_m>0 AND length_m<'Infinity'::float8 AND speed_kph>0 AND speed_kph<'Infinity'::float8 AND travel_time_s>0 AND travel_time_s<'Infinity'::float8''',sid)
                checks,rates,warnings=evaluate(counts,invalid,status,metadata.get('coverage_warning_accepted'),str(sid)==SNAPSHOT)
                tolerance=metadata.get('snapping_tolerance_m')
                if isinstance(tolerance,(int,float)) and math.isfinite(tolerance) and tolerance>=0:
                    for table in ('demand_point','poi'):
                        # Stored distances are rounded to centimetres during ETL.
                        n=query(f'''SELECT count(*) FROM public.{table} WHERE snapshot_id=%s AND ((node_id IS NOT NULL AND snap_distance_m>%s) OR (node_id IS NULL AND snap_distance_m<%s))''',sid,tolerance+0.011,tolerance-0.011)[0]
                        checks[table+'_snap_tolerance']=n==0
                else: warnings.append('Snapping tolerance is missing or invalid in snapshot metadata.')
                if speeds[3]: warnings.append(f'{speeds[3]} directed edges have speeds above 140 km/h; review source attributes.')
                if speeds[4]: warnings.append(f'{speeds[4]} directed edges differ from length/speed by >1 s; inspect ETL and rounding.')
                report.update(status=status,counts=counts,invalid=invalid,checks=checks,coverage_pct=rates,warnings=warnings,speed_diagnostics=dict(min_kph=speeds[0],p05_p50_p95_kph=speeds[1],max_kph=speeds[2],above_140_kph=speeds[3],cost_residual_above_1s=speeds[4]),passed=all(checks.values()))
    except Exception as exc:
        # Avoid writing connection strings or credentials to a shareable report.
        report['error_type']=type(exc).__name__
        print(f'Audit could not complete: {type(exc).__name__}. Check database availability, schema and snapshot configuration.')
    output.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    for key,value in report.get('checks',{}).items(): print(f'[{"PASS" if value else "FAIL"}] {key}')
    for warning in report.get('warnings',[]): print('[WARN]',warning)
    print('Speed diagnostics:',report.get('speed_diagnostics'))
    print('Integrity:', 'PASS' if report['passed'] else 'FAIL'); print('Evidence:',output)
    return 0 if report['passed'] else 1

if __name__=='__main__': raise SystemExit(main())
