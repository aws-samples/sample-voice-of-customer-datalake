"""A run's flow record in ``voc-engineering``: its copy of the flow, and what the run recorded for the flow's steps.

- ``WS#<ws>#RUN#<run>`` / ``FLOW``: the stored flow's definition as the run's start copied it, in the start's own
  transaction and create-only (``runs.RunStore.start``): a later edit of the flow never changes a run under way, and
  the record shows what ran (D1, D4). ``{kind: flow_copy, workflow_id, revision, definition (the stored JSON text),
  copied_at}``. A run started without a flow has no such row, and runs as before: its coordinator plans from its goal.
- ``STEP#<step>#<kind>`` (``#<at>#<hex>`` for a decision): create-only rows, each with who wrote it and when (D4):
  ``fan_out`` (a map's shards, as the run coordinator listed them; 8.00.00, for a map a compatibility rule read, its
  ``source``, ``rule`` and ``reason``: ``conductor.map_source``), ``done`` (a step the coordinator did itself, a
  board it closed, or (8.00.00) a memory or learning loop step the platform ran, with what it did in ``memory``:
  ``flow/step_memory.py``), ``not_yet_run`` (a step the flow went on without, recorded by the board when the conductor
  first says so; read back since 8.00.00: a memory or learning loop step a run started before recorded so stays
  passed), ``decision`` (a person's Resume at the step's decision point,
  ``runs.RunStore.resume``: its ``at``, in whole seconds, covers every task of the step that ended unfinished by the
  end of that second) and ``verdict``
  (``#<task>``: a quality gate's verdict as the board read it in the deciding final-go task's gate record, for the
  readers that read no gate record), ``inherited`` (7.51.00: a child run's step its parent had done, written by
  the child's start, ``runtime/restart.py``: done without a task here) and ``plan_round`` (7.608.00, ``#<task>``: a
  plan check round's verdict as read from its reviewer's own review, for the readers that read no review) and (8.00.00,
  G173) ``go`` (a person's go on a committing step of an AI-assisted run, ``board/step_go.py``: the step runs once it
  is there, ``dial_steps.py``).

The tasks the board holds for each step (their ``step`` and ``shard``), these rows and META's ``dial`` (the way of
working the run started with) are all the conductor reads (``conductor.conduct``).
"""
from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from engineering.board.model import Task
from engineering.board.store import BoardError, posts_sk
from engineering.flow.conductor import (
    GO,
    NO_GO,
    NO_RECORD,
    UNREAD,
    BoardState,
    Flow,
    FlowError,
    Plan,
    StepTask,
    conduct,
    decided_until,
)
from engineering.flow.dial_steps import LEGACY, run_dial
from engineering.flow.ledger import ReadRecord, newest_final_go, verdict
from engineering.rows import get_row, number_value, run_pk, run_rows, string_attr
from engineering.run_links import review_of
from engineering.runtime.outputs import (
    APPROVE,
    MAX_REVIEW_RECORD_BYTES,
    PLAN_REVIEWER,
    PULL_REQUEST_DRAFT,
    REQUEST_CHANGES,
    REVIEW_FILE,
    review_verdict,
)
from engineering.workspace.layout import parse_agent_key
from shared.aws import is_conditional_check_failure
from shared.ids import is_key_collision
from shared.logging import logger

FLOW_SK: Final = 'FLOW'
STEP_PREFIX: Final = 'STEP#'
FAN_OUT, DONE, NOT_YET_RUN, DECISION, VERDICT = 'fan_out', 'done', 'not_yet_run', 'decision', 'verdict'
#: (7.608.00) A plan check round's verdict as the board read it (``STEP#<check>#plan_round#<task>``), for a reader
#: with no review reader (the run monitor, a report, a Restart).
PLAN_ROUND: Final = 'plan_round'
#: (the fan-out fix) A fan_out row's attribute: the packages the board added to the coordinator's list (a JSON list),
#: those the connection already had a pack for (board/flow_guard.py ``_with_packaged``).
ADDED: Final = 'added'
INHERITED: Final = 'inherited'
#: (8.00.00, G173) A person's go on a committing step of an AI-assisted run (``STEP#<step>#go``: by, at, reason),
#: written by the board (``board/step_go.py``), create-only: the step runs once it is there (``dial_steps.py``).
GO_KIND: Final = 'go'
KINDS: Final = frozenset({FAN_OUT, DONE, NOT_YET_RUN, DECISION, VERDICT, INHERITED, PLAN_ROUND, GO_KIND})
#: The flows kept per warm container (a run's copy never changes once written, so a found one is kept).
CACHED_FLOWS: Final = 64


