"""
VoC Feedback Processor Lambda
Processes raw feedback from SQS, enriches with LLM insights, writes to DynamoDB.

Uses Powertools Idempotency to prevent duplicate processing on SQS retries.
Validates incoming messages using Pydantic schemas before processing.

Two paths (docs/multi-workspace.md, phase 2), chosen per message by ``workspace_id`` (shared/ws_repo.py
``message_scope``):

* A message that names a workspace is stored in it: the item ``WS#{ws}#SOURCE#{source}`` / ``FEEDBACK#{id}`` with
  every index partition prefixed (shared/feedback_partitions.py), written, checked for a duplicate and refreshed in
  place through the workspace layer (``ws_table``); its log rows ``WS#{ws}#LOGS#…``; its idempotency key
  ``WS#{ws}#…``, so one source item in two workspaces is two items; its Silver versions and inline raw copy under
  ``ws/{ws}/``. Its settings are the workspace's own (since 7.08.00; shared/workspace_config.py): the categories
  that classify it, the dimensions, and the source profile whose PII policy, raw-copy policy, defaults and tags
  apply (a workspace that saved none of a kind gets the built-in defaults, never the deployment's rows). A message
  stamped with a Radar brand (``radar_brand_key``) goes to the workspace's own Radar when the key is one of its own
  effective brands (shared/radar_store.py, under ``WS#{ws}#RADAR…``, reached by retention and erasure since R2), never
  to the deployment's voc-radar, and a key it does not hold (another workspace's, the deployment's or none) fails the
  record as an unknown brand (its retries, then the queue's DLQ); ``WORKSPACE_RADAR_REVIEWS`` off refuses every such
  message instead. A deployment
  source profile's ``radar_brand`` claims no workspace message: that is the deployment's Radar setting, so such a
  message is stored as the workspace's own feedback.
* A message that names none is stored deployment-wide exactly as before (``SOURCE#{source}``, ``LOGS#…``), with
  ``gsi4pk`` ``FEEDBACK#{id}`` and ``gsi5pk`` ``CHANNEL#{channel}`` for the two re-keyed indexes, and (8.00.00)
  ``gsi6pk`` ``RDATE#{day written}`` / ``gsi6sk`` for the review-date index (shared/review_date_index.py).
* A message whose ``workspace_id`` is there but is not a workspace id is rejected like any invalid message
  (``MessageRejectedError``: the DLQ after its retries), never stored deployment-wide instead.
* A message of a workspace that is not active (``deleting``, or no ``META``) is dropped before anything is read or
  written: counted, logged without its content, and acked, never sent to the DLQ (``_drop_for_an_inactive_workspace``
  says why), unless (8.00.00, G107) the hard delete is on and the workspace's delete can still be cancelled: then it
  is HELD, its body kept as SQS gave it in the workspace's own control partition (``_hold_or_drop``,
  shared/held_messages.py), so a cancel replays it; a message whose workspace reads active when asked afresh (a cancel
  the cached status had not seen) is processed. The status is one GetItem per workspace per 300 s per container (30 s
  when not active; ``workspace_active``). With the hard delete on, each batch adds its drops to each such workspace's
  drop counter, ``WS#{ws}`` / ``WSDELETE_DROPS`` (``DroppedPerWorkspace``: one UpdateItem per workspace per batch, no
  read).
"""
import functools
import json
import os
import re
import threading
from collections.abc import Callable, Mapping
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Final

# Shared module imports
import boto3
from aws_lambda_powertools.shared.json_encoder import Encoder
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord
from aws_lambda_powertools.utilities.idempotency import IdempotencyConfig
from aws_lambda_powertools.utilities.idempotency.persistence.base import BasePersistenceLayer
from aws_lambda_powertools.utilities.idempotency.serialization.custom_dict import CustomDictSerializer
from aws_lambda_powertools.utilities.typing import LambdaContext
from botocore.exceptions import BotoCoreError, ClientError
from pydantic import ValidationError

from shared import erased_items, held_messages, radar_store, workspace_deletes
from shared.aws import (
    consistent_item,
    get_bedrock_client,
    get_dynamodb_resource,
    get_sqs_client,
    is_conditional_check_failure,
)
from shared.batch import ConcurrentSqsBatchProcessor, batch_lambda_handler
from shared.categorization import (
    Enrichment,
    EnrichmentSteps,
    comprehend_sentiment,
    invoke_enrichment_llm,
    load_categories_config,
    run_enrichment,
)
from shared.categorization import (
    build_categories_instruction as categories_instruction_for,
)
from shared.categorization import (
    detect_language as shared_detect_language,
)
from shared.categorization import (
    translate_text as shared_translate_text,
)
from shared.converse import BedrockThrottlingError, converse_detailed
from shared.csv_datasets import is_csv_replace
from shared.csv_links import CSV_LINKS, LINKED, PAST_THE_CAP, link_batch, link_file
from shared.csv_updates import csv_update, csv_update_decision, needs_reenrichment
from shared.data_version import BatchBump, bump_radar_version
from shared.dimension_config import load_dimensions_config, with_builtin_dimensions
from shared.enrichment_outage import last_receive, outage_cause, outages_raised, receive_count
from shared.enrichment_pending import (
    ENRICHMENT_FIELD,
    PENDING,
    UNENRICHED_FIELDS,
    pending_cause,
    registry_row,
)
from shared.enrichment_pending import is_pending as is_enrichment_pending
from shared.feedback_dimensions import category_product, merged_tags, reinfer_dimensions, resolve_item_dimensions
from shared.feedback_keys import FEEDBACK_ID_LENGTH, feedback_item_id
from shared.feedback_partitions import (
    CHANNEL_INDEX_PARTITION,
    FEEDBACK_ID_INDEX_PARTITION,
    category_partition,
    channel_partition,
    date_partition,
    feedback_id_partition,
    item_key,
    urgency_partition,
)
from shared.feedback_rekey import live_key, mirror_original, mirror_quietly
from shared.idempotency import (
    IdempotencyAlreadyInProgressError,
    get_idempotency_config,
    get_persistence_layer,
    idempotent_function,
)

# Unconditional (issue #249). This used to be `from _shared.schemas import` in a
# try/except ImportError that set VALIDATION_ENABLED=False: `_shared` lives under
# plugins/, which the processor bundle never contains, so every deployed function
# ran with validation silently off. The schema now lives in the bundled `shared/`
# tree, and a failure to import it fails the cold start — loud, alarmed by the
# function's error metric, and impossible to mistake for a healthy processor.
from shared.ingest_schemas import (
    MAX_SOURCE_PLATFORM_LENGTH,
    IngestMessage,
    MessageValidationError,
    safe_validate_message,
    validate_link_batch,
)
from shared.ingest_tables import ScopedUpdates, table_view, update_with_key
from shared.logging import logger, metrics, tracer
from shared.model_pick import NO_MODEL, NoModelAvailable
from shared.model_profile import PAYLOAD_KEY, model_profile_scope, profile_from_payload
from shared.pii_check import (
    PII_CHECK_FIELD,
    PII_CHECK_PENDING,
    PII_PENDING_SINCE_FIELD,
    PII_RECHECK,
    Recheck,
    is_pending,
    item_source,
    parse_recheck,
)
from shared.pii_llm import ModelCall, enrichment_model_call, model_redacted_message, needs_model
from shared.pii_recheck import RecheckDeps, marked_update, run_recheck, send_recheck
from shared.pii_redaction import WITHHELD_TEXT, EntityModelFailed
from shared.pii_silver_rewrite import SilverRewrite, send_rewrite
from shared.processing_logs import MODEL_REFUSED_MESSAGE, PROCESSING_FAILED_MESSAGE, THROTTLED_MESSAGE
from shared.radar_brands import brand_key
from shared.radar_routing import BrandLabels
from shared.raw_archive_links import link_alias_archive, link_archive
from shared.raw_fallback import archive_inline_raw
from shared.review_date_index import item_index_keys
from shared.silver_provenance import (
    REASON_CSV_CORRECTION,
    REASON_PII_CHECK,
    REASON_SOURCE_UPDATE,
    SYSTEM_ACTOR,
    SilverRedaction,
    fields_of_update,
    keep_silver_version,
    provenance,
)
from shared.source_policy import recheck_message_entities
from shared.source_profiles import (
    NO_SOURCE_SETTINGS,
    PII_ALLOW,
    PII_SUMMARY_ONLY,
    SUMMARY_ONLY_DROPPED_FIELDS,
    SourceProfilesUnavailable,
    SourceSettings,
    load_source_settings,
    profile_for,
)
from shared.source_updates import (
    UPDATE_APPLY,
    UPDATE_STALE,
    attributes_update,
    idempotency_key_for,
    is_update_capable,
    keeps_stored_category,
    reenriched_fields,
    reenrichment_update,
    text_changed,
    update_decision,
)
from shared.timestamps import now_iso
from shared.usage_meter import meter_service_client
from shared.usefulness import USEFULNESS_FIELD, item_usefulness
from shared.workspace_brand import workspace_brand_name
from shared.workspace_ids import ACTIVE
from shared.ws_repo import WorkspaceScope, WorkspaceStatusCheck, message_scope, workspace_status

# AWS Clients (using shared module for connection reuse)
dynamodb = get_dynamodb_resource()
# Each call's characters are counted to its workspace (shared/usage_meter.py, 8.00.00).
comprehend = meter_service_client(boto3.client('comprehend'))
translate = meter_service_client(boto3.client('translate'))
# Built HERE, not lazily on the first model call: records run on worker threads
# (ENRICHMENT_CONCURRENCY), and boto3's default session is not safe to build a
# client from in several threads at once. Clients themselves are thread-safe.
get_bedrock_client()

# Configuration
FEEDBACK_TABLE = os.environ['FEEDBACK_TABLE']
AGGREGATES_TABLE = os.environ['AGGREGATES_TABLE']
IDEMPOTENCY_TABLE = os.environ.get('IDEMPOTENCY_TABLE', '')
PRIMARY_LANGUAGE = os.environ.get('PRIMARY_LANGUAGE', 'en')
# How many records of one SQS batch are enriched at once. Each record is three
# AWS round-trips plus a model call (~2.5 s) and the records are independent, so
# a batch of 10 used to take ~25 s serially. 5 halves the waves twice over while
# keeping one container's burst against the shared Bedrock quota small; a
# throttled record still fails alone and SQS retries it.
DEFAULT_ENRICHMENT_CONCURRENCY = 5
ENRICHMENT_CONCURRENCY = int(os.environ.get('ENRICHMENT_CONCURRENCY', DEFAULT_ENRICHMENT_CONCURRENCY))
# The enrichment model resolves through the per-surface AI-model picker
# ('enrichment' surface, default Haiku) inside shared/categorization.py.
# (8.00.00, G177) The processing queue's dead-letter maxReceiveCount (lib/stacks/processing-stack-consolidated.ts): on
# a record's last receive an enrichment outage stores the item pending instead of raising (shared/enrichment_pending.py).
# 0 (unset): never the last receive, every outage raises as before.
MAX_RECEIVE_COUNT = int(os.environ.get('MAX_RECEIVE_COUNT', '') or 0)

feedback_table = dynamodb.Table(FEEDBACK_TABLE)
aggregates_table = dynamodb.Table(AGGREGATES_TABLE)
# Other brands' reviews (Radar sources, docs/radar.md) — never voc-feedback.
RADAR_TABLE = os.environ.get('RADAR_TABLE', '')
radar_table = dynamodb.Table(RADAR_TABLE) if RADAR_TABLE else None
# voc-workspaces, read only for a workspace message's META status (shared/ws_repo.py WorkspaceStatusCheck: one
# strongly consistent GetItem per workspace per 300 s, 30 s when not active, per container). A failed read raises, so
# the record fails and SQS retries it.
WORKSPACES_TABLE = os.environ['WORKSPACES_TABLE']
workspaces_table = dynamodb.Table(WORKSPACES_TABLE)
workspace_active = WorkspaceStatusCheck(workspaces_table)
# The Radar brand list, read at most once a minute per container (shared.radar_routing).
radar_brand_labels = BrandLabels()
# Marked by every record that stored a Radar review; flushed once per batch.
radar_changed = BatchBump(bump_radar_version)
# (8.00.00, G121) The processing queue, for an item's owed name and address check (shared/pii_check.py): its client
# built here, not on a worker thread (see get_bedrock_client above). Unset (a test), no check is queued.
PROCESSING_QUEUE_URL = os.environ.get('PROCESSING_QUEUE_URL', '')
if PROCESSING_QUEUE_URL:
    get_sqs_client()
# (8.00.00) The Silver rewrite queue: a recheck that redacts more asks voc-retention, through it, to redact the Silver
# versions other changes kept while the item was marked (shared/pii_silver_rewrite.py). The processor sends there
# alone and may not invoke voc-retention (the 8.00.00 review's cdk-iam-06). Its client is the one above. Unset (a
# test), none asked.
PII_SILVER_REWRITE_QUEUE_URL = os.environ.get('PII_SILVER_REWRITE_QUEUE_URL', '')
if PII_SILVER_REWRITE_QUEUE_URL:
    get_sqs_client()


