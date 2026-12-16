# FE-04–FE-06 — Interactive candidate assessment

## Workflow
After the dataset loads, add mode is enabled. Click within the study area to place up to five candidates, drag markers to change their coordinates, edit their names, or remove candidates. Switch off add mode to inspect coordinates without changing the candidate set. Load example replaces the current candidates after confirmation. Clear removes all candidates.

Set direction (inbound/outbound), a whole-minute cutoff (1–30), and relative criterion weights (0–100 per criterion in the UI). Population or travel time must have positive weight. The displayed percentages are normalised client-side for guidance; raw weights are sent to the authoritative API. Competition weight is zero and disabled if the dataset reports competition unavailable.

`assessment.js` handles validation and request construction. The client checks Polygon/MultiPolygon membership (including holes and boundaries), but the backend is authoritative for coverage, nearest-node snapping and all analytical results. Geographic inputs use longitude/latitude; Leaflet markers use latitude/longitude. The UI does not calculate the ranking itself.

`app.js` owns the current candidates, dataset, pending request and latest successful assessment. During an assessment, editing and refresh are disabled. Editing candidates or parameters, or refreshing the dataset, invalidates the displayed result. API failures never show an old result as a new result. `api.js` submits the request to `/api/v1/assessments` using a 60-second client timeout. A client timeout does not guarantee cancellation of server-side computation.

The diagnostic response panel shows the assessment ID, elapsed client time, highest-ranked candidate(s), warnings and raw JSON. Detailed ranking, isochrone rendering and export are deferred to later FE tasks. No backend files are changed.

## Verification
The twelve pure JavaScript tests in `frontend/tests/assessment.test.mjs` passed under Node.js 22.16.0 in the authoring environment. All JavaScript modules passed Node syntax checks. The browser smoke attempt was blocked by the environment's browser navigation policy; the Leaflet CDN was also unreachable in that environment. Real map gestures and live API integration still require local acceptance testing. Node is optional and only needed to rerun the standalone JavaScript tests; the frontend itself needs no Node installation or build.

## Local acceptance
1. Reload `/app/` with an active backend and verify metadata and study boundary.
2. Add points inside Krakow, reject a point outside the study area, drag a marker, rename and remove candidates, verify the five-point limit and inspection mode.
3. Clear and load the example; choose 15 minutes, inbound, and 60/40/0. Run assessment. Expect Southern Krakow (75.20), Nowa Huta (54.41), Western Krakow (0.00) in the JSON response for the existing snapshot.
4. Change weights to 50/50/50. Verify the previous result disappears and a new assessment ranks Nowa Huta first (65.15).
5. Set both population and time weights to zero; submit must be disabled. Test an unmatched location inside the study area; an API error should be visible with no result.
6. Confirm Swagger and metadata refresh still work. Check all visible controls on desktop and a narrow viewport.
