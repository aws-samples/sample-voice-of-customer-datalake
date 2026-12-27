"""``scripts/plugins/orphan_secret_keys.py``: the shared plugin secret's keys under no loaded plugin's prefix.

Against moto: a dry run lists them, takes no lease and writes nothing; ``--apply`` writes the secret back without
them, keeping every plugin's own keys (a disabled plugin's too) and Secrets Manager's generated ``placeholder``; a
second run finds nothing. The write goes through the API's save path (shared/leases.py, shared/shared_secret_writes.py):
the lease is held around it and given back, a busy lease writes nothing, an API save that landed before the lease is
kept and the orphans are listed again from it, and a save outside the lease after the read under it is kept or the
run refused. Lives under ``lambda/`` so the default ``testpaths`` runs it; the script is loaded by path. One case per
test.
"""
from __future__ import annotations

import json
import sys

import boto3
import pytest
from moto import mock_aws

from shared import leases
from shared.shared_secret_writes import LEASE_NAME
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'plugins' / 'orphan_secret_keys.py'
SECRET = 'voc-datalake/api-credentials'
PLUGINS = ['webscraper', 'app_reviews_ios', 'github_issues']
STORED = {
    'placeholder': 'generated',
    'webscraper_configs': '[]',
    'app_reviews_ios_app_id': '123',
    'github_issues_token': 'not-a-token',
    # Stored through an invented source before 8.00.00's guards: no loaded plugin reads them.
    'app_reviews_api_key': 'k1',
    'other_secret': 'k2',
}


def _quiet(_line: str) -> None:
    """An ``out`` that prints nothing."""


@pytest.fixture(scope='module')
def script():
    module = load_module_from_path('orphan_secret_keys', _SCRIPT)
    try:
        yield module
    finally:
        sys.modules.pop(module.__name__, None)


@pytest.fixture
def client():
    with mock_aws():
        secrets = boto3.client('secretsmanager', region_name='us-east-1')
        secrets.create_secret(Name=SECRET, SecretString=json.dumps(STORED))
        yield secrets


@pytest.fixture
def table(client):  # noqa: ARG001 - in client's moto
    """voc-aggregates, where the secret's lease lives (inside ``client``'s moto)."""
    return create_pk_sk_table('test-aggregates', boto3.resource('dynamodb', region_name='us-east-1'))


def _stored(client) -> dict:
    return json.loads(client.get_secret_value(SecretId=SECRET)['SecretString'])


def _lease(table) -> dict | None:
    return table.get_item(Key=leases.lease_key(LEASE_NAME)).get('Item')


def _without(secret: dict, *keys: str) -> dict:
    return {key: value for key, value in secret.items() if key not in keys}


ORPHANS = ('app_reviews_api_key', 'other_secret')


def test_a_dry_run_lists_the_orphan_keys_and_writes_nothing(script, client):
    lines: list[str] = []
    report = script.run(client, SECRET, PLUGINS, apply=False, out=lines.append)
    assert report.orphans == ['app_reviews_api_key', 'other_secret']
    assert lines == ['orphan key: app_reviews_api_key', 'orphan key: other_secret']
    assert _stored(client) == STORED


def test_no_value_is_ever_printed(script, client, table):
    lines: list[str] = []
    script.run(client, SECRET, PLUGINS, apply=True, lease_table=table, out=lines.append)
    assert not any(value in line for line in lines for value in ('k1', 'k2'))


def test_apply_removes_them_and_keeps_every_plugins_own_keys_and_the_generated_one(script, client, table):
    report = script.run(client, SECRET, PLUGINS, apply=True, lease_table=table, out=_quiet)
    assert report.removed
    assert _stored(client) == _without(STORED, *ORPHANS)


def test_a_second_run_finds_nothing(script, client, table):
    script.run(client, SECRET, PLUGINS, apply=True, lease_table=table, out=_quiet)
    assert script.run(client, SECRET, PLUGINS, apply=True, lease_table=table, out=_quiet).orphans == []


def test_a_plugins_keys_are_kept_while_its_id_is_loaded_enabled_or_not(script, client):
    report = script.run(client, SECRET, [*PLUGINS, 'other'], apply=False, out=_quiet)
    assert report.orphans == ['app_reviews_api_key']


def test_the_previous_version_stays_recoverable(script, client, table):
    script.run(client, SECRET, PLUGINS, apply=True, lease_table=table, out=_quiet)
    previous = client.get_secret_value(SecretId=SECRET, VersionStage='AWSPREVIOUS')
    assert json.loads(previous['SecretString']) == STORED


def test_the_lease_is_held_around_the_write_and_given_back(script, client, table, monkeypatch):
    held: list[dict | None] = []
    real = script.put_secret_json

    def put(secrets, secret_id, values):
        held.append(_lease(table))
        return real(secrets, secret_id, values)

    monkeypatch.setattr(script, 'put_secret_json', put)
    script.run(client, SECRET, PLUGINS, apply=True, lease_table=table, out=_quiet)
    assert len(held) == 1
    assert held[0] is not None
    assert held[0]['holder']
    assert held[0]['expires_epoch'] > 0
    after = _lease(table)
    assert after is not None
    assert (after['holder'], after['expires_epoch']) == ('', 0)


