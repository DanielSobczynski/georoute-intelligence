from dataclasses import replace

import pytest

from backend.app.repositories.market_repository import (
    DemandPoint,
    Competitor,
    MarketData
)

from backend.app.routing.accessibility import (
    AccessibilityResult
)

from backend.app.analytics.population import (
    PopulationAnalytics
)

from backend.app.analytics.competition import (
    CompetitionAnalytics
)


@pytest.fixture
def market_data():

    return MarketData(
        snapshot_id="test-snapshot",

        demand_points=(
            DemandPoint(1, 10, 100),
            DemandPoint(2, 10, 50),
            DemandPoint(3, 20, 200),
            DemandPoint(4, 30, 400),
            DemandPoint(5, None, 250)
        ),

        competitors=(
            Competitor("a", 10, "Fitness A"),
            Competitor("b", 20, "Fitness B"),
            Competitor("c", 20, "Fitness C"),
            Competitor("d", 30, "Fitness D"),
            Competitor("e", None, "Fitness E")
        )
    )


@pytest.fixture
def accessibility():

    return AccessibilityResult(
        snapshot_id="test-snapshot",
        reference_node=10,
        direction="inbound",
        cutoff_s=300,
        travel_times={
            10: 0.0,
            20: 120.0
        }
    )


def test_accessible_population(
    market_data, accessibility
):

    analytics = PopulationAnalytics(market_data)

    result = analytics.analyse(accessibility)

    assert result.accessible_population == 350
    assert result.accessible_demand_points == 3


def test_weighted_mean_travel_time(
    market_data, accessibility
):

    analytics = PopulationAnalytics(market_data)

    result = analytics.analyse(accessibility)

    expected = (
        150 * 0 + 200 * 120
    ) / 350

    assert result.mean_travel_time_s == (
        pytest.approx(expected)
    )


def test_population_coverage(
    market_data, accessibility
):

    analytics = PopulationAnalytics(market_data)

    result = analytics.analyse(accessibility)

    assert result.total_population == 1000
    assert result.matched_population == 750
    assert result.population_coverage_pct == 75


def test_zero_accessible_population(
    market_data, accessibility
):

    analytics = PopulationAnalytics(market_data)

    empty_accessibility = replace(
        accessibility,
        reference_node=99,
        travel_times={99: 0.0}
    )

    result = analytics.analyse(
        empty_accessibility
    )

    assert result.accessible_population == 0
    assert result.mean_travel_time_s is None


def test_accessible_competitors(
    market_data, accessibility
):

    analytics = CompetitionAnalytics(market_data)

    result = analytics.analyse(accessibility)

    assert result.competitor_count == 3

    assert [
        c.poi_id for c in result.competitors
    ] == ["a", "b", "c"]


def test_competitor_coverage(
    market_data, accessibility
):

    analytics = CompetitionAnalytics(market_data)

    result = analytics.analyse(accessibility)

    assert result.total_competitors == 5
    assert result.matched_competitors == 4
    assert result.competitor_coverage_pct == 80


def test_zero_accessible_competitors(
    market_data, accessibility
):

    analytics = CompetitionAnalytics(market_data)

    empty_accessibility = replace(
        accessibility,
        reference_node=99,
        travel_times={99: 0.0}
    )

    result = analytics.analyse(
        empty_accessibility
    )

    assert result.competitor_count == 0
    assert result.competitors == ()


@pytest.mark.parametrize(
    "analytics_class",
    [PopulationAnalytics, CompetitionAnalytics]
)
def test_snapshot_mismatch(
    market_data,
    accessibility,
    analytics_class
):

    analytics = analytics_class(market_data)

    invalid_accessibility = replace(
        accessibility,
        snapshot_id="another-snapshot"
    )

    with pytest.raises(
        ValueError,
        match="snapshot mismatch"
    ):

        analytics.analyse(invalid_accessibility)
