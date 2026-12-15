import pytest
from pydantic import ValidationError
from backend.app.schemas.assessment import AssessmentRequest
from backend.app.schemas.routing import RouteRequest


def payload():
    return {'candidates': [{'id':'A','name':'A','coordinates':[19.91,50.06]}, {'id':'B','name':'B','coordinates':[19.93,50.02]}], 'travel_time_s':900, 'weights':{'accessible_population':60,'mean_travel_time':40}}


def test_defaults():
    result = AssessmentRequest.model_validate(payload())
    assert result.direction == 'inbound'
    assert result.profile == 'driving'
    assert result.weights.competitor_count == 0
    assert result.candidates[0].coordinates == (19.91,50.06)


@pytest.mark.parametrize('field,value', [('travel_time_s',59),('travel_time_s',1801),('travel_time_s',300.5),('direction','both'),('profile','walking'),('weights',{'competitor_count':1}),('weights',{'accessible_population':float('inf')}),('unknown',1)])
def test_invalid_payload(field,value):
    data=payload(); data[field]=value
    with pytest.raises(ValidationError): AssessmentRequest.model_validate(data)


def test_duplicate_ids():
    data=payload(); data['candidates'][1]['id']='A'
    with pytest.raises(ValidationError): AssessmentRequest.model_validate(data)


@pytest.mark.parametrize('coordinates', [[181,50],[19,91],[19],[19,50,1],[True,50],[float('nan'),50]])
def test_invalid_coordinates(coordinates):
    data=payload(); data['candidates'][0]['coordinates']=coordinates
    with pytest.raises(ValidationError): AssessmentRequest.model_validate(data)


@pytest.mark.parametrize('count',[1,6])
def test_candidate_count(count):
    data=payload(); data['candidates']=[{'id':str(i),'name':'A','coordinates':[19.91,50.06]} for i in range(count)]
    with pytest.raises(ValidationError): AssessmentRequest.model_validate(data)


def test_route_schema():
    r=RouteRequest.model_validate({'origin':[19.9,50.0],'destination':[20.0,50.1],'optimisation':'time'})
    assert r.profile=='driving'
