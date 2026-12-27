"""
Shared feedback utilities for LLM context building and API queries.
Used by metrics API, projects API, research step handler, MCP handler,
and job Lambdas (document generator, document merger).
"""

import logging
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from functools import cached_property

from boto3.dynamodb.conditions import Key

from shared import category_access
from shared.category_access import CategoryScope
from shared.feedback_partitions import category_partition, date_partition
from shared.feedback_sampling import (
    POOL_FIELDS,
    POOL_MAX_ROWS,
    FeedbackPool,
    Partition,
    fetch_full,
    read_channel_pool,
    read_pool,
    sample_evenly,
)
from shared.indexes import FEEDBACK_BY_CATEGORY_INDEX, FEEDBACK_BY_DATE_INDEX
from shared.item_filters import NO_ITEM_FILTERS, ItemFilters, parse_item_filters
from shared.subcategory_scope import stored_subcategory_pairs
from shared.logging import logger as powertools_logger
from shared.model_config import CHARS_PER_TOKEN
from shared.prompt_labels import PromptLabels
from shared.review_date_index import index_ready, read_review_window
from shared.time_budget import WalkBudget
from shared.timestamps import ISO_DAY_RE
from shared.ws_repo import WorkspaceScope

logger = logging.getLogger(__name__)

# Date-basis values for time filtering. Defined here (the data layer) so job
# Lambdas and Step Functions handlers don't pull API-resolver machinery just
# for the constants; shared.api re-exports them for API handlers.
# The imported basis filters by when the item entered the data lake (processing
#   date, the `date` attribute backing gsi1-by-date) — the historical default.
# The review basis filters by when the customer originally wrote the feedback
#   (`source_created_at`), e.g. to exclude years-old reviews that were only
#   imported recently.
DATE_BASIS_IMPORTED = 'imported'
DATE_BASIS_REVIEW = 'review'
VALID_DATE_BASES = (DATE_BASIS_IMPORTED, DATE_BASIS_REVIEW)


def validate_date_basis(value: str | None) -> str:
    """Validate a ``date_basis`` value from any boundary (query param, job
    payload, Step Functions input).

    Returns 'imported' (default) or 'review'. Unknown or missing values fall
    back to 'imported' so older clients keep the existing behavior.
    """
    if isinstance(value, str) and value.strip().lower() in VALID_DATE_BASES:
        return value.strip().lower()
    return DATE_BASIS_IMPORTED

# --- The persona metrics axis ------------------------------------------------
# WHICH FIELD "PERSONA" MEANS WHEN IT IS A DIMENSION, and what an item with no
# value for it is called. Two Lambdas bucket the same items by these values and
# must agree, so they live here, in the data layer, beside the date-basis
# constants and for the same reason: `aggregator/handler.py` writes the
# `METRIC#persona#<value>` counter rows from a stream, `metrics_handler`'s scan
# path buckets raw items itself when the caller asks for a review-date window or a
# source filter, and neither Lambda can import the other (each asset excludes the
# other's directory). One window read two ways answering two different things is
# the defect class this repo has now fixed twice; a shared constant is what makes
# "both paths read the same field" a fact rather than an intention.
#
# 🔑 `persona_type`, NOT `persona_name`. The processor writes both
# (`processor/handler.py`), and the counter bucketed by `persona_name` until an
# audit found 99.97% of a 6,239-item corpus under a single `Unknown` — an axis
# useless while looking populated. The cause was NOT a field nothing writes: the
# enrichment contract declares `persona.name` as "string or null" because this
# platform ingests scraped reviews and mostly anonymous form submissions, so an
# anonymous item HAS no name to give; the processor strips None before writing and
# `persona_name` is simply absent. A null name is correct output for anonymous
# feedback, so the field was not the bug — the AXIS was. `persona_type` is
# populated and is a closed enum, which is what a dimension you group by has to
# be; a person's name is an identifier, not an archetype.
PERSONA_FIELD = 'persona_type'

# The bucket an item with no archetype lands in, spelled as the enum spells it
# (`existing_customer|prospect|churn_risk|advocate|unknown`) rather than as a
# bespoke `Unknown`: the contract already defines a value for this exact idea, so
# every bucket name is one the contract declares. Aggregate rows written before the
# field moved keep their old `Unknown` bucket until an operator rebuilds them
# (`scripts/retention/rebuild_aggregates.py`: the rows no longer expire); the
# transition is forward-only by design, with one
# exception on the REVERSAL path — see `aggregator/handler.py::LEGACY_PERSONA_FIELD`.
#
# ⚠️ SO UNTIL A REBUILD THE TWO BRANCHES OF ONE ROUTE DISAGREE, which is worth
# saying plainly because it is an instance of the very defect class this
# file exists to prevent. `/metrics/personas` and `/feedback/entities` each have a
# SCAN branch that re-derives the bucket from raw items — so it reports the new axis
# for every item, whatever wrote it — and an AGGREGATES branch that reports what the
# stored rows say, which for pre-move days is legacy free text plus `Unknown`. Over a
# window spanning the move the default basis therefore publishes `Unknown` and
# `unknown` as two buckets meaning one thing, and `?date_basis=review` answers
# differently for the same window. Accepted rather than papered over: folding
# `Unknown` into this value at the two aggregates strip sites would hide the
# disagreement without making the stored rows agree, and the write side needs the two
# spellings to stay distinct (`LEGACY_PERSONA_UNKNOWN`).
#
# WHAT THIS BUCKET CANNOT TELL YOU, said out loud because the next person to ask
# "is enrichment healthy?" will look exactly here: it merges "the enrichment
# classified the archetype as `unknown`", "the field is absent, so no classification
# was recorded at all", and — since `persona_bucket` closed the axis to
# PERSONA_ARCHETYPES — "the field held a value the contract does not declare". All
# three land in this one partition, so a rising
# `unknown` does not distinguish an enrichment regression from a corpus that
# genuinely resists classification — a quieter variant of the blindness this axis
# was just repaired for. The trade was accepted because the alternative, a second
# bucket for the absent case, would put back a value the enrichment contract does
# not declare, which is the thing naming this bucket the enum's way removes. A
# caller who needs the two apart has to read the raw `persona_type` field on the
# feedback items (`/feedback`, `/data-explorer/feedback`), where absent and
# `unknown` are still different.
PERSONA_UNKNOWN = 'unknown'

