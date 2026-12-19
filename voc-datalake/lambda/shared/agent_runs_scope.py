"""Which scope an agent's run may have (docs/multi-workspace.md 3g3-r).

An agent's runs were the deployment's alone (shared/project_keys.py ``require_deployment`` with ``AGENT_RUNS_STORE``).
3g3-c Option A gave the deployment's engineering agents one workspace at the migration's cut-over: default's, whose id
``ENGINEERING_WORKSPACE`` names (shared/engineering_scope.py ``ENGINEERING_SCOPE``), and r2a let default's agents run
there. W1 (7.617.00) lets every workspace's product agents run in it: the run store, the step machine (``run_scope``,
the nodes' and conductor's gate), the heartbeat (its registry of workspaces with an agent on,
agents/heartbeat/registry.py) and the Agents API take the run's own workspace.

``runs_in`` stays the engineering scope's own workspace (never ``default``, no workspace's id): the engineering agents
keep their one scope until W4, and the plan's ``agent_run`` wait (agents/conductor/plan_decide.py) until W3.
"""
from __future__ import annotations

from typing import Final

from shared.engineering_scope import ENGINEERING_SCOPE
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

__all__ = ['run_scope', 'runs_in', 'runs_in_scope', 'runs_workspace']

#: The engineering scope's value before the cut-over (shared/engineering_scope.py), which names no workspace.
DEPLOYMENT_SCOPE: Final = 'default'


def runs_in(workspace: WorkspaceScope) -> bool:
    """Whether the engineering agents' runs (and, until W3, a plan's ``agent_run`` wait) may be in ``workspace``: only
    the engineering scope's own workspace, once it is one."""
    return ENGINEERING_SCOPE != DEPLOYMENT_SCOPE and workspace.ws == ENGINEERING_SCOPE


def runs_workspace() -> WorkspaceScope | None:
    """The engineering scope's workspace (once it is a workspace id), for a walk over the scopes the engineering agents
    run in and default's pass (the heartbeat, 3g3-r2b); None before the cut-over."""
    if ENGINEERING_SCOPE == DEPLOYMENT_SCOPE:
        return None
    return scope_from_message({WORKSPACE_FIELD: ENGINEERING_SCOPE})


def runs_in_scope(ws: str | None) -> bool:
    """Whether ``ws`` (None: the deployment's) is the engineering agents' scope (``runs_workspace``: the deployment's
    before the cut-over's step 7 deploy, the engineering scope's workspace after; 3g3-c slice 3)."""
    own = runs_workspace()
    return (own.ws if own is not None else None) == ws


def run_scope(workspace: WorkspaceScope | None) -> WorkspaceScope | None:
    """The scope a run's step is bound to: the deployment's (None), or the workspace its event names (W1: a workspace's
    product agents run in its own keys). The run was started in that scope by its own gates (the Agents API, the
    heartbeat), so a step never moves it to another."""
    return workspace
