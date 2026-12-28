"""voc-aggregates-rebuild's daily run after cancelled deletes (8.00.00, G114; shared/workspace_deletes.py, "Cancel").

While a workspace is ``deleting`` the aggregator skips its stream records, and records each one's day
(shared/stale_counter_days.py, ``WSDELETE`` / ``{ws}#STALE``). A cancel brings the workspace back with those days'
counters out of step and marks the job row's ``counters_rebuild`` ``pending``. Once a day (an EventBridge rule,
``{"mode": "after_cancel"}``: pay per use, on every deployment) this run, for each cancelled delete whose rebuild is
still owed, and only while its workspace reads ``active``:

1. reads the rebuild job it started last (``job_id``): still moving, it waits for the next day; completed with every
   day recounted, its days are taken out of the stale days; failed, cancelled (the workspace was deleting again),
   stopped or with a day it could not settle, the same window is tried again, at most ``MAX_ATTEMPTS`` times, then the
   rebuild ends ``failed`` with what to do (``WorkspaceCountersRebuildFailed``); a day over the recount's item cap ends
   it ``failed`` at once (the operator's script reads a whole day);
2. takes the stale days that have ENDED (before today, UTC: a day's items are processed on that day, so at the run's
   hour none is within the recount's ``SETTLE_MINUTES``, the aggregator's own rule, and a record still in the stream
   is never counted twice), the earliest window of at most ``MAX_RANGE_DAYS`` (shared/aggregates_rebuild_jobs.py),
   starts one rebuild job for it (the 8.00.00 job: the scope's one replay lock, so never beside a reprocess) and
   invokes it, the window's days and the job's id on the row (``running``);
3. with no stale day left, ends the rebuild ``completed``.

A marker written before 8.00.00 (a string: the operator's command) names no stale days: its delete's days are taken as
the fence's and the cancel's (``deleting_at`` an hour before to ``FENCE`` after, and the cancel's day), added to the
stale days once. Reads and writes: a Query of ``WSDELETE`` (projected), each row's stale days (GetItem), the job row's
``counters_rebuild`` and the stale days (UpdateItem of those alone), the rebuild job's own rows (shared/
aggregates_rebuild_jobs.py, shared/reprocess_jobs.py). Nothing is deleted.
"""
from __future__ import annotations

from collections.abc import Iterator, Mapping
from datetime import UTC, date, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import aggregates_rebuild_jobs as rebuild_jobs
from shared import reprocess_jobs as jobs
from shared import stale_counter_days, workspace_deletes
from shared.aws import invoke_lambda_async
from shared.logging import logger, metrics
from shared.workspace_ids import ACTIVE, is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD, scope_from_message, workspace_status

MODE: Final = 'after_cancel'
#: The tries of one window before the rebuild needs an operator.
MAX_ATTEMPTS: Final = 3
STARTED_BY: Final = 'workspace delete cancel'
FAILED_METRIC: Final = 'WorkspaceCountersRebuildFailed'
TRIES_SPENT: Final = ('The counters rebuild did not finish after {n} tries: rebuild the days {first} to {last} '
                      'from Administration (Taxonomy, aggregates rebuild) once the cause in the job is fixed')
DAY_TOO_LARGE: Final = ('A day holds more reviews than one rebuild recounts: run '
                        'scripts/retention/rebuild_aggregates.py --workspace {ws} --from {first} --to {last} --apply')
#: What the Query reads of each row (the role's grant is held to these: lib/stacks/aggregates-check-worker.ts).
ROW_ATTRIBUTES: Final = ('pk', 'sk', 'status', WORKSPACE_FIELD, workspace_deletes.COUNTERS_REBUILD_FIELD, 'deleting_at',
                         'cancelled_at')
_AWS_ERRORS: Final = (ClientError, BotoCoreError)


