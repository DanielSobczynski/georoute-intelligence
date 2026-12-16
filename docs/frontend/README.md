# Sprint 6 — WebGIS frontend

The English-language WebGIS provides interactive location assessment and route planning for Krakow. It uses HTML, CSS, JavaScript ES modules, Leaflet 1.9.4 and the existing REST API. FastAPI serves the static application at `/app/` on the same origin; no npm build or CORS configuration is needed.

## Run locally

From the repository root:

```powershell
docker compose up -d
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/app/> after startup. Do not open the HTML file directly. Swagger remains at `/docs`. Static asset updates normally require only Ctrl+F5 in the browser.

## Modules and responsibilities

| File | Responsibility |
|---|---|
| `frontend/index.html` | Semantic application shell, controls and results |
| `frontend/css/app.css` | Responsive workspace, compact sidebar, accessible focus and result styling |
| `frontend/js/app.js` | State, event handlers, metadata, analysis orchestration and display |
| `frontend/js/api.js` | Same-origin fetch client, timeout and structured API errors |
| `frontend/js/map.js` | Leaflet map, geometry layers, markers, selection and viewport |
| `frontend/js/assessment.js` | Candidate management, request and coordinate validation |
| `frontend/js/results.js` | Assessment response validation and indicator formatting |
| `frontend/js/routing.js` | Routing request and response validation |
| `frontend/js/exports.js` | CSV and GeoJSON creation and download |
| `frontend/js/tile-status.js` | Independent, recoverable basemap notices |
| `backend/app/api/frontend.py` | Optional static hosting mount |

## User guide

**Assessment:** select Assessment, activate Add points and click inside Krakow, or open Enter coordinates and enter decimal degrees. Add two to five candidates; rename or drag markers as needed. Set inbound/outbound, 1–30 minutes, and criterion weights (default 60/40/0). Run assessment. Select a ranking entry to focus its catchment; use Show all to clear selection. Export CSV or GeoJSON from the results panel. Load example restores the three original demonstration locations.

**Route planning:** choose Origin or Destination and click inside the study area, or enter coordinates. Select fastest or shortest and calculate. Swap reverses endpoints; changes invalidate the old route. Export CSV or GeoJSON. Load example selects the Western Krakow and Nowa Huta points.

**Map:** use Fit study area, Fit results or Fit route to change the view. Expand map toggles a larger viewport. Layers can be shown/hidden independently. On narrow screens use Controls, Map and Results shortcuts. Data and methodology sections are collapsible.

## Contract and state

All API and GeoJSON coordinates use longitude, latitude (EPSG:4326); Leaflet map methods use latitude, longitude. Study area geometry comes from `/api/v1/datasets`. Backend validation is authoritative; a candidate inside the boundary can still fail network snapping. Input edits invalidate the corresponding result, dataset refresh invalidates both, and mode switching preserves each mode's current result. The application stores no results persistently. Exports retain raw indicator units and provenance; null is not converted into zero.

## Limitations

The map uses Leaflet 1.9.4 from a CDN with SRI and the standard OpenStreetMap tile service with attribution. Both require browser internet connectivity. A partial tile load failure is displayed as a non-blocking notice and can clear on the next successful tile loading cycle. No automatic bulk tile retry or offline prefetch is performed. The analytical API does not depend on map tiles. Review source licences, tile usage policy and public deployment suitability in Sprint 7. Catchments are approximate display geometries, not the basis for population calculations. Travel times are static model estimates, not live traffic predictions.

See [testing report](testing-report.md), [UI decisions](ui-ux.md), [candidate assessment](candidate-assessment.md), [assessment visualisation](assessment-visualisation.md) and [routing and export](routing-and-export.md) for further details.
