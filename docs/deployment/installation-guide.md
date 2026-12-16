# Installation and recovery guide

## Supported deployment

Local single-user GeoRoute Intelligence, PostgreSQL 17/PostGIS and one Python 3.12 Linux Uvicorn process. The application serves its WebGIS at `/app/` and REST API at `/api/v1/` on `127.0.0.1:8000`. Leaflet and basemap tiles require internet access; the analytical engine itself uses a locally loaded immutable-in-practice dataset. Windows Docker Desktop is the development target. Other hosts and CPU architectures require separate verification.

## Existing installation

1. Keep the original `docker-compose.yml`, database image version, Compose project name and volume mapping. Preserve the original `.env` locally. Use `.env.example` only as a template, never a secret store in Git.
2. Start the existing database; make and verify a custom-format `pg_dump` before changing the deployment. Set up `georoute_app` with the TD-08 role script and a distinct random password if it does not yet exist. Use the role verification script, not a claim of full cluster-level hardening.
3. Set `GEOROUTE_APP_PASSWORD`, `GEOROUTE_SNAPSHOT_ID` (the validated snapshot UUID or blank for latest eligible snapshot) and the existing database settings. Stop any host Uvicorn on port 8000.
4. From the repository root validate `docker compose -f docker-compose.yml -f compose.app.yml config --quiet`, then `docker compose -f docker-compose.yml -f compose.app.yml up -d --build --no-deps app` when DB is already running. Inspect `ps` and `logs app` until healthy. See `container-deployment.md` and `TD-06-08-README.md` for detailed backup, role and configuration commands.
5. Open `http://127.0.0.1:8000/app/` and `/api/v1/health`. Run the runtime privilege/dependency checks and live contract tests from the host dev environment.

For subsequent launches use both Compose files with `up -d`; rebuild only the app with `up -d --build --no-deps app`. Use `stop app` to stop the service without stopping PostGIS. A change to the selected snapshot requires recreation of the app container to load new environment variables, not just a restart.

## New installation on another machine

Clone/copy the repository and obtain the required data through a permitted transfer. The app image contains code and static assets, not the snapshot. A new empty database is not a ready application. The original source data, ETL pipeline and schema documented in Sprint 3 can be used to build a new validated dataset; alternatively restore a trusted logical dump into an empty compatible database. Keep extension versions compatible, and create the application role/privileges separately. If restoring a dump without owner/ACL information, ownership must be established by the restoring administrator. Do not reuse the original machine's passwords. Set the snapshot UUID to the restored dataset or the newly imported validated dataset; historical numerical regressions are specific to the original snapshot.

The TD-09 harness is an executable recovery example for PostgreSQL 17. It creates a separate project and temporary database, deliberately discards them after checking, and must not be used as a permanent installation. To perform a lasting recovery, use a separately provisioned database and the documented restore and role steps; verify before directing any running app to it. Do not restore into the live database. `pg_dump` does not include global cluster roles; full cluster disaster recovery is outside the MVP.

## Troubleshooting

| Symptom | Check |
|---|---|
| Port conflict | Stop host Uvicorn; do not expose the app publicly as a workaround. |
| App cannot reach DB | Existing Compose network, service `db`, credentials and readiness. Inside Docker use `db:5432`. |
| Snapshot not found | Restore/import a validated snapshot and verify `GEOROUTE_SNAPSHOT_ID`. |
| Role verification fails | Review effective privileges and schema grants with the database administrator. |
| Image build fails | Check compatible Linux wheels and actual resolved dependency versions. |
| UI works but basemap is unavailable | External Leaflet/OSM connectivity; the data layer and API are separate. |
| Restore mismatch | Keep the failed report, verify backup snapshot identity and exact image versions. Do not change expected counts to hide a regression. |

## Security and licensing boundary

Loopback-only deployment; no public authentication, TLS termination, rate limits, production observability, secret manager or confirmed reuse rights for every dataset. Do not publish the DB port, dumps, secrets or unrestricted assessment endpoints. The existing base Compose file must be reviewed independently for its port binding and privileges. See `security-review.md` for the audit scope and public deployment requirements.
