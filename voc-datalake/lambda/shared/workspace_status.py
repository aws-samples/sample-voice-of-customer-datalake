"""Whether a workspace job's workspace is active, as the job workers ask it between pages."""
from __future__ import annotations

from shared.tables import get_workspaces_table
from shared.ws_repo import WorkspaceScope, WorkspaceStatusCheck


def workspace_active(scope: WorkspaceScope) -> bool:
    """Whether ``scope``'s workspace is active (shared/ws_repo.py ``workspace_is_active``: 300 s an active answer, 30 s
    a not-active one, per check). A failed read raises."""
    return WorkspaceStatusCheck(get_workspaces_table())(scope)
