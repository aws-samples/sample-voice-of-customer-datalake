"""The migration lock (docs/multi-workspace.md, "The migration into `default`", precondition 7; addition 1).

One deployment-wide row in voc-aggregates, ``MIGRATION#lock`` / ``LOCK``, held by one holder at a time:

* the migration: M2 while it copies a page, M3 from its freeze to its last step before writes open, a rollback during
  the hold (``MIGRATION_HOLDER_PREFIX``; none is built yet);
* an erasure or a retention window of the deployment's scope, from its first step to its last
  (jobs/retention/handler.py; shared/export_jobs.py's ``ERASURE_HOLDER_PREFIX`` and the run's id): so no page of M2
  copies into default an item the erasure is about to delete from the deployment after it already walked default.

A holder takes it while it is free (no row, a released one, or one taken more than ``STALE_AFTER`` ago, the rule of
every erasure lock: shared/source_erasure.py) or already its own (a hand-over taking it again); renews ``locked_at``
at each hand-over; marks it released when it ends (UpdateItem, never a delete). A renewal or a release names its
holder, so a holder whose stale lock was taken over never touches its successor's. ``holder`` is the live holder, if
any: the migration's dry run refuses while there is one.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import consistent_item, is_conditional_check_failure
from shared.source_erasure import STALE_AFTER, stamp_own_lock

# The production importer is voc-retention (jobs/retention/migration_hold.py); ``holder`` and the key are read by the
# migration's dry run, an operator script, and stay out of the exported names.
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
#: The migration's steps hold it as ``migration-{step id}`` (M2, M3, a rollback: not built yet).
MIGRATION_HOLDER_PREFIX: Final = 'migration-'
#: The holder's attribute: ``job_id``, as on every erasure lock (shared/source_erasure.py ``stamp_own_lock``).
_HOLDER: Final = 'job_id'
_LOCKED_AT: Final = 'locked_at'
_RELEASED_AT: Final = 'released_at'


class MigrationLockHeld(Exception):
    """Another holder has the migration lock: the caller waits (an erasure hands over and tries again, failing, named,
    only past its cap of waits: jobs/retention/migration_hold.py)."""


def take(table: Any, holder_id: str, now: datetime) -> None:
    """Take the lock for ``holder_id`` while it is free or already ``holder_id``'s (a conditional put, so two takers
    never both win); ``MigrationLockHeld`` when another holder has it."""
    if not holder_id:
        raise ValueError('a migration lock holder is named')
    try:
        table.put_item(
            Item={**MIGRATION_LOCK_KEY, _HOLDER: holder_id, _LOCKED_AT: now.isoformat()},
            # A row with no locked_at names no live holder (``holder`` reads it free): free here too.
            ConditionExpression=('attribute_not_exists(pk) OR attribute_exists(#released) OR attribute_not_exists(#locked) '
                                 'OR #locked < :stale OR #holder = :me'),
            ExpressionAttributeNames={'#released': _RELEASED_AT, '#locked': _LOCKED_AT, '#holder': _HOLDER},
            ExpressionAttributeValues={':stale': (now - STALE_AFTER).isoformat(), ':me': holder_id})
    except ClientError as error:
        if is_conditional_check_failure(error):
            raise MigrationLockHeld from error
        raise


def _update(table: Any) -> Any:
    return lambda **request: table.update_item(Key=dict(MIGRATION_LOCK_KEY), **request)


def renew(table: Any, holder_id: str, now: datetime) -> None:
    """Renew ``locked_at`` while ``holder_id`` still holds the lock, unreleased; a no-op otherwise."""
    stamp_own_lock(_update(table), holder_id, now, _LOCKED_AT, f' AND attribute_not_exists({_RELEASED_AT})')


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
