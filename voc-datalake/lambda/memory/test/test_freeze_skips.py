"""The memory scanner and memory retention while the migration's freeze is set (3h-M3s-3, docs/multi-workspace.md "The
scheduled jobs"): the deployment's sessions and memories are left, each workspace's still go; a freeze that cannot be
read never reads as not frozen. With the real freeze reads, which conftest.py otherwise stands in for, against moto."""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from aws_lambda_powertools.metrics import MetricUnit
from botocore.exceptions import ClientError

from api.test.moto_helpers import pk_sk_table
from memory.retention import handler as retention
from memory.scanner import handler as scanner
from shared import memory_policy as policy
from shared import memory_store as store
from shared.test.memory_fixtures import candidate, fake_vector
from shared.ws_repo import WorkspaceScope

#: The real reads, taken before conftest.py's autouse stand-in replaces them for each test.
REAL_SCANNER_FROZEN = scanner._deployment_frozen
REAL_RETENTION_FROZEN = retention._deployment_frozen
NOW = datetime(2026, 11, 13, 12, 0, tzinfo=UTC)
OWNER = 'sub-owner'
A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FREEZE = {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}
THROTTLED = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')


@pytest.fixture
def workspaces(world, monkeypatch):
    """voc-workspaces (inside the memory world's moto) with A active, the real freeze reads restored."""
    assert world.memory is not None
    table = pk_sk_table('workspaces')
    table.put_item(Item={'pk': f'WS#{A.ws}', 'sk': 'META', 'status': 'active', 'name': 'Alpha'})
    monkeypatch.setattr(scanner, '_deployment_frozen', REAL_SCANNER_FROZEN)
    monkeypatch.setattr(retention, '_deployment_frozen', REAL_RETENTION_FROZEN)
    monkeypatch.setattr(scanner, 'get_workspaces_table', lambda: table)
    return table


# ── The scanner ─────────────────────────────────────────────────────────────

def _sessions(*pks: str) -> list[dict]:
    found = [scanner._session_from_row({'pk': pk, 'sk': 'CONV#conv1', 'message_count': 2, 'updated_at': 'x'})
             for pk in pks]
    return [session for session in found if session is not None]


def _scan(monkeypatch, sessions: list[dict]) -> dict:
    monkeypatch.setattr(scanner, 'idle_sessions', lambda *_args: sessions)
    return scanner.scan_and_enqueue(NOW, lambda: 600_000)


BOTH = (f'USER#{OWNER}', f'WS#{A.ws}#USER#{OWNER}')


def test_while_frozen_the_scanner_leaves_the_deployments_sessions_and_queues_each_workspaces(world, workspaces,
                                                                                            monkeypatch):
    workspaces.put_item(Item=FREEZE)
    with patch.object(scanner.metrics, 'add_metric') as metric, patch.object(scanner, 'logger') as logger:
        # Two of the deployment's (two people's) and A's.
        assert _scan(monkeypatch, _sessions(*BOTH, 'USER#sub-other')) == {'scanned': 1, 'enqueued': 1}
    assert world.queued() == [{'kind': 'session', 'session_id': 'conv1', 'owner_sub': OWNER, 'workspace_id': A.ws}]
    assert store.get_cursors(world.memory, ['conv1'], workspace=None) == {}  # no cursor of the deployment's
    assert store.get_cursors(world.memory, ['conv1'], workspace=A)['conv1']['enqueued_at']
    assert call_names(metric) == ['MemoryScanDeploymentFrozen', 'MemorySessionsEnqueued']
    metric.assert_any_call(name='MemoryScanDeploymentFrozen', unit=MetricUnit.Count, value=1)
    logger.info.assert_called_once_with("The deployment's sessions are left: the migration's freeze is set",
                                        extra={'left': 2})


def call_names(metric: MagicMock) -> list[str]:
    return [c.kwargs['name'] for c in metric.call_args_list]


@pytest.mark.usefixtures('workspaces')
def test_without_the_freeze_the_scanner_queues_both_as_before(world, monkeypatch):
    assert _scan(monkeypatch, _sessions(*BOTH)) == {'scanned': 2, 'enqueued': 2}
    assert store.get_cursors(world.memory, ['conv1'], workspace=None)['conv1']['enqueued_at']


@pytest.mark.usefixtures('world')
def test_the_freeze_is_read_only_when_the_window_holds_a_deployment_session(workspaces, monkeypatch):
    workspaces.put_item(Item=FREEZE)
    with patch.object(scanner, 'deployment_frozen', wraps=scanner.deployment_frozen) as read:
        assert _scan(monkeypatch, _sessions(BOTH[1])) == {'scanned': 1, 'enqueued': 1}
        read.assert_not_called()
        _scan(monkeypatch, _sessions(BOTH[0]))
    [table] = read.call_args.args
    assert table is workspaces


@pytest.mark.usefixtures('workspaces')
def test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails(world, monkeypatch):
    with patch.object(scanner, 'deployment_frozen', side_effect=THROTTLED), \
            patch.object(scanner.metrics, 'add_metric') as metric, patch.object(scanner, 'logger') as logger, \
            pytest.raises(ClientError):
        _scan(monkeypatch, _sessions(*BOTH))
    assert world.queued() == [{'kind': 'session', 'session_id': 'conv1', 'owner_sub': OWNER, 'workspace_id': A.ws}]
    assert store.get_cursors(world.memory, ['conv1'], workspace=None) == {}
    assert call_names(metric) == ['MemorySessionsEnqueued']  # not counted as frozen: the run's error says it
    logger.exception.assert_called_once_with(
        "The migration's freeze could not be read; the deployment's sessions are left")


