from dataclasses import dataclass
import math

import networkx as nx
import numpy as np

from scipy.spatial import cKDTree
from pyproj import Transformer
from shapely import from_wkt
from shapely.geometry import Point


@dataclass(frozen=True)
class SnapResult:
    """Result of a point-to-network association."""

    node_id: int | None
    snap_distance_m: float
    status: str
    snapped_coordinates: tuple[float, float] | None


class SnappingService:
    """Associate geographic coordinates with road nodes."""

    def __init__(
        self,
        graph: nx.MultiDiGraph
    ):

        if graph.number_of_nodes() == 0:
            raise ValueError("Graph is empty")

        self.graph = graph

        self.study_area = from_wkt(
            graph.graph["study_area_wkt"]
        )

        self.analytical_extent = from_wkt(
            graph.graph["coverage_wkt"]
        )

        # Coordinate transformation: WGS84 to PL-1992
        self.transformer = Transformer.from_crs(
            "EPSG:4326",
            "EPSG:2180",
            always_xy=True
        )

        # Preserve deterministic node ordering
        self.node_ids = np.array(
            sorted(graph.nodes),
            dtype=np.int64
        )

        longitude = np.array([
            graph.nodes[node_id]["x"]
            for node_id in self.node_ids
        ])

        latitude = np.array([
            graph.nodes[node_id]["y"]
            for node_id in self.node_ids
        ])

        x, y = self.transformer.transform(
            longitude,
            latitude
        )

        self.coordinates = np.column_stack([x, y])

        # Build the spatial index only once
        self.tree = cKDTree(self.coordinates)

    def snap(
        self,
        longitude: float,
        latitude: float,
        max_distance_m: float = 250,
        area: str = "study_area"
    ) -> SnapResult:

        # Validate input coordinates
        if not (
            math.isfinite(longitude)
            and math.isfinite(latitude)
            and -180 <= longitude <= 180
            and -90 <= latitude <= 90
        ):
            raise ValueError("Invalid coordinates")

        if (
            not math.isfinite(max_distance_m)
            or max_distance_m < 0
        ):
            raise ValueError("Invalid snapping tolerance")

        # Select the permitted geographical extent
        if area == "study_area":
            boundary = self.study_area

        elif area == "analytical_extent":
            boundary = self.analytical_extent

        else:
            raise ValueError("Unknown area type")

        # Validate geographical coverage
        point = Point(longitude, latitude)

        if not boundary.covers(point):
            raise ValueError(
                f"Location outside {area}"
            )

        # Transform input coordinates
        x, y = self.transformer.transform(
            longitude,
            latitude
        )

        # Find nearest node
        distance, index = self.tree.query(
            [x, y],
            k=1
        )

        distance = float(distance)

        # Resolve equal-distance nodes consistently
        candidates = self.tree.query_ball_point(
            [x, y],
            r=distance + 1e-8
        )

        if len(candidates) > 1:

            index = min(
                candidates,
                key=lambda i: (
                    math.hypot(
                        self.coordinates[i][0] - x,
                        self.coordinates[i][1] - y
                    ),
                    int(self.node_ids[i])
                )
            )

            distance = math.hypot(
                self.coordinates[index][0] - x,
                self.coordinates[index][1] - y
            )

        # Reject locations beyond snapping tolerance
        if distance > max_distance_m:

            return SnapResult(
                node_id=None,
                snap_distance_m=distance,
                status="unmatched",
                snapped_coordinates=None
            )

        node_id = int(self.node_ids[index])
        node = self.graph.nodes[node_id]

        return SnapResult(
            node_id=node_id,
            snap_distance_m=distance,
            status="matched",
            snapped_coordinates=(
                float(node["x"]),
                float(node["y"])
            )
        )


if __name__ == "__main__":

    from time import perf_counter
    from dataclasses import asdict
    import json

    from backend.app.repositories.network_repository import (
        NetworkRepository
    )

    repository = NetworkRepository()
    graph = repository.load_graph()

    started = perf_counter()

    service = SnappingService(graph)

    print(
        f"\nSpatial index built in "
        f"{perf_counter() - started:.4f} s"
    )

    test_locations = [
        ("City centre", 19.9372, 50.0617),
        ("Western Krakow", 19.9100, 50.0600),
        ("Southern Krakow", 19.9300, 50.0200),
        ("Nowa Huta", 20.0370, 50.0720),
        ("Outside study area", 21.0122, 52.2297)
    ]

    for name, longitude, latitude in test_locations:

        print(f"\n--- {name} ---")

        started = perf_counter()

        try:

            result = service.snap(
                longitude,
                latitude
            )

            print(
                json.dumps(
                    asdict(result),
                    indent=4
                )
            )

        except ValueError as error:
            print(f"Validation error: {error}")

        elapsed_ms = (
            perf_counter() - started
        ) * 1000

        print(
            f"Processing time: {elapsed_ms:.3f} ms"
        )
