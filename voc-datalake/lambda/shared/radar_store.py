"""The ``voc-radar`` table: other brands' reviews and their counters (docs/radar.md).

Kept apart from ``voc-feedback`` / ``voc-aggregates`` on purpose: every existing
reader of our own numbers (dashboards, metrics, search, agents, MCP, research,
memory) reads those tables only, so a Radar item can never leak into them.

Key layout (``brand`` = ``shared.radar_brands.brand_key``)::

    RADAR#{brand}#ITEMS#{YYYY-MM} / {day}#{feedback_id}    enriched review (month partition)
    RADARID#{brand}               / {feedback_id}          dedupe marker (one per review)
    RADARTEXT#{brand}             / {day}#{sha256 of text}  content marker (one per written day and text, G227)
    RADAR#{brand}#{metric}        / {day}                  daily counter {count[, sentiment_sum]}

``{day}`` is the day the review was WRITTEN (``radar_day``: ``source_created_at``, else the
import day), so a backfill of another brand's history keeps its real trend.
        metric = daily_total | daily_sentiment#{label} | daily_category#{category}
               | category_sentiment#{category}#{label}

Love / hate themes are read from the reviews themselves (``recent_items``), not counted.

A review, its marker and its counters are written in ONE transaction guarded by
the marker, so an SQS redelivery never double-counts and a half-written review
never exists. G227: the transaction also puts the review's content marker (its brand, written day and
whitespace- and case-folded text, ``review_text``: the list's "same review" rule) only if absent; a second stored copy
of one review (a file imported twice) fails it and is written again without the content marker and the counters, so
the daily counters count each review once, as the list does (a review with no text has no content marker and is
always counted; a copy stored before 8.00.00 has none, so a later copy of it still counts once more). The copy's review
row says so (``NOT_COUNTED_FIELD``), so the counters' rebuild (scripts/retention/rebuild_radar_counters.py) counts the
stored reviews exactly as the store did.

A workspace's review (a message its own sources stamped with one of its own brands, processor/handler.py) is
written the same way under the workspace's keys (``WS#{ws}#RADAR…``, ``scoped_pk``), through the workspace's view
(shared/ws_repo.py ``ws_table``: a key outside the workspace is refused before DynamoDB), and each partition it
writes is first named in the workspace's owner list (shared/radar_keys.py ``owned_row``), so the workspace's hard
delete finds it.
"""

from __future__ import annotations

import hashlib
import secrets
import time
from collections.abc import Mapping
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import ClientError

from shared import dynamo_paging
from shared.aws import CONDITION_FAILED, TRANSACTION_CONFLICT, cancellation_codes, is_conditional_check_failure
from shared.feedback import DATE_BASIS_REVIEW, basis_date
from shared.participants_tables import transact
from shared.radar_keys import owned_row
from shared.radar_reads import SortRange, partition_query
from shared.scoped_keys import scoped_pk
from shared.ws_repo import WorkspaceScope, ws_table

__all__ = [
    'SENTIMENT_LABELS',
    'THEME_POLARITIES',
    'DAILY_TOTAL_METRIC',
    'ITEMS_METRIC_PREFIX',
    'NOT_COUNTED_FIELD',
    'counter_day',
    'counter_metrics',
    'counter_pk',
    'counter_score',
    'daily_rows',
    'is_stored',
    'item_partitions',
    'content_key',
    'marker_key',
    'query_all',
    'radar_day',
    'radar_item',
    'recent_items',
    'review_text',
    'store_item',
    'sum_counter',
]

SENTIMENT_LABELS: Final = ('positive', 'negative', 'neutral', 'mixed')
# Love = positive themes, hate = negative ones; neutral/mixed reviews make no theme.
THEME_POLARITIES: Final = ('positive', 'negative')
TRANSACT_ATTEMPTS: Final = 3
#: Where the content marker sits in a review's transaction (``_transaction``: the id marker, the review, then it).
CONTENT_ENTRY: Final = 2
#: The daily counter every review moves, with its ``sentiment_sum``.
DAILY_TOTAL_METRIC: Final = 'daily_total'
#: On a stored review that moved no counter (a second stored copy of one review, G227): True. The counters' rebuild
#: skips it, as the store did.
NOT_COUNTED_FIELD: Final = 'radar_not_counted'
#: What follows the brand in a review month's partition (``RADAR#{brand}#ITEMS#{YYYY-MM}``): never a counter.
ITEMS_METRIC_PREFIX: Final = 'ITEMS#'
# The GSI keys of a feedback item: the radar table has no index, so they are dropped.
_FEEDBACK_INDEX_KEYS: Final = ('gsi1pk', 'gsi1sk', 'gsi2pk', 'gsi2sk', 'gsi3pk', 'gsi3sk', 'gsi4pk', 'gsi5pk',
                                'gsi6pk', 'gsi6sk')


