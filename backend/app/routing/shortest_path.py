from dataclasses import dataclass
from typing import Literal
import math

import networkx as nx

from shapely.geometry import LineString, Point


Optimisation = Literal["distance", "time"]


class NoRouteError(ValueError):
    """No directed path between selected nodes."""


@dataclass(frozen=True)
class RouteResult:
    """Result of a network routing operation."""

    snapshot_id: str
    optimisation: Optimisation
    origin_node: int
    destination_node: int

    node_path: tuple[int, ...]
    edge_path: tuple[tuple[int, int, int], ...]

    distance_m: float
    travel_time_s: float

    geometry: LineString | Point


class RouteService:
    """Calculate routes on a directed road network."""

    WEIGHTS = {
        "distance": "length_m",
        "time": "travel_time_s"
    }

    def __init__(self, graph: nx.MultiDiGraph):

        if not graph.is_directed():
            raise ValueError("Graph must be directed")

        if not graph.is_multigraph():
            raise ValueError("Graph must be a multigraph")

        self.graph = graph

    def _node_coordinates(self, node_id):

        node = self.graph.nodes[node_id]

        return float(node["x"]), float(node["y"])

    def _select_edges(self, node_path, weight):

        edge_path = []

        for u, v in zip(node_path[:-1], node_path[1:]):

            edges = self.graph[u][v]

            # Select the cheapest parallel edge.
            # Resolve equal costs using the edge key.
            key = min(
                edges,
                key=lambda k: (edges[k][weight], k)
            )

            edge_path.append((u, v, key))

        return tuple(edge_path)

    def _build_geometry(self, node_path, edge_path):

        # Origin and destination are the same node
        if not edge_path:
            return Point(
                self._node_coordinates(node_path[0])
            )

        coordinates = []

        for u, v, key in edge_path:

            edge = self.graph.edges[u, v, key]

            line_coordinates = [
                (float(c[0]), float(c[1]))
                for c in edge["geometry"].coords
            ]

            start = self._node_coordinates(u)
            end = self._node_coordinates(v)

            # Check geometry orientation
            forward_error = (
                math.dist(line_coordinates[0], start)
                + math.dist(line_coordinates[-1], end)
            )

            reverse_error = (
                math.dist(line_coordinates[-1], start)
                + math.dist(line_coordinates[0], end)
            )

            if reverse_error < forward_error:
                line_coordinates.reverse()

            # Validate geometry endpoints
            tolerance = 1e-7

            if (
                math.dist(line_coordinates[0], start)
                    > tolerance
                or math.dist(line_coordinates[-1], end)
                    > tolerance
            ):
                raise ValueError(
                    f"Edge geometry mismatch: {u}, {v}, {key}"
                )

            # Normalise negligible coordinate differences
            line_coordinates[0] = start
            line_coordinates[-1] = end

            # Avoid duplicate vertices at shared nodes
            if coordinates:
                coordinates.extend(line_coordinates[1:])
            else:
                coordinates.extend(line_coordinates)

        return LineString(coordinates)

    def calculate_route(
        self,
        origin_node: int,
        destination_node: int,
        optimisation: Optimisation = "time"
    ) -> RouteResult:

        if optimisation not in self.WEIGHTS:
            raise ValueError("Unknown optimisation mode")

        if origin_node not in self.graph:
            raise ValueError("Origin node does not exist")

        if destination_node not in self.graph:
            raise ValueError("Destination node does not exist")

        weight = self.WEIGHTS[optimisation]

        # Calculate the optimal node path
        try:

            optimal_cost, node_path = (
                nx.single_source_dijkstra(
                    self.graph,
                    source=origin_node,
                    target=destination_node,
                    weight=weight
                )
            )

        except nx.NetworkXNoPath as error:

            raise NoRouteError(
                "No route between selected nodes"
            ) from error

        # Reconstruct the exact edge path
        edge_path = self._select_edges(
            node_path,
            weight
        )

        # Calculate both route metrics
        distance_m = math.fsum(
            self.graph.edges[u, v, key]["length_m"]
            for u, v, key in edge_path
        )

        travel_time_s = math.fsum(
            self.graph.edges[u, v, key]["travel_time_s"]
            for u, v, key in edge_path
        )

        reconstructed_cost = (
            distance_m
            if optimisation == "distance"
            else travel_time_s
        )

        # Verify consistency with Dijkstra's result
        if not math.isclose(
            reconstructed_cost,
            optimal_cost,
            rel_tol=1e-9,
            abs_tol=1e-6
        ):
            raise RuntimeError(
                "Reconstructed route cost does not match"
            )

        geometry = self._build_geometry(
            node_path,
            edge_path
        )

        return RouteResult(
            snapshot_id=self.graph.graph["snapshot_id"],
            optimisation=optimisation,
            origin_node=origin_node,
            destination_node=destination_node,
            node_path=tuple(node_path),
            edge_path=edge_path,
            distance_m=distance_m,
            travel_time_s=travel_time_s,
            geometry=geometry
        )
