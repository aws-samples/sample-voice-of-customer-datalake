"""
Category Reprocess Job Lambda Handler

Re-categorises stored feedback after an admin changes the category
configuration. Started by ``POST /settings/categories/reprocess`` (settings
API) with an async event ``{job_id, cursor?, workspace_id?}`` (the workspace only for a job started in one).

Modes:
  * ``processed`` — re-classify category/subcategory from the stored (translated)
    text with the CURRENT category configuration (one small model call per review).
  * ``raw``       — re-run the processor's full enrichment path on the original
    text (Comprehend language + sentiment, Translate, one full model call).
  * ``dimensions`` — re-infer the AI-sourced dimensions only (one small model
    call); values set by the source, its profile or a person are kept.

Not a job: the hourly re-enrich pass (8.00.00, G177; event ``{mode: 'pending'}``, pending.py) enriches the reviews
the processor stored pending on a Bedrock outage. A job leaves a pending review as it is (counted ``unchanged``).

Invariants:
  * Customer data is never deleted and no new item is ever put: each review is
    UPDATED in place, keeping its id and keys (only ``gsi2pk`` — and in raw
    mode ``gsi3pk`` — follow the new category / urgency).
  * A review whose category was corrected by a person
    (``category_source == 'manual'``) is skipped unless ``include_manual``; the
    update is conditional on that too, so a correction landing mid-run wins.
  * Progress (counters + cursor) is checkpointed on the job every page; the
    worker re-invokes itself before its time budget runs out and stops as soon
    as the job is cancelled.
  * One owner per job: each invocation claims it with a compare-and-set on a
    fresh ``worker_token`` (a hand-over passes its token in the event); a
    duplicate delivery fails the claim or its next checkpoint and exits.
  * Slices (TENETS.md D3, ``shared/reprocess_slices.py``): a job replays the
    reviews of its sources (filtered on ``source_platform``), categories and
    processed- or review-date window; everything else is read past uncounted.
  * Cost ceiling: after ``MAX_REPROCESS_ITEMS`` scanned reviews the job ends as
    'partial' (``stopped_at_ceiling``) with a ``resume_from`` cursor, which
    ``POST /settings/categories/reprocess {resume: <job_id>}`` continues.
  * A model-check refusal (``NoModelAvailable``: no model of the walk passes)
    after the job's first review ends it 'partial' too, in the check's words,
    with a ``resume_from`` cursor resumed the same way; one at its very first
    review ends it 'failed' (start it again).
  * Lineage (D1, D2, D4): before each in-place update, the review AS IT
    WAS is kept (``shared.silver_provenance.keep_silver_version``, reason 'reprocess',
    no update without it,
    actor the admin who started the job), and the update stamps
    ``provenance(...)`` (pipeline version, mode, the model that answered, prompt
    version), ``updated_by`` / ``updated_at`` / ``change_reason``. The job row
    records the configuration it derived with (``shared.reprocess_lineage``).
  * Comparison (8.00.00, G135, ``shared/reprocess_changes.py``): each review rewritten is recorded, after its
    update landed, with the fields it changed before and after (labels only; a text field is named, never copied),
    the first 200 listed and every one counted, in the job's ``CHANGES#{job_id}`` row beside it, written at each
    checkpoint and at the invocation's end (best effort: ``ReprocessChangesNotKept``).
  * Raw mode replays the archived raw item; a review with none readable (CSV /
    JSON uploads and other imports archive whole files, not per-item raw items) is
    replayed from its stored text and counted in ``raw_fallback`` (with its
    source in ``raw_fallback_sources``). A summary-only review never gets
    ``normalized_text`` / ``direct_customer_quote`` back (the processor's rule).
    The raw reader follows a link only under the bronze root of the review's own
    scope (``raw/``, or ``ws/{ws}/raw/`` for a workspace's review: ``_raw_key``).
  * One scope per job (TENETS.md D3, since 7.13.00). A job of the deployment (an
    event that names no workspace) reads and rewrites the deployment's reviews only
    (a workspace's ``WS#`` items are skipped, ``shared/reprocess_slices.py``) with
    the deployment's categories and dimensions, and writes the unprefixed
    ``CATEGORY#`` / ``URGENCY#`` partitions, exactly as before. A workspace's job
    (the event's ``workspace_id``, written by the settings API from the caller's
    resolved membership) reads its row in the workspace's own job partition
    (``WS#{ws}#JOB#category_reprocess``) and fails unless the row names that
    workspace; it reads only its own reviews: Queries of voc-feedback's ``gsi1-by-date``,
    one day partition ``WS#{ws}#DATE#{day}`` at a time through the workspace layer, from
    the day before its ``META`` ``created_at`` to today UTC (clipped to a processed-date
    window), its cursor ``{day, start}`` (``scan_page``, ``shared/reprocess_slices.py``
    ``read_day_page``); only a job checkpointed with a Scan cursor before that, or a
    workspace with no ``created_at``, still Scans its ``WS#{ws}#`` items (shared/ws_repo.py
    ``WorkspaceTable.scan``, which reads the whole table). It re-derives them with that
    workspace's own categories and dimensions (shared/workspace_config.py: a
    workspace that saved none gets the defaults, never the deployment's rows),
    writes every update through ``ws_table`` (``WS#{ws}#CATEGORY#…`` /
    ``WS#{ws}#URGENCY#…``), keeps the old versions under ``ws/{ws}/silver/``, and
    bumps the workspace's own ``data_version`` (after a page only when it rewrote
    a review: many of the walk's days hold none of the slice). Every review's index partitions
    follow its own partition's scope (``category_partition``, ``urgency_partition``). The counters follow
    through the stream: the aggregator applies each rewrite's MODIFY in the
    review's scope, so a workspace's counters move and the deployment's do not
    (7.04.00). A review's PII rule is the one it was stored under (its
    ``pii_policy``, from its workspace's source profile when it was processed): a
    summary-only review stays summary-only on either path. A raw replay runs under
    the stricter of that and its source's policy today, and re-polices the stored
    texts when today's is stricter, never loosening one (8.00.00, G135: pii_replay.py).
  * Every mode also (re)computes the heuristic ``usefulness`` band
    (``shared.usefulness``, no model call) from the stored text, so a reprocess
    backfills reviews stored before the band existed. A review whose category
    and dimensions come out unchanged but whose band is missing or different
    gets a band-only update (counted as ``updated``). docs/data-quality.md.
"""
import json
import os
from collections.abc import Callable
from contextvars import ContextVar
from datetime import UTC, date, datetime
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from jobs.category_reprocess import pii_replay
from shared import reprocess_changes, silver_provenance
from shared import reprocess_jobs as jobs
from shared.aws import (
    get_dynamodb_resource,
    get_s3_client,
    invoke_lambda_async,
    is_conditional_check_failure,
)
from shared.categorization import (
    EnrichmentSteps,
    build_categories_instruction,
    classify_category,
    classify_dimensions,
    comprehend_sentiment,
    detect_language,
    invoke_enrichment_llm,
    load_categories_config,
    resolve_category,
    run_enrichment,
    translate_text,
)
from shared.converse import BedrockThrottlingError
from shared.data_version import bump_data_version
from shared.dimension_config import load_dimensions_config
from shared.enrichment_pending import is_pending
from shared.feedback_category import CATEGORY_SOURCE_MANUAL, CATEGORY_SOURCE_REPROCESS
from shared.feedback_dimensions import category_product, reinfer_dimensions
from shared.feedback_rekey import is_rekey_copy, mirror_quietly
from shared.ingest_tables import ScopedUpdates
from shared.invocation_cost import instrumented_handler
from shared.jobs import has_time_left

