# Sprint 5 — Backend & REST API

## Scope

The synchronous, single-process GeoRoute Intelligence MVP exposes the Sprint 4 analytical engine through four versioned HTTP operations. It adds request/response contracts, min-max weighted scoring, assessment orchestration and a consistent domain-error format. The frontend is deferred to Sprint 6.

| Task | Deliverable | Evidence |
|---|---|---|
| BE-01–02 | FastAPI application and process-local runtime | Local startup reported successful |
| BE-03–05 | Pydantic contracts, scoring, assessment service | Real-data assessment demo output; synthetic tests |
| BE-06–09 | HTTP endpoints, dependency injection, error mapping | User marked tasks complete; archived code and synthetic HTTP tests |
| BE-10 | OpenAPI reconciliation, regression and live smoke checks | 64 Sprint 5 synthetic tests passed in authoring environment; local live check pending |
| BE-11 | Technical documentation | This documentation and ADRs |

## Reproduction

Activate the existing Python virtual environment from the repository root. Start the existing PostGIS container and configure `.env` as in Sprint 3. Do not commit credentials. Set `GEOROUTE_SNAPSHOT_ID=94852227-18a3-4a53-a532-125ce034d984` for the recorded numerical regression.

```powershell
python -m pip install -r requirements-be10-dev.txt
python -m pytest backend/tests -q
docker compose up -d
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Start Docker before running the full suite, because Sprint 4 integration tests require PostGIS and the original GraphML. In a separate activated terminal:

```powershell
python -m backend.examples.api_contract_demo
```

Swagger: http://127.0.0.1:8000/docs. The live smoke script compares the published OpenAPI to the original design, validates the exercised HTTP response bodies using JSON Schema, checks known numerical results, and writes the locally generated runtime contract and a timing report after success.

## Documents

- [Architecture and lifecycle](architecture.md)
- [Scoring and assessment](scoring-and-assessment.md)
- [API usage and errors](api-guide.md)
- [OpenAPI reconciliation](../system/api/openapi-alignment.md)
- [Test and performance evidence](testing-report.md)

## Acceptance

Close Sprint 5 after the local full suite and live smoke checks pass. The authoring environment does not contain the actual project database or Sprint 4 implementation. User confirmation of previous task completion is not a substitute for the BE-10 live output. The new documentation records the measured standalone assessment and Sprint 4 engine timings, not unmeasured HTTP latency.
