# BE-10 — Testing and performance report

## Test evidence

| Suite | Count | Evidence |
|---|---:|---|
| Sprint 4 unit | 49 expected | User confirmed previous tests passed; exact console count not supplied |
| Sprint 4 PostGIS integration | 6 expected | User confirmed previous checks; exact console count not supplied |
| BE-03–05 | 36 | Passed in authoring environment; real-data demo provided by user |
| BE-06–09 | 18 | Passed in authoring environment; user marked implementation complete |
| BE-10 | 10 | Passed in authoring environment |
| Sprint 5 total | 64 | Re-run together: 64 passed in 2.75 s |
| Full repository | 119 expected | Pending local full-suite log |

Authoring tests use archived Sprint 5 code and synthetic runtime fixtures with test-only equivalents of Settings and NoRouteError. No stubs are distributed. Actual Sprint 4 code/PostGIS not available in that environment. FastAPI 0.128.2, Pydantic 2.13.5, Shapely 2.1.2, HTTPX 0.28.1, Pytest 9.0.2, PyYAML 6.0.3, jsonschema 4.26.0. The BE-10 checks cover design alignment, response-schema validation for all four endpoints and one error, coordinate limits, extreme weights, competition unavailable with positive and zero weight.

## Real-data baseline (user-provided logs)

Snapshot `94852227-18a3-4a53-a532-125ce034d984`, `validated_with_warnings`. 21,467 nodes; 47,886 edges; 33,657 demand points; 1,162,391 residents, of whom 1,117,747 matched; 131 fitness POIs, 129 matched.

| Measurement | Result | Scope |
|---|---:|---|
| Startup | 20.870 s | Sprint 4 benchmark |
| Route median (40 attempts) | 22.060 ms | Sprint 4 engine |
| Route P95 | 45.636 ms | Sprint 4 engine |
| Route maximum | 100.910 ms | Sprint 4 engine, no failures |
| Five candidates, cold geometry cache | 11.431 s | Sprint 4 engine |
| Five candidates, warm geometry cache | 9.162 s | Sprint 4 engine |
| Assessment, default weights | 8.458 s | Sprint 5 standalone 3-candidate service + serialization |
| Assessment, equal weights | 6.073 s | Sprint 5 standalone 3-candidate service + serialization |

The 2 s route and 15 s five-candidate engine targets were met for the measured Sprint 4 sample. The Sprint 5 timings are not HTTP timings and the three-candidate demo cannot establish the five-candidate end-to-end target. The two successive runs do not isolate the cache effect. Geometry is the primary observed bottleneck. Full five-candidate HTTP and browser performance, memory/concurrency, and public deployment hardening remain Sprint 7 scope.

## Local HTTP smoke acceptance

Run `python -m backend.examples.api_contract_demo` with Uvicorn active on port 8000. It expects the recorded snapshot and checks 12 HTTP calls: health, datasets, both routing modes, same-node route, default and equal-weight assessments, invalid profile, outside-study-area location, invalid cutoff, unnormalisable weights and duplicate candidates. Validate success and error bodies against the live OpenAPI schema and compare numerical results to the recorded regressions. The script writes `data/processed/api_smoke_report.json` only after all checks pass; no complete geometry payloads are duplicated in evidence. Timings are local HTTP measurements (not a load test). Record the real output before declaring BE-10 complete. Local 503/500 and no-route behavior is covered in synthetic tests; do not intentionally disrupt the live database for smoke testing.