def flow_item(run_id_pk: str, *, workflow_id: str, revision: int, definition: str, at: str) -> dict[str, Any]:
    """The run's copy of its flow, as plain values for the start's transaction (a resource table's client)."""
    return {'pk': run_id_pk, 'sk': FLOW_SK, 'kind': 'flow_copy', 'workflow_id': workflow_id, 'revision': revision,
            'definition': definition, 'copied_at': at}


def step_sk(step: str, kind: str, suffix: str = '') -> str:
    if kind not in KINDS:
        raise ValueError(f'a step record is one of {sorted(KINDS)}')
    return f'{STEP_PREFIX}{step}#{kind}' + (f'#{suffix}' if suffix else '')


def decision_item(run_id_pk: str, step: str, *, actor: str, at: str, nonce: str) -> dict[str, Any]:
    """A person's decision on a step (their Resume at its decision point), as plain values for the resume's own
    transaction."""
    return {'pk': run_id_pk, 'sk': step_sk(step, DECISION, f'{at}#{nonce}'), 'kind': 'step_record', 'step': step,
            'record': DECISION, 'by': actor, 'at': at}


def verdict_item(run_id_pk: str, step: str, task_id: str, verdict: str, *, actor: str, at: str) -> dict[str, Any]:
    """A gate's verdict as read from its deciding final-go task's record, as plain values (a resource table's put):
    the same row ``FlowRecord.record_verdicts`` writes."""
    return {'pk': run_id_pk, 'sk': step_sk(step, VERDICT, task_id), 'kind': 'step_record', 'step': step,
            'record': VERDICT, 'by': actor, 'at': at, 'task_id': task_id, 'verdict': verdict}


def kept_round(task: Task, found: str, ws: str, run_id: str) -> bool:
    """(7.608.00) Whether a plan check round is kept for the readers with no review reader: a verdict, or a done round
    with no review key of its own (that never changes). Never a ``no_record`` read from a key of its own: the read
    came back empty, which a denied read does too (``WorkspaceStore``'s ``denied_is_missing``), so it is never kept
    for good."""
    return found in (APPROVE, REQUEST_CHANGES) or (found == NO_RECORD and not own_review_key(task, ws, run_id))


def plan_round_items(ws: str, run_id: str, plan: Plan, tasks: Sequence[Task], recorded: Mapping[tuple[str, str], str],
                     *, actor: str, at: str) -> list[dict[str, Any]]:
    """(7.608.00) Each plan check round the plan read and not recorded yet (``recorded``: ``recorded_plan_rounds``)
    that is kept (``kept_round``), as plain values (a resource table's put): the rows
    ``FlowRecord.record_plan_rounds`` writes."""
    return [{'pk': run_pk(ws, run_id), 'sk': step_sk(step, PLAN_ROUND, task.task_id), 'kind': 'step_record',
             'step': step, 'record': PLAN_ROUND, 'by': actor, 'at': at, 'task_id': task.task_id, 'verdict': found}
            for step, rounds in plan.plan_rounds.items()
            for task, found in zip(plan_check_reviews(tasks, step), rounds, strict=False)
            if kept_round(task, found, ws, run_id) and (step, task.task_id) not in recorded]


def step_task(task: Task) -> StepTask:
    return StepTask(task_id=task.task_id, step=task.flow_step, role=task.role, state=task.state, shard=task.shard,
                    updated_at=task.updated_at)


def gate_verdicts(flow: Flow, tasks: Sequence[Task], ws: str, run_id: str, read: ReadRecord | None,
                  recorded: Mapping[tuple[str, str], str]) -> dict[str, str]:
    """Each quality gate step's verdict, by the GO ledger's own rule over that step's tasks (``ledger.verdict``):
    read from the deciding final-go task's gate record with ``read``; without a reader, the verdict the board
    recorded for that task (``STEP#<gate>#verdict#<task>``), else ``unread`` (never a GO)."""
    verdicts: dict[str, str] = {}
    for step in (step for step, item in flow.steps.items() if item.type == 'quality_gate'):
        mine = [task for task in tasks if task.flow_step == step]
        if read is not None:
            found = verdict(mine, ws, run_id, read)
            if found is not None:
                verdicts[step] = found[0]
            continue
        latest = newest_final_go(mine, ws, run_id)
        if latest is not None:
            verdicts[step] = recorded.get((step, latest[0].task_id), UNREAD)
    return verdicts


