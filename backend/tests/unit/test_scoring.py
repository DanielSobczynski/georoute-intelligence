import pytest
from backend.app.analytics.scoring import CandidateMetrics, ScoringDataError, rank_candidates


def test_default_ranking():
    metrics = [CandidateMetrics('A', 804354, 9.28*60, 115),
               CandidateMetrics('B', 893806, 9.16*60, 122),
               CandidateMetrics('C', 825838, 8.97*60, 117)]
    result = rank_candidates(metrics, {'accessible_population': 60, 'mean_travel_time': 40}, 900)
    assert [r.candidate_id for r in result.results] == ['B', 'C', 'A']
    assert result.normalised_weights == pytest.approx({'accessible_population': .6, 'mean_travel_time': .4, 'competitor_count': 0})
    assert all('competitor_count' not in r.criterion_scores for r in result.results)


def test_competition_changes_ranking():
    metrics = [CandidateMetrics('A', 804354, 9.28*60, 115),
               CandidateMetrics('B', 893806, 9.16*60, 122),
               CandidateMetrics('C', 825838, 8.97*60, 117)]
    result = rank_candidates(metrics, {'accessible_population': 50, 'mean_travel_time': 50, 'competitor_count': 50}, 900)
    assert [r.candidate_id for r in result.results] == ['C', 'B', 'A']


def test_ties_and_stable_order():
    result = rank_candidates([CandidateMetrics('B', 20, 100), CandidateMetrics('A', 20, 100), CandidateMetrics('C', 10, 200)], {'accessible_population': 1}, 300)
    assert [(r.candidate_id, r.rank, r.score) for r in result.results] == [('A',1,100),('B',1,100),('C',3,0)]


def test_equal_values():
    result = rank_candidates([CandidateMetrics('A', 20, 100), CandidateMetrics('B', 20, 100)], {'accessible_population': 1, 'mean_travel_time': 1}, 300)
    assert [(r.rank, r.score) for r in result.results] == [(1,50),(1,50)]


def test_zero_population_penalty():
    result = rank_candidates([CandidateMetrics('A',0,None),CandidateMetrics('B',100,90)], {'mean_travel_time': 1}, 300)
    assert result.results[-1].score == 0
    assert result.results[-1].zero_population_penalty


def test_missing_required_metric():
    with pytest.raises(ScoringDataError):
        rank_candidates([CandidateMetrics('A',20,None),CandidateMetrics('B',100,90)], {'accessible_population': 1}, 300)


def test_missing_competition_not_zero():
    metrics = [CandidateMetrics('A',20,90,None),CandidateMetrics('B',100,90,0)]
    with pytest.raises(ScoringDataError):
        rank_candidates(metrics, {'accessible_population': 1,'competitor_count': 1}, 300)
    assert len(rank_candidates(metrics, {'accessible_population': 1}, 300).results)==2


@pytest.mark.parametrize('weights', [{}, {'competitor_count': 1}, {'accessible_population': -1}, {'mean_travel_time': float('nan')}, {'mean_travel_time': 1, 'unknown': 1}])
def test_invalid_weights(weights):
    with pytest.raises(ValueError):
        rank_candidates([CandidateMetrics('A',20,100), CandidateMetrics('B',30,100)], weights, 300)