def cancelled_rows(workspaces: Any) -> Iterator[dict[str, Any]]:
    """Every job row of a cancelled delete that names a counters rebuild (one projected Query of ``WSDELETE``, paged;
    the stale-days rows of the partition left out by their key)."""
    names = {f'#{attribute}': attribute for attribute in ROW_ATTRIBUTES}
    request: dict[str, Any] = {
        'KeyConditionExpression': 'pk = :pk', 'ProjectionExpression': ', '.join(names),
        'FilterExpression': f'#status = :cancelled AND attribute_exists(#{workspace_deletes.COUNTERS_REBUILD_FIELD})',
        'ExpressionAttributeNames': names,
        'ExpressionAttributeValues': {':pk': workspace_deletes.JOB_PARTITION,
                                      ':cancelled': workspace_deletes.CANCELLED},
    }
    while True:
        page = workspaces.query(**request)
        for row in page.get('Items') or []:
            if isinstance(row, Mapping) and is_workspace_id(row.get('sk')) and row.get(WORKSPACE_FIELD) == row['sk']:
                yield dict(row)
        last = page.get('LastEvaluatedKey')
        if not last:
            return
        request['ExclusiveStartKey'] = last


def _time(value: object) -> datetime | None:
    try:
        return datetime.fromisoformat(value) if isinstance(value, str) and value else None
    except ValueError:
        return None


def _day(value: object) -> date | None:
    parsed = _time(value)
    return parsed.date() if parsed is not None else None


def _days_between(first: date, last: date) -> set[str]:
    return {(first + timedelta(days=n)).isoformat() for n in range((last - first).days + 1)}


def legacy_days(row: Mapping[str, Any]) -> set[str]:
    """The days a delete cancelled before 8.00.00 may have left stale: the fence's (from an hour before ``deleting_at``
    to ``FENCE`` after it) and the cancel's day (the module docstring)."""
    days: set[str] = set()
    started = _time(row.get('deleting_at'))
    if started is not None:
        days |= _days_between((started - timedelta(hours=1)).date(), (started + workspace_deletes.FENCE).date())
    cancelled = _day(row.get('cancelled_at'))
    if cancelled is not None:
        days.add(cancelled.isoformat())
    return days


def window(days: set[str], today: date) -> list[str]:
    """The earliest ended stale days that fit one rebuild (``MAX_RANGE_DAYS`` from the first), sorted; none when no
    stale day has ended."""
    ended = sorted(day for day in days if (parsed := _day(day)) is not None and parsed < today)
    if not ended:
        return []
    first = date.fromisoformat(ended[0])
    return [day for day in ended if (date.fromisoformat(day) - first).days < rebuild_jobs.MAX_RANGE_DAYS]


def _verdict(job: Mapping[str, Any] | None, now: datetime) -> str:
    """``running``, ``done``, ``too_large`` or ``retry`` for the rebuild job a row names."""
    if job is None:
        return 'retry'
    status = job.get('status')
    if status in jobs.ACTIVE_STATUSES:
        return 'retry' if jobs.is_stale(dict(job), now) else 'running'
    if status != jobs.STATUS_COMPLETED:
        return 'retry'
    if int(job.get('days_too_large') or 0):
        return 'too_large'
    return 'retry' if int(job.get('days_unsettled') or 0) else 'done'


