import hashlib
import subprocess
from pathlib import Path

import pytest
import yaml

from deployment import restore_check as r


def test_backup_digest(tmp_path):
    p = tmp_path / 'backup.dump'
    p.write_bytes(b'PGDMP\x00\xff')
    assert r.digest_file(p) == hashlib.sha256(p.read_bytes()).hexdigest()


def test_counts_scope():
    sql = r.counts_sql()
    assert sql.count(f"snapshot_id = '{r.SNAPSHOT}'::uuid") == 10
    assert 'sum(population) FILTER (WHERE node_id IS NOT NULL)' in sql
    assert r.EXPECTED == [21467,47886,33657,29007,1162391,1117747,11073,10664,131,129]


def test_isolated_compose():
    compose = yaml.safe_load(r.RESTORE_FILE.read_text(encoding='utf-8'))
    assert set(compose['services']) == {'db','app'}
    assert compose['volumes'] == {'restore_data': None}
    db, app = (compose['services'][k] for k in ('db','app'))
    assert 'ports' not in db
    assert db['volumes'] == ['restore_data:/var/lib/postgresql/data']
    assert app['ports'] == ['127.0.0.1:${TD09_PORT:?Use restore_check}:8000']
    assert app['environment']['POSTGRES_DB'] == 'georoute_restore'
    assert app['environment']['POSTGRES_USER'] == 'georoute_app'
    assert 'container_name' not in db and 'container_name' not in app
    assert 'networks' not in compose
    assert not app.get('volumes')


def test_command_failure_redaction(monkeypatch):
    monkeypatch.setattr(subprocess, 'run', lambda *args, **kwargs:
        subprocess.CompletedProcess(args, 1, stdout='', stderr='failure secret123'))
    with pytest.raises(RuntimeError, match=r'\[REDACTED\]') as exc:
        r.run(['docker','test'], redactions=('secret123',))
    assert 'secret123' not in str(exc.value)


def test_single_container_rejects_ambiguous(monkeypatch):
    monkeypatch.setattr(r, 'output', lambda *a, **k: 'abc\ndef')
    with pytest.raises(RuntimeError, match='exactly one'):
        r.single_container(r.BASE, 'db')


def test_wait_until_returns(monkeypatch):
    values=iter([False, True])
    monkeypatch.setattr(r.time, 'sleep', lambda *_: None)
    r.wait_until(lambda: next(values), 'test', timeout=10)


def test_wait_until_times_out(monkeypatch):
    ticks=iter([0,2])
    monkeypatch.setattr(r.time, 'monotonic', lambda: next(ticks))
    with pytest.raises(RuntimeError, match='Timeout'):
        r.wait_until(lambda: False, 'test', timeout=1)
