"""The review-date index of voc-feedback, ``gsi6-by-review-date`` (8.00.00; docs/data-lake-structure.md, "Feedback table
indexes", and docs/categories.md, "Review date windows").

A review-basis window (``date_basis=review``: the reviews the customer WROTE in the window) used to read the import
window (``gsi1-by-date``, the days the reviews were processed) and keep the rows written in it: right, since a review
is never processed before it is written, but a window of 30 days read every review imported in those 30 days, years-old
ones of a big import included. The index keys each review by the day it was written, so the window reads its own days.

* Keys: ``gsi6pk`` = ``RDATE#{day}`` (a workspace's ``WS#{ws}#RDATE#{day}``, shared/feedback_partitions.py
  ``review_date_partition``) and ``gsi6sk`` = ``{source_created_at}#{feedback_id}``. The day is the review's basis day
  (shared/feedback.py ``basis_date``: ``source_created_at``, else the processing day), held to the processing day: a
  source date after it is a source's clock, never a review written later, and such a review sits on its processing day,
  so the index finds exactly the reviews the import walk admits (``review_day``). Written by the processor's first put
  and moved by a CSV correction (shared/csv_updates.py), the only writers of ``source_created_at``.
* Keys only: the index stores no copy of a review. A reader takes the window's keys, then reads the fields it needs
  from the table (one BatchGetItem per 100 rows, eventually consistent), in the window's order, newest day first.
* The mark: items stored before 8.00.00 carry no keys until scripts/retention/backfill_review_dates.py has run, scope
  by scope, and written each scope's mark (``mark_key``: ``REVIEW_INDEX`` / ``MARK``, a workspace's
  ``WS#{ws}#REVIEW_INDEX`` / ``MARK``, in voc-aggregates). A full run (``--scope all``) writes the deployment's mark
  with ``all_scopes``: every workspace, later ones too, holds only keyed reviews. Every existing deployment runs it once
  after deploying 8.00.00; a deployment created on 8.00.00 or later gets the deployment's mark with ``all_scopes`` at
  its creation (lib/stacks/review-index-seed.ts, custom_resources/born_mark.py), having nothing to key. A reader uses
  the index only once its scope is ready (``index_ready``), and walks the import days otherwise, as before.
* An all-time window has no first day, so it keeps the import walk: it reads every review either way.
"""
from __future__ import annotations

import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.batch_get import batch_get_all
from shared.dynamo_paging import read_capped
from shared.dynamodb_errors import is_index_missing
from shared.feedback_partitions import REVIEW_DATE_INDEX_PARTITION, REVIEW_DATE_INDEX_SORT, review_date_partition
from shared.indexes import FEEDBACK_BY_REVIEW_DATE_INDEX, TABLE_KEY
from shared.logging import logger
from shared.scoped_query import query_partition
from shared.tables import get_aggregates_table
from shared.time_budget import ROW_CAP_PARTIAL_REASON, TIME_BUDGET_PARTIAL_REASON, WalkBudget
from shared.timestamps import ISO_DAY_RE
from shared.ws_repo import WorkspaceScope, ws_table

__all__ = ['cached_mark', 'index_ready', 'item_index_keys', 'mark_key', 'read_review_window']

#: The mark's partition in voc-aggregates (a workspace's under its own ``WS#{ws}#`` prefix) and its sort key.
MARK_PARTITION: Final = 'REVIEW_INDEX'
MARK_SORT: Final = 'MARK'
#: How long a warm container keeps "not ready yet": a backfill that ends is seen within this. "Ready" is kept for the
#: container's life (a mark is never removed while its scope exists).
NOT_READY_TTL_SECONDS: Final = 300
#: A window longer than this many days keeps the import walk (one Query per day, most of them empty).
MAX_WINDOW_DAYS: Final = 3660
#: Keys of one index page: its keys only are projected, so a page holds far more than a full row's.
_PAGE_LIMIT: Final = 1000
#: The table keys a row needs to be read back.
_TABLE_KEYS: Final = TABLE_KEY

