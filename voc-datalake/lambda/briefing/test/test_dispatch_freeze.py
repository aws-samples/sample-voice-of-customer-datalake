"""The brief dispatch while the migration's freeze is set (3h-M3s-4, docs/multi-workspace.md "The scheduled jobs"):
every brief is the deployment's, so the tick queues nobody; a freeze that cannot be read fails the tick; a build (a
queued message, a Refresh) never reads it. With the real read, which conftest.py otherwise stands in for, on moto."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from briefing import handler
from briefing.test.conftest import NOW
from shared.test.moto_tables import create_pk_sk_table

#: The real read, taken before conftest.py's autouse stand-in replaces it for each test.
REAL_DEPLOYMENT_FROZEN = handler._deployment_frozen
FROZEN = {'subscribers': 0, 'queued': 0, 'skipped': 'deployment_frozen'}


@pytest.fixture
def deployment(monkeypatch):
    """voc-workspaces and voc-aggregates on moto, the queue named, the real freeze read restored; ``dispatch`` and
    the SQS client recorded."""
    monkeypatch.setattr(handler, '_deployment_frozen', REAL_DEPLOYMENT_FROZEN)
    monkeypatch.setenv('WORKSPACES_TABLE', 'workspaces')
    monkeypatch.setenv('AGGREGATES_TABLE', 'aggregates')
    monkeypatch.setenv('BRIEFING_QUEUE_URL', 'https://sqs.us-east-1.amazonaws.com/123456789012/voc-briefing')
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        workspaces = create_pk_sk_table('workspaces', resource)
        create_pk_sk_table('aggregates', resource)
        dispatched = MagicMock(return_value={'subscribers': 2, 'queued': 2})
        with patch.object(handler, 'get_dynamodb_resource', return_value=resource), \
                patch.object(handler, 'dispatch', dispatched), patch.object(handler, 'get_sqs_client'):
            yield workspaces, dispatched


def _freeze(workspaces) -> None:
    workspaces.put_item(Item={'pk': 'MIGRATION#freeze', 'sk': 'freeze'})


def test_while_frozen_the_tick_queues_nobody(deployment):
    workspaces, dispatched = deployment
    _freeze(workspaces)
    with patch.object(handler.metrics, 'add_metric') as metric, patch.object(handler, 'logger') as logger:
        assert handler.run_dispatch(NOW) == FROZEN
    dispatched.assert_not_called()
    metric.assert_called_once_with(name='BriefDispatchDeploymentFrozen', unit='Count', value=1)
    logger.info.assert_called_once_with("Brief dispatch skipped: the migration's freeze is set")


def test_without_the_freeze_the_tick_dispatches_as_before(deployment):
    _, dispatched = deployment
    with patch.object(handler.metrics, 'add_metric') as metric:
        assert handler.run_dispatch(NOW) == {'subscribers': 2, 'queued': 2}
    dispatched.assert_called_once()
    assert dispatched.call_args.args[0].name == 'aggregates'
    metric.assert_called_once_with(name='BriefsQueued', unit='Count', value=2)


def test_a_freeze_that_cannot_be_read_fails_the_tick_and_queues_nobody(deployment):
    _, dispatched = deployment
    error = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    with patch.object(handler, 'deployment_frozen', side_effect=error), pytest.raises(ClientError):
        handler.run_dispatch(NOW)
    dispatched.assert_not_called()


def test_a_tick_without_the_workspaces_table_cannot_tell_and_fails(deployment, monkeypatch):
    _, dispatched = deployment
    monkeypatch.delenv('WORKSPACES_TABLE')
    with pytest.raises(RuntimeError, match="migration's freeze cannot be read"):
        handler.run_dispatch(NOW)
    dispatched.assert_not_called()


def test_the_freeze_is_read_from_voc_workspaces(deployment):
    """The read itself (strongly consistent, its keys only) is shared/migration_freeze.py's, tested there."""
    workspaces, _ = deployment
    _freeze(workspaces)
    with patch.object(handler, 'deployment_frozen', wraps=handler.deployment_frozen) as read:
        handler.run_dispatch(NOW)
    [table] = read.call_args.args
    assert table.name == 'workspaces'


def test_an_unconfigured_dispatcher_reads_nothing(deployment, monkeypatch):
    _, dispatched = deployment
    monkeypatch.delenv('BRIEFING_QUEUE_URL')
    with patch.object(handler, 'deployment_frozen') as read:
        assert handler.run_dispatch(NOW) == {'subscribers': 0, 'queued': 0}
    read.assert_not_called()
    dispatched.assert_not_called()


def test_a_build_never_reads_the_freeze(deployment):
    workspaces, _ = deployment
    _freeze(workspaces)
    with patch.object(handler, 'deployment_frozen') as read, patch.object(handler, 'build_for_user') as built:
        handler.consume({'Records': [{'messageId': 'm1', 'body': '{"kind": "build", "sub": "sub-ana", '
                                      '"username": "ana", "reason": "refresh"}'}]}, NOW)
    read.assert_not_called()
    built.assert_called_once()
