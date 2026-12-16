# TD-05 — Security and dependency review

## Threat model and deployment boundary

The MVP is a single-user local decision-support tool. The current review covers the Sprint 5 and 6 code packages and bounded local HTTP/repository checks. It is not a penetration test or a production security certification. The actual dependency environment, Docker image, database permissions and repository history need local verification. Maintain loopback-only host publishing in Sprint 7. Do not expose an unauthenticated API to the public internet.

| Area | Finding from supplied implementation | Disposition |
|---|---|---|
| Input validation | Pydantic forbids extra fields, limits candidates to 2–5, travel cutoff to 60–1800 s, coordinates to valid ranges, and checks weights | Retest via local HTTP |
| Error handling | Generic unexpected-error response; server logs exception | Verify local behaviour; restrict logs in deployment |
| SQL | Repository design uses parameterised snapshot queries; TD-04 uses bound values | Inspect actual ETL and repository source locally |
| Browser DOM | Candidate and source names rendered as text; marker HTML uses fixed IDs/colours; result IDs checked against local candidates | Maintain this discipline for future UI features |
| CSV export | Formula-like strings are prefixed; numeric values kept numeric | Existing regression test; not a universal spreadsheet security guarantee |
| CDN | Leaflet 1.9.4 loaded with integrity hashes and crossorigin attribute | Version pinning/SRI reduces tampering risk, not vulnerability risk |
| Authentication / TLS | No authentication in reviewed MVP; local HTTP | Public deployment blocked until access controls and TLS are configured |
| Resource exhaustion | Expensive assessments serialized by a process-local lock, but no request size limit, rate limit or bounded queue in reviewed API | Add these at a trusted proxy/application boundary before public access; benchmark after hardening |
| Secrets | `.env` used by the local project; actual tracked files and history not inspected | Check `.gitignore`, tracking and historical exposure locally; never publish credentials |
| Database | PostgreSQL account privileges and host exposure not verified | Separate read-only runtime role from import role where feasible; restrict network access |
| Dependencies | Actual installed versions and advisory results not available to author | Audit installed environment and later runtime container; review and retest fixes |
| Data reuse | OSM attribution displayed; other reuse terms and acquisition dates incomplete | Verify before publishing data/dumps; review ODbL and source-specific terms |

Same-origin hosting and lack of CORS grants are not authentication or protection against all cross-site requests. A lock is not a rate limiter. An HTTP 404 for a secret path does not prove that no secret exists in the repository or its history.

## Local checks

Run `python -m backend.examples.security_review` against the local Uvicorn server. The script tests bounded malformed requests, expected error format, denial of a few sensitive static paths and basic Git hygiene. It does not read or print dotenv contents or send test data outside localhost. A Git filename check cannot detect secrets embedded in code or previous commits. Review tracked files and history separately using a secret-scanning workflow; revoke/rotate any actually exposed credential before publishing. Do not paste credentials or unredacted logs into issue trackers.

## Dependency review (Windows PowerShell)

From the activated project environment:

```powershell
python -m pip check
$auditDir = Join-Path $env:TEMP 'georoute-audit-venv'
python -m venv $auditDir
$auditPython = Join-Path $auditDir 'Scripts/python.exe'
& $auditPython -m pip install pip-audit
$projectSitePackages = (Resolve-Path .venv/Lib/site-packages).Path
& $auditPython -m pip_audit --path $projectSitePackages -f json -o data/processed/dependency_audit.json
```

This keeps the scanner and its dependencies outside the project environment. The audit requires internet access to an advisory service and discloses package names/versions to that service. Check exit status, skipped packages and errors; a failed network query is not a successful audit. Do not use `--fix` automatically. Review runtime versus development dependency impact, proposed fixed versions, compatibility and regressions before updating locks. Repeat the audit against the final runtime image and separately review the JS/CDN dependency and OS/system libraries. A clean Python advisory report is not proof of overall security.

Reference: [PyPA pip-audit documentation](https://github.com/pypa/pip-audit), including `--path`, JSON output and audit limitations.

## Basemap and release controls

The app uses the standard OpenStreetMap raster tile service. Keep visible attribution, normal browser caching, a valid referrer for web access and no bulk download/prefetch. Review [OSMF Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/) before release; a public or high-traffic deployment may require a suitable alternative provider. Do not assume tile access confers the right to redistribute all source datasets. Distinguish application code licensing, OSM database licensing and third-party data rights. Confirm the latter before distributing a database dump or extracted data.

## Release gate

Local deployment may proceed after bounded checks and an explicit review of audit findings. Internet exposure is outside the present release boundary. Re-evaluate TLS, authentication, rate limiting, body limits, connection/queue limits, timeouts, security headers compatible with Leaflet/Swagger, container privileges and database network policy before changing that boundary.
