"""The day from which the per-source counters are whole, one row per scope (8.00.00).

The aggregator counts each category and sentiment pair per source
(``METRIC#daily_source_category_sentiment#<source>#<category>#<label>``, shared/metric_keys.py) and each subcategory per
source (``METRIC#daily_source_subcategory#<source>#<category>#<subcategory>``) since the release that added both
families (8.00.00, together, so one row covers both): a day before it has no such rows, so a sum over them is a
partial count until an operator rebuilds the counters (scripts/retention/rebuild_aggregates.py, which recounts both).
This row says from which day the sum is whole:
``METRIC#meta`` / ``source_counters_from`` (``WS#{ws}#METRIC#meta`` in a workspace, shared/earliest_date.py
``meta_partition``), attribute ``date`` ('YYYY-MM-DD').

* The aggregator writes it once per scope, on the first INSERT it counts after the deploy, create-only: the day after
  that day (the deploy day itself holds only what was counted after the deploy). A refusal, the row already there, is
  the common outcome.
* ``rebuild_aggregates.py --apply`` lowers it to the first day it rebuilt, when its window runs to the newest data
  (no ``--to``): every row from that day on is then the stored reviews' own count.
* A reader (the agents heartbeat's threshold over ``scope.sources``, agents/heartbeat/sourced_threshold.py) takes a
  window that starts before it as partial and says so. No row: nothing has been counted per source yet, so the first
  whole day is tomorrow.

The row is a counter's metadata, not customer data: a workspace's delete sweeps its meta partition with its counters.
Data-layer only (no API-resolver imports), so the aggregator, the heartbeat and the rebuild script can use it.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import date, timedelta
from typing import Any, Final

from shared.earliest_date import meta_partition, parse_iso_date
from shared.ws_repo import WorkspaceScope

SOURCE_COUNTERS_FROM_SK: Final = 'source_counters_from'
SOURCE_COUNTERS_FROM_ATTRIBUTE: Final = 'date'


def source_counters_from_key(scope: WorkspaceScope | None = None) -> dict[str, str]:
    """The row's key: the deployment's ``METRIC#meta`` partition, or the workspace's."""
    return {'pk': meta_partition(scope), 'sk': SOURCE_COUNTERS_FROM_SK}


def first_whole_day(first_counted: date) -> str:
    """The first whole day once the aggregator first counted on ``first_counted``: the day after it."""
    return (first_counted + timedelta(days=1)).isoformat()


def _set_request(day: str, now_iso: str, scope: WorkspaceScope | None, condition: str) -> dict[str, Any]:
    """``update_item`` arguments that set the row's day to ``day`` under ``condition``."""
    return {
        'Key': source_counters_from_key(scope),
        'UpdateExpression': 'SET #date = :date, updated_at = :now',
        'ConditionExpression': condition,
        'ExpressionAttributeNames': {'#date': SOURCE_COUNTERS_FROM_ATTRIBUTE},
        'ExpressionAttributeValues': {':date': day, ':now': now_iso},
    }


def mark_request(first_counted: date, now_iso: str, scope: WorkspaceScope | None = None) -> dict[str, Any]:
    """``update_item`` arguments that record ``first_whole_day(first_counted)`` only when no day is recorded yet."""
    return _set_request(first_whole_day(first_counted), now_iso, scope, 'attribute_not_exists(#date)')


def lower_request(day: str, now_iso: str, scope: WorkspaceScope | None = None) -> dict[str, Any]:
    """``update_item`` arguments that set the day to ``day`` when none is recorded or the recorded one is later (a
    rebuild that made every row from ``day`` on whole)."""
    return _set_request(day, now_iso, scope, 'attribute_not_exists(#date) OR #date > :date')


def recorded_day(item: object) -> str | None:
    """The row's day ('YYYY-MM-DD'), or None when the row is absent or its day is malformed."""
    if not isinstance(item, Mapping):
        return None
    value = item.get(SOURCE_COUNTERS_FROM_ATTRIBUTE)
    return value if isinstance(value, str) and parse_iso_date(value) is not None else None
