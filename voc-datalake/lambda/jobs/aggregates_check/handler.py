"""voc-aggregates-check: the daily aggregates reconciliation (8.00.00, G134; docs/processing-pipeline.md "The daily
aggregates reconciliation"; its rows and metric: shared/aggregates_check.py).

At 04:20 UTC (an EventBridge rule, ``{"mode": "scheduled"}``; on by default: pay per use, no fixed cost) it recounts
yesterday's counters (UTC) of the deployment and of every active workspace from yesterday's stored items, with the
operator script's own bucketing (shared/aggregate_rebuild.py, shared/aggregates_recount.py), and compares them with the
stored counter rows. It never rewrites a counter: each scope gets one result row (``AGGREGATES_CHECK`` /
``WS#{ws}#AGGREGATES_CHECK``, sort key the day) and the invocation prints ``AggregatesMismatch`` (how many counters
disagreed, 0 included). A mismatch names its repair: a rebuild of that day (Administration, or
scripts/retention/rebuild_aggregates.py), after scripts/retention/replay_stream_failures.py when the aggregator's
failure queue holds messages.

Bounded and resumable: a scope's day holds at most ``MAX_DAY_ITEMS`` items (more: ``too_large``, not read further); a
scope whose row of the day is there already is skipped; and before the invocation's time runs out it hands the rest
of the day to a new invocation of itself (``{"mode": "continue", "day", "generation"}``), at most
``MAX_GENERATIONS`` times. An event may name another ``day`` (an operator's async invoke of a past day).

Reads only: voc-feedback's ``gsi1-by-date`` day partitions of each scope (never a Scan), the counter rows of the
recount's keys (BatchGetItem), the workspaces' listing, the migration's freeze and the cut-over's mark. While the
freeze is set, or once the deployment moved, the deployment's scope is left (the workspaces' are checked); a freeze or
mark that cannot be read leaves it too and fails the run at its end (``CheckIncomplete``), as a scope whose reads AWS
refused does. The run is recorded for the migration first (shared/scheduled_runs.py).

Env: ``FEEDBACK_TABLE``, ``AGGREGATES_TABLE``, ``WORKSPACES_TABLE``.
"""
from __future__ import annotations

import os
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any, Final

from boto3.dynamodb.conditions import Key
from botocore.exceptions import BotoCoreError, ClientError

from shared import aggregates_check as results
from shared.aggregates_recount import day_items, mismatches, recount_day, stored_rows
from shared.aws import get_dynamodb_resource, invoke_lambda_async
from shared.dynamo_paging import iter_query
from shared.exceptions import ConfigurationError
from shared.invocation_cost import instrumented_handler
from shared.logging import logger
from shared.migration_freeze import deployment_frozen
from shared.migration_mark import branch_closed_because, deployment_branch_closed
from shared.platform_workspaces import LISTING_PK
from shared.scheduled_runs import recorded_run
from shared.workspace_ids import ACTIVE, is_workspace_id
from shared.ws_repo import WorkspaceScope, scope_from_message

JOB: Final = 'aggregates_check'
SERVICE: Final = 'voc-aggregates-check'
#: Seconds kept back for the last scope's write, the hand-over and the metric line.
RESERVE_SECONDS: Final = 90.0
#: The hand-overs one day may take (each a full invocation).
MAX_GENERATIONS: Final = 20
_TABLE_ENVS: Final = ('FEEDBACK_TABLE', 'AGGREGATES_TABLE', 'WORKSPACES_TABLE')


class CheckIncomplete(RuntimeError):
    """At least one scope of the day was not checked (``scopes``: each with the error's code)."""

    def __init__(self, scopes: dict[str, str]) -> None:
        super().__init__(f'{len(scopes)} scope(s) not checked')
        self.scopes = scopes


@dataclass(frozen=True)
class Check:
    """What a run reaches, injected: the three tables (boto3 Tables), the clocks and the hand-over."""

    feedback: Any
    aggregates: Any
    workspaces: Any
    now: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))
    #: Seconds left of the invocation (the Lambda context's).
    remaining: Callable[[], float] = field(default=lambda: float('inf'))
    monotonic: Callable[[], float] = time.monotonic
    #: Starts the next invocation with an event (the function's own async invoke).
    hand_over: Callable[[dict[str, Any]], Any] = field(default=lambda _event: None)


def _active_workspaces(table: Any) -> list[WorkspaceScope]:
    """Every active workspace, from the listing partition (an id and a status only)."""
    rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(LISTING_PK),
                              'ProjectionExpression': '#ws, #status', 'Select': 'SPECIFIC_ATTRIBUTES',
                              'ExpressionAttributeNames': {'#ws': 'workspace_id', '#status': 'status'}})
    # (the scope built by the workspace layer from the row's own id, shared/ws_repo.py ``scope_from_message``)
    return [scope_from_message(row) for row in rows
            if row.get('status') == ACTIVE and is_workspace_id(row.get('workspace_id'))]


def _day(event: dict[str, Any], now: datetime) -> str:
    """The day to check: the event's (a real ``YYYY-MM-DD`` before today), else yesterday UTC."""
    yesterday = (now.date() - timedelta(days=1)).isoformat()
    named = event.get('day')
    if not isinstance(named, str):
        return yesterday
    try:
        parsed = date.fromisoformat(named)
    except ValueError:
        return yesterday
    return named if parsed.isoformat() == named and parsed < now.date() else yesterday


