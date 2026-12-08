"""The migration's mark (docs/multi-workspace.md, "The cut-over mark", step 4).

M3 writes one row in voc-workspaces, ``MIGRATION#mark`` / ``mark``, naming default's id as where the deployment
moved (``migrated_to``), with the release, the verified digests' summary, when and the operator; conditioned on no
mark and on the freeze row being M3's own (scripts/workspaces/migrate_cutover.py, M3-4). From then on the deployment
has moved for good (the migration is forward-only once writes open; before that only M4's rollback removes the
mark): a freeze never starts again (``marked``), and an erasure of the deployment's scope still reaches default's
copies (shared/platform_workspaces.py ``migrating_default``), though default is no longer ``migrating``.

A reader holds GetItem on this one key, these attributes only (lib/stacks/retention-worker.ts, LOCKSTEP with
``MARK_KEY`` and ``MARK_READ_ATTRIBUTES``).
"""
from __future__ import annotations

from typing import Any, Final

from shared.aws import consistent_item
from shared.migration_freeze import deployment_frozen
from shared.workspace_ids import is_workspace_id

#: The mark's partition in voc-workspaces (a control-plane row, never a workspace's ``WS#…``).
MARK_PARTITION: Final = 'MIGRATION#mark'
MARK_KEY: Final = {'pk': MARK_PARTITION, 'sk': 'mark'}
#: The attribute naming the workspace the deployment moved into.
MIGRATED_TO: Final = 'migrated_to'
#: What a reader reads of the row: its keys and where the deployment moved.
MARK_READ_ATTRIBUTES: Final = ('pk', 'sk', MIGRATED_TO)


def marked_workspace(workspaces: Any) -> str | None:
    """The workspace the mark names (``migrated_to``), else None (no mark, or one naming no workspace id): one strongly
    consistent GetItem of its key, ``MARK_READ_ATTRIBUTES`` only. A failed read raises (never read as no mark)."""
    ws = (consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES) or {}).get(MIGRATED_TO)
    return ws if isinstance(ws, str) and is_workspace_id(ws) else None


class MalformedMark(Exception):
    """A mark row is there but names no workspace id: never read as no mark by a reader whose "no mark" would let a
    job miss data (``mark_names``)."""


def mark_names(workspaces: Any) -> str | None:
    """The workspace the mark names, None when there is no mark row, and ``MalformedMark`` for a row naming no
    workspace id (M3-4 part 2: M3 writes a well-formed mark only, so such a row is a fault to stop on). The strict
    reader of ``marked_workspace``'s one GetItem, for a reader that must fail closed: ``migrating_default``, whose
    "no mark" under the freeze would let a deployment erasure miss default's copies while ``deployment_moved`` (any
    row) still lets it run. A failed read raises."""
    row = consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES)
    if row is None:
        return None
    ws = row.get(MIGRATED_TO)
    if not isinstance(ws, str) or not is_workspace_id(ws):
        raise MalformedMark
    return ws


def deployment_moved(workspaces: Any) -> bool:
    """Whether the deployment has moved and writes are open: a mark row is there (any mark, a malformed one too: only
    an absent row is "not moved", so a guard that reads it never fails open) and M3's freeze row is gone
    (shared/migration_freeze.py; M3 lifts it as default opens to writes). From then on default's partitions hold its
    own data too, so an erasure that stays the deployment's must not run (jobs/retention/handler.py
    ``DeploymentMoved``). One or two strongly consistent GetItems (the freeze row only when a mark exists); a failed
    read raises (never read as not moved)."""
    return consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES) is not None and not deployment_frozen(workspaces)
