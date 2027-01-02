"""The counters one feedback item contributes to, and the metric type each counter row is indexed by.

Moved out of ``lambda/aggregator/handler.py`` (8.00.00) so the aggregator and the counters' recount and rebuild
(shared/aggregate_rebuild.py, the aggregates check and rebuild jobs, scripts/retention/rebuild_aggregates.py) read one
derivation without shared code importing a Lambda handler: the aggregator's increment and decrement paths call
``counter_dimensions`` and ``image_score``, the rebuild buckets every stored item through them.
"""
from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal

from shared.app_feedback_tag import is_app_feedback
from shared.dimension_config import DIMENSION_KEY_RE, DIMENSION_VALUE_RE, MAX_DIMENSIONS, MAX_TAGS
from shared.dynamo_values import finite_number_in
from shared.enrichment_pending import is_pending
from shared.feedback import PERSONA_PREFIX, persona_bucket
from shared.metric_keys import (
    APP_FEEDBACK_SENTINEL_FIELD,
    CATEGORY_PREFIX,
    CHANNEL_PREFIX,
    DAILY_TOTAL_PK,
    DIMENSION_PREFIX,
    DIMENSION_SENTIMENT_METRIC_TYPE,
    DIMENSION_SENTIMENT_PREFIX,
    PROFILE_METRIC_TYPES,
    SENTIMENT_PREFIX,
    SOURCE_PREFIX,
    SUBCATEGORY_PREFIX,
    TAG_PREFIX,
    URGENT_PK,
    USEFULNESS_METRIC_TYPE,
    USEFULNESS_PREFIX,
    source_category_sentiment_pk,
    source_subcategory_pk,
)
from shared.source_profile import profile_counter_pks
from shared.usefulness import USEFULNESS_UNRATED, stored_band

# Per-dimension-value and per-tag daily counters: `/metrics/dimensions` reads the
# sentiment rows of one dimension through the `metric_type` index
# (`dim_sentiment#<key>`, see `get_metric_type`). The per-`source_channel` counter is the
# `channel` filter's breakdown in `/feedback/entities`; tag and channel rows are on the
# `metric_type` index too.
SUBCATEGORY_MAX_CHARS = 64
CHANNEL_MAX_CHARS = 64


def get_metric_type(pk: str) -> str | None:
    """Extract metric type from pk for GSI indexing.

    The persona prefix comes from PERSONA_PREFIX rather than a literal: this tag is
    what puts the row on the `metric_type` GSI that both of `metrics_handler`'s
    aggregates branches query, so a prefix spelled here and differently where the pk
    is BUILT would leave every persona row untagged and the dimension empty with
    every count still computed correctly.
    """
    if pk.startswith(SOURCE_PREFIX):
        return 'source'
    if pk.startswith(PERSONA_PREFIX):
        return 'persona'
    if pk.startswith(DIMENSION_SENTIMENT_PREFIX):
        key = pk.removeprefix(DIMENSION_SENTIMENT_PREFIX).split('#', 1)[0]
        return f'{DIMENSION_SENTIMENT_METRIC_TYPE}{key}'
    if pk.startswith(TAG_PREFIX):
        return 'tag'
    if pk.startswith(CHANNEL_PREFIX):
        return 'channel'
    if pk.startswith(USEFULNESS_PREFIX):
        return USEFULNESS_METRIC_TYPE
    return next((kind for prefix, kind in PROFILE_METRIC_TYPES.items() if pk.startswith(prefix)), None)


def image_score(item: dict) -> Decimal:
    """The sentiment score an image contributes to the running average (none for the VoC app's own micro-feedback,
    which counts in no aggregate: `counter_dimensions`).

    A score stored as numeric TEXT is read as the number it spells (from a user's report and patch, #600): a processor
    result answered from its idempotency store was serialised by Powertools, which writes a Decimal as a string, so a
    row stored from a replay before the processor's fix (processor/handler.py ``_restored_numbers``) can hold
    ``sentiment_score`` as S, and an S operand to ``+`` fails the whole TransactWriteItems. Anything that is not a
    finite number is returned unchanged, so it still fails its own record alone (``_summable_score``): typed as the
    number its callers sum, as the image's value always was (DynamoDB refuses it, which is that record's failure).
    """
    if is_app_feedback(item):
        return Decimal('0')
    stored = item.get('sentiment_score', Decimal('0'))  # returned as stored unless it is finite numeric text
    parsed = finite_number_in(stored)   # (shared/dynamo_values.py: the one rule, Problem Analysis's too)
    return stored if parsed is None else parsed