@pytest.mark.usefixtures('workspaces')
def test_a_scanner_without_the_workspaces_table_cannot_tell_and_fails(world, monkeypatch):
    monkeypatch.setattr(scanner, 'get_workspaces_table', lambda: None)
    with pytest.raises(RuntimeError, match="migration's freeze cannot be read"):
        _scan(monkeypatch, _sessions(BOTH[0]))
    assert world.queued() == []  # no workspace session here; without the table none could be checked active


@pytest.mark.usefixtures('world')
def test_a_direct_enqueue_never_reads_the_freeze(workspaces):
    workspaces.put_item(Item=FREEZE)
    with patch.object(scanner, 'deployment_frozen') as read:
        assert scanner.enqueue_direct({'kind': 'agent_run', 'ref': 'run-1', 'text': 'a run'}) == {'enqueued': 1}
    read.assert_not_called()


# ── Retention ───────────────────────────────────────────────────────────────

def _dated(world, workspace) -> dict:
    found = replace(candidate('The spring sale ends in March'), workspace=workspace, retention=policy.RETENTION_DATED,
                    expires_at='2026-03-31')
    item = store.build_item(found, memory_id=store.new_memory_id(), status=policy.STATUS_ACTIVE,
                            vector=fake_vector(found.statement), aligned_ids=[], now=datetime(2026, 1, 1, tzinfo=UTC))
    world.memory.put_item(Item=item)
    return item


def _status(world, item) -> str | None:
    return (store.get_item(world.memory, store.item_key(item)) or {}).get('status')


def _sweep(world, frozen) -> dict:
    return retention.sweep(world.memory, NOW, lambda: 600_000, lambda: [A], frozen=frozen)


def test_while_frozen_retention_leaves_the_deployments_memories_and_sweeps_each_workspaces(world, workspaces):
    in_a, deployments = _dated(world, A), _dated(world, None)
    workspaces.put_item(Item=FREEZE)
    with patch.object(retention.metrics, 'add_metric') as metric, patch.object(retention, 'logger') as logger:
        assert _sweep(world, lambda: retention._deployment_frozen('workspaces'))['expired'] == 1
    assert (_status(world, in_a), _status(world, deployments)) == (policy.STATUS_ARCHIVED, policy.STATUS_ACTIVE)
    metric.assert_called_once_with(name='MemoryRetentionDeploymentFrozen', unit=MetricUnit.Count, value=1)
    logger.info.assert_called_once_with("The deployment's memories are left: the migration's freeze is set")


@pytest.mark.usefixtures('workspaces')
def test_without_the_freeze_retention_sweeps_both_as_before(world):
    in_a, deployments = _dated(world, A), _dated(world, None)
    assert _sweep(world, lambda: retention._deployment_frozen('workspaces'))['expired'] == 2
    assert (_status(world, in_a), _status(world, deployments)) == (policy.STATUS_ARCHIVED, policy.STATUS_ARCHIVED)


@pytest.mark.usefixtures('workspaces')
def test_a_freeze_retention_cannot_read_leaves_the_deployments_sweeps_the_workspaces_then_fails(world):
    in_a, deployments = _dated(world, A), _dated(world, None)

    def unread() -> bool:
        raise THROTTLED

    with patch.object(retention.metrics, 'add_metric') as metric, patch.object(retention, 'logger') as logger, \
            pytest.raises(ClientError):
        _sweep(world, unread)
    assert (_status(world, in_a), _status(world, deployments)) == (policy.STATUS_ARCHIVED, policy.STATUS_ACTIVE)
    metric.assert_not_called()  # not counted as frozen: the run's error is what says it
    logger.exception.assert_called_once_with(
        "The migration's freeze could not be read; the deployment's memories are left")


@pytest.mark.usefixtures('workspaces')
def test_retention_without_the_workspaces_table_cannot_tell():
    with pytest.raises(RuntimeError, match="migration's freeze cannot be read"):
        retention._deployment_frozen('')


def test_the_handler_reads_the_freeze_from_its_workspaces_table(world, workspaces, worker_context, monkeypatch):
    in_a, deployments = _dated(world, A), _dated(world, None)
    listing = workspaces
    listing.put_item(Item={'pk': 'WORKSPACES', 'sk': f'alpha#{A.ws}', 'workspace_id': A.ws, 'name': 'Alpha',
                           'slug': 'alpha', 'status': 'active'})
    listing.put_item(Item=FREEZE)
    monkeypatch.setenv('WORKSPACES_TABLE', 'workspaces')
    with patch.object(retention, 'deployment_frozen', wraps=retention.deployment_frozen) as read:
        assert retention.lambda_handler({}, worker_context)['expired'] == 1
    assert read.call_args.args[0].name == 'workspaces'
    assert (_status(world, in_a), _status(world, deployments)) == (policy.STATUS_ARCHIVED, policy.STATUS_ACTIVE)


def test_a_freeze_row_is_read_strongly_consistent_its_keys_only():
    """shared/migration_freeze.py's read, as both workers make it (its own tests: test_migration_freeze.py)."""
    spy = MagicMock()
    spy.get_item.return_value = {'Item': dict(FREEZE)}
    assert scanner.deployment_frozen(spy) is True
    assert retention.deployment_frozen is scanner.deployment_frozen
    assert json.dumps(spy.get_item.call_args.kwargs, sort_keys=True) == json.dumps(
        {'ConsistentRead': True, 'Key': FREEZE, 'ProjectionExpression': 'pk, sk'}, sort_keys=True)
