from collections import defaultdict
from dataclasses import dataclass

from backend.app.repositories.market_repository import (
    MarketData
)

from backend.app.routing.accessibility import (
    AccessibilityResult,
    Direction
)


@dataclass(frozen=True)
class ReachableCompetitor:

    poi_id: str
    name: str | None
    node_id: int
    travel_time_s: float


@dataclass(frozen=True)
class CompetitionResult:

    snapshot_id: str
    reference_node: int
    direction: Direction
    cutoff_s: float

    competitor_count: int
    total_competitors: int
    matched_competitors: int

    competitor_coverage_pct: float | None

    competitors: tuple[ReachableCompetitor, ...]


class CompetitionAnalytics:
    """Identify competitors associated with reachable nodes."""

    def __init__(self, market_data: MarketData):

        self.snapshot_id = market_data.snapshot_id

        self.competitors_by_node = defaultdict(list)

        self.total_competitors = len(
            market_data.competitors
        )

        self.matched_competitors = 0

        for competitor in market_data.competitors:

            if competitor.node_id is None:
                continue

            self.competitors_by_node[
                competitor.node_id
            ].append(competitor)

            self.matched_competitors += 1

    def analyse(
        self,
        accessibility: AccessibilityResult
    ) -> CompetitionResult:

        if accessibility.snapshot_id != self.snapshot_id:
            raise ValueError("Dataset snapshot mismatch")

        reachable = []

        for node_id, travel_time in (
            accessibility.travel_times.items()
        ):

            for competitor in self.competitors_by_node.get(
                node_id, ()
            ):

                reachable.append(
                    ReachableCompetitor(
                        poi_id=competitor.poi_id,
                        name=competitor.name,
                        node_id=node_id,
                        travel_time_s=travel_time
                    )
                )

        reachable.sort(
            key=lambda c: (
                c.travel_time_s,
                c.poi_id
            )
        )

        coverage_pct = (
            self.matched_competitors
            / self.total_competitors * 100
            if self.total_competitors > 0
            else None
        )

        return CompetitionResult(
            snapshot_id=self.snapshot_id,
            reference_node=accessibility.reference_node,
            direction=accessibility.direction,
            cutoff_s=accessibility.cutoff_s,
            competitor_count=len(reachable),
            total_competitors=self.total_competitors,
            matched_competitors=self.matched_competitors,
            competitor_coverage_pct=coverage_pct,
            competitors=tuple(reachable)
        )
