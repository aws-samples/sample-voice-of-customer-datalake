"""voc-adoption-rollup while the migration's freeze is set (3h-M3s-6, docs/multi-workspace.md "The scheduled jobs"):
each active workspace's figures are rolled up, the deployment's are left (their last figures stay) and its agents are
not read; a freeze that cannot be read leaves them too and fails the run once the workspaces' are written. On moto
(the world of test_adoption_rollup_job.py)."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from jobs.adoption_rollup import handler
from jobs.adoption_rollup.handler import RollupIncomplete, handle_event
from jobs.adoption_rollup.test.test_adoption_rollup_job import ACME, BIRCH, _rollup, _written
from jobs.adoption_rollup.test.test_adoption_rollup_job import tables as tables  # the shared moto world (a fixture)
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO
from shared.ws_repo import WorkspaceScope

WORKSPACES_ONLY = {f'WS#{ACME}#ADOPTION#ROLLUP', f'WS#{BIRCH}#ADOPTION#ROLLUP'}
UNREAD_LINE = ("The migration's freeze or the cut-over's mark could not be read; the deployment's adoption figures "
               'are left')


def _freeze(tables: dict[str, Any]) -> None:
    tables['workspaces'].put_item(Item=dict(FREEZE_KEY))


def test_while_frozen_only_the_workspaces_are_rolled_up_and_the_deployments_agents_are_not_read(tables):
    _freeze(tables)
    with patch.object(handler.metrics, 'add_metric') as metric, patch.object(handler, 'logger') as logger, \
            patch.object(handler, '_agent_run_starts', wraps=handler._agent_run_starts) as agents:
        assert handle_event({}, _rollup(tables)) == {'scopes': 2, 'written': 2, 'partial': 0, 'kept': 0}
    assert set(_written(tables)) == WORKSPACES_ONLY
    assert [call.args[1] for call in agents.call_args_list] == [WorkspaceScope(ACME), WorkspaceScope(BIRCH)]
    metric.assert_called_once_with(name='AdoptionRollupDeploymentFrozen', unit='Count', value=1)
    logger.info.assert_any_call("The deployment's adoption figures are left: the migration's freeze is set")


def test_once_moved_only_the_workspaces_are_rolled_up_and_the_deployments_agents_are_not_read(tables):
    """7.581.00: a mark and no freeze; default's figures are a workspace's from then on."""
    tables['workspaces'].put_item(Item={**MARK_KEY, MIGRATED_TO: 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'})
    with patch.object(handler.metrics, 'add_metric') as metric, patch.object(handler, 'logger') as logger, \
            patch.object(handler, '_agent_run_starts', wraps=handler._agent_run_starts) as agents:
        assert handle_event({}, _rollup(tables)) == {'scopes': 2, 'written': 2, 'partial': 0, 'kept': 0,
                                                     'skipped': 'deployment_moved'}
    assert set(_written(tables)) == WORKSPACES_ONLY
    assert [call.args[1] for call in agents.call_args_list] == [WorkspaceScope(ACME), WorkspaceScope(BIRCH)]
    metric.assert_called_once_with(name='AdoptionRollupDeploymentFrozen', unit='Count', value=1)
    logger.info.assert_any_call("The deployment's adoption figures are left: the deployment moved into default")


def test_a_mark_that_cannot_be_read_leaves_the_deployment_rolls_up_the_workspaces_then_fails(tables):
    error = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    with patch('shared.migration_mark.consistent_item', side_effect=error), \
            patch.object(handler, 'logger') as logger, pytest.raises(RollupIncomplete) as failed:
        handle_event({}, _rollup(tables))
    assert failed.value.scopes == {'deployment': 'ProvisionedThroughputExceededException'}
    assert set(_written(tables)) == WORKSPACES_ONLY
    logger.exception.assert_any_call(UNREAD_LINE)


def test_while_frozen_the_deployments_last_figures_stay(tables):
    handle_event({}, _rollup(tables))
    before = _written(tables)['ADOPTION#ROLLUP']
    _freeze(tables)
    handle_event({}, _rollup(tables))
    assert _written(tables)['ADOPTION#ROLLUP'] == before


def test_without_the_freeze_the_deployment_is_rolled_up_as_before(tables):
    assert handle_event({}, _rollup(tables))['scopes'] == 3
    assert set(_written(tables)) == {'ADOPTION#ROLLUP', *WORKSPACES_ONLY}


@pytest.mark.parametrize(('error', 'code'), [
    (ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem'),
     'ProvisionedThroughputExceededException'),
    (EndpointConnectionError(endpoint_url='https://x'), 'EndpointConnectionError'),
], ids=['throttled', 'unreachable'])
def test_a_freeze_that_cannot_be_read_leaves_the_deployment_rolls_up_the_workspaces_then_fails(tables, error, code):
    with patch.object(handler, 'deployment_frozen', MagicMock(side_effect=error)), \
            patch.object(handler.metrics, 'add_metric') as metric, patch.object(handler, 'logger') as logger, \
            pytest.raises(RollupIncomplete) as failed:
        handle_event({}, _rollup(tables))
    assert failed.value.scopes == {'deployment': code}
    logger.exception.assert_any_call(UNREAD_LINE)
    assert set(_written(tables)) == WORKSPACES_ONLY
    metric.assert_not_called()  # not counted as frozen: the run's failure says it


def test_the_freeze_is_read_from_voc_workspaces(tables):
    """The read itself (strongly consistent, its keys only) is shared/migration_freeze.py's, tested there."""
    with patch.object(handler, 'deployment_frozen', MagicMock(return_value=False)) as read:
        handle_event({}, _rollup(tables))
    read.assert_called_once_with(tables['workspaces'])
