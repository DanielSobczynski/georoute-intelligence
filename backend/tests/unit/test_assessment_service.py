"""Orchestration tests with synthetic services; no PostGIS connection."""
from types import SimpleNamespace as NS
from unittest.mock import Mock
import json
import pytest
from shapely.geometry import box
from backend.app.schemas.assessment import AssessmentRequest
from backend.app.services.assessment import AssessmentService, InvalidLocationError
from backend.app.services.metadata import MVP_SNAPSHOT


def request_data(same=False):
    return AssessmentRequest.model_validate({'candidates': [
        {'id':'A','name':'A','coordinates':[19.91,50.06]},
        {'id':'B','name':'B','coordinates':[19.91 if same else 19.93,50.06]}],
        'travel_time_s':900,'weights':{'accessible_population':60,'mean_travel_time':40}})


@pytest.fixture
def runtime():
    rt=NS(snapshot_id=MVP_SNAPSHOT,graph=NS(graph={'status':'validated_with_warnings'}),settings=NS(snapping_tolerance_m=250.0))
    rt.snapping=NS(snap=Mock(side_effect=lambda lon,lat,**kw: NS(node_id=1 if lon==19.91 else 2, snapped_coordinates=(lon,lat),snap_distance_m=0.0)))
    rt.accessibility=NS(calculate_accessibility=Mock(side_effect=lambda **kw: NS(reference_node=kw['reference_node'])))
    rt.population=NS(total_population=1000,matched_population=900,analyse=Mock(side_effect=lambda a: NS(accessible_population=100*a.reference_node,mean_travel_time_s=200/a.reference_node)))
    rt.competition=NS(total_competitors=3,matched_competitors=2,analyse=Mock(return_value=NS(competitor_count=1)))
    rt.isochrones=NS(generate_isochrone=Mock(return_value=NS(full_edge_count=1,partial_edge_count=0,geometry=box(19.9,50.0,20.0,50.1))))
    return rt


def test_complete_response(runtime):
    response=AssessmentService(runtime).assess(request_data())
    assert [r.candidate.id for r in response.results]==['B','A']
    data=json.loads(response.model_dump_json())
    assert data['metadata']['snapshot_id']==MVP_SNAPSHOT
    assert data['results'][0]['accessibility_geometry']['type']=='Polygon'
    assert data['metadata']['sources'][0]['acquired_on'] is None


def test_same_node_reuse(runtime):
    result=AssessmentService(runtime).assess(request_data(same=True))
    assert runtime.accessibility.calculate_accessibility.call_count==1
    assert runtime.isochrones.generate_isochrone.call_count==1
    assert [r.rank for r in result.results]==[1,1]


def test_unmatched_no_partial_result(runtime):
    runtime.snapping.snap.side_effect=[NS(node_id=1,snapped_coordinates=(19.91,50.06),snap_distance_m=0),NS(node_id=None,snapped_coordinates=None,snap_distance_m=300)]
    with pytest.raises(InvalidLocationError,match='Candidate B'):
        AssessmentService(runtime).assess(request_data())
    runtime.accessibility.calculate_accessibility.assert_not_called()
    runtime.isochrones.generate_isochrone.assert_not_called()


def test_point_fallback(runtime):
    runtime.isochrones.generate_isochrone.return_value=NS(full_edge_count=0,partial_edge_count=0)
    result=AssessmentService(runtime).assess(request_data())
    assert all(r.accessibility_geometry.type=='Point' for r in result.results)


def test_zero_population_warning(runtime):
    runtime.population.analyse.side_effect=lambda a: NS(accessible_population=0,mean_travel_time_s=None) if a.reference_node==1 else NS(accessible_population=200,mean_travel_time_s=100)
    result=AssessmentService(runtime).assess(request_data())
    assert result.results[-1].indicators.mean_travel_time_s is None
    assert any('used only for scoring' in w for w in result.metadata.warnings)
