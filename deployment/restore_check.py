"""TD-09: disposable PostgreSQL 17 restore and live regression checks.
Run from the repository root with the host dev environment and Docker Desktop.
Never pass the existing Compose file to cleanup. No ETL or production writes.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from uuid import uuid4

import httpx
import yaml
from shapely.geometry import shape
from backend.examples.api_contract_demo import (
    ASSESSMENT, ROUTE, SNAPSHOT, BASELINE, operations, validate_contract, validate_json,
)

ROOT = Path(__file__).resolve().parents[1]
BASE = ['docker', 'compose', '-f', 'docker-compose.yml', '-f', 'compose.app.yml']
RESTORE_FILE = ROOT / 'deployment/compose.restore.yml'
ROLE_SQL = ROOT / 'database/deployment/001_app_readonly_role.sql'
EXPECTED = [21467, 47886, 33657, 29007, 1162391, 1117747, 11073, 10664, 131, 129]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(args, *, env=None, input_text=None, timeout=300, check=True, redactions=()):
    # Never print command environments, SQL input, or unfiltered diagnostics.
    result = subprocess.run(args, cwd=ROOT, env=env, input=input_text, text=True,
                            encoding='utf-8', errors='replace', capture_output=True, timeout=timeout)
    if check and result.returncode:
        detail = result.stderr.strip()[-1800:]
        for secret in redactions:
            if secret:
                detail = detail.replace(secret, '[REDACTED]')
        raise RuntimeError(f'{args[0]} command failed (exit {result.returncode}): {detail}')
    return result


def output(args, **kw):
    return run(args, **kw).stdout.strip()


def inspect_container(container, template):
    return output(['docker', 'inspect', '--format', template, container])


def image_id(image):
    return output(['docker', 'image', 'inspect', '--format', '{{.Id}}', image])


def single_container(command, service):
    ids = output(command + ['ps', '-q', service]).splitlines()
    require(len(ids) == 1, f'Expected exactly one running {service} container')
    return ids[0]


def digest_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def wait_until(probe, label, timeout=180):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if probe():
            return
        time.sleep(2)
    raise RuntimeError(f'Timeout waiting for {label}')


def counts_sql():
    # SNAPSHOT is the fixed UUID imported from the existing regression suite.
    tables = [('road_node', 'count(*)'), ('road_edge', 'count(*)'),
              ('demand_point', 'count(*)'), ('demand_point', 'count(node_id)'),
              ('demand_point', 'sum(population)'),
              ('demand_point', 'sum(population) FILTER (WHERE node_id IS NOT NULL)'),
              ('poi', 'count(*)'), ('poi', 'count(node_id)'),
              ('competitor', 'count(*)'), ('competitor', 'count(node_id)')]
    return 'SELECT ' + ', '.join(
        f"(SELECT {agg} FROM public.{table} WHERE snapshot_id = '{SNAPSHOT}'::uuid)"
        for table, agg in tables) + ';'


def check_api(base_url, report):
    baseline = yaml.safe_load(BASELINE.read_text(encoding='utf-8'))
    with httpx.Client(base_url=base_url, timeout=120, trust_env=False) as client:
        schema = client.get('/openapi.json'); schema.raise_for_status(); schema = schema.json()
        require(validate_contract(schema, baseline) == 4, 'OpenAPI mismatch')
        ops = operations(schema)
        def call(label, method, path, payload=None, status=200):
            path = '/api/v1/' + path
            op = ops[path, method.lower()]
            if payload is not None and status == 200:
                validate_json(schema, op, payload)
            start = time.perf_counter()
            kwargs = {'json': payload} if payload is not None else {}
            r = client.request(method, path, **kwargs)
            elapsed = (time.perf_counter() - start) * 1000
            require(r.status_code == status, f'{label}: HTTP {r.status_code} (expected {status})')
            body = r.json(); validate_json(schema, op, body, status)
            report['http_checks'].append({'name':label,'status':status,'elapsed_ms':round(elapsed,3)})
            print(f'[PASS] {label}: {elapsed:.3f} ms', flush=True)
            return body
        require(call('Health','GET','health')['status']=='ready','Not ready')
        data = call('Dataset','GET','datasets')
        require(data['metadata']['snapshot_id']==SNAPSHOT and data['competition_available'],'Unexpected snapshot or competition availability')
        require(shape(data['study_area']).is_valid,'Invalid study area')
        for mode, distance, minutes in [('distance',12011,16.40),('time',13275,14.72)]:
            r = call('Route '+mode,'POST','routes',{**ROUTE,'optimisation':mode})
            require(r['metadata']['snapshot_id']==SNAPSHOT,'Route snapshot mismatch')
            require(abs(r['distance_m']-distance)<=1 and abs(r['travel_time_s']/60-minutes)<=.011,'Route regression')
            require(shape(r['geometry']).is_valid and r['geometry']['type']=='LineString','Invalid route geometry')
        same = call('Same node','POST','routes',{**ROUTE,'destination':ROUTE['origin']})
        require(same['geometry']['type']=='Point' and same['distance_m']==same['travel_time_s']==0,'Same-node regression')
        reference={'A':(804354,115,9.28),'B':(893806,122,9.16),'C':(825838,117,8.97)}
        for label,weights,order,scores in [('Default assessment',ASSESSMENT['weights'],['B','C','A'],[75.198100,54.410410,0]),
                ('Equal assessment',dict.fromkeys(ASSESSMENT['weights'],50),['C','B','A'],[65.148641,45.998416,33.333333])]:
            r=call(label,'POST','assessments',{**ASSESSMENT,'weights':weights})
            require(r['metadata']['snapshot_id']==SNAPSHOT,'Assessment snapshot mismatch')
            require([v['candidate']['id'] for v in r['results']]==order,'Ranking regression')
            require([v['rank'] for v in r['results']]==[1,2,3],'Rank mismatch')
            require(math.isclose(sum(r['normalised_weights'].values()),1,abs_tol=1e-12),'Weight sum mismatch')
            for v, score in zip(r['results'], scores):
                pop,comp,minutes=reference[v['candidate']['id']]; i=v['indicators']
                require(i['accessible_population']==pop and i['competitor_count']==comp,'Indicator regression')
                require(abs(i['mean_travel_time_s']/60-minutes)<=.011,'Travel time regression')
                require(math.isclose(v['score'],score,rel_tol=0,abs_tol=1e-5),'Score regression')
                g=shape(v['accessibility_geometry']);require(g.is_valid and not g.is_empty and g.geom_type in ('Polygon','MultiPolygon'),'Invalid isochrone')
        invalid=call('Invalid location','POST','routes',{**ROUTE,'destination':[21.0122,52.2297]},422)
        require(invalid['code']=='INVALID_LOCATION','Unexpected error code')
        for path, token in [('/app/','GeoRoute Intelligence'),('/app/js/app.js','import'),('/app/css/app.css','{')]:
            page=client.get(path);page.raise_for_status();require(token in page.text,'Invalid static response: '+path)
        print('[PASS] WebGIS static assets',flush=True)
        report['static_assets_passed']=True


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backup',type=Path,default=ROOT/'data/backups/georoute-pre-td06.dump')
    parser.add_argument('--port',type=int,default=8001)
    parser.add_argument('--app-image',help='Optional independently rebuilt local app image tag')
    args=parser.parse_args()
    require(1024<=args.port<=65535 and args.port!=8000,'Choose a separate non-privileged test port, not 8000')
    backup=args.backup.resolve();require(backup.is_file() and backup.stat().st_size>0,'Missing or empty pg_dump custom-format backup')
    evidence=ROOT/'data/processed/td09';evidence.mkdir(parents=True,exist_ok=True)
    project='georoute-restore-'+uuid4().hex[:12]
    report={'started_utc':datetime.now(timezone.utc).isoformat(),'project':project,'snapshot_id':SNAPSHOT,
            'backup_name':backup.name,'backup_sha256':digest_file(backup),'backup_bytes':backup.stat().st_size,
            'http_checks':[],'passed':False,'cleanup_passed':False,'port':args.port}
    created=False; errors=[]; command=None; secrets_to_hide=(); env=None
    try:
        source_db=single_container(BASE,'db');source_app=single_container(BASE,'app')
        source_project=inspect_container(source_db,'{{index .Config.Labels "com.docker.compose.project"}}')
        require(source_project and source_project!=project and source_project==inspect_container(source_app,'{{index .Config.Labels "com.docker.compose.project"}}'),'Source containers must belong to the same existing Compose project')
        original_mounts=inspect_container(source_db,'{{json .Mounts}}')
        db_image=inspect_container(source_db,'{{.Config.Image}}'); app_image=args.app_image or inspect_container(source_app,'{{.Config.Image}}')
        require(image_id(db_image)==inspect_container(source_db,'{{.Image}}'),'Database image tag changed; resolve before restore')
        source_app_id=inspect_container(source_app,'{{.Image}}')
        require(args.app_image or image_id(app_image)==source_app_id,'Application image tag changed; use --app-image explicitly')
        target_app_id=image_id(app_image);target_db_id=image_id(db_image)
        major=output(BASE+['exec','-T','db','postgres','--version'])
        require(' 17.' in major or major.endswith(' 17'), 'Restore harness expects PostgreSQL 17; review volume mapping for other majors')
        report.update(source_project=source_project,source_app_image_id=source_app_id,restored_app_image_id=target_app_id,db_image_id=target_db_id,db_image=db_image,app_image=app_image,independent_image_requested=bool(args.app_image),postgres_version=major)
        report['db_repo_digests']=json.loads(output(['docker','image','inspect','--format','{{json .RepoDigests}}',db_image]))
        report['app_repo_digests']=json.loads(output(['docker','image','inspect','--format','{{json .RepoDigests}}',app_image]))
        # Only version and platform metadata: never inspect/report container environment.
        original_freeze=output(BASE+['exec','-T','app','python','-m','pip','freeze','--all'])
        (evidence/'requirements-source-linux.txt').write_text(original_freeze+'\n',encoding='utf-8')
        admin=secrets.token_hex(32);password=secrets.token_hex(32);secrets_to_hide=(admin,password)
        env={k:v for k,v in os.environ.items() if not k.startswith('COMPOSE_')}
        env.update(TD09_DB_IMAGE=db_image,TD09_APP_IMAGE=app_image,TD09_ADMIN_PASSWORD=admin,TD09_APP_PASSWORD=password,TD09_SNAPSHOT=SNAPSHOT,TD09_PORT=str(args.port))
        with tempfile.TemporaryDirectory(prefix='georoute-td09-') as tmp:
            empty=Path(tmp)/'empty.env';empty.touch()
            command=['docker','compose','--project-name',project,'--env-file',str(empty),'-f',str(RESTORE_FILE)]
            def dc(*parts,**kw): return run(command+list(parts),env=env,redactions=secrets_to_hide,**kw)
            # Refuse to reuse any project resources, even on improbable name collision.
            for kind in (['docker','ps','-aq'],['docker','volume','ls','-q'],['docker','network','ls','-q']):
                require(not output(kind+['--filter',f'label=com.docker.compose.project={project}']),'Test project already exists')
            dc('config','--quiet');created=True
            try:
                print(f'Isolated restore project: {project}',flush=True)
                dc('up','-d','--no-deps','db')
                db_id=dc('ps','-q','db').stdout.strip()
                require(db_id and db_id!=source_db and inspect_container(db_id,'{{.Image}}')==target_db_id,'Unexpected test database container/image')
                # TCP readiness avoids the temporary socket-only initialization server.
                wait_until(lambda: dc('exec','-T','db','pg_isready','-h','127.0.0.1','-U','td09_owner','-d','postgres',check=False,timeout=10).returncode==0,'test PostgreSQL')
                dc('exec','-T','db','createdb','-U','td09_owner','-T','template0','georoute_restore')
                dc('cp',str(backup),'db:/tmp/restore.dump',timeout=300)
                dc('exec','-T','db','pg_restore','-l','/tmp/restore.dump')
                start=time.perf_counter()
                dc('exec','-T','db','pg_restore','-U','td09_owner','-d','georoute_restore','--no-owner','--no-acl','--single-transaction','--exit-on-error','/tmp/restore.dump',timeout=600)
                report['restore_s']=round(time.perf_counter()-start,3)
                psql=('exec','-T','db','psql','-X','-U','td09_owner','-d','georoute_restore','-v','ON_ERROR_STOP=1')
                raw=dc(*psql,'-At','-c',counts_sql()).stdout.strip()
                counts=[int(x) for x in raw.split('|')];report['restored_counts']=counts
                require(counts==EXPECTED,'Restored counts differ from validated MVP baseline')
                report['counts_passed']=True;print('[PASS] Backup restored and all 10 dataset totals match',flush=True)
                dc(*psql,input_text=ROLE_SQL.read_text(encoding='utf-8'))
                dc(*psql,input_text=f"ALTER ROLE georoute_app PASSWORD '{password}';\n")
                start=time.perf_counter();dc('up','-d','--no-deps','app')
                app_id=dc('ps','-q','app').stdout.strip()
                require(app_id and app_id!=source_app and inspect_container(app_id,'{{.Image}}')==target_app_id,'Unexpected test app container/image')
                wait_until(lambda: inspect_container(app_id,'{{.State.Health.Status}}')=='healthy','test application',timeout=300)
                report['test_app_ready_s']=round(time.perf_counter()-start,3)
                dc('exec','-T','app','python','deployment/verify_database_access.py')
                report['role_check_passed']=True
                dc('exec','-T','app','python','-m','pip','check')
                report['pip_check_passed']=True
                uid=dc('exec','-T','app','python','-c','import os; print(os.getuid())').stdout.strip();require(int(uid)!=0,'Test app is running as root');report['uid']=int(uid)
                runtime=dc('exec','-T','app','python','-m','pip','freeze','--all').stdout.strip()
                (evidence/'requirements-restored-linux.txt').write_text(runtime+'\n',encoding='utf-8')
                report['runtime_versions_match']=set(runtime.splitlines())==set(original_freeze.splitlines())
                report['runtime_platform']=dc('exec','-T','app','python','-c','import platform, shapely; print(platform.python_version(), platform.machine(), shapely.geos_version_string)').stdout.strip()
                check_api(f'http://127.0.0.1:{args.port}',report)
                print('[PASS] Restored application regression checks',flush=True)
            finally:
                if created:
                    # Scope cleanup to the random project and standalone file only.
                    result=dc('down','--volumes',timeout=180,check=False)
                    report['cleanup_passed']=result.returncode==0
                    if report['cleanup_passed']:
                        report['cleanup_passed']=all(not output(kind+['--filter',f'label=com.docker.compose.project={project}']) for kind in (['docker','ps','-aq'],['docker','volume','ls','-q'],['docker','network','ls','-q']))
                    if not report['cleanup_passed']:
                        errors.append('Isolated cleanup failed; inspect Docker Desktop project '+project)
        require(single_container(BASE,'db')==source_db and single_container(BASE,'app')==source_app and inspect_container(source_db,'{{json .Mounts}}')==original_mounts,'Original container identities or mounts changed')
        report['source_unchanged']=True
        require(digest_file(backup)==report['backup_sha256'],'Backup file changed during test')
        report['backup_unchanged']=True
        require(report['runtime_versions_match'],'Resolved dependency versions differ from source image; review lock files')
        report['passed']=not errors and report['cleanup_passed']
    except Exception as exc:
        detail=str(exc)
        for secret in secrets_to_hide: detail=detail.replace(secret,'[REDACTED]')
        errors.append(detail);print('[FAIL]',detail,flush=True)
    finally:
        report['errors']=errors;report['finished_utc']=datetime.now(timezone.utc).isoformat()
        (evidence/'restore_report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        print('Evidence:',evidence/'restore_report.json',flush=True)
    return 0 if report['passed'] else 1

if __name__=='__main__': raise SystemExit(main())