# No sys.path shim: the asset bundles this file beside `shared/` (see the
# CategoryReprocess bundling in lib/stacks/category-reprocess-worker.ts), and tests
# import it as `jobs.category_reprocess.handler` from the lambda/ root.
from shared.logging import logger, metrics
from shared.model_pick import NO_MODEL, NoModelAvailable
from shared.raw_versions import raw_root
from shared.reprocess_jobs import WRONG_WORKSPACE_ERROR
from shared.reprocess_lineage import AnswerRecorder, change_stamps, job_actor, job_config
from shared.reprocess_slices import (
    ReprocessSlice,
    first_walk_day,
    is_walk_cursor,
    position_after,
    read_day_page,
    read_page,
    slice_from_job,
    walk_days,
)
from shared.reprocess_slices import admits as slice_admits
from shared.source_profiles import PII_SUMMARY_ONLY
from shared.tables import get_workspaces_table
from shared.timestamps import now_iso, parse_iso
from shared.timestamps import utc_today as today_utc  # the walk's last day; tests patch handler.today_utc
from shared.usage_meter import meter_service_client
from shared.usefulness import USEFULNESS_FIELD, USEFULNESS_UNRATED, item_usefulness, stored_band
from shared.workspace_status import workspace_active
from shared.ws_repo import (
    WORKSPACE_FIELD,
    WorkspaceScope,
    category_pk,
    message_scope,
    partition_scope,
    urgency_pk,
    workspace_created_at,
)

FEEDBACK_TABLE = os.environ.get('FEEDBACK_TABLE', '')
AGGREGATES_TABLE = os.environ.get('AGGREGATES_TABLE', '')
RAW_DATA_BUCKET = os.environ.get('RAW_DATA_BUCKET', '')
PRIMARY_LANGUAGE = os.environ.get('PRIMARY_LANGUAGE', 'en')

# Items per page (a Scan's or a day's Query) — one checkpoint per page, so this bounds how much work a
# crash or a cancel can lose / let through (each item is one model call).
PAGE_SIZE = 25
# Stop and re-invoke when less than this remains of the Lambda's budget
# (15-min timeout → hands over after ~12 minutes).
TIME_RESERVE_MS = 3 * 60 * 1000
# Consecutive hand-overs caused by Bedrock throttling before the job fails.
MAX_THROTTLE_RESTARTS = 3

SILVER_REASON = silver_provenance.REASON_REPROCESS
# The E-C1 enrichment mode each job mode stamps.
ENRICHMENT_MODES: dict[str, silver_provenance.EnrichmentMode] = {
    jobs.MODE_PROCESSED: 'reprocess_processed',
    jobs.MODE_RAW: 'reprocess_raw',
    jobs.MODE_DIMENSIONS: 'reprocess_dimensions',
}
# A summary-only source never stores these (shared/source_profiles.py
# SUMMARY_ONLY_DROPPED_FIELDS); of them, raw-mode enrichment writes only these two.
SUMMARY_ONLY_WITHHELD = ('normalized_text', 'direct_customer_quote')

_comprehend = None
_translate = None
#: (8.00.00, G135) The running job's old/new comparison (shared/reprocess_changes.py): set by ``run_job`` for its
#: invocation, recorded into by ``keep_then_update``, written at each checkpoint and at the invocation's end.
_CHANGES: ContextVar[reprocess_changes.ChangeLog | None] = ContextVar('reprocess_changes', default=None)


def _comprehend_client():
    global _comprehend
    if _comprehend is None:
        _comprehend = meter_service_client(boto3.client('comprehend'))
    return _comprehend


def _translate_client():
    global _translate
    if _translate is None:
        _translate = meter_service_client(boto3.client('translate'))
    return _translate


def _tables() -> tuple[Any, Any]:
    dynamodb = get_dynamodb_resource()
    return dynamodb.Table(FEEDBACK_TABLE), dynamodb.Table(AGGREGATES_TABLE)


def tables() -> tuple[Any, Any]:
    """voc-feedback and voc-aggregates (the re-enrich pass's too, pending.py)."""
    return _tables()


def category_partition(item: dict, category: str) -> str:
    """``item``'s gsi2 partition for ``category``, in the item's own scope: ``WS#{ws}#CATEGORY#…`` for a
    workspace's review (shared/ws_repo.py ``category_pk``), the unprefixed one for the deployment's."""
    scope = partition_scope(item.get('pk'))
    return f'CATEGORY#{category}' if scope is None else category_pk(scope, category)


def urgency_partition(item: dict, urgency: str) -> str:
    """``item``'s gsi3 partition for ``urgency``, in the item's own scope (``WS#{ws}#URGENCY#…`` for a workspace's
    review, shared/ws_repo.py ``urgency_pk``)."""
    scope = partition_scope(item.get('pk'))
    return f'URGENCY#{urgency}' if scope is None else urgency_pk(scope, urgency)


