"""A scheduled job's run of the deployment's branch, recorded for the migration (docs/multi-workspace.md,
"Quiescence" and "The scheduled jobs"; 3h-M1 item 6).

M3's freeze makes each scheduled job skip the deployment's branch, and M1 counts a schedule that skips as quiet: so a
run that read "not frozen" just before the freeze landed, and is still working on the deployment's rows, must be
visible. Each such job wraps that branch in ``deployment_run``: it **writes its row first, then reads the freeze**,
does its work and, at the end, whatever happened, writes the row again as ended. Every run that could have read "not
frozen" is so already recorded when the freeze is set, and M3 (and M1's ``--wait``) will wait until ``live_runs``
counts none (M1's reader: scripts/workspaces/migration_quiet.py ``job_runs_live``, the work ``job_runs``).

The row is ``MIGRATION#job_runs#{job}`` / ``{job}#{run_id}#{nonce}`` in voc-aggregates, one partition per job (8.00.00:
so IAM holds each job's puts to its own rows, ``runs_partition``; before, every job's rows shared ``MIGRATION#job_runs``
and one job's role could overwrite another's live row), beside the migration's lock and its runs' record
(``MIGRATION#lock`` and ``MIGRATION#runs``: an operational row of the deployment's, never a workspace's ``WS#…``, no
person's data), with the job, when it started and ``ends_by``: when it can no longer be running (the
invocation's deadline). Ended, it also holds ``ended_at`` and is no longer counted; nor while its run only waits for the
migration lock (``WAITING``, 7.612.00: a daily window's tries, ``RunRow.waiting``), holding nothing. A run that died
with its row live stops counting at ``ends_by``; no row counts past its start plus Lambda's 15 minutes (``MAX_RUN``).
``ttl`` lets DynamoDB remove a row later (soon after an end, a day after ``ends_by`` for a row never ended;
voc-aggregates keeps TTL for its operational rows, voc-workspaces only for invites), so the job needs no delete: it
holds PutItem on its own partition only, a run row's fields only (lib/utils/scheduled-run-grant.ts
``grantScheduledRunRecord``). A failed first put raises (the job fails, never runs the deployment's branch unseen;
the retention window instead returns failed and audited, jobs/retention/handler.py ``_not_recorded``), and so does a
job with no table to record in; a failed end is logged and the run's own outcome stands (its row then counts until
``ends_by``).
"""
from __future__ import annotations

import secrets
import time
from collections.abc import Callable, Generator, Mapping
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.dynamo_paging import query_all
from shared.logging import logger

#: The head of each job's runs' partition in voc-aggregates (``runs_partition``; LOCKSTEP with
#: lib/utils/scheduled-run-grant.ts ``SCHEDULED_RUNS_PARTITION_PREFIX``).
RUNS_PARTITION_PREFIX: Final = 'MIGRATION#job_runs#'
#: Every job's runs' one partition before 8.00.00. ``live_runs`` still reads it: an earlier release's row lives at most
#: ``MAX_RUN``, so a migration started just after the upgrade still sees a run that release recorded.
LEGACY_RUNS_PARTITION: Final = 'MIGRATION#job_runs'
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
    # (8.00.00, G134) the daily aggregates reconciliation: it leaves the deployment's scope under the freeze or once
    # moved (jobs/aggregates_check/handler.py), and writes only its result rows.
    'aggregates_check': 'AggregatesCheckWorkerAggregatesCheckSchedule',
}


#: (7.612.00, voc-lead's 09:06) A run row's mark while its run only waits for the migration lock (a daily window's
#: tries): ``live_runs`` does not count it, so a window that writes none of the deployment's data while it waits
#: never makes M1 refuse ``job_runs``. Cleared once the take returns; the end's put leaves it out.
WAITING: Final = 'waiting_since'


class RowsExceeded(RuntimeError):
    """``live_runs`` found more rows than its cap: the count is refused, never partial."""


class RunRow:
    """A live run's row, as ``deployment_run`` put it: its run may mark it waiting for the migration lock, and clear
    the mark (each one PutItem of the whole row, the grant's fields only). Best effort both ways: a mark not written
    leaves the run counted (the safe direction); a mark not cleared is covered by the lock the run then holds (M1
    refuses ``migration_lock`` while it is held) and ended by the end's put."""

    def __init__(self, aggregates: Any, item: Mapping[str, Any]) -> None:
        self.aggregates, self.item = aggregates, dict(item)

    def waiting(self, now: datetime) -> None:
        """Mark the row waiting since ``now`` (no longer counted by ``live_runs``)."""
        self._put({**self.item, WAITING: now.isoformat()})

    def not_waiting(self) -> None:
        """Clear the mark (counted again)."""
        self._put(self.item)

    def _put(self, item: Mapping[str, Any]) -> None:
        try:
            self.aggregates.put_item(Item=dict(item))
        except (ClientError, BotoCoreError):
            logger.exception("The run's waiting mark could not be written", extra={'job': self.item.get('job')})


