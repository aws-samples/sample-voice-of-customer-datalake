"""3h-M3, the cut-over's step 4, the mark (docs/multi-workspace.md, "The cut-over mark"; M3-4 part 2): the writer.

One TransactWriteItems, so the mark never stands without the rest of it, nor the rest without the mark:

0. the mark (voc-workspaces ``MIGRATION#mark`` / ``mark``, shared/migration_mark.py), put only if there is none,
   naming default's id (``migrated_to``) with the release, the verified digests' summary (counts and digests only,
   ``summary_of``), when, the operator and the run's holder; M3 writes a well-formed mark only (default's id checked
   before anything is sent), so a malformed row is a fault every strict reader stops on (``migration_mark.mark_names``);
1. the freeze row is the one this run holds (its ``holder``, M3's own: a run that resumed an earlier run's freeze
   holds that row);
2. the migration lock (voc-aggregates ``MIGRATION#lock`` / ``LOCK``) is this run's live hold: its ``job_id``, not
   released, renewed within ``STALE_AFTER`` (the boundary as shared/migration_lock.py ``holder`` reads it);
3. default's ``META`` goes from ``migrating`` to ``active``, only while ``migrating``: default is no longer the
   migration's copy, and its members can read it by its address (it joins their switcher only at step 7, when the
   opening clears ``migration_pending``). Its listing row stays ``migrating`` until step 7 (M3-5's opening turns it
   ``active``): the scheduled workers take every ``active`` listing row (shared/workspace_listing.py, the adoption
   roll-up), and the design has the schedules take default only once writes open (round 1's F-1). That default
   answers its members' writes with a 503 until step 7 is M3-2's (voc-mp-d's), not built here.

A cancelled transaction names the first condition that failed, in that order (``REASONS``): ``marked``,
``freeze_foreign``, ``lock_lost``, ``default_not_migrating``; one cancelled for another cause (contention,
throttling) wrote nothing and refuses ``mark_cancelled``; any other error raises, for the run's error
(``migrate_cutover`` then leaves the freeze: with no answer, a mark may have landed). The token
is the run's holder, so a retry of a write whose answer was lost is DynamoDB's idempotent replay rather than its own
``marked`` (DynamoDB keeps a token for 10 minutes; one mark a run); that replay is DynamoDB's, not tested here.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any, Final, cast

from botocore.exceptions import ClientError

from shared.aws import CONDITION_FAILED, cancellation_codes
from shared.migration_freeze import FREEZE_KEY
from shared.migration_lock import MIGRATION_LOCK_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO
from shared.source_erasure import STALE_AFTER
from shared.workspace_ids import ACTIVE, MIGRATING, is_workspace_id, ws_key

#: The refusals, one spelling each (scripts/workspaces/migrate_cutover.py reports them by these names).
MARKED: Final = 'marked'
FREEZE_FOREIGN: Final = 'freeze_foreign'
LOCK_LOST: Final = 'lock_lost'
DEFAULT_NOT_MIGRATING: Final = 'default_not_migrating'
#: The transaction's entries' refusals, in its entries' order (``mark_items``).
REASONS: Final = (MARKED, FREEZE_FOREIGN, LOCK_LOST, DEFAULT_NOT_MIGRATING)
#: A transaction cancelled for another cause than a condition (contention, throttling): nothing was written, so the
#: run refuses by this name and lifts the freeze (round 2's S2-2), never keeps it as if a mark might have landed.
MARK_CANCELLED: Final = 'mark_cancelled'
TRANSACTION_CANCELED: Final = 'TransactionCanceledException'

#: The verified digests' summary the mark keeps (a row no erasure reaches, kept for good): at most this many entries,
#: each a short name and a count or a hex digest, so no key, id or address can ride in it (round 1's S-4).
SUMMARY_MAX_ENTRIES: Final = 64
_SUMMARY_NAME: Final = re.compile(r'[a-z][a-z0-9_]{0,63}')
_SUMMARY_DIGEST: Final = re.compile(r'[0-9a-f]{8,128}')


def summary_of(summary: object) -> dict[str, int | str]:
    """The summary as the mark keeps it; ``ValueError`` for an empty one, or anything but at most
    ``SUMMARY_MAX_ENTRIES`` names (lower-case words) each with a count (a non-negative int) or a hex digest."""
    if not isinstance(summary, Mapping):
        raise ValueError('the summary holds 1 to 64 entries')
    entries = cast('Mapping[object, object]', summary)
    if not entries or len(entries) > SUMMARY_MAX_ENTRIES:
        raise ValueError('the summary holds 1 to 64 entries')
    kept: dict[str, int | str] = {}
    for name, value in entries.items():
        if not isinstance(name, str) or _SUMMARY_NAME.fullmatch(name) is None:
            raise ValueError('the summary holds counts and digests only')
        is_count = isinstance(value, int) and not isinstance(value, bool) and value >= 0
        is_digest = isinstance(value, str) and _SUMMARY_DIGEST.fullmatch(value) is not None
        if not (is_count or is_digest):
            raise ValueError('the summary holds counts and digests only')
        kept[name] = cast('int | str', value)
    return kept


def mark_row_for(default: str, holder: str, at: datetime, *, release: str, operator: str,
                 summary: object) -> dict[str, Any]:
    """The mark: where the deployment moved, from which release, the verified digests' summary, when, who and which
    run. ``ValueError`` for a default that is no workspace id (a malformed mark is never written), or a summary that is
    not counts and digests (``summary_of``)."""
    if not is_workspace_id(default):
        raise ValueError('the mark names a workspace id only')
    return {**MARK_KEY, MIGRATED_TO: default, 'release': release, 'summary': summary_of(summary),
            'marked_at': at.isoformat(), 'operator': operator, 'holder': holder}


def mark_items(row: Mapping[str, Any], *, workspaces_table: str, aggregates_table: str, freeze_holder: str,
               holder: str, now: datetime) -> list[dict[str, Any]]:
    """The transaction's four entries (the module docstring's order), in the resource client's plain values."""
    default = str(row[MIGRATED_TO])
    return [
        {'Put': {'TableName': workspaces_table, 'Item': dict(row), 'ConditionExpression': 'attribute_not_exists(pk)'}},
        {'ConditionCheck': {'TableName': workspaces_table, 'Key': dict(FREEZE_KEY),
                            'ConditionExpression': '#holder = :freeze_holder',
                            'ExpressionAttributeNames': {'#holder': 'holder'},
                            'ExpressionAttributeValues': {':freeze_holder': freeze_holder}}},
        {'ConditionCheck': {'TableName': aggregates_table, 'Key': dict(MIGRATION_LOCK_KEY),
                            'ConditionExpression': ('#job = :holder AND attribute_not_exists(#released) '
                                                    'AND #locked >= :stale'),
                            'ExpressionAttributeNames': {'#job': 'job_id', '#released': 'released_at',
                                                         '#locked': 'locked_at'},
                            'ExpressionAttributeValues': {':holder': holder,
                                                          ':stale': (now - STALE_AFTER).isoformat()}}},
        {'Update': {'TableName': workspaces_table, 'Key': {'pk': ws_key(default), 'sk': 'META'},
                    'UpdateExpression': 'SET #status = :active', 'ConditionExpression': '#status = :migrating',
                    'ExpressionAttributeNames': {'#status': 'status'},
                    'ExpressionAttributeValues': {':active': ACTIVE, ':migrating': MIGRATING}}},
    ]


def refusal_of(error: Exception) -> str | None:
    """The first failed condition's refusal (``REASONS``), or None when the cancellation is something else."""
    codes = cancellation_codes(error)
    for index, code in enumerate(codes[:len(REASONS)]):
        if code == CONDITION_FAILED:
            return REASONS[index]
    return None


def write_mark(transact: Callable[..., Any], items: list[dict[str, Any]], holder: str) -> str | None:
    """Send the transaction (``transact``: the resource client's ``transact_write_items``), its token the run's
    holder: None when written, else the refusal; any other error raises."""
    try:
        transact(TransactItems=items, ClientRequestToken=holder)
    except ClientError as error:
        refusal = refusal_of(error)
        if refusal is not None:
            return refusal
        if error.response.get('Error', {}).get('Code') == TRANSACTION_CANCELED:
            return MARK_CANCELLED   # cancelled for another cause (contention, throttling): nothing was written
        raise
    return None
