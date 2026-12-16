"""Static hosting checks; no PostGIS or external CDN required."""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.app.api.frontend import mount_frontend, FRONTEND_DIR


def test_frontend_served_without_openapi_changes():
    app = FastAPI()

    @app.get('/api/v1/health')
    def health():
        return {'status': 'ready'}

    before = app.openapi()['paths'].copy()
    mount_frontend(app)
    app.openapi_schema = None
    assert app.openapi()['paths'] == before
    with TestClient(app) as client:
        response = client.get('/app/')
        assert response.status_code == 200
        assert 'GeoRoute Intelligence' in response.text
        for asset in ('css/app.css', 'js/app.js', 'js/api.js', 'js/map.js'):
            assert client.get('/app/' + asset).status_code == 200
        assert client.get('/api/v1/health').json() == {'status': 'ready'}
        assert client.get('/app/missing.js').status_code == 404
    assert (FRONTEND_DIR / 'index.html').is_file()


def test_api_only_deployment(tmp_path):
    app = FastAPI()
    mount_frontend(app, tmp_path)
    with TestClient(app) as client:
        assert client.get('/app/').status_code == 404
