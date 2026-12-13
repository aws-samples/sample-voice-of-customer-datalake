"""Which scope an agent's run may have (docs/multi-workspace.md 3g3-r, slice r2a).

An agent's runs were the deployment's alone: the run store, the step machine, the heartbeat and the Agents API refuse a
run in a workspace (shared/project_keys.py ``require_deployment`` with ``AGENT_RUNS_STORE``; api/agents_handler.py's
409). 3g3-c Option A gives the deployment's engineering agents one workspace at the migration's cut-over: default's,
whose id ``ENGINEERING_WORKSPACE`` names (shared/engineering_scope.py ``ENGINEERING_SCOPE``). r2a lets the agents'
runs have that same one workspace: default's agents, copied there by M2 (7.461.00) with their runs (3g3-r1), run there.

So a run is allowed in the deployment's scope (None), and in a workspace only when that workspace's id is the
engineering scope, which is never ``default`` (no workspace's id): without the setting, every workspace is refused
exactly as before. Any other workspace keeps its refusal until a later slice gives every workspace its runs.
"""
from __future__ import annotations

from typing import Final

from shared.engineering_scope import ENGINEERING_SCOPE
from shared.project_keys import AGENT_RUNS_STORE, require_deployment
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

__all__ = ['run_scope', 'runs_in', 'runs_in_scope', 'runs_workspace']

#: The engineering scope's value before the cut-over (shared/engineering_scope.py), which names no workspace.
DEPLOYMENT_SCOPE: Final = 'default'


def runs_in(workspace: WorkspaceScope) -> bool:
    """Whether an agent's run may be in ``workspace``: only the engineering scope's own workspace, once it is one."""
    return ENGINEERING_SCOPE != DEPLOYMENT_SCOPE and workspace.ws == ENGINEERING_SCOPE


def runs_workspace() -> WorkspaceScope | None:
    """The one workspace a run may be in (the engineering scope's, once it is a workspace id), for a walk over the
    scopes that have runs (the heartbeat, 3g3-r2b); None before the cut-over."""
    if ENGINEERING_SCOPE == DEPLOYMENT_SCOPE:
        return None
    return scope_from_message({WORKSPACE_FIELD: ENGINEERING_SCOPE})


def runs_in_scope(ws: str | None) -> bool:
    """Whether ``ws`` (None: the deployment's) is the engineering agents' scope (``runs_workspace``: the deployment's
    before the cut-over's step 7 deploy, the engineering scope's workspace after; 3g3-c slice 3)."""
    own = runs_workspace()
    return (own.ws if own is not None else None) == ws


def run_scope(workspace: WorkspaceScope | None) -> WorkspaceScope | None:
    """``workspace`` when a run may be there (None, the deployment; or the engineering scope's own workspace); else the
    store's own refusal (``NotPerWorkspaceError``, before anything is read), as for every workspace before."""
    if workspace is not None and runs_in(workspace):
        return workspace
    require_deployment(workspace, AGENT_RUNS_STORE)
    return None
