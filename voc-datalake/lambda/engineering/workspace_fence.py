"""The engineering agents' writers' fence (8.00.00, W7d; docs/multi-workspace.md "Export and delete").

Every other writer of a workspace's data asks shared/ws_repo.py ``workspace_is_active`` before it writes (the
ingestors, the processor, the aggregator, the jobs), so a workspace set to ``deleting`` gets nothing new while its
hard delete waits through its fence and sweeps; its request-path routes answer the one 404 once it is not active
(shared/request_workspace.py). The engineering agents' own writers do not pass through a route: the board API and
the broker (IAM-auth function URLs, engineering/freeze.py ``write_refusal``), the runtime's actions and the start
function (engineering/runtime/handler.py). They ask here, with the same rule and the same cache:

* the deployment's own literal scope (``default``) is never fenced here (no workspace's ``META`` speaks for it: the
  freeze and the move are its fence, engineering/freeze.py);
* any other scope is a workspace id (``default``'s id on a deployment the migration moved, or any workspace's): its
  writes go on only while that workspace's ``META`` says ``active`` (``workspace_open``). A missing ``META`` or any
  other status closes it; a read that fails raises (fail closed: the caller refuses, retryable).

Once closed, the board's and the broker's writes answer 409 ``workspace_not_active``, the start function refuses a
start, a restart, a signal, a docs publish and a models listing (a Stop still goes through), the runtime refuses
every action but the ones that end a run, and its tick stops each of the scope's live runs at once (handler.py
``_stop_closed_scope``), well inside the delete's 21-minute fence, so no engineering write lands after the sweep.
The read is the role's ``grantWorkspaceStatusRead`` (``pk``, ``sk``, ``status`` of ``WS#*`` / ``META``) with
``WORKSPACES_TABLE``.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Final

from shared.engineering_scope import DEFAULT_ENGINEERING_SCOPE, current_scope
from shared.tables import get_workspaces_table
from shared.workspace_ids import WORKSPACE_NOT_ACTIVE
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceStatusCache, scope_from_message, workspace_is_active

__all__ = ['NOT_ACTIVE_CODE', 'NOT_ACTIVE_MESSAGE', 'workspace_open']

#: The refusal's code and its words, the same for every engineering writer.
NOT_ACTIVE_CODE: Final = WORKSPACE_NOT_ACTIVE
NOT_ACTIVE_MESSAGE: Final = ('This workspace is not active (it is being deleted): its engineering agents start and '
                             'write nothing more.')

#: This warm container's statuses (300 s for an active workspace, 30 s for one that is not: ws_repo.py).
_CACHE: Final = WorkspaceStatusCache()


def _active(ws: str) -> bool:
    """Whether workspace ``ws``'s ``META`` says ``active`` (ws_repo.py ``workspace_is_active``); a container told no
    voc-workspaces cannot tell, and raises."""
    table = get_workspaces_table()
    if table is None:
        raise RuntimeError("the workspace's status cannot be read here (no WORKSPACES_TABLE)")
    # (the layer builds the scope, shared/ws_repo.py: a malformed id is refused there)
    return workspace_is_active(table, scope_from_message({WORKSPACE_FIELD: ws}), _CACHE)


#: The status read, by workspace id: the seam the suites stand in for (lambda/conftest.py, every workspace active).
STATUS: Callable[[str], bool] = _active


def workspace_open(scope: str | None = None) -> bool:
    """Whether the engineering scope ``scope`` (default: the running one) may still write: always for the
    deployment's literal ``default``, else while its workspace is active (the module docstring). A failed read
    raises."""
    found = current_scope() if scope is None else scope
    if found == DEFAULT_ENGINEERING_SCOPE:
        return True
    return STATUS(found)