def counter_dimensions(item: dict) -> list[tuple[str, str]]:
    """The (pk, field) counters one feedback item contributes to.

    ONE description of the dimensions, shared by the increment and the decrement
    path, because the two drifting apart is the failure mode this fix exists to
    remove: a dimension added to the insert path only would go up forever and
    never come back down — precisely the shape of the original bug, just narrower.
    This replaces a hardcoded `update_counter` call per dimension; an inverted copy
    of that list would have re-created the hazard on day one.

    URGENCY AND SUBCATEGORY ARE THE ONLY CONDITIONAL DIMENSIONS among the fixed axes (the
    admin dimensions, tags, channel and usefulness rows at the end are conditional too, each
    on a key-safe value / a stored band). Every other item below is appended
    unconditionally, because each read has a non-empty default — a reader asking
    "which of these might be absent?" gets one short answer. So the count varies with
    urgency and with whether the item carries a key-safe subcategory; no docstring in this module states
    the number, deliberately, because the list below is designed to be extended and a
    count restated in prose is a fact that goes stale where nothing checks it.

    ⚠️ A SECOND DIMENSION ON AN EXISTING pk IS NOW A TRANSACTION-BREAKING CHANGE.
    `counter_keys` turns each entry into `(pk, date, field)`, and an arrival sends every
    one of them as an entry of a single `TransactWriteItems` — where DynamoDB rejects
    two operations on ONE item outright, failing the whole request. Two dimensions
    sharing a pk with different FIELDS are two distinct entries here and one DynamoDB
    item there, so adding such a pair would fail every ingested record rather than
    counting one dimension oddly. Harmless on the single-write reversal path, which
    issues them sequentially. `test_the_transaction_names_each_item_once` is the guard;
    a dimension on a NEW pk, which is what every entry below is, needs nothing.

    The persona bucket comes from `shared.feedback.persona_bucket`, the one
    derivation this Lambda and `metrics_handler`'s scan path share, and
    test_persona_field_lockstep.py pins the field it reads against the field
    `processor/handler.py` actually writes. Prose could not hold that: reading a
    different field here than the insert path read makes every DECREMENT miss the
    row its insert created, so the two must move together, and "fix it in one
    place" is only true while something fails when they diverge.

    THAT DERIVATION IS ALSO WHAT CLOSES THE AXIS. It buckets a value outside
    PERSONA_ARCHETYPES as PERSONA_UNKNOWN, so every persona row this deploy writes
    is named by a member of that set, which nothing could guarantee while
    `persona_type` reached the pk verbatim (this repo's own fixtures use `loyal`, and
    `PUT /data-explorer/feedback` accepts the field with no allowlist).

    🔑 THE PERSONA AXIS BUCKETS BY ARCHETYPE (`persona_type`), NOT BY NAME. It
    bucketed by `persona_name` until an audit found 99.97% of a 6,239-item corpus
    in one `Unknown` bucket — a dimension useless while looking populated. The
    cause was NOT a field nothing writes: the processor writes both persona fields,
    and the enrichment contract declares `persona.name` as "string or null"
    precisely because this platform's corpus is scraped reviews and mostly
    anonymous form submissions. An anonymous item HAS no name to give, the
    processor strips None before writing, and so `persona_name` is legitimately
    absent on almost every item. A null name is therefore correct model output, and
    the axis was the thing that was wrong: `persona_type` is populated, and it is a
    closed enum (`existing_customer|prospect|churn_risk|advocate|unknown`), which
    is what a dimension you group by has to be — a person's name is an identifier,
    not an archetype. The `METRIC#persona#` prefix is deliberately unchanged, so
    `get_metric_type`, the `metric_type` GSI and every read path are untouched;
    only the source field moved.

    The move is FORWARD-ONLY. Rows the old derivation wrote keep their bucket, and
    since 8.00.00 a reversal no longer brings them down either: a rebuild
    (`scripts/retention/rebuild_aggregates.py`) zeroes every persona row outside
    PERSONA_ARCHETYPES on every date of its window, so the axis is correct once it ran.

    THE VoC APP'S OWN MICRO-FEEDBACK COUNTS NOWHERE (7.66.00, shared/app_feedback_tag.py): an item tagged
    ``voc_app`` is feedback about this tool, never about the customer's product (TENETS.md tenet 1), so it
    contributes no counter here and no score to the average (`image_score`). Both directions read this one
    function, so an edit that adds the tag takes the item's counters back out (the MODIFY's decrements are every
    counter the old image held) and one that removes it counts the item from then on. It still keeps its day's
    SENTINEL: one field of the daily total's row that no reader sums (`APP_FEEDBACK_SENTINEL_FIELD`, never
    `count`), so `_day_has_aggregates` sees a day of micro-feedback alone as live, as it does every other day.
    """
    if is_app_feedback(item):
        return [(DAILY_TOTAL_PK, APP_FEEDBACK_SENTINEL_FIELD)]
    if is_pending(item):
        return _pending_counters(item)
    source_platform = item.get('source_platform', 'unknown')
    category = item.get('category', 'other')
    sentiment_label = item.get('sentiment_label', 'neutral')
    urgency = item.get('urgency', 'low')  # pragma: no mutate - only ever compared with 'high'; any other default behaves the same
    # `persona_bucket`, the ONE derivation, shared with `metrics_handler`'s scan
    # path: it is what makes every row this deploy writes a member of
    # PERSONA_ARCHETYPES, which `scripts/retention/rebuild_aggregates.py` relies on to
    # zero a row only the pre-6.x derivation wrote. See that function.
    persona = persona_bucket(item)

    dimensions = [
        # DAILY_TOTAL_PK, not the literal: `_day_has_aggregates` reads this same
        # constant as its sentinel, and its argument for doing so is that this line
        # is unconditional. Two spellings would leave that dependency unmarked.
        (DAILY_TOTAL_PK, 'count'),
        (f'{SOURCE_PREFIX}{source_platform}', 'count'),
        (f'{CATEGORY_PREFIX}{category}', 'count'),
        (f'{SENTIMENT_PREFIX}{sentiment_label}', 'count'),
        # PERSONA_PREFIX, not the literal: `get_metric_type` tags this row for the
        # `metric_type` GSI by the same prefix and `metrics_handler` strips it back
        # off, across two Lambdas that cannot import each other.
        (f'{PERSONA_PREFIX}{persona}', 'count'),
    ]

    # Urgency counts (for alerts) — only urgent items have a row at all, so a
    # non-high item must not write one in either direction.
    if urgency == 'high':
        dimensions.append((URGENT_PK, 'count'))

    # Category + sentiment combo
    dimensions.append((f'METRIC#category_sentiment#{category}#{sentiment_label}', 'count'))
    # The same pair per source (8.00.00, G226): the Radar comparison's "us" side for a reader who may not see every
    # source sums only the sources it may (shared/radar_ours.py). Days before it have no row; a decrement of such an
    # item is refused like any absent row (`update_counter`), so no counter goes negative.
    dimensions.append((source_category_sentiment_pk(source_platform, category, sentiment_label), 'count'))
    # The per-source profile (shared/source_profile.py): rating, sentiment and text-length
    # rows, one each, for every item. Days before these rows existed have none; a decrement
    # for such an item is refused like any absent row, so no counter goes negative.
    dimensions.extend((pk, 'count') for pk in profile_counter_pks(item))

    # Per-subcategory daily count, read by the agent heartbeat's threshold trigger.
    # The second conditional dimension: an item with no usable subcategory has no
    # row, in either direction — the same function decides both, so it cannot drift.
    subcategory = subcategory_bucket(item)
    if subcategory is not None:
        # The same count per source (8.00.00, the owner's decision of 2026-12-27): a threshold trigger over
        # scope.sources sums it per subcategory (agents/heartbeat/sourced_threshold.py). One row, no sentiment split;
        # days before it have none, and a decrement of such an item is refused like any absent row.
        dimensions.append((source_subcategory_pk(source_platform, category, subcategory), 'count'))
        dimensions.append((f'{SUBCATEGORY_PREFIX}{category}#{subcategory}', 'count'))

    # Admin-defined dimensions and tags (docs/dimensions.md): one pk per entry,
    # so no two share an item inside the arrival transaction.
    dimensions.extend(_dimension_counters(item, sentiment_label))
    dimensions.extend((f'{TAG_PREFIX}{tag}', 'count') for tag in tag_buckets(item))
    channel = channel_bucket(item)
    if channel is not None:
        dimensions.append((f'{CHANNEL_PREFIX}{channel}', 'count'))
    usefulness = usefulness_bucket(item)
    if usefulness is not None:
        dimensions.append((usefulness, 'count'))

    return dimensions


