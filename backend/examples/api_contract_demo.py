"""BE-10: compare the runtime API to the design and exercise a running local server."""
from pathlib import Path
from time import perf_counter
from uuid import UUID
import argparse
import json
import math

import httpx
import yaml
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
API_DIR = ROOT / 'docs/system/api'
BASELINE = API_DIR / 'openapi.yaml'
RUNTIME = API_DIR / 'openapi.runtime.json'
EVIDENCE = ROOT / 'data/processed/api_smoke_report.json'
SNAPSHOT = '94852227-18a3-4a53-a532-125ce034d984'
METHODS = {'get', 'post', 'put', 'patch', 'delete', 'head', 'options', 'trace'}

ROUTE = {'origin': [19.91, 50.06], 'destination': [20.037, 50.072],
         'optimisation': 'time', 'profile': 'driving'}
ASSESSMENT = {'candidates': [
    {'id': 'A', 'name': 'Western Krakow', 'coordinates': [19.91, 50.06]},
    {'id': 'B', 'name': 'Southern Krakow', 'coordinates': [19.93, 50.02]},
    {'id': 'C', 'name': 'Nowa Huta', 'coordinates': [20.037, 50.072]}],
    'travel_time_s': 900, 'direction': 'inbound', 'profile': 'driving',
    'weights': {'accessible_population': 60, 'mean_travel_time': 40, 'competitor_count': 0}}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def operations(document, prefix=''):
    return {(prefix + path, method): operation
            for path, item in document['paths'].items()
            for method, operation in item.items() if method in METHODS}


def schema_ref(operation, status=None):
    source = operation['requestBody'] if status is None else operation['responses'][status]
    return source['content']['application/json']['schema']['$ref']


def validate_contract(schema, baseline):
    """Compare operations, model references and shared object shapes; not byte equality."""
    require(schema['openapi'].startswith('3.1.'), 'Expected OpenAPI 3.1')
    prefix = baseline['servers'][0]['url'].rstrip('/')
    expected = operations(baseline, prefix)
    actual = operations(schema)
    require(set(actual) == set(expected), 'Operation set differs from design baseline')
    for key, design in expected.items():
        implementation = actual[key]
        require(design['operationId'] == implementation['operationId'], f'{key}: operationId differs')
        require(set(design['responses']) == set(implementation['responses']), f'{key}: statuses differ')
        for status in design['responses']:
            require(schema_ref(design, status) == schema_ref(implementation, status), f'{key}: response {status} differs')
        if 'requestBody' in design:
            require(implementation['requestBody']['required'], f'{key}: missing required body')
            require(schema_ref(design) == schema_ref(implementation), f'{key}: request model differs')
    # Compare named object fields and required sets where the two schemas share a model.
    old = baseline['components']['schemas']
    new = schema['components']['schemas']
    for name in sorted(set(old) & set(new)):
        if 'properties' not in old[name]:
            continue
        require(set(old[name]['properties']) == set(new[name]['properties']), f'{name}: field names differ')
        expected_required = set(old[name].get('required', []))
        if name == 'Metadata':
            expected_required.discard('travel_time_model')  # default static, still emitted
        require(expected_required == set(new[name].get('required', [])), f'{name}: required fields differ')
        require(new[name].get('additionalProperties') is False, f'{name}: extra fields not forbidden')
    for name, model in new.items():
        Draft202012Validator.check_schema(model)
    # Verify all local references, including discriminator targets where expressed as $ref.
    def walk(item):
        if isinstance(item, dict):
            if '$ref' in item:
                ref = item['$ref']
                require(ref.startswith('#/'), f'Unexpected external reference: {ref}')
                target = schema
                for part in ref[2:].split('/'):
                    target = target[part.replace('~1', '/').replace('~0', '~')]
            for value in item.values():
                walk(value)
        elif isinstance(item, list):
            for value in item:
                walk(value)
    walk(schema)
    return len(actual)


