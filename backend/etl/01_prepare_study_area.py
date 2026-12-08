from pathlib import Path

import geopandas as gpd


ROOT = Path(__file__).resolve().parents[2]

INPUT = ROOT / "data/raw/krakow_boundary.gpkg"
OUTPUT = ROOT / "data/processed"

BUFFER_M = 10_000

OUTPUT.mkdir(parents=True, exist_ok=True)

# Read administrative boundary
boundary = gpd.read_file(INPUT)

if boundary.crs is None:
    raise ValueError("Missing coordinate reference system")

boundary = boundary.to_crs(2180)

# Dissolve administrative geometries
geometry = boundary.geometry.make_valid().union_all()

study_area = gpd.GeoDataFrame(
    {"name": ["Krakow"]},
    geometry=[geometry],
    crs=2180
)

# Create analytical extent
analytical_extent = gpd.GeoDataFrame(
    {"buffer_m": [BUFFER_M]},
    geometry=study_area.geometry.buffer(BUFFER_M),
    crs=2180
)

# Export to WGS84
study_area.to_crs(4326).to_file(
    OUTPUT / "study_area.gpkg",
    driver="GPKG"
)

analytical_extent.to_crs(4326).to_file(
    OUTPUT / "analytical_extent.gpkg",
    driver="GPKG"
)

print("Study area prepared successfully")

print(
    f"Study area: "
    f"{study_area.area.sum() / 1e6:.2f} km2"
)

print(
    f"Analytical extent: "
    f"{analytical_extent.area.sum() / 1e6:.2f} km2"
)