def usefulness_bucket(item: dict) -> str | None:
    """The item's per-source usefulness row (``METRIC#daily_usefulness#<source>#<band>``), or None.

    Only a RATED item has a row (``shared.usefulness.stored_band``): an item stored before
    the band existed is never counted here, in either direction, and `/metrics/data-quality`
    reads it as unrated (the source's total minus its banded rows). A MODIFY that rates it
    (a reprocess backfill) or moves its band is a symmetric difference like any other.
    The source is the same `source_platform` (and default) the per-source row uses.
    """
    band = stored_band(item)
    if band == USEFULNESS_UNRATED:
        return None
    source = item.get('source_platform', 'unknown')
    return f'{USEFULNESS_PREFIX}{source}#{band}'


def channel_bucket(item: dict) -> str | None:
    """The item's ``source_channel`` when it is key-safe (no ``#``, at most 64 characters), else None."""
    channel = item.get('source_channel')
    if not isinstance(channel, str) or not channel or '#' in channel or len(channel) > CHANNEL_MAX_CHARS:
        return None
    return channel


def dimension_buckets(item: dict) -> list[tuple[str, str]]:
    """The item's key-safe ``(dimension key, value)`` pairs, at most MAX_DIMENSIONS.

    Stored values come from ``shared.dimension_config.resolve_dimensions``, whose
    key and value patterns admit no ``#``; anything else (a hand-edited row) is
    simply not counted, in either direction.
    """
    stored = item.get('dimensions')
    if not isinstance(stored, Mapping):
        return []
    pairs = [
        (key, value) for key, value in sorted(stored.items())
        if isinstance(key, str) and isinstance(value, str)
        and DIMENSION_KEY_RE.match(key) and DIMENSION_VALUE_RE.match(value)
    ]
    return pairs[:MAX_DIMENSIONS]