# ============================================
# Slice read
# ============================================

def first_possible_day(scope: WorkspaceScope) -> date | None:
    """The first day partition a workspace's walk reads: the UTC day before its ``META`` ``created_at`` (one day of
    margin for the clocks of the API that created it and of the processor), or None when the row names no readable
    creation time (the job then Scans, as before). A failed read raises (the job fails and can be started again)."""
    return first_walk_day(workspace_created_at(get_workspaces_table(), scope))


def scan_page(
    feedback_table: Any, cursor: dict | None, job_slice: ReprocessSlice, window: tuple[str | None, str | None],
    scope: WorkspaceScope | None = None, first_day: date | None = None,
) -> dict:
    """One page of the job's slice (``shared.reprocess_slices``). The deployment's job: a filtered Scan. A workspace's
    job: its own day partitions of gsi1-by-date from ``first_day`` (``first_possible_day``) to today, through the
    workspace layer; a filtered Scan of ``scope``'s rows (``WorkspaceTable.scan``) only for a job checkpointed with a
    Scan cursor or a workspace with no ``first_day``."""
    if scope is not None and first_day is not None and is_walk_cursor(cursor):
        days = walk_days(job_slice, window, first_day, today_utc())
        return read_day_page(feedback_table, cursor, job_slice, window, PAGE_SIZE, scope, days)
    return read_page(feedback_table, cursor, job_slice, window, PAGE_SIZE, **jobs.scope_option(scope))


# ============================================
# In-place update
# ============================================

def _set_and_remove(attributes: dict, names: dict, values: dict) -> str:
    """``SET ... [REMOVE ...]`` for ``attributes`` (None REMOVEs), filling ``names``/``values``.

    Aliased ``#a<i>`` / ``:v<i>``; the first attribute must be non-None (there is always a SET).
    """
    sets, removes = [], []
    for index, (field, value) in enumerate(attributes.items()):
        names[f'#a{index}'] = field
        if value is None:
            removes.append(f'#a{index}')
        else:
            values[f':v{index}'] = value
            sets.append(f'#a{index} = :v{index}')
    expression = 'SET ' + ', '.join(sets)
    if removes:
        expression += ' REMOVE ' + ', '.join(removes)
    return expression


def build_update(item: dict, attributes: dict, include_manual: bool, now: str) -> dict:
    """``update_item`` kwargs that SET/REMOVE ``attributes`` on ``item`` in place.

    None-valued attributes are REMOVEd (the processor never stores nulls). The
    condition requires the item to exist (never creates one), its category to be
    unchanged since it was read, and — unless ``include_manual`` — that nobody
    corrected it by hand in the meantime.
    """
    stamped = {
        **attributes,
        'category_source': CATEGORY_SOURCE_REPROCESS,
        'category_reprocessed_at': now,
    }
    names: dict = {'#pk': 'pk', '#cat_now': 'category'}
    values: dict = {}
    expression = _set_and_remove(stamped, names, values)

    conditions = _unchanged_guard(item, 'category', ('#cat_now', ':cat_before'), values)
    if not include_manual:
        names['#source'] = 'category_source'
        conditions.append('(attribute_not_exists(#source) OR #source <> :manual)')
        values[':manual'] = CATEGORY_SOURCE_MANUAL
    return _update_kwargs(item, expression, conditions, names, values)


def _unchanged_guard(item: dict, field: str, aliases: tuple[str, str], values: dict) -> list[str]:
    """The item exists and ``field`` is what was read (absent stays absent); fills ``values``."""
    name_alias, value_alias = aliases
    if field not in item:
        return ['attribute_exists(#pk)', f'attribute_not_exists({name_alias})']
    values[value_alias] = item[field]
    return ['attribute_exists(#pk)', f'{name_alias} = {value_alias}']


def _update_kwargs(item: dict, expression: str, conditions: list[str], names: dict, values: dict) -> dict:
    return {
        'Key': {'pk': item['pk'], 'sk': item['sk']},
        'UpdateExpression': expression,
        'ConditionExpression': ' AND '.join(conditions),
        'ExpressionAttributeNames': names,
        'ExpressionAttributeValues': values,
    }


# ============================================
# Per-item work
# ============================================

def _prompt_record(item: dict) -> dict:
    return {
        'text': item.get('original_text', ''),
        'source_platform': item.get('source_platform', 'unknown'),
        'source_channel': item.get('source_channel', 'unknown'),
        'rating': item.get('rating'),
    }


def _raw_key(item: dict) -> str | None:
    """The key of ``item``'s archived raw object in the raw bucket, under the bronze root of the item's own scope
    (``raw/`` for a deployment item, ``ws/{ws}/raw/`` for a workspace's: TENETS.md D3, a workspace's bronze can be
    replayed too); None for any other link."""
    uri = item.get('s3_raw_uri')
    if not RAW_DATA_BUCKET or not isinstance(uri, str) or not uri.startswith('s3://'):
        return None
    try:
        root = raw_root(partition_scope(item.get('pk')))
    except ValueError:
        return None  # a WS# key that names no workspace: its bronze is no scope's to read
    # No '/' leaves an empty key, which the prefix check below already rejects.
    bucket, _, key = uri.removeprefix('s3://').partition('/')
    return key if bucket == RAW_DATA_BUCKET and key.startswith(root) else None


def _raw_record_from_s3(item: dict) -> dict | None:
    """The per-item raw payload the ingestors archive (``raw_item``), when linked."""
    key = _raw_key(item)
    if key is None:
        return None
    bucket = RAW_DATA_BUCKET
    try:
        body = get_s3_client().get_object(Bucket=bucket, Key=key)['Body'].read()
        payload = json.loads(body)
    except (ClientError, BotoCoreError, ValueError) as e:
        logger.warning(f"Raw object unreadable, using stored original text: {type(e).__name__}")
        return None
    raw_item = payload.get('raw_item') if isinstance(payload, dict) else None
    if not isinstance(raw_item, dict) or not isinstance(raw_item.get('text'), str) or not raw_item['text']:
        return None
    return {
        **_prompt_record(item),
        'text': raw_item['text'],
        'rating': raw_item.get('rating', item.get('rating')),
    }


def raw_record_for(item: dict) -> dict:
    """The input the processor saw: the archived raw item when the review links
    one, else the stored ``original_text`` (kept verbatim at ingestion)."""
    return raw_input_for(item)[0]


