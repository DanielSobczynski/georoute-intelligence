from time import perf_counter
from itertools import permutations
from uuid import UUID
from statistics import median

import networkx as nx
import numpy as np

from shapely.geometry import Point

from backend.app.repositories.network_repository import (
    NetworkRepository
)

from backend.app.repositories.market_repository import (
    MarketRepository
)

from backend.app.routing.snapping import (
    SnappingService
)

from backend.app.routing.shortest_path import (
    RouteService,
    NoRouteError
)

from backend.app.routing.accessibility import (
    AccessibilityService
)

from backend.app.routing.isochrones import (
    IsochroneService
)

from backend.app.analytics.population import (
    PopulationAnalytics
)

from backend.app.analytics.competition import (
    CompetitionAnalytics
)


SNAPSHOT_ID = UUID(
    "94852227-18a3-4a53-a532-125ce034d984"
)

CUTOFF_S = 900

CANDIDATES = [
    (19.9100, 50.0600),
    (19.9300, 50.0200),
    (20.0370, 50.0720)
]


def print_statistics(label, values):

    if not values:

        print(f"{label}: no measurements")
        return

    print(f"\n--- {label} ---")
    print(f"Samples: {len(values)}")
    print(f"Minimum: {min(values):.3f} ms")
    print(f"Median: {median(values):.3f} ms")
    print(f"P95: {np.percentile(values, 95):.3f} ms")
    print(f"Maximum: {max(values):.3f} ms")


def main():

    started = perf_counter()

    graph = NetworkRepository().load_graph(
        SNAPSHOT_ID
    )

    market_data = MarketRepository().load_market_data(
        graph
    )

    snapping = SnappingService(graph)
    routing = RouteService(graph)

    accessibility = AccessibilityService(graph)
    isochrones = IsochroneService(graph)

    population = PopulationAnalytics(market_data)
    competition = CompetitionAnalytics(market_data)

    startup_s = perf_counter() - started

    print(f"\nTotal startup time: {startup_s:.3f} s")

    # Prepare five benchmark locations
    locations = list(CANDIDATES)

    used_nodes = {
        snapping.snap(*location).node_id
        for location in locations
    }

    largest_scc = max(
        nx.strongly_connected_components(graph),
        key=len
    )

    eligible_nodes = []

    for node_id in sorted(largest_scc):

        if node_id in used_nodes:
            continue

        node = graph.nodes[node_id]

        point = Point(node["x"], node["y"])

        if snapping.study_area.covers(point):

            eligible_nodes.append(node_id)

    for fraction in [0.33, 0.67]:

        node_id = eligible_nodes[
            int(len(eligible_nodes) * fraction)
        ]

        node = graph.nodes[node_id]

        locations.append(
            (node["x"], node["y"])
        )

    print(f"Benchmark locations: {len(locations)}")

    # 1. Route benchmark
    route_times = []
    failed_routes = 0

    for origin, destination in permutations(
        locations, 2
    ):

        for mode in ["distance", "time"]:

            started = perf_counter()

            origin_snap = snapping.snap(*origin)
            destination_snap = snapping.snap(*destination)

            if (
                origin_snap.node_id is None
                or destination_snap.node_id is None
            ):
                raise ValueError("Unmatched test location")

            try:

                routing.calculate_route(
                    origin_snap.node_id,
                    destination_snap.node_id,
                    optimisation=mode
                )

            except NoRouteError:

                failed_routes += 1
                continue

            route_times.append(
                (perf_counter() - started) * 1000
            )

    print_statistics(
        "Route benchmark",
        route_times
    )

    print(f"No-route cases: {failed_routes}")

    route_target_met = (
        bool(route_times)
        and max(route_times) <= 2000
    )

    print(
        "Route performance target: "
        + ("PASS" if route_target_met else "FAIL")
    )

    # 2. Five-candidate assessment benchmark
    for run in ["cold geometry cache", "warm geometry cache"]:

        print(f"\n--- Assessment: {run} ---")

        assessment_started = perf_counter()

        for index, location in enumerate(
            locations, start=1
        ):

            candidate_started = perf_counter()

            snap = snapping.snap(*location)

            if snap.node_id is None:
                raise ValueError("Unmatched candidate")

            result = accessibility.calculate_accessibility(
                reference_node=snap.node_id,
                cutoff_s=CUTOFF_S,
                direction="inbound"
            )

            pop_result = population.analyse(result)
            comp_result = competition.analyse(result)

            analytics_ms = (
                perf_counter() - candidate_started
            ) * 1000

            geometry_started = perf_counter()

            polygon = isochrones.generate_isochrone(
                result
            )

            geometry_ms = (
                perf_counter() - geometry_started
            ) * 1000

            assert polygon.geometry.is_valid

            print(f"\nCandidate {index}")

            print(
                f"Population: "
                f"{pop_result.accessible_population:,}"
            )

            print(
                f"Competitors: "
                f"{comp_result.competitor_count}"
            )

            print(
                f"Analytics: {analytics_ms:.3f} ms"
            )

            print(
                f"Isochrone: {geometry_ms:.3f} ms"
            )

            print(
                f"Total: "
                f"{analytics_ms + geometry_ms:.3f} ms"
            )

        elapsed_s = (
            perf_counter() - assessment_started
        )

        print(
            f"\nFive-candidate assessment: "
            f"{elapsed_s:.3f} s"
        )

        print(
            "Assessment performance target: "
            + ("PASS" if elapsed_s <= 15 else "FAIL")
        )


if __name__ == "__main__":
    main()
