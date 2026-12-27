"""voc-adoption-rollup: the leadership view's daily rollup (7.70.00, idea 8; docs/leadership-view.md; the rows:
shared/adoption.py, what is counted: shared/adoption_rollup.py).

At 03:05 UTC (an EventBridge rule, ``{"mode": "scheduled"}``; an operator's async invoke does the same) it rebuilds, for
the deployment and for every active workspace, the last ``HISTORY_MONTHS`` months, and overwrites the scope's ONE item
(``ADOPTION#ROLLUP`` / ``WS#{ws}#ADOPTION#ROLLUP``, sort key ``latest``: shared/adoption.py ``rollup_key``), so a rebuild
is idempotent and the route reads it with one GetItem.

It never Scans, and every read but the migration's freeze row's GetItem (its keys, 3h-M3s-6) is a projected Query
(lib/stacks/adoption-rollup-worker.ts holds its IAM to them):

* voc-workspaces: the listing partition ``WORKSPACES`` (``workspace_id`` and ``status``), for the active workspaces;
* voc-projects: each scope's registry of its project ids (``PROJECT_IDS``, ``WS#{ws}#PROJECT_IDS``: shared/project_walk.py
  ``registry_page``, the live ones only), then each live project's partition, projected to
  shared/adoption_rollup.py's attributes (no text, no name, no person);
* voc-conversations: how many assistant conversations were last active in each month, one ``Select: COUNT`` Query of
  ``gsi1-by-kind-updated-at`` per scope and month, the scope told by the partition's start (``USER#`` for the
  deployment, ``WS#{ws}#USER#`` in a workspace) in the filter: DynamoDB answers a count, never a conversation or a
  person;
* voc-agents: each scope's agents (``AGENTS`` / ``WS#{ws}#AGENTS`` on ``gsi1-by-agents-listing``, their keys) and each
  one's runs' ``started_at`` (``AGENT#{id}`` / ``WS#{ws}#AGENT#{id}``, ``RUN#…``): since 8.00.00 a workspace's view
  counts its own agents' runs (``agent_runs_counted`` true for every scope).

It reads no feedback and calls no model. A scope whose reads AWS refuses is not written (the others are), and the run
raises once every scope was tried; the next day's run rebuilds it (no async retry).

Each invocation has one deadline, its time less ``RESERVE_SECONDS``, and hands the rest of the day's scopes over to a
new invocation of itself (8.00.00) once it is reached: ``{"mode": "continue", "from": <workspace id>, "hand_overs":
n}``, the scopes in order (the deployment first, on an existing deployment before its move the scope that holds its
projects, then the active workspaces by id) from that one. A scope the deadline
cuts short is rolled up again, whole, by the next invocation, unless it was the first of its own (it had a whole
invocation): then it is written with ``complete: false``, only where no complete item is stored (a complete one, the
last full run's figures, is kept, and the view shows its ``as_of``). So the deployment, which may take a whole
invocation, never leaves the workspaces unrolled, nor one workspace the others. At most ``MAX_HAND_OVERS`` a day
(each moves at least one scope on); a hand-over AWS refuses fails the run (``hand_over``), the scopes after it wait for
the next day's run.

Env: ``AGGREGATES_TABLE``, ``PROJECTS_TABLE``, ``WORKSPACES_TABLE``, ``CONVERSATIONS_TABLE``, ``AGENTS_TABLE``
(and Lambda's own ``AWS_LAMBDA_FUNCTION_NAME``, the hand-over's target).
"""
from __future__ import annotations

import os
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Final

from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import BotoCoreError, ClientError

