"""Writing a morning-brief row with its citation index (8.00.00, W7b; shared/briefing_citations.py has the keys).

Two writers: the brief worker (briefing/build.py: a new org layer, a reader's brief, an org layer it reuses) and
voc-retention's backfill of the rows written before 8.00.00 (jobs/retention/brief_backfill.py). Each puts the row's
index rows first, then writes (or marks) the row, then runs ``settle`` (shared/brief_redaction.py): an erasure that
marked a review the row cites while the row was being built takes it out at once.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from typing import Any

from botocore.exceptions import ClientError

from shared import brief_redaction as redaction
from shared import briefing_citations as citations
from shared.aws import is_conditional_check_failure
from shared.ingest_tables import table_view
from shared.ws_repo import WorkspaceScope

#: A write of a brief row that answers what it replaced (its ``Attributes``: ``ALL_OLD`` or ``UPDATED_OLD``).
Write = Callable[[], Mapping[str, Any] | None]


def indexed_write(table: Any, key: Mapping[str, Any], cards: Sequence[Mapping[str, Any]], generated_at: str,
                  write: Write, now: datetime, *, workspace: WorkspaceScope | None) -> None:
    """Index ``cards``' reviews for the row at ``key``, ``write`` it, delete the index rows of the reviews the row it
    replaced cited and this one does not (only those that row's build or an earlier one wrote), then ``settle``."""
    ids = citations.cited_ids(cards)
    citations.index_rows(table, key, ids, generated_at, workspace=workspace)
    old = write() or {}
    kept = set(ids)
    stale = [one for one in citations.cited_ids(citations.row_cards(old)) if one not in kept]
    if stale:
        citations.drop_stale(table, key, stale, str(old.get(citations.GENERATED_AT) or ''), workspace=workspace)
    redaction.settle(table, key, ids, now, workspace=workspace)


def index_existing(table: Any, row: Mapping[str, Any], now: datetime, *, workspace: WorkspaceScope | None) -> bool:
    """Index a stored row that has no index yet (an org layer the worker reuses, a row the backfill finds), mark it
    ``citations_indexed`` while its cards are as read, then ``settle``. False when the row changed meanwhile: its new
    write indexed it, and an index row put here for a review it no longer cites names a row that does not cite it,
    which an erasure reads and leaves (shared/briefing_citations.py)."""
    key = {'pk': row['pk'], 'sk': row['sk']}
    ids = citations.cited_ids(citations.row_cards(row))
    citations.index_rows(table, key, ids, str(row.get(citations.GENERATED_AT) or ''), workspace=workspace)
    try:
        table_view(workspace, table).update_item(
            key, UpdateExpression='SET #i = :t', ConditionExpression='#c = :cards',
            ExpressionAttributeNames={'#i': citations.INDEXED_FIELD, '#c': 'cards'},
            ExpressionAttributeValues={':t': True, ':cards': row.get('cards')})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        return False
    redaction.settle(table, key, ids, now, workspace=workspace)
    return True
