"""The daily metric partitions of voc-aggregates: the aggregator writes them, the readers query them.

Declared once because the writer (``aggregator/handler.py``) and its readers (``api/metrics_handler.py``,
``agents/heartbeat``, ``briefing``) are separate Lambda bundles; each used to spell the prefixes itself. A row
is ``pk = <PREFIX><value>``, ``sk = <YYYY-MM-DD>``; the ``metric_type`` index carries ``<type>#<key>`` for the
breakdowns ``/metrics/*`` read by type (``dim_sentiment#<key>``, tags, channels).

These are the deployment-wide spellings. A workspace's counters (docs/multi-workspace.md) are the same rows under
``WS#{ws}#METRIC#…`` with ``metric_type`` ``WS#{ws}#<type>``: ``metric_partition`` and ``metric_type_partition``
turn one into the other through shared/ws_repo.py (``metric_pk``, ``metric_type``), so the writer and the readers
build both from one name.
"""
import re
from collections.abc import Iterator, Mapping
from typing import Any, Final

from shared.ws_repo import WorkspaceScope, metric_pk, metric_type

#: How every deployment-wide counter partition starts (the workspace's starts ``WS#{ws}#`` before it).
METRIC_PARTITION_PREFIX: Final = 'METRIC#'
DAILY_TOTAL_PK: Final = 'METRIC#daily_total'
#: The field of a daily total's row a VoC app micro-feedback item adds to (7.66.00, aggregator ``counter_dimensions``):
#: its day's sentinel, never the ``count`` a metric sums; the export's counts check adds it (every item is exported).
APP_FEEDBACK_SENTINEL_FIELD: Final = 'app_feedback_items'
#: The high-urgency daily count (alerts, ``/metrics/summary``'s ``urgent_count``).
URGENT_PK: Final = 'METRIC#urgent'
SENTIMENT_AVG_PK: Final = 'METRIC#daily_sentiment_avg'
SOURCE_PREFIX: Final = 'METRIC#daily_source#'
CATEGORY_PREFIX: Final = 'METRIC#daily_category#'
SUBCATEGORY_PREFIX: Final = 'METRIC#daily_subcategory#'
SENTIMENT_PREFIX: Final = 'METRIC#daily_sentiment#'
DIMENSION_PREFIX: Final = 'METRIC#daily_dim#'
DIMENSION_SENTIMENT_PREFIX: Final = 'METRIC#daily_dim_sentiment#'
DIMENSION_SENTIMENT_METRIC_TYPE: Final = 'dim_sentiment#'
TAG_PREFIX: Final = 'METRIC#daily_tag#'
# ``METRIC#daily_source_category_sentiment#<source_platform>#<category>#<label>`` (8.00.00, G226): the category and
# sentiment pair per source, so a reader that may not see every source can sum only the sources it may (the Radar
# comparison's "us" side, shared/radar_ours.py). No ``metric_type``: its readers name each partition.
SOURCE_CATEGORY_SENTIMENT_PREFIX: Final = 'METRIC#daily_source_category_sentiment#'
# ``METRIC#daily_source_subcategory#<source_platform>#<category>#<subcategory>`` (8.00.00, the owner's decision of
# 2026-12-27): the per-subcategory count per source, one row per review with a key-safe subcategory and no sentiment
# split, so a threshold trigger over ``scope.sources`` counts per subcategory (agents/heartbeat/sourced_threshold.py).
# No ``metric_type``: its readers name each partition.
SOURCE_SUBCATEGORY_PREFIX: Final = 'METRIC#daily_source_subcategory#'
CHANNEL_PREFIX: Final = 'METRIC#daily_channel#'
# ``METRIC#daily_usefulness#<source_platform>#<band>`` (``shared.usefulness`` bands; unrated items
# have no row: a reader takes them as the source's ``SOURCE_PREFIX`` total minus its banded rows).
USEFULNESS_PREFIX: Final = 'METRIC#daily_usefulness#'
USEFULNESS_METRIC_TYPE: Final = 'usefulness'
# The per-source profile (``shared.source_profile``): ``<PREFIX><source_platform>#<value>`` per facet, one
# metric type each so a window's read stays one small index query per facet. Days before the counters
# existed have no row: a reader takes the source total minus the rating rows as "not profiled".
PROFILE_RATING_PREFIX: Final = 'METRIC#daily_profile_rating#'
PROFILE_SENTIMENT_PREFIX: Final = 'METRIC#daily_profile_sentiment#'
PROFILE_LENGTH_PREFIX: Final = 'METRIC#daily_profile_length#'
PROFILE_METRIC_TYPES: Final = {
    PROFILE_RATING_PREFIX: 'profile_rating',
    PROFILE_SENTIMENT_PREFIX: 'profile_sentiment',
    PROFILE_LENGTH_PREFIX: 'profile_length',
}


def source_category_sentiment_pk(source: str, category: str, label: str) -> str:
    """The deployment-wide partition of one source's category and sentiment pair (``SOURCE_CATEGORY_SENTIMENT_PREFIX``);
    ``metric_partition`` names a workspace's."""
    return f'{SOURCE_CATEGORY_SENTIMENT_PREFIX}{source}#{category}#{label}'


def source_subcategory_pk(source: str, category: str, subcategory: str) -> str:
    """The deployment-wide partition of one source's subcategory count (``SOURCE_SUBCATEGORY_PREFIX``);
    ``metric_partition`` names a workspace's."""
    return f'{SOURCE_SUBCATEGORY_PREFIX}{source}#{category}#{subcategory}'