#: What this container read of the marks, by scope ('' the deployment's): ``(not-ready-until, ready)``.
_ready: dict[str, tuple[float, bool]] = {}


class ReviewIndexUnavailable(Exception):
    """The index does not exist (yet) on this table: the caller walks the import days instead."""


def review_day(source_created_at: object, processing_day: object) -> str:
    """The day a review sits on in the index: its own date, held to the processing day; '' without a processing day.

    The same day ``shared.feedback.basis_date`` gives the review basis (``source_created_at``'s day when it is a
    date, else the processing day), but never after the processing day.
    """
    if not (isinstance(processing_day, str) and ISO_DAY_RE.match(processing_day)):
        return ''
    written = source_created_at[:10] if isinstance(source_created_at, str) else ''
    return written if ISO_DAY_RE.match(written) and written <= processing_day else processing_day


def index_keys(scope: WorkspaceScope | None, *, source_created_at: object, processing_day: object,
               processed_at: object, feedback_id: str) -> dict[str, str]:
    """``{gsi6pk, gsi6sk}`` of a review in ``scope`` (None: the deployment's), or ``{}`` without a processing day.

    The sort key starts with the time the review was written when its own day is used, else its processing time.
    """
    day = review_day(source_created_at, processing_day)
    if not day or not feedback_id:
        return {}
    written = source_created_at if isinstance(source_created_at, str) and source_created_at[:10] == day else ''
    stamp = written or (processed_at if isinstance(processed_at, str) and processed_at else day)
    return {REVIEW_DATE_INDEX_PARTITION: review_date_partition(scope, day),
            REVIEW_DATE_INDEX_SORT: f'{stamp}#{feedback_id}'}


def item_index_keys(item: Mapping[str, Any], scope: WorkspaceScope | None) -> dict[str, str]:
    """``index_keys`` of a stored item (its ``source_created_at``, ``date``, ``processed_at`` and ``feedback_id``)."""
    feedback_id = item.get('feedback_id')
    return index_keys(scope, source_created_at=item.get('source_created_at'), processing_day=item.get('date'),
                      processed_at=item.get('processed_at'),
                      feedback_id=feedback_id if isinstance(feedback_id, str) else '')


def mark_key(scope: WorkspaceScope | None, partition: str = MARK_PARTITION) -> dict[str, str]:
    """The backfill's mark of ``scope``: ``REVIEW_INDEX`` / ``MARK``, or ``WS#{ws}#REVIEW_INDEX`` / ``MARK``; another
    one-off's mark under its own ``partition`` (shared/feedback_rekey.py's ``FEEDBACK_REKEY``) the same way."""
    return {'pk': scope.key(partition) if scope is not None else partition, 'sk': MARK_SORT}


def _read_mark(table: Any, scope: WorkspaceScope | None) -> dict[str, Any] | None:
    key = mark_key(scope)
    projection = {'ProjectionExpression': '#pk, #all', 'ExpressionAttributeNames': {'#pk': 'pk', '#all': 'all_scopes'}}
    response = ws_table(scope, table).get_item(key, **projection) if scope is not None \
        else table.get_item(Key=key, **projection)
    item = response.get('Item')
    return item if isinstance(item, dict) else None


def _scope_ready(table: Any, scope: WorkspaceScope | None) -> bool:
    if _read_mark(table, scope) is not None:
        return True
    if scope is None:
        return False
    deployment = _read_mark(table, None)
    return deployment is not None and deployment.get('all_scopes') is True


