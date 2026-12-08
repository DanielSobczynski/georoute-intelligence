from pathlib import Path
from uuid import uuid4
import json
import os

import geopandas as gpd
import osmnx as ox
import pandas as pd
import psycopg

from dotenv import load_dotenv
from psycopg.types.json import Jsonb


ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data/processed"
REPORTS = ROOT / "data/reports"

load_dotenv(ROOT / ".env")

# Explicit acceptance of the demand coverage warning
ACCEPT_COVERAGE_WARNING = True

# Load data quality report
with open(
    REPORTS / "data_quality_report.json",
    encoding="utf-8"
) as file:
    report = json.load(file)

if not report["integrity_checks_passed"]:
    raise ValueError("Data integrity checks failed")

if (
    not report["coverage_targets_met"]
    and not ACCEPT_COVERAGE_WARNING
):
    raise ValueError("Coverage targets not met")

# Load road graph
print("Loading road network...", flush=True)

G = ox.io.load_graphml(
    DATA / "road_network.graphml"
)

nodes, edges = ox.convert.graph_to_gdfs(G)

nodes = nodes.to_crs(4326).reset_index()
edges = edges.to_crs(4326).reset_index()

# Load spatial datasets
demand = gpd.read_file(
    DATA / "demand_points_snapped.gpkg"
).to_crs(4326)

poi = gpd.read_file(
    DATA / "poi_snapped.gpkg"
).to_crs(4326)

extent = gpd.read_file(
    DATA / "analytical_extent.gpkg"
).to_crs(4326)

study_area = gpd.read_file(
    DATA / "study_area.gpkg"
).to_crs(4326)

# Basic consistency check against quality report
if (
    len(nodes) != report["network"]["nodes"]
    or len(edges) != report["network"]["edges"]
    or int(demand.population.sum())
        != report["coverage"]["total_population"]
):
    raise ValueError("Quality report does not match data")

# Create dataset snapshot
snapshot_id = uuid4()

metadata = {
    "study_area": "Krakow",
    "study_area_wkt":
        study_area.geometry.union_all().wkt,
    "analytical_buffer_m": 10000,
    "network_type": "drive",
    "population_source": "GUS NSP 2021",
    "population_grid_m": 125,
    "osm_source": "Geofabrik / OpenStreetMap",
    "storage_crs": "EPSG:4326",
    "analytical_crs": "EPSG:2180",
    "snapping_method": "nearest_node",
    "snapping_tolerance_m": 250,
    "quality_report": report,
    "coverage_warning_accepted":
        ACCEPT_COVERAGE_WARNING
}

coverage = extent.geometry.union_all()

status = (
    "validated"
    if report["coverage_targets_met"]
    else "validated_with_warnings"
)


def nullable_int(value):
    return None if pd.isna(value) else int(value)


def nullable_text(value):
    return None if pd.isna(value) else str(value)


# Open database connection
with psycopg.connect(
    host=os.environ["POSTGRES_HOST"],
    port=os.environ["POSTGRES_PORT"],
    dbname=os.environ["POSTGRES_DB"],
    user=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"]
) as conn:

    with conn.cursor() as cur:

        # 1. Dataset snapshot
        print("Creating dataset snapshot...")

        cur.execute(
            """
            INSERT INTO public.dataset_snapshot (
                snapshot_id, label, status,
                coverage, metadata
            )
            VALUES (
                %s, %s, %s,
                ST_Multi(ST_GeomFromWKB(%s, 4326)),
                %s
            )
            """,
            (
                snapshot_id,
                "Krakow driving network and demand",
                status,
                coverage.wkb,
                Jsonb(metadata)
            )
        )

        # 2. Road nodes
        print(f"Importing {len(nodes):,} nodes...")

        cur.executemany(
            """
            INSERT INTO public.road_node (
                snapshot_id, node_id, geom
            )
            VALUES (
                %s, %s,
                ST_GeomFromWKB(%s, 4326)
            )
            """,
            (
                (
                    snapshot_id,
                    int(row.osmid),
                    row.geometry.wkb
                )
                for row in nodes.itertuples()
            )
        )

        # 3. Road edges
        print(f"Importing {len(edges):,} edges...")

        cur.executemany(
            """
            INSERT INTO public.road_edge (
                snapshot_id, u, v, edge_key,
                length_m, speed_kph,
                travel_time_s, geom
            )
            VALUES (
                %s, %s, %s, %s,
                %s, %s, %s,
                ST_GeomFromWKB(%s, 4326)
            )
            """,
            (
                (
                    snapshot_id,
                    int(row.u),
                    int(row.v),
                    int(row.key),
                    float(row.length),
                    float(row.speed_kph),
                    float(row.travel_time),
                    row.geometry.wkb
                )
                for row in edges.itertuples()
            )
        )

        # 4. Demand points
        print(
            f"Importing {len(demand):,} "
            "demand points..."
        )

        cur.executemany(
            """
            INSERT INTO public.demand_point (
                snapshot_id, demand_id, grid_id,
                population, source_year, node_id,
                snap_distance_m, geom
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s,
                ST_GeomFromWKB(%s, 4326)
            )
            """,
            (
                (
                    snapshot_id,
                    int(row.demand_id),
                    str(row.grid_id),
                    int(row.population),
                    int(row.source_year),
                    nullable_int(row.node_id),
                    float(row.snap_distance_m),
                    row.geometry.wkb
                )
                for row in demand.itertuples()
            )
        )

        # 5. Points of interest
        print(f"Importing {len(poi):,} POI...")

        cur.executemany(
            """
            INSERT INTO public.poi (
                snapshot_id, poi_id, osm_type,
                osm_id, name, brand, tag_key,
                category, node_id,
                snap_distance_m, geom
            )
            VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s,
                ST_GeomFromWKB(%s, 4326)
            )
            """,
            (
                (
                    snapshot_id,
                    str(row.poi_id),
                    str(row.osm_type),
                    int(row.osm_id),
                    nullable_text(row.name),
                    nullable_text(row.brand),
                    str(row.tag_key),
                    str(row.category),
                    nullable_int(row.node_id),
                    float(row.snap_distance_m),
                    row.geometry.wkb
                )
                for row in poi.itertuples()
            )
        )

        # Verify record counts before committing
        cur.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM public.road_node
                    WHERE snapshot_id = %s),
                (SELECT COUNT(*) FROM public.road_edge
                    WHERE snapshot_id = %s),
                (SELECT COUNT(*) FROM public.demand_point
                    WHERE snapshot_id = %s),
                (SELECT COUNT(*) FROM public.poi
                    WHERE snapshot_id = %s),
                (SELECT SUM(population)
                    FROM public.demand_point
                    WHERE snapshot_id = %s)
            """,
            (snapshot_id,) * 5
        )

        actual = cur.fetchone()

        expected = (
            len(nodes),
            len(edges),
            len(demand),
            len(poi),
            int(demand.population.sum())
        )

        if actual != expected:
            raise ValueError("Imported data do not match source")

# Transaction committed successfully
print("\n" + "=" * 50)
print("PostGIS data loading completed successfully")
print("=" * 50)

print(f"Snapshot ID: {snapshot_id}")
print(f"Status: {status}")
print(f"Road nodes: {len(nodes):,}")
print(f"Road edges: {len(edges):,}")
print(f"Demand points: {len(demand):,}")
print(f"POI: {len(poi):,}")
print(f"Population: {demand.population.sum():,}")