# The archetypes the enrichment contract admits, which is the whole value space
# this axis can produce — `PERSONA_UNKNOWN` included, since the contract declares it.
#
# 🔑 THIS SET IS WHAT MAKES THE AXIS CLOSED, and `persona_bucket` below is what makes
# that true rather than hoped for. A value outside it buckets as PERSONA_UNKNOWN, so
# the rows this deploy writes are exactly `PERSONA_PREFIX + <a member of this set>`
# and nothing else. Two things depend on that being a FACT:
#
#   * the reversal's pre-deploy compatibility
#     (`aggregator/handler.py::_reverse_a_pre_deploy_persona_row`) builds a partition
#     key out of a free-text `persona_name` and must refuse to aim its `-1` at a row
#     this deploy actively writes. Membership of this set is the only way it can know
#     — and while an arbitrary `persona_type` could still reach a pk, that test was
#     WRONG: review demonstrated a live `METRIC#persona#loyal` row (this repo's own
#     fixtures use `persona_type: 'loyal'`, and `PUT /data-explorer/feedback` accepts
#     the field with no allowlist) decremented 500 → 499 for an item counted
#     elsewhere, because `loyal` is not in this set and so passed the guard;
#   * a dimension a caller GROUPS BY is only useful if its value space is knowable.
#     An MCP client reading these keys can enumerate them from the contract.
#
# WHAT CLOSING IT COSTS, stated where the closing happens: an out-of-contract
# `persona_type` (an LLM ignoring the enum, or a hand edit through the Data Explorer)
# is counted as unclassified rather than under its own name, so the axis cannot show
# that the model returned something the contract does not declare. That is the same
# trade PERSONA_UNKNOWN already makes, and the same place to look for the
# distinction: the raw `persona_type` on the feedback items.
#
# 🔑 THE PROMPT IS STILL THE CONTRACT; this is a copy, and it is pinned as one.
# `processor/handler.py`'s `USER_PROMPT_TEMPLATE` is what the model is told to
# return, so it is the only place that DEFINES the value space, and
# test_persona_field_lockstep.py::test_the_shared_archetypes_are_the_ones_the_enrichment_enum_declares
# reads the enum back out of that prompt and fails if the two disagree. Without that
# pin this would be a second declaration of the contract, which is the drift the
# rest of this block exists to prevent. `null` is not a member: it is the contract's
# way of saying "no value", and PERSONA_UNKNOWN is the bucket that case lands in.
PERSONA_ARCHETYPES = frozenset({
    'existing_customer',
    'prospect',
    'churn_risk',
    'advocate',
    PERSONA_UNKNOWN,
})

# The partition prefix the persona counter rows are keyed by. Shared for the same
# reason as the two above, and one more particular to it: it is spent by FOUR
# call sites in two Lambdas that cannot import each other —
# `aggregator/handler.py` builds the pk with it and `get_metric_type` tags the row
# for the `metric_type` GSI by it, while `metrics_handler` strips it back off in
# both of its aggregates branches. A prefix changed where the rows are WRITTEN and
# not where they are READ leaves the GSI untagged and the dimension empty while
# every count is still computed correctly, which is the worst kind of wrong: no
# error, no log, an empty axis.
#
# It deliberately did NOT move when the source field did. The axis is still
# "persona"; only where its value comes from changed.
PERSONA_PREFIX = 'METRIC#persona#'


def persona_bucket(item: dict) -> str:
    """The persona bucket one feedback item belongs to. THE only derivation.

    🔑 SHARED, THOUGH AN EARLIER ROUND OF THIS CHANGE ARGUED IT SHOULD NOT BE, and
    the argument that moved it is worth keeping because it is the general one. That
    round's reasoning was: a constant two Lambdas must SPELL alike is a fact (share
    it), while an expression they must COMPUTE alike is a behaviour (pin it with a
    test) — and the `or`-not-a-`.get`-default reasoning read differently on each
    side, so each side carried it where its code was.

    That held while the derivation was `item.get(PERSONA_FIELD) or PERSONA_UNKNOWN`,
    two tokens and one operator. It stopped holding when the membership test below
    was added: a derivation with a BRANCH in it is no longer a spelling that two
    docstrings can keep aligned. The property the axis now rests on — every row this
    deploy writes is named by a member of PERSONA_ARCHETYPES — is a property of the
    DERIVATION, not of the constants, so a second copy of it is a second place the
    value space can be widened. The write side's collision guard would then be
    reasoning about a set the read side no longer respects.

    `or`, not a `.get` default: the processor strips None before writing, but a
    stream image edited by hand, or any writer storing an explicit null, delivers the
    key present and empty — and a default does not apply to a present key, so
    `METRIC#persona#None` would be a partition nothing else ever writes to or reads
    from. Invisible, and unreachable by a later reversal.

    Membership, not just non-emptiness, and the two call sites need it for different
    halves of one reason. On the WRITE side it is what makes the rows this deploy
    creates enumerable, which the pre-deploy collision guard depends on. On the READ
    side it is what stops the scan branch reporting a bucket the aggregates branch
    could not have produced for the same item — one window, two branches, two value
    spaces, which is the defect class this axis has now been repaired for twice.
    """
    persona = item.get(PERSONA_FIELD) or PERSONA_UNKNOWN
    return persona if persona in PERSONA_ARCHETYPES else PERSONA_UNKNOWN


