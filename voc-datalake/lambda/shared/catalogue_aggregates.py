"""Every attribute a Gold row of ``voc-aggregates`` may store (8.00.00, G140; TENETS.md D2, D7).

The Gold tier is the ``METRIC#`` rows (a workspace's: ``WS#{ws}#METRIC#``): one row per counter family, value and day
(``sk`` = ``YYYY-MM-DD``), written by the aggregator from the feedback table's stream and rebuilt from Silver by
``scripts/retention/rebuild_aggregates.py``; and the earliest-data watermark, ``METRIC#meta`` / ``earliest_date``, and
(8.00.00) the day the per-source category and subcategory counters are whole from, ``METRIC#meta`` /
``source_counters_from``.
The table's other rows (settings, jobs, audit, plugin configuration) are configuration, not Gold, and are not
described here. ``FAMILIES`` names every counter partition a feedback item moves, from shared/metric_keys.py:
shared/test/test_data_catalogues.py runs the aggregator's ``counter_dimensions`` and its two update builders and
fails when one writes a partition or an attribute that has no entry here.
"""
from __future__ import annotations

from typing import Final

from shared.catalogue_kit import Dataset, field
from shared.earliest_date import EARLIEST_DATE_ATTRIBUTE, EARLIEST_DATE_SK, METRIC_META_PK
from shared.feedback import PERSONA_PREFIX
from shared.metric_keys import (
    APP_FEEDBACK_SENTINEL_FIELD,
    CATEGORY_PREFIX,
    CHANNEL_PREFIX,
    DAILY_TOTAL_PK,
    DIMENSION_PREFIX,
    DIMENSION_SENTIMENT_PREFIX,
    METRIC_PARTITION_PREFIX,
    PROFILE_LENGTH_PREFIX,
    PROFILE_RATING_PREFIX,
    PROFILE_SENTIMENT_PREFIX,
    SENTIMENT_AVG_PK,
    SENTIMENT_PREFIX,
    SOURCE_CATEGORY_SENTIMENT_PREFIX,
    SOURCE_PREFIX,
    SOURCE_SUBCATEGORY_PREFIX,
    SUBCATEGORY_PREFIX,
    TAG_PREFIX,
    URGENT_PK,
    USEFULNESS_PREFIX,
    WORKSPACE_COUNTER_ATTRIBUTE,
)
from shared.source_counters_from import SOURCE_COUNTERS_FROM_SK

#: The category and sentiment pair's counters (aggregator ``counter_dimensions`` spells it there alone; built on the
#: counters' prefix, as the hard delete's sweep builds it).
CATEGORY_SENTIMENT_PREFIX: Final = f'{METRIC_PARTITION_PREFIX}category_sentiment#'

#: Every counter partition, as its key is spelled: a fixed row, or a prefix and what follows it.
FAMILIES: Final = (
    DAILY_TOTAL_PK,
    URGENT_PK,
    SENTIMENT_AVG_PK,
    f'{SOURCE_PREFIX}{{source}}',
    f'{CATEGORY_PREFIX}{{category}}',
    f'{SUBCATEGORY_PREFIX}{{category}}#{{subcategory}}',
    f'{SENTIMENT_PREFIX}{{sentiment}}',
    f'{CATEGORY_SENTIMENT_PREFIX}{{category}}#{{sentiment}}',
    f'{PERSONA_PREFIX}{{persona_type}}',
    f'{DIMENSION_PREFIX}{{key}}#{{value}}',
    f'{DIMENSION_SENTIMENT_PREFIX}{{key}}#{{value}}#{{sentiment}}',
    f'{TAG_PREFIX}{{tag}}',
    f'{CHANNEL_PREFIX}{{channel}}',
    f'{USEFULNESS_PREFIX}{{source}}#{{band}}',
    f'{PROFILE_RATING_PREFIX}{{source}}#{{rating}}',
    f'{PROFILE_SENTIMENT_PREFIX}{{source}}#{{sentiment}}',
    f'{PROFILE_LENGTH_PREFIX}{{source}}#{{length}}',
    f'{SOURCE_CATEGORY_SENTIMENT_PREFIX}{{source}}#{{category}}#{{sentiment}}',
    f'{SOURCE_SUBCATEGORY_PREFIX}{{source}}#{{category}}#{{subcategory}}',
    METRIC_META_PK,
)

#: The writers (the served catalogue's ``steps``).
STEPS: Final[dict[str, str]] = {
    'aggregator': "The aggregator, from voc-feedback's stream: an item's arrival adds to its counters, a change "
                  'or a removal moves them back (lambda/aggregator/handler.py)',
    'rebuild': "An operator's rebuild of a scope's counters from Silver (scripts/retention/rebuild_aggregates.py)",
    'watermark': 'The earliest day with data, lowered by the aggregator (shared/earliest_date.py)',
    'source_counters_from': 'The day the per-source category and subcategory counters are whole from: set once by '
                            'the aggregator, lowered by a rebuild to the newest data (shared/source_counters_from.py)',
}

_A: Final = ('aggregator', 'rebuild')
#: The two METRIC#meta rows' writers.
_META: Final = ('watermark', 'source_counters_from')

FIELDS: Final = (
    field('pk', 'string', _A + _META, 'The counter partition: one of the families listed (a workspace '
          'counter: `WS#{ws}#` before it)', always=True, key=True, values=FAMILIES),
    field('sk', 'string', _A + _META, f'The day counted, `YYYY-MM-DD` (the watermark: `{EARLIEST_DATE_SK}`; the '
          f"per-source counters' start: `{SOURCE_COUNTERS_FROM_SK}`)", always=True, key=True),
    field('count', 'number', _A, 'How many items the row counts that day (the average: how many scores it sums)'),
    field('sum', 'number', _A, f"`{SENTIMENT_AVG_PK}` only: the sum of the day's sentiment scores (the average is "
          'sum / count)'),
    field(APP_FEEDBACK_SENTINEL_FIELD, 'number', _A, f"`{DAILY_TOTAL_PK}` only: the VoC app's own micro-feedback "
          'that day, counted nowhere else'),
    field('metric_type', 'string', _A, 'The breakdown a row belongs to (source, persona, tag, channel, usefulness, '
          'a dimension, a profile facet; a workspace: `WS#{ws}#{type}`): the metric_type index', key=True),
    field(WORKSPACE_COUNTER_ATTRIBUTE, 'string', _A, '`WS#{ws}#COUNTERS` on every workspace counter, `COUNTERS` on '
          'every deployment counter (8.00.00): its sparse keys-only index (gsi2-by-workspace-counter) lists them for '
          'the workspace delete and the rebuild', key=True),
    field('updated_at', 'string', _A + _META, 'When the row last moved (ISO 8601)', always=True),
    # The two METRIC#meta rows store their day under one name (shared/earliest_date.py, source_counters_from.py).
    field(EARLIEST_DATE_ATTRIBUTE, 'string', _META, f'`{METRIC_META_PK}` only: on `{EARLIEST_DATE_SK}` the earliest '
          f'day with data (an all-time window starts there); on `{SOURCE_COUNTERS_FROM_SK}` the day the per-source '
          'category and subcategory counters are whole from (a window that starts before it is a partial count)'),
)

DATASET: Final = Dataset('aggregates', 'voc-aggregates', STEPS, FIELDS)
