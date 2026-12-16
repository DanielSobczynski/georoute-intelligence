"""TD-01: real Chromium + WebGIS + REST API; no mocked API or map."""
import argparse
import csv
import json
import math
from pathlib import Path
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright, expect
from shapely.geometry import shape
from backend.examples.api_contract_demo import SNAPSHOT

ROOT=Path(__file__).resolve().parents[2]


def check_download(page, selector, target):
    with page.expect_download() as event:
        page.locator(selector).click()
    event.value.save_as(target)
    if not target.is_file() or target.stat().st_size==0: raise AssertionError('Empty download')
    return target


def geojson(path, count):
    result=json.loads(path.read_text(encoding='utf-8'))
    assert result['type']=='FeatureCollection' and len(result['features'])==count
    assert result['metadata']['snapshot_id']==SNAPSHOT
    for f in result['features']:
        g=shape(f['geometry']);assert g.is_valid and not g.is_empty
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base-url',default='http://127.0.0.1:8000');p.add_argument('--headed',action='store_true');args=p.parse_args()
    out=ROOT/'data/processed/webgis_e2e';out.mkdir(parents=True,exist_ok=True)
    report={'started_utc':datetime.now(timezone.utc).isoformat(),'checks':[],'page_errors':[],'passed':False}
    def passed(name): report['checks'].append(name);print('[PASS]',name)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=not args.headed)
            context=browser.new_context(viewport={'width':1440,'height':1000},accept_downloads=True)
            page=context.new_page();page.set_default_timeout(120000)
            page.on('pageerror',lambda error:report['page_errors'].append(str(error)))
            try:
                page.goto(args.base_url.rstrip('/')+'/app/',wait_until='domcontentloaded')
                expect(page.locator('#api-status')).to_have_text('API ready',timeout=120000)
                expect(page.locator('#fit-area')).to_be_enabled(timeout=120000)
                expect(page.locator('#snapshot')).to_have_text(SNAPSHOT)
                expect(page.locator('#map')).to_have_class(__import__('re').compile('leaflet-container'))
                passed('WebGIS, Leaflet and live dataset initialized')
                expect(page.locator('#run-assessment')).to_be_disabled()
                page.locator('#load-demo').click()
                expect(page.locator('#candidate-count')).to_have_text('3 / 5')
                expect(page.locator('.candidate-marker')).to_have_count(3)
                passed('Example candidates and real markers')
                page.locator('#weight-pop').fill('0');page.locator('#weight-time').fill('0')
                expect(page.locator('#run-assessment')).to_be_disabled()
                page.locator('#reset-weights').click();expect(page.locator('#run-assessment')).to_be_enabled()
                passed('Invalid weights block submission')
                with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/api/v1/assessments'),timeout=120000) as event:
                    page.locator('#run-assessment').click()
                response=event.value;assert response.status==200;body=response.json()
                assert body['metadata']['snapshot_id']==SNAPSHOT
                assert [r['candidate']['id'] for r in body['results']]==['B','C','A']
                expect(page.locator('#assessment-result')).to_be_visible(timeout=120000)
                expect(page.locator('#ranking-body tr')).to_have_count(3)
                expect(page.locator('#ranking-body tr').first).to_have_attribute('data-id','B')
                assert page.locator('.leaflet-catchments-pane path').count()>=3
                passed('Live assessment, numerical ranking and rendered catchments')
                page.locator('#ranking-body tr[data-id="B"] button').click()
                expect(page.locator('#ranking-body tr[data-id="B"] button')).to_have_attribute('aria-pressed','true')
                page.locator('#clear-selection').click()
                expect(page.locator('#ranking-body tr[data-id="B"] button')).to_have_attribute('aria-pressed','false')
                passed('Map and ranking selection')
                f=check_download(page,'#export-assessment-geojson',out/'assessment.geojson');g=geojson(f,3)
                assert [v['properties']['candidate_id'] for v in g['features']]==['B','C','A']
                f=check_download(page,'#export-assessment-csv',out/'assessment.csv')
                with f.open(encoding='utf-8-sig',newline='') as stream: rows=list(csv.DictReader(stream))
                assert len(rows)==3 and rows[0]['candidate_id']=='B' and int(rows[0]['accessible_population'])==893806
                passed('Assessment CSV and GeoJSON downloads')
                page.screenshot(path=str(out/'assessment.png'))
                page.locator('#mode-routing').click();page.locator('#route-example').click()
                for mode,expected_m in [('time',13275),('distance',12011)]:
                    page.locator('#route-optimisation').select_option(mode)
                    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/api/v1/routes'),timeout=120000) as event:
                        page.locator('#run-route').click()
                    r=event.value;assert r.status==200;route=r.json()
                    assert abs(route['distance_m']-expected_m)<=1
                    expect(page.locator('#route-result')).to_be_visible()
                    expect(page.locator('#route-mode-label')).to_have_text('Fastest' if mode=='time' else 'Shortest')
                passed('Fastest and shortest route through browser')
                g=geojson(check_download(page,'#export-route-geojson',out/'route.geojson'),1)
                assert math.isclose(g['features'][0]['properties']['distance_m'],route['distance_m'])
                f=check_download(page,'#export-route-csv',out/'route.csv')
                with f.open(encoding='utf-8-sig',newline='') as stream: rows=list(csv.DictReader(stream))
                assert len(rows)==1 and rows[0]['optimisation']=='distance'
                passed('Route CSV and GeoJSON downloads')
                page.screenshot(path=str(out/'route.png'))
                page.locator('#route-swap').click();expect(page.locator('#route-result')).to_be_hidden()
                page.locator('#mode-assessment').click();expect(page.locator('#assessment-result')).to_be_visible()
                page.locator('#direction').select_option('outbound');expect(page.locator('#assessment-result')).to_be_hidden()
                passed('Workspace state and stale result invalidation')
                page.set_viewport_size({'width':390,'height':844})
                expect(page.locator('#map')).to_be_visible();expect(page.locator('#run-assessment')).to_be_enabled()
                report['mobile_horizontal_overflow_px']=page.evaluate('Math.max(0,document.documentElement.scrollWidth-innerWidth)')
                page.screenshot(path=str(out/'mobile.png'),full_page=True)
                assert report['mobile_horizontal_overflow_px']<=2,'Page overflows mobile viewport'
                passed('Mobile layout smoke check')
                assert not report['page_errors'],report['page_errors']
                report['passed']=True
            except Exception:
                page.screenshot(path=str(out/'failure.png'),full_page=True,timeout=10000)
                raise
            finally: browser.close()
    except Exception as exc:
        report['error']=str(exc);print('[FAIL]',exc)
    finally:
        path=out/'report.json';path.write_text(json.dumps(report,indent=2),encoding='utf-8');print('Evidence:',path)
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
