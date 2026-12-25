"""M4's discard with the engineering agents on (the owner's decision 4, 2026-12-09): with ``-c discardWorkspace``
naming default's id (lib/utils/discard-workspace.ts, the job's ``DISCARD_ENGINEERING_WORKSPACE``), a discard of that
workspace takes the engineering copies M2 made under its id (voc-engineering's ``WS#{d}#…``, voc-eng-workspace's
``ws/{d}/``, voc-agents' ``CONNECTIONS#{d}``, ``ISSUE_RUN#{d}`` and ``ISSUE_TRIAGE#{d}``) before any cut-over (the
engineering scope still ``default``), and deletes no credential: every parameter is the deployment's. The ``default``
originals and another workspace's rows stay, and neither a route's delete of that workspace nor a discard of another
id reaches any of it."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import patch

import pytest

from jobs.workspace_delete import sweeps
from jobs.workspace_delete.test import test_engineering_agents_sweep as agents
from jobs.workspace_delete.test import test_engineering_sweep as base
from jobs.workspace_delete.test.conftest import (
    OTHER,
    WS,
    World,
    job_row,
    request_job,
    run_to_the_end,
    seed_deployment,
    seed_workspace,
)
from shared import migration_lock, workspace_deletes

#: The fixtures: voc-engineering and voc-eng-workspace told to the job with every scope's rows and objects
#: (test_engineering_sweep.py), and every scope's voc-agents families with the parameters they name
#: (test_engineering_agents_sweep.py). The engineering scope is left ``default``: no cut-over.
engineering = base.engineering
families = agents.families
HOLDER: Final = workspace_deletes.discard_holder(WS, 'c0ffee')


@pytest.fixture
def discard_names() -> Iterator[None]:
    """The deployment with ``-c discardWorkspace=<WS>``."""
    with patch.object(sweeps, 'DISCARD_ENGINEERING_WORKSPACE', WS):
        yield


def _run(world: World, *, discard: bool) -> list[dict[str, Any]]:
    """``WS``'s delete (a discard's, as request_discard leaves it, or a route's) to its end."""
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    seed_deployment(world)
    if not discard:
        return run_to_the_end(world, request_job(world), limit=400)
    migration_lock.take(world.aggregates, HOLDER, datetime.now(UTC), mark=False)
    return run_to_the_end(world, request_job(world, discard=True, lock_holder=HOLDER), limit=400)


def _engineering_rows(table: Any, ws: str) -> list[dict[str, Any]]:
    return [row for row in base._rows(table) if str(row['pk']).startswith(f'WS#{ws}#')]


def _objects(world: World, ws: str) -> list[tuple[str, str]]:
    return [one for one in base._versions(world) if one[0].startswith(f'ws/{ws}/')]


def _everything_of(world: World, table: Any, ws: str) -> tuple[Any, ...]:
    return _engineering_rows(table, ws), _objects(world, ws), agents._rows(world, ws)


@pytest.mark.usefixtures('discard_names', 'families')
class TestTheDiscardOfDefault:
    def test_takes_every_engineering_copy_of_default_and_deletes_no_credential(self, world, engineering):
        parameters = agents._parameter_names(world)
        assert all(_everything_of(world, engineering, WS))

        assert _run(world, discard=True)[-1]['status'] == 'completed'

        assert _everything_of(world, engineering, WS) == ([], [], [])
        # Every parameter stays: default's copies name only the deployment's own (the discard has no SSM grant).
        assert agents._parameter_names(world) == parameters
        counts = job_row(world)['counts']
        assert counts.get('engineering_credentials', 0) == 0
        assert counts['engineering_shared_credentials_kept'] == len(agents.SHARED) + len(agents.SCOPE_ONLY)

    def test_leaves_the_default_originals_and_another_workspaces_as_they_were(self, world, engineering):
        before = {scope: _everything_of(world, engineering, scope) for scope in ('default', OTHER)}
        assert all(all(parts) for parts in before.values())

        _run(world, discard=True)

        assert {scope: _everything_of(world, engineering, scope) for scope in ('default', OTHER)} == before

    def test_a_routes_delete_of_that_workspace_takes_its_own_engineering_rows(self, world, engineering):
        """(8.00.00, W4) A route's delete of a workspace sweeps its engineering data like any other workspace's."""
        before = _everything_of(world, engineering, WS)

        assert _run(world, discard=False)[-1]['status'] == 'completed'

        assert _everything_of(world, engineering, WS) != before
        counts = job_row(world)['counts']
        assert (sweeps.NOT_ITS_SCOPE in counts, sweeps.AGENTS_NOT_ITS_SCOPE in counts) == (False, False)


@pytest.mark.usefixtures('families')
def test_a_discard_grant_naming_another_id_reaches_none_of_defaults(world, engineering):
    before = _everything_of(world, engineering, WS)
    with patch.object(sweeps, 'DISCARD_ENGINEERING_WORKSPACE', OTHER):
        assert _run(world, discard=True)[-1]['status'] == 'completed'
    assert _everything_of(world, engineering, WS) == before
