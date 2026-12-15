"""HTTP contract tests with synthetic runtime; no database required."""
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from shapely.geometry import LineString, Point, box

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.routing.shortest_path import NoRouteError
from backend.app.services.metadata import MVP_SNAPSHOT

ROUTE = {'origin': [19.91, 50.06], 'destination': [19.93, 50.06],
         'optimisation': 'time', 'profile': 'driving'}
ASSESSMENT = {'candidates': [
    {'id': 'A', 'name': 'A', 'coordinates': [19.91, 50.06]},
    {'id': 'B', 'name': 'B', 'coordinates': [19.93, 50.06]}],
    'travel_time_s': 900, 'weights': {'accessible_population': 60, 'mean_travel_time': 40}}


@pytest.fixture
def runtime():
    rt = NS(snapshot_id=MVP_SNAPSHOT, graph=NS(graph={'status': 'validated_with_warnings'}), settings=Settings())
    rt.snapping = NS(study_area=box(19.8, 50.0, 20.1, 50.2),
        snap=Mock(side_effect=lambda lon, lat, **kw: NS(
            node_id=1 if lon == 19.91 else 2,
            snapped_coordinates=(lon, lat), snap_distance_m=0.0)))
    def route(origin_node, destination_node, optimisation):
        same = origin_node == destination_node
        return NS(snapshot_id=MVP_SNAPSHOT, distance_m=0 if same else 1500,
            travel_time_s=0 if same else 120,
            geometry=Point(19.91, 50.06) if same else LineString([(19.91,50.06),(19.93,50.06)]))
    rt.routing = NS(calculate_route=Mock(side_effect=route))
    rt.accessibility = NS(calculate_accessibility=Mock(side_effect=lambda **kw: NS(reference_node=kw['reference_node'])))
    rt.population = NS(total_population=1000, matched_population=900,
        analyse=Mock(side_effect=lambda a: NS(accessible_population=100*a.reference_node, mean_travel_time_s=200/a.reference_node)))
    rt.competition = NS(total_competitors=3, matched_competitors=2,
        analyse=Mock(return_value=NS(competitor_count=1)))
    rt.isochrones = NS(generate_isochrone=Mock(return_value=NS(full_edge_count=1, partial_edge_count=0, geometry=box(19.9,50.0,20.0,50.1))))
    return rt


@pytest.fixture
def client(runtime):
    factory = Mock(return_value=runtime)
    app = create_app(Settings(), runtime_factory=factory)
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    factory.assert_called_once()
    assert app.state.runtime is None
    assert app.state.assessment_service is None


def test_health(client):
    assert client.get('/api/v1/health').json() == {'status': 'ready'}


def test_dataset(client):
    r = client.get('/api/v1/datasets')
    assert r.status_code == 200
    data = r.json()
    assert data['metadata']['snapshot_id'] == MVP_SNAPSHOT
    assert data['study_area']['type'] == 'MultiPolygon'
    assert data['supported_profiles'] == ['driving']
    assert data['competition_available'] is True


def test_route(client, runtime):
    r = client.post('/api/v1/routes', json=ROUTE)
    assert r.status_code == 200, r.text
    assert r.json()['geometry']['type'] == 'LineString'
    assert r.json()['travel_time_s'] == 120
    runtime.routing.calculate_route.assert_called_once_with(origin_node=1, destination_node=2, optimisation='time')


def test_same_node(client):
    r = client.post('/api/v1/routes', json={**ROUTE, 'destination': ROUTE['origin']})
    assert r.status_code == 200
    assert r.json()['geometry']['type'] == 'Point'
    assert r.json()['distance_m'] == r.json()['travel_time_s'] == 0


def test_assessment_and_shared_service(client):
    service = client.app.state.assessment_service
    for _ in range(2):
        r = client.post('/api/v1/assessments', json=ASSESSMENT)
        assert r.status_code == 200, r.text
        assert [x['candidate']['id'] for x in r.json()['results']] == ['B', 'A']
        assert client.app.state.assessment_service is service


@pytest.mark.parametrize('path,payload', [
    ('routes', {**ROUTE, 'profile': 'walking'}),
    ('routes', {**ROUTE, 'origin': [181, 50]}),
    ('routes', {**ROUTE, 'unexpected': True}),
    ('assessments', {**ASSESSMENT, 'travel_time_s': 1801}),
    ('assessments', {**ASSESSMENT, 'weights': {'competitor_count': 100}}),
])
def test_invalid_input(client, path, payload):
    r = client.post('/api/v1/'+path, json=payload)
    assert r.status_code == 422
    assert r.json()['code'] == 'INVALID_INPUT'
    assert r.json()['details']


def test_malformed_json(client):
    r = client.post('/api/v1/routes', content='{', headers={'Content-Type':'application/json'})
    assert r.status_code == 422
    assert r.json()['code'] == 'INVALID_INPUT'


def test_invalid_location(client, runtime):
    runtime.snapping.snap.side_effect = ValueError('Location outside study_area')
    r = client.post('/api/v1/routes', json=ROUTE)
    assert r.status_code == 422
    assert r.json()['code'] == 'INVALID_LOCATION'
    runtime.routing.calculate_route.assert_not_called()


def test_unmatched_assessment_is_atomic(client, runtime):
    runtime.snapping.snap.side_effect = [NS(node_id=1, snapped_coordinates=(19.91,50.06),snap_distance_m=0),
                                       NS(node_id=None, snapped_coordinates=None,snap_distance_m=350)]
    r = client.post('/api/v1/assessments', json=ASSESSMENT)
    assert r.status_code == 422
    assert r.json()['code'] == 'INVALID_LOCATION'
    assert 'results' not in r.json()
    runtime.isochrones.generate_isochrone.assert_not_called()


def test_no_route(client, runtime):
    runtime.routing.calculate_route.side_effect = NoRouteError('No route between selected nodes')
    r = client.post('/api/v1/routes', json=ROUTE)
    assert r.status_code == 422
    assert r.json()['code'] == 'NO_ROUTE'


def test_unexpected_error_is_sanitized(client, runtime):
    runtime.routing.calculate_route.side_effect = RuntimeError('private database details')
    r = client.post('/api/v1/routes', json=ROUTE)
    assert r.status_code == 500
    assert r.json()['code'] == 'INTERNAL_ERROR'
    assert 'private database details' not in r.text


def test_unavailable(client):
    client.app.state.runtime = None
    r = client.get('/api/v1/health')
    assert r.status_code == 503
    assert r.json() == {'status': 'not_ready'}
    for r in [client.get('/api/v1/datasets'), client.post('/api/v1/routes', json=ROUTE),
              client.post('/api/v1/assessments', json=ASSESSMENT)]:
        assert r.status_code == 503
        assert r.json()['code'] == 'DATA_UNAVAILABLE'


def test_openapi_contract(client):
    schema = client.get('/openapi.json').json()
    assert set(schema['paths']) == {'/api/v1/health','/api/v1/datasets','/api/v1/routes','/api/v1/assessments'}
    for path in ('routes','assessments'):
        response = schema['paths']['/api/v1/'+path]['post']['responses']['422']
        assert response['content']['application/json']['schema']['$ref'].endswith('/ErrorResponse')


def test_startup_failure():
    factory = Mock(side_effect=RuntimeError('Dataset unavailable'))
    app = create_app(Settings(), runtime_factory=factory)
    with pytest.raises(RuntimeError, match='Dataset unavailable'):
        with TestClient(app):
            pass
    assert app.state.runtime is None
    assert app.state.assessment_service is None
