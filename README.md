# GeoRoute Intelligence

**Network-based geospatial decision support for business location assessment**

GeoRoute Intelligence is an independent, scenario-based engineering project that compares candidate service locations in Kraków using directed road-network accessibility, population-based potential demand and configurable multi-criteria scoring. The case study uses a hypothetical fitness operator, not a commissioned client. It also provides point-to-point route planning.

![Location assessment workspace — captured during frontend development](docs/portfolio/screenshots/assessment.webp)

*Actual development screenshot, showing user-adjusted candidate coordinates. The results are not the fixed regression example below. Basemap © OpenStreetMap contributors.*

## Features

- Compare 2–5 candidate locations with inbound or outbound driving accessibility (1–30 minutes).
- Snap coordinates to a directed road graph; compute shortest-distance and fastest-time routes.
- Visualise approximate isochrones, accessible population, population-weighted mean travel time and reachable fitness POI.
- Rank alternatives using configurable weighted min-max scoring; inspect the raw indicators and data-quality warnings.
- Export routes and assessment results as CSV or GeoJSON; consume the same functionality through a documented REST API.
- Initialise one versioned network snapshot in memory at application startup; run the application locally with Docker Compose.

## Architecture

![Implemented architecture](docs/portfolio/diagrams/architecture.svg)

The same-origin WebGIS uses HTML, CSS, JavaScript ES modules and Leaflet. FastAPI exposes Pydantic contracts; application services coordinate NetworkX routing, Shapely geometry construction and market analytics. PostgreSQL/PostGIS stores versioned data prepared by an offline Python/OSMnx/GeoPandas ETL pipeline. PyProj and SciPy support metric transformations and KD-tree snapping. The deployment design uses a single non-root Linux app process and a dedicated read-only database role. See [final architecture review](docs/release/architecture-review.md).

## Dataset and demonstrated results

Snapshot `94852227-18a3-4a53-a532-125ce034d984` (`validated_with_warnings`): 21,467 nodes, 47,886 directed edges, 33,657 census demand points (125 m GUS NSP 2021 grid), 11,073 POI including 131 fitness records. 96.16% of represented population and 98.47% of fitness records are associated with the network. The study is Kraków with a 10 km analytical buffer; estimates are not restricted to the municipal population.

**Fixed regression example** — driving, inbound, 900 s, weights population/time/competition = 60/40/0:

| Rank | Candidate | Accessible residents | Mean time (min) | Fitness POI | Score |
|---:|---|---:|---:|---:|---:|
| 1 | Southern Krakow | 893,806 | 9.16 | 122 | 75.20 |
| 2 | Nowa Huta | 825,838 | 8.97 | 117 | 54.41 |
| 3 | Western Krakow | 804,354 | 9.28 | 115 | 0.00 |

With equal weights, Nowa Huta ranks first (65.15). Scores are relative to the selected alternatives, not probabilities or estimates of profitability. See [case study](docs/portfolio/case-study.md).

## Verification evidence

| Measurement | Observed result |
|---|---:|
| 40 engine route attempts, median / P95 / max | 22.060 / 45.636 / 100.910 ms |
| Five-candidate engine assessment, first / repeated batch | 11.431 / 9.162 s |
| Live fastest-route HTTP request | 31.382 ms |
| Three-candidate HTTP assessment, first / repeated request | 7.923 / 5.677 s |
| Live HTTP regression checks | 12/12 passed |

These are local development measurements, not public-service SLAs, Docker benchmarks or empirical travel-time accuracy. Detailed Sprint 7 reports must be reviewed before claiming final reproducibility, five-candidate HTTP performance or security acceptance. See [acceptance review](docs/release/acceptance-review.md) and [evidence register](docs/release/evidence-register.md).

## Run locally

Prerequisites: Docker with Compose, an existing validated PostgreSQL 17/PostGIS snapshot (or source data and ETL to build one), and local `.env` configuration. Internet access is needed for the Leaflet CDN and basemap. No data dump or password is included in this repository package. A fresh clone with an empty database is not sufficient.

1. Follow the [installation and recovery guide](docs/deployment/installation-guide.md) to prepare/import or restore the dataset, grant `georoute_app` read access, and set a separate password and snapshot UUID. Keep existing database project/volume settings if upgrading.
2. From the repository root, validate and start the merged Compose configuration:

```sh
docker compose -f docker-compose.yml -f compose.app.yml config --quiet
docker compose -f docker-compose.yml -f compose.app.yml up -d --build
docker compose -f docker-compose.yml -f compose.app.yml ps
```

3. Open http://127.0.0.1:8000/app/ when the app is healthy. Use http://127.0.0.1:8000/docs for Swagger UI. Do not expose the database or app to the public internet. Never use `down -v` on the existing data project.

For host-side development use the existing virtual environment, requirements and a running PostGIS service: `python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`. Stop the container app first to avoid a port collision. See [backend guide](docs/backend/README.md).

## REST API

| Method | Path |
|---|---|
| GET | `/api/v1/health` |
| GET | `/api/v1/datasets` |
| POST | `/api/v1/routes` |
| POST | `/api/v1/assessments` |

The generated `/openapi.json` is the authoritative runtime contract; the [design baseline](docs/system/api/openapi.yaml) and [alignment notes](docs/system/api/openapi-alignment.md) preserve design history. The project release tag and API/methodology version (`0.1.0` in the current implementation) are independent.

## Testing

With development dependencies installed and a compatible database available:

```sh
python -m pytest backend/tests deployment/tests -q
node --experimental-default-type=module --test frontend/tests/*.test.mjs
```

Run the following separately against the running application (Playwright Chromium installation required for browser tests):

```sh
python -m backend.examples.api_contract_demo
python -m backend.examples.api_performance_demo
python -m backend.examples.webgis_e2e
```

See the [release checklist](docs/release/release-checklist.md) for all remaining acceptance evidence and recovery tests.

## Documentation

| Area | Entry point |
|---|---|
| Business analysis | [Business process models](docs/business/processes/README.md) |
| System analysis | [System design](docs/system/README.md) |
| Data engineering | [Data documentation](docs/data/README.md) |
| Routing | [Routing engine](docs/routing/README.md) |
| REST API | [Backend](docs/backend/README.md) |
| WebGIS | [Frontend](docs/frontend/README.md) |
| Deployment | [Installation guide](docs/deployment/installation-guide.md) |
| Final review | [Release evidence](docs/release/README.md) |
| Portfolio | [Case study and demo](docs/portfolio/README.md) |

## Limitations and reuse

Static estimated speeds exclude live traffic, junction delays and full turn restrictions. Nearest-node snapping omits off-network travel costs. Coverage is finite and the census is historical. Isochrones are approximate geometry, not the basis for population aggregation. Competitor counts are mapped POI, not validated market shares; records can be incomplete or duplicate real venues. No public authentication, rate limiting, TLS or persistent assessment history is implemented. Independent observed travel-time validation remains unverified in the evidence supplied for this review.

Map attribution: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Data-source provenance and reuse conditions must be reviewed separately from the code licence. Do not publish database dumps, raw sources or derivative data until the applicable rights and obligations are established. See [data sources](docs/data/data-sources.md) and [release checklist](docs/release/release-checklist.md).
