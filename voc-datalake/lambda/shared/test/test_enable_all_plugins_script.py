"""scripts/workspaces/enable_all_plugins.py: every plugin on in the workspaces created before 7.40.00 (moto)."""
from __future__ import annotations

import pytest
from moto import mock_aws

from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'enable_all_plugins.py'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
DELETING = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
PLUGINS = '["webscraper", "web_reviews"]'


@pytest.fixture
def table():
    with mock_aws():
        made = create_pk_sk_table('workspaces')
        for ws, status, slug in ((WS, 'active', 'acme'), (DELETING, 'deleting', 'gone')):
            made.put_item(Item={'pk': 'WORKSPACES', 'sk': f'{slug}#{ws}', 'workspace_id': ws, 'name': slug,
                                'slug': slug, 'status': status})
            made.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'name': slug, 'slug': slug, 'status': status})
        # An admin enabled the web scraper already.
        made.put_item(Item={'pk': 'PLUGIN#webscraper', 'sk': f'WS#{WS}', 'enabled_by': 'sub-ada', 'enabled_at': 'x'})
        yield made


def _rows(table, pk):
    return table.query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': pk})['Items']


def _run(*argv):
    script = load_module_from_path('enable_all_plugins', _SCRIPT)
    return script.main(['--table', 'workspaces', '--region', 'us-east-1', '--plugins', PLUGINS, *argv])


def test_a_dry_run_writes_nothing(table, capsys):
    before = table.scan()['Items']
    assert _run() == 0
    assert table.scan()['Items'] == before
    assert 'would enable web_reviews in acme' in capsys.readouterr().out


def test_apply_enables_the_missing_plugins_of_active_workspaces_only_and_audits_each(table, capsys):
    assert _run('--apply') == 0
    assert [row['sk'] for row in _rows(table, 'PLUGIN#web_reviews')] == [f'WS#{WS}']
    # The admin's own row is kept as it was; the deleting workspace gets nothing.
    assert _rows(table, 'PLUGIN#webscraper')[0]['enabled_by'] == 'sub-ada'
    assert _rows(table, f'AUDIT#WS#{DELETING}') == []
    audits = _rows(table, f'AUDIT#WS#{WS}')
    assert [row.get('actor') for row in audits] == ['script:enable-all-plugins']
    assert '1 enabled' in capsys.readouterr().out


@pytest.mark.usefixtures('table')
def test_a_second_run_enables_nothing(capsys):
    _run('--apply')
    capsys.readouterr()
    assert _run('--apply') == 0
    assert '0 enabled' in capsys.readouterr().out


PAUSED = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'


def test_a_deployment_only_plugin_is_never_enabled_in_a_workspace(table, capsys):
    """8.00.00 review (workspace-05): ``s3_import`` is the deployment's own; a row of it no workspace admin could remove."""
    script = load_module_from_path('enable_all_plugins', _SCRIPT)
    assert script.main(['--table', 'workspaces', '--region', 'us-east-1', '--plugins', '["s3_import", "web_reviews"]',
                        '--apply']) == 0
    assert _rows(table, 'PLUGIN#s3_import') == []
    assert [row['sk'] for row in _rows(table, 'PLUGIN#web_reviews')] == [f'WS#{WS}']
    assert 'skip s3_import' in capsys.readouterr().out


def test_a_paused_trial_is_left_out_and_the_rest_are_enabled(table, capsys):
    """8.00.00 review (workspace-05): an enable in a paused trial is refused; the run skips it and goes on."""
    trial = {'days': 30, 'expires_at': '2026-01-01T00:00:00+00:00', 'paused_at': '2026-01-01T00:00:00+00:00'}
    for item in ({'pk': 'WORKSPACES', 'sk': f'paused#{PAUSED}', 'workspace_id': PAUSED, 'name': 'paused',
                  'slug': 'paused', 'status': 'active', 'trial': trial},
                 {'pk': f'WS#{PAUSED}', 'sk': 'META', 'name': 'paused', 'slug': 'paused', 'status': 'active',
                  'trial': trial}):
        table.put_item(Item=item)
    assert _run('--apply') == 0
    assert [row['sk'] for row in _rows(table, 'PLUGIN#web_reviews')] == [f'WS#{WS}']
    assert '1 active workspace(s)' in capsys.readouterr().out
