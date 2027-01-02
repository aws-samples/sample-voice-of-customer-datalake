"""The store scope of the engineering agents' own rows in voc-agents (8.00.00, W4: every workspace's own).

An engineering agent, its flows, its runs, its Run now requests and its issue claims are keyed in the current
engineering scope (shared/engineering_scope.py ``current_scope``: the workspace an agents API request names, once
resolved, the workspace a worker's run is in, the workspace the heartbeat walks; with none set, the deployment's own
scope). ``engineering_runs_workspace`` is that scope as voc-agents' store scope (shared/agents_store.py
``workspace=``): None for ``default``, the deployment's ``AGENT#…`` rows; a workspace's ``WS#{ws}#AGENT#…`` otherwise.

shared/agent_runs_scope.py ``runs_workspace`` stays the deployment's own scope (the migration's default id, or None):
the freeze's reader of where the deployment's engineering agents moved (shared/deployment_freeze_routes.py).
"""
from __future__ import annotations

from shared.engineering_scope import current_scope, workspace_id_of_scope
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

__all__ = ['engineering_runs_in_scope', 'engineering_runs_workspace']


def engineering_runs_workspace() -> WorkspaceScope | None:
    """The current engineering scope's store scope: None for ``default``, else its workspace."""
    ws = workspace_id_of_scope(current_scope())
    return None if ws is None else scope_from_message({WORKSPACE_FIELD: ws})


def engineering_runs_in_scope(ws: str | None) -> bool:
    """Whether ``ws`` (None: the deployment's) is the current engineering scope's workspace."""
    return workspace_id_of_scope(current_scope()) == ws
