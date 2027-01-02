"""voc-retention: the layout backfills (8.00.00, G113; TENETS.md D5, D8), run by the worker itself, no operator step.

Two releases moved rows to a layout that a workspace's export and hard delete read, and left the rows written before
them in the old one until an operator's script ran:

- ``ws_counter`` (7.616.00): a workspace counter row (``WS#{ws}#METRIC#…`` in voc-aggregates) written before it carries
  no ``ws_counter``, so ``gsi2-by-workspace-counter`` does not list it and the workspace's hard delete may keep it
  (scripts/retention/backfill_ws_counter.py);
- ``plans_registry`` (7.617.00): a plan approved in a workspace before it is in no agents registry
  (``WS#{ws}#AGENT_REGISTRY``), so the workspace's export and delete may miss it
  (scripts/workspaces/plans_registry_backfill.py);
- ``deployment_counters`` (8.00.00, review cdk-01): a deployment counter row (``METRIC#…`` but the watermark's
  ``METRIC#meta``) written before 8.00.00 carries no ``ws_counter`` (``COUNTERS``), so the aggregates rebuild, which
  lists the deployment's counters on ``gsi2-by-workspace-counter`` instead of a Scan, would not see it; the rebuild
  refuses a deployment job by name (``DeploymentCountersBackfillPending``) until the mark is there;
- ``deployment_plans`` (8.00.00, review retention-04 residual): a plan of the deployment approved before the
  deployment's plans registry (``PLAN#deployment_registry``) is in none, so the deployment's erasure by email does not
  reach it unless its approver is the person (jobs/retention/plan_approvers.py). No reader refuses meanwhile: an
  erasure is a legal obligation, and it reaches what is listed.

Here each is a step of the worker's own mode (``MODE``), in that order (``STEPS``), started by every daily retention
window while a mark is missing (``start_if_pending``), and handing over to itself until every mark is written. The
marks are in voc-agents, in the plans' key space, where the export's, the delete's and the rebuild's roles read them
(shared/plans_store.py ``BACKFILL_MARK``, ``COUNTERS_BACKFILL_MARK``, ``DEPLOYMENT_COUNTERS_BACKFILL_MARK``); until a
mark is there, the export, the delete and the rebuild refuse by name (``PlansBackfillPending``,
``CountersBackfillPending``, ``DeploymentCountersBackfillPending``) instead of missing rows. The scripts stay as a
manual fallback; a mark they wrote is taken as done.

Each step is one page of a Scan, keys only, filtered to the rows still in the old layout:

- the counters: voc-aggregates, ``pk``, ``sk`` and ``ws_counter`` alone (the worker's one Scan grant there, the keys
  of the table and its indexes: lib/stacks/retention-person-data.ts ``ScanBriefKeys``), ``begins_with(pk, 'WS#')`` and
  no ``ws_counter``; each workspace counter row found gets it by a conditional UpdateItem (the row still there, still
  none), nothing else is written or deleted;
- the deployment counters: the same Scan, ``begins_with(pk, 'METRIC#')``, not ``METRIC#meta`` and no
  ``ws_counter``; each such row gets ``COUNTERS`` the same conditional way;
- the plans: voc-agents, a plan's ``META`` (``PLAN#…`` / ``META``) with a ``workspace_id``, ``pk``, ``sk`` and
  ``workspace_id`` alone; each well-formed one's registry row is put create-only (``attribute_not_exists(pk)``), so a
  row already there stays byte for byte;
- the deployment's plans: the same Scan, a ``META`` with no ``workspace_id``; each one's row in the deployment's
  registry is put create-only the same way.

**Settled.** A row in the old layout is written only by code older than the release: one still running while the
release deploys (the aggregator in the same stack, the agents API one stack later) could write one after a pass read
past it. So a mark is written only by a full pass that STARTED at least ``SETTLE`` after the step's first pass started:
the first pass lists what is there; a later window starts the second, which lists what an older writer added meanwhile
and writes the mark. A pass that ends unsettled waits for a later window (``waiting``), so no chain loops.

**Progress.** One row per step in voc-aggregates, ``LAYOUTBACKFILL`` / ``{step}``: ``first_at`` (the first pass's
start), ``pass_at`` (this pass's), ``start`` (the Scan's next key), ``step_no``, ``done``, ``fixed`` (rows set or put);
moved conditionally on the ``step_no`` read (``_save``), so two runners never move it back.

Cost: four Scans of voc-aggregates (keys only; billed by the size read) and four of voc-agents (three attributes) per
deployment, once; one UpdateItem per old counter row and one PutItem per old plan; then one GetItem per mark per day.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from jobs.retention.brief_backfill import GENERATION, START, STEP_NO, save_step
from jobs.retention.engineering_lineage import STORE_AGENTS
from shared import plans_store
from shared.agents_store import META_SK
from shared.aws import put_new, update_unless_condition_fails
from shared.earliest_date import EARLIEST_DATE_KEY
from shared.logging import logger
from shared.metric_keys import (
    METRIC_PARTITION_PREFIX,
    WORKSPACE_COUNTER_ATTRIBUTE,
    counter_partition,
    counter_partition_update,
    deployment_counter_partition,
)
from shared.plan_schema import is_plan_id
from shared.project_walk import checked_key, scan_page
from shared.status_words import DONE
from shared.timestamps import parse_iso
from shared.workspace_ids import is_workspace_id

MODE: Final = 'layout_backfills'
STEP_COUNTERS: Final = 'ws_counter'
STEP_PLANS: Final = 'plans_registry'
STEP_DEPLOYMENT_COUNTERS: Final = 'deployment_counters'
STEP_DEPLOYMENT_PLANS: Final = 'deployment_plans'
#: The steps, in order: the counters first (the delete's counter sweep comes before its plans sweep); the deployment
#: counters' (8.00.00, the rebuild's) and the deployment plans' after, so an upgraded deployment's steps keep their order.
STEPS: Final = (STEP_COUNTERS, STEP_PLANS, STEP_DEPLOYMENT_COUNTERS, STEP_DEPLOYMENT_PLANS)
PROGRESS_PK: Final = 'LAYOUTBACKFILL'
FIRST_AT: Final = 'first_at'
STARTED_AT: Final = 'pass_at'   # this pass's start (the stored field keeps its name)
FIXED: Final = 'fixed'
#: How long after a step's first pass started its marking pass may start (the module docstring).
SETTLE: Final = timedelta(hours=12)
#: The rows one Scan page evaluates (its 1 MB read limit applies first).
SCAN_PAGE: Final = 500
#: The worker's own invocations one chain may take before it stops; the next window carries on.
MAX_GENERATIONS: Final = 2000

_PLAN_PREFIX: Final = plans_store.PLAN_PK_PREFIX

Reinvoke = Callable[[dict[str, Any]], Any]


@dataclass(frozen=True)
class Step:
    """One backfill: its mark, the Scan page it reads and what it writes for each row found."""
    name: str
    mark: Mapping[str, str]
    store: str
    scan: Callable[[Any, Mapping[str, Any] | None], tuple[list[Any], dict[str, Any] | None]]
    fix: Callable[[Any, Mapping[str, Any], datetime], bool]


def _counters_page(aggregates: Any, start: Mapping[str, Any] | None) -> tuple[list[Any], dict[str, Any] | None]:
    return scan_page(aggregates, start, ProjectionExpression='#p, #s, #c', Select='SPECIFIC_ATTRIBUTES',
                     FilterExpression='begins_with(#p, :ws) AND attribute_not_exists(#c)', Limit=SCAN_PAGE,
                     ExpressionAttributeNames={'#p': 'pk', '#s': 'sk', '#c': WORKSPACE_COUNTER_ATTRIBUTE},
                     ExpressionAttributeValues={':ws': 'WS#'})


def _counter_fix(partition_of: Callable[[object], str | None]) -> Callable[[Any, Mapping[str, Any], datetime], bool]:
    """A step's fix that sets ``ws_counter`` (``partition_of`` the row's ``pk``) on a counter row that still has none;
    False for any other row, or one gone or set meanwhile."""
    def fix(aggregates: Any, row: Mapping[str, Any], _now: datetime) -> bool:
        value = partition_of(row.get('pk'))
        if value is None or not isinstance(row.get('sk'), str) or WORKSPACE_COUNTER_ATTRIBUTE in row:
            return False
        return update_unless_condition_fails(aggregates, **counter_partition_update(row, value))
    return fix


#: A workspace counter row's fix (``WS#{ws}#COUNTERS``).
_fix_counter: Final = _counter_fix(counter_partition)


def _deployment_counters_page(aggregates: Any,
                              start: Mapping[str, Any] | None) -> tuple[list[Any], dict[str, Any] | None]:
    return scan_page(aggregates, start, ProjectionExpression='#p, #s, #c', Select='SPECIFIC_ATTRIBUTES',
                     FilterExpression='begins_with(#p, :metric) AND #p <> :meta AND attribute_not_exists(#c)',
                     Limit=SCAN_PAGE, ExpressionAttributeNames={'#p': 'pk', '#s': 'sk', '#c': WORKSPACE_COUNTER_ATTRIBUTE},
                     ExpressionAttributeValues={':metric': METRIC_PARTITION_PREFIX, ':meta': EARLIEST_DATE_KEY['pk']})


#: A deployment counter row's fix (``COUNTERS``).
_fix_deployment_counter: Final = _counter_fix(deployment_counter_partition)


def _plans_page(agents: Any, start: Mapping[str, Any] | None) -> tuple[list[Any], dict[str, Any] | None]:
    return scan_page(agents, start, ProjectionExpression='#p, #s, #w', Select='SPECIFIC_ATTRIBUTES',
                     FilterExpression='begins_with(#p, :plan) AND #s = :meta AND attribute_exists(#w)',
                     Limit=SCAN_PAGE, ExpressionAttributeNames={'#p': 'pk', '#s': 'sk', '#w': 'workspace_id'},
                     ExpressionAttributeValues={':plan': _PLAN_PREFIX, ':meta': META_SK})


def _fix_plan(agents: Any, meta: Mapping[str, Any], now: datetime) -> bool:
    """List a plan approved in a workspace in that workspace's registry, create-only; False for a malformed id or one
    already listed."""
    ws = meta.get('workspace_id')
    plan_id = str(meta.get('pk') or '').removeprefix(_PLAN_PREFIX)
    if not (is_workspace_id(ws) and is_plan_id(plan_id)):
        return False
    return put_new(agents, plans_store.registry_row(str(ws), plan_id, now.isoformat()))


def _deployment_plans_page(agents: Any,
                           start: Mapping[str, Any] | None) -> tuple[list[Any], dict[str, Any] | None]:
    return scan_page(agents, start, ProjectionExpression='#p, #s, #w', Select='SPECIFIC_ATTRIBUTES',
                     FilterExpression='begins_with(#p, :plan) AND #s = :meta AND attribute_not_exists(#w)',
                     Limit=SCAN_PAGE, ExpressionAttributeNames={'#p': 'pk', '#s': 'sk', '#w': 'workspace_id'},
                     ExpressionAttributeValues={':plan': _PLAN_PREFIX, ':meta': META_SK})


def _fix_deployment_plan(agents: Any, meta: Mapping[str, Any], now: datetime) -> bool:
    """List a deployment plan in the deployment's plans registry, create-only; False for a malformed id, a plan naming
    a workspace, or one already listed."""
    plan_id = str(meta.get('pk') or '').removeprefix(_PLAN_PREFIX)
    if meta.get('workspace_id') or not is_plan_id(plan_id):
        return False
    return put_new(agents, plans_store.deployment_registry_row(plan_id, now.isoformat()))


STEP_TABLE: Final = {
    STEP_COUNTERS: Step(STEP_COUNTERS, plans_store.COUNTERS_BACKFILL_MARK, 'aggregates', _counters_page, _fix_counter),
    STEP_PLANS: Step(STEP_PLANS, plans_store.BACKFILL_MARK, STORE_AGENTS, _plans_page, _fix_plan),
    STEP_DEPLOYMENT_COUNTERS: Step(STEP_DEPLOYMENT_COUNTERS, plans_store.DEPLOYMENT_COUNTERS_BACKFILL_MARK, 'aggregates',
                                   _deployment_counters_page, _fix_deployment_counter),
    STEP_DEPLOYMENT_PLANS: Step(STEP_DEPLOYMENT_PLANS, plans_store.DEPLOYMENT_PLANS_BACKFILL_MARK, STORE_AGENTS,
                                _deployment_plans_page, _fix_deployment_plan),
}


def progress_key(step: str) -> dict[str, str]:
    return {'pk': PROGRESS_PK, 'sk': step}


def progress(aggregates: Any, step: str) -> dict[str, Any]:
    """A step's row (strongly consistent; ``{}`` before its first page)."""
    item = aggregates.get_item(Key=progress_key(step), ConsistentRead=True).get('Item')
    return dict(item) if isinstance(item, Mapping) else {}


