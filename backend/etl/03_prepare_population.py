from pathlib import Path

import geopandas as gpd
import pandas as pd
import numpy as np
from shapely.geometry import box


ROOT = Path(__file__).resolve().parents[2]

SOURCE = ROOT / "data/raw/population"
OUTPUT = ROOT / "data/processed"

GRID_SIZE = 125
GRID_CRS = 3035
OUTPUT_CRS = 4326
SOURCE_YEAR = 2021

# Read analytical extent
extent = gpd.read_file(
    OUTPUT / "analytical_extent.gpkg"
).to_crs(GRID_CRS)

extent_geometry = extent.geometry.union_all()

minx, miny, maxx, maxy = extent.total_bounds

# Read study area for additional statistics
study_area = gpd.read_file(
    OUTPUT / "study_area.gpkg"
).to_crs(GRID_CRS)

study_geometry = study_area.geometry.union_all()

# Find source Excel files
files = sorted(
    path for path in SOURCE.rglob("*")
    if path.suffix.lower() in [".xls", ".xlsx"]
    and not path.name.startswith("~$")
)

if len(files) != 2:
    raise ValueError(
        f"Expected 2 Excel files, found {len(files)}"
    )

selected_tables = []
total_records = 0

# Process source files separately
for file in files:

    print(f"Reading {file.name}...", flush=True)

    engine = (
        "xlrd"
        if file.suffix.lower() == ".xls"
        else "openpyxl"
    )

    df = pd.read_excel(
        file,
        engine=engine,
        usecols=["CODE", "TOT"],
        dtype={"CODE": "string"}
    )

    total_records += len(df)

    print(f"Source records: {len(df):,}")

    # Decode grid cell identifiers
    coordinates = df["CODE"].str.strip().str.extract(
        r"^CRS3035RES125mN(?P<northing>\d+)E(?P<easting>\d+)$"
    )

    if coordinates.isna().any().any():
        raise ValueError(
            f"Invalid grid identifiers in {file.name}"
        )

    df["x"] = coordinates["easting"].astype("int64")
    df["y"] = coordinates["northing"].astype("int64")

    # Validate grid alignment
    if (
        (df["x"] % GRID_SIZE != 0)
        | (df["y"] % GRID_SIZE != 0)
    ).any():
        raise ValueError("Invalid grid alignment")

    # Calculate cell centroids
    df["cx"] = df["x"] + GRID_SIZE / 2
    df["cy"] = df["y"] + GRID_SIZE / 2

    # Bounding box prefilter
    mask = (
        df["cx"].between(minx, maxx)
        & df["cy"].between(miny, maxy)
    )

    selected = df.loc[mask].copy()

    print(f"Bounding box records: {len(selected):,}")

    selected_tables.append(selected)

# Merge spatially filtered records
df = pd.concat(
    selected_tables,
    ignore_index=True
)

# Create demand point geometries
demand = gpd.GeoDataFrame(
    df,
    geometry=gpd.points_from_xy(
        df["cx"],
        df["cy"]
    ),
    crs=GRID_CRS
)

# Exact spatial filtering
demand = demand.loc[
    demand.geometry.intersects(extent_geometry)
].copy()

if demand.empty:
    raise ValueError("No population data in analytical extent")

# Standardise source identifiers
demand["grid_id"] = demand["CODE"].str.strip()

# Validate unique grid identifiers
if demand["grid_id"].duplicated().any():
    raise ValueError("Duplicate grid identifiers detected")

# Validate population values
demand["population"] = pd.to_numeric(
    demand["TOT"],
    errors="coerce"
)

population = demand["population"]

if (
    population.isna().any()
    or not np.isfinite(population).all()
    or (population < 0).any()
    or (population % 1 != 0).any()
):
    raise ValueError("Invalid or missing population values")

demand["population"] = population.astype("int64")

# Generate deterministic demand identifiers
demand = demand.sort_values(
    "grid_id"
).reset_index(drop=True)

demand["demand_id"] = demand.index + 1
demand["source_year"] = SOURCE_YEAR

# Reconstruct original grid polygons
grid = demand.copy()

grid.geometry = [
    box(
        x,
        y,
        x + GRID_SIZE,
        y + GRID_SIZE
    )
    for x, y in zip(grid["x"], grid["y"])
]

# Select output attributes
fields = [
    "demand_id",
    "grid_id",
    "population",
    "source_year",
    "geometry"
]

demand = demand[fields].copy()
grid = grid[fields].copy()

# Validate population preservation
if demand["population"].sum() != grid["population"].sum():
    raise ValueError("Population totals do not match")

# Calculate population within Krakow
city_population = demand.loc[
    demand.geometry.intersects(study_geometry),
    "population"
].sum()

# Export spatial datasets
demand.to_crs(OUTPUT_CRS).to_file(
    OUTPUT / "demand_points.gpkg",
    driver="GPKG",
    index=False
)

grid.to_crs(OUTPUT_CRS).to_file(
    OUTPUT / "population_grid.gpkg",
    driver="GPKG",
    index=False
)

# Print processing summary
print("\n" + "=" * 50)
print("Population ETL completed successfully")
print("=" * 50)

print(f"Source records: {total_records:,}")
print(f"Grid resolution: {GRID_SIZE} m")
print(f"Selected grid cells: {len(grid):,}")
print(f"Demand points: {len(demand):,}")
print(f"Source year: {SOURCE_YEAR}")

print(
    f"Analytical extent population: "
    f"{demand.population.sum():,}"
)

print(
    f"Krakow population (centroid-based): "
    f"{city_population:,}"
)

print(f"Output CRS: EPSG:{OUTPUT_CRS}")
