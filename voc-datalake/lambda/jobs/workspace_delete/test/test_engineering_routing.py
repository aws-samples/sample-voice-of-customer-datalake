"""voc-workspace-delete and a workspace's engineering runs' routing rows (8.00.00, engineering_routing.py): the
``engineering`` sweep deletes its runs' ``RUN_SCOPE#<run>`` and ``RUN_SCOPES`` / ``{ws}#RUN#<run>`` rows with its runs,
only while each names the deleted workspace, and counts them; another workspace's routing rows stay, and so does a row
of the same run id that names another workspace (never this delete's)."""
from __future__ import annotations

from typing import Any, Final

import pytest

from jobs.test.engineering_scope_fixtures import RUN
from jobs.workspace_delete import engineering_routing
from jobs.workspace_delete.test import test_engineering_sweep as base
from jobs.workspace_delete.test.conftest import OTHER, WS, World, job_row, scanned_rows

engineering = base.engineering

#: Another workspace's run, with routing rows of its own.
OTHER_RUN: Final = '01JD0000000000000000000002'


def _routing(table: Any, scope: str, run: str) -> None:
    table.put_item(Item={'pk': f'RUN_SCOPE#{run}', 'sk': 'META', 'kind': 'run_scope', 'run_id': run, 'scope': scope,
                         'created_at': '2026-11-20T09:00:00Z'})
    table.put_item(Item={'pk': 'RUN_SCOPES', 'sk': f'{scope}#RUN#{run}', 'scope': scope, 'run_id': run})


def _routing_rows(table: Any) -> list[tuple[str, str]]:
    return sorted((row['pk'], row['sk']) for row in scanned_rows(table)
                  if row['pk'].startswith('RUN_SCOPE'))


class TestTheRunsRoutingRows:
    def test_go_with_the_workspaces_runs_and_are_counted(self, world: World, engineering: Any) -> None:
        _routing(engineering, WS, RUN)
        _routing(engineering, OTHER, OTHER_RUN)

        base._delete(world)

        assert _routing_rows(engineering) == [(f'RUN_SCOPE#{OTHER_RUN}', 'META'),
                                              ('RUN_SCOPES', f'{OTHER}#RUN#{OTHER_RUN}')]
        assert job_row(world)['counts'][engineering_routing.ROUTING_ROWS] == 2

    def test_a_routing_row_naming_another_workspace_stays_and_is_counted(self, world: World, engineering: Any) -> None:
        # (the run id of one of the deleted workspace's runs, routed to another workspace: never this delete's)
        _routing(engineering, OTHER, RUN)

        base._delete(world)

        assert (f'RUN_SCOPE#{RUN}', 'META') in _routing_rows(engineering)
        # (that row, and its watched row, absent: neither is this workspace's to delete)
        assert job_row(world)['counts'][engineering_routing.ROUTING_NOT_ITS] == 2
        assert engineering_routing.ROUTING_ROWS not in job_row(world)['counts']

    def test_another_workspaces_delete_leaves_this_ones_routing_rows(self, world: World, engineering: Any) -> None:
        _routing(engineering, WS, RUN)

        base._delete(world, OTHER)

        # (OTHER's own run, RUN in the fixture's rows, had no routing row naming it: nothing of WS's is touched)
        assert (f'RUN_SCOPE#{RUN}', 'META') in _routing_rows(engineering)
        assert ('RUN_SCOPES', f'{WS}#RUN#{RUN}') in _routing_rows(engineering)


def test_run_ids_are_the_runs_whose_meta_the_page_holds() -> None:
    keys = [{'pk': f'WS#{WS}#RUN#{RUN}', 'sk': 'META'}, {'pk': f'WS#{WS}#RUN#{RUN}', 'sk': 'TASK#t1'},
            {'pk': f'WS#{WS}#RUNLIST#2026-11', 'sk': f'2026-11-20T09:00:00#{RUN}'},
            {'pk': f'WS#{WS}#RUN#{OTHER_RUN}', 'sk': 'META'}, {'pk': f'WS#{OTHER}#RUN#x', 'sk': 'META'}]

    assert engineering_routing.run_ids(WS, keys) == [RUN, OTHER_RUN]


def test_keys_match_the_run_chains_own_builders() -> None:
    """LOCKSTEP with shared/engineering_run_scopes.py, once that module is in the tree (8.00.00, W3a)."""
    run_scopes = pytest.importorskip('shared.engineering_run_scopes')

    assert engineering_routing.routing_keys(WS, RUN) == [run_scopes.route_key(RUN), run_scopes.active_key(WS, RUN)]
