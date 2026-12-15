"""BE-10 contract tests; use injected synthetic services, no PostGIS."""
import pytest
import yaml
from jsonschema.exceptions import ValidationError

from backend.app.main import create_app
from backend.examples.api_contract_demo import BASELINE, operations, validate_contract, validate_json
from backend.tests.integration.test_api import client, runtime, ROUTE, ASSESSMENT


def test_design_alignment():
    schema = create_app().openapi()
    assert validate_contract(schema, yaml.safe_load(BASELINE.read_text(encoding='utf-8'))) == 4


@pytest.mark.parametrize('method,path,payload,status', [
    ('get', 'health', None, 200),
    ('get', 'datasets', None, 200),
    ('post', 'routes', ROUTE, 200),
    ('post', 'assessments', ASSESSMENT, 200),
    ('post', 'routes', {**ROUTE, 'profile':'walking'}, 422),
])
def test_response_matches_published_schema(client, method, path, payload, status):
    schema = client.get('/openapi.json').json()
    path = '/api/v1/' + path
    op = operations(schema)[(path, method)]
    if payload is not None and status == 200:
        validate_json(schema, op, payload)
    r = client.request(method.upper(), path, **({'json':payload} if payload is not None else {}))
    assert r.status_code == status, r.text
    validate_json(schema, op, r.json(), status)


def test_coordinate_schema_rejects_bad_latitude():
    schema = create_app().openapi()
    op = operations(schema)[('/api/v1/routes','post')]
    with pytest.raises(ValidationError):
        validate_json(schema, op, {**ROUTE,'origin':[19.91,91]})


def test_unnormalisable_weights_are_input_error(client):
    r = client.post('/api/v1/assessments',json={**ASSESSMENT,'weights':{'accessible_population':1e-300,'mean_travel_time':1e300}})
    assert r.status_code == 422
    assert r.json()['code'] == 'INVALID_INPUT'


def test_competition_unavailable_with_positive_weight(client, runtime):
    runtime.competition.matched_competitors = 0
    assert client.get('/api/v1/datasets').json()['competition_available'] is False
    r = client.post('/api/v1/assessments',json={**ASSESSMENT,'weights':{'accessible_population':1,'competitor_count':1}})
    assert r.status_code == 503
    assert r.json()['code'] == 'DATA_UNAVAILABLE'
    runtime.accessibility.calculate_accessibility.assert_not_called()


def test_competition_unavailable_without_weight(client, runtime):
    runtime.competition.matched_competitors = 0
    r = client.post('/api/v1/assessments',json=ASSESSMENT)
    assert r.status_code == 200, r.text
    assert all(v['indicators']['competitor_count'] is None for v in r.json()['results'])
    assert any('Competition data unavailable' in w for w in r.json()['metadata']['warnings'])
    runtime.competition.analyse.assert_not_called()
    schema = client.get('/openapi.json').json()
    validate_json(schema, operations(schema)[('/api/v1/assessments','post')], r.json(), 200)
