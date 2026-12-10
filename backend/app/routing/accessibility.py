from dataclasses import dataclass
from typing import Literal, Mapping
from types import MappingProxyType
import math

import networkx as nx


Direction = Literal["inbound", "outbound"]


@dataclass(frozen=True)
class AccessibilityResult:
    """Result of a time-based network accessibility analysis."""

    snapshot_id: str
    reference_node: int
    direction: Direction
    cutoff_s: float

    travel_times: Mapping[int, float]

    @property
    def reachable_node_count(self) -> int:
        return len(self.travel_times)


class AccessibilityService:
    """Calculate inbound and outbound network accessibility."""

    MIN_CUTOFF_S = 60
    MAX_CUTOFF_S = 1800

    def __init__(self, graph: nx.MultiDiGraph):

        if not graph.is_directed():
            raise ValueError("Graph must be directed")

        if not graph.is_multigraph():
            raise ValueError("Graph must be a multigraph")

        if graph.number_of_nodes() == 0:
            raise ValueError("Graph is empty")

        # Validate travel costs once during initialisation
        for u, v, key, attributes in graph.edges(
            keys=True,
            data=True
        ):

            cost = attributes.get("travel_time_s")

            if (
                cost is None
                or not math.isfinite(cost)
                or cost <= 0
            ):
                raise ValueError(
                    f"Invalid travel cost: {u}, {v}, {key}"
                )

        self.graph = graph

        # Create a reversed graph view
        self.reverse_graph = graph.reverse(copy=False)

    def calculate_accessibility(
        self,
        reference_node: int,
        cutoff_s: float = 900,
        direction: Direction = "inbound"
    ) -> AccessibilityResult:

        # Validate reference node
        if reference_node not in self.graph:
            raise ValueError("Reference node does not exist")

        # Validate travel time threshold
        if (
            not math.isfinite(cutoff_s)
            or not self.MIN_CUTOFF_S
                <= cutoff_s
                <= self.MAX_CUTOFF_S
        ):
            raise ValueError(
                "Travel time must be between "
                "60 and 1800 seconds"
            )

        # Select analysis direction
        if direction == "inbound":
            search_graph = self.reverse_graph

        elif direction == "outbound":
            search_graph = self.graph

        else:
            raise ValueError("Unknown accessibility direction")

        # Calculate minimum travel times
        travel_times = nx.single_source_dijkstra_path_length(
            search_graph,
            source=reference_node,
            cutoff=cutoff_s,
            weight="travel_time_s"
        )

        # Verify reference node cost
        if travel_times.get(reference_node) != 0:
            raise RuntimeError("Invalid reference node cost")

        # Protect results against accidental modifications
        travel_times = MappingProxyType(travel_times)

        return AccessibilityResult(
            snapshot_id=self.graph.graph["snapshot_id"],
            reference_node=reference_node,
            direction=direction,
            cutoff_s=float(cutoff_s),
            travel_times=travel_times
        )