from shared.adoption import rollup_key
from shared.adoption_rollup import MonthBuckets, months_between, project_projection
from shared.agents_store import AGENTS_GSI_PK, AGENTS_INDEX
from shared.aws import get_dynamodb_resource, invoke_lambda_async, is_conditional_check_failure
from shared.concurrency import ordered_map
from shared.conversations import ASSISTANT_KIND, USER_PARTITION_PREFIX
from shared.dynamo_paging import count_query, iter_query
from shared.exceptions import ConfigurationError
from shared.indexes import CONVERSATIONS_BY_KIND_INDEX
from shared.ingest_tables import table_view
from shared.invocation_cost import instrumented_handler
from shared.logging import logger, metrics
from shared.migration_freeze import deployment_frozen
from shared.migration_mark import BranchClosed, branch_closed_because, branch_skip, deployment_branch_closed
from shared.platform_workspaces import LISTING_PK
from shared.project_keys import project_pk
from shared.project_walk import StuckQuery, query_page, registry_page
from shared.scheduled_runs import recorded_run
from shared.timestamps import now_iso
from shared.workspace_ids import ACTIVE, is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, agents_index_pk, scope_from_message

#: The months each item covers, the current one included (the view reads at most as many: shared/adoption_view.py).
HISTORY_MONTHS: Final = 24
#: Seconds kept back at the end of the invocation for the writes and the outcome's log line.
RESERVE_SECONDS: Final = 60.0
#: Projects read at once, and how many between two looks at the clock.
PROJECT_READERS: Final = 8
PROJECT_CHUNK: Final = 40
SCHEMA: Final = 1
_AGENT_PREFIX: Final = 'AGENT#'
_RUN_PREFIX: Final = 'RUN#'
_TABLE_ENVS: Final = ('AGGREGATES_TABLE', 'PROJECTS_TABLE', 'WORKSPACES_TABLE', 'CONVERSATIONS_TABLE', 'AGENTS_TABLE')
#: A hand-over's mode, and the most a day's run takes (each one moves at least one scope on).
CONTINUE_MODE: Final = 'continue'
MAX_HAND_OVERS: Final = 200


class RollupIncomplete(RuntimeError):
    """At least one scope of the run was not written (``scopes``: each with the error's code)."""

    def __init__(self, scopes: dict[str, str]) -> None:
        super().__init__(f'{len(scopes)} scope(s) not rolled up')
        self.scopes = scopes


def _invoke_itself(event: dict[str, Any]) -> object:
    """An async invoke of this function (its role may invoke itself only: lib/stacks/adoption-rollup-worker.ts)."""
    return invoke_lambda_async(os.environ['AWS_LAMBDA_FUNCTION_NAME'], event)


@dataclass(frozen=True)
class Rollup:
    """What a run reaches, injected: the five tables (boto3 Tables) and the clocks."""

    aggregates: Any
    projects: Any
    workspaces: Any
    conversations: Any
    agents: Any
    now: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))
    #: Seconds left of the invocation (the Lambda context's).
    remaining: Callable[[], float] = field(default=lambda: float('inf'))
    monotonic: Callable[[], float] = time.monotonic
    #: Start the next invocation with this event (the function's own async invoke; a test records it).
    # (through default_factory: a plain function default is a class attribute, which CodeQL reads as a bound method)
    hand_over: Callable[[dict[str, Any]], object] = field(default_factory=lambda: _invoke_itself)


def _active_workspaces(table: Any) -> list[WorkspaceScope]:
    """Every active workspace, from the listing partition (keys, id and status only)."""
    rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(LISTING_PK),
                              'ProjectionExpression': '#ws, #status', 'Select': 'SPECIFIC_ATTRIBUTES',
                              'ExpressionAttributeNames': {'#ws': 'workspace_id', '#status': 'status'}})
    active = [scope_from_message({WORKSPACE_FIELD: row['workspace_id']}) for row in rows
              if row.get('status') == ACTIVE and is_workspace_id(row.get('workspace_id'))]
    # By id: the order a hand-over's cursor (``from``) walks.
    return sorted(active, key=lambda scope: scope.ws)