def marked(agents: Any, step: str) -> bool:
    """Whether the step's mark is written (by this worker, the script, or a born deployment's creation)."""
    item = agents.get_item(Key=dict(STEP_TABLE[step].mark), ConsistentRead=True).get('Item')
    return isinstance(item, Mapping)


def pending(agents: Any) -> list[str]:
    """The steps whose mark is missing, in order."""
    return [step for step in STEPS if not marked(agents, step)]


def _stamp(read: Mapping[str, Any], field: str) -> datetime | None:
    value = read.get(field)
    return parse_iso(value) if isinstance(value, str) else None


def waiting(read: Mapping[str, Any], now: datetime) -> bool:
    """A pass ended unsettled and the next may not start yet: a later window starts it."""
    first = _stamp(read, FIRST_AT)
    return read.get(DONE) is True and first is not None and now < first + SETTLE


def step(tables: Mapping[str, Any], name: str, now: datetime) -> bool:
    """One page of step ``name``; True when the step needs no more pages now (marked, or waiting to settle)."""
    aggregates, spec = tables['aggregates'], STEP_TABLE[name]
    target = tables[spec.store]
    if marked(tables[STORE_AGENTS], name):
        return True
    read = progress(aggregates, name)
    if waiting(read, now):
        return True
    new_pass = read.get(DONE) is True or not read
    pass_at = now if new_pass else (_stamp(read, STARTED_AT) or now)
    first_at = _stamp(read, FIRST_AT) or now
    rows, following = spec.scan(target, None if new_pass else checked_key(read.get(START)))
    fixed = sum(spec.fix(target, row, now) for row in rows if isinstance(row, Mapping))
    ended = following is None
    if not save_step(aggregates, progress_key(name), read, {FIRST_AT: first_at.isoformat(), STARTED_AT: pass_at.isoformat(),
                                          START: following, DONE: ended, STEP_NO: int(read.get(STEP_NO) or 0) + 1,
                                          FIXED: int(read.get(FIXED) or 0) + fixed, 'updated_at': now.isoformat()}):
        return False
    if ended and pass_at >= first_at + SETTLE:
        # Create-only: a mark already there (the script's, a born deployment's) stays as it is.
        put_new(tables[STORE_AGENTS], {**spec.mark, 'at': now.isoformat(), 'by': 'voc-retention'})
        logger.info('A layout backfill is marked', extra={'step': name})
    return ended


