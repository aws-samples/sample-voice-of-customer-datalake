"""OUR side of the Radar comparison for a reader who may not see every one of our sources (8.00.00, G226;
docs/radar.md -> Compare).

The plain "us" side sums counters that count every source (``METRIC#category_sentiment#…``), so a reader whose source
rule hides one of our sources could not be shown it honestly (``radar_views.ours_visible``). The aggregator also counts
each category and sentiment pair per source (``METRIC#daily_source_category_sentiment#<source>#<category>#<label>``,
shared/metric_keys.py), so such a reader's side is the sum over the sources it may see: our sources are the ones with a
``METRIC#daily_source#…`` row in the window (one Query of the ``metric_type`` index's ``source`` type), kept when the
reader's source rule admits them (shared/category_access.py ``admits_source``).

The per-source rows start with 8.00.00: a window reaching back before it counts only what the aggregator wrote since,
until an operator rebuilds the counters (scripts/retention/rebuild_aggregates.py, which buckets every item with the
aggregator's own ``counter_dimensions``). In a workspace every row is its own (``WS#{ws}#METRIC#…``).
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from datetime import date
from typing import Any

from shared.category_access import CategoryScope, admits_source
from shared.concurrency import ordered_map
from shared.indexes import AGGREGATES_BY_METRIC_TYPE_INDEX
from shared.ingest_tables import table_view
from shared.metric_keys import (
    PROFILE_SENTIMENT_PREFIX,
    SOURCE_PREFIX,
    metric_partition,
    metric_type_partition,
    source_category_sentiment_pk,
)
from shared.radar_counts import side_view
from shared.radar_store import SENTIMENT_LABELS, sum_counter
from shared.ws_repo import WorkspaceScope

__all__ = ['sourced_category_sides', 'sourced_overall', 'sourced_whole', 'visible_own_sources']


def own_sources(aggregates_table: Any, start: date, end: date, *, workspace: WorkspaceScope | None) -> list[str]:
    """Our sources with a ``METRIC#daily_source#…`` row from ``start`` to ``end``, sorted (``workspace``'s own)."""
    prefix = metric_partition(workspace, SOURCE_PREFIX)
    rows = table_view(workspace, aggregates_table).iter_query(
        'metric_type', metric_type_partition(workspace, 'source'), IndexName=AGGREGATES_BY_METRIC_TYPE_INDEX,
        ProjectionExpression='pk, sk', FilterExpression='#sk BETWEEN :start AND :end',
        ExpressionAttributeNames={'#sk': 'sk'},
        ExpressionAttributeValues={':start': start.isoformat(), ':end': end.isoformat()})
    partitions = (row.get('pk') for row in rows)
    return sorted({pk.removeprefix(prefix) for pk in partitions
                   if isinstance(pk, str) and pk.startswith(prefix) and pk != prefix})


def visible_own_sources(aggregates_table: Any, scope: CategoryScope, radar_sources: Iterable[str], start: date,
                        end: date, *, workspace: WorkspaceScope | None) -> tuple[str, ...]:
    """Our sources ``scope`` may see in the window (never a Radar source: its reviews never reach our counters)."""
    radar = frozenset(radar_sources)
    return tuple(source for source in own_sources(aggregates_table, start, end, workspace=workspace)
                 if source not in radar and admits_source(scope, source))


def sentiment_sums(table: Any, pk_of: Callable[[str, str], str], keys: Iterable[str], start: date, end: date,
                   workspace: WorkspaceScope | None) -> dict[str, int]:
    """Each sentiment label's counters, one per key (``pk_of(key, label)``), summed over ``start`` to ``end`` in
    ``workspace``."""
    names = list(keys)
    return {label: sum(int(sum_counter(table, pk_of(key, label), start, end, workspace=workspace)) for key in names)
            for label in SENTIMENT_LABELS}


def _counts(aggregates_table: Any, category: str, sources: Iterable[str], start: date, end: date,
            workspace: WorkspaceScope | None) -> dict[str, int]:
    return sentiment_sums(aggregates_table, lambda source, label: source_category_sentiment_pk(source, category, label),
                          sources, start, end, workspace)


def sourced_category_sides(aggregates_table: Any, categories: Iterable[str], sources: Iterable[str], start: date,
                           end: date, *, workspace: WorkspaceScope | None) -> dict[str, dict[str, int]]:
    """Per category, its sentiment counts summed over ``sources`` only (one Query per source, category and label).

    The categories are read concurrently (shared/concurrency.py, its default workers; 8.00.00 review): a taxonomy of
    40 categories with 15 visible sources is 2,400 Queries, which one after another could pass the route's 29 s."""
    names = tuple(sources)
    wanted = list(categories)
    counts = ordered_map(lambda category: _counts(aggregates_table, category, names, start, end, workspace), wanted)
    return dict(zip(wanted, counts, strict=True))


def sourced_overall(counts: Mapping[str, Mapping[str, int]]) -> dict[str, Any]:
    """The whole window as one side: ``sourced_category_sides``' counts summed over its categories (the side of a
    caller with a category restriction, who may not count the rest)."""
    return side_view({label: sum(int(by_label.get(label, 0)) for by_label in counts.values())
                      for label in SENTIMENT_LABELS})


def sourced_whole(aggregates_table: Any, sources: Iterable[str], start: date, end: date, *,
                  workspace: WorkspaceScope | None) -> dict[str, Any]:
    """The whole window as one side for a caller who sees every category, over ``sources`` only: each source's
    sentiment counters (``METRIC#daily_profile_sentiment#<source>#<label>``, shared/source_profile.py), one Query per
    source and label.

    Those rows count an item whatever its category, as the plain ``METRIC#daily_sentiment#…`` totals an unrestricted
    caller reads do, so a review filed under a category that has since left the taxonomy counts here too; summing
    ``sourced_category_sides`` over the configured categories would leave it out (8.00.00 review, metrics-feedback-06).
    The sources are read concurrently, as ``sourced_category_sides`` reads its categories (REVIEW-3
    metrics-feedback-01: one after another, a caller who sees many sources spent the route's 29 s on them).
    """
    def pk_of(source: str, label: str) -> str:
        return f'{PROFILE_SENTIMENT_PREFIX}{source}#{label}'

    per_source = ordered_map(
        lambda source: sentiment_sums(aggregates_table, pk_of, (source,), start, end, workspace), tuple(sources))
    return side_view({label: sum(counts[label] for counts in per_source) for label in SENTIMENT_LABELS})