#: (7.608.00) A plan reviewer's ``voc-review/1`` record by its key, as stored (None: missing or unreadable).
ReadReview = Callable[[str], Mapping[str, Any] | None]


def own_review_key(task: Task, ws: str, run_id: str) -> str:
    """The newest ``voc-review/1`` key a plan reviewer's task recorded of its own (the board took only its holder's
    keys), '' for none."""
    found = [(key.attempt, raw) for raw in task.result_keys if (key := parse_agent_key(raw)) is not None
             and (key.ws, key.run_id, key.kind, key.name, key.agent) == (ws, run_id, 'review', REVIEW_FILE,
                                                                       task.lease_agent)]
    return max(found)[1] if found else ''


def review_reader(read_bytes: Callable[[str, int], bytes | None]) -> ReadReview:
    """(7.608.00) A ``ReadReview`` over a store's bounded read (the board's recorded outputs, the runtime's workspace
    bucket): None for a record missing, over ``MAX_REVIEW_RECORD_BYTES`` or not JSON."""

    def read(key: str) -> Mapping[str, Any] | None:
        try:
            body = read_bytes(key, MAX_REVIEW_RECORD_BYTES)
            record = json.loads(body) if body else None
        except ValueError:   # (the bound's ObjectTooLarge too)
            return None
        return record if isinstance(record, Mapping) else None

    return read


def plan_check_reviews(tasks: Iterable[Task], step: str) -> list[Task]:
    """A plan check's done reviewer tasks, in the order they ended (ties by task id, as the conductor orders them):
    its rounds."""
    return sorted((task for task in tasks if task.flow_step == step and task.role == PLAN_REVIEWER
                   and task.state == 'done'), key=lambda task: (task.updated_at, task.task_id))


def plan_rounds(flow: Flow, tasks: Sequence[Task], ws: str, run_id: str, read: ReadReview | None,
                recorded: Mapping[tuple[str, str], str] | None = None) -> dict[str, tuple[str, ...]]:
    """Each plan check step's rounds (7.608.00): its plan reviewers' done tasks in the order they ended, each its
    record's verdict (``approve``, ``request_changes``) read with ``read``, else as the board recorded it
    (``recorded``, ``STEP#<check>#plan_round#<task>``); ``no_record`` for one with no review of its own, or one
    read that is missing, over its bound or off its shape (its task is done, so it never will read: the check stops
    for a person); ``unread`` for one with no reader that the board has not recorded yet (never a pass on a
    guess)."""
    rounds: dict[str, tuple[str, ...]] = {}
    for step in (step for step, item in flow.steps.items() if item.type == 'plan_check'):
        rounds[step] = tuple(_round(task, step, ws, run_id, read, recorded or {})
                             for task in plan_check_reviews(tasks, step))
    return rounds


def _round(task: Task, step: str, ws: str, run_id: str, read: ReadReview | None,
           recorded: Mapping[tuple[str, str], str]) -> str:
    key = own_review_key(task, ws, run_id)
    if not key:
        return NO_RECORD
    if read is None:
        return recorded.get((step, task.task_id), UNREAD)
    record = read(key)
    verdict_said, _reason = review_verdict(dict(record) if isinstance(record, Mapping) else None)
    return verdict_said if verdict_said in (APPROVE, REQUEST_CHANGES) else NO_RECORD


def recorded_plan_rounds(rows: Iterable[Mapping[str, Any]]) -> dict[tuple[str, str], str]:
    """(7.608.00) The plan check rounds the board recorded, by check step and reviewer task."""
    return {(string_attr(row, 'step'), string_attr(row, 'task_id')): string_attr(row, 'verdict')
            for row in rows if string_attr(row, 'record') == PLAN_ROUND}


def recorded_verdicts(rows: Iterable[Mapping[str, Any]]) -> dict[tuple[str, str], str]:
    """The verdicts the board recorded, by gate step and deciding final-go task."""
    return {(string_attr(row, 'step'), string_attr(row, 'task_id')): string_attr(row, 'verdict')
            for row in rows if string_attr(row, 'record') == VERDICT}


def _latest(*moments: datetime | None) -> datetime | None:
    return max((moment for moment in moments if moment is not None), default=None)


