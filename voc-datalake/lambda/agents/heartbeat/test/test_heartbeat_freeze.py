"""The agents' heartbeat while the migration's freeze is set (3h-M3s-5, docs/multi-workspace.md "The scheduled jobs"):
every agent it wakes is the deployment's, so the tick reads no agent, heals none and starts none; a freeze that cannot
be read fails the tick. Once the deployment moved (7.581.00: a mark, no freeze) the deployment's pass is skipped and
default's runs only in the workspace the mark names: with no engineering scope, or one the mark does not name (another
workspace, or a mark naming no workspace id), it wakes no agent, warned and counted; a mark or a marked workspace
that cannot be read fails the tick. With the real ``_deployment_frozen``, which conftest.py otherwise stands in for;
the read itself (strongly consistent, its keys only) is shared/migration_freeze.py's, tested there."""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from typing import cast
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from agents.heartbeat import handler as hb
from agents.heartbeat.test.test_heartbeat_handler_mutation import EMPTY, NOW, Tick, _agent, _context, _tick
from shared import agents_store as store
from shared.migration_mark import MARK_KEY, MIGRATED_TO
from shared.ws_repo import WorkspaceScope

#: The real read, taken before conftest.py's autouse stand-in replaces it for each test.
REAL_DEPLOYMENT_FROZEN = hb._deployment_frozen
FROZEN = {**EMPTY, 'skipped': 'deployment_frozen'}
#: A read DynamoDB throttles (7.581.00's tests; 7.379.00's accepted freeze test keeps its own, unchanged).
THROTTLED = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')


@contextmanager
def _frozen_tick(frozen: object, arn: str = 'arn:sm') -> Generator[tuple[Tick, MagicMock, MagicMock, MagicMock]]:
    """One configured tick over one eligible agent, the real freeze check on ``frozen`` (a value, or an exception the
    read raises): the tick, the freeze read, voc-workspaces' table and the agents' listing."""
    workspaces = MagicMock(name='workspaces')
    read = MagicMock(side_effect=frozen) if isinstance(frozen, Exception) else MagicMock(return_value=frozen)
    with _tick([_agent()], ['started'], arn=arn) as tick, \
            patch.object(hb, '_deployment_frozen', REAL_DEPLOYMENT_FROZEN), \
            patch.object(hb, 'WORKSPACES_TABLE', 'workspaces'), patch.object(hb, 'deployment_frozen', read):
        resource = cast(MagicMock, hb.get_dynamodb_resource)()  # _tick's patch
        names = {'fb': tick.feedback, 'agg': tick.aggregates, 'workspaces': workspaces}
        resource.Table.side_effect = names.__getitem__
        yield tick, read, workspaces, cast(MagicMock, store.list_agents)


def test_while_frozen_the_tick_reads_no_agent_and_starts_none():
    with _frozen_tick(True) as (tick, read, workspaces, listing):
        assert hb.run_heartbeat(_context(), now=NOW) == FROZEN
    read.assert_called_once_with(workspaces)
    listing.assert_not_called()
    tick.process.assert_not_called()
    tick.metrics.add_metric.assert_called_once_with(name='AgentHeartbeatDeploymentFrozen', unit='Count', value=1)
    tick.logger.info.assert_called_once_with("Agent heartbeat skipped: the migration's freeze is set")


def test_without_the_freeze_the_tick_runs_as_before():
    with _frozen_tick(False) as (tick, read, workspaces, listing):
        summary = hb.run_heartbeat(_context(), now=NOW)
    read.assert_called_once_with(workspaces)
    listing.assert_called_once_with(tick.table, workspace=None)
    assert summary == {'evaluated': 1, 'started': 1, 'outcomes': {'started': 1}}


def test_a_freeze_that_cannot_be_read_fails_the_tick_and_starts_none():
    error = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    with _frozen_tick(error) as (tick, _read, _workspaces, listing), pytest.raises(ClientError):
        hb.run_heartbeat(_context(), now=NOW)
    listing.assert_not_called()
    tick.process.assert_not_called()


def test_a_tick_without_the_workspaces_table_cannot_tell_and_fails():
    with _frozen_tick(False) as (tick, read, _workspaces, listing), patch.object(hb, 'WORKSPACES_TABLE', ''), \
            pytest.raises(RuntimeError, match="migration's freeze or the mark cannot be read"):
        hb.run_heartbeat(_context(), now=NOW)
    read.assert_not_called()
    listing.assert_not_called()
    tick.process.assert_not_called()


#: Default's workspace, the engineering scope once the cut-over set it (shared/agent_runs_scope.py ``runs_workspace``).
DEFAULT = WorkspaceScope('ws_01M9ARCS2EFQAKPB5HH2WG2Q6T')
MARKED = {'Item': {**MARK_KEY, MIGRATED_TO: DEFAULT.ws}}
MOVED_LINE = "Agent heartbeat: the deployment's pass skipped: the deployment moved into default"


