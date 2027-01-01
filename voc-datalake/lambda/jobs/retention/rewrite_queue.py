"""voc-retention's intake from the Silver rewrite queue, ``voc-pii-silver-rewrite`` (the 8.00.00 review's cdk-iam-06;
TENETS.md D5; lib/stacks/retention-rewrite-queue.ts).

The processor asks for a passed ``pii_check`` recheck's Silver rewrite (shared/pii_silver_rewrite.py) by a message on
that queue, never by invoking this worker: IAM cannot hold an invoke's payload to one mode, and the worker is the one
role that deletes customer data. So the processor holds ``sqs:SendMessage`` on the queue alone, the queue's event
source mapping delivers its messages here, and this module runs ONLY the rewrite mode from them
(silver_redaction.py ``handle``). A message naming any other mode (an erasure, the daily window, a maintenance mode,
none), or whose body is not a JSON object, is refused: logged by the mode's first 32 characters, never its body,
counted on the retention alarm's ``RetentionRunFailed`` (error type ``QueuedModeRefused``, registries.py ``emit``)
and dropped (the mapping deletes it), so nothing the processor can send starts a run.

A try the rewrite cannot finish re-invokes the worker with the same payload (``tries`` + 1, silver_redaction.py), as
before; an error it does not catch raises, so the message returns to the queue and, after the queue's receives, goes
to its dead-letter queue, which alerting watches (``pii-silver-rewrite-dlq``). The mapping hands one message per
invocation (batch size 1).
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Final

from jobs.retention import registries
from shared.logging import logger
from shared.pii_silver_rewrite import MODE

__all__ = ['REFUSED_ERROR_TYPE', 'handle', 'is_queue_event']

#: The ``error_type`` of the alarm's line for a refused message (registries.py ``emit``).
REFUSED_ERROR_TYPE: Final = 'QueuedModeRefused'
_SQS_SOURCE: Final = 'aws:sqs'

#: One rewrite request's run (silver_redaction.py ``handle`` with the worker's clients).
RunRewrite = Callable[[Mapping[str, Any]], dict[str, Any]]


def is_queue_event(event: Mapping[str, Any]) -> bool:
    """Whether ``event`` is a delivery of records (``Records``), which carries no ``mode`` of its own: every such
    event is this module's, so a malformed one is refused here and never read as the daily window's (an event
    without ``mode``)."""
    return 'Records' in event


def _body(record: object) -> Mapping[str, Any] | None:
    """An SQS record's body as a JSON object, or None (no SQS record, no JSON object)."""
    if not isinstance(record, Mapping) or record.get('eventSource') != _SQS_SOURCE:
        return None
    try:
        body = json.loads(str(record.get('body') or ''))
    except ValueError:
        return None
    return body if isinstance(body, Mapping) else None


def _request(record: object) -> Mapping[str, Any] | None:
    """The record's rewrite request, or None (logged and counted) when it is no rewrite."""
    body = _body(record)
    mode = body.get('mode') if body is not None else None
    if body is not None and mode == MODE:
        return body
    message_id = record.get('messageId') if isinstance(record, Mapping) else None
    logger.error('A queued message that is no Silver rewrite is refused',
                 extra={'mode': str(mode)[:32], 'message_id': str(message_id or '')[:80]})
    registries.emit(registries.FAILED_METRIC, REFUSED_ERROR_TYPE)
    return None


def handle(event: Mapping[str, Any], run_rewrite: RunRewrite) -> dict[str, Any]:
    """Each queued record's rewrite (the module docstring): ``{'status': 'queued', 'results': [...]}``, one result
    per record, ``{'status': 'refused'}`` for a record that is no rewrite."""
    records = event.get('Records')
    results: list[dict[str, Any]] = []
    for record in records if isinstance(records, list) else [None]:
        request = _request(record)
        results.append({'status': 'refused'} if request is None else run_rewrite(request))
    return {'status': 'queued', 'results': results}
