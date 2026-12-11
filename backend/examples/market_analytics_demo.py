from pathlib import Path
from time import perf_counter
from uuid import UUID
import math

import geopandas as gpd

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

from backend.app.routing.accessibility import (
    AccessibilityService
)

from backend.app.analytics.population import (
    PopulationAnalytics
)

from backend.app.analytics.competition import (
    CompetitionAnalytics
)


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "data/processed"

SNAPSHOT_ID = UUID(
    "94852227-18a3-4a53-a532-125ce034d984"
)

CANDIDATES = [
    ("A", "Western Krakow", 19.9100, 50.0600),
    ("B", "Southern Krakow", 19.9300, 50.0200),
    ("C", "Nowa Huta", 20.0370, 50.0720)
]

THRESHOLDS = [300, 600, 900]


def main():

    # Initialise repositories
    graph = NetworkRepository().load_graph(
        SNAPSHOT_ID
    )

    market_data = MarketRepository().load_market_data(
        graph
    )

    # Verify the current dataset
    assert len(market_data.demand_points) == 33657
    assert len(market_data.competitors) == 131

    assert sum(
        c.node_id is not None
        for c in market_data.competitors
    ) == 129

    # Initialise services
    snapping = SnappingService(graph)
    accessibility = AccessibilityService(graph)

    population = PopulationAnalytics(market_data)
    competition = CompetitionAnalytics(market_data)

    records = []

    for candidate_id, name, lon, lat in CANDIDATES:

        snap = snapping.snap(lon, lat)

        if snap.node_id is None:
            raise ValueError(
                f"Candidate {candidate_id} unmatched"
            )

        print(f"\n{'=' * 50}")
        print(f"Candidate {candidate_id}: {name}")
        print(f"Reference node: {snap.node_id}")
        print(f"Snap distance: {snap.snap_distance_m:.2f} m")
        print("=" * 50)

        previous_population = 0
        previous_competitors = 0

        for cutoff in THRESHOLDS:

            started = perf_counter()

            access_result = (
                accessibility.calculate_accessibility(
                    reference_node=snap.node_id,
                    cutoff_s=cutoff,
                    direction="inbound"
                )
            )

            pop_result = population.analyse(
                access_result
            )

            comp_result = competition.analyse(
                access_result
            )

            elapsed_ms = (
                perf_counter() - started
            ) * 1000

            mean_time = pop_result.mean_travel_time_s

            mean_time_min = (
                mean_time / 60
                if mean_time is not None
                else None
            )

            mean_time_display = (
                f"{mean_time_min:.2f} min"
                if mean_time_min is not None
                else "N/A"
            )

            print(f"\n--- {cutoff / 60:.0f} min ---")

            print(
                f"Reachable nodes: "
                f"{access_result.reachable_node_count:,}"
            )

            print(
                f"Accessible population: "
                f"{pop_result.accessible_population:,}"
            )

            print(
                f"Accessible demand points: "
                f"{pop_result.accessible_demand_points:,}"
            )

            print(
                f"Mean travel time: "
                f"{mean_time_display}"
            )

            print(
                f"Competitors: "
                f"{comp_result.competitor_count:,}"
            )

            print(
                f"Processing time: "
                f"{elapsed_ms:.3f} ms"
            )

            # Validate population and competitor growth
            assert (
                pop_result.accessible_population
                >= previous_population
            )

            assert (
                comp_result.competitor_count
                >= previous_competitors
            )

            assert (
                pop_result.accessible_population
                <= pop_result.matched_population
            )

            assert (
                comp_result.competitor_count
                <= comp_result.matched_competitors
            )

            if mean_time is not None:

                assert (
                    0 <= mean_time <= cutoff + 1e-6
                )

            else:

                assert (
                    pop_result.accessible_population == 0
                )

            # Independent population calculation
            reachable_nodes = access_result.travel_times

            expected_population = sum(
                demand.population
                for demand in market_data.demand_points
                if demand.node_id in reachable_nodes
            )

            assert (
                expected_population
                == pop_result.accessible_population
            )

            # Independent weighted-time calculation
            if expected_population > 0:

                expected_mean = math.fsum(
                    demand.population
                    * reachable_nodes[demand.node_id]
                    for demand in market_data.demand_points
                    if demand.node_id in reachable_nodes
                ) / expected_population

                assert math.isclose(
                    mean_time,
                    expected_mean,
                    rel_tol=1e-9,
                    abs_tol=1e-6
                )

            # Independent competitor calculation
            expected_competitors = {
                c.poi_id
                for c in market_data.competitors
                if c.node_id in reachable_nodes
            }

            actual_competitors = {
                c.poi_id
                for c in comp_result.competitors
            }

            assert (
                expected_competitors == actual_competitors
            )

            previous_population = (
                pop_result.accessible_population
            )

            previous_competitors = (
                comp_result.competitor_count
            )

            records.append({
                "snapshot_id": str(SNAPSHOT_ID),
                "candidate_id": candidate_id,
                "candidate_name": name,
                "reference_node": snap.node_id,
                "snap_distance_m": snap.snap_distance_m,
                "direction": "inbound",
                "cutoff_s": cutoff,
                "cutoff_min": cutoff / 60,
                "accessible_population":
                    pop_result.accessible_population,
                "accessible_demand_points":
                    pop_result.accessible_demand_points,
                "mean_travel_time_min": mean_time_min,
                "competitor_count":
                    comp_result.competitor_count,
                "processing_ms": elapsed_ms,
                "geometry": Point(lon, lat)
            })

    results = gpd.GeoDataFrame(
        records,
        geometry="geometry",
        crs=4326
    )

    print("\n--- Candidate comparison: 15 min ---")

    columns = [
        "candidate_id",
        "candidate_name",
        "accessible_population",
        "mean_travel_time_min",
        "competitor_count"
    ]

    comparison = results[
        results["cutoff_s"] == 900
    ][columns]

    print(
        comparison.to_string(
            index=False,
            float_format=lambda x: f"{x:.2f}"
        )
    )

    results.to_file(
        OUTPUT / "market_analytics_demo.gpkg",
        layer="candidate_metrics",
        driver="GPKG",
        index=False
    )

    results.drop(
        columns="geometry"
    ).to_csv(
        OUTPUT / "market_analytics_demo.csv",
        index=False
    )

    print("\n[PASS] Population aggregation checks")
    print("[PASS] Weighted travel time checks")
    print("[PASS] Competitor accessibility checks")
    print("[PASS] Threshold monotonicity checks")

    print("\nMarket analytics exported successfully")


if __name__ == "__main__":
    main()