def _update_in(scope: WorkspaceScope | None, update_kwargs: dict) -> None:
    """``update_item`` of an update built with its ``Key`` (shared/source_updates.py, shared/csv_updates.py)."""
    update_with_key(table_view(scope, feedback_table), update_kwargs)


def _queue_recheck(item: dict, scope: WorkspaceScope | None) -> None:
    """(8.00.00, G121) The owed name and address check of ``item`` (marked ``pii_check: pending``), queued 15 minutes
    on (shared/pii_check.py). A send that fails raises: the record is retried before anything is written."""
    if not PROCESSING_QUEUE_URL:
        logger.warning('No processing queue configured: the owed name and address check is not queued')
        return
    send_recheck(get_sqs_client(), PROCESSING_QUEUE_URL,
                 Recheck(item_source(item), str(item['feedback_id'])), scope)


def _model_pass_wanted(source_platform: object, language: object, scope: WorkspaceScope | None) -> bool:
    """(8.00.00, G122) Whether a redacted record's texts also go through the enrichment model's name and address
    pass (shared/pii_llm.py): its language is one Comprehend does not read (unknown included) and its source's
    profile in ``scope`` opted in (``pii_llm``). FAILS CLOSED like ``pii_policy_for``: unreadable profiles raise
    ``SourceProfilesUnavailable`` (SQS retries), never a pass skipped by default."""
    if not needs_model(language if isinstance(language, str) else None):
        return False
    settings = source_settings(scope)
    if _sources_failed(scope):
        raise SourceProfilesUnavailable
    profile = profile_for(settings.profiles, str(source_platform or 'unknown'), default_pii=settings.default_pii,
                          workspace=scope is not None)
    return profile.get('pii_llm') is True


def _with_owed_check(raw_record: dict, scope: WorkspaceScope | None) -> dict:
    """A redacted message read again before anything else reads it: by Comprehend when the source policy marked it
    ``pii_check: pending`` (shared/source_policy.py ``recheck_message_entities``), and by the enrichment model when
    its source opted in for its language (``_model_pass_wanted``). A passing fault leaves no pattern-only item; a pass
    that fails again keeps (or sets) the mark: the item is stored marked and its check queued. An ``allow`` message
    carries no mark (the policy drops one a payload sent) and is never read again."""
    unmarked = {key: value for key, value in raw_record.items() if key != PII_CHECK_FIELD}
    if raw_record.get('pii_policy_applied') in (None, PII_ALLOW):
        return unmarked
    pending = is_pending(raw_record)
    model = _model_pass_wanted(raw_record.get('source_platform'), raw_record.get('language'), scope)
    if not pending and not model:
        return unmarked
    try:
        checked = recheck_message_entities(raw_record) if pending else unmarked
        if model:
            checked = model_redacted_message(checked)
    except EntityModelFailed:
        count_metric('PiiCheckStillPending')
        return {**unmarked, PII_CHECK_FIELD: PII_CHECK_PENDING}
    count_metric('PiiCheckPassed')
    return checked


def _model_for(scope: WorkspaceScope | None) -> Callable[[Mapping[str, Any]], ModelCall | None]:
    """A stored item's model pass (shared/pii_recheck.py ``RecheckDeps.model_for``): the enrichment model when the
    item's source opted in for its language in ``scope``, else None."""
    def model_for(item: Mapping[str, Any]) -> ModelCall | None:
        language = item.get('original_language') or item.get('language')
        return enrichment_model_call if _model_pass_wanted(item.get('source_platform'), language, scope) else None
    return model_for


def _pii_recheck(raw_record: dict, scope: WorkspaceScope | None) -> dict:
    """(8.00.00, G121) A ``pii_recheck`` message: one try of a stored item's owed check (shared/pii_recheck.py), the
    key derived here from the workspace the message names, the source and the id, as ``process_feedback`` keys an
    item. A malformed message is rejected (the dead-letter queue)."""
    try:
        recheck = parse_recheck(raw_record)
    except ValueError as error:
        count_metric("ValidationFailures")
        raise MessageRejectedError(PII_RECHECK, 'recheck', [str(error)]) from error

    def keep_version(item: Mapping[str, Any], kwargs: Mapping[str, Any], redaction: SilverRedaction | None) -> None:
        # The version holds the stricter texts the update writes (shared/silver_provenance.py SilverRedaction).
        keep_silver_version(item, actor=SYSTEM_ACTOR, reason=REASON_PII_CHECK,
                            changed_fields=fields_of_update(kwargs), scope=scope, redaction=redaction)

    def requeue(next_try: Recheck) -> None:
        if PROCESSING_QUEUE_URL:
            send_recheck(get_sqs_client(), PROCESSING_QUEUE_URL, next_try, scope)

    def request_rewrite(rewrite: SilverRewrite) -> None:
        # A failed send raises: this try fails before the update, and SQS retries it.
        if not PII_SILVER_REWRITE_QUEUE_URL:
            logger.warning('No Silver rewrite queue configured: the pending window\'s Silver versions are not redacted')
            return
        send_rewrite(get_sqs_client(), PII_SILVER_REWRITE_QUEUE_URL, rewrite, scope)
        count_metric('PiiSilverRewriteRequested')

    deps = RecheckDeps(ScopedUpdates(scope, feedback_table), keep_version, requeue, PRIMARY_LANGUAGE,
                       _model_for(scope), request_rewrite)
    # The item's key (or its old one until the scope's re-key is done; a check queued before 8.00.00 names its brand)
    key = live_key(feedback_table, scope, recheck.source, recheck.feedback_id, aggregates=aggregates_table) \
        or item_key(scope, recheck.source, recheck.feedback_id)
    outcome = run_recheck(key, recheck, deps)
    _mirror(key, scope)
    return {"status": f"pii_check_{outcome}", "feedback_id": recheck.feedback_id}
# Idempotency configuration - prevents duplicate processing on SQS retries
# Records are tracked for 1 hour (3600 seconds) to handle delayed retries
if IDEMPOTENCY_TABLE:
    persistence_layer = get_persistence_layer(IDEMPOTENCY_TABLE)
    idempotency_config = get_idempotency_config(
        expires_after_seconds=3600,  # 1 hour
        use_local_cache=True,
        local_cache_max_items=256,
    )
else:
    persistence_layer = None
    idempotency_config = None
    logger.warning("IDEMPOTENCY_TABLE not configured - duplicate protection disabled")


# ============================================
# Validation Logging
# ============================================

class MessageRejectedError(Exception):
    """A queue message failed IngestMessage validation; the record must fail.

    Carries only the identity and the validation errors — never the body.
    """

    def __init__(self, source_platform: str, message_id: str, errors: list[str]):
        self.errors = errors
        super().__init__(
            f"Message {source_platform}/{message_id} failed validation: {'; '.join(errors)}"
        )


class LinkBatchError(Exception):
    """A ``csv_links`` batch's link write failed for some of its ids (not a refused condition): the record fails, so
    SQS delivers the batch again (its writes are idempotent: the ids already linked write nothing)."""

    def __init__(self, failed: int, total: int):
        super().__init__(f"{failed} of {total} upload file links failed")


# `LOGS#validation#…` / `LOGS#processing#…` rows are read back by `GET /logs/*`,
# which EVERY signed-in user may call. So a row holds
# no customer content: no raw-record preview (it carried submitter_email/name and
# the review text), no `str(e)` (exception text embeds whatever the failing call
# saw — record values, model output, request ids), and no pydantic `msg` (custom
# validators interpolate the offending input). Full detail stays in the
# processor's own CloudWatch logs (`logger.exception`), which are not user-facing.
# `lambda/api/logs_handler.py` re-redacts on read for rows written before this.
LOG_ROW_TTL_SECONDS = 7 * 24 * 60 * 60
MAX_LOGGED_MESSAGE_ID_LENGTH = 128
MAX_SUMMARY_KEYS = 50
# A field name / location segment that is a plain identifier is schema, not data;
# anything else (a dict key a producer chose, e.g. an email) is masked.
_SAFE_SEGMENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]{0,63}\Z')
MASKED_SEGMENT = '*'


def _safe_segment(segment: object) -> str:
    """A validation-location segment or record key, masked unless it is an identifier or index."""
    if isinstance(segment, int) and not isinstance(segment, bool):
        return str(segment)
    if isinstance(segment, str) and _SAFE_SEGMENT.fullmatch(segment):
        return segment
    return MASKED_SEGMENT


def summarize_validation_errors(raw_record: dict) -> list[str]:
    """`<field path>: <pydantic error type>` per error — never the message or the input.

    `safe_validate_message` returns `"<loc>: <msg>"` strings, and a msg can embed the
    rejected value (`custom_fields value for '<key>' …`, `Value error, …`), so the
    structured errors are re-derived here on the (rare) failure path instead.
    """
    try:
        IngestMessage.model_validate(raw_record)
    except ValidationError as e:
        return [
            f"{'.'.join(_safe_segment(s) for s in err['loc']) or '(message)'}: {err['type']}"
            for err in e.errors(include_url=False, include_input=False, include_context=False)
        ]
    return ['(message): invalid']


def summarize_record(raw_record: dict) -> dict:
    """What a validation-failure row may say about the record: its shape, not its content."""
    keys = sorted({_safe_segment(k) for k in raw_record})[:MAX_SUMMARY_KEYS]
    text = raw_record.get('text')
    summary: dict = {'record_keys': keys}
    if isinstance(text, str):
        summary['text_length'] = len(text)
    return summary


def _log_row_base(kind: str, source_platform: str, message_id: object, scope: WorkspaceScope | None = None) -> dict:
    now = datetime.now(UTC)
    safe_id = str(message_id)[:MAX_LOGGED_MESSAGE_ID_LENGTH]
    return {
        # A workspace message's row is the workspace's (``GET /logs/*`` reads it there: lambda/api/logs_handler.py).
        'pk': scope.key('LOGS', kind, source_platform or 'unknown') if scope else f"LOGS#{kind}#{source_platform}",
        'sk': f"{now.isoformat()}#{safe_id[:32]}",
        'source_platform': source_platform,
        'message_id': safe_id,
        'timestamp': now.isoformat(),
        'ttl': int(now.timestamp()) + LOG_ROW_TTL_SECONDS,
    }


def log_validation_failure(source_platform: str, message_id: object, errors: list[str], record_summary: dict,
                           scope: WorkspaceScope | None = None):
    """
    Log a validation failure to DynamoDB for user visibility.

    `errors` must already be `summarize_validation_errors` output and `record_summary`
    `summarize_record` output (or empty, for a row that names no shape of the record): the row is readable by
    every signed-in user.
    Stores in aggregates table with TTL for automatic cleanup; a message of a workspace
    (``scope``) under the workspace.
    """
    if not aggregates_table:
        logger.warning("Cannot log validation failure - aggregates table not configured")
        return

    try:
        log_entry = {
            **_log_row_base('validation', source_platform, message_id, scope),
            'log_type': 'validation_failure',
            'errors': errors,
            **record_summary,
        }
        table_view(scope,aggregates_table).put_item(log_entry)
        logger.info(f"Logged validation failure for {source_platform}/{log_entry['message_id']}")
    except (ClientError, BotoCoreError) as e:
        logger.exception(f"Failed to log validation failure: {e}")


def _error_message(error: BaseException) -> str:
    """A processing error's fixed words for its log row (never ``str(error)``)."""
    if isinstance(error, BedrockThrottlingError):
        return THROTTLED_MESSAGE
    return MODEL_REFUSED_MESSAGE if isinstance(error, NoModelAvailable) else PROCESSING_FAILED_MESSAGE


def log_processing_error(source_platform: str, message_id: object, error: BaseException,
                         scope: WorkspaceScope | None = None):
    """
    Log a processing error to DynamoDB for user visibility: the exception's class
    name and a fixed message, never `str(error)` (a workspace message's under the workspace).
    """
    if not aggregates_table:
        return

    try:
        log_entry = {
            **_log_row_base('processing', source_platform, message_id, scope),
            'log_type': 'processing_error',
            'error_type': type(error).__name__,
            'error_message': _error_message(error),
        }
        table_view(scope,aggregates_table).put_item(log_entry)
    except (ClientError, BotoCoreError) as e:
        logger.exception(f"Failed to log processing error: {e}")


