# Assessment visualisation (FE-07–FE-08)

The frontend consumes `AssessmentResponse.results` from the existing REST contract. `results.js` validates result IDs, geometry shape, coordinates, indicators and score range before display. Backend rank and scores are authoritative; no client-side reranking or spatial calculations are performed. Ties retain their shared rank. `Point`, `Polygon` and `MultiPolygon` are rendered using Leaflet GeoJSON in WGS84. Explicit marker positions convert longitude/latitude to Leaflet latitude/longitude.

Each candidate uses the existing A–E palette for its marker, catchment, snapping offset and table/chart labels. Catchments and snapping offsets are separate togglable layers. Selection highlights one candidate, and table selection zooms to its geometry. A result becomes invalid on input changes, dataset refresh, or failure. After successful submission the map switches to inspection mode.

The ranking table includes raw population, weighted mean travel time in minutes, competition, snap distance and relative score. Null indicators are displayed as N/A. Comparison bars scale within each raw metric, not across metrics. Dataset provenance and warnings remain available through collapsed sections; the desktop sidebar scrolls independently with a persistent action footer. Mobile layout uses page scrolling.

The polygons are visual approximations and may overlap or extend outside Krakow's administrative boundary. The population calculation remains node-based. No route geometry is implied by straight-line snapping links. No backend changes are made by this stage.
