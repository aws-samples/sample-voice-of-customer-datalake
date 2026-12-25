"""What happened, counted in code, for exactly the reader group's scope.

Two ways to count, chosen by the scope (the same rule ``/metrics/categories`` uses):

- **Counters** (every source visible): the aggregator's per-category daily partitions
  ``METRIC#daily_category#{c}`` and ``METRIC#category_sentiment#{c}#negative``, read
  only for the categories the scope admits — a hidden category is never read.
- **Items** (a source rule hides something): the counters count every source, so the
  reviews of the window are walked on the date index (bounded by ``MAX_ITEMS``) and
  filtered with ``category_access.admits_item``.

Urgent reviews always come from the urgency index, filtered the same way. Quotes come
from the newest reviews of a category on the date index, admitted item by item and
PII-redacted before they leave this module.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Final

from boto3.dynamodb.conditions import Attr

from shared import category_access
from shared.api import get_raw_categories_config
from shared.category_access import CategoryScope
from shared.dynamo_values import as_count
from shared.feedback_partitions import date_partition, urgency_partition
from shared.indexes import FEEDBACK_BY_DATE_INDEX, FEEDBACK_BY_URGENCY_INDEX
from shared.ingest_tables import table_view
from shared.item_filters import NO_ITEM_FILTERS
from shared.metric_keys import CATEGORY_PREFIX, metric_partition
from shared.pii_redaction import redact_text
from shared.scoped_query import SortRange, query_partition
from shared.ws_repo import WorkspaceScope

WINDOW_DAYS: Final = 7
MAX_ITEMS: Final = 3_000
MAX_URGENT: Final = 200
MAX_QUOTE_CHARS: Final = 240
QUOTES_PER_CATEGORY: Final = 3
#: Reviews read per day when looking for a category's quotes (the filter runs after the read).
QUOTE_PAGE: Final = 200
CATEGORY_SENTIMENT_PREFIX: Final = 'METRIC#category_sentiment#'
#: (``tags``: the VoC app's own micro-feedback is never a customer's signal, shared/item_filters.py)
_ITEM_FIELDS: Final = 'feedback_id, category, source_platform, sentiment_label, urgency, tags, #date'
_QUOTE_FIELDS: Final = ('direct_customer_quote', 'normalized_text', 'original_text')


@dataclass
class CategoryCounts:
    current: int = 0
    previous: int = 0
    negative_current: int = 0
    negative_previous: int = 0
    #: reviews per day over both windows, ``{YYYY-MM-DD: n}``.
    daily: dict[str, int] = field(default_factory=dict)


@dataclass
class Signals:
    """Counts for the current window (the last ``WINDOW_DAYS`` days, today included) and the one before."""

    today: str
    categories: dict[str, CategoryCounts] = field(default_factory=dict)
    urgent_current: list[dict] = field(default_factory=list)
    urgent_previous: int = 0
    partial: bool = False

    def totals(self) -> CategoryCounts:
        """Every visible category's counts summed (``daily`` left empty)."""
        counts = list(self.categories.values())
        return CategoryCounts(
            current=sum(c.current for c in counts), previous=sum(c.previous for c in counts),
            negative_current=sum(c.negative_current for c in counts),
            negative_previous=sum(c.negative_previous for c in counts),
        )


def _days(now: datetime, count: int, offset: int = 0) -> list[str]:
    """``count`` day strings ending ``offset`` days before ``now``, oldest first."""
    return [(now - timedelta(days=offset + i)).strftime('%Y-%m-%d') for i in reversed(range(count))]


def _partition(table: Any, pk: str, first: str, last: str, workspace: WorkspaceScope | None) -> dict[str, int]:
    """A counter partition's days ``first``..``last`` (``pk`` the deployment's spelling, moved into ``workspace``)."""
    page = query_partition(workspace, table, 'pk', metric_partition(workspace, pk),
                           sort=SortRange('sk', 'between', first, last), FilterExpression=Attr('count').exists())
    return {str(item['sk']): as_count(item.get('count')) for item in page.get('Items', [])}