class _Rebuild:
    """One cancelled delete's rebuild, advanced one step by ``advance``."""

    def __init__(self, workspaces: Any, aggregates: Any, row: Mapping[str, Any], context: Any, now: datetime) -> None:
        self.workspaces, self.aggregates, self.row, self.context, self.now = workspaces, aggregates, row, context, now
        self.ws = str(row['sk'])
        self.scope = scope_from_message({WORKSPACE_FIELD: self.ws})
        self.state = workspace_deletes.rebuild_state(row.get(workspace_deletes.COUNTERS_REBUILD_FIELD)) or {}

    def _save(self, **changes: Any) -> str:
        self.state = {key: value for key, value in {**self.state, **changes}.items() if value is not None}
        workspace_deletes.write_rebuild_state(self.workspaces, self.ws, self.state)
        return str(self.state.get('status'))

    def _fail(self, error: str) -> str:
        logger.error('Workspace counters rebuild needs an operator', extra={'workspace_id': self.ws})
        metrics.add_metric(name=FAILED_METRIC, unit='Count', value=1)
        return self._save(status=workspace_deletes.REBUILD_FAILED, error=error, finished_at=self.now.isoformat(),
                          job_id=None)

    def _settle_last_job(self) -> str | None:
        """Step 1 of the module docstring: None to go on to the next window, else the step's outcome."""
        job_id = self.state.get('job_id')
        if not isinstance(job_id, str):
            return None
        verdict = _verdict(jobs.get_job(self.aggregates, job_id, self.scope), self.now)
        days = [day for day in self.state.get('days') or [] if isinstance(day, str)]
        if verdict == 'running':
            return 'waiting'
        if verdict == 'done':
            stale_counter_days.take_out_stale_days(self.workspaces, self.ws, set(days))
            self.state.update(rebuilt_days=int(self.state.get('rebuilt_days') or 0) + len(days), last_job_id=job_id,
                              attempts=0)
            self.state.pop('job_id', None)
            return None
        first, last = (days[0], days[-1]) if days else ('', '')
        if verdict == 'too_large':
            return self._fail(DAY_TOO_LARGE.format(ws=self.ws, first=first, last=last))
        attempts = int(self.state.get('attempts') or 0) + 1
        if attempts >= MAX_ATTEMPTS:
            return self._fail(TRIES_SPENT.format(n=attempts, first=first, last=last))
        self.state.update(attempts=attempts, last_job_id=job_id)
        self.state.pop('job_id', None)
        return None

    def _stale_days(self) -> set[str]:
        days = stale_counter_days.read_stale_days(self.workspaces, self.ws)
        if self.state.get('legacy') and not self.state.get('legacy_days_added'):
            added = legacy_days(self.row) - days
            stale_counter_days.record_stale_days(self.workspaces, self.ws, added)
            self.state['legacy_days_added'] = True
            days |= added
        return days

    def advance(self) -> str:
        if workspace_status(self.workspaces, self.scope) != ACTIVE:
            return 'waiting'   # deleting again: the next cancel, or the delete, decides
        settled = self._settle_last_job()
        if settled is not None:
            return settled
        days = self._stale_days()
        chosen = window(days, self.now.date())
        if not chosen:
            if days:   # only today's: the next day's run
                return self._save(status=workspace_deletes.REBUILD_PENDING)
            return self._save(status=workspace_deletes.REBUILD_COMPLETED, finished_at=self.now.isoformat())
        job = rebuild_jobs.start_job(self.aggregates, date_from=chosen[0], date_to=chosen[-1], started_by=STARTED_BY,
                                     started_by_sub='', now=self.now, scope=self.scope)
        if job is None:   # a reprocess or another rebuild of the workspace holds its replay lock
            return self._save(status=workspace_deletes.REBUILD_PENDING)
        status = self._save(status=workspace_deletes.REBUILD_RUNNING, job_id=str(job['sk']), days=chosen,
                            started_at=self.now.isoformat())
        invoke_lambda_async(self.context.function_name, {'job_id': str(job['sk']), WORKSPACE_FIELD: self.ws})
        return status


def run(workspaces: Any, aggregates: Any, context: Any, now: datetime | None = None) -> dict[str, Any]:
    """The daily run (the module docstring): ``{outcome: count}`` over the rows it looked at. A row whose step fails
    on AWS is counted ``error`` and left for the next day; the others go on."""
    at = now or datetime.now(UTC)
    outcomes: dict[str, int] = {}
    for row in cancelled_rows(workspaces):
        if not workspace_deletes.rebuild_unfinished(row.get(workspace_deletes.COUNTERS_REBUILD_FIELD)):
            continue
        try:
            outcome = _Rebuild(workspaces, aggregates, row, context, at).advance()
        except _AWS_ERRORS as error:
            logger.warning('Workspace counters rebuild step failed; tried again tomorrow',
                           extra={'workspace_id': row.get('sk'), 'error_type': type(error).__name__})
            outcome = 'error'
        outcomes[outcome] = outcomes.get(outcome, 0) + 1
    logger.info('Counters rebuilds after cancelled deletes', extra={'outcomes': outcomes})
    return {'status': 'done', 'outcomes': outcomes}