def test_once_moved_the_deployments_pass_is_skipped_and_defaults_still_runs():
    """7.581.00: a mark and no freeze; the deployment's agents are not listed, healed or woken, default's are."""
    with _frozen_tick(False) as (tick, read, workspaces, listing), \
            patch.object(hb, 'runs_workspace', return_value=DEFAULT):
        workspaces.get_item.return_value = MARKED
        summary = hb.run_heartbeat(_context(), now=NOW)
    read.assert_called_once_with(workspaces)
    assert workspaces.get_item.call_args.kwargs['Key'] == MARK_KEY
    listing.assert_called_once_with(tick.table, workspace=DEFAULT)
    assert summary == {'evaluated': 1, 'started': 1, 'outcomes': {'started': 1}, 'skipped': 'deployment_moved'}
    tick.metrics.add_metric.assert_any_call(name='AgentHeartbeatDeploymentFrozen', unit='Count', value=1)
    tick.logger.info.assert_any_call(MOVED_LINE)


NO_SCOPE_LINE = ("Agent heartbeat: default's agents wake nowhere: redeploy with -c engineeringWorkspace=<default's "
                 "workspace id> (at the hold, or now)")
NOT_MARKED_LINE = ("Agent heartbeat: default's pass skipped: the engineering scope is not the workspace the cut-over's "
                   'mark names; redeploy with -c engineeringWorkspace=<its migrated_to>')
MALFORMED_LINE = ("Agent heartbeat: default's pass skipped: the cut-over's mark names no workspace id; ask the "
                  "operator running the cut-over to correct the mark's migrated_to to default's workspace id")


def test_once_moved_without_the_engineering_scope_the_tick_wakes_nothing_and_says_so():
    """7.581.00: no ``-c engineeringWorkspace`` after the mark wakes no agent until a redeploy with it: warned, with
    the fix, and counted."""
    with _frozen_tick(False) as (tick, _read, workspaces, listing), \
            patch.object(hb, 'runs_workspace', return_value=None):
        workspaces.get_item.return_value = MARKED
        summary = hb.run_heartbeat(_context(), now=NOW)
    listing.assert_not_called()
    tick.process.assert_not_called()
    assert summary == {**EMPTY, 'skipped': 'deployment_moved'}
    tick.logger.warning.assert_called_once_with(NO_SCOPE_LINE)
    tick.metrics.add_metric.assert_any_call(name='AgentHeartbeatDefaultPassSkipped', unit='Count', value=1)


OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


@pytest.mark.parametrize(('mark', 'named', 'line'), [({**MARK_KEY, MIGRATED_TO: OTHER}, OTHER, NOT_MARKED_LINE),
                                                     (dict(MARK_KEY), None, MALFORMED_LINE)],
                         ids=['another-workspace', 'no-workspace-id'])
def test_once_moved_a_scope_the_mark_does_not_name_wakes_no_agent_there(mark, named, line):
    """7.581.00: default's pass runs only in the workspace the mark names (``migrated_to``), never in another one; the
    warning names the fix: the flag for another workspace, the mark itself when it names no workspace id."""
    with _frozen_tick(False) as (tick, _read, workspaces, listing), \
            patch.object(hb, 'runs_workspace', return_value=DEFAULT):
        workspaces.get_item.return_value = {'Item': mark}
        summary = hb.run_heartbeat(_context(), now=NOW)
    listing.assert_not_called()
    tick.process.assert_not_called()
    assert summary == {**EMPTY, 'skipped': 'deployment_moved'}
    tick.logger.warning.assert_called_once_with(line, extra={'engineering_workspace': DEFAULT.ws, 'marked': named})
    tick.metrics.add_metric.assert_any_call(name='AgentHeartbeatDefaultPassSkipped', unit='Count', value=1)


def test_once_moved_a_marked_workspace_that_cannot_be_read_fails_the_tick_and_starts_none():
    with _frozen_tick(False) as (tick, _read, workspaces, listing), \
            patch.object(hb, 'runs_workspace', return_value=DEFAULT):
        workspaces.get_item.side_effect = [MARKED, THROTTLED]
        with pytest.raises(ClientError):
            hb.run_heartbeat(_context(), now=NOW)
    listing.assert_not_called()
    tick.process.assert_not_called()
    # The failed read is the tick's failure alone: never warned or counted as a skipped default pass first.
    tick.logger.warning.assert_not_called()
    counted = [c.kwargs.get('name') for c in tick.metrics.add_metric.call_args_list]
    assert 'AgentHeartbeatDefaultPassSkipped' not in counted


def test_a_mark_that_cannot_be_read_fails_the_tick_and_starts_none():
    with _frozen_tick(False) as (tick, _read, workspaces, listing):
        workspaces.get_item.side_effect = THROTTLED
        with pytest.raises(ClientError):
            hb.run_heartbeat(_context(), now=NOW)
    listing.assert_not_called()
    tick.process.assert_not_called()


def test_an_unconfigured_heartbeat_reads_nothing():
    with _frozen_tick(True, arn='') as (tick, read, _workspaces, _listing):
        assert hb.run_heartbeat(_context(), now=NOW) == EMPTY
    read.assert_not_called()
    tick.process.assert_not_called()
