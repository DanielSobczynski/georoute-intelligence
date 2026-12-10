from dataclasses import dataclass
import math

import networkx as nx
import numpy as np

from pyproj import Transformer

from shapely import concave_hull, get_coordinates, union_all
from shapely.geometry import (
    Point,
    MultiPoint,
    LineString,
    Polygon,
    MultiPolygon
)
from shapely.ops import transform, substring
from shapely.prepared import prep

from backend.app.routing.accessibility import (
    AccessibilityResult,
    Direction
)


@dataclass(frozen=True)
class ReachableEdge:
    """Reachable fraction of a directed road edge."""

    u: int
    v: int
    key: int
    fraction: float
    geometry: LineString


@dataclass(frozen=True)
class IsochroneResult:
    """Approximate geographical accessibility area."""

    snapshot_id: str
    reference_node: int
    direction: Direction
    cutoff_s: float

    reachable_node_count: int
    full_edge_count: int
    partial_edge_count: int

    area_km2: float
    geometry: Polygon | MultiPolygon

    reachable_edges: tuple[ReachableEdge, ...]


class IsochroneService:
    """Generate isochrones from network accessibility results."""

    def __init__(
        self,
        graph: nx.MultiDiGraph,
        hull_ratio: float = 0.25,
        buffer_m: float = 50
    ):

        if not graph.is_directed() or not graph.is_multigraph():
            raise ValueError("Expected a directed multigraph")

        if not 0 <= hull_ratio <= 1:
            raise ValueError("Invalid concave hull ratio")

        if not math.isfinite(buffer_m) or buffer_m <= 0:
            raise ValueError("Invalid buffer distance")

        self.graph = graph
        self.hull_ratio = hull_ratio
        self.buffer_m = buffer_m

        self.to_metric = Transformer.from_crs(
            "EPSG:4326",
            "EPSG:2180",
            always_xy=True
        )

        self.to_geographic = Transformer.from_crs(
            "EPSG:2180",
            "EPSG:4326",
            always_xy=True
        )

        # Cache projected edge geometries
        self._geometry_cache = {}

    def _node_coordinates(self, node_id):

        node = self.graph.nodes[node_id]

        return float(node["x"]), float(node["y"])

    def _metric_edge(self, u, v, key):

        edge_id = (u, v, key)

        if edge_id in self._geometry_cache:
            return self._geometry_cache[edge_id]

        edge = self.graph.edges[u, v, key]

        coordinates = [
            (float(c[0]), float(c[1]))
            for c in edge["geometry"].coords
        ]

        start = self._node_coordinates(u)
        end = self._node_coordinates(v)

        # Ensure geometry follows the original u -> v direction
        forward_error = (
            math.dist(coordinates[0], start)
            + math.dist(coordinates[-1], end)
        )

        reverse_error = (
            math.dist(coordinates[-1], start)
            + math.dist(coordinates[0], end)
        )

        if reverse_error < forward_error:
            coordinates.reverse()

        tolerance = 1e-7

        if (
            math.dist(coordinates[0], start) > tolerance
            or math.dist(coordinates[-1], end) > tolerance
        ):
            raise ValueError(
                f"Edge geometry mismatch: {u}, {v}, {key}"
            )

        coordinates[0] = start
        coordinates[-1] = end

        line = LineString(coordinates)

        metric_line = transform(
            self.to_metric.transform,
            line
        )

        if metric_line.is_empty or metric_line.length <= 0:
            raise ValueError(
                f"Invalid edge geometry: {edge_id}"
            )

        self._geometry_cache[edge_id] = metric_line

        return metric_line

    def _reachable_segments(
        self,
        accessibility: AccessibilityResult
    ):

        for node_id, travel_time in sorted(
            accessibility.travel_times.items()
        ):

            remaining_time = (
                accessibility.cutoff_s - travel_time
            )

            if remaining_time <= 0:
                continue

            if accessibility.direction == "outbound":

                edges = self.graph.out_edges(
                    node_id,
                    keys=True,
                    data=True
                )

            else:

                edges = self.graph.in_edges(
                    node_id,
                    keys=True,
                    data=True
                )

            for u, v, key, attributes in edges:

                edge_cost = attributes["travel_time_s"]

                if (
                    not math.isfinite(edge_cost)
                    or edge_cost <= 0
                ):
                    raise ValueError("Invalid edge cost")

                fraction = min(
                    1.0,
                    remaining_time / edge_cost
                )

                if fraction <= 0:
                    continue

                line = self._metric_edge(u, v, key)

                if fraction == 1.0:

                    segment = line

                elif accessibility.direction == "outbound":

                    segment = substring(
                        line,
                        start_dist=0,
                        end_dist=fraction,
                        normalized=True
                    )

                else:

                    segment = substring(
                        line,
                        start_dist=1 - fraction,
                        end_dist=1,
                        normalized=True
                    )

                if (
                    segment.geom_type != "LineString"
                    or segment.length <= 0
                ):
                    continue

                yield ReachableEdge(
                    u=u,
                    v=v,
                    key=key,
                    fraction=fraction,
                    geometry=segment
                )

    def generate_isochrone(
        self,
        accessibility: AccessibilityResult
    ) -> IsochroneResult:

        if (
            accessibility.snapshot_id
            != self.graph.graph["snapshot_id"]
        ):
            raise ValueError("Dataset snapshot mismatch")

        if accessibility.direction not in (
            "inbound",
            "outbound"
        ):
            raise ValueError("Invalid accessibility direction")

        if accessibility.reference_node not in self.graph:
            raise ValueError("Unknown reference node")

        # 1. Extract reachable directed edge segments
        metric_segments = tuple(
            self._reachable_segments(accessibility)
        )

        # 2. Include the reference location and reachable nodes
        node_points = [
            Point(
                self.to_metric.transform(
                    *self._node_coordinates(node_id)
                )
            )
            for node_id in accessibility.travel_times
        ]

        metric_lines = [
            edge.geometry
            for edge in metric_segments
        ]

        # 3. Collect unique geometry vertices
        coordinates = get_coordinates(
            node_points + metric_lines
        )

        coordinates = np.unique(
            coordinates,
            axis=0
        )

        points = MultiPoint(coordinates)

        # 4. Generate approximate concave hull
        hull = concave_hull(
            points,
            ratio=self.hull_ratio,
            allow_holes=False
        )

        # 5. Buffer the hull and preserve road segments
        # that extend outside the hull
        prepared_hull = prep(hull)

        polygon_parts = [
            hull.buffer(self.buffer_m)
        ]

        for line in metric_lines:

            if not prepared_hull.covers(line):

                polygon_parts.append(
                    line.buffer(self.buffer_m)
                )

        polygon = union_all(polygon_parts)

        # 6. Validate the output polygon
        if (
            polygon.is_empty
            or not polygon.is_valid
            or polygon.geom_type not in (
                "Polygon",
                "MultiPolygon"
            )
        ):
            raise ValueError("Invalid isochrone polygon")

        area_km2 = polygon.area / 1_000_000

        # 7. Convert output geometries to WGS84
        geographic_polygon = transform(
            self.to_geographic.transform,
            polygon
        )

        geographic_segments = tuple(
            ReachableEdge(
                u=edge.u,
                v=edge.v,
                key=edge.key,
                fraction=edge.fraction,
                geometry=transform(
                    self.to_geographic.transform,
                    edge.geometry
                )
            )
            for edge in metric_segments
        )

        full_edges = sum(
            edge.fraction == 1.0
            for edge in metric_segments
        )

        partial_edges = len(metric_segments) - full_edges

        return IsochroneResult(
            snapshot_id=accessibility.snapshot_id,
            reference_node=accessibility.reference_node,
            direction=accessibility.direction,
            cutoff_s=accessibility.cutoff_s,
            reachable_node_count=(
                accessibility.reachable_node_count
            ),
            full_edge_count=full_edges,
            partial_edge_count=partial_edges,
            area_km2=area_km2,
            geometry=geographic_polygon,
            reachable_edges=geographic_segments
        )
