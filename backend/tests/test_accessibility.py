import networkx as nx
import pytest

from backend.app.routing.accessibility import (
    AccessibilityService
)


@pytest.fixture
def graph():

    graph = nx.MultiDiGraph()
    graph.graph["snapshot_id"] = "test-snapshot"

    graph.add_edge(1, 2, travel_time_s=60)
    graph.add_edge(1, 2, travel_time_s=90)
    graph.add_edge(2, 3, travel_time_s=120)

    graph.add_node(4)

    return graph


def test_outbound_accessibility(graph):

    service = AccessibilityService(graph)

    result = service.calculate_accessibility(
        reference_node=2,
        cutoff_s=180,
        direction="outbound"
    )

    assert result.travel_times == {
        2: 0,
        3: 120
    }


def test_inbound_accessibility(graph):

    service = AccessibilityService(graph)

    result = service.calculate_accessibility(
        reference_node=2,
        cutoff_s=180,
        direction="inbound"
    )

    assert result.travel_times == {
        2: 0,
        1: 60
    }


def test_cutoff_boundary(graph):

    service = AccessibilityService(graph)

    result = service.calculate_accessibility(
        reference_node=1,
        cutoff_s=180,
        direction="outbound"
    )

    assert result.travel_times[3] == 180
    assert 4 not in result.travel_times


def test_cutoff_exclusion(graph):

    service = AccessibilityService(graph)

    result = service.calculate_accessibility(
        reference_node=1,
        cutoff_s=179,
        direction="outbound"
    )

    assert 3 not in result.travel_times


@pytest.mark.parametrize(
    "cutoff",
    [0, -100, 59, 1801, float("nan")]
)
def test_invalid_cutoff(graph, cutoff):

    service = AccessibilityService(graph)

    with pytest.raises(ValueError):

        service.calculate_accessibility(
            reference_node=2,
            cutoff_s=cutoff
        )


def test_invalid_direction(graph):

    service = AccessibilityService(graph)

    with pytest.raises(ValueError):

        service.calculate_accessibility(
            reference_node=2,
            direction="unknown"
        )


def test_unknown_node(graph):

    service = AccessibilityService(graph)

    with pytest.raises(ValueError):

        service.calculate_accessibility(
            reference_node=999
        )
