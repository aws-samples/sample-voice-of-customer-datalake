"""A scheduled job's run of the deployment's branch, recorded for the migration (docs/multi-workspace.md,
"Quiescence" and "The scheduled jobs"; 3h-M1 item 6).

M3's freeze makes each scheduled job skip the deployment's branch, and M1 counts a schedule that skips as quiet: so a
run that read "not frozen" just before the freeze landed, and is still working on the deployment's rows, must be
visible. Each such job wraps that branch in ``deployment_run``: it **writes its row first, then reads the freeze**,
does its work and, at the end, whatever happened, writes the row again as ended. Every run that could have read "not
frozen" is so already recorded when the freeze is set, and M3 (and M1's ``--wait``) will wait until ``live_runs``
counts none (M1's reader: scripts/workspaces/migration_quiet.py ``job_runs_live``, the work ``job_runs``).

The row is ``MIGRATION#job_runs`` / ``{job}#{run_id}#{nonce}`` in voc-aggregates (beside the migration's lock and its
runs' record, ``MIGRATION#lock`` and ``MIGRATION#runs``: an operational row of the deployment's, never a workspace's
``WS#…``, no person's data), with the job, when it started and ``ends_by``: when it can no longer be running (the
invocation's deadline). Ended, it also holds ``ended_at`` and is no longer counted. A run that died with its row live
stops counting at ``ends_by``; no row counts past its start plus Lambda's 15 minutes (``MAX_RUN``). ``ttl`` lets
DynamoDB remove a row later (soon after an end, a day after ``ends_by`` for a row never ended; voc-aggregates keeps
TTL for its operational rows, voc-workspaces only for invites), so the job needs no delete: it holds PutItem on this partition only, a run row's fields only (lib/utils/scheduled-run-grant.ts
``grantScheduledRunRecord``). A failed first put raises (the job fails, never runs the deployment's branch unseen;
the retention window instead returns failed and audited, jobs/retention/handler.py ``_not_recorded``), and so does a
job with no table to record in; a failed end is logged and the run's own outcome stands (its row then counts until
``ends_by``).
"""
from __future__ import annotations

import secrets
from collections.abc import Callable, Generator, Mapping
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.dynamo_paging import query_all
from shared.logging import logger

#: The runs' partition in voc-aggregates.
RUNS_PARTITION: Final = 'MIGRATION#job_runs'
#: How long after its ``ends_by`` DynamoDB may remove a row never ended (it no longer counts from ``ends_by``).
TTL_MARGIN_SECONDS: Final = 24 * 3600
#: How long after its end an ended row is kept (it no longer counts): enough to read what ran last.
ENDED_TTL_SECONDS: Final = 3600
#: The longest a Lambda invocation runs: ``live_runs`` counts no row past its start plus this, whatever its
#: ``ends_by`` says (a row written with a later one is no run's, and never holds the migration longer than one could).
MAX_RUN: Final = timedelta(minutes=15)
#: Each job that records its deployment runs (six since 7.405.00; the retention window and the Radar scan listed since
#: 7.405.00, recording since 7.413.00), with its schedule's logical id (the one migration_quiet.py ``SCHEDULE_SKIPS`` names; the retention
#: window's is deferred, not skipped): a job not listed is refused, so a typo never writes a row nobody reads by name.
RECORDED_JOBS: Final[Mapping[str, str]] = {
    'memory_scanner': 'MemoryWorkersMemoryScannerSchedule',
    'memory_retention': 'MemoryWorkersMemoryRetentionSchedule',
    'briefing_dispatch': 'BriefingWorkerDispatchSchedule',
    'agent_heartbeat': 'AgentRuntimeAgentHeartbeatSchedule',
    'cost_rollup': 'CostRollupWorkerCostRollupSchedule',
    'adoption_rollup': 'AdoptionRollupWorkerAdoptionRollupSchedule',
    'retention_window': 'RetentionWorkerRetentionSchedule',
    'radar_scan': 'RadarScanWorkerRadarScanSchedule',
}


class RowsExceeded(RuntimeError):
    """``live_runs`` found more rows than its cap: the count is refused, never partial."""


