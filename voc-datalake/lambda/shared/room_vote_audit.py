"""The audit row of a room vote opened or closed (8.00.00; TENETS.md D4): one row per accepted open or close of
``POST /voting-sessions`` and ``POST /voting-sessions/{id}/close`` (api/ballots_handler.py).

The row has the write audit's shape (shared/write_audit.py ``write_row``, on wt/split-s4b: ``kind`` ``write``, the
route as declared, the ids, the actor, the release, the status, the scope, the time), with two differences the ballots
API needs, so it is built here, not by that module's middleware:

- the actor is its KIND alone (``admin``, ``user``, ``mcp``, ``agent``, ``plan``: shared/delete_audit.py
  ``actor_from_event``), never the facilitator's sub: the ballots API names no facilitator in what it records beyond
  the session row itself;
- the target is the row's id and its project's, never the session id: that id is the credential the room's QR carries
  (the module docstring of api/ballots_handler.py), and an audit trail must not hand out a vote.

WHERE: a workspace's room vote in the workspace's own audit, ``AUDIT#WS#{ws}`` in voc-workspaces (shared/workspace.py
``audit_key``); the deployment's in ``AUDIT#write#{YYYY-MM-DD}`` of voc-aggregates (the write audit's deployment
partition). Sort key ``{at}#{random}`` (``audit_sort_key``), put only if new (shared/audit_rows.py), no ``ttl``.

A row that cannot be written never fails the open or the close (it has landed): the failure is logged (the operation
and the error's type) and counted (``WriteAuditFailures``), as the write audit does.

When wt/split-s4b lands, ``room_vote_row`` may build its row with ``write_audit.write_row`` (passing the kind-only actor
and ``DEPLOYMENT_SCOPE``) and the two constants below are that module's; the row stays the same.
"""
from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from typing import Any, Final

from shared.audit_rows import put_new_audit_row
from shared.delete_audit import actor_from_event
from shared.logging import logger, metrics
from shared.raw_versions import UNKNOWN_VERSION
from shared.timestamps import now_iso
from shared.workspace import audit_key, audit_sort_key
from shared.ws_repo import WorkspaceScope

__all__ = ['CLOSE_OPERATION', 'OPEN_OPERATION', 'record_room_vote', 'room_vote_row']

#: The write audit's row kind, deployment partition and deployment scope (shared/write_audit.py).
WRITE_KIND: Final = 'write'
DEPLOYMENT_AUDIT_PREFIX: Final = 'AUDIT#write#'
DEPLOYMENT_SCOPE: Final = 'deployment'
#: The two routes, as declared.
OPEN_OPERATION: Final = 'POST /voting-sessions'
CLOSE_OPERATION: Final = 'POST /voting-sessions/<session_id>/close'
#: Each id is cut to this many characters.
_MAX_ID_CHARS: Final = 200


def room_vote_row(*, operation: str, target: Mapping[str, object], kind: str, status: int,
                  workspace: WorkspaceScope | None, at: str, version: str) -> dict[str, Any]:
    """The row of one open or close of a room vote in ``workspace``'s audit, or the deployment's of ``at``'s day."""
    scope = workspace.ws if workspace is not None else DEPLOYMENT_SCOPE
    pk = audit_key(workspace.ws) if workspace is not None else f'{DEPLOYMENT_AUDIT_PREFIX}{at[:10]}'
    ids = {str(name): value[:_MAX_ID_CHARS] for name, value in target.items() if isinstance(value, str) and value}
    return {'pk': pk, 'sk': audit_sort_key(at), 'kind': WRITE_KIND, 'operation': operation, 'target': ids,
            'actor': {'kind': kind}, 'version': version, 'status': status, 'scope': scope, 'at': at}


def record_room_vote(*, operation: str, event: Mapping[str, Any], target: Mapping[str, object],
                     workspace: WorkspaceScope | None, table_of: Callable[[WorkspaceScope | None], Any],
                     status: int = 200) -> None:
    """Write the row of an accepted open or close in the table ``table_of(workspace)`` names (voc-workspaces for a
    workspace's row, voc-aggregates for the deployment's), resolved here so that a table not configured is a failed row
    too; never raises (the module docstring)."""
    try:
        row = room_vote_row(operation=operation, target=target, kind=actor_from_event(event)['kind'], status=status,
                            workspace=workspace, at=now_iso(),
                            version=os.environ.get('APP_VERSION') or UNKNOWN_VERSION)
        put_new_audit_row(table_of(workspace), row)
    except Exception as exc:  # noqa: BLE001 - the audit row never fails the open or close it records
        logger.warning('Could not record a room vote', extra={'operation': operation,
                                                              'error_type': type(exc).__name__})
        metrics.add_metric(name='WriteAuditFailures', unit='Count', value=1)
