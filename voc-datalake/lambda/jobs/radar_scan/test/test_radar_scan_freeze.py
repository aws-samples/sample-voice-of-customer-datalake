"""voc-radar-scan while the migration's freeze is set (3h-M3s-2, docs/multi-workspace.md "The scheduled jobs"): the
schedule's tick still starts each active workspace's scan, then skips the deployment's brands; a freeze that cannot
be read fails the run after the fan-out; only the tick reads it. Against moto: voc-workspaces holds the freeze row."""
import json
from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from aws_lambda_powertools.metrics import MetricUnit
from botocore.exceptions import ClientError
from moto import mock_aws

from api.test.moto_helpers import pk_sk_table
from jobs.radar_scan import extract, handler, scan
from shared.exceptions import ConfigurationError
from shared.radar_keys import radar_settings_key, scan_key
from shared.test.radar_fixtures import radar_pk_sk_table
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FROZEN = {'status': 'skipped', 'reason': 'deployment_frozen'}
TICK = {'mode': 'scheduled'}


def _context():
    context = MagicMock()
    context.get_remaining_time_in_millis.return_value = 900_000
    return context


def _unit():
    vector = [0.0] * 1024
    vector[0] = 1.0
    return vector


@pytest.fixture
def world(monkeypatch):
    """The deployment and A each track a brand, A is active and listed; the tick's invokes are recorded."""
    with mock_aws():
        radar, _ = radar_pk_sk_table('radar'), radar_pk_sk_table('aggregates')
        for workspace in (None, A):
            radar.put_item(Item={**radar_settings_key('brands', workspace=workspace), 'brands': [
                {'label': 'Acme', 'domains': ['acme.com']}]})
        workspaces = pk_sk_table('workspaces')
        workspaces.put_item(Item={'pk': f'WS#{A.ws}', 'sk': 'META', 'status': 'active'})
        workspaces.put_item(Item={'pk': 'WORKSPACES', 'sk': A.ws, 'workspace_id': A.ws, 'id': A.ws,
                                  'status': 'active', 'name': 'A', 'slug': 'a'})
        answer = {'releases': [{'feature': 'Dark mode', 'release_date': None, 'summary': 'Acme shipped dark mode.',
                                'sources': [1]}]}
        search = MagicMock(return_value=[{'title': 'Result 1', 'url': 'https://blog.acme.com/dark', 'text': 'snippet',
                                          'published_date': str(datetime.now(UTC).date())}])
        started: list = []
        monkeypatch.setenv('AWS_LAMBDA_FUNCTION_NAME', 'voc-radar-scan')
        monkeypatch.setattr(handler, 'invoke_lambda_async', lambda name, event: started.append((name, event)) or {})
        handler._status.clear()
        with patch.object(handler, 'RADAR_TABLE', 'radar'), patch.object(handler, 'AGGREGATES_TABLE', 'aggregates'), \
             patch.object(handler, 'WORKSPACES_TABLE', 'workspaces'), \
             patch.object(handler, 'is_web_search_configured', return_value=True), \
             patch.object(handler, 'load_exa_key', return_value=None), \
             patch.object(handler, 'search_web', search), \
             patch.object(scan, 'embed_text', return_value=_unit()), \
             patch.object(extract, 'converse', return_value=json.dumps(answer)):
            yield radar, workspaces, search, started
        handler._status.clear()


def _freeze(workspaces) -> None:
    workspaces.put_item(Item={'pk': 'MIGRATION#freeze', 'sk': 'freeze'})