def has_legacy_persona_buckets(buckets: Iterable[str]) -> bool:
    """Does this persona breakdown contain a bucket the current axis cannot write?

    🔑 A READ-SIDE HONESTY FLAG, and the reason it exists is the transition note at
    `PERSONA_UNKNOWN`: until a rebuild of the window the aggregates branch of
    `/metrics/personas` and `/feedback/entities` returns rows written by the old
    derivation — free-text names and a capitalised `Unknown` — beside the enum's
    values, and a caller cannot tell residue from a live bucket. An MCP client is a
    model reading these keys and reporting on them, which is precisely the case where
    a correct-but-unqualified answer is read as a qualified one.

    This is `is_partial`'s argument applied to a second dimension of the same
    response: a qualified answer must SAY it is qualified, rather than leaving the
    qualification in a comment or a PR body.

    ⚠️ IT REPORTS, IT DOES NOT REPAIR. Normalising a legacy key into PERSONA_UNKNOWN
    on read was considered and rejected: it would fold real free-text counts into the
    empty bucket, which makes the transition invisible in the other direction and
    corrupts the one bucket an operator watches to judge enrichment health. The counts
    come back exactly as stored; only their presence is flagged.

    Membership of PERSONA_ARCHETYPES is the whole test, and it is complete for the
    same reason the aggregator's collision guard is: `persona_bucket` closes the axis,
    so every bucket THIS deploy can write is a member. Deletable once no pre-move
    aggregate row is left (the rows no longer expire: once an operator has rebuilt the
    windows that hold them, `scripts/retention/rebuild_aggregates.py`), and the flag
    going permanently false is the signal.
    """
    return any(bucket not in PERSONA_ARCHETYPES for bucket in buckets)


# Maximum number of days to look back when querying by date.
#
# Deliberately BOUNDED even though windows now reach all time (`days=0`, up to
# MAX_FEEDBACK_WINDOW_DAYS): this path SAMPLES feedback into an LLM prompt (chat,
# research, persona and document jobs), it does not count it, and a prompt holds a
# few hundred items however wide the window. The stream Lambda's
# `feedback-scan.ts` mirrors the same 90 (`test_lookback_window_lockstep.py`).
MAX_LOOKBACK_DAYS = 90

# The persona / research pre-check's read (``feedback_context_exists``): it runs on a
# synchronous REST call, so it reads at most this much and, if it could not finish,
# lets the job decide instead of answering "no feedback".
PROBE_BUDGET_SECONDS = 8
PROBE_MAX_ROWS = 5_000


def lookback_days(days: int) -> int:
    """The sampled window for a `days` request: 0 (all time) samples the widest
    window this path allows, anything else is capped at MAX_LOOKBACK_DAYS.

    Since the sample-walk change this is a budget of days WITH DATA, not of
    calendar days: see ``sample_walk_days``."""
    return MAX_LOOKBACK_DAYS if days <= 0 else min(days, MAX_LOOKBACK_DAYS)


# How far back (calendar days) the date walk may go to fill its sample when the
# newest days hold no feedback. Without it a 90-calendar-day cap made "Last year"
# and "All time" read only the last 90 days: on a deployment whose newest
# feedback is older than that, every persona / document / research job failed
# with "No feedback data found" while thousands of records sat in the window the
# user picked. The walk still stops after MAX_LOOKBACK_DAYS days that returned
# data (or at the fetch ceiling), so the sample size is unchanged; only empty
# days are skipped past. An empty-day query is one cheap GSI read, so the worst
# case (an empty table, all time) is this many reads.
MAX_SAMPLE_WALK_DAYS = 400


def sample_walk_days(days: int) -> int:
    """Calendar days the date walk may cover for a `days` request (0 = all time)."""
    return MAX_SAMPLE_WALK_DAYS if days <= 0 else min(days, MAX_SAMPLE_WALK_DAYS)

# The read behind every sample (shared/feedback_sampling.py) is bounded by its
# pool row cap (POOL_MAX_ROWS) and the walk time budget, not per partition: a
# per-partition ceiling is exactly what made one big import day the whole sample.

# Shape guard for basis dates: a malformed source_created_at (e.g.
# "unavailable") would otherwise compare lexicographically above any
# YYYY-MM-DD cutoff.

# --- LLM context budgeting (issue #231) --------------------------------------
# Lives here, next to format_feedback_for_llm, because the producer of the
# context string and every consumer that has to bound it must agree on one set
# of numbers. Before this, the persona path applied three independent caps
# (fetch limit, a 30 000-char slice in projects.py, and a 15 000-char slice in
# prompts.py) and reported none of them, so the narrowest one silently decided
# how much of the corpus the model actually saw.

