"""voc-workspace-delete's ``agents`` sweep and the engineering agents' settings of a workspace (3g3-c, slice c1).

A workspace's hard cap and setup guide (``WS#{ws}#SETTINGS#engineering``, ``#SETTINGS#engineering_setup``, each with
its ``LOG#`` history) are listed in its agents registry by every save (shared/engineering_settings_rows.py), so the
sweep deletes both partitions in full; another workspace's and the deployment's settings stay."""
from __future__ import annotations

import json
from datetime import UTC, datetime

from engineering.settings import read_hard_cap, save_hard_cap
from jobs.workspace_delete.test.conftest import (
    OTHER,
    WS,
    World,
    request_job,
    run_to_the_end,
    seed_deployment,
    seed_workspace,
)
from shared.agents_engineering_setup_routes import read_setup, save_setup
from shared.ws_repo import WorkspaceScope

AT = datetime(2026, 12, 4, 15, tzinfo=UTC)


def _save_both(world: World, scope: WorkspaceScope | None) -> None:
    save_hard_cap(world.agents, on=True, by='admin', at=AT, workspace=scope)
    save_hard_cap(world.agents, on=False, by='admin', at=AT, workspace=scope)
    save_setup(world.agents, revision=0, steps={'triage': 'done'}, intro='started', by='admin', at=AT, workspace=scope)


def test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others(world: World) -> None:
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    seed_deployment(world)
    event = request_job(world)
    for scope in (WorkspaceScope(WS), WorkspaceScope(OTHER), None):
        _save_both(world, scope)
    ours = [row for row in world.agents.scan()['Items'] if str(row['pk']).startswith(f'WS#{WS}#')]
    # (the two rows, three history rows and two registry rows)
    assert sorted(row['pk'].split('#', 2)[2] for row in ours) == sorted(
        ['AGENT_REGISTRY', 'AGENT_REGISTRY', *['SETTINGS#engineering'] * 3, *['SETTINGS#engineering_setup'] * 2])
    others = _rows_outside_the_workspace(world)

    assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    assert not any(str(row['pk']).startswith(f'WS#{WS}#') for row in world.agents.scan()['Items'])
    assert _rows_outside_the_workspace(world) == others  # another workspace's and the deployment's, as they were
    assert read_setup(world.agents, workspace=WorkspaceScope(OTHER))['steps']['triage'] == 'done'
    assert read_hard_cap(world.agents).updated_by == 'admin'


def _rows_outside_the_workspace(world) -> list[str]:
    """voc-agents' rows outside ``WS``'s partitions, each as sorted JSON, in order."""
    return sorted(json.dumps(row, sort_keys=True, default=str) for row in world.agents.scan()['Items']
                  if not str(row['pk']).startswith(f'WS#{WS}#'))
