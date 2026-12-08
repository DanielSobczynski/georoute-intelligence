from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import osmnx as ox

from scipy.spatial import cKDTree


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed"

ANALYTICAL_CRS = 2180
OUTPUT_CRS = 4326
MAX_SNAP_DISTANCE = 250


# Load road network
print("Loading road network...", flush=True)

G = ox.io.load_graphml(
    DATA / "road_network.graphml"
)

if G.number_of_nodes() == 0:
    raise ValueError("Road network is empty")

if not G.is_directed():
    raise ValueError("Road network must be directed")

# Extract road network nodes
nodes = ox.convert.graph_to_gdfs(
    G,
    nodes=True,
    edges=False
)

# Project nodes to a metric CRS
nodes = nodes.to_crs(ANALYTICAL_CRS)
nodes = nodes.sort_index()

# Preserve original OSM node identifiers
node_ids = nodes.index.to_numpy(dtype=np.int64)

# Build coordinate array
node_coordinates = np.column_stack([
    nodes.geometry.x,
    nodes.geometry.y
])

# Build spatial index
print("Building KD-tree...", flush=True)

tree = cKDTree(node_coordinates)

print(f"Indexed nodes: {len(nodes):,}")


def associate_with_network(points, dataset_name):

    print(f"\nProcessing {dataset_name}...")

    if points.empty:
        raise ValueError(f"{dataset_name} is empty")

    points = points.to_crs(ANALYTICAL_CRS).copy()

    if (
        points.geometry.isna().any()
        or points.geometry.is_empty.any()
        or not points.geom_type.eq("Point").all()
    ):
        raise ValueError("Invalid point geometries")

    # Extract point coordinates
    coordinates = np.column_stack([
        points.geometry.x,
        points.geometry.y
    ])

    # Find nearest road network nodes
    distances, indices = tree.query(
        coordinates,
        k=1
    )

    # Apply maximum snapping distance
    matched = distances <= MAX_SNAP_DISTANCE

    # Store nullable node identifiers
    points["node_id"] = pd.Series(
        node_ids[indices],
        index=points.index,
        dtype="Int64"
    ).where(matched)

    # Preserve nearest-node distances
    points["snap_distance_m"] = distances.round(2)

    points["snap_status"] = np.where(
        matched,
        "matched",
        "unmatched"
    )

    # Calculate association statistics
    total = len(points)
    matched_count = int(matched.sum())
    unmatched_count = total - matched_count

    print(f"Total points: {total:,}")
    print(f"Matched: {matched_count:,}")
    print(f"Unmatched: {unmatched_count:,}")

    print(
        f"Match rate: "
        f"{matched_count / total * 100:.2f}%"
    )

    print(
        f"Mean distance: "
        f"{distances.mean():.2f} m"
    )

    print(
        f"Median distance: "
        f"{np.median(distances):.2f} m"
    )

    print(
        f"P95 distance: "
        f"{np.percentile(distances, 95):.2f} m"
    )

    print(
        f"Maximum distance: "
        f"{distances.max():.2f} m"
    )

    return points.to_crs(OUTPUT_CRS)


# Load demand points
demand = gpd.read_file(
    DATA / "demand_points.gpkg"
)

# Load points of interest
poi = gpd.read_file(
    DATA / "poi.gpkg"
)

# Associate datasets with the network
demand = associate_with_network(
    demand,
    "Demand points"
)

poi = associate_with_network(
    poi,
    "Points of interest"
)

# Extract fitness competitors
competitors = poi.loc[
    poi["category"] == "fitness_centre"
].copy()

# Population coverage statistics
total_population = demand["population"].sum()

matched_population = demand.loc[
    demand["snap_status"] == "matched",
    "population"
].sum()

unmatched_population = (
    total_population - matched_population
)

# Export associated datasets
demand.to_file(
    DATA / "demand_points_snapped.gpkg",
    driver="GPKG",
    index=False
)

poi.to_file(
    DATA / "poi_snapped.gpkg",
    driver="GPKG",
    index=False
)

competitors.to_file(
    DATA / "competitors_snapped.gpkg",
    driver="GPKG",
    index=False
)

# Final summary
print("\n" + "=" * 50)
print("Network association completed successfully")
print("=" * 50)

print(f"Snapping tolerance: {MAX_SNAP_DISTANCE} m")
print(f"Total population: {total_population:,}")
print(f"Matched population: {matched_population:,}")
print(f"Unmatched population: {unmatched_population:,}")

print(
    f"Population coverage: "
    f"{matched_population / total_population * 100:.2f}%"
)

print(f"Fitness competitors: {len(competitors):,}")

print(
    f"Matched competitors: "
    f"{competitors['node_id'].notna().sum():,}"
)

print("\nPOI match rate by category:")

category_stats = (
    poi.assign(matched=poi["node_id"].notna())
    .groupby("category")["matched"]
    .agg(["count", "sum", "mean"])
)

category_stats["mean"] *= 100

category_stats.columns = [
    "total",
    "matched",
    "coverage_pct"
]

print(category_stats.round(2).to_string())