def visible_category_names(aggregates_table: Any, scope: CategoryScope, *,
                           workspace: WorkspaceScope | None) -> list[str]:
    """The configured categories of ``workspace`` (the deployment's when None, plus the ``other`` fallback) the scope
    admits."""
    configured = get_raw_categories_config(aggregates_table, workspace=workspace)
    names = [str(c['name']) for c in configured if isinstance(c.get('name'), str)]
    if category_access.FALLBACK_CATEGORY not in names:
        names.append(category_access.FALLBACK_CATEGORY)
    return category_access.visible_categories(scope, names)


def _split(daily: Mapping[str, int], current_days: Iterable[str]) -> tuple[int, int]:
    current = set(current_days)
    now_total = sum(n for day, n in daily.items() if day in current)
    return now_total, sum(daily.values()) - now_total


def _from_counters(aggregates_table: Any, names: list[str], days: list[str],
                   workspace: WorkspaceScope | None) -> dict[str, CategoryCounts]:
    first, last, current = days[0], days[-1], days[WINDOW_DAYS:]
    out: dict[str, CategoryCounts] = {}
    for name in names:
        daily = _partition(aggregates_table, f'{CATEGORY_PREFIX}{name}', first, last, workspace)
        negative = _partition(aggregates_table, f'{CATEGORY_SENTIMENT_PREFIX}{name}#negative', first, last, workspace)
        cur, prev = _split(daily, current)
        neg_cur, neg_prev = _split(negative, current)
        out[name] = CategoryCounts(cur, prev, neg_cur, neg_prev, daily)
    return out


def _day_items(feedback_table: Any, day: str, limit: int,
               workspace: WorkspaceScope | None) -> tuple[list[dict], bool]:
    """Up to ``limit`` reviews processed on ``day`` (newest first); True when more exist."""
    kwargs: dict[str, Any] = {
        'IndexName': FEEDBACK_BY_DATE_INDEX, 'ScanIndexForward': False, 'ProjectionExpression': _ITEM_FIELDS,
        'ExpressionAttributeNames': {'#date': 'date'},
    }
    items: list[dict] = []
    while len(items) < limit:
        page = query_partition(workspace, feedback_table, 'gsi1pk', date_partition(workspace, day), **kwargs,
                               Limit=limit - len(items))
        items.extend(i for i in page.get('Items', []) if isinstance(i, dict))
        if not page.get('LastEvaluatedKey'):
            return items, False
        kwargs['ExclusiveStartKey'] = page['LastEvaluatedKey']
    return items, True


def _tally(counts: CategoryCounts, day: str, in_current: bool, negative: bool) -> None:
    counts.daily[day] = counts.daily.get(day, 0) + 1
    if in_current:
        counts.current += 1
        counts.negative_current += int(negative)
    else:
        counts.previous += 1
        counts.negative_previous += int(negative)


def _from_items(feedback_table: Any, scope: CategoryScope, names: list[str],
                days: list[str], workspace: WorkspaceScope | None) -> tuple[dict[str, CategoryCounts], bool]:
    out = {name: CategoryCounts() for name in names}
    current = set(days[WINDOW_DAYS:])
    budget, partial = MAX_ITEMS, False
    for day in reversed(days):
        items, more = _day_items(feedback_table, day, budget, workspace)
        budget -= len(items)
        partial = partial or more
        for item in category_access.filter_items(scope, NO_ITEM_FILTERS.filter(items)):
            counts = out.get(category_access.item_category(item))
            if counts is not None:
                _tally(counts, day, day in current, item.get('sentiment_label') == 'negative')
        if budget <= 0:
            return out, True
    return out, partial


#: Attributes ``gsi3-by-urgency`` projects that this read needs: the base-table keys (always
#: projected) and the review date (``gsi3sk`` starts with it). Anything else (category,
#: sentiment, source) is NOT in that index's INCLUDE list — asking for it is a
#: ValidationException — so the full fields come from the base table by key.
_URGENT_INDEX_FIELDS: Final = 'pk, sk'


