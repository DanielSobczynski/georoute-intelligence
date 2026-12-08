from pathlib import Path

import geopandas as gpd
import osmium
from shapely import wkb
from shapely.geometry import Point
from shapely.errors import GEOSException


ROOT = Path(__file__).resolve().parents[2]

SOURCE = ROOT / "data/raw/malopolskie-latest.osm.pbf"
OUTPUT = ROOT / "data/processed"

TAGS = {
    "amenity": {
        "school",
        "kindergarten",
        "childcare",
        "clinic",
        "doctors",
        "hospital",
        "pharmacy"
    },
    "shop": {
        "supermarket",
        "convenience"
    },
    "leisure": {
        "fitness_centre",
        "sports_centre",
        "swimming_pool",
        "park",
        "playground"
    },
    "highway": {"bus_stop"},
    "railway": {"tram_stop", "station"}
}

# Read analytical extent
extent = gpd.read_file(
    OUTPUT / "analytical_extent.gpkg"
).to_crs(4326)

minx, miny, maxx, maxy = extent.total_bounds


class POIHandler(osmium.SimpleHandler):

    def __init__(self):
        super().__init__()

        self.records = []
        self.factory = osmium.geom.WKBFactory()
        self.geometry_errors = 0

    def classify(self, tags):

        for key, values in TAGS.items():

            value = tags.get(key)

            if value in values:
                return key, value

        return None

    def add_record(self, osm_type, osm_id,
                   tags, geometry, classification):

        tag_key, category = classification

        self.records.append({
            "poi_id": f"{osm_type}_{osm_id}",
            "osm_type": osm_type,
            "osm_id": osm_id,
            "name": tags.get("name"),
            "brand": tags.get("brand"),
            "tag_key": tag_key,
            "category": category,
            "geometry": geometry
        })

    # Process OSM nodes
    def node(self, node):

        classification = self.classify(node.tags)

        if classification is None:
            return

        if not node.location.valid():
            self.geometry_errors += 1
            return

        x = node.location.lon
        y = node.location.lat

        if not (
            minx <= x <= maxx
            and miny <= y <= maxy
        ):
            return

        self.add_record(
            "node",
            node.id,
            node.tags,
            Point(x, y),
            classification
        )

    # Process polygonal OSM features
    def area(self, area):

        classification = self.classify(area.tags)

        if classification is None:
            return

        try:
            geometry = wkb.loads(
                self.factory.create_multipolygon(area),
                hex=True
            )

        except (RuntimeError, GEOSException):
            self.geometry_errors += 1
            return

        if geometry.is_empty:
            self.geometry_errors += 1
            return

        osm_type = (
            "way" if area.from_way()
            else "relation"
        )

        self.add_record(
            osm_type,
            area.orig_id(),
            area.tags,
            geometry,
            classification
        )


# Extract POI from local PBF
print("Extracting POI from local PBF...", flush=True)

handler = POIHandler()

handler.apply_file(
    str(SOURCE),
    locations=True
)

print(f"Extracted records: {len(handler.records):,}")

if not handler.records:
    raise ValueError("No POI extracted")

# Create spatial dataset
poi = gpd.GeoDataFrame(
    handler.records,
    geometry="geometry",
    crs=4326
)

# Initial spatial filtering
poi = poi.cx[minx:maxx, miny:maxy].copy()

# Convert polygon geometries to representative points
poi = poi.to_crs(2180)

poi.geometry = (
    poi.geometry.make_valid()
    .representative_point()
)

# Exact spatial filtering
extent_geometry = (
    extent.to_crs(2180)
    .geometry.union_all()
)

poi = poi.loc[
    poi.geometry.intersects(extent_geometry)
    & ~poi.geometry.is_empty
].copy()

# Validate unique OSM identifiers
duplicate_count = poi["poi_id"].duplicated().sum()

poi = poi.drop_duplicates(
    subset="poi_id"
)

if poi.empty:
    raise ValueError("No POI in analytical extent")

# Standardise output
poi = poi.sort_values(
    "poi_id"
).reset_index(drop=True)

poi = poi.to_crs(4326)

# Extract fitness competitors
competitors = poi.loc[
    poi["category"] == "fitness_centre"
].copy()

# Export all POI
poi.to_file(
    OUTPUT / "poi.gpkg",
    driver="GPKG",
    index=False
)

competitors.to_file(
    OUTPUT / "competitors.gpkg",
    driver="GPKG",
    index=False
)

# Print processing summary
print("\n" + "=" * 50)
print("POI ETL completed successfully")
print("=" * 50)

print(f"Total POI: {len(poi):,}")
print(f"Fitness competitors: {len(competitors):,}")
print(f"Geometry errors: {handler.geometry_errors:,}")
print(f"Duplicate IDs removed: {duplicate_count:,}")

print("\nPOI by category:")

print(
    poi["category"]
    .value_counts()
    .to_string()
)