def raw_input_for(item: dict) -> tuple[dict, bool]:
    """``raw_record_for`` and whether it is the ARCHIVED raw item (False = the stored-text fallback)."""
    archived = _raw_record_from_s3(item)
    return (archived, True) if archived is not None else (_prompt_record(item), False)


def note_raw_fallback(counters: dict, item: dict) -> None:
    """Count a raw-mode review replayed from its stored text, and remember its source (R1)."""
    counters['raw_fallback'] = counters.get('raw_fallback', 0) + 1
    sources = counters.setdefault('raw_fallback_sources', set())
    if isinstance(sources, set) and len(sources) < jobs.MAX_FALLBACK_SOURCES:
        sources.add(str(item.get('source_platform', 'unknown')))


def processed_attributes(
    item: dict, categories_config: list[dict], recorder: AnswerRecorder | None = None,
) -> dict | None:
    """New category/subcategory from the stored (translated) text; None if unusable.

    ``recorder`` (a ``converse_fn``) remembers the model that answered, for ``llm_metadata``.
    """
    text = item.get('normalized_text') or item.get('original_text') or ''
    if not isinstance(text, str) or not text.strip():
        return None
    resolved = classify_category(_prompt_record(item), text, categories_config, converse_fn=recorder)
    if resolved is None:
        return None
    category, subcategory = resolved
    return {'category': category, 'subcategory': subcategory, 'gsi2pk': category_partition(item, category)}


def enrichment_steps(llm: Callable[[dict], dict]) -> EnrichmentSteps:
    """The processor's enrichment stages on this worker's Comprehend and Translate clients, ``llm`` the model call
    (raw mode's, and the re-enrich pass's: pending.py)."""
    return EnrichmentSteps(
        detect_language=lambda text: detect_language(_comprehend_client(), text),
        translate_text=lambda text, src, dst: translate_text(_translate_client(), text, src, dst),
        sentiment=lambda text, lang: comprehend_sentiment(_comprehend_client(), text, lang),
        llm=llm,
    )


def raw_attributes(item: dict, categories_config: list[dict], raw_record: dict | None = None) -> dict | None:
    """Full re-enrichment through the processor's path; None if the model failed.

    ``raw_record`` is the input (default: ``raw_record_for(item)``). A summary-only
    review gets no ``normalized_text`` / ``direct_customer_quote`` (they are
    REMOVEd, as the processor never stores them for such a source: audit S8).
    """
    if raw_record is None:
        raw_record = raw_record_for(item)
    if not raw_record.get('text'):
        return None
    instruction = build_categories_instruction(categories_config)
    steps = enrichment_steps(lambda record: invoke_enrichment_llm(record, instruction))
    enrichment = run_enrichment(raw_record, steps, PRIMARY_LANGUAGE, categories_config)
    # An unconfigured model category fails the review (run_enrichment would have
    # filed it under 'other'): a reprocess never overwrites a category with a guess.
    if enrichment.llm_failed or not enrichment.category_valid:
        return None
    attributes = dict(enrichment.attributes)
    resolved = resolve_category(categories_config, attributes['category'], attributes['subcategory'])
    if resolved is None:
        return None
    attributes['category'], attributes['subcategory'] = resolved
    attributes['gsi2pk'] = category_partition(item, attributes['category'])
    attributes['gsi3pk'] = urgency_partition(item, attributes['urgency'])
    attributes['llm_metadata'] = enrichment.llm_result.get('metadata', {})
    if item.get('pii_policy') == PII_SUMMARY_ONLY:
        attributes.update(dict.fromkeys(SUMMARY_ONLY_WITHHELD))
    return attributes


def _record(counters: dict, outcome: str) -> None:
    """Every examined review lands in ``scanned`` plus exactly one outcome."""
    counters['scanned'] += 1
    counters[outcome] += 1


def _stored_map(item: dict, field: str) -> dict:
    value = item.get(field)
    return dict(value) if isinstance(value, dict) else {}


def build_dimensions_update(
    item: dict, dimensions: dict, sources: dict, now: str, band: str | None = None,
    stamps: dict | None = None,
) -> dict:
    """``update_item`` kwargs replacing ``dimensions`` / ``dimension_sources`` in place.

    Conditional on the item existing with exactly the dimensions that were read,
    so a manual edit (``PUT /feedback/{id}/dimensions``) landing mid-run wins.
    Empty maps are REMOVEd (the processor never stores empty ones). ``band``, when
    given, is SET as the review's ``usefulness`` too (it reads ``feedback_type``).
    """
    names = {'#pk': 'pk', '#dims': 'dimensions'}
    values: dict = {}
    attributes = {
        'dimensions_reprocessed_at': now,
        'dimensions': dimensions or None,
        'dimension_sources': sources or None,
    }
    if band is not None:
        attributes[USEFULNESS_FIELD] = band
    attributes.update(stamps or {})
    expression = _set_and_remove(attributes, names, values)
    conditions = _unchanged_guard(item, 'dimensions', ('#dims', ':dims_before'), values)
    return _update_kwargs(item, expression, conditions, names, values)


def build_usefulness_update(item: dict, band: str, stamps: dict | None = None) -> dict:
    """``update_item`` kwargs SETting only the review's ``usefulness`` band.

    Conditional on the item existing with the band (or no band) that was read, so
    a concurrent refresh of the review wins (the worker's conditional-failure path
    records it as ``skipped_manual``, like any change made under it).
    """
    names = {'#pk': 'pk', '#use_now': USEFULNESS_FIELD}
    values: dict = {}
    expression = _set_and_remove({USEFULNESS_FIELD: band, **(stamps or {})}, names, values)
    conditions = _unchanged_guard(item, USEFULNESS_FIELD, ('#use_now', ':use_before'), values)
    return _update_kwargs(item, expression, conditions, names, values)


def reprocess_band(item: dict, reprocessed: dict) -> str:
    """The band a reprocess stores for ``item``, rated from ``reprocessed`` (the item as it will be).

    A ``summary_only`` review keeps the band ingestion gave it from the full text: the stored text
    is only the summary, so re-rating it would move the band (and its counters) on every reprocess.
    """
    kept = stored_band(item)
    if item.get('pii_policy') == PII_SUMMARY_ONLY and kept != USEFULNESS_UNRATED:
        return kept
    return item_usefulness(reprocessed)


