import networkx as nx
import pytest

from shapely.geometry import LineString, Point

from backend.app.routing.accessibility import (
    AccessibilityService
)

from backend.app.routing.isochrones import (
    IsochroneService
)


@pytest.fixture
def graph():

    graph = nx.MultiDiGraph()
    graph.graph["snapshot_id"] = "test-snapshot"

    graph.add_node(
        1,
        x=19.90,
        y=50.06
    )

    graph.add_node(
        2,
        x=19.91,
        y=50.06
    )

    graph.add_node(
        3,
        x=19.92,
        y=50.06
    )

    graph.add_edge(
        1, 2,
        key=0,
        travel_time_s=120,
        geometry=LineString([
            (19.90, 50.06),
            (19.91, 50.06)
        ])
    )

    graph.add_edge(
        2, 3,
        key=0,
        travel_time_s=120,
        geometry=LineString([
            (19.91, 50.06),
            (19.92, 50.06)
        ])
    )

    return graph


def test_outbound_partial_edge(graph):

    accessibility = AccessibilityService(graph)
    isochrones = IsochroneService(graph)

    result = isochrones.generate_isochrone(
        accessibility.calculate_accessibility(
            reference_node=1,
            cutoff_s=180,
            direction="outbound"
        )
    )

    assert result.full_edge_count == 1
    assert result.partial_edge_count == 1

    partial = next(
        edge for edge in result.reachable_edges
        if edge.fraction < 1
    )

    assert (partial.u, partial.v) == (2, 3)
    assert partial.fraction == pytest.approx(0.5)

    assert partial.geometry.coords[0][0] == (
        pytest.approx(19.91, abs=1e-7)
    )

    assert partial.geometry.coords[-1][0] == (
        pytest.approx(19.915, abs=1e-6)
    )


def test_inbound_partial_edge(graph):

    accessibility = AccessibilityService(graph)
    isochrones = IsochroneService(graph)

    result = isochrones.generate_isochrone(
        accessibility.calculate_accessibility(
            reference_node=3,
            cutoff_s=180,
            direction="inbound"
        )
    )

    assert result.full_edge_count == 1
    assert result.partial_edge_count == 1

    partial = next(
        edge for edge in result.reachable_edges
        if edge.fraction < 1
    )

    assert (partial.u, partial.v) == (1, 2)
    assert partial.fraction == pytest.approx(0.5)

    assert partial.geometry.coords[0][0] == (
        pytest.approx(19.905, abs=1e-6)
    )

    assert partial.geometry.coords[-1][0] == (
        pytest.approx(19.91, abs=1e-7)
    )


def test_valid_polygon(graph):

    accessibility = AccessibilityService(graph)
    isochrones = IsochroneService(graph)

    result = isochrones.generate_isochrone(
        accessibility.calculate_accessibility(
            reference_node=1,
            cutoff_s=180,
            direction="outbound"
        )
    )

    assert result.geometry.is_valid
    assert not result.geometry.is_empty
    assert result.area_km2 > 0

    assert result.geometry.covers(
        Point(19.90, 50.06)
    )


def test_isolated_node(graph):

    graph.add_node(
        4,
        x=19.95,
        y=50.06
    )

    accessibility = AccessibilityService(graph)
    isochrones = IsochroneService(graph)

    result = isochrones.generate_isochrone(
        accessibility.calculate_accessibility(
            reference_node=4,
            cutoff_s=300,
            direction="outbound"
        )
    )

    assert result.reachable_node_count == 1
    assert result.full_edge_count == 0
    assert result.partial_edge_count == 0
    assert result.geometry.is_valid
    assert result.area_km2 > 0


def test_snapshot_mismatch(graph):

    accessibility = AccessibilityService(graph)

    result = accessibility.calculate_accessibility(
        reference_node=1,
        cutoff_s=180,
        direction="outbound"
    )

    another_graph = graph.copy()
    another_graph.graph["snapshot_id"] = "another-snapshot"

    isochrones = IsochroneService(another_graph)

    with pytest.raises(ValueError, match="snapshot mismatch"):

        isochrones.generate_isochrone(result)