def test_a_lease_another_save_holds_stops_the_run_with_nothing_written(script, client, table):
    other = leases.take(table, LEASE_NAME, busy='busy')
    with pytest.raises(script.LeaseBusy, match='run it again'):
        script.run(client, SECRET, PLUGINS, apply=True, lease_table=table, out=_quiet)
    assert _stored(client) == STORED
    # (the other save's lease is left as it was: this run never took it, so never gives it back)
    lease = _lease(table)
    assert lease is not None
    assert lease['holder'] == other


def test_an_api_save_that_landed_before_the_lease_is_kept_and_the_orphans_listed_again(script, client, table,
                                                                                      monkeypatch):
    # An integrations save between the listing and the lease: it removed one orphan, changed a plugin's key and
    # (as no save can since 8.00.00's guards, but a document is never written stale) added another orphan.
    api_save = {**_without(STORED, 'other_secret'), 'webscraper_configs': '[{"id": "s1"}]', 'stray_key': 'k3'}
    real = script._take_lease

    def landing(lease_table, secret_id):
        client.put_secret_value(SecretId=SECRET, SecretString=json.dumps(api_save))
        return real(lease_table, secret_id)

    monkeypatch.setattr(script, '_take_lease', landing)
    lines: list[str] = []
    report = script.run(client, SECRET, PLUGINS, apply=True, lease_table=table, out=lines.append)
    assert report.orphans == ['app_reviews_api_key', 'stray_key']
    assert 'the secret changed since it was listed; under the lease its orphan keys are:' in lines
    assert _stored(client) == _without(api_save, 'app_reviews_api_key', 'stray_key')


def _landing_after_the_read_under_the_lease(script, client, monkeypatch, save: dict) -> None:
    """A save outside the lease (the engineering issues config) lands right after the run's read under the lease."""
    real = script.read_secret
    reads = iter([False, True])

    def read(secrets, secret_id):
        answer = real(secrets, secret_id)
        if next(reads, False):
            client.put_secret_value(SecretId=SECRET, SecretString=json.dumps(save))
        return answer

    monkeypatch.setattr(script, 'read_secret', read)


def test_a_save_outside_the_lease_after_the_read_under_it_is_kept(script, client, table, monkeypatch):
    issues_save = {**STORED, 'github_issues_token': 'rotated'}
    _landing_after_the_read_under_the_lease(script, client, monkeypatch, issues_save)
    assert script.run(client, SECRET, PLUGINS, apply=True, lease_table=table, out=_quiet).removed
    assert _stored(client) == _without(issues_save, *ORPHANS)


def test_a_save_outside_the_lease_changing_a_key_the_run_removes_refuses_the_run(script, client, table, monkeypatch):
    issues_save = {**STORED, 'other_secret': 'changed'}
    _landing_after_the_read_under_the_lease(script, client, monkeypatch, issues_save)
    with pytest.raises(script.SecretChanged, match='nothing of this run written'):
        script.run(client, SECRET, PLUGINS, apply=True, lease_table=table, out=_quiet)
    assert _stored(client) == issues_save
    lease = _lease(table)
    assert lease is not None
    assert (lease['holder'], lease['expires_epoch']) == ('', 0)


def test_the_dry_run_takes_no_lease(script, client, table, monkeypatch):
    def refused(*_args, **_kwargs):
        raise AssertionError('a dry run took the lease')

    monkeypatch.setattr(script.leases, 'take', refused)
    report = script.run(client, SECRET, PLUGINS, apply=False, lease_table=table, out=_quiet)
    assert report.orphans == list(ORPHANS)
    assert not report.removed
    assert table.scan()['Items'] == []
    assert _stored(client) == STORED


def test_apply_without_the_lease_table_is_refused_with_nothing_written(script, client):
    with pytest.raises(SystemExit, match='voc-aggregates'):
        script.run(client, SECRET, PLUGINS, apply=True, out=_quiet)
    assert _stored(client) == STORED


def test_no_plugin_ids_is_refused(script, client):
    with pytest.raises(SystemExit, match='No plugin ids'):
        script.run(client, SECRET, [], apply=False, out=_quiet)


def test_a_secret_that_is_not_an_object_is_refused(script, client):
    client.put_secret_value(SecretId=SECRET, SecretString='[]')
    with pytest.raises(SystemExit, match='JSON object'):
        script.run(client, SECRET, PLUGINS, apply=False, out=_quiet)


def test_the_summary_counts_kept_and_orphan_keys(script, client):
    report = script.run(client, SECRET, PLUGINS, apply=False, out=_quiet)
    assert script.summary(report, apply=False) == '6 keys: 4 kept, 2 orphan (would remove (dry run; --apply writes))'
