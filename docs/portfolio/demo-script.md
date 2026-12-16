# Demonstration scenarios and video storyboard

## Preparation

Start the local app and wait for health `ready`. Open `/app/`, set browser zoom to 100%, use a 1920×1080 (or 1600×900) viewport, close developer tools and avoid showing `.env` or private paths. Confirm basemap attribution is visible. Record the screen using a local screen recorder; export MP4. Do not present the old screenshots as the current version. A fresh load should restore the original regression coordinates.

## Scenario A — location assessment (fixed example)

1. Choose Assessment and Load example. Check A `(19.9100, 50.0600)`, B `(19.9300, 50.0200)`, C `(20.0370, 50.0720)` in lon/lat order.
2. Select inbound, driving, 15 min and weights 60/40/0. Run assessment. Expected ranking B 75.198100, C 54.410410, A 0.000000 on the original snapshot.
3. Select a row; highlight the associated catchment. Fit results and show all. Open the data quality panel and explain why these are estimated network-based catchments.
4. Change weights to 50/50/50; run again. Expected C 65.148641, B 45.998416, A 33.333333. Explain relative ranking and sensitivity rather than proclaiming an objectively best site.
5. Export CSV and GeoJSON. Open GeoJSON in QGIS; inspect candidate identifiers, geometry and indicators. If demonstrating a different dataset, do not claim the exact regression scores.

## Scenario B — route planning

Switch to Route planning, load example, calculate shortest and fastest. Original snapshot: 12.011 km / 16.40 min vs 13.275 km / 14.72 min. Explain directed network and static time weights. Show snapping offsets and export the selected route. Swap endpoints to demonstrate directionality without promising the same result.

## 90-second portfolio recording storyboard

| Time | On screen | Suggested narration |
|---|---|---|
| 0–10 s | App, boundary and candidate controls | GeoRoute Intelligence compares candidate service locations using road-network accessibility and market indicators. |
| 10–30 s | Load example, run 15-min assessment, results | A directed graph determines which nodes can reach each candidate. Population and fitness records are aggregated by network association. |
| 30–47 s | Highlight catchment and ranking | These polygons visualise estimated access; they are not used to count people. Scores are relative to the alternatives. |
| 47–60 s | Change weights and show new ranking | A configurable weighted decision model supports sensitivity analysis. |
| 60–76 s | Route planning and comparison | The same engine supports shortest and fastest driving routes. |
| 76–90 s | Export or architecture diagram | A versioned PostGIS backend, documented API and local container deployment connect the full workflow. |

Trim idle calculation waits only if clearly indicated; do not imply a shorter real runtime. Keep actual warnings visible where relevant. Capture assessment, route and mobile screenshots in current build. Add the video link to README only after the video exists and is approved for publication.