def board_state(tasks: Iterable[Task], rows: Iterable[Mapping[str, Any]], *, cap_reached: bool,
                verdicts: Mapping[str, str] | None = None, draft_pr: bool = False,
                plan_rounds: Mapping[str, tuple[str, ...]] | None = None, review: bool = False,
                dial: str = LEGACY) -> BoardState:
    """The conductor's view of a run: its tasks (each with its step), its step rows and its gates' verdicts; and
    (7.71.04) whether its pull request opens as a draft (``draft_pull_request``); (8.00.00) whether it was started on
    a pull request it reviews (``started_on_pull_request``). A step's decisions are what its latest one covers
    (7.104.00, ``conductor.decided_until``: through the end of the second it was recorded in)."""
    fanned: dict[str, tuple[str, ...]] = {}
    done: set[str] = set()
    inherited: set[str] = set()
    unrun: set[str] = set()
    gos: set[str] = set()
    decisions: dict[str, datetime | None] = {}
    for row in rows:
        step, kind = string_attr(row, 'step'), string_attr(row, 'record')
        if kind == FAN_OUT:
            fanned[step] = tuple(value.get('S', '') for value in row.get('shards', {}).get('L', ()))
        elif kind == DONE:
            done.add(step)
        elif kind == DECISION:
            decisions[step] = _latest(decisions.get(step), decided_until(string_attr(row, 'at')))
        elif kind == INHERITED:
            inherited.add(step)
        elif kind == NOT_YET_RUN:
            unrun.add(step)
        elif kind == GO_KIND:
            gos.add(step)
    return BoardState(tasks=tuple(step_task(task) for task in tasks if task.flow_step), fanned_out=fanned,
                      completed=frozenset(done), decisions=decisions, cap_reached=cap_reached,
                      verdicts=dict(verdicts or {}), inherited=frozenset(inherited), draft_pr=draft_pr,
                      plan_rounds=dict(plan_rounds or {}), not_yet_run=frozenset(unrun), review=review,
                      dial=dial, gos=frozenset(gos))


def draft_pull_request(meta: Mapping[str, Any] | None) -> bool:
    """The run's pull request opens as a draft: its ``META``'s ``pull_request`` (a low-level row), as its start wrote
    it from the flow's settings (``runs.pull_request_mode``)."""
    return string_attr(meta or {}, 'pull_request') == PULL_REQUEST_DRAFT


def started_on_pull_request(meta: Mapping[str, Any] | None) -> bool:
    """(8.00.00) The run was started on a pull request it reviews: its ``META``'s ``review`` (a low-level row) reads
    as the run's own repository's (``run_links.review_of``), as its start wrote it."""
    return review_of(meta or {}) is not None


def cap_reached(meta: Mapping[str, Any] | None) -> bool:
    """The run's ``task_count`` is at its ``max_tasks`` (a low-level META)."""
    if not meta or 'max_tasks' not in meta:
        return False
    return number_value(meta.get('task_count')) >= number_value(meta.get('max_tasks'))


def copied_definition(item: Mapping[str, Any]) -> dict[str, Any]:
    """A ``FLOW`` row's definition as stored (a JSON object); FlowError for one that is not."""
    try:
        definition = json.loads(string_attr(item, 'definition'))
    except ValueError as exc:
        raise FlowError("the run's copy of its flow cannot be read") from exc
    if not isinstance(definition, dict):
        raise FlowError("the run's copy of its flow is not a definition")
    return definition


def parse_flow(item: Mapping[str, Any]) -> Flow:
    """A ``FLOW`` row's definition as the conductor follows it; FlowError for one it cannot read."""
    return Flow.from_definition(copied_definition(item))


@dataclass(frozen=True)
class RunFlow:
    """A run's flow as its readers show it (the run monitor, the reports): the revision its start copied and when,
    the copy itself (as stored, and as the conductor follows it) and the conductor's plan now."""

    revision: int
    copied_at: str
    definition: dict[str, Any]
    flow: Flow
    plan: Plan


def run_flow(client: Any, table: str, ws: str, run_id: str, meta: Mapping[str, Any] | None,
             read: ReadRecord | None = None, tasks: Sequence[Task] | None = None) -> RunFlow | None:
    """The run's flow and plan (its copy, its tasks and step rows read here; its gates' verdicts from their records
    with ``read``, else as the board recorded them), None for a run started without a flow; None too for a copy the
    conductor cannot follow (logged: the record is broken, the reader goes on without it). ``tasks``: the run's tasks
    when the caller read them already (7.51.00: the run overview's lanes)."""
    copy = get_row(client, table, {'pk': {'S': run_pk(ws, run_id)}, 'sk': {'S': FLOW_SK}})
    if copy is None:
        return None
    try:
        definition = copied_definition(copy)
        flow = Flow.from_definition(definition)
    except FlowError:
        logger.exception('engineering: a run\'s copy of its flow cannot be followed', extra={'run_id': run_id})
        return None
    if tasks is None:
        tasks = [Task.from_item(item) for item in run_rows(client, table, ws, run_id, 'TASK#')]
    return RunFlow(revision=number_value(copy.get('revision')), copied_at=string_attr(copy, 'copied_at'),
                   definition=definition, flow=flow,
                   plan=FlowRecord(client, table).plan_of(flow, ws, run_id, tasks, meta, read=read))