def index_ready(scope: WorkspaceScope | None, *, table: Any = None,
                clock: Callable[[], float] = time.monotonic) -> bool:
    """Whether ``scope``'s reviews are all keyed: its own mark, or the deployment's with ``all_scopes``.

    Read once per container while ready, every ``NOT_READY_TTL_SECONDS`` while not; a failed read is "not ready"
    (logged): the reader then walks the import days, which is always right, only slower.
    """
    return cached_mark(_ready, scope, lambda: table if table is not None else get_aggregates_table(), _scope_ready,
                       clock=clock, failed='[REVIEW INDEX] could not read the backfill mark; walking the import days')


def cached_mark(cache: dict[str, tuple[float, bool]], scope: WorkspaceScope | None, table: Callable[[], Any],
                read: Callable[[Any, WorkspaceScope | None], bool], *, clock: Callable[[], float], failed: str) -> bool:
    """A one-off's scope mark as a warm container reads it (this module's and shared/feedback_rekey.py's):
    ``read(table(), scope)``, kept in ``cache`` by scope ('' the deployment's) as ``(not-set-until, set)``: for the
    container's life once set, ``NOT_READY_TTL_SECONDS`` while not. No table (``table()`` None) is "not set", unread;
    a failed read is "not set", logged with ``failed``."""
    cache_key = scope.ws if scope is not None else ''
    now = clock()
    cached = cache.get(cache_key)
    if cached is not None and (cached[1] or now < cached[0]):
        return cached[1]
    resolved = table()
    if resolved is None:
        return False
    try:
        found = read(resolved, scope)
    except (ClientError, BotoCoreError) as error:
        logger.warning(failed, extra={'error': type(error).__name__})
        found = False
    cache[cache_key] = (now + NOT_READY_TTL_SECONDS, found)
    return found


def window_days(cutoff_day: object, today: datetime | None = None) -> list[str]:
    """The days of a review window from today back to ``cutoff_day``, newest first; [] for no cutoff (all time), a
    malformed one, one after today or one more than ``MAX_WINDOW_DAYS`` back (the import walk serves those)."""
    if not (isinstance(cutoff_day, str) and ISO_DAY_RE.match(cutoff_day)):
        return []
    end = (today or datetime.now(UTC)).date()
    start = datetime.strptime(cutoff_day, '%Y-%m-%d').replace(tzinfo=UTC).date()
    count = (end - start).days + 1
    if count < 1 or count > MAX_WINDOW_DAYS:
        return []
    return [(end - timedelta(days=offset)).isoformat() for offset in range(count)]


def _day_keys(table: Any, scope: WorkspaceScope | None, day: str, budget: WalkBudget,
              room: int) -> tuple[list[dict[str, str]], bool]:
    """One day's table keys from the index, newest first: ``(keys, stopped_early)``."""
    request: dict[str, Any] = {
        'IndexName': FEEDBACK_BY_REVIEW_DATE_INDEX, 'ScanIndexForward': False, 'Limit': _PAGE_LIMIT,
        'ProjectionExpression': '#k0, #k1', 'ExpressionAttributeNames': {'#k0': 'pk', '#k1': 'sk'},
    }

    def page(kwargs: dict[str, Any]) -> Mapping[str, Any]:
        try:
            return query_partition(scope, table, REVIEW_DATE_INDEX_PARTITION, review_date_partition(scope, day),
                                   **kwargs)
        except ClientError as error:
            if is_index_missing(error, FEEDBACK_BY_REVIEW_DATE_INDEX):
                raise ReviewIndexUnavailable(str(error)) from error
            raise

    return read_capped(page, request, room, budget.exhausted,
                       lambda answer: ({name: row[name] for name in _TABLE_KEYS} for row in answer.get('Items', [])
                                       if all(isinstance(row.get(name), str) for name in _TABLE_KEYS)))


