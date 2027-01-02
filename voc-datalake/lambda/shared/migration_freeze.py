"""The migration's freeze (docs/multi-workspace.md, "The cut-over mark", step 1, and "The scheduled jobs").

M3 freezes the deployment before its cut-over: it takes the migration lock and writes one row in voc-workspaces,
``MIGRATION#freeze`` / ``freeze``, which it removes when default opens to writes or a rollback lifts the freeze.
While the row is there, every scheduled job of the deployment's scope skips **the deployment's branch**, never a
workspace's: the schedules are shared, one rule per job or plugin that fans out to the deployment and to each
workspace, and after the mark the deployment has no branch at all (default runs as one of the workspaces).

While it is there, every write in the deployment's scope also answers a retryable 503 (shared/deployment_freeze.py,
M3-2, the API's, the webhooks' and the chat stream's refusals, behind a 30-second cache), and so does every write in
the workspace the cut-over's mark names (shared/migration_mark.py) or the ``default`` slug's guard names
(shared/platform_workspaces.py ``guard_default``), both read only while this row stands.

Only M3 writes the row: scripts/workspaces/migrate_cutover.py's freeze (7.431.00), which runs only as part of the
whole cut-over, under one hold of the migration lock (its command line refuses ``freeze --apply``: the freeze runs
only inside ``run``), and ``unfreeze``, which lifts M3's own row before any mark. Until a cut-over runs, nothing sets
it, and no job skips anything in production. A reader holds GetItem on this one key, its keys only
(lib/utils/workspace-resolution-grants.ts ``grantMigrationFreezeRead``, LOCKSTEP with ``FREEZE_READ_ATTRIBUTES``),
but voc-retention, which also reads M3's hold on it (below).

**M3's hold** (7.533.00, the design's step 6): ``run --hold`` ends with the freeze standing and the migration lock
free, the hold's end (``hold_until``) on the row. A run of the deployment's scope that finds the lock free reads the
row's holder and that end (``held_until``; voc-retention alone, ``migrationHoldReadStatement``, LOCKSTEP with
``HOLD_READ_ATTRIBUTES``) and waits while the hold stands, at most ``HOLD_CAP_SECONDS`` past its start (TENETS.md D5).

The API's, the webhooks' and the chat stream's readers (M3-2, 7.551.00) read the row's keys only; the row carries
more (its holder, when, the release and the operator; the hold's ``held_at`` and ``hold_until``; step 7's
``opening_begun_at``). The agents role's freeze, mark and ``default`` guard reads are merged into its
workspace-resolution statement (M3-2, ``grantWorkspaceMembershipWithFreezeRead``, so the role keeps one policy), and
that statement lets it read the resolver's attribute names, ``migrated_to`` and ``workspace_id`` on this key, the
mark's and the guard's. So M3 puts no attribute named ``role``, ``status``, ``name``, ``slug``, ``migrated_to`` or
``workspace_id`` on this row, and none of the first four on the mark or the guard; the mark has no ``workspace_id``
and the guard no ``migrated_to`` (the mark names default by ``migrated_to``, the guard by ``workspace_id``). M3
writes this row and the mark; the guard is M2's, written by its create-default step (shared/platform_workspaces.py
``create_default``), never M3's (a precondition, docs/multi-workspace.md, (e5);
shared/test/test_freeze_rows_attributes.py pins every writer of the three rows as built: the freeze row's put and
its two updates, the hold's and step 7's).
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any, Final

from shared.indexes import TABLE_KEY

#: The freeze row's partition in voc-workspaces (a control-plane row, never a workspace's ``WS#…``).
FREEZE_PARTITION: Final = 'MIGRATION#freeze'
FREEZE_KEY: Final = {'pk': FREEZE_PARTITION, 'sk': 'freeze'}
#: What a reader reads of the row: its keys alone (its presence is the freeze).
FREEZE_READ_ATTRIBUTES: Final = TABLE_KEY
#: The freeze row's hold (7.533.00): its end and its start, written by M3's ``run --hold`` (its one home: the script
#: takes both names from here).
HOLD_UNTIL: Final = 'hold_until'
HELD_AT: Final = 'held_at'
#: What M3's hold's reader reads (voc-retention): the keys, the freeze's holder, the hold's start and its end.
HOLD_READ_ATTRIBUTES: Final = ('pk', 'sk', 'holder', HELD_AT, HOLD_UNTIL)
#: M3's own freeze row's holder starts so: its one home (scripts/workspaces/migrate_cutover.py takes it).
M3_HOLDER_PREFIX: Final = 'migration-m3-'
#: The longest hold, its one home (scripts/workspaces/migrate_cutover.py's ``--hold-max`` cap takes it): a hold's
#: end past its start by more is read as this cap's, so no row holds a run of the deployment's scope for longer.
HOLD_CAP_SECONDS: Final = 4 * 3600


def deployment_frozen(workspaces: Any) -> bool:
    """Whether M3's freeze row is set: one strongly consistent GetItem of its key, its keys only. A failed read raises
    (never read as not frozen: a job that cannot tell skips nothing silently, it fails and is retried)."""
    response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
                                   ProjectionExpression=', '.join(FREEZE_READ_ATTRIBUTES))
    return bool(response.get('Item'))


def aware_time(value: object) -> datetime | None:
    """An ISO time with its offset, or None (not a text, malformed, or naive: never compared with an aware now)."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def held_until(workspaces: Any, now: datetime) -> datetime | None:
    """The end of M3's hold while it stands, else None: one strongly consistent GetItem of the freeze row
    (``HOLD_READ_ATTRIBUTES``). Held only while the row is M3's own (``M3_HOLDER_PREFIX``) and its ``hold_until``,
    capped at ``held_at`` (when the hold was recorded) plus ``HOLD_CAP_SECONDS``, is still ahead. No row, another's,
    no hold's end (a run that stopped, not held), or no ``held_at`` to cap it by: nothing held. A failed read raises
    (never read as not held:
    the job fails, named, and an admin reruns it; a window, the next day's run)."""
    row = hold_row(workspaces)
    until = hold_end(row) if row is not None else None
    return until if until is not None and until > now else None


def hold_end(row: Mapping[str, Any]) -> datetime | None:
    """A freeze row's hold's end (7.540.00: the one reader of ``hold_until``, the take's wait and the alarm's check
    alike): its ``hold_until``, capped at its ``held_at`` plus ``HOLD_CAP_SECONDS``; None when either is no time with
    its offset (no hold, or one nothing can cap)."""
    until, held_at = aware_time(row.get(HOLD_UNTIL)), aware_time(row.get(HELD_AT))
    if until is None or held_at is None:
        return None
    return min(until, held_at + timedelta(seconds=HOLD_CAP_SECONDS))


def hold_row(workspaces: Any) -> dict[str, Any] | None:
    """M3's freeze row as the hold's readers read it (``HOLD_READ_ATTRIBUTES``, one strongly consistent GetItem), or
    None when there is no row or it is not M3's own (``M3_HOLDER_PREFIX``). A failed read raises."""
    row = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
                              ProjectionExpression=', '.join(HOLD_READ_ATTRIBUTES)).get('Item')
    if not row or not str(row.get('holder') or '').startswith(M3_HOLDER_PREFIX):
        return None
    return dict(row)
