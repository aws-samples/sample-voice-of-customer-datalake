"""voc-cost-rollup while the migration's freeze is set (3h-M3s-6, docs/multi-workspace.md "The scheduled jobs"): each
workspace's cost rows and the unattributed are written, the deployment's is left; a freeze that cannot be read
leaves it too and fails the run once the others are written. On moto (the world of test_cost_rollup.py)."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from jobs.cost_rollup import handler
from jobs.cost_rollup.handler import RollupIncomplete, handle_event
from jobs.cost_rollup.test.test_cost_rollup import ACME, GROUPS, YESTERDAY, Logs, World, by_day, usage
from jobs.cost_rollup.test.test_cost_rollup import world as world  # the shared moto world (a fixture)
from shared.migration_freeze import FREEZE_KEY

#: A day of ACME's (active), a gone workspace's (folded into the deployment's ``deleted_workspaces``), the
#: deployment's and the unattributed calls.
GONE = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DB'
DAY_ROWS = {YESTERDAY: [usage(ACME, calls=3), usage(GONE, calls=4), usage('DEPLOYMENT', calls=1),
                        usage('UNATTRIBUTED', calls=2)]}


def _logs() -> Logs:
    return Logs(GROUPS, by_day(DAY_ROWS))


def _calls(world: World, pk: str) -> list[Any]:
    return [row['totals']['calls'] for row in world.rows(pk)]


def test_while_frozen_only_the_workspaces_rows_are_written(world):
    with patch.object(handler.metrics, 'add_metric') as metric, patch.object(handler, 'logger') as logger:
        outcome = handle_event({'days': [YESTERDAY]}, world.rollup(_logs(), frozen=lambda: True))
    assert outcome['written'][YESTERDAY] == {'workspaces': 1, 'deleted_workspaces': 1, 'deployment': 0,
                                             'unattributed': 1}
    assert outcome['deployment_left'] is True
    # The deployment's row, with the gone workspace's calls, is left; the unattributed are no branch of it.
    assert (_calls(world, f'WS#{ACME}#COST'), world.rows('DEPLOYMENT#COST'), _calls(world, 'UNATTRIBUTED#COST')) == (
        [3], [], [2])
    assert world.rows(f'WS#{GONE}#COST') == []
    metric.assert_called_once_with(name='CostRollupDeploymentFrozen', unit='Count', value=1)
    logger.info.assert_any_call("The deployment's cost rows are left: the migration's freeze is set")


def test_without_the_freeze_the_deployments_rows_are_written_as_before(world):
    outcome = handle_event({'days': [YESTERDAY]}, world.rollup(_logs()))
    assert outcome['deployment_left'] is False
    assert (_calls(world, 'DEPLOYMENT#COST'), _calls(world, 'UNATTRIBUTED#COST')) == ([1], [2])
    [deployment] = world.rows('DEPLOYMENT#COST')
    assert deployment['deleted_workspaces']['workspaces'] == 1


@pytest.mark.parametrize('error', [ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}},
                                               'GetItem'), EndpointConnectionError(endpoint_url='https://x')],
                         ids=['throttled', 'unreachable'])
def test_a_freeze_that_cannot_be_read_leaves_the_deployments_writes_the_workspaces_then_fails(world, error):
    with patch.object(handler.metrics, 'add_metric') as metric, pytest.raises(RollupIncomplete, match='freeze'):
        handle_event({'days': [YESTERDAY]}, world.rollup(_logs(), frozen=MagicMock(side_effect=error)))
    assert (_calls(world, f'WS#{ACME}#COST'), world.rows('DEPLOYMENT#COST'), _calls(world, 'UNATTRIBUTED#COST')) == (
        [3], [], [2])
    metric.assert_not_called()  # not counted as frozen: the run's failure says it


def test_the_freeze_is_read_once_a_run(world):
    read = MagicMock(return_value=False)
    handle_event({'mode': 'scheduled'}, world.rollup(_logs(), frozen=read))
    read.assert_called_once_with()


def test_the_handler_reads_the_freeze_from_voc_workspaces(world, monkeypatch):
    """main's wiring (``_rollup``): the freeze read goes to the voc-workspaces table the status check reads."""
    monkeypatch.setattr(handler, 'WORKSPACES_TABLE', 'test-workspaces')
    world.workspaces.put_item(Item=dict(FREEZE_KEY))
    with patch.object(handler, '_logs_client'):
        rollup = handler._rollup(lambda: 900.0)
    assert rollup.frozen() is True
    world.workspaces.delete_item(Key=dict(FREEZE_KEY))
    assert rollup.frozen() is False
