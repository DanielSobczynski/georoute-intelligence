import networkx as nx
import pytest

from shapely.geometry import box

from backend.app.routing.snapping import (
    SnappingService
)


@pytest.fixture
def service():

    graph = nx.MultiDiGraph()

    graph.graph["study_area_wkt"] = box(
        19.8, 50.0, 20.1, 50.15
    ).wkt

    graph.graph["coverage_wkt"] = box(
        19.7, 49.9, 20.2, 50.2
    ).wkt

    graph.add_node(1, x=19.90, y=50.06)
    graph.add_node(2, x=19.91, y=50.06)

    # Identical coordinates: deterministic tie-breaking
    graph.add_node(3, x=19.90, y=50.06)

    return SnappingService(graph)


def test_exact_match(service):

    result = service.snap(19.90, 50.06)

    assert result.node_id == 1
    assert result.status == "matched"
    assert result.snap_distance_m == pytest.approx(0)


def test_nearest_node(service):

    result = service.snap(19.9101, 50.06)

    assert result.node_id == 2
    assert result.status == "matched"


def test_unmatched_location(service):

    result = service.snap(19.98, 50.06)

    assert result.node_id is None
    assert result.status == "unmatched"
    assert result.snap_distance_m > 250
    assert result.snapped_coordinates is None


def test_outside_study_area(service):

    with pytest.raises(
        ValueError, match="outside study_area"
    ):

        service.snap(21.01, 52.23)


def test_analytical_extent(service):

    result = service.snap(
        19.75,
        50.06,
        area="analytical_extent"
    )

    assert result.status == "unmatched"


@pytest.mark.parametrize(
    "longitude,latitude",
    [
        (181, 50),
        (19.9, 91),
        (float("nan"), 50),
        (19.9, float("inf"))
    ]
)
def test_invalid_coordinates(
    service, longitude, latitude
):

    with pytest.raises(ValueError):

        service.snap(longitude, latitude)


@pytest.mark.parametrize(
    "tolerance",
    [-1, float("nan"), float("inf")]
)
def test_invalid_tolerance(service, tolerance):

    with pytest.raises(ValueError):

        service.snap(
            19.90,
            50.06,
            max_distance_m=tolerance
        )


def test_invalid_area(service):

    with pytest.raises(ValueError):

        service.snap(
            19.90,
            50.06,
            area="unknown"
        )
