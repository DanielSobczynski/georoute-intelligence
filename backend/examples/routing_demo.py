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

from backend.app.routing.shortest_path import (
    RouteService
)


ROOT = Path(__file__).resolve().parents[2]

OUTPUT = ROOT / "data/processed"

SNAPSHOT_ID = UUID(
    "94852227-18a3-4a53-a532-125ce034d984"
)


def main():

    # Load graph once
    repository = NetworkRepository()
    graph = repository.load_graph(SNAPSHOT_ID)

    snapping = SnappingService(graph)
    routing = RouteService(graph)

    # Define input coordinates
    origin = (19.9100, 50.0600)
    destination = (20.0370, 50.0720)

    # Associate locations with road network
    origin_snap = snapping.snap(*origin)
    destination_snap = snapping.snap(*destination)

    if (
        origin_snap.node_id is None
        or destination_snap.node_id is None
    ):
        raise ValueError("Location could not be snapped")

    print("\n--- Network association ---")
    print(f"Origin: {origin_snap}")
    print(f"Destination: {destination_snap}")

    records = []
    results = {}

    for mode in ["distance", "time"]:

        started = perf_counter()

        result = routing.calculate_route(
            origin_node=origin_snap.node_id,
            destination_node=destination_snap.node_id,
            optimisation=mode
        )

        elapsed_ms = (
            perf_counter() - started
        ) * 1000

        results[mode] = result

        print(f"\n--- Optimisation: {mode} ---")

        print(f"Nodes: {len(result.node_path)}")
        print(f"Edges: {len(result.edge_path)}")

        print(
            f"Distance: "
            f"{result.distance_m / 1000:.3f} km"
        )

        print(
            f"Travel time: "
            f"{result.travel_time_s / 60:.2f} min"
        )

        print(
            f"Processing time: "
            f"{elapsed_ms:.3f} ms"
        )

        records.append({
            "snapshot_id": result.snapshot_id,
            "optimisation": mode,
            "distance_m": result.distance_m,
            "travel_time_s": result.travel_time_s,
            "origin_snap_m": origin_snap.snap_distance_m,
            "destination_snap_m":
                destination_snap.snap_distance_m,
            "processing_ms": elapsed_ms,
            "node_count": len(result.node_path),
            "edge_count": len(result.edge_path),
            "geometry": result.geometry
        })

    shortest = results["distance"]
    fastest = results["time"]

    # Verify optimisation results
    assert (
        shortest.distance_m
        <= fastest.distance_m + 1e-6
    )

    assert (
        fastest.travel_time_s
        <= shortest.travel_time_s + 1e-6
    )

    print("\n[PASS] Route optimisation checks")

    # Export both routes for GIS inspection
    routes = gpd.GeoDataFrame(
        records,
        geometry="geometry",
        crs=4326
    )

    routes.to_file(
        OUTPUT / "routing_demo.gpkg",
        layer="routes",
        driver="GPKG",
        index=False
    )

    print("\nRoutes exported successfully")


if __name__ == "__main__":
    main()