def _items_pk(brand: str, month: str) -> str:
    return f'{counter_pk(brand, ITEMS_METRIC_PREFIX)}{month}'


def marker_key(brand: str, feedback_id: str) -> dict[str, str]:
    """The key of one review's dedupe marker; it also points at the review (``item_pk`` / ``item_sk``)."""
    return {'pk': f'RADARID#{brand}', 'sk': feedback_id}


def review_text(item: Mapping[str, Any]) -> str:
    """The text two stored copies of one review share: its original (else translated) text, whitespace and case
    folded; '' for a review with no text (shared/radar_reviews.py ``same_review_key`` reads the same rule)."""
    return ' '.join(str(item.get('original_text') or item.get('normalized_text') or '').split()).casefold()


def content_key(brand: str, item: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> dict[str, str] | None:
    """The key of ``item``'s content marker in ``workspace``'s Radar (the deployment's when None): its brand, the day
    it was written and a SHA-256 of its text (never the text: the marker is a count's guard); None for no text."""
    text = review_text(item)
    if not text:
        return None
    day = str(item.get('radar_day') or item['date'])
    return {'pk': scoped_pk(workspace, f'RADARTEXT#{brand}'),
            'sk': f"{day}#{hashlib.sha256(text.encode('utf-8')).hexdigest()}"}


def counter_pk(brand: str, metric: str) -> str:
    """The partition of one of ``brand``'s daily counters (``metric`` as in the module docstring)."""
    return f'RADAR#{brand}#{metric}'


def _scoped_marker(brand: str, feedback_id: str, workspace: WorkspaceScope | None) -> dict[str, str]:
    key = marker_key(brand, feedback_id)
    return {**key, 'pk': scoped_pk(workspace, key['pk'])}


def is_stored(table: Any, brand: str, feedback_id: str, *, workspace: WorkspaceScope | None) -> bool:
    """True when this review of ``brand`` is already in ``workspace``'s Radar (the deployment's without one; checked
    before paying for enrichment)."""
    key = _scoped_marker(brand, feedback_id, workspace)
    if workspace is None:
        return 'Item' in table.get_item(Key=key, ProjectionExpression='pk')
    return 'Item' in ws_table(workspace, table).get_item(key, ProjectionExpression='pk')


def radar_day(item: Mapping[str, Any]) -> str:
    """The day a Radar review is bucketed under: when the customer WROTE it.

    A Radar source usually starts with a backfill of another brand's reviews; bucketing by the
    import day (``date``) would pile every one of them onto that day and flatten the trend. The
    review date (``source_created_at``) is used when it is a valid date not after the import day,
    else the import day.
    """
    imported = str(item['date'])
    written = basis_date(dict(item), DATE_BASIS_REVIEW)
    return min(written, imported)


def radar_item(item: Mapping[str, Any], brand: str, brand_label: str, *,
               workspace: WorkspaceScope | None) -> dict[str, Any]:
    """The processor's enriched feedback ``item`` re-keyed for ``workspace``'s Radar (the deployment's without one;
    no GSI keys).

    ``radar_day`` (the review date, see ``radar_day``) keys the row and its counters; ``date``
    keeps the import day.
    """
    day = radar_day(item)
    stored = {key: value for key, value in item.items() if key not in _FEEDBACK_INDEX_KEYS}
    stored.update({
        'pk': scoped_pk(workspace, _items_pk(brand, day[:7])),
        'sk': f"{day}#{item['feedback_id']}",
        'radar_day': day,
        'radar_brand': brand,
        'radar_brand_label': brand_label,
    })
    return stored


def counter_metrics(item: Mapping[str, Any]) -> list[str]:
    """The counters a review moves besides ``daily_total`` (``metric`` as in the module docstring); the store and the
    counters' rebuild (scripts/retention/rebuild_radar_counters.py) both bucket by it."""
    category = str(item.get('category') or 'other')
    label = str(item.get('sentiment_label') or 'neutral')
    return [
        f'daily_sentiment#{label}',
        f'daily_category#{category}',
        f'category_sentiment#{category}#{label}',
    ]


def counter_score(item: Mapping[str, Any]) -> Decimal:
    """What a review adds to its day's ``daily_total`` ``sentiment_sum``: its stored score, 0 when it has none."""
    score = item.get('sentiment_score')
    return score if isinstance(score, Decimal) else Decimal(0)


def counter_day(item: Mapping[str, Any]) -> str:
    """The day a stored review's counters are keyed by (its ``radar_day``, else its import ``date``)."""
    return str(item.get('radar_day') or item['date'])


def _counter_update(pk: str, day: str, score: Decimal | None = None) -> dict[str, Any]:
    """``ADD count 1`` on one daily row; the daily total also adds the review's sentiment score.

    Plain Python values: the table resource's client serializes transaction
    items itself (as it does for ``update_item``).
    """
    expression, names = 'ADD #c :one', {'#c': 'count'}
    values: dict[str, int | Decimal] = {':one': 1}
    if score is not None:
        expression += ', #s :score'
        names['#s'] = 'sentiment_sum'
        values[':score'] = score
    return {'Update': {
        'Key': {'pk': pk, 'sk': day},
        'UpdateExpression': expression,
        'ExpressionAttributeNames': names,
        'ExpressionAttributeValues': values,
    }}


def _transaction(brand: str, stored: Mapping[str, Any], workspace: WorkspaceScope | None, *,
                 counted: bool = True) -> list[dict[str, Any]]:
    """The review's marker, the review and, ``counted``, its content marker (at ``CONTENT_ENTRY``, only if absent)
    and its counters, under ``workspace``'s keys (``stored`` is its ``radar_item``), with no ``TableName``
    (``store_item`` names the table for the deployment's)."""
    day = counter_day(stored)
    marker = {**_scoped_marker(brand, str(stored['feedback_id']), workspace), 'item_pk': stored['pk'],
              'item_sk': stored['sk']}
    review = dict(stored) if counted else {**stored, NOT_COUNTED_FIELD: True}
    written = [{'Put': {'Item': marker, 'ConditionExpression': 'attribute_not_exists(pk)'}},
               {'Put': {'Item': review}}]
    if not counted:
        return written
    content = content_key(brand, stored, workspace=workspace)
    return [
        *written,
        *([{'Put': {'Item': {**content, 'feedback_id': stored['feedback_id']},
                    'ConditionExpression': 'attribute_not_exists(pk)'}}] if content is not None else []),
        _counter_update(scoped_pk(workspace, counter_pk(brand, DAILY_TOTAL_METRIC)), day, counter_score(stored)),
        *(_counter_update(scoped_pk(workspace, counter_pk(brand, metric)), day)
          for metric in counter_metrics(stored)),
    ]


def _name_partitions(view: Any, workspace: WorkspaceScope, actions: list[dict[str, Any]]) -> None:
    """Name every partition ``actions`` write in ``workspace``'s owner list (``owned_row``, an idempotent put each, as
    jobs/radar_scan/handler.py ``_list_owned`` does) before the review is written: a stop in between leaves at most a
    named empty partition, never an unnamed row."""
    partitions = dict.fromkeys(str((body.get('Item') or body['Key'])['pk'])
                               for action in actions for body in action.values())
    for partition in partitions:
        view.put_item(owned_row(workspace, partition))


def store_item(table: Any, brand: str, stored: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> bool:
    """Write one radar review with its marker and counters in ``workspace``'s Radar (the deployment's without one;
    each of a workspace's partitions named in its owner list first); False when it was already stored.

    ``stored`` is a ``radar_item`` result of the same workspace. Two reviews of one brand and day move
    the same counters, so a transaction cancelled by that contention is tried
    again here (up to ``TRANSACT_ATTEMPTS``) rather than re-paying enrichment
    through an SQS retry; any other failure propagates and SQS retries.
    """
    actions = _transaction(brand, stored, workspace)
    if workspace is not None:
        _name_partitions(ws_table(workspace, table), workspace, actions)
    outcome = _written(table, actions, workspace)
    if outcome == _COPY:
        # A second stored copy of one review (G227): kept, never counted again (every partition already named).
        outcome = _written(table, _transaction(brand, stored, workspace, counted=False), workspace)
    return outcome == _STORED


#: ``_written``'s outcomes: written; the review's id was stored before; its text and day were counted under another id.
_STORED: Final = 'stored'
_STORED_BEFORE: Final = 'stored_before'
_COPY: Final = 'copy'


def _written(table: Any, actions: list[dict[str, Any]], workspace: WorkspaceScope | None) -> str:
    """One review's transaction, tried again on contention (up to ``TRANSACT_ATTEMPTS``); its outcome. Any other
    failure propagates."""
    for attempt in range(1, TRANSACT_ATTEMPTS + 1):
        try:
            # (one TransactWriteItems: the deployment's on the table itself, a workspace's through its view)
            transact(table, actions, workspace=workspace)
        except ClientError as e:
            if _marker_existed(e):
                return _STORED_BEFORE
            if _copy_of_a_counted_review(e):
                return _COPY
            if attempt == TRANSACT_ATTEMPTS or not _contended(e):
                raise
            time.sleep((0.05 + secrets.randbelow(150) / 1000) * attempt)
            continue
        return _STORED
    return _STORED_BEFORE


def _marker_existed(error: ClientError) -> bool:
    """A cancelled transaction whose FIRST action (the marker put) failed its condition."""
    if is_conditional_check_failure(error):
        return True
    return cancellation_codes(error)[:1] == [CONDITION_FAILED]


def _copy_of_a_counted_review(error: ClientError) -> bool:
    """A cancelled transaction whose content marker (``CONTENT_ENTRY``) failed its condition: the review's text and
    written day were stored and counted before, under another id."""
    codes = cancellation_codes(error)
    return len(codes) > CONTENT_ENTRY and codes[CONTENT_ENTRY] == CONDITION_FAILED


def _contended(error: ClientError) -> bool:
    return any(code in (TRANSACTION_CONFLICT, 'ThrottlingError') for code in cancellation_codes(error))


def sum_counter(table: Any, pk: str, start: date, end: date, attribute: str = 'count', *,
                workspace: WorkspaceScope | None) -> Decimal:
    """The sum of ``attribute`` over the daily rows of ``pk`` (the deployment's key; ``workspace``'s copy of it
    with one) from ``start`` to ``end`` (inclusive)."""
    rows = daily_rows(table, pk, start, end, workspace=workspace)
    return sum((Decimal(str(row.get(attribute, 0))) for row in rows), Decimal(0))


def query_all(table: Any, key_condition: Any) -> list[dict[str, Any]]:
    """Every row matching ``key_condition``, following the pagination to the end."""
    return dynamo_paging.query_all(table, {'KeyConditionExpression': key_condition})


def daily_rows(table: Any, pk: str, start: date, end: date, *, workspace: WorkspaceScope | None) -> list[dict[str,
                                                                                                              Any]]:
    """The daily rows of ``pk`` (the deployment's key; ``workspace``'s copy of it with one) from ``start`` to
    ``end``, oldest first."""
    target = partition_query(table, workspace, scoped_pk(workspace, pk), SortRange(start.isoformat(), end.isoformat()))
    return dynamo_paging.query_all(target, {})


def item_partitions(brand: str, start: date, end: date, *, workspace: WorkspaceScope | None) -> list[str]:
    """The month partitions holding ``brand``'s reviews from ``start`` to ``end``, newest first (``workspace``'s
    with one)."""
    months: list[str] = []
    cursor = end.replace(day=1)
    while cursor >= start.replace(day=1):
        months.append(scoped_pk(workspace, _items_pk(brand, cursor.strftime('%Y-%m'))))
        cursor = (cursor - timedelta(days=1)).replace(day=1)
    return months


def recent_items(table: Any, brand: str, start: date, end: date, limit: int, *,
                 workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """Up to ``limit`` of ``brand``'s reviews dated ``start``..``end``, newest first (``workspace``'s with one)."""
    low, high = start.isoformat(), f'{end.isoformat()}#~'
    out: list[dict[str, Any]] = []
    for pk in item_partitions(brand, start, end, workspace=workspace):
        target = partition_query(table, workspace, pk, SortRange(low, high))
        kwargs: dict[str, Any] = {'ScanIndexForward': False}
        while len(out) < limit:
            page = target.query(**kwargs, Limit=limit - len(out))
            out.extend(page.get('Items', []))
            if 'LastEvaluatedKey' not in page:
                break
            kwargs['ExclusiveStartKey'] = page['LastEvaluatedKey']
        if len(out) >= limit:
            break
    return out
