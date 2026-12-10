from pathlib import Path
from time import perf_counter
from uuid import UUID
import math

import geopandas as gpd
import networkx as nx

from shapely.geometry import Point

from backend.app.repositories.network_repository import (
    NetworkRepository
)

from backend.app.routing.snapping import (
    SnappingService
)

from backend.app.routing.accessibility import (
    AccessibilityService
)


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "data/processed"

SNAPSHOT_ID = UUID(
    "94852227-18a3-4a53-a532-125ce034d984"
)

LOCATION = (19.9100, 50.0600)
THRESHOLDS = [300, 600, 900]


def get_time_band(seconds):

    if seconds <= 300:
        return "0-5 min"

    if seconds <= 600:
        return "5-10 min"

    return "10-15 min"


def main():

    # Load graph once
    repository = NetworkRepository()
    graph = repository.load_graph(SNAPSHOT_ID)

    snapping = SnappingService(graph)
    accessibility = AccessibilityService(graph)

    # Associate reference location with the network
    snap = snapping.snap(*LOCATION)

    if snap.node_id is None:
        raise ValueError("Reference location unmatched")

    reference_node = snap.node_id

    print("\n--- Reference location ---")
    print(f"Coordinates: {LOCATION}")
    print(f"Node: {reference_node}")
    print(f"Snap distance: {snap.snap_distance_m:.2f} m")

    results = {}
    records = []

    for direction in ["inbound", "outbound"]:

        previous_nodes = set()

        for cutoff in THRESHOLDS:

            started = perf_counter()

            result = accessibility.calculate_accessibility(
                reference_node=reference_node,
                cutoff_s=cutoff,
                direction=direction
            )

            elapsed_ms = (
                perf_counter() - started
            ) * 1000

            results[(direction, cutoff)] = result

            current_nodes = set(result.travel_times)

            # Validate nested accessibility areas
            assert previous_nodes.issubset(current_nodes)

            # Validate all calculated costs
            assert all(
                0 <= cost <= cutoff
                for cost in result.travel_times.values()
            )

            assert result.travel_times[reference_node] == 0

            print(
                f"\n--- {direction.upper()} | "
                f"{cutoff / 60:.0f} min ---"
            )

            print(
                f"Reachable nodes: "
                f"{result.reachable_node_count:,}"
            )

            print(
                f"Network coverage: "
                f"{result.reachable_node_count / graph.number_of_nodes() * 100:.2f}%"
            )

            print(
                f"Maximum travel time: "
                f"{max(result.travel_times.values()):.2f} s"
            )

            print(
                f"Processing time: "
                f"{elapsed_ms:.3f} ms"
            )

            previous_nodes = current_nodes

        # Export nodes from the largest threshold only
        largest_result = results[
            (direction, max(THRESHOLDS))
        ]

        for node_id, travel_time in sorted(
            largest_result.travel_times.items()
        ):

            node = graph.nodes[node_id]

            records.append({
                "snapshot_id": str(SNAPSHOT_ID),
                "node_id": node_id,
                "reference_node": reference_node,
                "direction": direction,
                "travel_time_s": travel_time,
                "travel_time_min": travel_time / 60,
                "time_band": get_time_band(travel_time),
                "geometry": Point(node["x"], node["y"])
            })

    # Compare inbound and outbound accessibility
    inbound = results[("inbound", 900)]
    outbound = results[("outbound", 900)]

    inbound_nodes = set(inbound.travel_times)
    outbound_nodes = set(outbound.travel_times)

    common_nodes = inbound_nodes & outbound_nodes
    inbound_only = inbound_nodes - outbound_nodes
    outbound_only = outbound_nodes - inbound_nodes

    print("\n--- Direction comparison: 15 min ---")

    print(f"Inbound: {len(inbound_nodes):,}")
    print(f"Outbound: {len(outbound_nodes):,}")
    print(f"Common nodes: {len(common_nodes):,}")
    print(f"Inbound only: {len(inbound_only):,}")
    print(f"Outbound only: {len(outbound_only):,}")

    # Cross-check representative nodes in the original graph
    for direction, result in [
        ("inbound", inbound),
        ("outbound", outbound)
    ]:

        ordered_nodes = sorted(
            result.travel_times,
            key=lambda node_id: (
                result.travel_times[node_id],
                node_id
            )
        )

        sample_nodes = {
            ordered_nodes[0],
            ordered_nodes[len(ordered_nodes) // 2],
            ordered_nodes[-1]
        }

        for node_id in sample_nodes:

            if direction == "inbound":
                source, target = node_id, reference_node

            else:
                source, target = reference_node, node_id

            expected_cost = nx.shortest_path_length(
                graph,
                source=source,
                target=target,
                weight="travel_time_s"
            )

            assert math.isclose(
                result.travel_times[node_id],
                expected_cost,
                rel_tol=1e-9,
                abs_tol=1e-6
            )

    print("\n[PASS] Accessibility threshold checks")
    print("[PASS] Nested accessibility checks")
    print("[PASS] Directional travel cost checks")

    # Export reachable network nodes
    reachable_nodes = gpd.GeoDataFrame(
        records,
        geometry="geometry",
        crs=4326
    )

    reachable_nodes.to_file(
        OUTPUT / "accessibility_demo.gpkg",
        layer="reachable_nodes",
        driver="GPKG",
        index=False
    )

    print("\nReachable nodes exported successfully")


if __name__ == "__main__":
    main()
