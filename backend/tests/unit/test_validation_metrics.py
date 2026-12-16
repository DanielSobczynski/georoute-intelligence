import pytest
from backend.examples.api_performance_demo import percentile, stats
from backend.examples.travel_time_validation import error_metrics

def test_percentile_interpolation():
    assert percentile([100,0],95)==pytest.approx(95)

def test_stats():
    assert stats([3,1,2])==dict(samples=3,min_ms=1,median_ms=2,p95_ms=pytest.approx(2.9),max_ms=3)

def test_signed_and_absolute_error():
    result=error_metrics([(80,100),(240,200)])
    assert result['mean_signed_error_s']==10
    assert result['mae_s']==30
    assert result['rmse_s']==pytest.approx(1000**.5)
    assert result['mape_pct']==pytest.approx(20)
    assert result['median_model_reference_ratio']==pytest.approx(1)