def _live_projects(table: Any, scope: WorkspaceScope | None) -> list[str]:
    """The ids of the scope's live projects, from its registry (every page)."""
    view = table_view(scope, table)
    live: list[str] = []
    start: dict[str, Any] | None = None
    while True:
        page = registry_page(view, scope, start)
        live.extend(page.live)
        if page.following is None:
            return live
        start = page.following


def _project_rows(table: Any, scope: WorkspaceScope | None, project_id: str) -> list[dict[str, Any]]:
    """Every row of one project's partition, projected (shared/adoption_rollup.py ``project_projection``)."""
    view = table_view(scope, table)
    projection, names = project_projection()
    rows: list[dict[str, Any]] = []
    start: dict[str, Any] | None = None
    while True:
        page, start = query_page(view, project_pk(project_id, workspace=scope), start,
                                 ProjectionExpression=projection, ExpressionAttributeNames=names)
        rows.extend(page)
        if start is None:
            return rows


def _conversation_counts(table: Any, scope: WorkspaceScope | None, months: list[str]) -> Iterator[tuple[str, int]]:
    """How many of the scope's assistant conversations were last active in each month: a count, never a row."""
    start = USER_PARTITION_PREFIX if scope is None else f'{scope.prefix}{USER_PARTITION_PREFIX}'
    for month in months:
        yield month, count_query(table, {
            'IndexName': CONVERSATIONS_BY_KIND_INDEX,
            'KeyConditionExpression': Key('kind').eq(ASSISTANT_KIND) & Key('updated_at').begins_with(month),
            'FilterExpression': Attr('pk').begins_with(start)})


def _agent_run_starts(table: Any, scope: WorkspaceScope | None) -> list[str]:
    """When each of the scope's agent runs started (``started_at``), every agent's runs: the deployment's agents
    (``AGENTS``, ``AGENT#{id}``), or (8.00.00) the workspace's own (``WS#{ws}#AGENTS``, ``WS#{ws}#AGENT#{id}``: since W1
    a workspace's agents run in its keys), never another scope's."""
    listing = AGENTS_GSI_PK if scope is None else agents_index_pk(scope, AGENTS_GSI_PK)
    own = _AGENT_PREFIX if scope is None else f'{scope.prefix}{_AGENT_PREFIX}'
    agents = iter_query(table, {'IndexName': AGENTS_INDEX, 'KeyConditionExpression': Key('gsi1pk').eq(listing),
                                'ProjectionExpression': 'pk', 'Select': 'SPECIFIC_ATTRIBUTES'})
    partitions = sorted({str(row['pk']) for row in agents if str(row.get('pk', '')).startswith(own)})
    starts: list[str] = []
    for partition in partitions:
        runs = iter_query(table, {
            'KeyConditionExpression': Key('pk').eq(partition) & Key('sk').begins_with(_RUN_PREFIX),
            'ProjectionExpression': '#sk, #started', 'Select': 'SPECIFIC_ATTRIBUTES',
            'ExpressionAttributeNames': {'#sk': 'sk', '#started': 'started_at'}})
        starts.extend(str(run['started_at']) for run in runs if isinstance(run.get('started_at'), str))
    return starts


def _months(now: datetime) -> tuple[str, str]:
    last = now.strftime('%Y-%m')
    year, month = now.year, now.month - (HISTORY_MONTHS - 1)
    while month < 1:
        year, month = year - 1, month + 12
    return f'{year:04d}-{month:02d}', last


class _Clock:
    """Whether the invocation still has time for another chunk of projects: the run's own deadline."""

    def __init__(self, rollup: Rollup) -> None:
        self._monotonic = rollup.monotonic
        self._deadline = rollup.monotonic() + rollup.remaining() - RESERVE_SECONDS

    def has_time(self) -> bool:
        return self._monotonic() < self._deadline


