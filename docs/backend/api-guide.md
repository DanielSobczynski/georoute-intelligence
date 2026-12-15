# API guide

Base URL: `http://127.0.0.1:8000/api/v1`. JSON requests and responses. Coordinates use longitude, latitude in EPSG:4326; time seconds, distance metres. Convert to Leaflet's latitude/longitude order only for Leaflet APIs that need it; GeoJSON itself stays longitude/latitude.

| Method | Path | Success |
|---|---|---|
| GET | /health | `{"status":"ready"}` |
| GET | /datasets | Metadata, competition availability, study-area MultiPolygon, supported profiles |
| POST | /routes | Route geometry, costs, snaps, metadata |
| POST | /assessments | Complete rank-ordered candidate list, weights, parameters, metadata, transient UUID |

Routing request:

```json
{"origin":[19.91,50.06],"destination":[20.037,50.072],"optimisation":"time","profile":"driving"}
```

Assessment request:

```json
{"candidates":[{"id":"A","name":"Western Krakow","coordinates":[19.91,50.06]},{"id":"B","name":"Southern Krakow","coordinates":[19.93,50.02]},{"id":"C","name":"Nowa Huta","coordinates":[20.037,50.072]}],"travel_time_s":900,"direction":"inbound","profile":"driving","weights":{"accessible_population":60,"mean_travel_time":40,"competitor_count":0}}
```

Frontend guidance: render `results[].accessibility_geometry` with GeoJSON; rank using `rank` and `score` from backend, not a duplicate JS scoring algorithm. Display warnings and raw null values as unavailable, not zero. Disable competition weight if `competition_available` is false. Use `snapped_coordinates` and `snap_distance_m` to explain road association. Render route `Point` for identical snapped nodes. Show loading state during assessments; use a request timeout that accommodates the synchronous workload. Results are not persisted; the UUID is a correlation identifier. Keep browser state for comparison and export. No assessment history endpoint.

| HTTP | Body/code | Meaning |
|---|---|---|
| 422 | INVALID_INPUT | Pydantic or numerical weight validation |
| 422 | INVALID_LOCATION | Outside study area or unmatched snapping |
| 422 | NO_ROUTE | No directed route |
| 503 | DATA_UNAVAILABLE | Runtime or enabled competition criterion unavailable |
| 500 | INTERNAL_ERROR | Unexpected server failure; details in server logs |
| 503 | `{"status":"not_ready"}` | Health-only readiness response |

Example error: `{"code":"INVALID_INPUT","message":"Request validation failed","details":[{"field":"travel_time_s","message":"Input should be less than or equal to 1800"}]}`. Detail messages may vary with Pydantic versions. Framework 404/405 responses are outside this custom error contract. No partial ranking on error. Swagger `/docs`, ReDoc `/redoc`, live schema `/openapi.json`.
