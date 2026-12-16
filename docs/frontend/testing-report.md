# FE-12 — Frontend testing report

## Automated tests (authoring environment)

| Suite | Tests passed |
|---|---:|
| assessment.test.mjs | 12 |
| results.test.mjs | 8 |
| routing-export.test.mjs | 8 |
| tile-status.test.mjs | 3 |
| Total JavaScript | 31 |
| test_frontend_mount.py | 2 |

Node.js 22.16.0 was used. All JavaScript modules also passed syntax checks. HTML identifiers are unique and literal ID references from app.js resolve. Static hosting tests use a minimal FastAPI application without PostGIS; the unit tests do not prove browser rendering. A Chromium layout test could not navigate because browser network access was blocked by the environment (ERR_BLOCKED_BY_ADMINISTRATOR). No claim of browser test success is made for FE-11.

Reproduce from repository root:

```powershell
node --experimental-default-type=module --test frontend/tests/*.test.mjs
python -m pytest backend/tests/unit/test_frontend_mount.py -q
```

Node.js is optional for normal operation. Existing Python API regression tests remain applicable.

## User-provided evidence from earlier builds

- FE-01–03: screenshot shows API ready, study boundary, OSM basemap and dataset metadata.
- FE-04–06: user reported a successful assessment of three candidates, 11.53 s.
- FE-07–08: screenshot shows coloured catchments, selected ranking entry, raw indicator bars and three-candidate assessment, 8.13 s. Coordinates differ from the original demo, so the ranking is not a regression baseline.
- FE-09–10: screenshot shows a shortest route of 7.465 km, 10.36 min, snapping offsets of 27.3 m and 21.5 m, and elapsed time 0.025 s. A stale basemap error is visible; FE-11 changes its handling. Export buttons are visible, but file content/import is not established by this screenshot alone.

## Local acceptance checks for final frontend

1. Open the app and confirm API ready, current metadata and boundary. Pan/zoom, toggle No basemap and restore OpenStreetMap; notice clears after a successful load cycle or basemap removal. A real network failure should still be reported.
2. Load assessment example, run 15-minute inbound with 60/40/0; expect B > C > A with scores about 75.20, 54.41, 0.00 for the pinned snapshot. Use equal weights and confirm C > B > A. Move a point and confirm invalidation. Test coordinate entry and an outside point.
3. Click ranking entries and polygons, Show all, Fit results, switch workspaces and verify preservation of unchanged results.
4. Load route example, run shortest and fastest; expected 12.011 km/16.40 min and 13.275 km/14.72 min respectively. Swap, test same-node and clear. Confirm errors do not display stale results.
5. Export assessment and route as CSV and GeoJSON; open GeoJSON in QGIS, verify geometry/CRS and attributes; check CSV seconds/metres, nullable values and candidate IDs.
6. At desktop and mobile viewport widths (e.g. 1440 x 900 and 390 x 844), verify navigation, map resizing, sticky controls on desktop, mobile shortcuts, focus, horizontal table scrolling and no page-wide overflow. Confirm real Leaflet rendering after resizing.
7. Run the existing live API contract demo and full Python regression suite during Sprint 7. Retain reports and screenshots for portfolio evidence.

Final live verification is pending in the user's environment. No backend code or database changes are part of FE-11–12.
