from pathlib import Path

import geopandas as gpd
import osmnx as ox


ROOT = Path(__file__).resolve().parents[2]

SOURCE = ROOT / "data/raw/malopolskie-latest.osm.pbf"
OUTPUT = ROOT / "data/processed"

ox.settings.log_console = True

# Validate source file
if not SOURCE.exists():
    raise FileNotFoundError(SOURCE)

# Read analytical extent
extent = gpd.read_file(
    OUTPUT / "analytical_extent.gpkg"
).to_crs(4326)

polygon = extent.geometry.union_all()

# Build road network from local OSM data
print("Building graph from local PBF file...")

G = ox.graph.graph_from_pbf(
    SOURCE,
    network_type="drive",
    simplify=False,
    retain_all=True
)

print(f"Regional nodes: {G.number_of_nodes():,}")
print(f"Regional edges: {G.number_of_edges():,}")

# Restrict graph to the analytical extent
print("Truncating graph to analytical extent...")

G = ox.truncate.truncate_graph_polygon(
    G,
    polygon,
    truncate_by_edge=True
)

# Simplify graph topology
print("Simplifying graph topology...")

G = ox.simplification.simplify_graph(G)

# Estimate road speeds
G = ox.routing.add_edge_speeds(G)

# Calculate travel times
G = ox.routing.add_edge_travel_times(G)

# Save routing graph
ox.io.save_graphml(
    G,
    filepath=OUTPUT / "road_network.graphml"
)

# Export spatial layers
ox.io.save_graph_geopackage(
    G,
    filepath=OUTPUT / "road_network.gpkg",
    directed=True
)

print("Road network prepared successfully")
print(f"Nodes: {G.number_of_nodes():,}")
print(f"Edges: {G.number_of_edges():,}")
print(f"Directed: {G.is_directed()}")
print(f"Multigraph: {G.is_multigraph()}")
