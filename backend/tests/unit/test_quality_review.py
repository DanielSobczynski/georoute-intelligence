from backend.examples.data_quality_audit import BASELINE, coverage, evaluate
from backend.examples.security_review import sensitive_path
import pytest


def test_baseline_with_known_warning():
    checks,rates,warnings=evaluate(BASELINE,{'edge_cost':0},'validated_with_warnings',True,True)
    assert all(checks.values())
    assert rates['population']==pytest.approx(96.16,abs=.01)
    assert len(warnings)==1 and 'demand' in warnings[0]


def test_integrity_failure_and_unaccepted_warning():
    checks,_,_=evaluate(dict(BASELINE,nodes=1),{'edge_cost':1},'validated_with_warnings',False,True)
    assert not checks['baseline_nodes'] and not checks['zero_edge_cost'] and not checks['snapshot_eligible']


def test_other_snapshot_not_compared_to_baseline():
    checks,_,_=evaluate(dict(BASELINE,nodes=1),{},'validated',False,False)
    assert all(checks.values()) and not any(k.startswith('baseline_') for k in checks)


def test_no_coverage():
    assert coverage(0,0) is None


@pytest.mark.parametrize('path,expected',[('.env',True),('config/.env.prod',True),('.env.example',False),('backend/app/main.py',False),('.venv/lib/x.py',True),('keys/server.key',True)])
def test_sensitive_paths(path,expected):
    assert sensitive_path(path)==expected
