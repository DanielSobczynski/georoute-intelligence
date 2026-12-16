"""Bounded local HTTP and repository hygiene checks; not a penetration test."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
from urllib.parse import urlparse

import httpx
from backend.examples.api_contract_demo import ASSESSMENT, ROUTE

ROOT=Path(__file__).resolve().parents[2]


def sensitive_path(path):
    parts=Path(path).parts
    name=parts[-1].lower() if parts else ''
    return (any(p.lower() in ('.venv','__pycache__') for p in parts)
            or (name.startswith('.env') and name not in ('.env.example','.env.template','.env.sample'))
            or name in ('id_rsa','id_ed25519') or name.endswith(('.p12','.pfx','.key')))


def git_check():
    proc=subprocess.run(['git','ls-files','-z'],cwd=ROOT,capture_output=True,check=True)
    tracked=proc.stdout.decode('utf-8',errors='replace').split('\0')
    flagged=[p for p in tracked if p and sensitive_path(p)]
    ignored=subprocess.run(['git','check-ignore','-q','.env'],cwd=ROOT,capture_output=True).returncode==0
    return {'tracked_sensitive_paths':flagged,'env_ignored':ignored,'passed':not flagged and ignored}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url',default='http://127.0.0.1:8000')
    args=parser.parse_args()
    u=urlparse(args.base_url)
    if u.scheme!='http' or u.hostname not in ('127.0.0.1','localhost','::1') or u.username or u.password:
        parser.error('This script is for a local loopback deployment only')
    out=ROOT/'data/processed/security_review.json'; out.parent.mkdir(parents=True,exist_ok=True)
    report={'created_utc':datetime.now(timezone.utc).isoformat(),'checks':[],'passed':False}
    try:
        report['repository']=git_check()
        with httpx.Client(base_url=args.base_url,timeout=60,follow_redirects=False,trust_env=False) as client:
            def check(label, response, statuses, code=None):
                good=response.status_code in statuses
                if code is not None:
                    try:
                        body=response.json(); good=good and body.get('code')==code and set(body)=={'code','message','details'}
                    except ValueError: good=False
                report['checks'].append(dict(name=label,status=response.status_code,passed=good))
                print(f'[{"PASS" if good else "FAIL"}] {label}: HTTP {response.status_code}')
            check('Health',client.get('/api/v1/health'),[200])
            for label,path in [('dotenv root','/.env'),('dotenv static','/app/.env'),('repository metadata','/app/.git/config'),('encoded traversal','/app/%2e%2e/.env')]:
                check(label,client.get(path),[403,404])
            # Only benign, bounded malformed inputs. No load or credential attack.
            for label,payload in [('Unknown field',{**ROUTE,'debug':True}),('Invalid longitude',{**ROUTE,'origin':[181,50]}),('Boolean coordinate',{**ROUTE,'origin':[True,50]})]:
                check(label,client.post('/api/v1/routes',json=payload),[422],'INVALID_INPUT')
            for label,patch in [('Too many candidates',{'candidates':[dict(ASSESSMENT['candidates'][0],id=str(i)) for i in range(6)]}),('Whitespace-only name',{'candidates':[dict(ASSESSMENT['candidates'][0],name='   '),ASSESSMENT['candidates'][1]]}),('Competition-only weights',{'weights':{'competitor_count':1}})]:
                check(label,client.post('/api/v1/assessments',json={**ASSESSMENT,**patch}),[422],'INVALID_INPUT')
            check('Malformed JSON',client.post('/api/v1/routes',content='{',headers={'Content-Type':'application/json'}),[422],'INVALID_INPUT')
            # Check no permissive cross-origin header on normal responses.
            r=client.get('/api/v1/health',headers={'Origin':'https://example.invalid'})
            report['checks'].append(dict(name='No cross-origin read grant',status=r.status_code,passed='access-control-allow-origin' not in r.headers))
            # A missing CORS grant is not authentication or CSRF protection.
            report['passed']=report['repository']['passed'] and all(c['passed'] for c in report['checks'])
    except Exception as exc:
        report['error_type']=type(exc).__name__; print('Review incomplete:',type(exc).__name__)
    out.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('Repository:',report.get('repository'));print('Bounded checks:', 'PASS' if report['passed'] else 'FAIL'); print('Evidence:',out)
    return 0 if report['passed'] else 1

if __name__=='__main__': raise SystemExit(main())