def tag_buckets(item: dict) -> list[str]:
    """The item's tags lower-cased, de-duplicated and key-safe, at most MAX_TAGS."""
    tags = item.get('tags')
    if not isinstance(tags, list):
        return []
    buckets: list[str] = []
    for tag in tags:
        if not isinstance(tag, str):
            continue
        bucket = tag.strip().lower()
        if bucket and '#' not in bucket and bucket not in buckets:
            buckets.append(bucket)
    return buckets[:MAX_TAGS]


def _pending_counters(item: dict) -> list[tuple[str, str]]:
    """An item stored before its enrichment (``enrichment: 'pending'``, 8.00.00, G177; shared/enrichment_pending.py):
    its day's total and its source count it, so it is visible and never lost, and no category, sentiment, persona,
    urgency or dimension row does (it holds none of them; its score is absent, so the average takes nothing:
    `image_score`). The re-enrichment's MODIFY then adds those rows (the symmetric difference of the two images)."""
    return [(DAILY_TOTAL_PK, 'count'), (f"{SOURCE_PREFIX}{item.get('source_platform', 'unknown')}", 'count')]


def _dimension_counters(item: dict, sentiment_label: object) -> list[tuple[str, str]]:
    label = sentiment_label if isinstance(sentiment_label, str) and '#' not in sentiment_label else 'neutral'
    counters: list[tuple[str, str]] = []
    for key, value in dimension_buckets(item):
        counters.append((f'{DIMENSION_PREFIX}{key}#{value}', 'count'))
        counters.append((f'{DIMENSION_SENTIMENT_PREFIX}{key}#{value}#{label}', 'count'))
    return counters


def subcategory_bucket(item: dict) -> str | None:
    """The subcategory an item is counted under, or None when it gets no row.

    Only a key-safe value counts: the enrichment model may return free text, but
    configured subcategory names are 1-64 characters with no whitespace or `#`
    (`shared/category_config.py`), so anything else cannot be one a trigger names.
    """
    value = item.get('subcategory')
    if not isinstance(value, str):
        return None
    if not value or len(value) > SUBCATEGORY_MAX_CHARS or '#' in value or any(c.isspace() for c in value):
        return None
    category = item.get('category', 'other')  # pragma: no mutate - the default is only tested for being a '#'-free str; any such literal behaves the same
    return value if isinstance(category, str) and '#' not in category else None
