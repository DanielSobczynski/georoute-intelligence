from dataclasses import dataclass
from time import perf_counter
import logging

import networkx as nx

from backend.app.core.config import (
    Settings
)

from backend.app.repositories.network_repository import (
    NetworkRepository
)

from backend.app.repositories.market_repository import (
    MarketRepository,
    MarketData
)

from backend.app.routing.snapping import (
    SnappingService
)

from backend.app.routing.shortest_path import (
    RouteService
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


logger = logging.getLogger("uvicorn.error")


@dataclass(frozen=True)
class RuntimeServices:
    """Shared application resources."""

    settings: Settings

    graph: nx.MultiDiGraph
    market_data: MarketData

    snapping: SnappingService
    routing: RouteService
    accessibility: AccessibilityService
    isochrones: IsochroneService

    population: PopulationAnalytics
    competition: CompetitionAnalytics

    startup_s: float

    @property
    def snapshot_id(self) -> str:
        return self.graph.graph["snapshot_id"]


def build_runtime(
    settings: Settings
) -> RuntimeServices:
    """Initialise application resources once."""

    started = perf_counter()

    logger.info("Initialising GeoRoute Intelligence")

    # 1. Load road network
    graph = NetworkRepository().load_graph(
        settings.snapshot_id
    )

    # Prevent structural changes to the runtime graph
    nx.freeze(graph)

    # 2. Load market data
    market_data = MarketRepository().load_market_data(
        graph
    )

    if (
        market_data.snapshot_id
        != graph.graph["snapshot_id"]
    ):
        raise RuntimeError("Dataset snapshot mismatch")

    # 3. Initialise routing services
    snapping = SnappingService(graph)

    routing = RouteService(graph)

    accessibility = AccessibilityService(graph)

    isochrones = IsochroneService(
        graph,
        hull_ratio=settings.isochrone_hull_ratio,
        buffer_m=settings.isochrone_buffer_m
    )

    # 4. Initialise market analytics
    population = PopulationAnalytics(market_data)

    competition = CompetitionAnalytics(market_data)

    startup_s = perf_counter() - started

    runtime = RuntimeServices(
        settings=settings,
        graph=graph,
        market_data=market_data,
        snapping=snapping,
        routing=routing,
        accessibility=accessibility,
        isochrones=isochrones,
        population=population,
        competition=competition,
        startup_s=startup_s
    )

    logger.info(
        "Application initialized in %.3f seconds",
        startup_s
    )

    logger.info(
        "Active dataset: %s",
        runtime.snapshot_id
    )

    return runtime
