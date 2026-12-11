from collections import defaultdict
from dataclasses import dataclass
import math

from backend.app.repositories.market_repository import (
    MarketData
)

from backend.app.routing.accessibility import (
    AccessibilityResult,
    Direction
)


@dataclass(frozen=True)
class PopulationResult:

    snapshot_id: str
    reference_node: int
    direction: Direction
    cutoff_s: float

    accessible_population: int
    accessible_demand_points: int

    mean_travel_time_s: float | None

    total_population: int
    matched_population: int

    population_coverage_pct: float | None


class PopulationAnalytics:
    """Calculate population-based network accessibility."""

    def __init__(self, market_data: MarketData):

        self.snapshot_id = market_data.snapshot_id

        self.population_by_node = defaultdict(int)
        self.demand_count_by_node = defaultdict(int)

        self.total_population = 0
        self.matched_population = 0

        for demand in market_data.demand_points:

            self.total_population += demand.population

            if demand.node_id is None:
                continue

            self.matched_population += demand.population

            self.population_by_node[demand.node_id] += (
                demand.population
            )

            self.demand_count_by_node[demand.node_id] += 1

    def analyse(
        self,
        accessibility: AccessibilityResult
    ) -> PopulationResult:

        if accessibility.snapshot_id != self.snapshot_id:
            raise ValueError("Dataset snapshot mismatch")

        population = 0
        demand_count = 0
        weighted_costs = []

        for node_id, travel_time in (
            accessibility.travel_times.items()
        ):

            node_population = self.population_by_node.get(
                node_id, 0
            )

            population += node_population

            demand_count += self.demand_count_by_node.get(
                node_id, 0
            )

            if node_population > 0:

                weighted_costs.append(
                    node_population * travel_time
                )

        mean_travel_time = (
            math.fsum(weighted_costs) / population
            if population > 0
            else None
        )

        coverage_pct = (
            self.matched_population
            / self.total_population * 100
            if self.total_population > 0
            else None
        )

        if population > self.matched_population:
            raise RuntimeError("Invalid accessible population")

        return PopulationResult(
            snapshot_id=self.snapshot_id,
            reference_node=accessibility.reference_node,
            direction=accessibility.direction,
            cutoff_s=accessibility.cutoff_s,
            accessible_population=population,
            accessible_demand_points=demand_count,
            mean_travel_time_s=mean_travel_time,
            total_population=self.total_population,
            matched_population=self.matched_population,
            population_coverage_pct=coverage_pct
        )