def validate_sqs_message(raw_record: dict, scope: WorkspaceScope | None = None) -> tuple[dict | None, list[str]]:
    """
    Validate an SQS message using Pydantic schemas (its failure row under ``scope``, the workspace it names).

    Returns:
        Tuple of (validated dict or None, list of PII-free errors)
    """
    validated_msg, errors = safe_validate_message(raw_record)

    if errors:
        # `source_platform` failed validation, so it is untrusted here: it becomes part of the
        # LOGS#validation#<source> key, where a '#' would split the key ambiguously.
        source_platform = str(raw_record.get('source_platform', 'unknown')).replace('#', '_')[:MAX_SOURCE_PLATFORM_LENGTH]
        message_id = raw_record.get('id', 'unknown')
        # The returned errors also reach `MessageRejectedError` and the warning log,
        # so they are the redacted form there too.
        safe_errors = summarize_validation_errors(raw_record)

        log_validation_failure(source_platform, message_id, safe_errors, summarize_record(raw_record), scope)
        count_metric("ValidationFailures")

        return None, safe_errors
    if validated_msg is None:
        # safe_validate_message pairs "no model" with at least one error; this
        # keeps the contract total should it ever return neither.
        return None, ['message did not validate']

    # Convert validated Pydantic model back to dict
    return validated_msg.model_dump(mode='json', exclude_none=True), []

# Category instruction, prompts and parsing live in shared/categorization.py
# (shared with the category-reprocess worker). The categories cache below stays
# here: it is this Lambda's per-container state. Every settings read below is of the scope of the message being
# processed (shared/workspace_config.py): a workspace's rows for a message that names one, the deployment's for one
# that names none, cached per scope, so one workspace's settings never classify, redact or label another's feedback.
# The deployment's categories (a message that names no workspace), exactly as before workspaces.
_categories_cache = None
_categories_cache_time = None
#: Each workspace's: workspace id -> (read at, categories).
_workspace_categories: dict[str, tuple[float, list]] = {}
CATEGORIES_CACHE_TTL = 300  # 5 minutes


def _read_categories(scope: WorkspaceScope | None) -> list | None:
    """``scope``'s configured categories; None when there are none or the read failed (logged)."""
    try:
        categories = (load_categories_config(aggregates_table) if scope is None
                      else load_categories_config(aggregates_table, scope))
        if categories:
            logger.info(f"Loaded {len(categories)} categories from DynamoDB")
            return categories
        logger.warning("No categories configured - will use defaults")
    except (ClientError, BotoCoreError) as e:
        logger.exception(f"Could not fetch categories from DynamoDB: {e}")
    return None


@tracer.capture_method
def get_categories_config(scope: WorkspaceScope | None = None) -> list:
    """The categories of ``scope``'s workspace (the deployment's without one), cached per scope; [] when none are
    configured or the read failed (the model then gets the defaults)."""
    global _categories_cache, _categories_cache_time

    now = datetime.now(UTC).timestamp()
    if scope is not None:
        cached = _workspace_categories.get(scope.ws)
        if cached is not None and now - cached[0] < CATEGORIES_CACHE_TTL:
            return cached[1]
        # An empty or failed read is cached too, to avoid repeated failed lookups.
        categories = _read_categories(scope) or []
        _workspace_categories[scope.ws] = (now, categories)
        return categories

    if _categories_cache is not None and _categories_cache_time and (now - _categories_cache_time) < CATEGORIES_CACHE_TTL:
        return _categories_cache

    categories = _read_categories(None)
    if categories:
        _categories_cache = categories
        _categories_cache_time = now
        return categories

    # Cache empty result to avoid repeated failed lookups
    _categories_cache = []
    _categories_cache_time = now
    return []


def build_categories_instruction(scope: WorkspaceScope | None = None) -> str:
    """Build the categories instruction for the LLM prompt (``scope``'s categories)."""
    return categories_instruction_for(get_categories_config(scope))


# Dimensions config and source profiles: the same per-container TTL as the
# categories above, read through this module's aggregates table, per scope. A failed read
# is cached as "none" for the TTL too (the review is still stored, without them).
#: The deployment's setting by its name (``'dimensions'``, ``'sources'``), a workspace's by ``(name, workspace id)``
#: -> (read at, value): a list, or for ``'sources'`` the ``SourceSettings`` (profiles and stored default, one read).
_settings_cache: dict[str | tuple[str, str], tuple[float, Any]] = {}
# The settings whose cached value stands in for a FAILED read (see strict readers), keyed the same way.
_failed_settings: set[str | tuple[str, str]] = set()


def _setting_key(name: str, scope: WorkspaceScope | None) -> str | tuple[str, str]:
    return name if scope is None else (name, scope.ws)


def _cached_setting(name: str, loader, scope: WorkspaceScope | None = None, empty: Any = None) -> Any:
    """``loader``'s value for ``scope``, cached; ``empty`` (default ``[]``) stands in for a failed read."""
    now = datetime.now(UTC).timestamp()
    key = _setting_key(name, scope)
    cached = _settings_cache.get(key)
    if cached is not None and now - cached[0] < CATEGORIES_CACHE_TTL:
        return cached[1]
    try:
        # The deployment's read is the call it always was; a workspace's names its scope.
        value = loader(aggregates_table) if scope is None else loader(aggregates_table, scope)
        _failed_settings.discard(key)
    except (ClientError, BotoCoreError, ValueError) as e:
        logger.exception(f"Could not read the {name} settings: {type(e).__name__}")
        value = [] if empty is None else empty
        _failed_settings.add(key)
    _settings_cache[key] = (now, value)
    return value


def _sources_failed(scope: WorkspaceScope | None) -> bool:
    """Whether ``scope``'s cached source profiles stand in for a failed read (the strict readers fail closed)."""
    return _setting_key('sources', scope) in _failed_settings


def get_dimensions_config(scope: WorkspaceScope | None = None) -> list:
    """The built-in plus the configured dimensions of ``scope``'s workspace (the deployment's without one; cached;
    only the built-ins when the read failed)."""
    return _cached_setting('dimensions', load_dimensions_config, scope) or with_builtin_dimensions([])


def source_settings(scope: WorkspaceScope | None = None) -> SourceSettings:
    """``scope``'s source profiles and stored default PII policy (the deployment's without a scope; cached; none
    when unreadable, ``_sources_failed`` says so)."""
    return _cached_setting('sources', load_source_settings, scope, empty=NO_SOURCE_SETTINGS)


def source_profile(source_platform: str, scope: WorkspaceScope | None = None) -> dict:
    """The source's profile in ``scope``'s workspace (the deployment's without one; cached; the defaults when absent
    or unreadable)."""
    settings = source_settings(scope)
    return profile_for(settings.profiles, source_platform, default_pii=settings.default_pii,
                       workspace=scope is not None)

processor = ConcurrentSqsBatchProcessor(max_workers=ENRICHMENT_CONCURRENCY)

# Powertools' Metrics.add_metric is a read-modify-write of one dict entry, so two
# threads adding the same NEW metric name lose a count. Every processor metric
# goes through this lock.
_metrics_lock = threading.Lock()


def count_metric(name: str) -> None:
    """Add 1 to the Count metric `name` (thread-safe)."""
    with _metrics_lock:
        metrics.add_metric(name=name, unit="Count", value=1)


# Enrichment stages bound to this Lambda's clients; the logic is shared with the
# category-reprocess worker (shared/categorization.py).
def detect_language(text: str) -> str:
    """Detect dominant language using Comprehend."""
    return shared_detect_language(comprehend, text)


def translate_text(text: str, source_lang: str, target_lang: str) -> str:
    """Translate text if needed."""
    return shared_translate_text(translate, text, source_lang, target_lang)


def get_comprehend_sentiment(text: str, language: str) -> dict:
    """Get sentiment from Comprehend."""
    return comprehend_sentiment(comprehend, text, language)


def invoke_bedrock_llm(raw_record: dict, raise_on_throttle: bool = True,
                       scope: WorkspaceScope | None = None) -> dict:
    """Invoke Bedrock for structured insights (throttling re-raised for SQS retry), with ``scope``'s categories and
    dimensions (the deployment's without one). The data path is never refused by the check, only re-ordered and
    counted; Bedrock is the judge there: the call walks the models the check passes first, then every other model of
    the capacity chain, never cut (``never_refused``, shared/model_config.py ``data_path_chain``), so a record ends as
    it did before the check: enriched when a model serves it, stored as a failed call when Bedrock refuses it. A walk
    none of whose models passes is counted ``ModelRefused``; a call a model the check fails serves,
    ``ModelCheckOverruled``."""
    return invoke_enrichment_llm(
        raw_record, build_categories_instruction(scope),
        # (looked up at call time: this module's converse_detailed stays the seam)
        # (8.00.00) a model not ready and a read timeout raised as outages, retried like a throttle (enrichment_outage)
        converse_fn=outages_raised(functools.partial(converse_detailed, never_refused=True)),
        raise_on_throttle=raise_on_throttle,
        dimensions_config=get_dimensions_config(scope),
    )


def _enrichment_steps(scope: WorkspaceScope | None) -> EnrichmentSteps:
    """The enrichment stages for a record of ``scope``. Deployment-wide the model step is this module's
    ``invoke_bedrock_llm`` itself; in a workspace, a call of it (looked up at call time, so this module's function
    stays the seam) with the workspace's scope."""
    if scope is None:
        return EnrichmentSteps(detect_language, translate_text, get_comprehend_sentiment, invoke_bedrock_llm)

    def in_workspace(raw_record: dict) -> dict:
        return invoke_bedrock_llm(raw_record, scope=scope)

    return EnrichmentSteps(detect_language, translate_text, get_comprehend_sentiment, in_workspace)

def generate_deterministic_id(source_platform: str, source_id: str, text: str = '', created_at: str = '', url: str = '') -> str:
    """
    Generate a deterministic feedback ID based on source to prevent duplicates.

    Priority for ID generation:
    1. source_platform + source_id (if source_id exists) - most reliable
    2. source_platform + created_at + text_hash + url (fallback for scraped content)

    This ensures the same review scraped on different days is deduplicated
    based on its actual content and original date, not the scrape date.
    """
    import hashlib

    if source_id:
        # Primary: use source-provided ID (most reliable). Shared with the CSV
        # dataset preview, which reads the item back by this key.
        return feedback_item_id(source_platform, source_id)
    # Fallback: generate ID from content signature
    # Use text hash (first 500 chars to handle minor variations); the hash is a
    # content fingerprint, not a security control.
    text_hash = hashlib.sha256(text[:500].encode()).hexdigest()[:16] if text else ''
    # Include created_at (review date) to differentiate reviews with similar text
    # Include URL for additional uniqueness
    content = f"{source_platform}:{created_at}:{text_hash}:{url}"
    logger.info(f"Generated fallback ID for {source_platform} (no source_id): text_hash={text_hash}")

    return hashlib.sha256(content.encode()).hexdigest()[:FEEDBACK_ID_LENGTH]


@tracer.capture_method
def check_duplicate(source_platform: str, feedback_id: str, scope: WorkspaceScope | None = None) -> bool:
    """Check if feedback already exists in DynamoDB (in ``scope``'s workspace for a message of one): under its key,
    or, until the scope's re-key is done, under its old one (shared/feedback_rekey.py ``live_key``)."""
    try:
        return live_key(feedback_table, scope, source_platform, feedback_id, aggregates=aggregates_table) is not None
    except (ClientError, BotoCoreError) as e:
        logger.warning(f"Duplicate check failed: {e}")
        return False


def _stored_key(source_platform: str, feedback_id: str, scope: WorkspaceScope | None) -> dict[str, str] | None:
    """The key the stored item of ``feedback_id`` lives under (shared/feedback_rekey.py ``live_key``), None when none."""
    return live_key(feedback_table, scope, source_platform, feedback_id, aggregates=aggregates_table)


def _mirror(key: Mapping[str, str], scope: WorkspaceScope | None, read: Mapping[str, Any] | None = None) -> None:
    """An in-place change of a re-key copy written onto its original too, until the scope's re-key is done
    (shared/feedback_rekey.py ``mirror_original``; ``read``: the item as read, which spares the read of a non-copy);
    nothing for any other item. A failure raises (SQS retries the record, and the retry mirrors again)."""
    if mirror_original(feedback_table, scope, key, aggregates=aggregates_table, read=read):
        count_metric('RekeyOriginalMirrored')


def _linked_key(source_platform: str, feedback_id: str, scope: WorkspaceScope | None) -> dict[str, str]:
    """The stored item an upload file or archive folder links to: its live key (``_stored_key``), else its new key.
    Best effort, as the link itself: a failed lookup is logged and the new key is used."""
    try:
        found = _stored_key(source_platform, feedback_id, scope)
    except (ClientError, BotoCoreError) as error:
        logger.warning('The stored item of a duplicate was not looked up', extra={'error_type': type(error).__name__})
        found = None
    return found or item_key(scope, source_platform, feedback_id)


def _brand_label(raw_record: dict, scope: WorkspaceScope | None) -> str:
    """The item's ``brand_name``: the message's deployment-wide; a workspace's own brand in one (8.00.00, G22; a failed
    read leaves it out: the caller then labels the item with its source, as for a workspace with no brand)."""
    if scope is None:
        brand = raw_record.get('brand_name')
        return brand if isinstance(brand, str) else ''
    return workspace_brand_name(scope)


class ConcurrentSourceUpdateError(Exception):
    """A stored item changed between the read and the conditional refresh; SQS retries the record."""