def _batch_get(feedback_table: Any, keys: list[dict[str, Any]], workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """The base-table items for ``keys`` (fields ``_ITEM_FIELDS``), in key order; unread keys skipped. Through the
    scope's view (shared/ingest_tables.py ``table_view``: shared/batch_get.py's requests of up to 100 keys, the
    unprocessed ones asked again), which in a workspace refuses a key outside it."""
    if not keys:
        return []
    items = table_view(workspace, feedback_table).batch_get_item(
        keys, ProjectionExpression=f'pk, sk, {_ITEM_FIELDS}', ExpressionAttributeNames={'#date': 'date'},
        ConsistentRead=False)
    found = {(item.get('pk'), item.get('sk')): item for item in items}
    return [found[(k['pk'], k['sk'])] for k in keys if (k['pk'], k['sk']) in found]


def _urgent(feedback_table: Any, scope: CategoryScope, since: str, workspace: WorkspaceScope | None) -> list[dict]:
    page = query_partition(workspace, feedback_table, 'gsi3pk', urgency_partition(workspace, 'high'),
                           sort=SortRange('gsi3sk', 'gte', since), IndexName=FEEDBACK_BY_URGENCY_INDEX,
                           ScanIndexForward=False, Limit=MAX_URGENT, ProjectionExpression=_URGENT_INDEX_FIELDS)
    keys = list({(row['pk'], row['sk']): {'pk': row['pk'], 'sk': row['sk']}
                 for row in page.get('Items', []) if row.get('pk') and row.get('sk')}.values())
    return category_access.filter_items(scope, NO_ITEM_FILTERS.filter(_batch_get(feedback_table, keys, workspace)))


def read_signals(feedback_table: Any, aggregates_table: Any, scope: CategoryScope, now: datetime, *,
                 workspace: WorkspaceScope | None) -> Signals:
    """Both windows for every category ``scope`` admits, and the urgent reviews it may see, of ``workspace`` (its own
    reviews, counters and categories; the deployment's when None)."""
    days = _days(now, WINDOW_DAYS * 2)
    names = visible_category_names(aggregates_table, scope, workspace=workspace)
    signals = Signals(today=days[-1])
    if scope.sources_all:
        signals.categories = _from_counters(aggregates_table, names, days, workspace)
    else:
        signals.categories, signals.partial = _from_items(feedback_table, scope, names, days, workspace)
    urgent = _urgent(feedback_table, scope, f'{days[0]}T', workspace)
    current_days = set(days[WINDOW_DAYS:])
    signals.urgent_current = [i for i in urgent if str(i.get('date')) in current_days]
    signals.urgent_previous = len(urgent) - len(signals.urgent_current)
    return signals


def _quote_text(item: Mapping[str, Any]) -> str | None:
    for name in _QUOTE_FIELDS:
        value = item.get(name)
        if isinstance(value, str) and value.strip():
            text = redact_text(value.strip(), item.get('language') if isinstance(item.get('language'), str) else None)
            clipped = text.text[:MAX_QUOTE_CHARS]
            return clipped if len(text.text) <= MAX_QUOTE_CHARS else f'{clipped.rstrip()}...'
    return None


def recent_quotes(feedback_table: Any, scope: CategoryScope, category: str, now: datetime, *,
                  workspace: WorkspaceScope | None) -> list[dict]:
    """Up to ``QUOTES_PER_CATEGORY`` PII-redacted quotes ``{feedback_id, text}`` from the newest reviews of
    ``category`` the scope admits (today, then yesterday), of ``workspace``."""
    if not category_access.admits(scope, category):
        return []
    quotes: list[dict] = []
    for day in _days(now, 2)[::-1]:
        page = query_partition(workspace, feedback_table, 'gsi1pk', date_partition(workspace, day),
                               IndexName=FEEDBACK_BY_DATE_INDEX, ScanIndexForward=False, Limit=QUOTE_PAGE,
                               FilterExpression=Attr('category').eq(category))
        for item in category_access.filter_items(scope, NO_ITEM_FILTERS.filter(page.get('Items', []))):
            text = _quote_text(item)
            if text and isinstance(item.get('feedback_id'), str):
                quotes.append({'feedback_id': item['feedback_id'], 'text': text})
            if len(quotes) >= QUOTES_PER_CATEGORY:
                return quotes
    return quotes