class FlowRecord:
    """The run's flow and its step rows on a low-level DynamoDB client. A run's copy of its flow, once read, is kept
    by the instance (at most ``CACHED_FLOWS`` runs): it never changes."""

    def __init__(self, client: Any, table: str) -> None:
        self.client = client
        self.table = table
        self._flows: dict[tuple[str, str], Flow] = {}

    def flow(self, ws: str, run_id: str) -> Flow | None:
        """The run's copy of its flow, or None for a run started without one. One consistent read, then kept (the
        copy is create-only)."""
        key = (ws, run_id)
        if key in self._flows:
            return self._flows[key]
        item = get_row(self.client, self.table, {'pk': {'S': run_pk(ws, run_id)}, 'sk': {'S': FLOW_SK}})
        if item is None:
            return None
        flow = parse_flow(item)
        if len(self._flows) >= CACHED_FLOWS:
            self._flows.pop(next(iter(self._flows)))
        self._flows[key] = flow
        return flow

    def definition(self, ws: str, run_id: str) -> dict[str, Any] | None:
        """The run's copy of its flow as stored (its built-in steps' settings: flow/settings.py), None for a run
        started without one; FlowError for a copy that cannot be read."""
        item = get_row(self.client, self.table, {'pk': {'S': run_pk(ws, run_id)}, 'sk': {'S': FLOW_SK}})
        return None if item is None else copied_definition(item)

    def rows(self, ws: str, run_id: str) -> list[dict[str, Any]]:
        return run_rows(self.client, self.table, ws, run_id, STEP_PREFIX)

    def plan(self, ws: str, run_id: str, tasks: Sequence[Task], meta: Mapping[str, Any] | None,
             read: ReadRecord | None = None) -> Plan | None:
        """The conductor's plan for the run (None: no flow), from its tasks and META as the caller read them."""
        flow = self.flow(ws, run_id)
        return None if flow is None else self.plan_of(flow, ws, run_id, tasks, meta, read=read)

    def plan_of(self, flow: Flow, ws: str, run_id: str, tasks: Sequence[Task], meta: Mapping[str, Any] | None,
                read: ReadRecord | None = None, reviews: ReadReview | None = None) -> Plan:
        """The conductor's plan for the run's ``flow`` (its step rows read here; its gates' verdicts from their
        records with ``read``, else as recorded: ``gate_verdicts``; 7.608.00, its plan checks' rounds from their
        reviewers' records with ``reviews``, else unread: ``plan_rounds``)."""
        rows = self.rows(ws, run_id)
        verdicts = gate_verdicts(flow, tasks, ws, run_id, read, recorded_verdicts(rows))
        return conduct(flow, board_state(tasks, rows, cap_reached=cap_reached(meta), verdicts=verdicts,
                                         draft_pr=draft_pull_request(meta), review=started_on_pull_request(meta),
                                         dial=run_dial(meta),
                                         plan_rounds=plan_rounds(flow, tasks, ws, run_id, reviews,
                                                                 recorded_plan_rounds(rows))))

    def record_verdicts(self, ws: str, run_id: str, plan: Plan, tasks: Sequence[Task], *, actor: str, at: str) -> None:
        """Record each gate's verdict the plan read from its record, for the deciding final-go task (create-only:
        ``STEP#<gate>#verdict#<task>``), so a reader without the gate records (the run monitor) shows it too."""
        for step, found in plan.verdicts.items():
            latest = newest_final_go([t for t in tasks if t.flow_step == step], ws, run_id) \
                if found in (GO, NO_GO) else None
            if latest is not None:
                self.record(ws, run_id, step, VERDICT, actor=actor, at=at, suffix=latest[0].task_id,
                            extra={'task_id': latest[0].task_id, 'verdict': found})

    def record_plan_rounds(self, ws: str, run_id: str, plan: Plan, tasks: Sequence[Task], *, actor: str,
                           at: str) -> None:
        """(7.608.00) Record each plan check round the plan read from its review (create-only:
        ``STEP#<check>#plan_round#<task>``), so a reader with no review reader (the run monitor, a report, a Restart)
        reads it too."""
        for step, rounds in plan.plan_rounds.items():
            for task, found in zip(plan_check_reviews(tasks, step), rounds, strict=False):
                if kept_round(task, found, ws, run_id):
                    self.record(ws, run_id, step, PLAN_ROUND, actor=actor, at=at, suffix=task.task_id,
                                extra={'task_id': task.task_id, 'verdict': found})

    def record(self, ws: str, run_id: str, step: str, kind: str, *, actor: str, at: str,
               shards: Sequence[str] = (), reason: str = '', suffix: str = '',
               extra: Mapping[str, str] | None = None) -> bool:
        """A create-only step row (``fan_out``, ``done``, ``not_yet_run``, ``verdict``, ``plan_round``); False when it
        was there already."""
        item: dict[str, Any] = {'pk': {'S': run_pk(ws, run_id)}, 'sk': {'S': step_sk(step, kind, suffix)},
                                'kind': {'S': 'step_record'}, 'step': {'S': step}, 'record': {'S': kind},
                                'by': {'S': actor}, 'at': {'S': at},
                                **{name: {'S': value} for name, value in (extra or {}).items()}}
        if shards:
            item['shards'] = {'L': [{'S': shard} for shard in shards]}
        if reason:
            item['reason'] = {'S': reason}
        try:
            self.client.put_item(TableName=self.table, Item=item, ConditionExpression='attribute_not_exists(sk)')
        except ClientError as exc:
            if not is_conditional_check_failure(exc):
                raise
            return False
        return True

    def close(self, ws: str, run_id: str, step: str, *, read: Sequence[Task], actor: str, at: str) -> bool:
        """A board's close (``STEP#<step>#done``, create-only), held in its own write to the tasks the closer read for
        the step (``read``), every one of them ended (``POSTS#<step>``, which each post for the step adds to in its
        transaction: ``board/store.py``): a post landing between the closer's read and this write refuses the close,
        ``BoardError`` conflict. A board the closer read empty closes only with no count (``attribute_not_exists``: a
        post since creates it); one with tasks only on its count equal to them (``posts = :read``). A board holding a
        task posted before the count existed (not ``counted``) never closes: its count cannot vouch for what was posted
        since. False when the board was closed already."""
        mine = [task for task in read if task.flow_step == step]
        if any(not task.counted for task in mine):
            raise BoardError('conflict', f'board {step} holds tasks posted before its count existed: it cannot be '
                                         'closed (a person decides: block or stop the run)')
        posts = len(mine)
        pk = {'S': run_pk(ws, run_id)}
        item = {'pk': pk, 'sk': {'S': step_sk(step, DONE)}, 'kind': {'S': 'step_record'}, 'step': {'S': step},
                'record': {'S': DONE}, 'by': {'S': actor}, 'at': {'S': at}}
        try:
            self.client.transact_write_items(TransactItems=[
                {'Put': {'TableName': self.table, 'Item': item, 'ConditionExpression': 'attribute_not_exists(sk)'}},
                {'ConditionCheck': {'TableName': self.table, 'Key': {'pk': pk, 'sk': {'S': posts_sk(step)}},
                                    **({'ConditionExpression': 'posts = :read',
                                        'ExpressionAttributeValues': {':read': {'N': str(posts)}}} if posts else
                                       {'ConditionExpression': 'attribute_not_exists(pk)'})}},
            ])
        except ClientError as exc:
            if is_key_collision(exc, put_index=0):
                return False
            if is_key_collision(exc, put_index=1):
                raise BoardError('conflict', f'a task was posted for board {step} meanwhile: read the flow again '
                                             'before you close it') from exc
            raise
        return True

    def mark_not_yet_run(self, ws: str, run_id: str, plan: Plan, *, actor: str, at: str) -> None:
        """Record each step the plan passed as not yet run (create-only: a step already recorded keeps its row)."""
        recorded = {string_attr(row, 'step') for row in self.rows(ws, run_id)
                    if string_attr(row, 'record') == NOT_YET_RUN}
        for state in plan.not_yet_run():
            if state.step not in recorded:
                self.record(ws, run_id, state.step, NOT_YET_RUN, actor=actor, at=at, reason=state.reason)