def validate_json(document, operation, payload, status=None):
    """Validate actual request/response JSON against its published 3.1 schema."""
    ref = schema_ref(operation, None if status is None else str(status))
    root = {'$schema': 'https://json-schema.org/draft/2020-12/schema',
            '$ref': ref, 'components': document['components']}
    Draft202012Validator(root, format_checker=FormatChecker()).validate(payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8000')
    args = parser.parse_args()
    baseline = yaml.safe_load(BASELINE.read_text(encoding='utf-8'))
    report = {'snapshot_id': SNAPSHOT, 'checks': []}
    with httpx.Client(base_url=args.base_url, timeout=120) as client:
        response = client.get('/openapi.json')
        response.raise_for_status()
        schema = response.json()
        print(f'[PASS] OpenAPI alignment: {validate_contract(schema, baseline)} operations')
        report['openapi_version'] = schema['openapi']
        ops = operations(schema)

        def call(label, method, path, status=200, payload=None, error_code=None):
            full_path = '/api/v1/' + path
            op = ops[(full_path, method)]
            if payload is not None and status == 200:
                validate_json(schema, op, payload)
            started = perf_counter()
            kwargs = {'json': payload} if payload is not None else {}
            response = client.request(method.upper(), full_path, **kwargs)
            elapsed = (perf_counter() - started) * 1000
            require(response.status_code == status, f'{label}: HTTP {response.status_code}, expected {status}: {response.text[:400]}')
            body = response.json()
            validate_json(schema, op, body, status)
            if error_code is not None:
                require(body['code'] == error_code, f'{label}: unexpected error code')
            report['checks'].append({'name': label, 'http_status': status, 'elapsed_ms': round(elapsed, 3)})
            print(f'[PASS] {label}: HTTP {status}, {elapsed:.3f} ms')
            return body

        require(call('Health', 'get', 'health')['status'] == 'ready', 'Not ready')
        datasets = call('Dataset', 'get', 'datasets')
        require(datasets['metadata']['snapshot_id'] == SNAPSHOT, 'Unexpected snapshot: use the original MVP dataset for numerical regression')
        require(datasets['competition_available'], 'Competition unavailable')
        require(datasets['study_area']['type'] == 'MultiPolygon', 'Unexpected study area')
        for mode, distance, minutes in [('distance', 12011, 16.40), ('time', 13275, 14.72)]:
            r = call(f'Route {mode}', 'post', 'routes', payload={**ROUTE, 'optimisation': mode})
            require(r['metadata']['snapshot_id'] == SNAPSHOT, 'Route snapshot mismatch')
            require(r['geometry']['type'] == 'LineString', 'Expected LineString')
            require(abs(r['distance_m'] - distance) <= 1, 'Route distance regression')
            require(abs(r['travel_time_s'] / 60 - minutes) <= .011, 'Route time regression')
        same = call('Same node', 'post', 'routes', payload={**ROUTE, 'destination': ROUTE['origin']})
        require(same['geometry']['type'] == 'Point' and same['distance_m'] == same['travel_time_s'] == 0, 'Same-node contract mismatch')
        for label, weights, order, expected in [
            ('Default assessment', ASSESSMENT['weights'], ['B','C','A'], [75.198100,54.410410,0]),
            ('Equal weights assessment', dict.fromkeys(ASSESSMENT['weights'],50), ['C','B','A'], [65.148641,45.998416,33.333333])]:
            r = call(label, 'post', 'assessments', payload={**ASSESSMENT, 'weights': weights})
            require(r['metadata']['snapshot_id'] == SNAPSHOT, 'Assessment snapshot mismatch')
            UUID(r['assessment_id'])
            require(math.isclose(sum(r['normalised_weights'].values()), 1, abs_tol=1e-12), 'Weight sum mismatch')
            require([v['candidate']['id'] for v in r['results']] == order, 'Ranking regression')
            require([v['rank'] for v in r['results']] == [1,2,3], 'Rank mismatch')
            reference = {'A': (804354,115,9.28), 'B': (893806,122,9.16), 'C': (825838,117,8.97)}
            for item, score in zip(r['results'], expected):
                pop, comp, time = reference[item['candidate']['id']]
                indicators = item['indicators']
                require(indicators['accessible_population'] == pop and indicators['competitor_count'] == comp, 'Indicator regression')
                require(abs(indicators['mean_travel_time_s']/60-time) <= .011, 'Mean travel time regression')
                require(math.isclose(item['score'], score, abs_tol=1e-5), 'Score regression')
                require(item['accessibility_geometry']['type'] in ('Polygon','MultiPolygon'), 'Expected area geometry')
        call('Invalid profile', 'post', 'routes', 422, {**ROUTE,'profile':'walking'}, 'INVALID_INPUT')
        call('Outside study area', 'post', 'routes', 422, {**ROUTE,'destination':[21.0122,52.2297]}, 'INVALID_LOCATION')
        call('Invalid cutoff', 'post', 'assessments', 422, {**ASSESSMENT,'travel_time_s':1801}, 'INVALID_INPUT')
        call('Unnormalisable weights', 'post', 'assessments', 422, {**ASSESSMENT,'weights':{'accessible_population':1e-300,'mean_travel_time':1e300}}, 'INVALID_INPUT')
        call('Duplicate candidates', 'post', 'assessments', 422, {**ASSESSMENT,'candidates':[ASSESSMENT['candidates'][0]]*2}, 'INVALID_INPUT')
    RUNTIME.write_text(json.dumps(schema, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(f'\n[PASS] All {len(report["checks"])} live HTTP checks and numerical regressions')
    print(f'Runtime contract: {RUNTIME}\nEvidence: {EVIDENCE}')


if __name__ == '__main__':
    main()