def _window_rows(table: Any, scope: WorkspaceScope | None, days: Sequence[str], budget: WalkBudget,
                 max_rows: int, fields: Sequence[str]) -> tuple[list[dict], bool]:
    """The window's rows day by day: a day's keys, then its rows (``_read_rows``, the budget checked before each
    BatchGetItem, so a large window's row reads stop with the walk's budget instead of running past API Gateway's
    limit); one row per review, even if a CSV correction moved it between two day reads (its key read twice). A read
    the cap or the budget ends records on ``budget`` the oldest day it read in full (the day before a day it cut, None
    when it cut the first), as the import walk does."""
    rows: list[dict] = []
    seen: set[tuple[str, str]] = set()
    taken = 0
    previous: str | None = None
    for day in days:
        found, cut = _day_keys(table, scope, day, budget, max_rows - taken)
        taken += len(found)
        fresh = [key for key in dict.fromkeys((key['pk'], key['sk']) for key in found) if key not in seen]
        seen.update(fresh)
        day_rows, complete = _read_rows(table, scope, [{'pk': pk, 'sk': sk} for pk, sk in fresh], fields, budget)
        rows.extend(day_rows)
        if cut or not complete or taken >= max_rows or budget.exhausted():
            reason = TIME_BUDGET_PARTIAL_REASON if budget.exhausted() else ROW_CAP_PARTIAL_REASON
            budget.record_stop(previous if cut or not complete else day, reason)
            return rows, True
        previous = day
    return rows, False


def _chunks(keys: Sequence[dict[str, str]], size: int = 100) -> Iterator[Sequence[dict[str, str]]]:
    for start in range(0, len(keys), size):
        yield keys[start:start + size]


def _read_rows(table: Any, scope: WorkspaceScope | None, keys: Sequence[dict[str, str]],
               fields: Sequence[str], budget: WalkBudget) -> tuple[list[dict], bool]:
    """The rows behind ``keys`` (``fields`` and the table keys only; every attribute when ``fields`` is empty), in
    ``keys``' order; a vanished row is absent. A workspace's are read through its own view, so a key outside it is
    refused before DynamoDB. ``(rows, complete)``: not complete when ``budget`` ran out before a batch (8.00.00
    review: up to a thousand sequential BatchGetItems were sent unbudgeted)."""
    options: dict[str, Any] = {'ConsistentRead': False}
    if fields:
        names = {f'#r{index}': name for index, name in enumerate(dict.fromkeys((*_TABLE_KEYS, *fields)))}
        options.update(ProjectionExpression=', '.join(names), ExpressionAttributeNames=names)
    found: dict[tuple[str, str], dict] = {}
    for chunk in _chunks(keys):
        if budget.exhausted():
            return _in_order(keys, found), False
        rows = ws_table(scope, table).batch_get_item(chunk, **options) if scope is not None else batch_get_all(
            table, chunk, failure=RuntimeError('BatchGetItem left review-date keys unprocessed'), read_options=options)
        found.update({(row['pk'], row['sk']): row for row in rows})
    return _in_order(keys, found), True


def _in_order(keys: Sequence[dict[str, str]], found: Mapping[tuple[str, str], dict]) -> list[dict]:
    return [found[(key['pk'], key['sk'])] for key in keys if (key['pk'], key['sk']) in found]


def read_review_window(table: Any, scope: WorkspaceScope | None, cutoff_day: str, *, fields: Sequence[str],
                       budget: WalkBudget, max_rows: int,
                       today: datetime | None = None) -> tuple[list[dict], bool] | None:
    """The reviews of ``scope`` written from ``cutoff_day`` to today, newest day first, each row ``fields`` (and its
    table keys; whole rows when ``fields`` is empty): ``(rows, capped)``, capped when ``max_rows`` keys or the
    budget ended the read. None when the window has no days the index serves (``window_days``) or the index is
    missing: the caller walks the import days.

    Ready-ness (``index_ready``) is the caller's to check: this reads the index whatever the marks say.
    """
    days = window_days(cutoff_day, today)
    if not days:
        return None
    try:
        return _window_rows(table, scope, days, budget, max_rows, fields)
    except ReviewIndexUnavailable:
        logger.warning('[REVIEW INDEX] gsi6-by-review-date is missing; walking the import days')
        return None