# Each formatted record starts with this marker (see format_feedback_for_llm).
# Truncation cuts on it so the model never receives half a review, and the
# surviving records can be counted rather than estimated.
REVIEW_BLOCK_MARKER = '### Review '

# Rough Bedrock/Claude tokenisation for English prose (shared/model_config.py's): converts a model's advertised
# context window (quoted in tokens) into a character budget.

# Tokens a persona/document generation chain spends on things that are NOT
# feedback content: the system prompts, the templated instructions wrapped
# around the feedback block, the {previous} text chained between steps, and
# each step's max_tokens output allowance. persona-generation.json needs ~3 K
# for templates and 16 K of combined output budget, so 40 K is better than 2x
# headroom.
CONTEXT_OVERHEAD_TOKENS = 40_000

# Fraction of the remaining window we are willing to fill with feedback. Kept
# well below 1.0 deliberately: prefill latency and input-token cost both scale
# linearly with the context, and CHARS_PER_TOKEN is an estimate that
# under-counts non-English text (where one character can exceed one token).
CONTEXT_UTILISATION = 0.5

# Per-field caps inside one formatted record. Every free-text field is clipped
# so FEEDBACK_CHARS_PER_ITEM_MAX below is a real upper bound and not an average:
# the enrichment fields are LLM-generated and unbounded upstream, so without
# these one verbose record could consume the budget of several and the item
# limit derived from the character budget would not hold.
MAX_ORIGINAL_TEXT_CHARS = 600
MAX_ENRICHMENT_FIELD_CHARS = 400
MAX_LABEL_CHARS = 60

# Upper bound on the characters format_feedback_for_llm emits per item, given
# the per-field caps above. Measured:
#   plain item (600-char original_text):                   ~855 chars
#   every optional field present and at its cap:         ~2 135 chars
# (7.614.00: the review date and the import date each on their own line, +33.)
# Pinned by TestFeedbackBudgetDerivation in shared/test/test_feedback.py — if
# the formatter grows a field, that test fails rather than letting the derived
# item limits quietly stop fitting the budget.
FEEDBACK_CHARS_PER_ITEM_MAX = 2_200

# Context window of every model in the allowlist (shared/model_config.py).
# Used as the fallback when the resolved model is unknown; callers that can
# resolve a surface should pass that model's real window instead.
DEFAULT_CONTEXT_WINDOW_TOKENS = 200_000


