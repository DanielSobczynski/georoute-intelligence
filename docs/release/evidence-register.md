# Evidence register

Snapshot: `94852227-18a3-4a53-a532-125ce034d984`. The observed values below are from user-supplied console logs, not independently rerun. Preserve the final test commit, runtime environment and dates with each report. The author did not access the live repo or Docker daemon.

| Evidence | Status | Path or source |
|---|---|---|
| Sprint 3 dataset | Observed | `docs/data/data-quality-report.md`; earlier logs |
| Sprint 4 market metrics | Observed | `docs/routing/evidence/candidate-metrics.csv`; earlier logs |
| Sprint 4 benchmark | Observed | `docs/routing/evidence/benchmark-candidates.csv`; earlier logs |
| Sprint 5 live API | Observed 12/12 | `data/processed/api_smoke_report.json` |
| Sprint 6 actual UI | Observed screenshots | `docs/portfolio/screenshots/` (development builds) |
| Final pytest and JS | Final log not supplied | `python -m pytest backend/tests deployment/tests -q`; node tests |
| TD-01 E2E | Owner-confirmed | `data/processed/webgis_e2e/report.json` |
| TD-02 five-candidate HTTP | Owner-confirmed | `data/processed/api_performance_report.json` |
| TD-03 travel-time reference | Owner-confirmed task, accuracy unverified | `data/processed/travel_time_validation_report.json` |
| TD-04 data audit | Owner-confirmed | `data/processed/data_quality_audit.json` |
| TD-05 security review | Owner-confirmed | `data/processed/security_review.json`, `dependency_audit.json` |
| TD-06–08 Docker / permissions | Owner-confirmed | Local Compose status, `verify_database_access.py`, `pip check` |
| TD-09 isolated restore | Owner-confirmed | `data/processed/td09/restore_report.json`, version inventories |

Use `python -m deployment.release_evidence` to summarise local reports. The helper is read-only and intentionally does not declare overall acceptance. Review report contents, provenance, failed checks and any warnings. Do not publish full logs, backups, secrets, absolute host paths or unverified dataset contents. If sharing selected results, copy redacted files into `docs/release/evidence/` and reference the exact commit and environment.
