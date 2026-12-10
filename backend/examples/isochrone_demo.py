from pathlib import Path
from time import perf_counter
from uuid import UUID

import geopandas as gpd

from backend.app.repositories.network_repository import (
    NetworkRepository
)

from backend.app.routing.snapping import (
    SnappingService
)

from backend.app.routing.accessibility import (
    AccessibilityService
)

from backend.app.routing.isochrones import (
    IsochroneService
)


ROOT = Path(__file__).resolve().parents[2]

OUTPUT = ROOT / "data/processed"

SNAPSHOT_ID = UUID(
    "94852227-18a3-4a53-a532-125ce034d984"
)

LOCATION = (19.9100, 50.0600)
THRESHOLDS = [300, 600, 900]


def main():

    repository = NetworkRepository()
    graph = repository.load_graph(SNAPSHOT_ID)

    snapping = SnappingService(graph)
    accessibility = AccessibilityService(graph)

    isochrones = IsochroneService(
        graph,
        hull_ratio=0.25,
        buffer_m=50
    )

    snap = snapping.snap(*LOCATION)

    if snap.node_id is None:
        raise ValueError("Reference location unmatched")

    polygon_records = []
    edge_records = []

    for direction in ["inbound", "outbound"]:

        for cutoff in THRESHOLDS:

            accessibility_result = (
                accessibility.calculate_accessibility(
                    reference_node=snap.node_id,
                    cutoff_s=cutoff,
                    direction=direction
                )
            )

            started = perf_counter()

            result = isochrones.generate_isochrone(
                accessibility_result
            )

            elapsed_ms = (
                perf_counter() - started
            ) * 1000

            print(
                f"\n--- {direction.upper()} | "
                f"{cutoff / 60:.0f} min ---"
            )

            print(
                f"Reachable nodes: "
                f"{result.reachable_node_count:,}"
            )

            print(
                f"Full edges: "
                f"{result.full_edge_count:,}"
            )

            print(
                f"Partial edges: "
                f"{result.partial_edge_count:,}"
            )

            print(
                f"Isochrone area: "
                f"{result.area_km2:.3f} km2"
            )

            print(
                f"Geometry type: "
                f"{result.geometry.geom_type}"
            )

            print(
                f"Valid geometry: "
                f"{result.geometry.is_valid}"
            )

            print(
                f"Processing time: "
                f"{elapsed_ms:.3f} ms"
            )

            assert result.geometry.is_valid
            assert not result.geometry.is_empty
            assert result.area_km2 > 0

            polygon_records.append({
                "snapshot_id": result.snapshot_id,
                "reference_node": result.reference_node,
                "direction": direction,
                "cutoff_s": cutoff,
                "cutoff_min": cutoff / 60,
                "node_count": result.reachable_node_count,
                "full_edges": result.full_edge_count,
                "partial_edges": result.partial_edge_count,
                "area_km2": result.area_km2,
                "processing_ms": elapsed_ms,
                "hull_ratio": isochrones.hull_ratio,
                "buffer_m": isochrones.buffer_m,
                "geometry": result.geometry
            })

            # Export road segments for the largest threshold
            if cutoff == max(THRESHOLDS):

                for edge in result.reachable_edges:

                    edge_records.append({
                        "direction": direction,
                        "cutoff_s": cutoff,
                        "u": edge.u,
                        "v": edge.v,
                        "edge_key": edge.key,
                        "fraction": edge.fraction,
                        "edge_status": (
                            "full"
                            if edge.fraction == 1
                            else "partial"
                        ),
                        "geometry": edge.geometry
                    })

    polygons = gpd.GeoDataFrame(
        polygon_records,
        geometry="geometry",
        crs=4326
    )

    edges = gpd.GeoDataFrame(
        edge_records,
        geometry="geometry",
        crs=4326
    )

    output_file = OUTPUT / "isochrone_demo.gpkg"

    polygons.to_file(
        output_file,
        layer="isochrones",
        driver="GPKG",
        index=False
    )

    edges.to_file(
        output_file,
        layer="reachable_edges",
        driver="GPKG",
        index=False
    )

    print("\n[PASS] Geometry validation checks")

    # Check whether independently generated hulls are nested
    metric_polygons = polygons.to_crs(2180)

    print("\n--- Polygon nesting diagnostics ---")

    for direction in ["inbound", "outbound"]:

        subset = metric_polygons[
            metric_polygons["direction"] == direction
        ].sort_values("cutoff_s")

        previous = None

        for _, row in subset.iterrows():

            current = row.geometry

            if previous is not None:

                outside_area = previous.difference(
                    current
                ).area

                print(
                    f"{direction} | "
                    f"{row.cutoff_min:.0f} min | "
                    f"previous area outside: "
                    f"{outside_area:.2f} m2"
                )

            previous = current

    print("\nIsochrones exported successfully")


if __name__ == "__main__":
    main()
