# TD-10 — Sprint 7 technical handover

## Scope

GeoRoute Intelligence is a scenario-based location decision support MVP for Krakow. The completed functionality includes static driving routing, inbound/outbound accessibility, approximate isochrones, population and competitor analytics, multi-criteria scoring, REST API, and WebGIS with CSV/GeoJSON export. Sprint 7 adds system verification, model-validation tools, data/security review, local container deployment and backup recovery verification.

## Evidence available before final local verification

- Previous live API: 4 aligned operations, 12/12 HTTP checks; shortest 31.559 ms, fastest 31.382 ms; three-candidate assessments 7.923 s and 5.677 s.
- Engine-only five-candidate assessment: 11.431 s first batch, 9.162 s repeated batch; 40 route attempts succeeded, maximum 100.910 ms. Do not relabel these as Docker or browser benchmarks.
- Snapshot coverage: 96.16% of population associated to the network; 86.18% of demand points; 98.47% of fitness POI. The accepted demand coverage warning remains open as a methodological limitation.
- TD-01–08 marked complete by the project owner; detailed system, reference-time, audit and Docker logs not supplied to the author of this handover. The TD-09/10 package was syntax-checked and its new helper tests exercised without Docker. Container execution is local acceptance work.

## Evidence register

| Task | Artifact / verification | Status |
|---|---|---|
| TD-01 | `data/processed/webgis_e2e/report.json` and screenshots | Inspect actual report |
| TD-02 | `data/processed/api_performance_report.json` | Inspect actual report and environment |
| TD-03 | `data/processed/travel_time_validation_report.json` | Reference evidence required; estimates are not ground truth |
| TD-04 | `data/processed/data_quality_audit.json` | Inspect checks, warnings and diagnostics |
| TD-05 | `data/processed/security_review.json`, `dependency_audit.json` | Inspect findings; no security certification |
| TD-06–08 | Docker build, healthy status, role check, pip check | Owner confirmation; preserve actual evidence |
| TD-09 | `data/processed/td09/restore_report.json`, dependency inventories, separate build | Pending execution |
| TD-10 | Installation guide, reproducibility report, this handover | Prepared; complete after reviewing evidence |

Store redacted evidence in `docs/deployment/evidence/` if appropriate. Review dependency URLs and any absolute paths before committing; keep backups and `.env` outside version control. Associate the reports with the actual tested commit, snapshot, operating environment and date. The earlier test scripts can overwrite their outputs, so preserve host and container reports separately when comparing.

## Release decision

Accept the local MVP when all required functional and integrity tests pass, known warnings are documented, the local app is healthy and backup recovery succeeds. If the five-candidate HTTP benchmark exceeds 15 s, retain the failure and optimize or revise the requirement explicitly; do not substitute a faster host benchmark. Do not silently downgrade an empirical travel-time-validation requirement to a code test. If real observations are absent, record TD-03 as a documented limitation or deferred validation, not a measured accuracy success. A public deployment additionally requires a dedicated security, license and operating-cost review.

## Residual limitations and follow-up

Static costs exclude live traffic, junction delays and full turn restrictions. Nearest-node association omits off-network cost. Finite network extent can truncate accessibility; concave hulls generalize reachable road segments and are not the basis for population counts. Census 2021 and OSM coverage are imperfect; global coverage figures are not candidate-specific confidence intervals. MCDA scores are relative to the selected alternatives and weights. No persistent analysis history, public authentication, rate limiting, TLS or automated production backups in this MVP. Independent calibration, multi-user resilience and verified third-party reuse terms are future work.

## Documentation index

- `system-validation.md`: browser and HTTP performance protocol
- `travel-time-validation.md`: reference observations and model comparison
- `data-quality-review.md`: integrity checks and coverage
- `security-review.md`: bounded security and dependencies review
- `container-deployment.md`: architecture and configuration
- `installation-guide.md`: operations and recovery
- `reproducibility-report.md`: isolated restore protocol and evidence
- `sprint7-handover.md`: acceptance and limitations
