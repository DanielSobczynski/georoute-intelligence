# ETL Pipeline — Implementation and Runbook

**Reference:** DE-01–DE-10 | **Execution:** Offline processing after source acquisition

## 1. Environment

Windows / PowerShell, VS Code, Python virtual environment, Docker Compose, PostgreSQL/PostGIS, DBeaver and QGIS. Python libraries: OSMnx (PBF support), NetworkX, osmium, GeoPandas, Shapely, pyogrio, pandas, NumPy, SciPy, openpyxl, xlrd, psycopg and python-dotenv. The originally proposed Python version was 3.12; an execution traceback showed Python 3.15. Record the actual runtime and installed dependency versions rather than assuming the initial design versions.

From the repository root, with the working virtual environment already created:

```powershell
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install -r requirements.txt
python -m pip freeze > requirements-lock.txt
docker compose up -d
docker compose ps
```

If PowerShell blocks activation, use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` in the same terminal. Verify `.env` and `.env.example` contain the expected variable names (`POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`), not committed secrets. Confirm the actual Docker image and lock file before claiming a reproducible installation.

## 2. Inputs and outputs

```
data/
  raw/
    krakow_boundary.gpkg
    malopolskie-latest.osm.pbf
    population/Grid_125_1.xlsx
    population/Grid_125_2.xlsx
  processed/
    study_area.gpkg
    analytical_extent.gpkg
    road_network.graphml
    road_network.gpkg
    population_grid.gpkg
    demand_points.gpkg
    poi.gpkg
    competitors.gpkg
    demand_points_snapped.gpkg
    poi_snapped.gpkg
    competitors_snapped.gpkg
  reports/
    data_quality_report.json
