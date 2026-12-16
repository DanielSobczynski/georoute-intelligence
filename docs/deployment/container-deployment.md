# Container deployment — TD-06–TD-08

## Scope and status

A local, same-origin deployment of the existing modular monolith. Configuration and startup helper prepared; actual image build, Docker networking, runtime performance and full restore verification remain local acceptance tasks. No claim of production readiness or vulnerability clearance.

## Architecture

- Existing Compose `db` service and persistent volume remain defined in the original file.
- `compose.app.yml` adds `app`, a non-root Python 3.12 Linux container serving FastAPI, WebGIS and the in-memory analytical engine through Uvicorn (one worker).
- The service resolves `db` via the Compose network on port 5432. Published host endpoint is `127.0.0.1:8000` only.
- No database or host project directories are mounted into the app. A restrictive build context excludes raw data, backups, local secrets and dev dependencies.
- The app container has read-only root filesystem, a temporary `/tmp`, dropped capabilities and no-new-privileges. These controls are defense in depth, not a public security boundary.

## Configuration and lifecycle

`POSTGRES_DB` and `GEOROUTE_SNAPSHOT_ID` are taken from the local deployment configuration. `GEOROUTE_APP_PASSWORD` is distinct from the database administrator credential. The app maps it to the existing repository's `POSTGRES_PASSWORD` variable. The role has SELECT grants on the versioned source tables/view and a read-only transaction default; object privileges are the actual restriction. The verification helper checks expected role attributes and effective privileges on the relevant relations. No existing grants are revoked.

A small startup helper waits for a successful authenticated database query, then replaces itself with Uvicorn. The FastAPI lifespan loads and validates the snapshot, builds the graph and indexes, and initializes one shared AssessmentService. Docker healthcheck queries `/api/v1/health` and requires `ready`. Readiness is an application-state indicator, not continuous database availability; the loaded snapshot remains in memory. Restart is needed to switch datasets.

## Runtime dependencies

`requirements-runtime.txt` lists direct pinned packages. The ETL, test and audit toolchains remain in the host development environment. Native scientific/geospatial wheels are required for Python 3.12 Linux; Shapely GEOS >=3.11 is checked during build. The base image tag and direct pins are not a complete reproducible dependency lock. Capture the full resolved environment and base image digest in TD-09, audit them and verify on the target architecture. The original host benchmark is not a container benchmark.

## Data preservation and operations

Use the existing Compose project and database volume; the initial app build uses `--no-deps`. Back up with pg_dump custom format and copy the archive as a file, not through PowerShell binary redirection. The initial local deployment does not recreate or import the dataset. A fresh installation needs schema initialization plus ETL or a verified restore. Stop/remove only `app` for rollback. See the root README for commands.

## Acceptance criteria

1. Existing database starts and backup archive is present and readable.
2. Compose merged configuration validates; app image builds with dependency checks.
3. App runs as non-root, receives the correct database endpoint, and becomes healthy.
4. Selected runtime database grants are verified; no unexpected privileges on app relations.
5. Active dataset UUID and API numerical regressions match the validated baseline.
6. WebGIS, routes and assessment work through the container endpoint; rerun browser and HTTP benchmarks.
7. App stop/rebuild leaves the database volume and snapshot intact.
8. Record runtime versions, image digest, results and unresolved findings for TD-09/10.

## Remaining risks

Local environment password is visible to privileged Docker users; not an external secret store. Dependency and source-license checks must be evaluated using actual audit evidence. The existing database port binding is not changed by the overlay; confirm it remains local. Public exposure requires a separate security review, authorization, traffic limits, TLS, monitoring and a suitable basemap provider. The travel-time model remains a static estimate.

## References

- Docker Compose merging: https://docs.docker.com/compose/how-tos/multiple-compose-files/merge/
- Startup ordering: https://docs.docker.com/compose/how-tos/startup-order/
- Port publishing: https://docs.docker.com/engine/network/port-publishing/
- Psycopg binary distribution: https://www.psycopg.org/psycopg3/docs/basic/install.html
