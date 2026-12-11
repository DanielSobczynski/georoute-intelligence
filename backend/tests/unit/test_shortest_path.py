import networkx as nx
import pytest

from shapely.geometry import LineString

from backend.app.routing.shortest_path import (
    RouteService,
    NoRouteError
)


@pytest.fixture
def graph():

    graph = nx.MultiDiGraph()
    graph.graph["snapshot_id"] = "test-snapshot"

    coordinates = {
        1: (19.90, 50.06),
        2: (19.91, 50.06),
        3: (19.92, 50.06),
        4: (19.93, 50.06)
    }

    for node_id, (x, y) in coordinates.items():

        graph.add_node(node_id, x=x, y=y)

    def add_edge(u, v, key, length, time, reverse=False):

        coords = [coordinates[u], coordinates[v]]

        if reverse:
            coords.reverse()

        graph.add_edge(
            u, v,
            key=key,
            length_m=length,
            travel_time_s=time,
            geometry=LineString(coords)
        )

    add_edge(1, 2, 0, 100, 20)
    add_edge(1, 2, 1, 150, 10, reverse=True)
    add_edge(1, 2, 2, 160, 10)

    add_edge(2, 3, 0, 100, 20)
    add_edge(1, 3, 0, 260, 15)

    return graph


def test_shortest_path(graph):

    result = RouteService(graph).calculate_route(
        1, 3, optimisation="distance"
    )

    assert result.node_path == (1, 2, 3)
    assert result.distance_m == 200
    assert result.travel_time_s == 40


def test_fastest_path(graph):

    result = RouteService(graph).calculate_route(
        1, 3, optimisation="time"
    )

    assert result.node_path == (1, 3)
    assert result.distance_m == 260
    assert result.travel_time_s == 15


def test_parallel_edge_selection(graph):

    result = RouteService(graph).calculate_route(
        1, 2, optimisation="time"
    )

    assert result.edge_path == ((1, 2, 1),)
    assert result.travel_time_s == 10


def test_reversed_geometry(graph):

    result = RouteService(graph).calculate_route(
        1, 2, optimisation="time"
    )

    assert result.geometry.coords[0] == (19.90, 50.06)
    assert result.geometry.coords[-1] == (19.91, 50.06)


def test_geometry_continuity(graph):

    result = RouteService(graph).calculate_route(
        1, 3, optimisation="distance"
    )

    assert list(result.geometry.coords) == [
        (19.90, 50.06),
        (19.91, 50.06),
        (19.92, 50.06)
    ]


def test_same_node(graph):

    result = RouteService(graph).calculate_route(1, 1)

    assert result.distance_m == 0
    assert result.travel_time_s == 0
    assert result.node_path == (1,)
    assert result.edge_path == ()
    assert result.geometry.geom_type == "Point"


@pytest.mark.parametrize(
    "origin,destination",
    [(3, 1), (1, 4)]
)
def test_no_route(graph, origin, destination):

    with pytest.raises(NoRouteError):

        RouteService(graph).calculate_route(
            origin, destination
        )


@pytest.mark.parametrize(
    "origin,destination",
    [(999, 1), (1, 999)]
)
def test_unknown_node(graph, origin, destination):

    with pytest.raises(ValueError):

        RouteService(graph).calculate_route(
            origin, destination
        )


def test_invalid_optimisation(graph):

    with pytest.raises(ValueError):

        RouteService(graph).calculate_route(
            1, 3, optimisation="unknown"
        )
