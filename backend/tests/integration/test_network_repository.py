from pathlib import Path
from uuid import UUID
import math

import networkx as nx
import osmnx as ox
import pytest

from backend.app.repositories.network_repository import (
    NetworkRepository
)


ROOT = Path(__file__).resolve().parents[3]

SNAPSHOT_ID = UUID(
    "94852227-18a3-4a53-a532-125ce034d984"
)


@pytest.fixture(scope="module")
def graphs():

    original = ox.load_graphml(
        ROOT / "data/processed/road_network.graphml"
    )

    reconstructed = NetworkRepository().load_graph(
        SNAPSHOT_ID
    )

    return original, reconstructed


def test_node_identifiers(graphs):

    original, reconstructed = graphs

    assert set(original.nodes) == set(reconstructed.nodes)


def test_edge_identifiers(graphs):

    original, reconstructed = graphs

    assert set(
        original.edges(keys=True)
    ) == set(
        reconstructed.edges(keys=True)
    )


def test_node_coordinates(graphs):

    original, reconstructed = graphs

    for node_id in original.nodes:

        expected = original.nodes[node_id]
        actual = reconstructed.nodes[node_id]

        assert math.isclose(
            expected["x"], actual["x"],
            rel_tol=0, abs_tol=1e-9
        )

        assert math.isclose(
            expected["y"], actual["y"],
            rel_tol=0, abs_tol=1e-9
        )


def test_edge_weights(graphs):

    original, reconstructed = graphs

    for u, v, key, expected in original.edges(
        keys=True, data=True
    ):

        actual = reconstructed.edges[u, v, key]

        for original_name, database_name in [
            ("length", "length_m"),
            ("speed_kph", "speed_kph"),
            ("travel_time", "travel_time_s")
        ]:

            assert math.isclose(
                float(expected[original_name]),
                float(actual[database_name]),
                rel_tol=1e-9,
                abs_tol=1e-6
            )


def test_edge_geometries(graphs):

    original, reconstructed = graphs

    original_edges = ox.convert.graph_to_gdfs(
        original,
        nodes=False,
        edges=True,
        fill_edge_geometry=True
    )

    for edge_id, row in original_edges.iterrows():

        expected = row.geometry

        actual = reconstructed.edges[
            edge_id
        ]["geometry"]

        assert expected.equals_exact(
            actual, tolerance=1e-9
        ), f"Geometry mismatch: {edge_id}"


def test_network_connectivity(graphs):

    original, reconstructed = graphs

    assert (
        nx.number_weakly_connected_components(original)
        == nx.number_weakly_connected_components(reconstructed)
    )

    assert (
        nx.number_strongly_connected_components(original)
        == nx.number_strongly_connected_components(reconstructed)
    )