def check_scope(check: Check, scope: WorkspaceScope | None, day: str) -> dict[str, Any]:
    """One scope's result row of ``day``: recount, read the stored rows, compare."""
    now = check.now()
    got = day_items(check.feedback, scope, day, results.MAX_DAY_ITEMS)
    if got.truncated:
        return results.result_item(scope, day, now, results.TOO_LARGE, items=len(got.items))
    plan = recount_day(got.items, scope, day, (now - timedelta(minutes=results.SETTLE_MINUTES)).isoformat())
    if plan.recent_items:
        return results.result_item(scope, day, now, results.UNSETTLED, items=len(got.items),
                                   rows_checked=len(plan.targets))
    found = mismatches(plan, stored_rows(check.aggregates, plan))
    return results.result_item(scope, day, now, results.MISMATCH if found else results.MATCH, items=len(got.items),
                               rows_checked=len(plan.targets), found=found)


def _error_code(error: Exception) -> str:
    if isinstance(error, ClientError):
        return str(error.response.get('Error', {}).get('Code') or 'ClientError')
    return type(error).__name__


def _scopes(check: Check, failed: dict[str, str]) -> list[WorkspaceScope | None]:
    """The scopes of the run: every active workspace, after the deployment unless its branch is closed (or unread)."""
    try:
        closed = deployment_branch_closed(check.workspaces, read_freeze=deployment_frozen)
    except (ClientError, BotoCoreError) as error:  # the deployment's scope fails; the workspaces' still run
        logger.exception("The migration's freeze or the cut-over's mark could not be read; the deployment's counters "
                         'are not checked')
        failed['deployment'] = _error_code(error)
        closed = True
    if closed and 'deployment' not in failed:
        logger.info(f"The deployment's counters are not checked: {branch_closed_because(closed)}")
    workspaces: list[WorkspaceScope | None] = [*_active_workspaces(check.workspaces)]
    return workspaces if closed else [None, *workspaces]


@dataclass
class _Tally:
    """What one invocation did."""

    checked: int = 0
    skipped: int = 0
    mismatched_rows: int = 0
    mismatched_scopes: int = 0
    failed: dict[str, str] = field(default_factory=dict)

    def counts(self) -> dict[str, int]:
        return {'checked': self.checked, 'skipped': self.skipped, 'mismatched_rows': self.mismatched_rows,
                'mismatched_scopes': self.mismatched_scopes}


def _check_one(check: Check, scope: WorkspaceScope | None, day: str, tally: _Tally) -> None:
    """Check one scope of the day unless its row is there already; a failed read is counted, never raised."""
    name = 'deployment' if scope is None else scope.ws
    try:
        if results.already_checked(check.aggregates, scope, day):
            tally.skipped += 1
            return
        item = check_scope(check, scope, day)
        results.write_result(check.aggregates, scope, item)
    except (ClientError, BotoCoreError) as error:
        logger.exception('The aggregates check of a scope failed', extra={'scope': name, 'day': day})
        tally.failed[name] = _error_code(error)
        return
    tally.checked += 1
    if item['status'] == results.MISMATCH:
        tally.mismatched_rows += int(item['mismatched_rows'])
        tally.mismatched_scopes += 1
        logger.warning('Aggregates do not match the stored items', extra={
            'scope': name, 'day': day, 'mismatched_rows': item['mismatched_rows']})


def _generation(event: dict[str, Any]) -> int:
    """The event's hand-over count (0 for the schedule's, and for anything that is not a count)."""
    raw = event.get('generation')
    return raw if isinstance(raw, int) and not isinstance(raw, bool) and raw >= 0 else 0


def handle_event(event: dict[str, Any], check: Check) -> dict[str, Any]:
    """Check every scope of the day (the module docstring); raises ``CheckIncomplete`` at the end when a scope's
    reads failed."""
    day = _day(event, check.now())
    generation = _generation(event)
    deadline = check.monotonic() + check.remaining() - RESERVE_SECONDS
    tally = _Tally()
    handed_over = False
    for scope in _scopes(check, tally.failed):
        if check.monotonic() >= deadline:
            handed_over = generation < MAX_GENERATIONS
            if handed_over:
                check.hand_over({'mode': 'continue', 'day': day, 'generation': generation + 1})
            else:
                logger.error('The aggregates check stopped after its last hand-over', extra={'day': day})
            break
        _check_one(check, scope, day, tally)
    results.emit_mismatches(SERVICE, tally.mismatched_rows)
    logger.info('Aggregates check done', extra={'day': day, 'generation': generation, 'handed_over': handed_over,
                                                'failed': len(tally.failed), **tally.counts()})
    if tally.failed:
        raise CheckIncomplete(tally.failed)
    return {'day': day, 'handed_over': handed_over, **tally.counts()}


def _tables() -> dict[str, Any]:
    names = {env: os.environ.get(env, '') for env in _TABLE_ENVS}
    missing = [env for env, name in names.items() if not name]
    if missing:
        raise ConfigurationError(f"Missing table configuration: {', '.join(missing)}")
    resource = get_dynamodb_resource()
    return {env: resource.Table(name) for env, name in names.items()}


@instrumented_handler
def lambda_handler(event: dict, context: Any) -> dict:
    tables = _tables()
    check = Check(
        feedback=tables['FEEDBACK_TABLE'], aggregates=tables['AGGREGATES_TABLE'], workspaces=tables['WORKSPACES_TABLE'],
        remaining=lambda: context.get_remaining_time_in_millis() / 1000,
        hand_over=lambda next_event: invoke_lambda_async(context.function_name, next_event))
    # Recorded before the freeze is read, ended after, whatever happened (shared/scheduled_runs.py).
    with recorded_run(check.aggregates, JOB, context, datetime.now(UTC)):
        return handle_event(event or {}, check)