def test_while_frozen_the_tick_starts_each_workspaces_scan_then_skips_the_deployments(world):
    radar, workspaces, search, started = world
    _freeze(workspaces)
    with patch.object(handler.metrics, 'add_metric') as metric, patch.object(handler, 'logger') as logger:
        assert handler.handle_event(dict(TICK), _context()) == FROZEN
    assert started == [('voc-radar-scan', {'mode': 'scheduled', 'workspace_id': A.ws})]
    metric.assert_called_once_with(name='RadarScanDeploymentFrozen', unit=MetricUnit.Count, value=1)
    logger.info.assert_called_once_with("Radar: the deployment's scan skipped: the migration's freeze is set")
    search.assert_not_called()
    # Nothing of the deployment's scan is written: no lock, no outcome.
    assert 'Item' not in radar.get_item(Key=scan_key('LOCK', workspace=None))
    assert 'Item' not in radar.get_item(Key=scan_key('LAST', workspace=None))


def test_while_frozen_a_workspaces_own_scan_still_runs(world):
    radar, workspaces, search, _ = world
    _freeze(workspaces)
    assert handler.handle_event({'mode': 'scheduled', 'workspace_id': A.ws}, _context())['status'] == 'completed'
    assert search.call_count >= 1
    assert radar.get_item(Key=scan_key('LAST', workspace=A))['Item']['status'] == 'completed'


def test_without_the_freeze_the_tick_fans_out_then_scans_the_deployments_as_before(world):
    radar, _, search, started = world
    assert handler.handle_event(dict(TICK), _context())['status'] == 'completed'
    assert started == [('voc-radar-scan', {'mode': 'scheduled', 'workspace_id': A.ws})]
    assert search.call_count >= 1
    assert radar.get_item(Key=scan_key('LAST', workspace=None))['Item']['status'] == 'completed'


def test_the_freeze_is_read_after_the_fan_out_from_voc_workspaces(world):
    """The read itself (strongly consistent, its keys only) is shared/migration_freeze.py's, tested there."""
    _, _, _, _ = world
    order = MagicMock()
    order.deployment_frozen.return_value = True
    with patch.object(handler, 'fan_out', order.fan_out), \
            patch.object(handler, 'deployment_frozen', order.deployment_frozen):
        assert handler.handle_event(dict(TICK), _context()) == FROZEN
    assert [name for name, _args, _kwargs in order.mock_calls] == ['fan_out', 'deployment_frozen']
    [table] = order.deployment_frozen.call_args.args
    assert table.name == 'workspaces'


def test_a_freeze_that_cannot_be_read_fails_the_run_after_the_fan_out(world):
    _, _, search, started = world
    error = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    with patch.object(handler, 'deployment_frozen', side_effect=error), pytest.raises(ClientError):
        handler.handle_event(dict(TICK), _context())
    assert started == [('voc-radar-scan', {'mode': 'scheduled', 'workspace_id': A.ws})]
    search.assert_not_called()


def test_a_tick_without_the_workspaces_table_cannot_tell_and_fails(world, monkeypatch):
    _, _, search, started = world
    monkeypatch.setattr(handler, 'WORKSPACES_TABLE', '')
    with pytest.raises(ConfigurationError, match="migration's freeze"):
        handler.handle_event(dict(TICK), _context())
    assert started == []  # the fan-out could not list either (logged and counted)
    search.assert_not_called()


@pytest.mark.parametrize('event', [{'mode': 'manual'}, {'mode': 'manual', 'workspace_id': A.ws},
                                   {'mode': 'scheduled', 'workspace_id': A.ws}],
                         ids=['scan-now', 'workspace-scan-now', 'workspace-tick'])
def test_only_the_tick_reads_the_freeze(world, event):
    _, workspaces, _, _ = world
    _freeze(workspaces)
    with patch.object(handler, 'deployment_frozen') as read:
        outcome = handler.handle_event(dict(event), _context())
    read.assert_not_called()
    assert outcome['status'] == 'completed'


def test_the_freeze_row_is_the_workspaces_tables_own(world):
    """The read goes to voc-workspaces, the table the grant names (lib/stacks/radar-scan-worker.ts)."""
    radar, _, _, _ = world
    radar.put_item(Item={'pk': 'MIGRATION#freeze', 'sk': 'freeze'})
    assert handler.handle_event(dict(TICK), _context())['status'] == 'completed'  # a row elsewhere is no freeze
