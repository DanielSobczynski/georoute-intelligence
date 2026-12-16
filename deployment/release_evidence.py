"""Read-only summary of local GeoRoute release evidence (not a release gate)."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = '94852227-18a3-4a53-a532-125ce034d984'
REPORTS = (
    ('Live API', 'api_smoke_report.json'),
    ('Browser E2E', 'webgis_e2e/report.json'),
    ('HTTP benchmark', 'api_performance_report.json'),
    ('Travel-time comparison', 'travel_time_validation_report.json'),
    ('Data audit', 'data_quality_audit.json'),
    ('Security review', 'security_review.json'),
    ('Dependency audit', 'dependency_audit.json'),
    ('Isolated restore', 'td09/restore_report.json'),
)


def describe(label, data):
    if not isinstance(data, dict):
        return 'REVIEW: unsupported report format'
    if data.get('snapshot_id') not in (None, SNAPSHOT):
        return 'REVIEW: different snapshot'
    if label == 'Dependency audit':
        deps = data.get('dependencies')
        if not isinstance(deps, list):
            return 'REVIEW: dependency inventory missing'
        findings = sum(len(d.get('vulns', [])) for d in deps if isinstance(d, dict))
        skipped = sum(bool(d.get('skip_reason')) for d in deps if isinstance(d, dict))
        return f'REVIEW: {findings} reported vulnerabilities; {skipped} skipped packages'
    if label == 'Travel-time comparison':
        return f'REVIEW: {len(data.get("samples", []))} reference samples; {data.get("status", "status unknown")}; not an accuracy acceptance decision'
    if data.get('passed') is False:
        return 'FAIL recorded — inspect report'
    if data.get('passed') is True:
        return 'PASS recorded — verify commit, environment and scope'
    return 'REVIEW: report present; inspect checks and warnings'


def main():
    print('GeoRoute Intelligence — local release evidence (read-only)')
    print('Expected snapshot:', SNAPSHOT)
    for label, rel in REPORTS:
        p = ROOT / 'data/processed' / rel
        if not p.is_file():
            message = 'MISSING — no evidence file'
        else:
            try:
                message = describe(label, json.loads(p.read_text(encoding='utf-8-sig')))
            except (OSError, ValueError, TypeError) as exc:
                message = f'REVIEW: unreadable report ({type(exc).__name__})'
        print(f'{label}: {message}')
    print('Review final pytest/JS logs, licence and Git history separately. No automatic release approval.')


if __name__ == '__main__':
    main()