class CsvReplaceRefusedError(Exception):
    """A CSV correction names an item its dataset did not store; the record fails (SQS → DLQ).

    Raised before any model call, so a forged or mismatched replace costs no Bedrock invocation
    per retry. The conditional write in ``shared.csv_updates`` stays the authoritative guard.
    """


@tracer.capture_method
def load_stored_item(pk: str, sk: str, scope: WorkspaceScope | None = None) -> dict | None:
    """The stored item at (pk, sk), read consistently, or None when there is none (``pk`` in ``scope``)."""
    response = table_view(scope,feedback_table).get_item({'pk': pk, 'sk': sk}, ConsistentRead=True)
    item = response.get('Item')
    return item if isinstance(item, dict) else None


def _enrich_again(raw_record: dict, scope: WorkspaceScope | None = None) -> tuple[Enrichment, list]:
    """The processor's enrichment of an updated copy, and the categories config (``scope``'s) it ran with."""
    categories_config = get_categories_config(scope)
    enrichment = run_enrichment(
        raw_record,
        _enrichment_steps(scope),
        PRIMARY_LANGUAGE,
        categories_config,
    )
    return enrichment, categories_config


def _reinferred_dimensions(stored: dict, enrichment: Enrichment, categories_config: list,
                           scope: WorkspaceScope | None = None) -> tuple[dict, dict]:
    """The stored item's dimensions after the re-enrichment (locked values kept), under ``scope``'s dimensions."""
    category = stored.get('category') if keeps_stored_category(stored, enrichment) else enrichment.attributes['category']
    return reinfer_dimensions(
        get_dimensions_config(scope), stored,
        product=category_product(categories_config, category), ai=enrichment.ai_dimensions,
    )


def _reenrichment_update(stored: dict, raw_record: dict, now_iso: str, scope: WorkspaceScope | None = None) -> dict:
    """Re-run the processor's enrichment for an edited issue; attributes-only when the model failed."""
    enrichment, categories_config = _enrich_again(raw_record, scope)
    if enrichment.llm_failed:
        # Never overwrite a good enrichment with the fallback defaults; the text is
        # left as stored too, so the next copy of the issue tries again.
        count_metric("SourceUpdateEnrichmentFailed")
        return attributes_update(stored, raw_record, now_iso)
    dimensions = _reinferred_dimensions(stored, enrichment, categories_config, scope)
    count_metric("SourceUpdatesReenriched")
    return reenrichment_update(stored, raw_record, enrichment, dimensions, now_iso, scope)


@tracer.capture_method
def refresh_stored_item(stored: dict, raw_record: dict, scope: WorkspaceScope | None = None) -> str:
    """Bring an already-stored issue up to date with a newer copy (see shared/source_updates.py).

    Returns the decision (``apply`` / ``stale`` / ``unchanged``). Raises
    ``ConcurrentSourceUpdateError`` when the item changed under us, so the record
    is retried against the new state. ``scope``: the workspace the item is in, for a message of one.
    """
    pii_policy = pii_policy_for(raw_record, scope)
    decision = update_decision(stored, raw_record, pii_policy)
    if decision != UPDATE_APPLY:
        logger.info(f"Source update {decision}: {stored.get('feedback_id')}")
        count_metric("SourceUpdatesStale" if decision == UPDATE_STALE else "SourceUpdatesUnchanged")
        return decision
    refreshed_at = now_iso()
    if text_changed(stored, raw_record, pii_policy):
        kwargs = _reenrichment_update(stored, raw_record, refreshed_at, scope)
    else:
        kwargs = attributes_update(stored, raw_record, refreshed_at)
    kwargs = _marked_if_owed(stored, raw_record, kwargs, scope)
    _keep_previous(stored, kwargs, REASON_SOURCE_UPDATE, scope)  # first: no update lands without its version
    try:
        _update_in(scope, kwargs)
    except ClientError as e:
        if is_conditional_check_failure(e):
            raise ConcurrentSourceUpdateError(f"Feedback {stored.get('feedback_id')} changed during refresh") from e
        raise
    logger.info(f"Refreshed stored feedback {stored.get('feedback_id')} from a newer source copy")
    count_metric("SourceUpdatesApplied")
    return decision


def _csv_reenriched(stored: dict, raw_record: dict, pii_policy: str,
                    scope: WorkspaceScope | None = None) -> tuple[dict | None, bool]:
    """The text + enrichment fields of a corrected CSV row, and whether its category moves.

    Enriched exactly like a new row; under summary-only the text is the model's summary and the
    customer's words are dropped. A FAILED model call returns ``(None, False)``: like an issue
    refresh, the stored enrichment is never overwritten with the fallback defaults.
    """
    enrichment, categories_config = _enrich_again(raw_record, scope)
    if enrichment.llm_failed:
        count_metric("CsvUpdateEnrichmentFailed")
        return None, False
    dimensions = _reinferred_dimensions(stored, enrichment, categories_config, scope)
    fields = reenriched_fields(stored, raw_record, enrichment, dimensions, scope)
    if pii_policy == PII_SUMMARY_ONLY:
        fields.update(dict.fromkeys(SUMMARY_ONLY_DROPPED_FIELDS))
        fields['original_text'] = fields.get('problem_summary') or WITHHELD_TEXT
    return fields, not keeps_stored_category(stored, enrichment)


@tracer.capture_method
def refresh_csv_item(stored: dict, raw_record: dict, scope: WorkspaceScope | None = None) -> str:
    """Apply a confirmed CSV correction to its stored row (shared/csv_updates.py); the decision.

    Raises ``ConcurrentSourceUpdateError`` when the item changed under us (SQS retries), and
    ``CsvReplaceRefusedError`` when the stored item is not this dataset's row. ``scope``: the item's workspace.
    """
    if stored.get('csv_dataset') != raw_record['csv_dataset']:
        count_metric("CsvUpdatesRefused")
        raise CsvReplaceRefusedError(f"Feedback {stored.get('feedback_id')} was not stored by this CSV dataset")
    decision = csv_update_decision(stored, raw_record)
    if decision != UPDATE_APPLY:
        logger.info(f"CSV update {decision}: {stored.get('feedback_id')}")
        count_metric("CsvUpdatesUnchanged")
        return decision
    pii_policy = pii_policy_for(raw_record, scope)
    wants_reenrichment = needs_reenrichment(stored, raw_record, pii_policy)
    reenriched, moves_category = (
        _csv_reenriched(stored, raw_record, pii_policy, scope) if wants_reenrichment else (None, False))
    # A failed re-enrichment applies the row's own fields only and keeps the stored digest,
    # so the row still previews as changed and a later confirmed upload retries the text.
    enrichment_failed = wants_reenrichment and reenriched is None
    kwargs = csv_update(stored, raw_record, pii_policy, now_iso(), reenriched, moves_category, enrichment_failed,
                        scope)
    kwargs = _marked_if_owed(stored, raw_record, kwargs, scope)
    _keep_previous(stored, kwargs, REASON_CSV_CORRECTION, scope)  # first: no update lands without its version
    try:
        _update_in(scope, kwargs)
    except ClientError as e:
        if is_conditional_check_failure(e):
            raise ConcurrentSourceUpdateError(f"Feedback {stored.get('feedback_id')} changed during a CSV update") from e
        raise
    logger.info(f"Updated stored feedback {stored.get('feedback_id')} from a corrected CSV row")
    count_metric(_csv_update_metric(wants_reenrichment, enrichment_failed))
    return decision


def _marked_if_owed(stored: dict, raw_record: dict, update_kwargs: dict, scope: WorkspaceScope | None) -> dict:
    """(8.00.00, G121) An in-place update from a copy whose name and address check is still owed: the item marked
    ``pii_check: pending`` with it, and its check queued first (a failed send retries the record, nothing changed)."""
    if not is_pending(raw_record):
        return update_kwargs
    _queue_recheck(stored, scope)
    return marked_update(update_kwargs)


def _keep_previous(stored: dict, update_kwargs: dict, reason: str, scope: WorkspaceScope | None = None) -> None:
    """Keep ``stored`` as it was, BEFORE its in-place update (TENETS.md D1, 8.00.00), under ``ws/{ws}/silver/`` for an
    item of a workspace. A version that cannot be kept raises ``SilverVersionNotKept``: the record fails, nothing is
    changed, and SQS retries it."""
    keep_silver_version(stored, actor=SYSTEM_ACTOR, reason=reason, changed_fields=fields_of_update(update_kwargs),
                        scope=scope)


def _csv_update_metric(wants_reenrichment: bool, enrichment_failed: bool) -> str:
    """One metric per outcome: a failed re-enrichment (fields only) is not counted as a plain update."""
    if enrichment_failed:
        return "CsvUpdatesFieldsOnly"
    return "CsvUpdatesReenriched" if wants_reenrichment else "CsvUpdatesApplied"


def _refreshable(raw_record: dict) -> bool:
    """A record that may update the item it names: a GitHub issue, or a confirmed CSV correction."""
    return is_update_capable(raw_record) or is_csv_replace(raw_record)


def _refresh(stored: dict, raw_record: dict, scope: WorkspaceScope | None = None) -> str:
    if is_csv_replace(raw_record):
        decision = refresh_csv_item(stored, raw_record, scope)
    else:
        decision = refresh_stored_item(stored, raw_record, scope)
    # Whatever the decision: an earlier try whose mirror failed is brought level by its retry (an unchanged resend).
    _mirror({'pk': stored['pk'], 'sk': stored['sk']}, scope, read=stored)
    return decision


def _with_inline_archived(raw_record: dict, scope: WorkspaceScope | None) -> dict:
    """``raw_record`` naming the archive of its inline ``raw_data``, written now (shared/raw_fallback.py): a
    ``refresh_only`` issue travels inline (ingestion-plugins-04/-05, 8.00.00), so it is archived only here, once a
    stored item takes it; a refresh whose producer's archive write failed is kept the same way. Unchanged when the
    record names its archive already, or nothing was written (no inline copy, the policy, a failed write)."""
    uri = archive_inline_raw(raw_record, datetime.now(UTC), scope)
    return {**raw_record, 's3_raw_uri': uri} if uri else raw_record


def _refresh_only_skipped(source_platform: str, raw_record: dict) -> bool:
    """A ``refresh_only`` record with no item to refresh (it never matched its source's filter, or its source is not
    update-capable): skipped, counted (``RefreshOnlyNotStored``), never stored."""
    logger.info(f"Refresh only, no stored item: {source_platform}/{raw_record.get('id', '')}")
    count_metric("RefreshOnlyNotStored")
    return True


def _handled_as_existing(raw_record: dict, source_platform: str, feedback_id: str,
                         scope: WorkspaceScope | None = None) -> bool:
    """True when the record names an item already stored: refreshed (issues, CSV corrections) or skipped. A
    ``refresh_only`` record (an issue that left its source's filter, 8.00.00) refreshes a stored item and is never
    stored as a new one: with none stored it is skipped too. The stored item is found under its key
    (``SOURCE#{source_platform}``), or, until the scope's re-key is done, under its old one (shared/feedback_rekey.py
    ``live_key``)."""
    refresh_only = raw_record.get('refresh_only') is True
    if _refreshable(raw_record):
        key = _stored_key(source_platform, feedback_id, scope)
        stored = load_stored_item(key['pk'], key['sk'], scope) if key is not None else None
        if key is None or stored is None:
            return _refresh_only_skipped(source_platform, raw_record) if refresh_only else False
        _refresh(stored, raw_record, scope)
        if not is_csv_replace(raw_record):
            # (8.00.00, G94) a refreshed copy's own archive folder of the day, named on the item
            _link_other_archive(_with_inline_archived(raw_record, scope), key, scope)
        return True
    if refresh_only:
        return _refresh_only_skipped(source_platform, raw_record)
    duplicate = check_duplicate(source_platform, feedback_id, scope)
    alias_key = None if duplicate else _alias_stored_key(raw_record, source_platform, scope)
    if duplicate or alias_key is not None:
        logger.info(f"Skipping duplicate feedback: {source_platform}/{raw_record.get('id', '')}")
        count_metric("DuplicatesSkipped")
        if alias_key is not None:
            _link_alias_archive(raw_record, alias_key, scope)
        return True
    return False


def _alias_stored_key(raw_record: dict, source_platform: str, scope: WorkspaceScope | None) -> dict[str, str] | None:
    """The key of the record's item when it is stored under one of its ``alias_ids`` (8.00.00, ingestion-plugins-05: a
    Web Reviews review read by the other method, or under the relayed key before its text prefix): its live key
    (``_stored_key``, so a re-keyed item's copy), one lookup per alias until one is found, only for a record whose own
    id is not stored; None when none is. Nothing is re-keyed: the stored item keeps its id. A failed lookup is logged
    and taken as not stored, as ``check_duplicate`` does."""
    aliases = raw_record.get('alias_ids')
    if not isinstance(aliases, list):
        return None
    for alias in aliases:
        if not isinstance(alias, str) or not alias:
            continue
        try:
            key = _stored_key(source_platform, generate_deterministic_id(source_platform, alias), scope)
        except (ClientError, BotoCoreError) as error:
            logger.warning(f"Duplicate check failed: {error}")
            continue
        if key is not None:
            return key
    return None