def runs_partition(job: str) -> str:
    """``job``'s runs' partition: its rows alone, so its role's PutItem is held to it (``dynamodb:LeadingKeys``)."""
    return f'{RUNS_PARTITION_PREFIX}{job}'


def run_key(job: str, run_id: str, nonce: str) -> dict[str, str]:
    """A run's key in voc-aggregates: its job's partition, and its job, its invocation's id and a random part of its own
    (an asynchronous retry reuses a Lambda request id, so two invocations that overlap are still two rows, and one's
    end never ends the other's)."""
    return {'pk': runs_partition(job), 'sk': f'{job}#{run_id}#{nonce}'}


@contextmanager
def deployment_run(aggregates: Any, job: str, run_id: str, *, now: datetime, ends_by: datetime,
                   clock: Callable[[], datetime] = lambda: datetime.now(UTC),
                   nonce: Callable[[], str] = lambda: secrets.token_hex(8)) -> Generator[RunRow]:
    """The deployment's branch of one run of ``job``, recorded from before the job reads the freeze to its end (the
    module's docstring). ``run_id`` is the invocation's (a Lambda request id) and ``nonce`` adds a random part, so two
    invocations are two rows; ``clock`` tells the end's time."""
    if job not in RECORDED_JOBS:
        raise ValueError(f'{job!r} is not a recorded job (shared/scheduled_runs.py RECORDED_JOBS)')
    row = {**run_key(job, run_id, nonce()), 'job': job, 'started_at': now.isoformat(), 'ends_by': ends_by.isoformat()}
    live = {**row, 'ttl': int(ends_by.timestamp()) + TTL_MARGIN_SECONDS}
    aggregates.put_item(Item=live)
    try:
        yield RunRow(aggregates, live)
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


@dataclass(frozen=True, kw_only=True)
class RunClocks:
    """A scheduled job's injected clocks (its run object's base: jobs/aggregates_check, jobs/adoption_rollup)."""

    now: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))
    #: Seconds left of the invocation (the Lambda context's).
    remaining: Callable[[], float] = field(default=lambda: float('inf'))
    monotonic: Callable[[], float] = time.monotonic


def seconds_left(context: Any) -> Callable[[], float]:
    """The seconds ``context``'s invocation has left, as a run's ``remaining`` clock reads them."""
    return lambda: context.get_remaining_time_in_millis() / 1000


def recorded_run(aggregates: Any | None, job: str, context: Any, now: datetime) -> AbstractContextManager[RunRow]:
    """``deployment_run`` for one Lambda invocation (``invocation_window``): a job's one line around its deployment's
    branch, the freeze read inside it. ``aggregates`` is voc-aggregates; None (no ``AGGREGATES_TABLE``) raises, so the
    run fails before its freeze read and never runs unrecorded."""
    if aggregates is None:
        raise RuntimeError("AGGREGATES_TABLE is not configured: the run cannot be recorded for the migration")
    run_id, ends_by = invocation_window(context, now)
    return deployment_run(aggregates, job, run_id, now=now, ends_by=ends_by)


def live_runs(aggregates: Any, now: datetime, max_rows: int) -> dict[str, int]:
    """Each job's runs still live (not ended, not marked waiting for the migration lock (``WAITING``), ``ends_by``
    after ``now`` and within ``MAX_RUN`` of its start), from a strongly consistent Query of each recorded job's
    partition and of ``LEGACY_RUNS_PARTITION`` (one per partition, ``len(RECORDED_JOBS) + 1``), which together read at
    most ``max_rows`` rows (more: RowsExceeded, never a partial count); a job with none is left out."""
    rows: list[Mapping[str, Any]] = []
    for partition in (*(runs_partition(job) for job in RECORDED_JOBS), LEGACY_RUNS_PARTITION):
        rows += query_all(aggregates, {
            'KeyConditionExpression': 'pk = :p', 'ExpressionAttributeValues': {':p': partition}, 'ConsistentRead': True,
            'ProjectionExpression': '#job, #started, #ends, #ended, #waiting',
            'ExpressionAttributeNames': {'#job': 'job', '#started': 'started_at', '#ends': 'ends_by',
                                         '#ended': 'ended_at', '#waiting': WAITING},
        }, max_items=max_rows + 1 - len(rows))
        if len(rows) > max_rows:
            raise RowsExceeded(f'more than {max_rows} rows of the scheduled jobs\' runs')
    counted: dict[str, int] = {}
    for item in rows:
        if 'ended_at' not in item and WAITING not in item and _live_until(item) > now:
            counted[str(item['job'])] = counted.get(str(item['job']), 0) + 1
    return counted


def _live_until(item: Mapping[str, Any]) -> datetime:
    """Until when a row not ended counts: its ``ends_by``, at most its start plus ``MAX_RUN``."""
    ends_by = datetime.fromisoformat(str(item['ends_by']))
    return min(ends_by, datetime.fromisoformat(str(item['started_at'])) + MAX_RUN)
