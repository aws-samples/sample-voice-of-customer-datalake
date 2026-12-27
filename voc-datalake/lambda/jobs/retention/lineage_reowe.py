"""voc-retention: the retry of an owe that could not be written (8.00.00, G76; registries.py, TENETS.md D4 and D5).

A run that deleted and then failed before its deployment lineage pass owes that pass (handler.py
``_owe_after_failure``, registries.py ``owe``). When that write fails too (DynamoDB throttled, the row kept changing),
the run says so (``OWE_FAILED_REASON``), and until 8.00.00 nothing ever wrote the owed row: no later run replayed its
marks. Now the failed run also queues this retry (``queue``: one async invocation of the worker, ``MODE``, carrying the
sources, the run's id, its mode and its registries' result only, never a value), and each retry writes the owed row
(registries.py ``record_owed``); a retry that fails waits (``BACKOFF_SECONDS``, doubled each try, at most
``MAX_BACKOFF_SECONDS``) and queues the next, up to ``MAX_TRIES``. Past them, or for a row that would name more than
``MAX_OWED_SOURCES`` sources, it prints the owed metric (``REOWE_FAILED``), which the alarm counts, and stops.

Once the row is written, the next run of the deployment with complete registries replays it as any owed pass (its
marks name this run: runs.py ``erased_mark``'s ``owed_by``), and an erasure job's row (the deployment's ``JOB#erasure``,
the only scope that owes) stops saying no later run makes them: its reason and code become the owe's own
(registries.py ``owed_reason``, shared/lineage_owed.py ``owed_code``), in one update conditioned on the row still
giving the failed owe's reason, so the erasure panel reads it as any recorded owe. The audit row keeps what the run
wrote (audit rows are never changed).
"""
from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from jobs.retention import registries
from jobs.retention.runs import ERASURE_JOB_ID_RE
from shared.aws import update_unless_condition_fails
from shared.lineage_owed import owed_code
from shared.logging import logger
from shared.retention import ERASURE_JOB_PK

MODE: Final = 'lineage_reowe'
MAX_TRIES: Final = 6
BACKOFF_SECONDS: Final = 2
MAX_BACKOFF_SECONDS: Final = 60
#: The owed metric's error type once the retries ran out.
REOWE_FAILED: Final = 'reowe_failed'
_OWED: Final = 'owed'


def _event(owed: Mapping[str, Any], tries: int) -> dict[str, Any]:
    return {'mode': MODE, _OWED: {**owed, 'tries': tries}}


def event_of(run: Mapping[str, Any]) -> dict[str, Any]:
    """The first retry's event: what the run owes (registries.py ``owed_by``), its mode and registries' result, no try
    made yet."""
    sources, who = registries.owed_by(run)
    result = run.get(registries.RESULT)
    return _event({'sources': sources, 'by': who, 'run_mode': str(run.get('mode') or ''),
                   'result': result if result in registries.RESULTS else ''}, 0)


def queue(run: dict[str, Any], reinvoke: Callable[[dict[str, Any]], Any]) -> None:
    """Queue the first retry of the run's owe (best effort: a failure is logged, the run's own failure stays the one
    recorded); the run says so once queued (registries.py ``OWE_RETRY_QUEUED``)."""
    try:
        reinvoke(event_of(run))
    except (ClientError, BotoCoreError) as error:
        logger.warning('Could not queue the retry of an owed lineage pass', extra={'error_type': type(error).__name__})
        return
    run[registries.OWE_RETRY_QUEUED] = True


def _checked(event: Mapping[str, Any]) -> tuple[dict[str, Any], int]:
    """The event's owed pass (sources, run id, mode, registries' result) and tries (ValueError for any other shape:
    the worker made it)."""
    owed = event.get(_OWED)
    if not isinstance(owed, Mapping):
        raise ValueError('a lineage retry carries no owed pass')
    sources, who, tries = owed.get('sources'), owed.get('by'), owed.get('tries')
    if (not isinstance(sources, list) or not all(isinstance(one, str) and one for one in sources)
            or not isinstance(who, str) or isinstance(tries, bool) or not isinstance(tries, int)
            or not 0 <= tries < MAX_TRIES or owed.get('run_mode') not in registries.OWED_MODES
            or owed.get('result') not in ('', *registries.RESULTS)):
        raise ValueError('a lineage retry is not one')
    return {'sources': list(sources), 'by': who, 'run_mode': owed['run_mode'], 'result': owed['result']}, tries


def _settle_job_row(aggregates_table: Any, owed: Mapping[str, Any]) -> None:
    """The erasure job's row gives the recorded owe's reason and code, while it still gives the failed owe's."""
    if not ERASURE_JOB_ID_RE.match(owed['by']):
        return
    as_run = {'mode': owed['run_mode'], registries.RESULT: owed['result'] or None}
    reason = registries.owed_reason(as_run)
    update_unless_condition_fails(
        aggregates_table, Key={'pk': ERASURE_JOB_PK, 'sk': owed['by']},
        UpdateExpression='SET #reason = :reason, #code = :code',
        ConditionExpression='attribute_exists(pk) AND #reason = :failed',
        ExpressionAttributeNames={'#reason': registries.INCOMPLETE_REASON, '#code': registries.OWED_REASON},
        ExpressionAttributeValues={':reason': reason, ':code': owed_code(reason, as_run[registries.RESULT]),
                                   ':failed': registries.OWE_FAILED_REASON})


def handle(aggregates_table: Any, event: Mapping[str, Any], reinvoke: Callable[[dict[str, Any]], Any],
           sleep: Callable[[float], Any] = time.sleep) -> dict[str, Any]:
    """One try: the owed row written and the job row settled (``recorded``), or, after a wait, the next try queued
    (``continued``), or, past the tries or over the sources' cap, the metric printed (``failed``)."""
    owed, tries = _checked(event)
    if not owed['sources']:
        return {'status': 'ignored'}
    try:
        registries.record_owed(aggregates_table, owed['sources'], owed['by'])
    except registries.TooManyOwedSources:
        registries.emit(registries.OWED_METRIC, REOWE_FAILED)
        return {'status': 'failed'}
    except (ClientError, BotoCoreError, RuntimeError) as error:
        logger.warning('An owed lineage pass could not be recorded', extra={'error_type': type(error).__name__,
                                                                             'tries': tries + 1})
        if tries + 1 >= MAX_TRIES:
            registries.emit(registries.OWED_METRIC, REOWE_FAILED)
            return {'status': 'failed'}
        sleep(min(BACKOFF_SECONDS * 2 ** tries, MAX_BACKOFF_SECONDS))
        reinvoke(_event(owed, tries + 1))
        return {'status': 'continued'}
    _settle_job_row(aggregates_table, owed)
    return {'status': 'recorded'}