def run_key(job: str, run_id: str, nonce: str) -> dict[str, str]:
    """A run's key in voc-aggregates: its job, its invocation's id and a random part of its own (an asynchronous retry
    reuses a Lambda request id, so two invocations that overlap are still two rows, and one's end never ends the
    other's)."""
    return {'pk': RUNS_PARTITION, 'sk': f'{job}#{run_id}#{nonce}'}


@contextmanager
def deployment_run(aggregates: Any, job: str, run_id: str, *, now: datetime, ends_by: datetime,
                   clock: Callable[[], datetime] = lambda: datetime.now(UTC),
                   nonce: Callable[[], str] = lambda: secrets.token_hex(8)) -> Generator[None]:
    """The deployment's branch of one run of ``job``, recorded from before the job reads the freeze to its end (the
    module's docstring). ``run_id`` is the invocation's (a Lambda request id) and ``nonce`` adds a random part, so two
    invocations are two rows; ``clock`` tells the end's time."""
    if job not in RECORDED_JOBS:
        raise ValueError(f'{job!r} is not a recorded job (shared/scheduled_runs.py RECORDED_JOBS)')
    row = {**run_key(job, run_id, nonce()), 'job': job, 'started_at': now.isoformat(), 'ends_by': ends_by.isoformat()}
    aggregates.put_item(Item={**row, 'ttl': int(ends_by.timestamp()) + TTL_MARGIN_SECONDS})
    try:
        yield
    finally:
        ended = clock()
        try:
            aggregates.put_item(Item={**row, 'ended_at': ended.isoformat(),
                                      'ttl': int(ended.timestamp()) + ENDED_TTL_SECONDS})
        except (ClientError, BotoCoreError):
            logger.exception("The run's end could not be recorded; it counts until its end time",
                             extra={'job': job, 'ends_by': ends_by.isoformat()})


def invocation_window(context: Any, now: datetime) -> tuple[str, datetime]:
    """A Lambda invocation's run id (its request id) and when it can no longer be running (``now`` plus the time it
    has left before its timeout)."""
    return str(context.aws_request_id), now + timedelta(milliseconds=int(context.get_remaining_time_in_millis()))


def recorded_run(aggregates: Any | None, job: str, context: Any, now: datetime) -> AbstractContextManager[None]:
    """``deployment_run`` for one Lambda invocation (``invocation_window``): a job's one line around its deployment's
    branch, the freeze read inside it. ``aggregates`` is voc-aggregates; None (no ``AGGREGATES_TABLE``) raises, so the
    run fails before its freeze read and never runs unrecorded."""
    if aggregates is None:
        raise RuntimeError("AGGREGATES_TABLE is not configured: the run cannot be recorded for the migration")
    run_id, ends_by = invocation_window(context, now)
    return deployment_run(aggregates, job, run_id, now=now, ends_by=ends_by)


def live_runs(aggregates: Any, now: datetime, max_rows: int) -> dict[str, int]:
    """Each job's runs still live (not ended, ``ends_by`` after ``now`` and within ``MAX_RUN`` of its start), from a
    strongly consistent Query of the partition that reads at most ``max_rows`` rows (more there: RowsExceeded, never a
    partial count); a job with none is left out."""
    rows = query_all(aggregates, {
        'KeyConditionExpression': 'pk = :p', 'ExpressionAttributeValues': {':p': RUNS_PARTITION}, 'ConsistentRead': True,
        'ProjectionExpression': '#job, #started, #ends, #ended',
        'ExpressionAttributeNames': {'#job': 'job', '#started': 'started_at', '#ends': 'ends_by',
                                     '#ended': 'ended_at'}}, max_items=max_rows + 1)
    if len(rows) > max_rows:
        raise RowsExceeded(f'more than {max_rows} rows of {RUNS_PARTITION}')
    counted: dict[str, int] = {}
    for item in rows:
        if 'ended_at' not in item and _live_until(item) > now:
            counted[str(item['job'])] = counted.get(str(item['job']), 0) + 1
    return counted


def _live_until(item: Mapping[str, Any]) -> datetime:
    """Until when a row not ended counts: its ``ends_by``, at most its start plus ``MAX_RUN``."""
    ends_by = datetime.fromisoformat(str(item['ends_by']))
    return min(ends_by, datetime.fromisoformat(str(item['started_at'])) + MAX_RUN)
