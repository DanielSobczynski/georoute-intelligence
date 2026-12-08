# Data Dictionary — Implemented Spatial Schema

**Reference:** DE-03, DE-10, SA-09 | **Baseline:** Sprint 3 SQL scripts

This dictionary describes the schema implemented in `001_initial_schema.sql` and `002_complete_schema.sql` as discussed and reported created. SQL scripts are authoritative; no independent schema introspection has been performed. All objects are in `public`. All geometry columns use SRID 4326. PK = primary key, FK = foreign key, NN = NOT NULL; numeric distances are metres unless stated otherwise.

## dataset_snapshot

| Field | SQL type | Constraints / meaning |
|---|---|---|
| snapshot_id | UUID | PK; new UUID per successful load |
| label | TEXT | NN; human-readable dataset name |
| created_at | TIMESTAMPTZ | NN, defaults to now(); database creation time, not OSM acquisition time |
| status | TEXT | NN; loader writes `validated` or `validated_with_warnings` |
| coverage | GEOMETRY(MULTIPOLYGON,4326) | NN; nominal analytical extent |
| metadata | JSONB | NN; study area WKT, source names, grid resolution, CRS, snapping policy and QA report |

## road_node

| Field | SQL type | Constraints / meaning |
|---|---|---|
| snapshot_id | UUID | PK part, FK to dataset_snapshot |
| node_id | BIGINT | PK part; OSM-derived node identifier |
| geom | GEOMETRY(POINT,4326) | NN; vertex location |

## road_edge

| Field | SQL type | Constraints / meaning |
|---|---|---|
| snapshot_id | UUID | PK part; used in composite node FKs |
| u | BIGINT | PK part; source node |
| v | BIGINT | PK part; destination node |
| edge_key | INTEGER | PK part; parallel edge key |
| length_m | DOUBLE PRECISION | NN; finite, strictly positive, metres |
| speed_kph | DOUBLE PRECISION | NN; finite, strictly positive, km/h |
| travel_time_s | DOUBLE PRECISION | NN; finite, strictly positive, seconds |
| geom | GEOMETRY(LINESTRING,4326) | NN; edge geometry |

Composite FKs `(snapshot_id,u)` and `(snapshot_id,v)` reference `road_node(snapshot_id,node_id)`. Edge direction is u → v. `highway` and other original OSM tags remain in source/intermediate files rather than the implemented database schema.

## demand_point

| Field | SQL type | Constraints / meaning |
|---|---|---|
| snapshot_id | UUID | PK part; FK to dataset_snapshot |
| demand_id | BIGINT | PK part; sequential ID within the snapshot |
| grid_id | TEXT | NN; unique within snapshot; original GUS `CODE` |
| population | INTEGER | NN, non-negative; residents represented by the cell |
| source_year | INTEGER | NN; census year (2021) |
| node_id | BIGINT | Nullable composite FK; NULL = unmatched |
| snap_distance_m | DOUBLE PRECISION | NN, finite, non-negative; distance to nearest node, including unmatched records |
| geom | GEOMETRY(POINT,4326) | NN; original cell centroid |

## poi

| Field | SQL type | Constraints / meaning |
|---|---|---|
| snapshot_id | UUID | PK part; FK to dataset_snapshot |
| poi_id | TEXT | PK part; OSM type and identifier combined |
| osm_type | TEXT | NN; node, way or relation |
| osm_id | BIGINT | NN; original OSM object ID |
| name | TEXT | Nullable; OSM name |
| brand | TEXT | Nullable; OSM brand |
| tag_key | TEXT | NN; classification key |
| category | TEXT | NN; selected OSM tag value |
| node_id | BIGINT | Nullable composite FK to road_node |
| snap_distance_m | DOUBLE PRECISION | NN, finite, non-negative; nearest-node distance |
| geom | GEOMETRY(POINT,4326) | NN; original point or area representative point |

## competitor (view)

```sql
SELECT * FROM public.poi WHERE category = 'fitness_centre';
```

The view has the same columns as `poi` and contains no additional stored records. It exposes candidate competitors, not a deduplicated verified business register.

## Indexes and integrity

GiST indexes on snapshot coverage and all geometry columns. Composite primary keys enforce per-snapshot identity. Unique `(snapshot_id,grid_id)` for demand. B-tree indexes on edge destination, demand node, POI node and POI category (all prefixed by snapshot ID). The edge source is covered by the primary-key index. Composite references prevent cross-snapshot associations. NULL node IDs are intentionally allowed. Geometry type/SRID constraints are enforced by column definitions; geometry validity is checked by ETL where implemented, not universally enforced by SQL.

## File-only fields and layers

| Field / layer | Meaning |
|---|---|
| `snap_status` | `matched` / `unmatched` in snapped GeoPackages; derived in SQL from `node_id IS NOT NULL`, not stored separately |
| `population_grid.gpkg` | Reconstructed cell polygons, same IDs and counts as demand points; not imported |
| `study_area.gpkg` | Candidate study boundary; stored as WKT within snapshot metadata |
| `analytical_extent.gpkg` | Nominal buffered extent, stored as snapshot coverage |
| `road_network.graphml` | Graph with additional OSM attributes; source of graph import |
| `road_network.gpkg` | Nodes and directed edges for inspection |
| `competitors_snapped.gpkg` | Fitness subset for visual QC; SQL view replaces separate storage |

## Reconstruction contract for Sprint 4

Query nodes and edges for one snapshot. Restore node X/Y from point geometry and edge attributes `length`, `speed_kph`, `travel_time` from database fields. Use `(u,v,edge_key)` as the MultiDiGraph edge identity and retain geometries. Compare round-trip counts, IDs, costs, connectivity and representative route results with GraphML. This is a planned verification, not a completed test.

See the [updated DBML model](../system/data-model.dbml) and [PlantUML ERD](../system/diagrams/data-model.puml).