def keep_then_update(feedback_table: Any, item: dict, update: dict, changed: dict, actor: dict,
                     redaction: silver_provenance.SilverRedaction | None = None) -> None:
    """Keep the review AS IT WAS, then update it in place (E-C1; 8.00.00: the version first).

    A version that cannot be kept raises ``SilverVersionNotKept`` before any write: the review is counted ``failed``
    and left as it was. A review a manual edit won meanwhile (or one gone) refuses the update after its version was
    kept: a copy of the review as it was read. ``redaction`` (a replay under a stricter PII policy, pii_replay.py):
    the stricter texts the version holds instead of the review's.
    """
    changed_fields = sorted(field for field, value in changed.items() if item.get(field) != value)
    scope = partition_scope(item.get('pk'))
    if scope is None:
        silver_provenance.keep_silver_version(item, actor=actor, reason=SILVER_REASON, changed_fields=changed_fields,
                                              redaction=redaction)
    else:
        # A workspace's review: its version under ws/{ws}/silver/ (the job admitted only its own workspace's items).
        silver_provenance.keep_silver_version(item, actor=actor, reason=SILVER_REASON, changed_fields=changed_fields,
                                              scope=scope, redaction=redaction)
    feedback_table.update_item(**update)
    # A re-key copy's change reaches its original too until the scope's re-key is done (shared/feedback_rekey.py; the
    # read pages skip a moved original, so the copy alone is reprocessed). Its version is already kept: it stands.
    if is_rekey_copy(item):
        raw_feedback, aggregates = _tables()
        mirror_quietly(raw_feedback, scope, {'pk': item['pk'], 'sk': item['sk']}, aggregates=aggregates, read=item)
    log = _CHANGES.get()
    if log is not None:
        # (8.00.00, G135) the job's old/new comparison: recorded once the update landed (shared/reprocess_changes.py).
        log.add(item, changed)


def enrichment_stamps(mode: str, actor: dict, now: str, llm_metadata: dict | None) -> dict:
    """The provenance and change stamps of a re-derived review."""
    return {
        **silver_provenance.provenance(ENRICHMENT_MODES[mode], llm_metadata=llm_metadata, at=now),
        **change_stamps(actor, now),
    }


def rate_usefulness(feedback_table: Any, item: dict, band: str, actor: dict | None = None) -> str:
    """Store ``band`` when the review's stored band differs; ``updated`` / ``unchanged``.

    A band-only write re-derives nothing with a model, so it carries the change
    stamps but no new provenance.
    """
    if item.get(USEFULNESS_FIELD) == band:
        return 'unchanged'
    actor = actor or job_actor({})
    update = build_usefulness_update(item, band, change_stamps(actor, now_iso()))
    keep_then_update(feedback_table, item, update, {USEFULNESS_FIELD: band}, actor)
    return 'updated'


def reprocess_dimensions(
    feedback_table: Any, item: dict, dimensions_config: list[dict], categories_config: list[dict],
    actor: dict | None = None,
) -> str:
    """Re-infer one review's AI dimensions (and its usefulness band); the outcome counter to record.

    Locked values (source / profile / manual) are kept (``shared.feedback_dimensions``).
    """
    text = item.get('normalized_text') or item.get('original_text') or ''
    if not isinstance(text, str) or not text.strip():
        return 'failed'
    actor = actor or job_actor({})
    recorder = AnswerRecorder()
    answer = classify_dimensions(_prompt_record(item), text, dimensions_config, converse_fn=recorder)
    dimensions, sources = reinfer_dimensions(
        dimensions_config, item,
        product=category_product(categories_config, item.get('category')), ai=answer,
    )
    band = reprocess_band(item, {**item, 'dimensions': dimensions})
    if dimensions == _stored_map(item, 'dimensions') and sources == _stored_map(item, 'dimension_sources'):
        return rate_usefulness(feedback_table, item, band, actor)
    now = now_iso()
    stamps = enrichment_stamps(jobs.MODE_DIMENSIONS, actor, now, recorder.metadata())
    update = build_dimensions_update(item, dimensions, sources, now, band, stamps)
    changed = {'dimensions': dimensions or None, 'dimension_sources': sources or None, USEFULNESS_FIELD: band}
    keep_then_update(feedback_table, item, update, changed, actor)
    return 'updated'


def reprocess_item(
    feedback_table: Any, item: dict, job: dict, categories_config: list[dict], counters: dict,
    dimensions_config: list[dict] | None = None,
) -> None:
    """Reprocess one review and record its outcome.

    ``BedrockThrottlingError`` propagates with nothing recorded (the caller
    hands over and the review is retried by the next invocation), and so does
    ``NoModelAvailable`` (the model check refused the call: the caller ends the
    job 'partial' where it stopped, or 'failed' at its first review).
    """
    if is_pending(item):
        # (8.00.00, G177) Stored on an enrichment outage, it was never enriched: its enrichment is the re-enrich pass's
        # (pending.py), which fills every field a reprocess would re-derive. Left as it is, counted unchanged.
        _record(counters, 'unchanged')
        return
    include_manual = job.get('include_manual') is True
    mode = job.get('mode')
    actor = job_actor(job)
    # A manual CATEGORY correction only matters to the modes that move the category.
    if mode != jobs.MODE_DIMENSIONS and item.get('category_source') == CATEGORY_SOURCE_MANUAL \
            and not include_manual:
        _record(counters, 'skipped_manual')
        return
    try:
        if mode == jobs.MODE_DIMENSIONS:
            _record(counters, reprocess_dimensions(
                feedback_table, item, dimensions_config or [], categories_config, actor))
            return
        _record(counters, _recategorise(feedback_table, item, job, categories_config, counters))
    except (BedrockThrottlingError, NoModelAvailable):
        raise  # (a throttle hands over; a refusal by the model check stops the job, every review after it alike)
    except Exception as e:
        if is_conditional_check_failure(e):
            # Changed under us — in practice a manual correction, which wins.
            _record(counters, 'skipped_manual')
            return
        logger.warning(
            "Reprocess failed for one review",
            extra={'feedback_id': item.get('feedback_id'), 'error_type': type(e).__name__},
        )
        _record(counters, 'failed')