def _scope_item(rollup: Rollup, scope: WorkspaceScope | None, clock: _Clock) -> dict[str, Any]:
    """One scope's rollup item for today."""
    now = rollup.now()
    first, last = _months(now)
    buckets = MonthBuckets(first, last)
    project_ids = _live_projects(rollup.projects, scope)
    read = 0
    complete = True
    for index in range(0, len(project_ids), PROJECT_CHUNK):
        if not clock.has_time():
            complete = False
            break
        chunk = project_ids[index:index + PROJECT_CHUNK]
        for rows in ordered_map(lambda project_id: _project_rows(rollup.projects, scope, project_id), chunk,
                                max_workers=PROJECT_READERS):
            buckets.add_project(rows)
            read += 1
    for month, count in _conversation_counts(rollup.conversations, scope, months_between(first, last)):
        buckets.add_count(month, 'assistant_conversations', count)
    for started in _agent_run_starts(rollup.agents, scope):
        buckets.add_agent_run(started)
    return {
        **rollup_key(scope), 'schema': SCHEMA, 'rolled_up_at': now_iso(), 'first_month': first, 'last_month': last,
        'months': buckets.stored(), 'projects': len(project_ids), 'projects_read': read, 'complete': complete,
        'agent_runs_counted': True,
    }


def _write(rollup: Rollup, scope: WorkspaceScope | None, item: dict[str, Any]) -> bool:
    """Overwrite the scope's item; an incomplete one only where no complete item is stored (the last full figures are
    kept). True when it was written."""
    view = table_view(scope, rollup.aggregates)
    if item['complete']:
        view.put_item(item)
        return True
    try:
        view.put_item(item, ConditionExpression='attribute_not_exists(pk) OR #complete = :partial',
                      ExpressionAttributeNames={'#complete': 'complete'}, ExpressionAttributeValues={':partial': False})
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def _error_code(error: Exception) -> str:
    if isinstance(error, ClientError):
        return str(error.response.get('Error', {}).get('Code') or 'ClientError')
    return type(error).__name__


def _continuation(event: dict) -> tuple[str, int] | None:
    """A hand-over's cursor (the workspace id to start from) and count, or None for a run that starts the day.
    ValueError for a hand-over that names no workspace id or a count out of range (nothing is rolled up)."""
    if event.get('mode') != CONTINUE_MODE:
        return None
    start, count = event.get('from'), event.get('hand_overs')
    if not is_workspace_id(start) or not isinstance(count, int) or not 1 <= count <= MAX_HAND_OVERS:
        raise ValueError('a hand-over names the workspace it starts from and its count')
    return str(start), count


def _deployment_left(rollup: Rollup, failed: dict[str, str]) -> tuple[bool, BranchClosed | None]:
    """Whether the day's first run leaves the deployment's scope (the freeze, the mark, or a read of them that fails:
    then ``failed['deployment']``), and why."""
    try:
        closed = deployment_branch_closed(rollup.workspaces, read_freeze=deployment_frozen)
    except (ClientError, BotoCoreError) as error:  # the deployment's scope fails; the workspaces' still run
        logger.exception("The migration's freeze or the cut-over's mark could not be read; the deployment's adoption "
                         'figures are left')
        failed['deployment'] = _error_code(error)
        return True, None
    if closed:
        logger.info(f"The deployment's adoption figures are left: {branch_closed_because(closed)}")
        metrics.add_metric(name='AdoptionRollupDeploymentFrozen', unit='Count', value=1)
    return bool(closed), closed


def _hand_over(rollup: Rollup, scope: WorkspaceScope, count: int, failed: dict[str, str]) -> bool:
    """Start the next invocation from ``scope``; False (``failed['hand_over']``) when it cannot be."""
    if count > MAX_HAND_OVERS:
        logger.error('Adoption rollup stopped: too many hand-overs', extra={'from': scope.ws})
        failed['hand_over'] = 'TooManyHandOvers'
        return False
    try:
        rollup.hand_over({'mode': CONTINUE_MODE, 'from': scope.ws, 'hand_overs': count})
    except (ClientError, BotoCoreError) as error:
        logger.exception('Adoption rollup could not hand over', extra={'from': scope.ws})
        failed['hand_over'] = _error_code(error)
        return False
    logger.info('Adoption rollup handed over', extra={'from': scope.ws, 'hand_overs': count})
    return True


