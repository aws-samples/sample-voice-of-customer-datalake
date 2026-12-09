"""3h-M3, the cut-over's step 7, the opening's close (docs/multi-workspace.md, "The cut-over mark"; M3-5): the writer.

The last write of the cut-over, after step 7's last check of the deployment's side (``migrate_cutover.close_held``)
and after everything else of the opening (the routes, their record, the counters, voc-mp-k's ``open_writes``, whose
last write is ``drop_saved_links``). One TransactWriteItems, so default never takes writes without the schedules
taking it, nor the other way round:

0. the mark (voc-workspaces ``MIGRATION#mark`` / ``mark``) names default (``migrated_to``): the close never opens a
   workspace the mark does not name, nor any without a mark;
1. the migration lock (voc-aggregates ``MIGRATION#lock`` / ``LOCK``) is this run's live hold: its ``job_id``, not
   released, renewed within ``STALE_AFTER`` (the boundary as shared/migration_lock.py ``holder`` reads it, the mark's
   own check);
2. default's ``META`` reads ``active`` (the mark's own transaction turned it so);
3. default's listing row (``WORKSPACES`` / its name and id, shared/platform_workspaces.py ``listing_sort_key``) goes
   from ``migrating`` to ``active``, only while it names default and reads ``migrating``: from here the scheduled
   workers take default as one of their workspaces (shared/workspace_listing.py), and the delete routes may reach it
   (7.497.00's belt refuses it before);
4. the freeze row is deleted, only while it is the one this run holds (its ``holder``): from here default and the
   deployment's old addresses take writes (M3-2's middleware answers 503 only under the freeze row).

``migrate_cutover.delete_freeze_row`` refuses under any mark, so the ordinary lift never opens writes: this is the
only path from a mark to open writes (M4's rollback is the other way back, not built here). A cancelled transaction
names the first condition that failed, in that order (``REASONS``; each fails closed and covers its absent row
too): ``mark_not_default`` (no mark, or one naming another workspace), ``lock_lost``, ``default_not_active``,
``listing_not_migrating`` (no row at that key, one naming another workspace, or another status), ``freeze_foreign``
(no freeze row, or another run's); one cancelled for another cause (contention, throttling) wrote nothing and refuses
``close_cancelled``; any other error raises (``migrate_cutover.close_held`` answers it ``close_unanswered``, the
freeze row read again to say whether writes opened: with no answer, the close may have landed). Its token is derived
from the run's holder (``close_token``), distinct from the mark's (the holder itself), so botocore's own retry of a
close whose answer was lost, which resends the same body, is DynamoDB's idempotent replay; a retry rebuilt later has
another stale bound and is refused as a mismatch (it raises, safely). That replay is DynamoDB's, not tested here.
"""
from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import datetime
from typing import Any, Final

import migrate_mark as mark_writer  # this folder: the live hold's check and the sender, the mark's own (M3-4 part 2)

from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO
from shared.platform_workspaces import LISTING_PK, listing_sort_key
from shared.workspace_ids import ACTIVE, MIGRATING, is_workspace_id, ws_key

#: The refusals, one spelling each (scripts/workspaces/migrate_cutover.py reports them by these names).
MARK_NOT_DEFAULT: Final = 'mark_not_default'
LOCK_LOST: Final = 'lock_lost'
DEFAULT_NOT_ACTIVE: Final = 'default_not_active'
LISTING_NOT_MIGRATING: Final = 'listing_not_migrating'
FREEZE_FOREIGN: Final = 'freeze_foreign'
#: The transaction's entries' refusals, in its entries' order (``close_items``).
REASONS: Final = (MARK_NOT_DEFAULT, LOCK_LOST, DEFAULT_NOT_ACTIVE, LISTING_NOT_MIGRATING, FREEZE_FOREIGN)
#: A transaction cancelled for another cause than a condition (contention, throttling): nothing was written.
CLOSE_CANCELLED: Final = 'close_cancelled'
#: The namespace of the close's request tokens (``close_token``): fixed, so a run's token is the same on a retry.
_TOKEN_NAMESPACE: Final = uuid.UUID('6f1c9d1e-3b5a-5d2e-9a7f-2c4b8e0d7a13')


def close_token(holder: str) -> str:
    """The close's ClientRequestToken: a UUID derived from the run's holder (36 characters, DynamoDB's limit), never
    the mark's own token (the holder itself), since one token sent with other items is refused as a mismatch."""
    return str(uuid.uuid5(_TOKEN_NAMESPACE, f'{holder}#close'))


def listing_key(default: str, name: str | None) -> dict[str, str]:
    """Default's listing row's key, from its ``META``'s name (``ValueError`` for a default that is no workspace id or
    no name: nothing is sent)."""
    if not is_workspace_id(default):
        raise ValueError('the close opens a workspace id only')
    if not name:
        raise ValueError("the close needs default's name, its listing row's key")
    return {'pk': LISTING_PK, 'sk': listing_sort_key(name, default)}


def close_items(default: str, listing: dict[str, str], *, workspaces_table: str, aggregates_table: str,
                freeze_holder: str, holder: str, now: datetime) -> list[dict[str, Any]]:
    """The transaction's five entries (the module docstring's order), in the resource client's plain values."""
    return [
        mark_writer.condition_check(workspaces_table, MARK_KEY, '#to = :default', {'#to': MIGRATED_TO},
                                    {':default': default}),
        mark_writer.live_hold_check(aggregates_table, holder, now),
        mark_writer.condition_check(workspaces_table, {'pk': ws_key(default), 'sk': 'META'}, '#status = :active',
                                    {'#status': 'status'}, {':active': ACTIVE}),
        mark_writer.status_move(workspaces_table, listing, MIGRATING,
                                condition='workspace_id = :default AND #status = :from',
                                values={':default': default}),
        {'Delete': {'TableName': workspaces_table, 'Key': dict(FREEZE_KEY),
                    **mark_writer.held_freeze(freeze_holder)}},
    ]


def write_close(transact: Callable[..., Any], items: list[dict[str, Any]], holder: str) -> str | None:
    """Send the close's transaction, its token ``close_token(holder)`` (the mark's sender, ``mark_writer.send``):
    None when written, else the refusal (``REASONS``, ``CLOSE_CANCELLED``); any other error raises."""
    return mark_writer.send(transact, items, close_token(holder), REASONS, CLOSE_CANCELLED)
