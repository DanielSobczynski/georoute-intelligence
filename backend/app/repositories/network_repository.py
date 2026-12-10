from pathlib import Path
from uuid import UUID
from time import perf_counter
import argparse
import math
import os

import networkx as nx
import psycopg

from dotenv import load_dotenv
from shapely import from_wkb


ROOT = Path(__file__).resolve().parents[3]

load_dotenv(ROOT / ".env")


class NetworkRepository:
    """Load a versioned road network from PostGIS."""

    def _connect(self):

        return psycopg.connect(
            host=os.environ["POSTGRES_HOST"],
            port=os.environ["POSTGRES_PORT"],
            dbname=os.environ["POSTGRES_DB"],
            user=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            connect_timeout=10
        )

    def load_graph(
        self,
        snapshot_id: UUID | None = None
    ) -> nx.MultiDiGraph:

        started = perf_counter()

        graph = nx.MultiDiGraph()
        graph.graph["crs"] = "EPSG:4326"

        with self._connect() as conn:

            conn.read_only = True
            conn.isolation_level = (
                psycopg.IsolationLevel.REPEATABLE_READ
            )

            with conn.cursor() as cur:

                # 1. Select dataset snapshot
                if snapshot_id is None:

                    cur.execute(
                        """
                        SELECT
                            snapshot_id,
                            label,
                            status,
                            metadata,
                            ST_AsText(coverage) AS coverage_wkt
                        FROM public.dataset_snapshot
                        WHERE status IN (
                            'validated',
                            'validated_with_warnings'
                        )
                        ORDER BY created_at DESC,
                                 snapshot_id DESC
                        LIMIT 1
                        """
                    )

                else:

                    cur.execute(
                        """
                        SELECT
                            snapshot_id,
                            label,
                            status,
                            metadata,
                            ST_AsText(coverage) AS coverage_wkt
                        FROM public.dataset_snapshot
                        WHERE snapshot_id = %s
                        AND status IN (
                            'validated',
                            'validated_with_warnings'
                        )
                        """,
                        (snapshot_id,)
                    )

                snapshot = cur.fetchone()

                if snapshot is None:
                    raise ValueError(
                        "No eligible dataset snapshot found"
                    )

                snapshot_id, label, status, metadata, coverage_wkt = snapshot

                if (
                    status == "validated_with_warnings"
                    and not metadata.get(
                        "coverage_warning_accepted"
                    )
                ):
                    raise ValueError(
                        "Coverage warning has not been accepted"
                    )

                graph.graph["snapshot_id"] = str(snapshot_id)
                graph.graph["label"] = label
                graph.graph["status"] = status
                graph.graph["study_area_wkt"] = metadata["study_area_wkt"]
                graph.graph["coverage_wkt"] = coverage_wkt

                print(f"Snapshot: {snapshot_id}")
                print(f"Status: {status}")

                # 2. Load road nodes
                print("Loading road nodes...")

                cur.execute(
                    """
                    SELECT
                        node_id,
                        ST_X(geom),
                        ST_Y(geom)
                    FROM public.road_node
                    WHERE snapshot_id = %s
                    ORDER BY node_id
                    """,
                    (snapshot_id,)
                )

                for node_id, x, y in cur:

                    if not (
                        math.isfinite(x)
                        and math.isfinite(y)
                        and -180 <= x <= 180
                        and -90 <= y <= 90
                    ):
                        raise ValueError(
                            f"Invalid node: {node_id}"
                        )

                    graph.add_node(
                        node_id,
                        x=float(x),
                        y=float(y)
                    )

                # 3. Load directed road edges
                print("Loading road edges...")

                cur.execute(
                    """
                    SELECT
                        u,
                        v,
                        edge_key,
                        length_m,
                        speed_kph,
                        travel_time_s,
                        ST_AsBinary(geom)
                    FROM public.road_edge
                    WHERE snapshot_id = %s
                    ORDER BY u, v, edge_key
                    """,
                    (snapshot_id,)
                )

                for row in cur:

                    (
                        u, v, key,
                        length, speed, travel_time,
                        geometry
                    ) = row

                    if u not in graph or v not in graph:
                        raise ValueError(
                            f"Invalid edge reference: {u}, {v}"
                        )

                    costs = [length, speed, travel_time]

                    if not all(
                        math.isfinite(cost) and cost > 0
                        for cost in costs
                    ):
                        raise ValueError(
                            f"Invalid edge costs: {u}, {v}, {key}"
                        )

                    line = from_wkb(bytes(geometry))

                    if (
                        line.geom_type != "LineString"
                        or line.is_empty
                        or not line.is_valid
                    ):
                        raise ValueError(
                            f"Invalid geometry: {u}, {v}, {key}"
                        )

                    graph.add_edge(
                        u,
                        v,
                        key=key,
                        length_m=float(length),
                        speed_kph=float(speed),
                        travel_time_s=float(travel_time),
                        geometry=line
                    )

        # 4. Validate reconstructed graph
        if graph.number_of_nodes() == 0:
            raise ValueError("Reconstructed graph is empty")

        if graph.number_of_edges() == 0:
            raise ValueError("Graph contains no edges")

        # Compare with the original quality report
        expected = metadata["quality_report"]["network"]

        if (
            graph.number_of_nodes() != expected["nodes"]
            or graph.number_of_edges() != expected["edges"]
        ):
            raise ValueError(
                "Graph does not match the quality report"
            )

        elapsed = perf_counter() - started

        print(f"Graph loaded in {elapsed:.3f} seconds")

        return graph


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--snapshot-id",
        type=UUID,
        default=None
    )

    args = parser.parse_args()

    repository = NetworkRepository()

    graph = repository.load_graph(args.snapshot_id)

    print("\n" + "=" * 50)
    print("Graph reconstruction completed")
    print("=" * 50)

    print(f"CRS: {graph.graph['crs']}")
    print(f"Nodes: {graph.number_of_nodes():,}")
    print(f"Edges: {graph.number_of_edges():,}")
    print(f"Directed: {graph.is_directed()}")
    print(f"Multigraph: {graph.is_multigraph()}")

    print(
        "Weakly connected components:",
        nx.number_weakly_connected_components(graph)
    )

    print(
        "Strongly connected components:",
        nx.number_strongly_connected_components(graph)
    )

    u, v, key, attributes = next(
        iter(graph.edges(keys=True, data=True))
    )

    print("\nSample edge:")

    print(f"Origin: {u}")
    print(f"Destination: {v}")
    print(f"Edge key: {key}")
    print(f"Length: {attributes['length_m']:.2f} m")
    print(f"Speed: {attributes['speed_kph']:.2f} km/h")

    print(
        f"Travel time: "
        f"{attributes['travel_time_s']:.2f} s"
    )


if __name__ == "__main__":
    main()