def _recategorise(feedback_table: Any, item: dict, job: dict, categories_config: list[dict], counters: dict) -> str:
    """The processed / raw modes for one review; the outcome counter to record."""
    mode = str(job.get('mode'))
    actor = job_actor(job)
    if mode == jobs.MODE_RAW:
        return _replay_raw(feedback_table, item, job, categories_config, counters)
    recorder = AnswerRecorder()
    attributes = processed_attributes(item, categories_config, recorder)
    llm_metadata = recorder.metadata()
    if attributes and attributes['category'] == item.get('category') \
            and attributes['subcategory'] == item.get('subcategory'):
        # The category stays; the band may still be missing (a pre-band review).
        return rate_usefulness(feedback_table, item, reprocess_band(item, item), actor)
    if attributes is None:
        return 'failed'
    attributes = {**attributes, USEFULNESS_FIELD: reprocess_band(item, {**item, **attributes})}
    now = now_iso()
    stamped = {**attributes, **enrichment_stamps(mode, actor, now, llm_metadata)}
    update = build_update(item, stamped, job.get('include_manual') is True, now)
    keep_then_update(feedback_table, item, update, attributes, actor)
    return 'updated'


def _replay_raw(feedback_table: Any, item: dict, job: dict, categories_config: list[dict], counters: dict) -> str:
    """Raw mode for one review, under the stricter of its stored PII policy and its source's today (8.00.00, G135:
    pii_replay.py); the outcome counter to record."""
    actor = job_actor(job)
    replay = pii_replay.replay_policy(item)
    raw_record, archived = raw_input_for(item)
    attributes = raw_attributes(item, categories_config,
                                pii_replay.policed_input(raw_record, item, replay, archived=archived))
    # Counted once the model call returned: a throttle raises before, and the review is read again
    # (and would be counted again) when the job continues.
    if not archived:
        note_raw_fallback(counters, item)
    if attributes is None:
        return 'failed'
    llm_metadata = attributes.pop('llm_metadata', None)
    tightened = pii_replay.tightened_fields(item, replay.policy, attributes) if replay.tightened else {}
    attributes = {**attributes, **tightened}
    attributes = {**attributes, USEFULNESS_FIELD: reprocess_band(item, {**item, **attributes})}
    now = now_iso()
    stamps = enrichment_stamps(jobs.MODE_RAW, actor, now, llm_metadata)
    update = build_update(item, {**attributes, **stamps}, job.get('include_manual') is True, now)
    redaction = (pii_replay.silver_redaction(item, tightened, change_stamps(actor, now), PRIMARY_LANGUAGE)
                 if tightened else None)
    keep_then_update(feedback_table, item, update, attributes, actor, redaction)
    if tightened:
        pii_replay.count_tightened()
    return 'updated'


# ============================================
# Job loop
# ============================================

def _hand_over(
    context: Any, job_id: str, cursor: dict | None, throttle_restarts: int, worker_token: str,
    scope: WorkspaceScope | None = None,
) -> None:
    event: dict = {'job_id': job_id, 'throttle_restarts': throttle_restarts, 'worker_token': worker_token}
    if cursor:
        event['cursor'] = cursor
    if scope is not None:
        # The next invocation reads the row in the same workspace's partition (the event this one was started with).
        event[WORKSPACE_FIELD] = scope.ws
    invoke_lambda_async(context.function_name, event)


def run_job(event: dict, context: Any) -> dict:
    job_id = event.get('job_id')
    if not isinstance(job_id, str) or not jobs.is_job_id(job_id):
        logger.error("Reprocess event without a valid job_id")
        return {'status': 'ignored'}
    # The workspace the event names (the settings API's, from the caller's resolved membership); none: the
    # deployment's job. A `workspace_id` that is not a workspace id is refused, never run deployment-wide.
    refused, scope = message_scope(event)
    if refused:
        logger.error("Reprocess event names no workspace it can run in", extra={'job_id': job_id})
        return {'status': 'ignored'}
    feedback_table, aggregates_table = _tables()

    previous_token = event.get('worker_token')
    token = jobs.new_worker_token()
    job = jobs.claim_job(
        aggregates_table, job_id, token,
        previous_token=previous_token if isinstance(previous_token, str) else None, **jobs.scope_option(scope),
    )
    if job is None:
        logger.info("Reprocess job is not active or owned by another delivery; nothing to do",
                    extra={'job_id': job_id})
        return {'status': 'not_active'}

    counters = _job_counters(job)
    if not jobs.names_its_scope(job, scope):
        # Defence in depth: the row was read in the event's partition, so it must name that workspace (or, for the
        # deployment's partition, none). Nothing is read or rewritten.
        logger.error("Reprocess job row names another scope", extra={'job_id': job_id})
        jobs.finish_job(aggregates_table, job_id, jobs.STATUS_FAILED, counters=counters,
                        error=WRONG_WORKSPACE_ERROR, worker_token=token, **jobs.scope_option(scope))
        return {'status': jobs.STATUS_FAILED}
    cursor = event.get('cursor') or job.get('cursor') or None
    throttle_restarts = int(event.get('throttle_restarts', 0))
    if scope is not None and not workspace_active(scope):
        # Before any read or write (and no data_version bump): the workspace is being deleted, or gone.
        return _stop_for_workspace(aggregates_table, job_id, counters, token, scope)
    stopped_for_workspace = False
    changes = _CHANGES.set(_load_changes(aggregates_table, job_id, scope))
    try:
        return _reprocess_pages(
            feedback_table, aggregates_table, context, job_id, job, counters, cursor, throttle_restarts, token,
            **jobs.scope_option(scope),
        )
    except _WorkspaceNotActive:
        stopped_for_workspace = True
        return _stop_for_workspace(aggregates_table, job_id, counters, token, scope)
    except Exception as e:
        # Error type only, like the per-review log: an exception message or traceback
        # can quote review text (a Bedrock/Comprehend refusal echoes its input).
        logger.error("Category reprocess job failed", extra={'job_id': job_id, 'error_type': type(e).__name__})
        jobs.finish_job(aggregates_table, job_id, jobs.STATUS_FAILED, counters=counters,
                        error=f'Reprocess failed ({type(e).__name__})', worker_token=token, **jobs.scope_option(scope))
        return {'status': jobs.STATUS_FAILED}
    finally:
        flush_changes(aggregates_table)
        _CHANGES.reset(changes)
        # Completion, hand-over, cancel or failure: whatever this invocation rewrote is
        # visible to cached reads from now on (docs/caching.md): the workspace's own counter for its job. Not for a
        # workspace that is not active: its delete sweeps that counter, and a bump would write it again.
        if not stopped_for_workspace:
            bump_data_version(aggregates_table, **jobs.scope_option(scope))


