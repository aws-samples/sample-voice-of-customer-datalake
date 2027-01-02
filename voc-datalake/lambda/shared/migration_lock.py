"""The migration lock (docs/multi-workspace.md, "The migration into `default`", precondition 7; addition 1).

One deployment-wide row in voc-aggregates, ``MIGRATION#lock`` / ``LOCK``, held by one holder at a time:

* the migration (``MIGRATION_HOLDER_PREFIX``): M2's steps while they create default, add the members (one hold for the
  pass, renewed) or copy a page (scripts/workspaces/migrate_copy.py), M3 from its freeze to its last step before
  writes open (migrate_cutover.py) and M4's rollback during the hold (migrate_rollback.py);
* an erasure or a retention window of the deployment's scope, from its first step to its last
  (jobs/retention/handler.py; shared/export_jobs.py's ``ERASURE_HOLDER_PREFIX`` and the run's id): so no page of M2
  copies into default an item the erasure is about to delete from the deployment after it already walked default.

A holder takes it while it is free (no row, a released one, or one taken more than ``STALE_AFTER`` ago, the rule of
every erasure lock: shared/source_erasure.py) or already its own (a hand-over taking it again); renews ``locked_at``
at each hand-over; marks it released when it ends (UpdateItem, never a delete). A renewal or a release names its
holder, so a holder whose stale lock was taken over never touches its successor's. ``holder`` is the live holder, if
any: the migration's dry run refuses while there is one.

A taker refused marks the row as wanted (``wanted_by``, ``wanted_at``; renewed at each refused try). Another
holder's take leaves the mark (an update, never a whole-row put: a mark made between M2's check and its take of a page
survives, and M2 sees it before its next page); the marker clears its own once it takes the lock, and a mark lapses
after ``WANTED_FOR``. ``wanted`` reads it back from the one row: so M2 yields to an erasure that tries the lock between
its pages (a copy step) or before its pass (the member pass, which then holds the lock throughout) without reading any
job's row.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.aws import consistent_item, is_conditional_check_failure, update_unless_condition_fails
from shared.source_erasure import STALE_AFTER, stamp_own_lock

# The production importer is voc-retention (jobs/retention/migration_hold.py, whose freeze check reads ``holder`` too,
# 7.603.00); ``holder`` and the key are also read by the migration's dry run and ``wanted`` by its copy steps, both
# operator scripts, and stay out of the exported names.
__all__ = [
    'MigrationLockHeld',
    'release',
    'renew',
    'take',
]

#: The lock's row in voc-aggregates (a deployment-scope key: no workspace has one).
MIGRATION_LOCK_KEY: Final[Mapping[str, str]] = {'pk': 'MIGRATION#lock', 'sk': 'LOCK'}
#: An erasure or a retention window of the deployment's scope holds it as ``erasure-{run id}``, the name it holds a
#: workspace's export lock under (shared/export_jobs.py ``ERASURE_HOLDER_PREFIX``, the prefix's one home).
#: The migration's steps hold it as ``migration-{step id}`` (M2's steps, M3's cut-over and M4's rollback).
MIGRATION_HOLDER_PREFIX: Final = 'migration-'
#: The holder's attribute: ``job_id``, as on every erasure lock (shared/source_erasure.py ``stamp_own_lock``).
_HOLDER: Final = 'job_id'
_LOCKED_AT: Final = 'locked_at'
_RELEASED_AT: Final = 'released_at'
_WANTED_BY: Final = 'wanted_by'
_WANTED_AT: Final = 'wanted_at'
#: How long a refused taker's mark stands: an erasure tries again every 30 seconds while it waits
#: (jobs/retention/handler.py), so a live one renews it four times over; one that stopped trying lapses.
WANTED_FOR: Final = timedelta(minutes=2)


class MigrationLockHeld(Exception):
    """Another holder has the migration lock: the caller waits (an erasure hands over and tries again, failing, named,
    only past its cap of waits: jobs/retention/migration_hold.py)."""


def take(table: Any, holder_id: str, now: datetime, *, mark: bool = True) -> None:
    """Take the lock for ``holder_id`` while it is free or already ``holder_id``'s (a conditional update, so two takers
    never both win; another taker's mark left on the row); ``MigrationLockHeld`` when another holder has it, the row
    first marked as wanted by ``holder_id`` (``_mark_wanted``) unless ``mark`` is False (a taker that will not try
    again). A taker that had marked the row clears its own mark once it holds the lock (``_clear_own_mark``)."""
    if not holder_id:
        raise ValueError('a migration lock holder is named')
    try:
        before = table.update_item(
            Key=dict(MIGRATION_LOCK_KEY), UpdateExpression='SET #holder = :me, #locked = :now REMOVE #released',
            # A row with no locked_at names no live holder (``holder`` reads it free): free here too.
            ConditionExpression=('attribute_not_exists(pk) OR attribute_exists(#released) OR attribute_not_exists(#locked) '
                                 'OR #locked < :stale OR #holder = :me'),
            ExpressionAttributeNames={'#released': _RELEASED_AT, '#locked': _LOCKED_AT, '#holder': _HOLDER},
            ExpressionAttributeValues={':stale': (now - STALE_AFTER).isoformat(), ':me': holder_id,
                                       ':now': now.isoformat()},
            ReturnValues='ALL_OLD')
    except ClientError as error:
        if is_conditional_check_failure(error):
            if mark:
                _mark_wanted(table, holder_id, now)
            raise MigrationLockHeld from error
        raise
    if (before.get('Attributes') or {}).get(_WANTED_BY) == holder_id:
        _clear_own_mark(table, holder_id)


def _clear_own_mark(table: Any, holder_id: str) -> None:
    """Remove the row's mark while it is still ``holder_id``'s (another taker may have marked it since). Advisory: a
    clear that fails leaves a mark ``wanted`` reads as satisfied while ``holder_id`` is the row's holder, and that
    lapses after ``WANTED_FOR`` (a step yielding to it meanwhile stops early, the safe direction)."""
    try:
        table.update_item(Key=dict(MIGRATION_LOCK_KEY), UpdateExpression='REMOVE #wanted_by, #wanted_at',
                          ConditionExpression='#wanted_by = :me',
                          ExpressionAttributeNames={'#wanted_by': _WANTED_BY, '#wanted_at': _WANTED_AT},
                          ExpressionAttributeValues={':me': holder_id})
    except (ClientError, BotoCoreError):
        return


def _mark_wanted(table: Any, holder_id: str, now: datetime) -> None:
    """Mark the held row as wanted by ``holder_id`` now, while it still exists and is another's. Advisory: a mark that
    fails (the row freed meanwhile, a throttle) is dropped, the refusal standing; its only cost is that a holder that
    yields to a mark (M2: a copy step before each page, the member pass before it starts) is not told, and a copy step
    releases between pages anyway (the member pass holds the lock for its whole pass, a few minutes)."""
    try:
        table.update_item(
            Key=dict(MIGRATION_LOCK_KEY), UpdateExpression='SET #wanted_by = :me, #wanted_at = :now',
            ConditionExpression='attribute_exists(pk) AND #holder <> :me',
            ExpressionAttributeNames={'#wanted_by': _WANTED_BY, '#wanted_at': _WANTED_AT, '#holder': _HOLDER},
            ExpressionAttributeValues={':me': holder_id, ':now': now.isoformat()})
    except (ClientError, BotoCoreError):
        return


def wanted(table: Any, now: datetime) -> str | None:
    """Who was refused the lock within ``WANTED_FOR`` and has not taken it since (the row's mark, unless it names the
    row's own holder: that taker has it), or None: one strongly consistent GetItem. A failed read raises."""
    row = consistent_item(table, MIGRATION_LOCK_KEY, ('pk', _WANTED_BY, _WANTED_AT, _HOLDER))
    if row is None:
        return None
    wanted_at, wanted_by = row.get(_WANTED_AT), row.get(_WANTED_BY)
    if not isinstance(wanted_at, str) or wanted_at < (now - WANTED_FOR).isoformat():
        return None
    if not isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):
        return None
    return wanted_by


