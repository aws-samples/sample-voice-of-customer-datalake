"""A ``threshold`` trigger over ``scope.sources`` (8.00.00, the owner's decision of 2026-12-26; docs/autonomous-agents.md
"Triggers and budgets").

Without sources a threshold reads the aggregator's daily category counters (``METRIC#daily_category#…``), which count
every source. With ``scope.sources`` it reads the same category per source instead: the aggregator's
``METRIC#daily_source_category_sentiment#<source>#<category>#<label>`` rows (shared/metric_keys.py, G226), summed day
by day over the scope's sources and the four sentiment labels, one Query per source, category and label, in the
pass's own keys (a workspace's ``WS#{ws}#METRIC#…``, as without sources). The family has no subcategory, so such a
trigger counts per category and its scope names no subcategory (shared/agents_store.py refuses the rest). The reads
are capped per agent and tick (``MAX_SOURCED_READS``): the buckets past the cap are not read, logged and named in the
run's ``trigger_detail``.

The family starts with 8.00.00: a day before the scope's ``source_counters_from`` row (shared/source_counters_from.py)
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
from shared.metric_keys import metric_partition, source_category_sentiment_pk
from shared.radar_store import SENTIMENT_LABELS
from shared.source_counters_from import recorded_day, source_counters_from_key
from shared.ws_repo import WorkspaceScope

#: Per agent, per tick: the most per-source counter partitions a threshold over sources may read (each category bucket
#: is one partition per source and sentiment label: 20 sources and 10 categories are exactly this many).
MAX_SOURCED_READS: Final = 800

#: One counter partition's ``{YYYY-MM-DD: count}`` over the trigger's window (the heartbeat's ``daily_counts``).
DailyRead = Callable[[str], Mapping[str, int]]


def scope_sources(scope: Mapping[str, Any]) -> list[str]:
    """The ``source_platform`` ids a scope names (none: every source, the counters without sources)."""
    sources = scope.get('sources')
    return [source for source in sources if isinstance(source, str)] if isinstance(sources, list) else []


def bucket_cap(sources: Sequence[str]) -> int:
    """How many category buckets fit in ``MAX_SOURCED_READS`` for these sources (at least one)."""
    return max(1, MAX_SOURCED_READS // (max(len(sources), 1) * len(SENTIMENT_LABELS)))


def partitions(category: str, sources: Sequence[str], workspace: WorkspaceScope | None) -> list[str]:
    """The per-source partitions of ``category``: one per source and sentiment label, in ``workspace``'s keys."""
    return [metric_partition(workspace, source_category_sentiment_pk(source, category, label))
            for source in sources for label in SENTIMENT_LABELS]


def summed_daily(read: DailyRead, category: str, sources: Sequence[str],
                 workspace: WorkspaceScope | None) -> dict[str, int]:
    """``{YYYY-MM-DD: count}`` of ``category``'s reviews from ``sources`` only: every partition's day summed."""
    total: dict[str, int] = {}
    for pk in partitions(category, sources, workspace):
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