def _link_alias_archive(raw_record: dict, key: dict[str, str], scope: WorkspaceScope | None) -> None:
    """(8.00.00, ingestion-plugins-05) A copy skipped because its item is stored under one of its ``alias_ids`` was
    archived under its OWN stem, which no item names: that folder joins the stored item's (``key``)
    ``also_archived_as`` (shared/raw_archive_links.py ``link_alias_archive``), one conditional write that never creates
    the item, so an erasure of the item deletes it too. Nothing for a copy that is not a per-item archive of the
    record's id under the item's scope's raw root. Best effort, as ``_link_other_archive``."""
    try:
        outcome = link_alias_archive(table_view(scope, feedback_table), raw_record.get('s3_raw_uri'), key,
                                     os.environ.get('RAW_DATA_BUCKET', ''), raw_record.get('id'))
    except (ClientError, BotoCoreError) as error:
        logger.warning('An alias copy\'s archive folder was not linked to its stored item',
                       extra={'error_type': type(error).__name__})
        count_metric('AliasArchiveNotLinked')
        return
    if outcome == 'linked':
        count_metric('AliasArchiveLinked')
    elif outcome == 'past_the_cap':
        count_metric('ArchiveFoldersPastTheCap')
    if outcome in ('linked', 'past_the_cap'):
        # a re-key copy's new link is written onto its original too, until the scope's re-key is done
        mirror_quietly(feedback_table, scope, key, aggregates=aggregates_table)

def _link_skipped(raw_record: dict, scope: WorkspaceScope | None) -> None:
    """(Follow-up d) Every way a record ends "skipped, duplicate" links its upload file: the duplicate check, a result
    the idempotency layer answers from the record's first copy within its hour (``_processed``: every replayed
    outcome, and an old record's ``None``), and a put lost to a concurrent first ingest (``_after_lost_put``). Not
    for a record that refreshes its item (an issue, a CSV correction: the correction keeps its earlier file itself)."""
    if _refreshable(raw_record):
        return
    key = _linked_key(raw_record.get('source_platform', 'unknown'), feedback_id_of(raw_record), scope)
    _link_reupload(raw_record, key, scope)
    mirror_quietly(feedback_table, scope, key, aggregates=aggregates_table)


def _link_reupload(raw_record: dict, key: dict, scope: WorkspaceScope | None) -> None:
    """(Follow-up d) A skipped duplicate that came in another upload file: that file's URI joins the stored item's
    ``also_in_files`` (shared/raw_file_links.py), one conditional write, so an erasure of the item lists it. Nothing
    for a record naming no upload file of the item's scope; a refused condition (linked already, the item's own
    file) adds nothing, and one refused because the set is full marks the item ``linked_files_more`` instead (a
    second conditional write, once), so its erasure reviews its upload folders. Best effort: a failed write is
    logged, and the record is still a duplicate."""
    try:
        _link_file(raw_record.get('s3_raw_uri'), key, scope)
    except ClientError:
        logger.warning('An upload file was not linked to its stored item', extra={'error_type': 'ClientError'})
    except BotoCoreError as error:
        logger.warning('An upload file was not linked to its stored item', extra={'error_type': type(error).__name__})
    _link_other_archive(raw_record, key, scope)


def _link_other_archive(raw_record: dict, key: dict, scope: WorkspaceScope | None) -> None:
    """(8.00.00, G94) A record received again on another day archived its copy in a new date folder: that folder joins
    the stored item's ``also_archived_on`` (shared/raw_archive_links.py), one conditional write, so an erasure deletes
    it with the item. Nothing for a record whose copy is not the item's own per-item archive (an upload file, another
    stem). Best effort, as the upload file's link: a failed write is logged and counted, the record handled all the
    same (the folder is then reached by a whole-source erasure only, as before)."""
    try:
        outcome = link_archive(table_view(scope, feedback_table), raw_record.get('s3_raw_uri'), key,
                               os.environ.get('RAW_DATA_BUCKET', ''), raw_record.get('id'))
    except (ClientError, BotoCoreError) as error:
        logger.warning('An archive folder was not linked to its stored item',
                       extra={'error_type': type(error).__name__})
        count_metric('ArchiveFolderNotLinked')
        return
    if outcome == 'linked':
        count_metric('ArchiveFolderLinked')
    elif outcome == 'past_the_cap':
        count_metric('ArchiveFoldersPastTheCap')


def _link_file(uri: object, key: dict, scope: WorkspaceScope | None) -> None:
    """``uri`` joins the stored item's (``key``) ``also_in_files`` when it is an upload file of the item's scope: one
    conditional write, never creating the item; a refused condition (no item, linked already, its own file) adds
    nothing, one refused because the set is full marks the item ``linked_files_more`` (a second conditional write,
    once). Any other failure raises (``ClientError``, ``BotoCoreError``)."""
    # (7.204.00: the write is shared/csv_links.py's, which the DLQ redrive runs too)
    outcome = link_file(table_view(scope, feedback_table), uri, key, os.environ.get('RAW_DATA_BUCKET', ''))
    if outcome == LINKED:
        count_metric('UploadFileLinked')
    elif outcome == PAST_THE_CAP:
        count_metric('UploadFilesPastTheCap')


def _link_batch(raw_record: dict, scope: WorkspaceScope | None) -> dict:
    """(7.183.00, shared/csv_links.py) A ``csv_links`` message: each id's stored item links the batch's file, the key
    derived here (``scope``: the workspace the message names; the source and the id, as ``process_feedback`` keys a
    row), never read from the message. Every id is tried; any write that failed (not a refused condition) fails the
    record after the rest (``LinkBatchError``), so SQS delivers the batch again. A malformed batch is rejected
    (``MessageRejectedError``: the dead-letter queue)."""
    try:
        batch = validate_link_batch(raw_record)
    except MessageValidationError as error:
        count_metric("ValidationFailures")
        raise MessageRejectedError(CSV_LINKS, 'batch', error.errors) from error
    def failed_write(error: Exception) -> None:
        logger.warning('An upload file was not linked to its stored item', extra={'error_type': type(error).__name__})

    counts = link_batch(batch, scope, table_view(scope, feedback_table), os.environ.get('RAW_DATA_BUCKET', ''),
                        failed_write)
    for _ in range(counts.linked):
        count_metric('UploadFileLinked')
    for _ in range(counts.past_the_cap):
        count_metric('UploadFilesPastTheCap')
    if counts.failed:
        raise LinkBatchError(counts.failed, len(batch.ids))
    return {"status": "linked", "ids": len(batch.ids)}


@tracer.capture_method
def process_feedback(raw_record: dict, scope: WorkspaceScope | None = None) -> dict | None:
    """
    Process a single feedback record (``scope``: the workspace its message names, None deployment-wide).

    Idempotency protection lives in the caller, _process_feedback_idempotent,
    keyed on source_platform + source_id (+ a content fingerprint for issue-tracker
    records, + the workspace) so the same copy of a feedback item is not processed twice, even
    across SQS retries (7.604.00: but again after its item's removal, when the erased-item rule lets the copy write it:
    ``_processed``). Returns the new item to write, or None when the id is
    already stored (skipped, or — for an issue — refreshed in place).
    """
    now = datetime.now(UTC)
    # The item's key names its source alone (8.00.00, G22/G23: shared/feedback_partitions.py ``item_key``).
    source_platform = raw_record.get('source_platform', 'unknown')
    feedback_id = feedback_id_of(raw_record)

    # Check for an existing item before expensive Comprehend/Translate/Bedrock
    # processing, under its key (or, until the scope's re-key is done, its old one).
    # An issue-tracker item is refreshed in place instead of skipped.
    if _handled_as_existing(raw_record, source_platform, feedback_id, scope):
        return None
    return build_feedback_item(raw_record, feedback_id, now, scope)


def feedback_id_of(raw_record: dict) -> str:
    """The record's deterministic feedback id (source id, else a content signature)."""
    return generate_deterministic_id(
        raw_record.get('source_platform', 'unknown'), raw_record.get('id', ''),
        raw_record.get('text', ''), raw_record.get('created_at', ''), raw_record.get('url', ''))


def build_feedback_item(raw_record: dict, feedback_id: str, now: datetime, scope: WorkspaceScope | None = None) -> dict:
    """Enrich ``raw_record`` and build the item to store, under its source's PII policy: keyed in ``scope``'s
    workspace for a message of one (shared/feedback_partitions.py), deployment-wide otherwise."""
    now_iso = now.isoformat()
    date_str = now.strftime('%Y-%m-%d')
    source_platform = raw_record.get('source_platform', 'unknown')
    # One rule for a missing, null or empty channel, the one a CSV correction applies (shared/csv_updates.py): it
    # is 'unknown', so every item has a channel and a gsi5 partition.
    source_channel = raw_record.get('source_channel') or 'unknown'
    original_text = raw_record.get('text', '')

    # Same enrichment path as the category-reprocess worker's raw mode. The steps
    # are looked up at call time, so this module's functions stay the seam.
    categories_config = get_categories_config(scope)
    enrichment, pending = _enrichment_or_pending(raw_record, scope, categories_config)
    enriched = enrichment.attributes
    llm_result = enrichment.llm_result
    category = enriched['category']
    urgency = enriched['urgency']
    sentiment_score = enriched['sentiment_score']

    # Build DynamoDB item with GSI keys
    item = {
        # Primary key: the source alone, never the brand (8.00.00, G22/G23; shared/feedback_partitions.py)
        **item_key(scope, source_platform, feedback_id),

        # GSI1: Query by date
        'gsi1pk': date_partition(scope, date_str),
        'gsi1sk': f"{now_iso}#{feedback_id}",

        # GSI2: Query by category; GSI3: Query urgent items (a pending item has neither: no category, no urgency)
        **({} if pending else {
            'gsi2pk': category_partition(scope, category),
            'gsi2sk': f"{sentiment_score}#{now_iso}",
            'gsi3pk': urgency_partition(scope, urgency),
            'gsi3sk': now_iso,
        }),
        # (8.00.00) Stored on an outage's last receive, waiting for its enrichment (shared/enrichment_pending.py)
        ENRICHMENT_FIELD: PENDING if pending else None,

        # GSI4: by feedback id; GSI5: by channel (sort key gsi1sk). Their own partition attributes, so a
        # workspace's id or channel is never found by another workspace's (or the deployment's) read.
        FEEDBACK_ID_INDEX_PARTITION: feedback_id_partition(scope, feedback_id),
        CHANNEL_INDEX_PARTITION: channel_partition(scope, source_channel),

        # Data fields
        'feedback_id': feedback_id,
        'source_id': raw_record.get('id', ''),
        # The identifier the source's own export carried, when it is not usable
        # as the item id because it is only unique within one file (CSV upload).
        # Optional: absent for every other source, and left out of the item
        # entirely by the "Remove None values" comprehension at the end of this
        # function — keep that step if this block is refactored, or sources that
        # send no identifier start writing null attributes.
        'csv_row_id': raw_record.get('csv_row_id'),
        # A `csv-row-v2` row's dataset and content digest (shared/csv_datasets.py), compared
        # by the next upload of that dataset. Absent (None-stripped) for every other row.
        'csv_dataset': raw_record.get('csv_dataset'),
        'csv_content_hash': raw_record.get('csv_content_hash'),
        'source_platform': source_platform,
        'source_channel': source_channel,
        # Ingestion-path provenance (e.g. 'manual', 'csv_upload', 'json_upload').
        # Optional: sources that don't send it omit the field via None-stripping.
        'ingestion_method': raw_record.get('ingestion_method'),
        # (8.00.00, G93) An S3 import row's run and kept original file (shared/ingest_schemas.py); absent elsewhere.
        'import_run_id': raw_record.get('import_run_id'),
        'import_file_uri': raw_record.get('import_file_uri'),
        'source_url': raw_record.get('url'),
        # The label the item is filed under: the message's brand deployment-wide, the workspace's own in one (or
        # none; shared/workspace_brand.py), else the source, as before.
        'brand_name': _brand_label(raw_record, scope) or source_platform,
        'source_created_at': raw_record.get('created_at'),
        'ingested_at': raw_record.get('ingested_at'),
        'processed_at': now_iso,
        'date': date_str,

        'original_text': original_text,
        'rating': Decimal(str(raw_record['rating'])) if raw_record.get('rating') is not None else None,
        # Where the immutable raw object lives (raw/{source}/{y}/{m}/{d}/{id}/{sha16}.json),
        # so a raw-mode category reprocess can re-run enrichment from it. A message that
        # came with `raw_data` inline (the producer's archive write failed) is archived
        # here once (shared/raw_fallback.py, policy-gated). Absent (None-stripped below)
        # when there is still no copy.
        's3_raw_uri': raw_record.get('s3_raw_uri') or archive_inline_raw(raw_record, now, scope),
        # Issue-tracker fields (github_issues): version, labels, component, error
        # signature… computed by the plugin, validated by schemas.IssueAttributes,
        # read by GET /metrics/github and the /feedback version/label filters.
        # Absent (None-stripped) for every other source.
        'issue_attributes': raw_record.get('issue_attributes'),

        # category, sentiment, urgency, persona, language/translation
        **enriched,

        # How this item was made (TENETS.md D2): pipeline version, `llm` or `defaults` (the model
        # call failed and the fallback values are stored), the model that answered, the prompt version.
        **provenance('defaults' if enrichment.llm_failed else 'llm',
                     llm_metadata=llm_result.get('metadata', {}), at=now_iso),
        # No `ttl`: customer feedback is never deleted (the table's TTL is disabled).

        # Producer fields (None-stripped below when the source sent none).
        'author': raw_record.get('author'),
        'title': raw_record.get('title'),
        'metadata': raw_record.get('metadata') or None,
        # (8.00.00, G121) Its texts still owe the entity model's check (shared/pii_check.py); None-stripped otherwise.
        'pii_check': raw_record.get('pii_check'),
        # (8.00.00) And since when: the window whose Silver versions its passing recheck has redacted too.
        PII_PENDING_SINCE_FIELD: now_iso if is_pending(raw_record) else None,
        **classification_attributes(raw_record, categories_config, enrichment, scope),
    }

    # Remove None values
    built = {k: v for k, v in item.items() if v is not None}
    # GSI6: by the day the review was written (shared/review_date_index.py), from the stored dates and id.
    built.update(item_index_keys(built, scope))
    # The heuristic band (shared/usefulness.py): read off the customer's own text and
    # the enrichment, BEFORE the storage policy may reduce the text to its summary.
    built[USEFULNESS_FIELD] = item_usefulness(built)
    return apply_storage_policy(built, pii_policy_for(raw_record, scope))