class _WorkspaceNotActive(Exception):
    """A workspace's job found its workspace not active between two pages (``workspace_active``)."""


def _load_changes(aggregates_table: Any, job_id: str,
                  scope: WorkspaceScope | None) -> reprocess_changes.ChangeLog | None:
    """The job's comparison as stored (a hand-over goes on from it); None, logged, when it cannot be read: the job
    still runs, recording nothing this invocation rather than overwriting what an earlier one kept."""
    try:
        return reprocess_changes.load(aggregates_table, job_id, scope)
    except (ClientError, BotoCoreError) as error:
        logger.warning('The reprocess comparison could not be read', extra={
            'job_id': job_id, 'error_type': type(error).__name__})
        metrics.add_metric(name='ReprocessChangesNotKept', unit='Count', value=1)
        return None


def flush_changes(aggregates_table: Any) -> None:
    """Write the job's comparison when it recorded anything since the last write. Best effort: a failed write is
    logged and counted (``ReprocessChangesNotKept``), never the job's failure (its reviews were rewritten, and each
    kept its Silver version, whatever the comparison holds)."""
    log = _CHANGES.get()
    if log is None:
        return
    try:
        log.flush(aggregates_table)
    except (ClientError, BotoCoreError) as error:
        logger.warning('The reprocess comparison was not written', extra={
            'job_id': log.job_id, 'error_type': type(error).__name__})
        metrics.add_metric(name='ReprocessChangesNotKept', unit='Count', value=1)


#: What a workspace job's row says when it stops because its workspace is being deleted (or is gone).
WORKSPACE_NOT_ACTIVE_ERROR = 'The workspace is being deleted: the reprocess stopped'


def _require_active(scope: WorkspaceScope | None) -> None:
    """``_WorkspaceNotActive`` when a workspace's job finds its workspace not active (the deployment's: never)."""
    if scope is not None and not workspace_active(scope):
        raise _WorkspaceNotActive


def _stop_for_workspace(aggregates_table: Any, job_id: str, counters: dict, token: str,
                        scope: WorkspaceScope | None) -> dict:
    """End a workspace's job ``cancelled`` because its workspace is not active (a hard delete's fence: the job
    must not write while the delete runs, 7.28.00)."""
    logger.info('Reprocess job stopped: its workspace is not active', extra={'job_id': job_id})
    jobs.finish_job(aggregates_table, job_id, jobs.STATUS_CANCELLED, counters=counters,
                    error=WORKSPACE_NOT_ACTIVE_ERROR, worker_token=token, **jobs.scope_option(scope))
    return {'status': jobs.STATUS_CANCELLED, 'reason': 'workspace_not_active'}


def _job_counters(job: dict) -> dict:
    """The job's progress so far: every counter, plus the raw-fallback sources as a set."""
    counters: dict = {name: int(job.get(name, 0)) for name in jobs.ALL_COUNTERS}
    stored = job.get('raw_fallback_sources')
    counters['raw_fallback_sources'] = {s for s in stored if isinstance(s, str)} if isinstance(stored, list) else set()
    return counters


def _reprocess_pages(
    feedback_table: Any, aggregates_table: Any, context: Any, job_id: str, job: dict, counters: dict,
    cursor: dict | None, throttle_restarts: int, token: str, scope: WorkspaceScope | None = None,
) -> dict:
    """Walk the slice from ``cursor`` (``scan_page``) until the job finishes, hands over or is cancelled.

    ``scope``: a workspace's job, which reads that workspace's categories and dimensions (the defaults where it
    saved none, never the deployment's rows), its rows only, and writes through the workspace layer.
    """
    categories_config = load_categories_config(aggregates_table, **jobs.scope_option(scope))
    dimensions_config = (load_dimensions_config(aggregates_table, **jobs.scope_option(scope))
                         if job.get('mode') == jobs.MODE_DIMENSIONS else [])
    if jobs.record_config(aggregates_table, job, job_config(aggregates_table, categories_config, scope), token,
                          **jobs.scope_option(scope)) is None:
        logger.info("Reprocess job cancelled or claimed by another delivery", extra={'job_id': job_id})
        return {'status': jobs.STATUS_CANCELLED}
    # A workspace's rewrites go through the workspace layer (each key and index partition checked in its scope).
    writes = feedback_table if scope is None else ScopedUpdates(scope, feedback_table)
    # A days window counts back from when the JOB started, not from this invocation: a hand-over hours
    # later reads the same days as the first invocation did.
    job_slice = slice_from_job(job)
    window = job_slice.window(parse_iso(job.get('created_at')) or datetime.now(UTC))
    walk = _walk_option(scope, job_id)
    while True:
        # A workspace's job asks before each page whether its workspace is still active (a hard delete's fence:
        # the delete waits out this cache and one invocation, so the job's last write lands before it sweeps).
        _require_active(scope)
        updated_before = counters['updated']
        page = scan_page(feedback_table, cursor, job_slice, window, **jobs.scope_option(scope), **walk)
        for item in page.get('Items', []):
            if not slice_admits(item, job_slice, window, **jobs.scope_option(scope)):
                cursor = position_after(page, item)
                continue
            if counters['scanned'] >= jobs.MAX_REPROCESS_ITEMS:
                return _finish_at_ceiling(aggregates_table, job_id, counters, token, cursor, **jobs.scope_option(scope))
            if not has_time_left(context, TIME_RESERVE_MS):
                return _checkpoint_and_hand_over(aggregates_table, context, job_id, counters, cursor, 0, token,
                                                 **jobs.scope_option(scope))
            try:
                reprocess_item(writes, item, job, categories_config, counters, dimensions_config)
            except (NoModelAvailable, BedrockThrottlingError) as error:
                return _stopped_by(error, aggregates_table, context, job_id, counters, cursor, throttle_restarts, token,
                                   scope)
            cursor = position_after(page, item)
            throttle_restarts = 0
        cursor = page.get('LastEvaluatedKey') or None
        if cursor is None:
            jobs.finish_job(aggregates_table, job_id, jobs.STATUS_COMPLETED, counters=counters,
                            worker_token=token, **jobs.scope_option(scope))
            metrics.add_metric(name="CategoryReprocessCompleted", unit="Count", value=1)
            return {'status': jobs.STATUS_COMPLETED, **_result_counters(counters)}
        if scope is not None and not has_time_left(context, TIME_RESERVE_MS):
            # A workspace's job may read many pages without a review of its slice in a row (days with none, rows the
            # filter leaves out; a Scan's other scopes' rows), where the per-review check above never runs: it hands
            # over between pages too, from the page's cursor (run_job's bump follows).
            return _checkpoint_and_hand_over(aggregates_table, context, job_id, counters, cursor, throttle_restarts,
                                             token, **jobs.scope_option(scope))
        flush_changes(aggregates_table)
        if jobs.checkpoint(aggregates_table, job_id, counters, cursor, token, **jobs.scope_option(scope)) is None:
            logger.info("Reprocess job cancelled or claimed by another delivery", extra={'job_id': job_id})
            return {'status': jobs.STATUS_CANCELLED}
        _publish_page(aggregates_table, scope, rewrote=counters['updated'] > updated_before)