def metric_partition(scope: WorkspaceScope | None, pk: str) -> str:
    """The counter partition ``pk`` (a deployment-wide ``METRIC#…``) names: itself deployment-wide (``scope``
    None, unchanged), ``WS#{ws}#METRIC#…`` in a workspace (ValueError there for a ``pk`` that is not a counter
    partition: nothing outside ``METRIC#`` is moved under a workspace by accident)."""
    if scope is None:
        return pk
    name = pk.removeprefix(METRIC_PARTITION_PREFIX)
    if name == pk or not name:
        raise ValueError('not a counter partition')
    return metric_pk(scope, name)


#: (7.616.00, P3-3) The attribute every counter row of a workspace carries, ``WS#{ws}#COUNTERS``
#: (``workspace_counter_partition``, inside the workspace's own keys, as its view requires): the sparse, keys-only ``gsi2-by-workspace-counter`` index lists the workspace's
#: counters whatever their items, so its delete reaches a counter no stored item, setting or metric type names
#: (a free-text subcategory whose items were erased, a category an item left). Since 8.00.00 (review cdk-01) a
#: deployment's counter rows carry ``COUNTERS`` (``DEPLOYMENT_COUNTERS_PARTITION``), so the rebuild lists them on the
#: same index instead of a Scan of the table; the rows written before are stamped by voc-retention's layout backfill
#: (jobs/retention/layout_backfills.py, step ``deployment_counters``).
WORKSPACE_COUNTER_ATTRIBUTE: Final = 'ws_counter'
#: (8.00.00, review cdk-01) The ``gsi2-by-workspace-counter`` partition of the deployment's own counters.
DEPLOYMENT_COUNTERS_PARTITION: Final = 'COUNTERS'


#: The deployment's earliest-date watermark partition (shared/earliest_date.py ``meta_partition``): no counter.
_DEPLOYMENT_META_PK: Final = f'{METRIC_PARTITION_PREFIX}meta'

#: A workspace's counter partition as the aggregator keys it (``metric_partition``): ``WS#{ws}#METRIC#…``.
_WORKSPACE_COUNTER: Final = re.compile(r'WS#(?P<ws>[^#]+)#METRIC#.+')


def counter_partition(pk: object) -> str | None:
    """The ``ws_counter`` value of a workspace counter row's ``pk`` (``WS#{ws}#COUNTERS``); None for any other row
    (the 7.616.00 backfills: jobs/retention/layout_backfills.py, scripts/retention/backfill_ws_counter.py)."""
    found = _WORKSPACE_COUNTER.fullmatch(pk) if isinstance(pk, str) else None
    return f'WS#{found.group("ws")}#COUNTERS' if found else None


def counter_partition_update(row: Mapping[str, Any], value: str) -> dict[str, Any]:
    """The UpdateItem that sets ``ws_counter`` to ``value`` on ``row`` only while it is there and has none."""
    return {'Key': {'pk': row['pk'], 'sk': row['sk']}, 'UpdateExpression': 'SET #c = :c',
            'ConditionExpression': 'attribute_exists(pk) AND attribute_not_exists(#c)',
            'ExpressionAttributeNames': {'#c': WORKSPACE_COUNTER_ATTRIBUTE}, 'ExpressionAttributeValues': {':c': value}}


def workspace_counter_partition(scope: WorkspaceScope) -> str:
    """The ``gsi2-by-workspace-counter`` partition of a workspace's counters: ``WS#{ws}#COUNTERS``."""
    return scope.key('COUNTERS')


def counter_listing_partition(scope: WorkspaceScope | None) -> str:
    """The ``gsi2-by-workspace-counter`` partition of the scope's counters: the workspace's ``WS#{ws}#COUNTERS``, the
    deployment's ``COUNTERS`` (8.00.00): the ``ws_counter`` every counter row the aggregator and the rebuild write
    carries."""
    return DEPLOYMENT_COUNTERS_PARTITION if scope is None else workspace_counter_partition(scope)


def deployment_counter_partition(pk: object) -> str | None:
    """The ``ws_counter`` value of a deployment counter row's ``pk`` (``COUNTERS``): a ``METRIC#…`` partition other
    than the earliest-date watermark's ``METRIC#meta`` (no counter); None for any other row (the layout backfill,
    jobs/retention/layout_backfills.py)."""
    if not isinstance(pk, str) or not pk.startswith(METRIC_PARTITION_PREFIX) or pk == _DEPLOYMENT_META_PK:
        return None
    return DEPLOYMENT_COUNTERS_PARTITION if len(pk) > len(METRIC_PARTITION_PREFIX) else None


def metric_type_partition(scope: WorkspaceScope | None, kind: str) -> str:
    """The ``metric_type`` index partition of ``kind``: itself deployment-wide, ``WS#{ws}#{kind}`` in a workspace."""
    return kind if scope is None else metric_type(scope, kind)


def source_keyed_counts(counts: Mapping[str, int]) -> Iterator[tuple[str, str, int]]:
    """``(source, value, count)`` for every ``<source>#<value>`` counter key.

    The value is the LAST ``#`` segment, so a source name containing ``#`` still parses; a key
    with no source part is skipped. The caller decides which values it knows.
    """
    for key, count in counts.items():
        source, _, value = key.rpartition('#')
        if source:
            yield source, value, int(count)