def _update(table: Any) -> Any:
    return lambda **request: table.update_item(Key=dict(MIGRATION_LOCK_KEY), **request)


def renew(table: Any, holder_id: str, now: datetime) -> bool:
    """Renew ``locked_at`` while ``holder_id`` still holds the lock, unreleased: True when renewed, False (nothing
    written) when it no longer does (released, gone stale and taken over, or never taken). An erasure's hand-over
    ignores the answer; M2's member pass stops on False, refused (it checks every 25 adds and after its last, so a
    takeover is always seen). Other AWS errors raise."""
    return update_unless_condition_fails(
        table, Key=dict(MIGRATION_LOCK_KEY), UpdateExpression='SET #locked = :now',
        ConditionExpression='attribute_exists(pk) AND #holder = :me AND attribute_not_exists(#released)',
        ExpressionAttributeNames={'#locked': _LOCKED_AT, '#holder': _HOLDER, '#released': _RELEASED_AT},
        ExpressionAttributeValues={':now': now.isoformat(), ':me': holder_id})


def release(table: Any, holder_id: str, now: datetime) -> None:
    """Mark the lock released, only while ``holder_id`` still holds it (a no-op otherwise)."""
    stamp_own_lock(_update(table), holder_id, now, _RELEASED_AT)


def holder(table: Any, now: datetime) -> str | None:
    """The live holder (unreleased, taken within ``STALE_AFTER``), or None: one strongly consistent GetItem. A failed
    read raises (never read as free)."""
    row = consistent_item(table, MIGRATION_LOCK_KEY, ('pk', _HOLDER, _LOCKED_AT, _RELEASED_AT))
    if row is None or row.get(_RELEASED_AT):
        return None
    locked_at, holder_id = row.get(_LOCKED_AT), row.get(_HOLDER)
    if not isinstance(locked_at, str) or locked_at < (now - STALE_AFTER).isoformat():
        return None
    return holder_id if isinstance(holder_id, str) and holder_id else None