def _enrichment_or_pending(raw_record: dict, scope: WorkspaceScope | None,
                           categories_config: list) -> tuple[Enrichment, bool]:
    """The record's enrichment, and False; or, when an outage stops it on the record's last receive (8.00.00, G177),
    an enrichment holding nothing the enrichment decides, and True: the item is stored pending, never sent to the
    DLQ. Any other failure, and an outage on an earlier receive, raises as before (SQS retries the record)."""
    try:
        return run_enrichment(raw_record, _enrichment_steps(scope), PRIMARY_LANGUAGE, categories_config), False
    except Exception as error:
        cause = outage_cause(error)
        if cause is None or not last_receive(_RECEIVE_COUNT.get(), MAX_RECEIVE_COUNT) \
                or not _enrichable_later(raw_record, scope):
            raise
        logger.warning(f"Enrichment outage ({cause}) on the last receive of "
                       f"{raw_record.get('source_platform', 'unknown')}/{raw_record.get('id', 'unknown')}: stored pending")
        count_metric("FeedbackStoredUnenriched")
        return Enrichment(attributes=dict.fromkeys(UNENRICHED_FIELDS),
                          llm_result={'insights': {}, 'metadata': {'error': cause}}), True




def _enrichable_later(raw_record: dict, scope: WorkspaceScope | None) -> bool:
    """Whether the re-enrich pass (jobs/category_reprocess/pending.py) will have the record's text to enrich it from:
    always, but for a ``summary_only`` source with no raw copy linked, whose stored text would only be a placeholder.
    That record raises as before (SQS, then the DLQ, which keeps the message for a redrive): stored pending, its words
    would be lost for good (8.00.00, G177)."""
    return bool(raw_record.get('s3_raw_uri')) or pii_policy_for(raw_record, scope) != PII_SUMMARY_ONLY


def pii_policy_for(raw_record: dict, scope: WorkspaceScope | None = None) -> str:
    """The PII policy ingestion applied; the source profile's (``scope``'s workspace's for a message of one, the
    deployment's without one) when the message does not say.

    FAILS CLOSED on the second branch: a message that carries no
    ``pii_policy_applied`` and whose source profile cannot be read raises
    ``SourceProfilesUnavailable``, so SQS retries it instead of storing it under
    the allow default.
    """
    applied = raw_record.get('pii_policy_applied')
    if isinstance(applied, str) and applied:
        return applied
    settings = source_settings(scope)
    if _sources_failed(scope):
        raise SourceProfilesUnavailable
    # A source without a profile takes the scope's stored default, else its legacy one (a workspace's redacts:
    # privacy by default, shared/source_profiles.py).
    return profile_for(settings.profiles, raw_record.get('source_platform', 'unknown'),
                       default_pii=settings.default_pii, workspace=scope is not None)['pii']


def apply_storage_policy(item: dict, pii_policy: str) -> dict:
    """``item`` as stored under ``pii_policy``: tagged with it, and reduced for summary-only."""
    if pii_policy == PII_ALLOW:
        return item
    stored = {**item, 'pii_policy': pii_policy}
    if pii_policy != PII_SUMMARY_ONLY:
        return stored
    for field in SUMMARY_ONLY_DROPPED_FIELDS:
        stored.pop(field, None)
    stored['original_text'] = item.get('problem_summary') or WITHHELD_TEXT
    return stored


def classification_attributes(raw_record: dict, categories_config: list, enrichment: Enrichment,
                              scope: WorkspaceScope | None = None) -> dict:
    """``dimensions``, ``dimension_sources`` and ``tags`` (None when empty) for a new review.

    Order per key: the message (its ``dimensions``, then ``metadata`` entries keyed by
    a dimension key), the source profile's defaults, the category's
    configured product, then the model (``shared.feedback_dimensions``); the dimensions and the profile are
    ``scope``'s workspace's for a message of one.
    """
    profile = source_profile(raw_record.get('source_platform', 'unknown'), scope)
    dimensions, sources = resolve_item_dimensions(
        get_dimensions_config(scope),
        message=raw_record.get('dimensions'),
        metadata=raw_record.get('metadata'),
        profile_defaults=profile.get('dimension_defaults'),
        product=category_product(categories_config, enrichment.attributes.get('category')),
        ai=enrichment.ai_dimensions,
    )
    tags = merged_tags(raw_record.get('tags'), profile.get('tags'))
    return {
        'dimensions': dimensions or None,
        'dimension_sources': sources or None,
        'tags': tags or None,
    }


