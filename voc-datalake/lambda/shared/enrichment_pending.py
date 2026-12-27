"""Feedback stored unenriched when Bedrock is out (8.01.00, G177; TENETS.md tenet 1, D1).

A review whose enrichment meets an outage (Bedrock throttled or unavailable, a model not ready, a read timeout, the
model check's ``NoModelAvailable``) is retried by SQS as before. On its LAST receive (``ApproximateReceiveCount`` at
the queue's ``maxReceiveCount``, ``MAX_RECEIVE_COUNT`` on the processor) it is stored instead of going to the DLQ:
through the processor's normal write path (the source policy and its PII handling applied), with
``enrichment: 'pending'`` and no category, sentiment, urgency or persona, so it counts in no category, sentiment or
persona aggregate (lambda/aggregator/handler.py ``counter_dimensions``) while its day's total still counts it.

Each pending item has one row in voc-aggregates, ``ENRICH_PENDING`` (a workspace's ``WS#{ws}#ENRICH_PENDING``, built
with the workspace key builders, shared/ws_repo.py) / ``FEEDBACK#{feedback_id}``, holding the item's key, its source
and the outage's cause: what the re-enrich pass reads. No ``ttl``: the row goes when the item is enriched.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError, ReadTimeoutError

from shared.converse import BedrockThrottlingError
from shared.model_pick import NoModelAvailable
from shared.ws_repo import WorkspaceScope

#: The item attribute that marks it, and its one value.
ENRICHMENT_FIELD: Final = 'enrichment'
PENDING: Final = 'pending'
#: The registry's partition in voc-aggregates (a workspace's: ``WS#{ws}#ENRICH_PENDING``).
REGISTRY_PARTITION: Final = 'ENRICH_PENDING'
#: A registry row's sort key: ``FEEDBACK#{feedback_id}`` (the item's own key is on the row, ``item_pk`` / ``item_sk``).
REGISTRY_SORT_PREFIX: Final = 'FEEDBACK#'

THROTTLED: Final = 'ThrottlingException'
UNAVAILABLE: Final = 'ServiceUnavailableException'
NOT_READY: Final = 'ModelNotReadyException'
READ_TIMEOUT: Final = 'ReadTimeout'
NO_MODEL_AVAILABLE: Final = 'NoModelAvailable'
#: The Bedrock error codes that are an outage (any other failed call is stored with the fallback values, as before).
OUTAGE_CODES: Final = frozenset({THROTTLED, UNAVAILABLE, NOT_READY})
#: Every cause a pending item may name.
CAUSES: Final = frozenset({*OUTAGE_CODES, READ_TIMEOUT, NO_MODEL_AVAILABLE})

#: The attributes the enrichment decides: a pending item holds none of them.
UNENRICHED_FIELDS: Final = (
    'original_language', 'normalized_text', 'category', 'subcategory', 'journey_stage', 'sentiment_label',
    'sentiment_score', 'urgency', 'impact_area', 'problem_summary', 'problem_root_cause_hypothesis',
    'direct_customer_quote', 'persona_name', 'persona_type', 'persona_attributes',
)


class EnrichmentOutage(BedrockThrottlingError):
    """A model not ready or a read timeout of the processor's model call, raised as a throttle: the enrichment call
    (shared/categorization.py ``invoke_enrichment_llm``) stores every other failure with the fallback values, and
    lets a throttle through to the caller, which retries it (SQS) and, on the last receive, stores it pending."""

    def __init__(self, cause: str) -> None:
        super().__init__(f'Bedrock enrichment outage: {cause}')
        self.cause = cause


def _code(error: ClientError) -> str:
    """A ClientError's code ('' when it names none)."""
    code = (error.response.get('Error') or {}).get('Code')
    return code if isinstance(code, str) else ''


def outage_cause(error: BaseException) -> str | None:
    """The outage ``error`` is (one of ``CAUSES``), or None for any other failure (the record raises as before)."""
    if isinstance(error, NoModelAvailable):
        return NO_MODEL_AVAILABLE
    if isinstance(error, EnrichmentOutage):
        return error.cause
    if isinstance(error, ReadTimeoutError):
        return READ_TIMEOUT
    if isinstance(error, ClientError):
        return _code(error) if _code(error) in OUTAGE_CODES else None
    if isinstance(error, BedrockThrottlingError):
        # converse's retries ran out: the last attempt's error is its cause (``raise ... from error``)
        cause = error.__cause__
        return _code(cause) if isinstance(cause, ClientError) and _code(cause) in OUTAGE_CODES else None
    return None


def outages_raised(converse_fn: Callable[..., Any]) -> Callable[..., Any]:
    """``converse_fn`` raising a model not ready and a read timeout as ``EnrichmentOutage`` (every other answer and
    error as it is), so the enrichment call does not store them with the fallback values."""
    def call(*args: Any, **kwargs: Any) -> Any:
        try:
            return converse_fn(*args, **kwargs)
        except ReadTimeoutError as error:
            raise EnrichmentOutage(READ_TIMEOUT) from error
        except ClientError as error:
            if _code(error) == NOT_READY:
                raise EnrichmentOutage(NOT_READY) from error
            raise
    return call


def receive_count(attributes: object) -> int:
    """An SQS record's ``ApproximateReceiveCount`` (0 when absent or not a number)."""
    value = attributes.get('ApproximateReceiveCount') if isinstance(attributes, Mapping) else None
    try:
        return int(str(value))
    except ValueError:
        return 0


def last_receive(count: int, max_receive_count: int) -> bool:
    """Whether this receive is the record's last before the DLQ (never, when the maximum is not configured)."""
    return max_receive_count > 0 and count >= max_receive_count


def is_pending(item: Mapping[str, Any]) -> bool:
    """Whether a stored feedback item waits for its enrichment."""
    return item.get(ENRICHMENT_FIELD) == PENDING


def registry_partition(scope: WorkspaceScope | None) -> str:
    """``ENRICH_PENDING``, or the workspace's ``WS#{ws}#ENRICH_PENDING``."""
    return REGISTRY_PARTITION if scope is None else scope.key(REGISTRY_PARTITION)


def registry_key(scope: WorkspaceScope | None, feedback_id: str) -> dict[str, str]:
    """The registry row's key of one pending item."""
    if not feedback_id:
        raise ValueError('a pending item needs its feedback id')
    return {'pk': registry_partition(scope), 'sk': f'{REGISTRY_SORT_PREFIX}{feedback_id}'}


def registry_row(scope: WorkspaceScope | None, item: Mapping[str, Any], cause: str, at: str) -> dict[str, Any]:
    """The registry row of the pending ``item`` (stored as written: its key, source and date), ``cause`` its
    outage. Holds no customer text."""
    return {
        **registry_key(scope, str(item.get('feedback_id') or '')),
        'item_pk': item['pk'],
        'item_sk': item['sk'],
        'feedback_id': item['feedback_id'],
        'source_platform': item.get('source_platform', 'unknown'),
        'date': item.get('date'),
        'cause': cause if cause in CAUSES else 'unknown',
        'pending_at': at,
    }


def pending_cause(item: Mapping[str, Any]) -> str:
    """The outage a pending item records (its ``llm_metadata.error``)."""
    metadata = item.get('llm_metadata')
    cause = metadata.get('error') if isinstance(metadata, Mapping) else None
    return cause if isinstance(cause, str) and cause in CAUSES else 'unknown'
