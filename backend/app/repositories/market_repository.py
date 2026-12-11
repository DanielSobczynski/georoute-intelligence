from dataclasses import dataclass
from time import perf_counter
from pathlib import Path
from uuid import UUID
import os

import networkx as nx
import psycopg

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class DemandPoint:

    demand_id: int
    node_id: int | None
    population: int


@dataclass(frozen=True)
class Competitor:

    poi_id: str
    node_id: int | None
    name: str | None


@dataclass(frozen=True)
class MarketData:

    snapshot_id: str

    demand_points: tuple[DemandPoint, ...]
    competitors: tuple[Competitor, ...]


class MarketRepository:
    """Load market data associated with a network snapshot."""

    def _connect(self):

        return psycopg.connect(
            host=os.environ["POSTGRES_HOST"],
            port=os.environ["POSTGRES_PORT"],
            dbname=os.environ["POSTGRES_DB"],
            user=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            connect_timeout=10
        )

    def load_market_data(
        self,
        graph: nx.MultiDiGraph
    ) -> MarketData:

        started = perf_counter()

        snapshot_id = UUID(
            graph.graph["snapshot_id"]
        )

        with self._connect() as conn:

            conn.read_only = True
            conn.isolation_level = (
                psycopg.IsolationLevel.REPEATABLE_READ
            )

            with conn.cursor() as cur:

                # Load the dataset quality report
                cur.execute(
                    """
                    SELECT metadata
                    FROM public.dataset_snapshot
                    WHERE snapshot_id = %s
                    AND status IN (
                        'validated',
                        'validated_with_warnings'
                    )
                    """,
                    (snapshot_id,)
                )

                row = cur.fetchone()

                if row is None:
                    raise ValueError(
                        "Dataset snapshot unavailable"
                    )

                metadata = row[0]

                # Load population records
                cur.execute(
                    """
                    SELECT
                        demand_id,
                        node_id,
                        population
                    FROM public.demand_point
                    WHERE snapshot_id = %s
                    ORDER BY demand_id
                    """,
                    (snapshot_id,)
                )

                demand_points = tuple(
                    DemandPoint(*row)
                    for row in cur
                )

                # Load fitness competitors
                cur.execute(
                    """
                    SELECT
                        poi_id,
                        node_id,
                        name
                    FROM public.competitor
                    WHERE snapshot_id = %s
                    ORDER BY poi_id
                    """,
                    (snapshot_id,)
                )

                competitors = tuple(
                    Competitor(*row)
                    for row in cur
                )

        # Validate source data availability
        if not demand_points:
            raise ValueError("Population data unavailable")

        if not competitors:
            raise ValueError("Competitor data unavailable")

        # Validate demand records
        for demand in demand_points:

            if demand.population < 0:
                raise ValueError("Invalid population value")

            if (
                demand.node_id is not None
                and demand.node_id not in graph
            ):
                raise ValueError(
                    "Invalid demand node reference"
                )

        # Validate competitor records
        for competitor in competitors:

            if (
                competitor.node_id is not None
                and competitor.node_id not in graph
            ):
                raise ValueError(
                    "Invalid competitor node reference"
                )

        total_population = sum(
            d.population for d in demand_points
        )

        matched_population = sum(
            d.population for d in demand_points
            if d.node_id is not None
        )

        # Cross-check the original quality report
        coverage = metadata["quality_report"]["coverage"]

        if total_population != coverage["total_population"]:
            raise ValueError("Population total mismatch")

        if matched_population != coverage["matched_population"]:
            raise ValueError("Matched population mismatch")

        matched_competitors = sum(
            c.node_id is not None
            for c in competitors
        )

        print("\n--- Market dataset ---")

        print(f"Demand points: {len(demand_points):,}")

        print(
            f"Matched demand points: "
            f"{sum(d.node_id is not None for d in demand_points):,}"
        )

        print(f"Population: {total_population:,}")

        print(
            f"Matched population: "
            f"{matched_population:,}"
        )

        print(f"Competitors: {len(competitors):,}")

        print(
            f"Matched competitors: "
            f"{matched_competitors:,}"
        )

        print(
            f"Market data loaded in "
            f"{perf_counter() - started:.3f} s"
        )

        return MarketData(
            snapshot_id=str(snapshot_id),
            demand_points=demand_points,
            competitors=competitors
        )
