"""``scripts/plugins/orphan_secret_keys.py``: the shared plugin secret's keys under no loaded plugin's prefix.

Against moto: a dry run lists them and writes nothing; ``--apply`` writes the secret back without them, keeping
every plugin's own keys (a disabled plugin's too) and Secrets Manager's generated ``placeholder``; a second run finds
nothing; a secret that changed between the read and the write is refused untouched. Lives under ``lambda/`` so the
default ``testpaths`` runs it; the script is loaded by path. One case per test.
"""
from __future__ import annotations

import json
import sys

import boto3
import pytest
from moto import mock_aws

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


def _stored(client) -> dict:
    return json.loads(client.get_secret_value(SecretId=SECRET)['SecretString'])


def test_a_dry_run_lists_the_orphan_keys_and_writes_nothing(script, client):
    lines: list[str] = []
    report = script.run(client, SECRET, PLUGINS, apply=False, out=lines.append)
    assert report.orphans == ['app_reviews_api_key', 'other_secret']
    assert lines == ['orphan key: app_reviews_api_key', 'orphan key: other_secret']
    assert _stored(client) == STORED


def test_no_value_is_ever_printed(script, client):
    lines: list[str] = []
    script.run(client, SECRET, PLUGINS, apply=True, out=lines.append)
    assert not any(value in line for line in lines for value in ('k1', 'k2'))


def test_apply_removes_them_and_keeps_every_plugins_own_keys_and_the_generated_one(script, client):
    script.run(client, SECRET, PLUGINS, apply=True, out=_quiet)
    assert _stored(client) == {key: value for key, value in STORED.items()
                               if key not in ('app_reviews_api_key', 'other_secret')}


def test_a_second_run_finds_nothing(script, client):
    script.run(client, SECRET, PLUGINS, apply=True, out=_quiet)
    assert script.run(client, SECRET, PLUGINS, apply=True, out=_quiet).orphans == []


def test_a_plugins_keys_are_kept_while_its_id_is_loaded_enabled_or_not(script, client):
    report = script.run(client, SECRET, [*PLUGINS, 'other'], apply=False, out=_quiet)
    assert report.orphans == ['app_reviews_api_key']


def test_the_previous_version_stays_recoverable(script, client):
    script.run(client, SECRET, PLUGINS, apply=True, out=_quiet)
    previous = client.get_secret_value(SecretId=SECRET, VersionStage='AWSPREVIOUS')
    assert json.loads(previous['SecretString']) == STORED


def test_a_secret_that_changed_meanwhile_is_refused_untouched(script, client, monkeypatch):
    reads = iter(['v1', 'v2'])
    real = script.read_secret

    def moving(secrets, secret_id):
        payload, _ = real(secrets, secret_id)
        return payload, next(reads)

    monkeypatch.setattr(script, 'read_secret', moving)
    with pytest.raises(script.SecretChanged):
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