def handle_event(event: dict, rollup: Rollup) -> dict[str, Any]:
    """Roll up the day's scopes (the module docstring: ``mode`` ``continue`` names a hand-over; any other event starts
    the day); raises ``RollupIncomplete`` at the end when a scope was not written.

    While the migration's freeze is set (shared/migration_freeze.py, M3's cut-over: docs/multi-workspace.md "The
    scheduled jobs") the deployment's scope is left (``AdoptionRollupDeploymentFrozen``; its last figures stay) and
    only the workspaces' are rolled up; so it is once the deployment moved (a mark and no freeze, 7.581.00: counted
    the same, the result's ``skipped`` naming ``deployment_moved``). A freeze or a mark that cannot be read leaves it
    too and counts as that scope's failure (``RollupIncomplete`` at the end), never read as open. A hand-over reads
    neither: it rolls up workspaces only."""
    logger.info('Adoption rollup started', extra={'mode': str(event.get('mode', 'manual'))[:20]})
    continuation = _continuation(event)
    clock = _Clock(rollup)
    failed: dict[str, str] = {}
    closed: BranchClosed | None = None
    workspaces = _active_workspaces(rollup.workspaces)
    if continuation is None:
        left, closed = _deployment_left(rollup, failed)
        scopes: list[WorkspaceScope | None] = [*workspaces] if left else [None, *workspaces]
        count = 0
    else:
        start, count = continuation
        scopes = [scope for scope in workspaces if scope.ws >= start]
    written = partial = kept = 0
    handed_over: str | None = None
    for position, scope in enumerate(scopes):
        name = 'deployment' if scope is None else scope.ws
        if position > 0 and scope is not None and not clock.has_time():
            handed_over = scope.ws if _hand_over(rollup, scope, count + 1, failed) else None
            break
        try:
            item = _scope_item(rollup, scope, clock)
            if not item['complete'] and position > 0 and scope is not None:
                # Cut short, but not the first of this invocation: the next one rolls it up whole.
                handed_over = scope.ws if _hand_over(rollup, scope, count + 1, failed) else None
                break
            stored = _write(rollup, scope, item)
        except (ClientError, BotoCoreError, StuckQuery) as error:
            logger.exception('Adoption rollup of a scope failed', extra={'scope': name})
            failed[name] = _error_code(error)
            continue
        if not stored:
            # Cut short: the last complete figures stay (the view's as_of says when they were made).
            kept += 1
            continue
        written += 1
        partial += int(not item['complete'])
    logger.info('Adoption rollup done', extra={'scopes': len(scopes), 'written': written, 'partial': partial,
                                               'kept': kept, 'failed': len(failed), 'handed_over': handed_over})
    if failed:
        raise RollupIncomplete(failed)
    result: dict[str, Any] = {'scopes': len(scopes), 'written': written, 'partial': partial, 'kept': kept}
    if handed_over is not None:
        result['handed_over'] = handed_over
    if closed == 'moved':
        result['skipped'] = branch_skip(closed)
    return result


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
    rollup = Rollup(
        aggregates=tables['AGGREGATES_TABLE'], projects=tables['PROJECTS_TABLE'],
        workspaces=tables['WORKSPACES_TABLE'], conversations=tables['CONVERSATIONS_TABLE'],
        agents=tables['AGENTS_TABLE'], remaining=lambda: context.get_remaining_time_in_millis() / 1000)
    # The run is recorded in voc-aggregates before ``handle_event`` reads the freeze, and ended after it, whatever
    # happened (shared/scheduled_runs.py): so the migration sees a rollup already under way when its freeze lands.
    with recorded_run(rollup.aggregates, 'adoption_rollup', context, datetime.now(UTC)):
        return handle_event(event or {}, rollup)
