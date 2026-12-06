"""The agents' heartbeat while the migration's freeze is set (3h-M3s-5, docs/multi-workspace.md "The scheduled jobs"):
every agent it wakes is the deployment's, so the tick reads no agent, heals none and starts none; a freeze that cannot
be read fails the tick. With the real ``_deployment_frozen``, which conftest.py otherwise stands in for; the read
itself (strongly consistent, its keys only) is shared/migration_freeze.py's, tested there."""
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

#: The real read, taken before conftest.py's autouse stand-in replaces it for each test.
REAL_DEPLOYMENT_FROZEN = hb._deployment_frozen
FROZEN = {**EMPTY, 'skipped': 'deployment_frozen'}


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
            pytest.raises(RuntimeError, match="migration's freeze cannot be read"):
        hb.run_heartbeat(_context(), now=NOW)
    read.assert_not_called()
    listing.assert_not_called()
    tick.process.assert_not_called()


def test_an_unconfigured_heartbeat_reads_nothing():
    with _frozen_tick(True, arn='') as (tick, read, _workspaces, _listing):
        assert hb.run_heartbeat(_context(), now=NOW) == EMPTY
    read.assert_not_called()
    tick.process.assert_not_called()