```

File names follow the implemented scripts; use actual paths if local names differ. `data/raw` is treated as read-only. Intermediate files can be regenerated; do not mix outputs from different source revisions.

## 3. Execution sequence

| Order | Script under `backend/etl/` | Transformation / output |
|---|---|---|
| 1 | `01_prepare_study_area.py` | Validate input CRS, repair/dissolve boundary, buffer by 10 km in EPSG:2180; export both areas in EPSG:4326 |
| 2 | `02_download_road_network.py` | Local PBF → directed drive graph, truncate to extent, simplify, estimate speeds and time, export GraphML and directed GeoPackage |
| 3 | `03_prepare_population.py` | Read two Excel tables, parse grid codes, bounding-box and exact centroid selection, validate totals, reconstruct grid polygons and points |
| 4 | `04_download_poi.py` | pyosmium handler for tagged nodes and areas, classify, representative points, spatial filter, remove duplicate OSM IDs, export POI and fitness subset |
| 5 | `05_network_association.py` | Project to EPSG:2180, build SciPy cKDTree, match nearest node within 250 m, retain original geometry and unmatched records |
| 6 | `06_validate_data.py` | Integrity, graph components, population preservation, coverage and sensitivity metrics; write JSON quality report |
| 7 | `07_load_to_postgis.py` | Check report, create snapshot and load all tables within one transaction; verify counts and population before commit |

Run sequentially, stopping after any failed command. Scripts are named for their original responsibilities; scripts 02 and 04 no longer call Overpass.

```powershell
python -u backend/etl/01_prepare_study_area.py
python -u backend/etl/02_download_road_network.py
python -u backend/etl/03_prepare_population.py
python -u backend/etl/04_download_poi.py
python -u backend/etl/05_network_association.py
python -u backend/etl/06_validate_data.py
```

## 4. Transformation rules

### Road network

Use a directed NetworkX MultiDiGraph with parallel edges. Build from the regional PBF with OSMnx, then truncate and simplify. Retain all components; direction is derived from available OSM tags. `length` (m), `speed_kph` (km/h) and `travel_time` (s) map to `length_m`, `speed_kph` and `travel_time_s` in PostGIS. Travel time is estimated from length and speed; OSMnx imputes missing speeds. A project-specific speed table is not yet implemented. Full turn restrictions, congestion, off-network access and real travel times are not modelled.

### Population

Parse `CODE` using `^CRS3035RES125mN(?P<northing>\d+)E(?P<easting>\d+)$`. Validate the 125 m coordinate alignment, filter centroid coordinates in the analytical bounding box, then test exact intersection with the extent. Merge selected rows, reject duplicate grid IDs and invalid population counts. Create complete cell squares and centroid points (no clipping or proportional allocation). Assign sequential demand IDs after sorting by grid ID; `grid_id` preserves the source key. The 2021 population count is a demand proxy, not a forecast of customers.

### POI

Extract tagged point and area features using pyosmium. Convert valid area geometry to a representative point in EPSG:2180; filter by the representative point's location. Keep `osm_type`, `osm_id`, name, brand, selected key and category. Unique `poi_id` is `<osm_type>_<osm_id>`. Distinct OSM identifiers may describe the same real-world facility. The current implementation does not fully deduplicate them or extract line-only features.

### Network association

Use Euclidean nearest-node distance in EPSG:2180. Keep the original point and store `node_id` only for matches within 250 m. Preserve the nearest distance for unmatched records, too. Distances are rounded to two decimals after the match decision. Off-network distances are not added to network travel costs. Node matching is not a guarantee of graph reachability.

## 5. Quality gate

All integrity checks must pass. Report generation returns a nonzero exit code for failed integrity checks; coverage targets are warnings. Review [the observed QA report](data-quality-report.md) before import. Current loader uses an `ACCEPT_COVERAGE_WARNING` flag; for future runs do not automatically accept every warning. Restrict approval to reviewed exceptions and bind the report to exact source/output hashes. The present report-to-data check covers basic counts and population, not all content.

## 6. Database creation and load

Apply `database/schema/001_initial_schema.sql` then `002_complete_schema.sql` once per database (or when recreating the schema). DBeaver: connect to `georoute`, open script, execute entire script using Alt+X. Alternatively use PowerShell:

```powershell
Get-Content .\database\schema\001_initial_schema.sql -Raw | docker compose exec -T db psql -U georoute -d georoute -v ON_ERROR_STOP=1
Get-Content .\database\schema\002_complete_schema.sql -Raw | docker compose exec -T db psql -U georoute -d georoute -v ON_ERROR_STOP=1
python -u backend/etl/07_load_to_postgis.py
```

Use the actual database/user if different. The loader inserts snapshot → nodes → edges → demand → POI using parameterised Psycopg SQL and WKB geometries. Verify record counts and population inside the transaction. An exception rolls back the transaction. Each successful execution creates a new UUID snapshot; rerunning is not idempotent and does not replace previous data. Keep one selected snapshot fixed during a routing session.

## 7. Post-load verification

Run `database/queries/dataset_statistics.sql` in DBeaver, or the following query (one row per snapshot):

```sql
SELECT s.snapshot_id, s.status,
       (SELECT count(*) FROM public.road_node n WHERE n.snapshot_id=s.snapshot_id) AS nodes,
       (SELECT count(*) FROM public.road_edge e WHERE e.snapshot_id=s.snapshot_id) AS edges,
       (SELECT count(*) FROM public.demand_point d WHERE d.snapshot_id=s.snapshot_id) AS demand,
       (SELECT sum(population) FROM public.demand_point d WHERE d.snapshot_id=s.snapshot_id) AS population,
       (SELECT count(*) FROM public.poi p WHERE p.snapshot_id=s.snapshot_id) AS poi,
       (SELECT count(*) FROM public.competitor c WHERE c.snapshot_id=s.snapshot_id) AS competitors
FROM public.dataset_snapshot s
ORDER BY s.created_at DESC;
```

Expected for the reported run: 21,467 nodes; 47,886 edges; 33,657 demand points; 1,162,391 people; 11,073 POI; 131 competitor-view rows. Verify matched counts and spatial layers in QGIS; filter by snapshot ID. The project owner reported completion of the import/verification step, but the actual SQL result and snapshot UUID were not shared.

## 8. Failure recovery

- Overpass failures: resolved by switching to local PBF. No runtime dependency on public Overpass instances.
- SQL errors inside a transaction: execute `ROLLBACK;` in the same session, correct the failing statement, then rerun the complete schema script.
- Failed validation/import: inspect the first exception; correct the underlying data or code; regenerate downstream outputs and the report before retrying.
- Keep source metadata and exact dependency versions for future clean-environment reproduction. No clean-machine rerun or performance benchmark has yet been documented.