def _done_or_waiting(tables: Mapping[str, Any], now: datetime) -> bool:
    return all(marked(tables[STORE_AGENTS], name) or waiting(progress(tables['aggregates'], name), now)
               for name in STEPS)


def start_if_pending(tables: Mapping[str, Any], reinvoke: Reinvoke, now: datetime | None = None) -> bool:
    """Start the backfills on their own (``MODE``) while a mark is missing and its step is not waiting: what every
    daily retention window does (handler.py ``_start_layout_backfills``). Best effort: a start that fails is logged and
    the window goes on (the next window starts it again). True when it was started."""
    if STORE_AGENTS not in tables:
        return False
    try:
        if _done_or_waiting(tables, now or datetime.now(UTC)):
            return False
        reinvoke({'mode': MODE, GENERATION: 0})
    except (ClientError, BotoCoreError) as error:
        logger.warning('Could not start the layout backfills', extra={'error_type': type(error).__name__})
        return False
    return True


def run_alone(tables: Mapping[str, Any], event: Mapping[str, Any], has_time: Callable[[], bool], reinvoke: Reinvoke,
              clock: Callable[[], datetime] = lambda: datetime.now(UTC)) -> dict[str, Any]:
    """The backfills as their own invocation, each step in ``STEPS``' order while time is left, then the next
    invocation (at most ``MAX_GENERATIONS``)."""
    generation = event.get(GENERATION, 0)
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
        raise ValueError('a layout backfill generation is not one')
    if STORE_AGENTS not in tables:
        return {'status': 'not_configured'}
    for name in STEPS:
        while not step(tables, name, clock()):
            if not has_time():
                if generation + 1 >= MAX_GENERATIONS:
                    logger.warning('The layout backfills stopped at their invocation cap; the next window resumes them')
                    return {'status': 'stopped'}
                reinvoke({'mode': MODE, GENERATION: generation + 1})
                return {'status': 'continued'}
    return {'status': 'completed', 'pending': pending(tables[STORE_AGENTS])}
