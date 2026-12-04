# REST API Contract — SA-10

[OpenAPI 3.0.3 source](openapi.yaml)

| Method | Path | Purpose | Use case |
|---|---|---|---|
| GET | /api/v1/health | Readiness | Operational support |
| GET | /api/v1/datasets | Active snapshot metadata and supported options | UC-01, UC-05, UC-06 |
| POST | /api/v1/routes | Compute standalone route | UC-04 |
| POST | /api/v1/assessments | Calculate accessibility, indicators and ranking | UC-05 |

The contract is design-first. FastAPI's generated OpenAPI must be reconciled against this file after implementation. Override FastAPI's default validation response to match ErrorResponse. No GET /assessments/{id} because history is deferred. Candidate editing and comparison are browser state; CSV or GeoJSON export (Should) can be performed in the frontend. The initial data import is CLI-based, not an HTTP endpoint. The health endpoint reports readiness, not simply process liveness.

## Semantic constraints beyond the schema

Unique candidate IDs; coordinates in supported study area; snap distance <= 250 m; finite values; at least one positive demand/time weight; positive competitor weight only when optional data and functionality are available; no duplicate demand records. Validate geometry ring closure and numeric coordinate bounds. The dataset coverage and quality gate must pass for the analysis to return success. Missing inputs/data cannot be silently interpreted as zero. Threshold is 60–1800 seconds, candidate count 2–5. These provisional limits protect the initial synchronous demo and will be benchmarked.

## Example request

The example coordinates are illustrative Kraków points, not identified commercial sites. No actual routing result is implied.

```json
{
  "candidates": [
    {
      "id": "A",
      "name": "Candidate A",
      "coordinates": [
        19.94,
        50.06
      ]
    },
    {
      "id": "B",
      "name": "Candidate B",
      "coordinates": [
        19.91,
        50.08
      ]
    }
  ],
  "travel_time_s": 900,
  "direction": "inbound",
  "profile": "driving",
  "weights": {
    "accessible_population": 60,
    "mean_travel_time": 40
  }
}
```

Response contains candidate records, approximate accessibility geometries, raw indicators, criterion scores, ranks, normalized weights and snapshot/methodology metadata. Geometry is a GeoJSON geometry object, not a full FeatureCollection. The frontend converts it into map features with candidate IDs. Time in seconds; distance in metres. API responses contain no real-time travel predictions.

## Error mapping

422: invalid inputs, unsupported options, snapping outside tolerance, no route; 503: missing required data or inadequate coverage; 500: unexpected errors. Return generic unexpected error messages, log diagnostic details internally. Do not return incomplete ranking as 200.

## Review

Import `openapi.yaml` into an OpenAPI editor or validator. The package checks syntax, references and request examples; full OpenAPI linting and runtime contract tests remain pending.
