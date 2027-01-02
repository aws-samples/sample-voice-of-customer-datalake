"""voc-aggregates-rebuild: the rebuild of one scope's counters for a date range, started by an admin from
Administration (8.00.00, G135; ``POST /settings/aggregates/rebuild``, shared/aggregates_rebuild_routes.py; its rows:
shared/aggregates_rebuild_jobs.py; docs/processing-pipeline.md "Rebuilding aggregates from Administration").

Async invoke ``{job_id, workspace_id?, worker_token?}`` from the settings API (the workspace from the caller's resolved
membership, never a body), and (8.00.00, G114) from its own daily run after cancelled workspace deletes, ``{"mode":
"after_cancel"}`` from an EventBridge rule (after_cancel.py: the jobs it starts are invoked here like any other).
Each invocation claims the job (shared/reprocess_jobs.py: one owner, a fresh worker token), reads the scope's stored counter rows of the days left once (shared/aggregates_recount.py ``existing_rows``), then
rebuilds day by day, the operator script's procedure (shared/aggregate_rebuild.py): the day's items from its gsi1 day
partition, the recount, a zero for every stored row the recount did not produce, absolute conditional puts, the
earliest-date watermark lowered. A day is left as it is, and counted, when it holds no item (``days_empty``: as the
script leaves it), more than ``MAX_DAY_ITEMS`` (``days_too_large``) or an item processed within ``SETTLE_MINUTES``
(``days_unsettled``: its stream record may not be counted yet, and a put now would count it twice once it is).

It checkpoints after every day and hands over to itself before its time runs out. A workspace's job stops, cancelled,
when its workspace is not active (a hard delete's fence), and a job row that does not name the workspace of the
partition it was read in fails. It never deletes and reads no other scope's rows: a workspace's through the workspace
layer, each scope's stored counters through its own partition of the counters index (``WS#{ws}#COUNTERS``, the
deployment's ``COUNTERS``; 8.00.00, review cdk-01: no Scan of voc-aggregates). A deployment counter row written before
8.00.00 is on that index only once voc-retention's layout backfill stamped it (jobs/retention/layout_backfills.py): until
its mark is written (shared/plans_store.py ``DEPLOYMENT_COUNTERS_BACKFILL_MARK``, or a born deployment's plans mark), a
deployment job ends failed, by name (``DEPLOYMENT_LISTING_PENDING_ERROR``), before it reads or writes a counter, instead
of leaving an unlisted row as it was.

Env: ``FEEDBACK_TABLE``, ``AGGREGATES_TABLE``, ``WORKSPACES_TABLE``, ``AGENTS_TABLE`` (the mark).
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Final

from jobs.aggregates_check import after_cancel
from shared import aggregates_rebuild_jobs as rebuild_jobs
from shared import plans_store
from shared import reprocess_jobs as jobs
from shared.aggregate_rebuild import Plan, write_rows, write_watermark, zero_targets
from shared.aggregates_check import MAX_DAY_ITEMS, SETTLE_MINUTES
from shared.aggregates_recount import attach_existing, day_items, existing_rows, recount_day
from shared.aws import invoke_lambda_async
from shared.data_version import bump_data_version
from shared.invocation_cost import instrumented_handler
from shared.jobs import has_time_left
from shared.logging import logger
from shared.reprocess_jobs import WRONG_WORKSPACE_ERROR
from shared.tables import env_tables, get_workspaces_table
from shared.timestamps import now_iso
from shared.workspace_status import workspace_active
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, message_scope

#: Hand over when less than this is left of the invocation (a day's recount and puts fit well inside it).
TIME_RESERVE_MS: Final = 3 * 60 * 1000
WORKSPACE_NOT_ACTIVE_ERROR: Final = 'The workspace is being deleted: the rebuild stopped'
DEPLOYMENT_LISTING_PENDING_ERROR: Final = ('The deployment\'s counters are still being listed for the rebuild (an '
                                           'upgrade step that runs on its own within a day or two): start it again then')
_TABLE_ENVS: Final = ('FEEDBACK_TABLE', 'AGGREGATES_TABLE')


def _tables() -> tuple[Any, Any]:
    tables = env_tables(_TABLE_ENVS)
    return tables['FEEDBACK_TABLE'], tables['AGGREGATES_TABLE']


def deployment_listing_ready() -> bool:
    """Whether every deployment counter row is on the counters index (the module docstring): the mark in voc-agents."""
    return plans_store.deployment_counters_backfill_done(env_tables(('AGENTS_TABLE',))['AGENTS_TABLE'])


def _progress(job: dict[str, Any]) -> dict[str, int]:
    return {name: int(job.get(name) or 0) for name in rebuild_jobs.PROGRESS}


def rebuild_day(feedback: Any, aggregates: Any, scope: WorkspaceScope | None, day: str, stored: list[dict[str, Any]],
                started: datetime, progress: dict[str, int]) -> bool:
    """Rebuild one day of the scope (the module docstring), counting into ``progress``; True when it wrote a row."""
    got = day_items(feedback, scope, day, MAX_DAY_ITEMS)
    if got.truncated:
        progress['days_too_large'] += 1
        return False
    if not got.items:
        progress['days_empty'] += 1
        return False
    plan: Plan = recount_day(got.items, scope, day, (started - timedelta(minutes=SETTLE_MINUTES)).isoformat())
    if plan.recent_items:
        progress['days_unsettled'] += 1
        return False
    attach_existing(plan, stored)
    zero_targets(plan)
    write_rows(aggregates, plan, started.isoformat(), apply=True)
    write_watermark(aggregates, plan, started.isoformat(), apply=True)
    progress['items'] += len(got.items)
    progress['rows_written'] += sum(plan.written.values())
    progress['rows_unchanged'] += sum(plan.unchanged.values())
    progress['rows_zeroed'] += sum(plan.zeroed.values())
    progress['rows_conflicted'] += len(plan.conflicted)
    return sum(plan.written.values()) > 0


def _hand_over(context: Any, job_id: str, token: str, scope: WorkspaceScope | None) -> None:
    event: dict[str, Any] = {'job_id': job_id, 'worker_token': token}
    if scope is not None:
        event[WORKSPACE_FIELD] = scope.ws
    invoke_lambda_async(context.function_name, event)


def _finish(aggregates: Any, job_id: str, status: str, token: str, scope: WorkspaceScope | None,
            error: str | None = None) -> dict[str, Any]:
    jobs.finish_job(aggregates, job_id, status, error=error, worker_token=token, scope=scope,
                    job_type=rebuild_jobs.JOB_TYPE)
    return {'status': status}


def _walk(feedback: Any, aggregates: Any, context: Any, job: dict[str, Any], token: str,
          scope: WorkspaceScope | None) -> dict[str, Any]:
    """Rebuild the days left of the job (its ``cursor`` names the next), checkpointing after each."""
    job_id = str(job['sk'])
    days = rebuild_jobs.days_between(str(job['date_from']), str(job['date_to']))
    cursor = carried if isinstance(carried := job.get('cursor'), str) else days[0]
    left = [day for day in days if day >= cursor]
    started = datetime.fromisoformat(str(job['created_at'])) if job.get('created_at') else datetime.now(UTC)
    stored = existing_rows(aggregates, scope, left[0], left[-1]) if left else []
    progress = _progress(job)
    wrote = False
    try:
        for index, day in enumerate(left):
            if scope is not None and not workspace_active(scope):
                return _finish(aggregates, job_id, jobs.STATUS_CANCELLED, token, scope, WORKSPACE_NOT_ACTIVE_ERROR)
            if not has_time_left(context, TIME_RESERVE_MS):
                _hand_over(context, job_id, token, scope)
                return {'status': 'continued', **progress}
            wrote = rebuild_day(feedback, aggregates, scope, day, stored, started, progress) or wrote
            progress['days_done'] += 1
            following = left[index + 1] if index + 1 < len(left) else None
            updates: dict[str, Any] = {**progress, 'updated_at': now_iso(), 'current_day': day}
            if following is not None:
                updates['cursor'] = following
            if jobs.update_active(aggregates, job_id, updates, token, scope) is None:
                logger.info('Aggregates rebuild ended or claimed by another delivery', extra={'job_id': job_id})
                return {'status': jobs.STATUS_CANCELLED}
    finally:
        if wrote:
            _publish(aggregates, scope, job_id)
    return _finish(aggregates, job_id, jobs.STATUS_COMPLETED, token, scope)


def _publish(aggregates: Any, scope: WorkspaceScope | None, job_id: str) -> None:
    """The rebuilt counters reach cached reads now (docs/caching.md): the scope's own counter, not for a workspace
    that is no longer active (its delete sweeps that counter). Best effort: a failed bump never replaces the job's
    own outcome (the next write of the scope bumps it)."""
    try:
        if scope is None or workspace_active(scope):
            bump_data_version(aggregates, scope)
    except Exception as error:  # noqa: BLE001 - best effort: a failed bump never replaces the job's own outcome
        logger.warning('The data version was not bumped after a rebuild', extra={
            'job_id': job_id, 'error_type': type(error).__name__})


def run_job(event: dict[str, Any], context: Any) -> dict[str, Any]:
    job_id = event.get('job_id')
    if not rebuild_jobs.is_job_id(job_id):
        logger.error('Aggregates rebuild event without a valid job_id')
        return {'status': 'ignored'}
    refused, scope = message_scope(event)
    if refused:
        logger.error('Aggregates rebuild event names no workspace it can run in', extra={'job_id': job_id})
        return {'status': 'ignored'}
    feedback, aggregates = _tables()
    previous = event.get('worker_token')
    token = jobs.new_worker_token()
    job = jobs.claim_job(aggregates, str(job_id), token, previous_token=previous if isinstance(previous, str) else None,
                         scope=scope)
    if job is None:
        logger.info('Aggregates rebuild is not active or owned by another delivery', extra={'job_id': job_id})
        return {'status': 'not_active'}
    if not jobs.names_its_scope(job, scope):
        logger.error('Aggregates rebuild row names another scope', extra={'job_id': job_id})
        return _finish(aggregates, str(job_id), jobs.STATUS_FAILED, token, scope, WRONG_WORKSPACE_ERROR)
    try:
        if scope is None and not deployment_listing_ready():
            logger.warning('Aggregates rebuild refused: the deployment counters backfill is pending', extra={
                'job_id': job_id, 'error_type': plans_store.DeploymentCountersBackfillPending.__name__})
            return _finish(aggregates, str(job_id), jobs.STATUS_FAILED, token, scope, DEPLOYMENT_LISTING_PENDING_ERROR)
        return _walk(feedback, aggregates, context, job, token, scope)
    except Exception as error:  # noqa: BLE001 - any failure ends the job failed, on its own row
        # The error's type only: a message could quote a stored value.
        logger.error('Aggregates rebuild failed', extra={'job_id': job_id, 'error_type': type(error).__name__})  # noqa: TRY400 - the type only: a traceback could quote a stored value
        return _finish(aggregates, str(job_id), jobs.STATUS_FAILED, token, scope,
                       f'Rebuild failed ({type(error).__name__})')


@instrumented_handler
def lambda_handler(event: dict | None, context: Any) -> dict:
    if event and event.get('mode') == after_cancel.MODE:
        # (8.00.00, G114) the daily run after cancelled workspace deletes (after_cancel.py)
        return after_cancel.run(get_workspaces_table(), _tables()[1], context)
    return run_job(event or {}, context)