def feedback_char_budget(
    window_tokens: int = DEFAULT_CONTEXT_WINDOW_TOKENS,
    overhead_tokens: int = CONTEXT_OVERHEAD_TOKENS,
    utilisation: float = CONTEXT_UTILISATION,
) -> int:
    """Characters of formatted feedback that fit in a model's context window.

    Derived rather than hardcoded so the budget follows the model instead of
    assuming one: ``shared.model_config`` resolves the model per surface at
    runtime, so a literal tuned for a 200 K-token window would silently
    overflow a smaller one (a hard Bedrock ValidationException, which is worse
    than the truncation it replaced).

    Args:
        window_tokens: The resolved model's context window, in tokens.
        overhead_tokens: Tokens reserved for prompts, chaining, and output.
        utilisation: Fraction of the remainder to fill with feedback.

    Returns:
        A character budget, never negative.

    The reserve is sized to the model: at most half its window (a 32,000-token custom model reserves 16,000, where
    the fixed 40,000 left it nothing, and every document was written from one review); a window of 80,000 tokens or
    more reserves ``overhead_tokens`` as before, so Claude's budgets are unchanged.
    """
    reserve_tokens = min(overhead_tokens, window_tokens // 2)
    usable_tokens = max(window_tokens - reserve_tokens, 0)
    return int(usable_tokens * utilisation) * CHARS_PER_TOKEN


def feedback_item_limit(char_budget: int) -> int:
    """How many items to fetch so a full corpus fits inside ``char_budget``.

    Derived from the measured worst case per item so the character budget acts
    as a backstop for unusually long records, not as the operative limit. When
    the two are set independently they drift: a 500-item limit against a
    200 000-char budget truncated away more than half of every full corpus, on
    the default path, while reporting nothing.
    """
    return max(char_budget // FEEDBACK_CHARS_PER_ITEM_MAX, 1)


def _as_text(value) -> str:
    """Coerce a DynamoDB field to a string; ``None`` becomes ``''``.

    Separate from :func:`_clip` so the pre-clip length can be measured without
    repeating the coercion — that measurement is what makes the clipping
    reportable rather than silent.
    """
    if value is None:
        return ''
    return value if isinstance(value, str) else str(value)


def _clip(value, max_chars: int = MAX_ENRICHMENT_FIELD_CHARS) -> str:
    """Coerce to str and clip to ``max_chars``, marking a clip with an ellipsis.

    Guards the per-item size bound the derived item limits rest on. Tolerates
    None and non-string values because these fields come from DynamoDB items
    whose enrichment may be absent or, after a partial write, the wrong type.
    """
    text = _as_text(value)
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + '…'


def count_feedback_records(context: str) -> int:
    """Number of complete formatted feedback records in ``context``."""
    return context.count(REVIEW_BLOCK_MARKER)


def truncate_feedback_context(context: str, max_chars: int) -> tuple[str, int, bool]:
    """Trim a formatted feedback block to ``max_chars`` on a record boundary.

    Cutting at an arbitrary character offset hands the model a partial
    record — an unterminated ``- Full Text: "…``, or a ``- Sentiment:`` label
    with no value — which it may reason from as if it were real data. So walk
    back to the last complete record instead, and report how many survived so
    callers can say what the model actually saw rather than what was fetched.

    Args:
        context: Output of :func:`format_feedback_for_llm`.
        max_chars: Character budget. Non-positive means "no limit".

    Returns:
        ``(context, records_used, truncated)``.
    """
    if max_chars <= 0 or len(context) <= max_chars:
        return context, count_feedback_records(context), False

    head = context[:max_chars]
    # Drop the trailing partial record. rfind on the newline-prefixed marker so
    # a marker at offset 0 (the whole budget is one record) is not mistaken for
    # a boundary and truncated to nothing.
    cut = head.rfind('\n' + REVIEW_BLOCK_MARKER)
    if cut > 0:
        head = head[:cut]
    records_used = count_feedback_records(head)
    return (
        head + '\n\n[... additional feedback truncated ...]',
        records_used,
        True,
    )


def basis_date(item: Mapping, date_basis: str) -> str:
    """Return the YYYY-MM-DD date used to filter/bucket an item.

    'imported' uses the processing date (`date`, mirrors gsi1-by-date).
    'review' uses the date the customer wrote the feedback
    (`source_created_at`), falling back to the import date for items whose
    source date is missing or malformed.

    Note: source_created_at is the source-local date while cutoffs are UTC,
    so items written just before/after local midnight can shift by one day
    at window edges. Accepted at date granularity.
    """
    if date_basis == DATE_BASIS_REVIEW:
        source_created = (item.get('source_created_at') or '')[:10]  # pragma: no mutate  any non-date default fails the ISO match below
        if ISO_DAY_RE.match(source_created):
            return source_created
    return item.get('date', '')


def window_cutoff(days: int) -> str:
    """Oldest YYYY-MM-DD covered by an N-day window ending today (UTC)."""
    now = datetime.now(UTC)
    return (now - timedelta(days=days - 1)).strftime('%Y-%m-%d')


@dataclass(frozen=True)
class _PoolRequest:
    """One window read: the partitions to walk and the predicate every row must pass."""

    days: int
    sources: list[str]
    categories: list[str]
    sentiments: list[str]
    date_basis: str
    max_dated_days: int
    extra: ItemFilters
    scope: CategoryScope | None
    #: The workspace whose feedback is read (None: the deployment's), each partition's own key prefix.
    workspace: WorkspaceScope | None

    @property
    def by_category(self) -> bool:
        return bool(self.categories and not self.sources)

    def partitions(self) -> Iterator[Partition]:
        """Category partitions (all time, windowed by ``admits``) or one day partition per day, newest first."""
        if self.by_category:
            for category in self.categories:
                yield Partition(FEEDBACK_BY_CATEGORY_INDEX,
                                Key('gsi2pk').eq(category_partition(self.workspace, category)))
            return
        today = datetime.now(UTC)
        for i in range(self.days):
            date = (today - timedelta(days=i)).strftime('%Y-%m-%d')
            yield Partition(FEEDBACK_BY_DATE_INDEX, Key('gsi1pk').eq(date_partition(self.workspace, date)), dated=True)

    @cached_property
    def window_floor(self) -> str:
        """The cutoff rows must reach, or '' when the partitions already bound the window.

        Day partitions and the channel index's key range ARE the import window;
        category partitions span all time, and the 'review' basis narrows any read
        (a review is never imported before it was written, so the import window
        always contains the review window).
        """
        if self.by_category or self.date_basis == DATE_BASIS_REVIEW:
            return window_cutoff(self.days)
        return ''

    def admits(self, item: Mapping) -> bool:
        """Every filter of the request, the window and the caller's scope included."""
        return (
            (not self.window_floor or basis_date(item, self.date_basis) >= self.window_floor)
            and (not self.sources or item.get('source_platform') in self.sources)
            and (not self.sentiments or item.get('sentiment_label') in self.sentiments)
            # Checked on category-index rows too: the re-check of the fully fetched sample must
            # see a review re-categorised since the (eventually consistent) index read.
            and (not self.categories or item.get('category') in self.categories)
            and self.extra.admits(item)
            and (self.scope is None or category_access.admits_item(self.scope, item))
        )


def _read_matching_pool(
    feedback_table, request: _PoolRequest, stop_after: int = 0, *,
    budget: WalkBudget | None = None, max_rows: int = POOL_MAX_ROWS,
) -> FeedbackPool:
    """The window's matching rows (projected): the channel index when a channel is set, else the walk.

    ``stop_after`` (0 = never) ends the read once that many rows matched (the existence probe).
    """
    budget = budget or WalkBudget()
    if request.extra.channel:
        pool = read_channel_pool(
            feedback_table, request.extra.channel, window_cutoff(request.days),
            admit=request.admits, budget=budget, max_rows=max_rows, scope=request.workspace,
        )
        if pool is not None:
            return pool
    review_pool = _read_review_pool(feedback_table, request, budget=budget, max_rows=max_rows)
    if review_pool is not None:
        return review_pool
    return read_pool(
        feedback_table, request.partitions(), admit=request.admits, budget=budget,
        row_condition=request.extra.row_condition(),
        max_dated=0 if request.by_category else request.max_dated_days,
        stop_after=stop_after, max_rows=max_rows,
    )


def _read_review_pool(feedback_table, request: _PoolRequest, *, budget: WalkBudget,
                      max_rows: int) -> FeedbackPool | None:
    """A review-basis window's rows from ``gsi6-by-review-date`` (shared/review_date_index.py), or None: the request
    is not one (the import basis, a category read, which its own partitions serve), its scope's reviews are not all
    keyed yet (no backfill mark), or the window has no days the index serves; the caller then walks the import days.

    Every row is read from the table with ``POOL_FIELDS`` and passes the request's predicate, as on the walk.
    """
    if request.date_basis != DATE_BASIS_REVIEW or request.by_category or not index_ready(request.workspace):
        return None
    window = read_review_window(feedback_table, request.workspace, request.window_floor, fields=POOL_FIELDS,
                                budget=budget, max_rows=max_rows)
    if window is None:
        return None
    rows, capped = window
    return FeedbackPool(rows=[row for row in rows if request.admits(row)], read=len(rows), capped=capped)


def _sample_window(feedback_table, request: _PoolRequest, size: int) -> list[dict]:
    """An even sample of ``size`` of the window's matching feedback, fetched in full.

    In spread order (``feedback_sampling.spread_order``): every prefix is itself an even
    sample, so a caller that trims the tail to fit a token budget still covers the window.
    """
    pool = _read_matching_pool(feedback_table, request)
    # Category partitions are not in date order; the pool is, so the sample is too.
    rows = sorted(pool.rows, key=lambda row: str(row.get('date') or ''), reverse=True) \
        if request.by_category else pool.rows
    picked = sample_evenly(rows, size)
    powertools_logger.info(
        f"[FEEDBACK] Sampled {len(picked)} of {len(rows)} matching reviews"
        f"{' (at least; the read was capped)' if pool.capped else ''}",
        extra={'sampled': len(picked), 'matched': len(rows), 'read': pool.read, 'capped': pool.capped,
               'sampled_days': len({str(row.get('date') or '') for row in picked})},
    )
    # Re-checked on the full items: a review re-categorised (or moved out of the caller's
    # scope) between the projected read and the fetch must not reach the model.
    return [item for item in fetch_full(feedback_table, picked) if request.admits(item)]


def query_feedback_by_date(
    feedback_table,
    days: int = 30,
    sources: list[str] | None = None,
    categories: list[str] | None = None,
    sentiments: list[str] | None = None,
    limit: int = 500,
    offset: int = 0,
    date_basis: str = DATE_BASIS_IMPORTED,
    category_scope: CategoryScope | None = None,
    item_filters: ItemFilters = NO_ITEM_FILTERS,
    *,
    workspace: WorkspaceScope | None,
) -> list[dict]:
    """Query feedback items by date range with optional filters, in ``workspace`` (its by-date, by-category and
    by-channel partitions, ``WS#{ws}#…``; None the deployment's, as before: 3h-S8).

    This is the single source of truth for date-based feedback queries.
    All handlers should use this instead of reimplementing the date loop.

    Args:
        feedback_table: DynamoDB Table resource for feedback.
        days: Number of days to look back from today; 0 = all time. The read
            covers up to ``sample_walk_days(days)`` calendar days and stops
            after ``lookback_days(days)`` days that returned feedback, so
            empty recent days do not empty the sample.
        sources: Optional list of source_platform values to keep.
        categories: Optional list of category values to keep.
            When set *without* sources, queries GSI2 by category instead.
        sentiments: Optional list of sentiment_label values to keep.
        limit: Maximum number of items to return after filtering.
        offset: Number of items to skip (for pagination).
        date_basis: 'imported' (default) windows by ingestion date;
            'review' windows by the date the customer wrote the feedback
            (source_created_at, import-date fallback).
        category_scope: The category scope of the user the read is FOR (a
            job captures its starter's). None = unrestricted (legacy jobs).
            A restricted scope intersects ``categories``; if nothing is left
            the result is empty, never "unfiltered".
        item_filters: channel (pushed down; ``gsi5-by-channel`` when it
            exists), dims, tag and rating (in memory).

    Returns:
        An EVEN sample of everything the window matches (``offset + limit``
        items spread across the whole window in proportion, in spread order: any
        prefix covers the whole window too),
        sliced by offset/limit. Not the newest N: see shared/feedback_sampling.py.
    """
    request = _pool_request(
        feedback_table, days=days, sources=sources, categories=categories, sentiments=sentiments,
        date_basis=date_basis, category_scope=category_scope, item_filters=item_filters, workspace=workspace,
    )
    if request is None:
        return []
    return _sample_window(feedback_table, request, offset + limit)[offset:offset + limit]


def _pool_request(
    feedback_table, *, days: int, sources: list[str] | None, categories: list[str] | None,
    sentiments: list[str] | None, date_basis: str, category_scope: CategoryScope | None,
    item_filters: ItemFilters, workspace: WorkspaceScope | None,
) -> _PoolRequest | None:
    """The read a request makes, or None when it can match nothing (no table, an emptied scope)."""
    if not feedback_table:
        logger.warning("No feedback table provided, returning empty list")
        return None
    categories = category_access.intersect_requested(category_scope, categories)
    # Only the CATEGORY rule can empty the request: a source-restricted scope with
    # every category still reads, and `admits` applies its source rule per row.
    if category_scope is not None and not category_scope.categories_all and not categories:
        return None
    return _PoolRequest(
        days=sample_walk_days(days),
        sources=list(sources or []),
        categories=list(categories or []),
        sentiments=list(sentiments or []),
        date_basis=date_basis or DATE_BASIS_IMPORTED,
        max_dated_days=lookback_days(days),
        extra=item_filters,
        scope=category_scope,
        workspace=workspace,
    )


def feedback_context_exists(feedback_table, filters: dict, *, workspace: WorkspaceScope | None) -> bool:
    """Does anything match ``filters`` (the :func:`get_feedback_context` dict) in ``workspace``?

    The synchronous pre-check of the persona and research routes: the same
    window, filters and scope as the job's read, stopping at the first match
    instead of reading the whole pool.
    """
    request = _pool_request(feedback_table, **context_query_args(filters), workspace=workspace)
    if request is None:
        return False
    # The probe sits on a synchronous REST call: a bounded read, and a read it could
    # not finish counts as "may match" so the job (which has minutes) decides.
    pool = _read_matching_pool(
        feedback_table, request, stop_after=1,
        budget=WalkBudget(seconds=PROBE_BUDGET_SECONDS), max_rows=PROBE_MAX_ROWS,
    )
    return bool(pool.rows) or pool.capped


def context_request(feedback_table, filters: dict, *,
                    workspace: WorkspaceScope | None) -> _PoolRequest | None:
    """The read :func:`get_feedback_context` makes for ``filters`` in ``workspace``; None when it can match nothing.

    For the wizards' live count (``shared/persona_feedback_preview.py``): the same window,
    partitions and predicate the generation's sample is drawn from.
    """
    return _pool_request(feedback_table, **context_query_args(filters), workspace=workspace)


def read_context_pool(feedback_table, request: _PoolRequest, *, budget: WalkBudget) -> FeedbackPool:
    """Every row ``request`` matches (projected), the pool the generation samples from, within ``budget``."""
    return _read_matching_pool(feedback_table, request, budget=budget)


def get_feedback_context(feedback_table, filters: dict, limit: int = 50, *,
                         workspace: WorkspaceScope | None) -> list[dict]:
    """Get feedback items based on filters for LLM context.

    Thin wrapper around :func:`query_feedback_by_date` that unpacks a
    filters dict.  Kept for backward compatibility with callers that pass
    a dict (research handler, projects API, persona generator).

    Args:
        feedback_table: DynamoDB Table resource for feedback
        filters: Dict with keys: days, categories, sentiments, sources,
            date_basis ('imported' default | 'review'), category_scope
            (the starter's scope as stored by ``category_access.scope_to_config``)
        limit: Maximum number of items to return

    Returns:
        An even sample (see :func:`query_feedback_by_date`) of the matching feedback
    """
    return query_feedback_by_date(feedback_table, limit=limit, **context_query_args(filters), workspace=workspace)


def context_query_args(filters: dict) -> dict:
    """The :func:`query_feedback_by_date` keyword arguments a stored filters dict means (also a document job's read,
    shared/document_feedback.py)."""
    return {
        'days': filters.get('days', 30),
        'sources': filters.get('sources'),
        'categories': filters.get('categories'),
        'sentiments': filters.get('sentiments'),
        'date_basis': filters.get('date_basis') or DATE_BASIS_IMPORTED,
        'category_scope': category_access.scope_from_config(filters.get(category_access.SCOPE_CONFIG_KEY)),
        'item_filters': _context_item_filters(filters),
    }


def _context_item_filters(filters: dict) -> ItemFilters:
    """``channel`` / ``dims`` / ``tag`` and (8.00.00) the ``subcategories`` pairs from a stored filters dict; a
    malformed ``dims`` is ignored.

    ``dims`` may be the query-string form (``'key:value,...'``) or a mapping.
    Ignored rather than raised: these dicts come from stored jobs and tool calls,
    and a bad filter must narrow nothing rather than fail the job. The pairs were checked when the job was started
    (shared/subcategory_scope.py ``validate_subcategory_pairs``).
    """
    dims = filters.get('dims')
    if isinstance(dims, Mapping):
        dims = ','.join(f'{key}:{value}' for key, value in dims.items())
    params = {'channel': filters.get('channel'), 'tag': filters.get('tag'), 'dims': dims}
    try:
        parsed = parse_item_filters(params)
    except ValueError:
        logger.warning('Ignoring a malformed dims filter')
        parsed = parse_item_filters({**params, 'dims': None})
    pairs = stored_subcategory_pairs(filters.get('subcategories'))
    return replace(parsed, subcategory_pairs=pairs) if pairs else parsed


def format_feedback_for_llm(items: list[dict], labels: PromptLabels | None = None) -> str:
    """Format feedback items for LLM context with rich details.

    Categories and sources are named by their labels (``labels``; humanised ids without
    one), never by their ids; the prompt around the block carries
    ``shared.prompt_labels.LABEL_INSTRUCTION``.

    Args:
        items: List of feedback items from DynamoDB
        labels: The category config and source profiles the names come from

    Returns:
        Formatted string for LLM context
    """
    names = labels or PromptLabels()
    lines = []
    # Per-field clipping is not free of information loss, and this formatter is
    # shared by the persona path, the research step handler, and every helper in
    # projects.py. A cap that fires without saying so is the defect issue #231 is
    # about, so count the clips and report them once per call — the caller then
    # has the same signal for the research path that context_truncated gives the
    # persona path, instead of the loss being visible only by diffing prompts.
    clipped: dict[str, int] = {}

    def clip(field: str, value, max_chars: int = MAX_ENRICHMENT_FIELD_CHARS) -> str:
        if len(_as_text(value)) > max_chars:
            clipped[field] = clipped.get(field, 0) + 1
        return _clip(value, max_chars)

    for i, item in enumerate(items, 1):
        # Build optional fields. These are LLM-generated (see the enrichment
        # prompt in lambda/processor/handler.py), so their length is not bounded
        # by anything upstream — one verbose record could otherwise consume the
        # budget of several. Capped here so FEEDBACK_CHARS_PER_ITEM_MAX is a
        # real bound rather than an average, which is what lets the item limit
        # be derived from the character budget instead of guessed alongside it.
        quote = clip('direct_customer_quote', item.get('direct_customer_quote', ''))
        root_cause = clip('problem_root_cause_hypothesis', item.get('problem_root_cause_hypothesis', ''))
        problem_summary = clip('problem_summary', item.get('problem_summary', ''))
        persona_type = clip('persona_type', item.get('persona_type', ''), MAX_LABEL_CHARS)
        journey_stage = clip('journey_stage', item.get('journey_stage', ''), MAX_LABEL_CHARS)
        # Counted but NOT clipped here: the [:MAX_ORIGINAL_TEXT_CHARS] slice
        # below predates this change. Counting it keeps the report honest about
        # the largest per-record loss without altering what the model receives.
        if len(_as_text(item.get('original_text'))) > MAX_ORIGINAL_TEXT_CHARS:
            clipped['original_text'] = clipped.get('original_text', 0) + 1

        lines.append(f"""
### Review {i}
- Source: {_clip(names.source(item.get('source_platform')), MAX_LABEL_CHARS)}
- Review date: {item['source_created_at'][:10] if item.get('source_created_at') else 'N/A'}
- Imported on: {item['date'][:10] if item.get('date') else 'N/A'}
- Sentiment: {_clip(item.get('sentiment_label', 'unknown'), MAX_LABEL_CHARS)} (score: {float(item.get('sentiment_score', 0)):.2f})
- Category: {_clip(names.category(item.get('category')), MAX_LABEL_CHARS)}
- Rating: {item.get('rating', 'N/A')}/5
- Urgency: {_clip(item.get('urgency', 'low'), MAX_LABEL_CHARS)}
- Customer Type: {persona_type or 'unknown'}
- Journey Stage: {journey_stage or 'unknown'}
- Full Text: "{item.get('original_text', '')[:MAX_ORIGINAL_TEXT_CHARS]}"
{f'- Key Quote: "{quote}"' if quote else ''}
{f'- Problem Summary: {problem_summary}' if problem_summary else ''}
{f'- Root Cause Hypothesis: {root_cause}' if root_cause else ''}
""")
    if clipped:
        # INFO, not WARNING: the per-field caps are a designed bound (they keep
        # FEEDBACK_CHARS_PER_ITEM_MAX a real limit), so clipping is expected on
        # long reviews, not a fault. Through the shared Powertools logger, not
        # this module's stdlib one: the Lambda runtime's root logger sits at
        # WARNING (a stdlib INFO line never reaches CloudWatch) and its default
        # handler drops `extra`. Powertools emits INFO as JSON with the fields;
        # the counts are in the text too, so the line reads on its own.
        counts = ', '.join(f'{field}={n}' for field, n in sorted(clipped.items()))
        powertools_logger.info(
            f"[FEEDBACK] Per-field caps clipped text out of the LLM context ({counts}; {len(items)} items)",
            extra={
                'items': len(items),
                'clipped_fields': clipped,
                'enrichment_cap': MAX_ENRICHMENT_FIELD_CHARS,
                'original_text_cap': MAX_ORIGINAL_TEXT_CHARS,
                'label_cap': MAX_LABEL_CHARS,
            },
        )
    return '\n'.join(lines)
def get_feedback_statistics(items: list[dict], labels: PromptLabels | None = None) -> str:
    """Generate summary statistics from feedback items (categories and sources by their labels).

    Args:
        items: List of feedback items from DynamoDB

    Returns:
        Formatted statistics string for LLM context
    """
    if not items:
        return "No feedback data available."
    names = labels or PromptLabels()

    # Count by sentiment
    sentiments = {}
    categories = {}
    sources = {}
    urgency_counts = {'high': 0, 'medium': 0, 'low': 0}
    ratings = []

    for item in items:
        sent = item.get('sentiment_label', 'unknown')
        sentiments[sent] = sentiments.get(sent, 0) + 1

        cat = names.category(item.get('category'))
        categories[cat] = categories.get(cat, 0) + 1

        src = names.source(item.get('source_platform'))
        sources[src] = sources.get(src, 0) + 1

        urg = item.get('urgency', 'low')
        if urg in urgency_counts:
            urgency_counts[urg] += 1

        if item.get('rating'):
            ratings.append(float(item['rating']))

    avg_rating = sum(ratings) / len(ratings) if ratings else 0

    return f"""## Feedback Statistics (n={len(items)})

**Sentiment Distribution:**
{chr(10).join([f"- {k}: {v} ({v/len(items)*100:.1f}%)" for k, v in sorted(sentiments.items(), key=lambda x: x[1], reverse=True)])}

**Top Categories:**
{chr(10).join([f"- {k}: {v}" for k, v in sorted(categories.items(), key=lambda x: x[1], reverse=True)[:5]])}

**Sources:**
{chr(10).join([f"- {k}: {v}" for k, v in sorted(sources.items(), key=lambda x: x[1], reverse=True)])}

**Urgency Levels:**
- High: {urgency_counts['high']} | Medium: {urgency_counts['medium']} | Low: {urgency_counts['low']}

**Average Rating:** {avg_rating:.1f}/5 (from {len(ratings)} rated reviews)
"""
