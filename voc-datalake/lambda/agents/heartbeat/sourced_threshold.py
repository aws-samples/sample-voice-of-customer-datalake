"""A ``threshold`` trigger over ``scope.sources`` (8.00.00, the owner's decisions of 2026-12-26 and 2026-12-27;
docs/autonomous-agents.md "Triggers and budgets").

Without sources a threshold reads the aggregator's daily category and subcategory counters
(``METRIC#daily_category#…``, ``METRIC#daily_subcategory#…``), which count every source. With ``scope.sources`` it reads
the same buckets per source instead, summed day by day over the scope's sources, in the pass's own keys (a workspace's
``WS#{ws}#METRIC#…``, as without sources) (shared/metric_keys.py):

* a category bucket from ``METRIC#daily_source_category_sentiment#<source>#<category>#<label>`` (G226), over the four
  sentiment labels: one Query per source, category and label;
* a subcategory bucket (``per: subcategory``, or a scope subcategory) from
  ``METRIC#daily_source_subcategory#<source>#<category>#<subcategory>``, which has no sentiment split: one Query per
  source and subcategory.

The reads are capped per agent and tick (``MAX_SOURCED_READS``): the buckets past the cap are not read, logged and
named in the run's ``trigger_detail`` (``unread_buckets``).

Both families start with 8.00.00: a day before the scope's ``source_counters_from`` row (shared/source_counters_from.py)
holds only what was counted since, until an operator's rebuild (scripts/retention/rebuild_aggregates.py). A count that
reaches back before that day still fires once it crosses (a partial count crosses only when the whole one does), and
its run's ``trigger_detail`` says from which day the counts are whole (``counts_start``): a partial count never fires
silently (TENETS.md tenet 2).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import date, timedelta
from typing import Any, Final

from shared.ingest_tables import table_view
from shared.metric_keys import metric_partition, source_category_sentiment_pk, source_subcategory_pk
from shared.radar_store import SENTIMENT_LABELS
from shared.source_counters_from import recorded_day, source_counters_from_key
from shared.ws_repo import WorkspaceScope

#: Per agent, per tick: the most per-source counter partitions a threshold over sources may read (a category bucket
#: is one partition per source and sentiment label, a subcategory bucket one per source: 20 sources and 10 categories
#: are exactly this many, as are 20 sources and 40 subcategories).
MAX_SOURCED_READS: Final = 800

#: One counter partition's ``{YYYY-MM-DD: count}`` over the trigger's window (the heartbeat's ``daily_counts``).
DailyRead = Callable[[str], Mapping[str, int]]


def scope_sources(scope: Mapping[str, Any]) -> list[str]:
    """The ``source_platform`` ids a scope names (none: every source, the counters without sources)."""
    sources = scope.get('sources')
    return [source for source in sources if isinstance(source, str)] if isinstance(sources, list) else []


def partitions(bucket: str, sources: Sequence[str], workspace: WorkspaceScope | None) -> list[str]:
    """The per-source partitions of ``bucket`` (``cat`` or ``cat#sub``, the heartbeat's ``threshold_buckets``), in
    ``workspace``'s keys: a category's one per source and sentiment label, a subcategory's one per source."""
    category, _, subcategory = bucket.partition('#')
    if subcategory:
        return [metric_partition(workspace, source_subcategory_pk(source, category, subcategory)) for source in sources]
    return [metric_partition(workspace, source_category_sentiment_pk(source, category, label))
            for source in sources for label in SENTIMENT_LABELS]


def bucket_reads(bucket: str, sources: Sequence[str]) -> int:
    """How many partitions ``bucket`` reads (``partitions``' length): per source, one per sentiment label for a
    category, one for a subcategory."""
    return len(sources) * (1 if '#' in bucket else len(SENTIMENT_LABELS))


def capped(buckets: Sequence[str], sources: Sequence[str]) -> tuple[list[str], int]:
    """The first buckets whose partitions fit in ``MAX_SOURCED_READS`` (at least one), and how many are left unread."""
    kept: list[str] = []
    reads = 0
    for bucket in buckets:
        cost = bucket_reads(bucket, sources)
        if kept and reads + cost > MAX_SOURCED_READS:
            break
        kept.append(bucket)
        reads += cost
    return kept, len(buckets) - len(kept)


def summed_daily(read: DailyRead, bucket: str, sources: Sequence[str],
                 workspace: WorkspaceScope | None) -> dict[str, int]:
    """``{YYYY-MM-DD: count}`` of ``bucket``'s reviews from ``sources`` only: every partition's day summed."""
    total: dict[str, int] = {}
    for pk in partitions(bucket, sources, workspace):
        for day, count in read(pk).items():
            total[day] = total.get(day, 0) + count
    return total


def counts_start(aggregates_table: Any, workspace: WorkspaceScope | None, today: date) -> str:
    """The first whole day of the scope's per-source counters: its recorded day, else tomorrow (no row: nothing has
    been counted per source yet in this scope)."""
    item = table_view(workspace, aggregates_table).get_item(source_counters_from_key(workspace)).get('Item')
    return recorded_day(item) or (today + timedelta(days=1)).isoformat()


def first_counted_day(first_day: str, since_day: str | None) -> str:
    """The first day the threshold's count reads: the window's first day, or the baseline's day when later."""
    return since_day if isinstance(since_day, str) and since_day > first_day else first_day


def partial_detail(first_counted: str, start: str) -> dict[str, str]:
    """``{'counts_start': start}`` when the count reads a day before the counters are whole, else nothing."""
    return {'counts_start': start} if first_counted < start else {}