def write_to_dynamodb(item: dict, scope: WorkspaceScope | None = None) -> bool:
    """Write a NEW processed feedback item; False when the item is already stored.

    Conditional, never an overwrite: a concurrent first ingest, a reprocessed message (``_processed``) or an item a
    record from before 7.604.00 replays (its idempotency store held the item; since 7.604.00 it holds the outcome only)
    must not clobber an in-place source refresh or a person's correction made since. An item of a
    workspace (``scope``) is written through it: every partition it carries must be the workspace's.
    """
    try:
        table_view(scope,feedback_table).put_item(item, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as e:
        if not is_conditional_check_failure(e):
            raise
        logger.info(f"Feedback {item['feedback_id']} is already stored; not overwritten")
        return False
    logger.info(f"Wrote feedback {item['feedback_id']} to DynamoDB")
    return True


class RadarTableUnavailableError(Exception):
    """A Radar source's review arrived but ``RADAR_TABLE`` is not configured; SQS retries it.

    Never "store it in voc-feedback instead": that is exactly the leak the
    separate table prevents.
    """


#: Whether a workspace's Radar takes its own brands' reviews (Radar's brand claims, R1). On since R2, which lets
#: retention and erasure reach them (jobs/retention: a person's erasure, a window, a workspace's own job). Off, every
#: stamped message from a workspace's scrapers, app connectors, review pages or uploads is refused here before any
#: read (retried, then dead-lettered).
WORKSPACE_RADAR_REVIEWS: bool = True


class WorkspaceRadarRefusedError(Exception):
    """A workspace's message stamped with a Radar brand (``radar_brand_key``) while ``WORKSPACE_RADAR_REVIEWS`` is off;
    the record fails (SQS → DLQ after its retries), stored nowhere: neither in the deployment's voc-radar nor as the
    workspace's own feedback (which would count the brand its scraper or connector tracks as its own)."""


def radar_brand_for(raw_record: dict, scope: WorkspaceScope | None) -> str | None:
    """The tracked brand's label when the record belongs to ``scope``'s Radar (the deployment's without one), else
    None.

    A record stamped with ``radar_brand_key`` (its scraper / connector / upload names a
    Radar brand) resolves the key through ``scope``'s own effective brands, its brand list and its own source
    profiles (``shared.radar_routing``); a key ``scope`` does not hold (another workspace's, the deployment's for a
    workspace, or one that exists nowhere: the same unknown key) or an unreadable list RAISES, so SQS retries and
    then dead-letters it, nothing written. Otherwise, for the deployment, the legacy path: the record's source
    profile names the brand; a workspace's unstamped record is its own feedback (a workspace's profiles name no
    Radar brand: its sources stamp one, 7.339.00).

    FAILS CLOSED: with ``scope``'s source profiles unreadable, no record is stored at
    all (``SourceProfilesUnavailable``, SQS retries), because "not a Radar
    source" cannot be proven and a guess would put another brand's review in
    our own numbers.
    """
    key = raw_record.get('radar_brand_key')
    if scope is not None and not key:
        return None
    profiles: list[Any] = source_settings(scope).profiles
    if _sources_failed(scope):
        raise SourceProfilesUnavailable
    if key:
        if radar_table is None:
            raise RadarTableUnavailableError('RADAR_TABLE is not configured for a Radar brand')
        return radar_brand_labels.label(radar_table, profiles, str(key), workspace=scope)
    # The Radar brand only: no PII is read here, so the stored default is not needed.
    brand = profile_for(profiles, raw_record.get('source_platform', 'unknown'), default_pii=None).get('radar_brand')
    return brand if isinstance(brand, str) and brand else None


def process_radar_record(raw_record: dict, brand_label: str, scope: WorkspaceScope | None) -> dict:
    """Enrich a Radar source's review exactly like ours and store it in ``scope``'s Radar (voc-radar, the
    workspace's keys with one) only."""
    if radar_table is None:
        raise RadarTableUnavailableError('RADAR_TABLE is not configured for a Radar source')
    brand = brand_key(brand_label)
    feedback_id = feedback_id_of(raw_record)
    stub = {'source_platform': raw_record.get('source_platform'), 'feedback_id': feedback_id}
    refused = _erased_check(raw_record, stub, scope).refused
    if refused is not None:   # (7.604.00) an erased Radar review is never enriched nor stored again either
        return {**refused, "radar": True}
    stored = False
    if not radar_store.is_stored(radar_table, brand, feedback_id, workspace=scope):
        # Enriched as the scope's own feedback is: its categories, dimensions, source profile (PII, tags) and an
        # inline raw copy under its own prefix; radar_item drops the feedback indexes and re-keys it for Radar.
        item = build_feedback_item(raw_record, feedback_id, datetime.now(UTC), scope)
        refused = _erased_check(raw_record, stub, scope).refused   # a removal during the enrichment
        if refused is not None:
            return {**refused, "radar": True}
        _refuse_pending_radar(item)
        stored = radar_store.store_item(radar_table, brand, radar_store.radar_item(
            item, brand, workspace=scope), workspace=scope)
    if not stored:
        count_metric("RadarDuplicatesSkipped")
        return {"status": "skipped", "reason": "duplicate", "radar": True}
    count_metric("RadarFeedbackProcessed")
    radar_changed.mark(scope)   # (the workspace's own Radar version, or the deployment's)
    return {"status": "success", "feedback_id": feedback_id, "radar": True}


class RadarItemPendingError(Exception):
    """A Radar review that still owes its name and address check or its enrichment (an outage): never stored, since
    neither the owed check (``_queue_recheck``) nor the re-enrich pass (``ENRICH_PENDING``) reads voc-radar. The record
    fails, SQS retries it, and its last receive leaves it in the DLQ for a redrive, so a stored Radar review is never
    left pattern-redacted only or unenriched for good (8.00.00 review)."""


def _refuse_pending_radar(item: dict) -> None:
    """Raise ``RadarItemPendingError`` (counted ``RadarPendingRefused``) for an item marked pending."""
    if is_pending(item) or is_enrichment_pending(item):
        count_metric("RadarPendingRefused")
        raise RadarItemPendingError('a Radar review still owes its PII check or its enrichment')


def _radar_result(raw_record: dict, scope: WorkspaceScope | None) -> dict | None:
    """The record's Radar outcome when ``scope``'s Radar claims it, else None (it goes to voc-feedback).

    A workspace's record is claimed only by its own stamp (``radar_brand_key``: its scraper, connector, page or
    upload named one of its own brands), never by the deployment's source profiles: a profile's ``radar_brand`` is
    the deployment's Radar setting, not the workspace's (its source_platform may also be a scraper name or a page's
    source id another workspace shares). With ``WORKSPACE_RADAR_REVIEWS`` on, the review goes to the workspace's own
    Radar and a key the workspace does not hold is refused as one that exists nowhere (``radar_brand_for``); off (an
    operator's hotfix), a stamped workspace message raises ``WorkspaceRadarRefusedError`` (counted).
    """
    if scope is not None and raw_record.get('radar_brand_key') and not WORKSPACE_RADAR_REVIEWS:
        count_metric("WorkspaceRadarRefused")
        raise WorkspaceRadarRefusedError("a workspace's Radar takes no reviews while WORKSPACE_RADAR_REVIEWS is off")
    radar_brand = radar_brand_for(raw_record, scope)
    if not radar_brand:
        return None
    return process_radar_record(raw_record, radar_brand, scope)


def _after_lost_put(raw_record: dict, processed_item: dict, scope: WorkspaceScope | None = None) -> dict:
    """The item appeared between the existence check and the put: refresh it or skip."""
    stored = (load_stored_item(processed_item['pk'], processed_item['sk'], scope)
              if _refreshable(raw_record) else None)
    if stored is None:
        count_metric("DuplicatesSkipped")
        _link_skipped(raw_record, scope)
        return {"status": "skipped", "reason": "duplicate"}
    return {"status": f"source_update_{_refresh(stored, raw_record, scope)}",
            "feedback_id": processed_item['feedback_id']}


def _refuse_invalid_workspace(raw_record: dict) -> MessageRejectedError:
    """A message whose ``workspace_id`` is there but is not a workspace id: logged deployment-wide (it names no
    workspace one could trust), metered, and returned as the rejection to raise (the DLQ path).

    The deployment-wide row says nothing of the record (no ``summarize_record``, not even its field names or text
    length): only its source, message id and the error, since the message was meant for a workspace."""
    source_platform = str(raw_record.get('source_platform', 'unknown')).replace('#', '_')[:MAX_SOURCE_PLATFORM_LENGTH]
    message_id = raw_record.get('id', 'unknown')
    errors = ['workspace_id: invalid_workspace']
    log_validation_failure(source_platform, message_id, errors, {})
    count_metric("ValidationFailures")
    count_metric("WorkspaceMessagesRefused")
    return MessageRejectedError(source_platform, str(message_id), errors)


def _drop_for_an_inactive_workspace(scope: WorkspaceScope) -> dict:
    """A message of a workspace that is not active (``deleting``, or no ``META``: being or already deleted): nothing
    is written, not even a log row, and the record SUCCEEDS, so SQS deletes the message.

    Acked as dropped, never failed: a failed record goes to the processing DLQ after its retries, and a redrive of
    that queue (an operator's routine fix for a bad batch) would bring the message back, and with it the workspace's
    feedback, once its hard delete had finished. Counted (``WorkspaceMessagesDropped``) and logged with the workspace
    id only, no content of the message."""
    logger.warning("Dropped a message of a workspace that is not active", extra={'workspace_id': scope.ws})
    count_metric("WorkspaceMessagesDropped")
    dropped_messages.mark(scope)
    return {"status": "dropped", "reason": "workspace_not_active"}


class DroppedPerWorkspace:
    """The messages a batch dropped, per workspace, added to each workspace's drop counter once per batch
    (shared/workspace_deletes.py ``count_dropped``: one UpdateItem of ``dropped`` alone, no read, so the hot path
    gains nothing and a burst of drops is one write per workspace per batch), so a cancel's audit row reports at least
    how many were lost. Only with the hard delete on (``WORKSPACE_HARD_DELETE``, as the job's): without it there is
    no counter. Best effort: a failed write is logged and counted (``WorkspaceDropsNotCounted``), never fails the
    batch, whose records are already acked."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counts: dict[str, int] = {}

    def mark(self, scope: WorkspaceScope) -> None:
        with self._lock:
            self._counts[scope.ws] = self._counts.get(scope.ws, 0) + 1

    def flush(self, table: object) -> None:
        with self._lock:
            counts, self._counts = self._counts, {}
        if not workspace_deletes.hard_delete_enabled():
            return
        for ws, dropped in sorted(counts.items()):
            try:
                workspace_deletes.count_dropped(table, ws, dropped)
            except (ClientError, BotoCoreError) as error:
                logger.warning("Could not count the dropped messages on the workspace's drop counter",
                               extra={'workspace_id': ws, 'error_type': type(error).__name__})
                count_metric("WorkspaceDropsNotCounted")


# Marked by every record dropped for a workspace that is not active; flushed once per batch.
dropped_messages = DroppedPerWorkspace()


def message_idempotency_key(raw_record: dict, scope: WorkspaceScope | None) -> str:
    """``idempotency_key_for`` the record, inside its workspace (``WS#{ws}#…``) for a message of one, so the same
    source item queued in two workspaces is processed in each (a ``source_platform`` holds no ``#``, so no
    deployment-wide key starts ``WS#``)."""
    key = idempotency_key_for(raw_record)
    return key if scope is None else scope.key(key)


def record_handler(record: SQSRecord) -> dict:
    """One SQS record, under the model profile its (authenticated) importer stamped on it.

    The field is removed before anything else reads the record, so it never reaches
    the idempotency key or the stored item (shared/model_profile.py).
    """
    raw_record = json.loads(record.body)
    # (7.604.00) SQS's own queued time, for the erased-item rule (``_erased_check``): this thread's record only
    attributes = record.raw_event.get('attributes') or {}
    sent = _SQS_SENT.set(str(attributes.get('SentTimestamp') or '') or None)
    received = _RECEIVE_COUNT.set(receive_count(attributes))
    # (8.00.00, G107) the delivery as SQS gave it, so a deleting workspace's message can be held as it came
    delivery = _SQS_DELIVERY.set(held_messages.held_message(getattr(record, 'message_id', None), _SQS_SENT.get(),
                                                            getattr(record, 'body', None)))
    try:
        return _handled(raw_record)
    finally:
        _SQS_DELIVERY.reset(delivery)
        _RECEIVE_COUNT.reset(received)
        _SQS_SENT.reset(sent)


def _handled(raw_record: Any) -> dict:
    """``record_handler``'s body, its record's SQS time set."""
    profile = profile_from_payload(raw_record)
    if isinstance(raw_record, dict):
        raw_record.pop(PAYLOAD_KEY, None)
    # A form's test response (docs/feedback-forms.md "Test mode") is never queued; one that arrives anyway is dropped
    # here, before validation, enrichment and storage, so no metric, NPS or dashboard can ever count it.
    if is_test_message(raw_record):
        logger.warning("Test response dropped: test responses are never processed")
        count_metric("TestResponseDropped")
        return {"status": "skipped", "reason": "test response"}
    with model_profile_scope(profile):
        return _process_record(raw_record)


def is_test_message(raw_record: object) -> bool:
    """A message marked ``is_test`` (on the message or in its metadata): a form's test response."""
    if not isinstance(raw_record, dict):
        return False
    metadata = raw_record.get('metadata')
    return raw_record.get('is_test') is True or (isinstance(metadata, dict) and metadata.get('is_test') is True)


def _active_scope(raw_record: dict) -> tuple[WorkspaceScope | None, dict | None]:
    """The workspace the message names (docs/multi-workspace.md), and the answer that drops it when that workspace is
    not active (else None). One that names none is processed deployment-wide as before; a ``workspace_id`` that is not
    a workspace id is rejected, never processed deployment-wide instead (the schema refuses a malformed string too;
    this also catches an explicit null, which the schema would read as "none")."""
    refused, scope = message_scope(raw_record)
    if refused:
        logger.warning(f"Workspace refused for {raw_record.get('source_platform', 'unknown')}/"
                       f"{raw_record.get('id', 'unknown')}: not a workspace id")
        raise _refuse_invalid_workspace(raw_record)
    if scope is not None and not workspace_active(scope):
        return scope, _hold_or_drop(scope)
    return scope, None


#: (8.00.00, G107) What a hold answers for the record: SQS deletes the message, its copy kept in the workspace.
HELD_ANSWER: Final = {"status": "held", "reason": "workspace_deleting"}


def _hold_or_drop(scope: WorkspaceScope) -> dict | None:
    """A message of a workspace that is not active (8.00.00, G107; shared/held_messages.py): held while its delete can
    still be cancelled, so a cancel replays it; dropped as before (``_drop_for_an_inactive_workspace``) once the delete
    has begun (its sweeps remove what it holds), with no delete at all, with the hard delete off, for a delivery that
    cannot be keyed or a body too large to hold. None when the workspace reads active again when asked afresh (a
    cancel this container's cached status has not seen yet): the message is then processed as any other. A failed
    write or read raises, so SQS retries the record, never a guess."""
    delivery = _SQS_DELIVERY.get()
    if delivery is None or not workspace_deletes.hard_delete_enabled():
        return _drop_for_an_inactive_workspace(scope)
    outcome = held_messages.hold_message(workspaces_table, scope, delivery, workspace_deletes.job_key(scope.ws),
                                         datetime.now(UTC))
    if outcome in (held_messages.HELD, held_messages.ALREADY_HELD):
        logger.info("Held a message of a workspace whose delete can still be cancelled",
                    extra={'workspace_id': scope.ws})
        count_metric("WorkspaceMessagesHeld")
        return dict(HELD_ANSWER)
    # Not held (a body too large to hold, a delete no longer cancellable): asked afresh first, so a cancel this
    # container's cached status has not seen yet loses no message.
    if workspace_status(workspaces_table, scope) == ACTIVE:
        return None
    if outcome == held_messages.TOO_LARGE:
        count_metric("WorkspaceMessagesTooLargeToHold")
    return _drop_for_an_inactive_workspace(scope)


def _process_record(raw_record: dict) -> dict:
    """
    Process a single SQS record with idempotency protection.

    Uses ``idempotency_key_for`` (source_platform + id, plus a content fingerprint
    for issue-tracker records) as the idempotency key, so the same copy is not
    processed twice, even on SQS retries, while a newer copy of an issue is (7.604.00: nor its re-import after a
    removal the erased-item rule lets it write over, ``_processed``).

    If Bedrock is throttled after retries, raises exception to keep message in queue.
    SQS visibility timeout will make it available for retry later.
    """
    source_platform = raw_record.get('source_platform', 'unknown')
    source_id = raw_record.get('id', 'unknown')
    scope, dropped = _active_scope(raw_record)
    if dropped is not None:
        return dropped
    if CSV_LINKS in raw_record:
        return _link_batch(raw_record, scope)
    if PII_RECHECK in raw_record:
        return _pii_recheck(raw_record, scope)

    # Validate the message before processing
    validated_record, validation_errors = validate_sqs_message(raw_record, scope)
    if validation_errors or validated_record is None:
        logger.warning(f"Validation failed for {source_platform}/{source_id}: {validation_errors}")
        # Raise, do not return (issue #249): the BatchProcessor turns a raise into
        # a batchItemFailure, so SQS keeps the message and — after the queue's
        # maxReceiveCount — moves it to the processing DLQ, where a rejected
        # message can be inspected and re-driven once its producer or the schema
        # is fixed. Returning "skipped" deleted it, i.e. validation discarded
        # exactly the messages it existed to catch.
        raise MessageRejectedError(source_platform, source_id, validation_errors or ['message did not validate'])

    # Use validated record for processing; a message whose name and address check is owed is read again first.
    raw_record = _with_owed_check(validated_record, scope)

    # Create idempotency key from source + id (+ a content fingerprint for issues,
    # so a genuinely newer copy is not answered by the first copy's record).
    idempotency_key = message_idempotency_key(raw_record, scope)

    logger.info(f"Processing feedback from {source_platform}/{source_id}")

    try:
        # A Radar source (another brand, docs/radar.md) never reaches voc-feedback.
        radar_result = _radar_result(raw_record, scope)
        if radar_result is not None:
            return radar_result

        # Use idempotent wrapper if configured (7.604.00: it runs the write too and stores the outcome only)
        return _processed(raw_record, idempotency_key, scope)

    except ReimportBehindInProgressError:
        # (7.604.00) a re-import of a removed item behind another copy's in-progress record: retried by SQS
        logger.info(f"Idempotency: {idempotency_key} in progress behind a removal, message will be retried")
        count_metric("ErasedReimportRetried")
        raise

    except IdempotencyAlreadyInProgressError:
        # Another Lambda is processing this same record - skip
        logger.info(f"Idempotency: {idempotency_key} already in progress, skipping")
        count_metric("IdempotencySkipped")
        return {"status": "skipped", "reason": "idempotency_in_progress"}

    except BedrockThrottlingError as e:
        # Re-raise to fail this record - SQS will retry after visibility timeout
        logger.warning(f"Bedrock throttled for {source_platform}, message will be retried by SQS")
        count_metric("BedrockThrottleRetry")
        log_processing_error(source_platform, source_id, e, scope)
        raise

    except NoModelAvailable as e:
        # A refusal reaching here is a bug: the data path is never refused by the check (enrichment's call walks the
        # models it passes first and every other after; pinned: test_model_check_data_path.py). Kept as a retry, so the
        # record stays in SQS, then the processing DLQ, never acked unenriched.
        logger.warning(f"Model check refused {source_platform}/{source_id}: {NO_MODEL} "
                       "SQS retries it, then the processing DLQ keeps it.")
        log_processing_error(source_platform, source_id, e, scope)
        raise

    except Exception as e:
        # Log unexpected errors for visibility
        logger.exception(f"Unexpected error processing {source_platform}/{source_id}: {e}")
        log_processing_error(source_platform, source_id, e, scope)
        raise


#: The one key of the map a Decimal is saved as in the idempotency store (``_RESULT_SERIALIZER``). None of the
#: processor's own attributes is named so; a one-key map copied from a source's payload could be, and a replay would
#: then read that map as a Decimal when its text spells one, or fail the replayed record (``Decimal`` refuses other
#: text) and leave it to SQS's retry (a replayed record only, within its hour).
_DECIMAL_TAG: Final = '__decimal__'


class _TaggedNumbers(Encoder):
    """Powertools' JSON encoder, but a Decimal becomes ``{_DECIMAL_TAG: its text}`` rather than bare text."""

    def default(self, obj: Any) -> Any:
        return {_DECIMAL_TAG: str(obj)} if isinstance(obj, Decimal) else super().default(obj)


def _tagged_numbers(value: dict) -> dict:
    """``value`` with each Decimal, at any depth, as its tag: what the store's JSON keeps exactly."""
    tagged: dict = json.loads(json.dumps(value, cls=_TaggedNumbers))
    return tagged


def _number_of(mapping: dict) -> Any:
    """A tag's Decimal, or the map as it was (``json``'s ``object_hook``, which meets every map once)."""
    if len(mapping) == 1 and isinstance(mapping.get(_DECIMAL_TAG), str):
        return Decimal(mapping[_DECIMAL_TAG])
    return mapping


def _restored_numbers(value: dict) -> dict:
    """The inverse of ``_tagged_numbers``: each tag a Decimal again, everything else as it was."""
    restored: dict = json.loads(json.dumps(value), object_hook=_number_of)
    return restored


#: How a processed item is saved in the idempotency store and read back on a replay (from a user's report and patch,
#: #600). Powertools' own JSON ``Encoder`` writes a Decimal as text, so without this a replay (the same rows imported
#: again into the same source and dataset within the store's hour, after the first copies were erased) returned every
#: number as a string, and ``write_to_dynamodb`` stored ``sentiment_score``, ``rating`` and the rest as S, which the
#: aggregator's arrival transaction refused. A replayed item now holds every attribute in the first copy's type.
#: A record saved before this (an hour at most) still replays as before.
_RESULT_SERIALIZER: Final = CustomDictSerializer(to_dict=_tagged_numbers, from_dict=_restored_numbers)


def _processed(raw_record: dict, idempotency_key: str, scope: WorkspaceScope | None) -> dict:
    """The record processed and written, its outcome: through the idempotent wrapper when one is configured. A record
    a release before 7.604.00 stored answers with the item (or None): written as then (``_write_processed``), unless
    its item was removed meanwhile (below).

    The erased-item rule (``_erased_check``) is read first, outside the wrapper: an item it refuses is never enriched
    (its text sent to no model) and the refusal is never stored as the record's outcome, so a re-import the rule lets
    through within the record's hour is not answered "erased". It is read again before the put (a removal during the
    enrichment); a refusal there leaves the wrapper as ``_ErasedMeanwhile``, so Powertools drops the record. A replay
    of an outcome stored before the item's removal, for a message the rule lets through, is processed again (the put
    is conditional: one item at most), as is a record a release before stored (its item, or None); and one that meets
    another copy's in-progress record is retried (``ReimportBehindInProgressError``), never acked: that copy may be a
    message queued before the removal, refused at its put, and this one the re-import the rule lets through."""
    check = _erased_check(raw_record, {'source_platform': raw_record.get('source_platform'),
                                       'feedback_id': feedback_id_of(raw_record)}, scope)
    if check.refused is not None:
        return check.refused
    try:
        if not (persistence_layer and idempotency_config):
            return _process_and_write(raw_record, scope)
        ran: list[bool] = []
        try:
            answer = _process_feedback_idempotent(
                raw_record=raw_record,
                idempotency_key=idempotency_key,
                persistence_store=persistence_layer,
                config=idempotency_config,
                scope=scope,
                ran=ran,
            )
        except IdempotencyAlreadyInProgressError:
            if check.tombstone:
                raise ReimportBehindInProgressError(idempotency_key) from None
            raise
        if not ran and check.tombstone:
            # a stored answer and a removed item this message may write again (a re-import after a whole-source erase
            # or a retention window): processed again, outside the wrapper
            return _process_and_write(raw_record, scope)
        if answer is None or _stored_item(answer):
            return _write_processed(raw_record, answer, scope)
    except _ErasedMeanwhile as erased:
        return erased.outcome
    if not ran:
        # answered from the store (a redelivery, or the same row in another upload file within the hour: the key
        # names no file): the item is not written again, but this copy's upload file still joins it, so an erasure
        # lists that file too (follow-up d; a no-op for a refreshable record, and a conditional write that never
        # makes an item, so none comes back after an erasure)
        count_metric("IdempotencyReplayed")
        _link_skipped(raw_record, scope)
    return answer


def _stored_item(answer: object) -> bool:
    """Whether an idempotency record's result is a processed item (a release before 7.604.00 stored it), not an
    outcome (``_write_processed``'s ``{status, ...}``)."""
    return isinstance(answer, dict) and 'pk' in answer


def _write_processed(raw_record: dict, processed_item: dict | None, scope: WorkspaceScope | None) -> dict:
    """A processed item written (conditional, never an overwrite: ``write_to_dynamodb``) and counted; its outcome:
    ``{status, feedback_id}`` or a skip's ``{status, reason}``, never the item. ``None`` (a duplicate) links its upload
    file and skips. The erased-item rule is read just before the put (a removal during the enrichment, or a replayed
    stored item's): a refusal raises ``_ErasedMeanwhile`` (``_processed`` answers it), so it is never stored."""
    if processed_item is None:
        _link_skipped(raw_record, scope)
        return {"status": "skipped", "reason": "duplicate"}
    refused = _erased_check(raw_record, processed_item, scope).refused
    if refused is not None:
        raise _ErasedMeanwhile(refused)
    if is_pending(processed_item):
        # (8.00.00, G121) Queued BEFORE the put: a send that fails retries the record with nothing written, and a
        # put lost to another copy leaves a check that finds the item clear or gone.
        _queue_recheck(processed_item, scope)
    if is_enrichment_pending(processed_item):
        _register_pending(processed_item, scope)
    if not write_to_dynamodb(processed_item, scope):
        return _after_lost_put(raw_record, processed_item, scope)
    count_metric("FeedbackProcessed")
    # Check if LLM enrichment succeeded
    if processed_item.get('llm_metadata', {}).get('error'):
        count_metric("FeedbackProcessedWithoutLLM")
    else:
        count_metric("FeedbackProcessedWithLLM")
    return {"status": "success", "feedback_id": processed_item['feedback_id']}


#: (7.604.00) The SQS SentTimestamp of the record this thread processes (``record_handler`` sets it).
_SQS_SENT: ContextVar[str | None] = ContextVar('sqs_sent', default=None)
#: (8.00.00, G107) The delivery this thread processes, as SQS gave it (``record_handler`` sets it; None when it cannot
#: be keyed): what a deleting workspace's hold keeps (``_hold_or_drop``).
_SQS_DELIVERY: ContextVar[held_messages.HeldMessage | None] = ContextVar('sqs_delivery', default=None)
#: (8.00.00) The ApproximateReceiveCount of the record this thread processes (``record_handler`` sets it).
_RECEIVE_COUNT: ContextVar[int] = ContextVar('receive_count', default=0)


def _register_pending(item: dict, scope: WorkspaceScope | None) -> None:
    """The pending item's registry row (shared/enrichment_pending.py), put BEFORE the item: a failed put raises, and
    the record goes to the DLQ as before, so no pending item is ever stored without its row. Put again (the same key)
    when a retry of the record writes it."""
    table_view(scope, aggregates_table).put_item(registry_row(scope, item, pending_cause(item), now_iso()))


class ReimportBehindInProgressError(Exception):
    """A message the erased-item rule lets write a removed item met another copy's in-progress idempotency record:
    raised so SQS retries it (``_process_record``), instead of the in-progress skip, which would ack it."""


class _ErasedMeanwhile(Exception):
    """The erased-item rule refused the put after the enrichment: raised out of the idempotent wrapper, which then
    keeps no record, and answered by ``_processed`` with its ``outcome``."""

    def __init__(self, outcome: dict) -> None:
        super().__init__('erased')
        self.outcome = outcome


@dataclass(frozen=True)
class ErasedCheck:
    """``_erased_check``'s answer: whether the item has a tombstone, and the skip to answer when it may not be
    written."""

    tombstone: bool
    refused: dict | None


#: No tombstone: written as before.
NO_TOMBSTONE: Final = ErasedCheck(tombstone=False, refused=None)


def _erased_check(raw_record: dict, processed_item: dict, scope: WorkspaceScope | None) -> ErasedCheck:
    """The owner's (d) (2) (shared/erased_items.py): an item an erasure removed is not enriched or written when the
    rule refuses it: read before the enrichment (``_processed``, ``process_radar_record``) and again before the put
    (``_write_processed``, the Radar store). One strongly consistent GetItem of its tombstone (and of an old
    tombstone's job row); a refusal writes nothing, is counted and logged with the tombstone's kind and time, never
    the item's content."""
    found = erased_items.judgement(
        lambda key, attributes: consistent_item(aggregates_table, key, attributes),
        erased_items.item_source(processed_item), str(processed_item['feedback_id']),
        None if scope is None else scope.ws,
        erased_items.queued_at(raw_record.get('ingested_at'), _SQS_SENT.get()))
    if not found.tombstone:
        return NO_TOMBSTONE
    if found.refused is None:
        return ErasedCheck(tombstone=True, refused=None)
    logger.info('An erased item was not written', extra={'feedback_id': processed_item['feedback_id'],
                                                           'kind': found.refused.kind,
                                                           'deleted_at': found.refused.deleted_at})
    count_metric("ErasedItemRefused")
    return ErasedCheck(tombstone=True, refused={"status": "skipped", "reason": "erased"})


def _process_and_write(raw_record: dict, scope: WorkspaceScope | None) -> dict:
    """``process_feedback`` and its write, in one step: the idempotent function's body, its result the outcome (the
    erased-item rule read before it, ``_processed``, and before the put, ``_write_processed``)."""
    return _write_processed(raw_record, process_feedback(raw_record, scope), scope)


def _process_feedback_idempotent(
    raw_record: dict, idempotency_key: str,
    persistence_store: BasePersistenceLayer, config: IdempotencyConfig,
    scope: WorkspaceScope | None = None, ran: list[bool] | None = None,
) -> dict | None:
    """
    Wrapper to apply idempotency decorator dynamically.

    The @idempotent_function decorator ensures this function's result is cached
    and returned on subsequent calls with the same idempotency_key (which names the
    workspace for a message of one: ``message_idempotency_key``).

    7.604.00 (the owner's (d), TENETS.md D5): the body processes AND writes the item, and its result, the one the
    record stores and the warm cache keeps, is the outcome only (``{status, feedback_id}``), never the item: no copy
    of the customer's text or its enrichment is kept here, and a redelivery within the record's hour replays the
    outcome and writes nothing, so an item erased meanwhile is not put back. An exception before or after the write
    deletes the in-progress record (Powertools) and the retry processes again (its put refused after a write: a
    skipped duplicate); an invocation killed outright leaves the in-progress record to its expiry, the retry then a
    duplicate by ``process_feedback``'s own check. A record a release before stored (the item, or None) is answered by
    ``_processed``. ``ran`` (the caller's) is appended to when the body ran, so the caller tells a replay
    from this call's own processing.
    """
    @idempotent_function(
        data_keyword_argument="idempotency_key",
        persistence_store=persistence_store,
        config=config,
        output_serializer=_RESULT_SERIALIZER,
    )
    # The decorator reads `idempotency_key` from the call's keyword arguments as the
    # payload to hash and passes it through; the body has no use for it.
    def _inner(raw_record: dict, **_idempotency_kwargs) -> dict:
        if ran is not None:
            ran.append(True)
        return _process_and_write(raw_record, scope)

    return _inner(raw_record=raw_record, idempotency_key=idempotency_key)


# Main Lambda handler (SQS); the decorator stack lives in `shared.batch`.
def _register_idempotency_context(context: LambdaContext) -> None:
    """Give the idempotency config the invocation's remaining time (in-progress claims expire with it)."""
    if idempotency_config is not None:
        idempotency_config.register_lambda_context(context)


def _bump_after_batch() -> None:
    """One Radar version bump per SQS batch that stored a Radar review (docs/caching.md), and the batch's dropped
    messages counted on each deleting workspace's drop counter (``DroppedPerWorkspace``)."""
    radar_changed.flush(radar_table)
    dropped_messages.flush(workspaces_table)


lambda_handler = batch_lambda_handler(
    record_handler, processor, on_context=_register_idempotency_context, after_batch=_bump_after_batch)