def _walk_option(scope: WorkspaceScope | None, job_id: str) -> dict[str, date | None]:
    """``scan_page``'s ``first_day=`` for a workspace's job (its walk starts there; read once an invocation); nothing
    for the deployment's, whose call stays as it was."""
    if scope is None:
        return {}
    first_day = first_possible_day(scope)
    if first_day is None:
        logger.warning("Reprocess job's workspace names no creation time: scanning", extra={'job_id': job_id})
    return {'first_day': first_day}


def _publish_page(aggregates_table: Any, scope: WorkspaceScope | None, *, rewrote: bool) -> None:
    """Each page checkpoint publishes that page's rewrites to the cached reads. A workspace's job reads a page for
    every day it walks, many of them rewriting nothing: it bumps only after a page that rewrote a review, so its read
    cache is not emptied for nothing (the deployment's bumps every page, as before)."""
    if scope is None or rewrote:
        bump_data_version(aggregates_table, **jobs.scope_option(scope))


def _result_counters(counters: dict) -> dict:
    """The counters as the invocation's result (the source set as a sorted list)."""
    return {**counters, 'raw_fallback_sources': sorted(counters.get('raw_fallback_sources') or ())}


def _finish_at_ceiling(aggregates_table: Any, job_id: str, counters: dict, token: str, cursor: dict | None,
                       scope: WorkspaceScope | None = None) -> dict:
    """End the job 'partial' at the ceiling; ``cursor`` (the last review done) is where a resume starts."""
    logger.warning("Reprocess job reached its item ceiling", extra={'job_id': job_id})
    jobs.finish_job(aggregates_table, job_id, jobs.STATUS_PARTIAL, counters=counters,
                    worker_token=token, stopped_at_ceiling=True, resume_from=cursor, **jobs.scope_option(scope))
    metrics.add_metric(name="CategoryReprocessStoppedAtCeiling", unit="Count", value=1)
    return {'status': jobs.STATUS_PARTIAL, 'stopped_at_ceiling': True, **_result_counters(counters)}


def _stopped_by(
    error: NoModelAvailable | BedrockThrottlingError, aggregates_table: Any, context: Any, job_id: str, counters: dict,
    cursor: dict | None, throttle_restarts: int, token: str, scope: WorkspaceScope | None,
) -> dict:
    """The job's end, or its hand-over, when a review's model call was refused or throttled (``cursor``: the last
    review done)."""
    if isinstance(error, NoModelAvailable):
        # (the model check passes no model of enrichment's walk: every later review is refused alike, so the job stops
        # here with the check's words, 'partial' at the last review done, as the ceiling ends it: Check again, then
        # resume it, and it starts after the reviews already rewritten. Refused before any review was done, it has no
        # place to resume from, so it ends 'failed': a new job reads the whole slice.)
        status = jobs.STATUS_PARTIAL if cursor else jobs.STATUS_FAILED
        jobs.finish_job(aggregates_table, job_id, status, counters=counters, error=NO_MODEL,
                        worker_token=token, resume_from=cursor, **jobs.scope_option(scope))
        return {'status': status, **_result_counters(counters)}
    if throttle_restarts >= MAX_THROTTLE_RESTARTS:
        jobs.finish_job(aggregates_table, job_id, jobs.STATUS_FAILED, counters=counters,
                        error='Bedrock kept throttling; try again later', worker_token=token,
                        **jobs.scope_option(scope))
        return {'status': jobs.STATUS_FAILED}
    return _checkpoint_and_hand_over(
        aggregates_table, context, job_id, counters, cursor, throttle_restarts + 1, token,
        **jobs.scope_option(scope),
    )


def _checkpoint_and_hand_over(
    aggregates_table: Any, context: Any, job_id: str, counters: dict, cursor: dict | None,
    throttle_restarts: int, token: str, scope: WorkspaceScope | None = None,
) -> dict:
    # (8.00.00 review) the comparison written before the next invocation can read it (``_load_changes``): written
    # after the hand-over, by run_job's ``finally``, the next one's later flushes could overwrite it
    flush_changes(aggregates_table)
    if jobs.checkpoint(aggregates_table, job_id, counters, cursor, token, **jobs.scope_option(scope)) is None:
        return {'status': jobs.STATUS_CANCELLED}
    _hand_over(context, job_id, cursor, throttle_restarts, token, **jobs.scope_option(scope))
    return {'status': 'continued', **_result_counters(counters)}


#: (8.00.00, G177) The schedule's event, and the pass's hand-overs: the re-enrich pass (pending.py), not a job.
PENDING_MODE = 'pending'


@instrumented_handler
def lambda_handler(event: dict, context: Any) -> dict:
    if event.get('mode') == PENDING_MODE:
        # Imported here: the pass reads this module's helpers (the raw input, the enrichment steps, the index keys).
        from jobs.category_reprocess.pending import run_pass
        return run_pass(event, context)
    return run_job(event, context)
