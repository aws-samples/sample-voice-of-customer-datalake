"""Which enrichment failures are an outage, and a record's last SQS receive (8.01.00, G177): the processor's side of
shared/enrichment_pending.py (kept apart so the aggregator, which reads only the marker, imports no Bedrock code)."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from botocore.exceptions import ClientError, ReadTimeoutError

from shared.converse import BedrockThrottlingError
from shared.enrichment_pending import NO_MODEL_AVAILABLE, NOT_READY, OUTAGE_CODES, READ_TIMEOUT
from shared.model_pick import NoModelAvailable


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
