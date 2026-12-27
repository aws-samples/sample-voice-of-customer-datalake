"""The board's side of a run's flow: the conductor's plan read for the run, and the board's checks against it.

In a run started from a flow (its ``FLOW`` copy, ``engineering/flow/record.py``), the board takes a post only for a
step the conductor says is live, for a role that step takes, from a poster it allows (the run coordinator for any
live step, another agent only on a board step that names it a poster, within the board's own rule of who posts for
whom), with the map's shard for a step after a map, and at most one task under way for an agent step (or a shard): a
``SLOT#`` marker in the post's own transaction holds that against a racing post. It launches an agent only for a
task of a live step (a person's own task, posted with no step, too), and (7.51.00) never past the step's
``max_parallel`` agents at work at once. The run coordinator reads the plan (``flow``)
and records the steps it does itself (``step``: an agent step of its own role, a board it closes, a map's shards).
So the model cannot skip a step or take them out of order: what it may do next is the conductor's, from the record.

A run without a flow is as before: a post or launch names no step, and the coordinator plans from its goal. Since
7.71.02 an agent's post that names no step goes to the one live board step that takes its posts (``_poster_board``).
"""
from __future__ import annotations

import json
import posixpath
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from engineering.board.model import FINAL, OPEN, PERSON_PREFIX, Task
from engineering.board.platform_steps import StepRunner, run_ready
from engineering.board.store import COORDINATOR, BoardError, BoardStore, slot_sk, spec_hash
from engineering.connectors.identity import current_ws
from engineering.flow.assertion_record import Read, record_assertions
from engineering.flow.conductor import Flow, FlowError, Plan
from engineering.flow.ledger import FINAL_GO_ROLE, GATE_RUNNER_ROLE, ReadRecord, checked_go, newest_record
from engineering.flow.record import ADDED, DONE, FAN_OUT, FlowRecord, review_reader, step_sk
from engineering.runtime.checkout import check_sparse_path
from engineering.runtime.interface import RuntimeRefused
from shared.logging import logger

NO_FLOW = 'this run follows no flow: a task names no step (the coordinator plans from the run\'s goal)'
#: The longest step id the board takes (shared/workflow_schema.py's ids are at most 64 characters), and shard.
MAX_STEP = 64
MAX_SHARD = 512
#: A quality gate step's type (shared/workflow_schema.py), whose final go judges the patch its gate runner checked.
QUALITY_GATE: Final = 'quality_gate'


@dataclass(frozen=True)
class PostFields:
    """What a post records of the flow: its step and shard, the step's one-task marker ('' for none), the rows that
    must not exist when it lands (``absent``: the step closed, ``STEP#<step>#done``), and whether it may only be
    answered as the equal task it repeats (``retry``: never a new task, which would skip the step's check)."""

    step: str = ''
    shard: str = ''
    slot: str = ''
    absent: tuple[str, ...] = ()
    retry: bool = False


def _step_text(body: Mapping[str, Any], key: str) -> str:
    """A step id (``step``, ``flow_step``: at most ``MAX_STEP`` characters) or a shard (``shard``: a path), '' when
    left out."""
    limit = MAX_SHARD if key == 'shard' else MAX_STEP
    value = body.get(key, '')
    if not isinstance(value, str) or len(value) > limit:
        raise BoardError('invalid', f'"{key}" is a string of at most {limit} characters')
    return value.strip()


def _judges_the_checked_patch(tasks: Sequence[Task], run_id: str, step: str, spec: Mapping[str, Any],
                              read: ReadRecord | None) -> None:
    """A final go's task at a quality gate that names a submitted patch judges the one the gate runner's checks
    passed on: the step's gate runner task that ended last ended done with a GO record (``ledger.checked_go``, the
    rule the GO ledger keeps too), and named the same patch (a revised patch is checked again before its final go).
    A final go that names none judges no tree and can only write a NO-GO (the harness's rule), so the gate's ``fail``
    arrow stays reachable after a gate runner's NO-GO or STOPPED."""
    patch = spec.get('patch')
    if not patch:
        return
    mine = [task for task in tasks if task.flow_step == step]
    checked = checked_go(mine, current_ws(), run_id, read) if read is not None else None
    newest = newest_record(mine, current_ws(), run_id, GATE_RUNNER_ROLE)
    named = json.loads(newest[0].spec).get('patch') if newest is not None else None
    if checked is None or named != patch:
        raise BoardError('invalid', "a final go judges the patch the gate runner's checks passed on: post it once the "
                                    "step's last gate runner task is done with a GO, naming that task's patch")


def _poster_board(plan: Plan, role: str, poster: str) -> str:
    """The step a post that names none goes to (7.71.02): for an agent other than the coordinator, the one live board
    step that names it a poster and takes ``role``'s tasks; '' for none or more than one (the post must name it then).
    A hunter's or builder's task never names its board step, and the first live Bug fixer run's hunters had each
    ``post_subtask`` refused for want of one."""
    found = [state.step for state in plan.live() if plan.flow.steps[state.step].type == 'board'
             and poster in (plan.flow.steps[state.step].params.get('posters') or ()) and role in state.roles]
    return found[0] if len(found) == 1 else ''


def _path(path: str) -> str:
    try:
        return check_sparse_path(path)
    except RuntimeRefused as exc:
        raise BoardError('invalid', str(exc)[:200]) from exc


def _plain(path: str) -> bool:
    """``path`` is a shard as the map takes one: a plain repository path in its one normal form."""
    try:
        return check_sparse_path(path) == path == posixpath.normpath(path)
    except RuntimeRefused:
        return False


def _fan_out_read(plan: Plan, step: str, added: Sequence[str]) -> tuple[dict[str, str] | None, str]:
    """A map's ``fan_out`` row's attributes beside its shards, and its ``reason``: the packages the board added
    (``ADDED``), and (8.00.00) when a compatibility rule read the map (``conductor.map_source``: the PR review flow's
    ``pr_pages`` read as ``pr_files``), the source that ran, the rule and why (tenet 2: never a silent change)."""
    extra: dict[str, str] = {ADDED: json.dumps(list(added))} if added else {}
    state = plan.steps[step]
    if not state.rule:
        return extra or None, ''
    extra.update(source=state.source, rule=state.rule)
    return extra, state.reason


class FlowGuard:
    def __init__(self, store: BoardStore, read: ReadRecord | None = None, outputs: Read | None = None, *,
                 packaged: Callable[[str], Sequence[str]] | None = None, steps: StepRunner | None = None) -> None:
        """``read``: a gate record by its key (``ledger.read_gate_record`` on the workspace), so a quality gate's
        verdict is the GO ledger's; without it, a gate whose final go ended is never taken for a GO. ``outputs``: a
        task's recorded output by its key (7.51.00), which a done step's assertions read (``assertion_record.py``);
        without it, none are recorded. ``packaged`` (the fan-out fix): the packages the run's connection already has
        a pack for, which a map step by packages always covers (none: the coordinator's list stands). ``steps``
        (8.00.00): the runtime's run of a ready platform step (``platform_steps.py``; none: they wait for the
        supervisor's tick)."""
        self.store = store
        self.read = read
        self.outputs = outputs
        self.packaged = packaged
        self.steps = steps
        self.record = FlowRecord(store.client, store.table)
        #: (7.608.00) A plan reviewer's ``voc-review/1`` record by its key, through the recorded outputs' read (none
        #: without it: a plan check's round is then the one the board recorded).
        self.reviews = review_reader(outputs) if outputs is not None else None

    def _flow(self, run_id: str) -> Flow | None:
        """The run's copy of its flow (None: started without one); a copy the conductor cannot follow is the run's
        record broken: a conflict."""
        try:
            return self.record.flow(current_ws(), run_id)
        except FlowError as exc:
            raise BoardError('conflict', f'the run\'s copy of its flow cannot be followed: {exc}') from exc

    def plan(self, run_id: str, tasks: Sequence[Task] | None = None) -> Plan | None:
        """The conductor's plan for the run (None: a run without a flow): its copy of the flow, its tasks, its step
        rows and META's task cap."""
        flow = self._flow(run_id)
        if flow is None:
            return None
        listed = self.store.tasks(current_ws(), run_id) if tasks is None else tasks
        return self.record.plan_of(flow, current_ws(), run_id, listed, self.store.meta(current_ws(), run_id),
                                   read=self.read, reviews=self.reviews)

    def post_fields(self, run_id: str, body: Mapping[str, Any], *, role: str, poster: str, spec: Mapping[str, Any],
                    parent_task: str, person: bool = False) -> PostFields:
        """The step a post is for, checked against the plan (``BoardError`` when it may not be posted now).

        ``poster``: the posting agent's role; ``person``: a person's post, which may name a live step (for any role
        it takes) or none (their own task, off the flow). An equal task still under way is answered as it is (a
        retried post), never refused for its step, and never taken over: the store only answers it (``retry``), so a
        post whose equal task ended meanwhile is refused, not made a new task past the step's check. Every post for a
        step holds, in its own transaction, that the step was not closed (``absent``)."""
        step, shard = _step_text(body, 'flow_step'), _step_text(body, 'shard')
        flow = self._flow(run_id)   # (one read of the run's FLOW row: none, so no task list is read)
        if flow is None:
            if step or shard:
                raise BoardError('invalid', NO_FLOW)
            return PostFields()
        tasks = self.store.tasks(current_ws(), run_id)
        plan = self.record.plan_of(flow, current_ws(), run_id, tasks, self.store.meta(current_ws(), run_id),
                                   read=self.read, reviews=self.reviews)
        if not step and person and not shard:
            return PostFields()
        if not step and poster != COORDINATOR and not person:
            step = _poster_board(plan, role, poster)
        if not step:
            raise BoardError('invalid', "this run follows its flow: name the ready step the task is for (read the "
                                        'flow)')
        shard = _path(shard) if shard else ''
        digest = spec_hash(role, parent_task, spec, step, shard)
        if any(task.spec_hash == digest and task.state not in FINAL for task in tasks):
            return PostFields(step, shard, retry=True)
        refusal = plan.post_refusal(step, role, poster=COORDINATOR if person else poster, shard=shard)
        if refusal is not None:
            raise BoardError(*refusal)
        if plan.flow.steps[step].type == QUALITY_GATE and role == FINAL_GO_ROLE:
            _judges_the_checked_patch(tasks, run_id, step, spec, self.read)
        closed = (step_sk(step, DONE),)
        if plan.flow.steps[step].type not in ('agent', 'plan_check'):
            return PostFields(step, shard, absent=closed)   # (a board or a gate takes several tasks at once)
        # (an agent step, and (7.608.00) a plan check, its reviewer or its planner: one task at a time, its slot)
        ended = sum(task.flow_step == step and task.shard == shard and task.state in FINAL for task in tasks)
        return PostFields(step, shard, slot_sk(step, shard, ended), absent=closed)

    def launch_check(self, run_id: str, task: Task) -> tuple[str, ...]:
        """A launch only for a task of a live step of the run's flow, or a person's own task (posted with no step);
        the rows the launch's own write must find absent (its step's ``STEP#<step>#done``: a close racing the launch
        refuses it)."""
        plan = None if task.role == COORDINATOR else self.plan(run_id)   # (the coordinate task: the store refuses it)
        if plan is None:
            return ()
        if not task.flow_step:
            if task.posted_by.startswith(PERSON_PREFIX):
                return ()
            raise BoardError('conflict', 'the task names no step of the run\'s flow: post its work for a ready step')
        refusal = plan.launch_refusal(task.flow_step)
        if refusal is not None:
            raise BoardError('conflict', refusal)
        self._within_parallel(run_id, plan, task)
        return (step_sk(task.flow_step, DONE),)

    def _within_parallel(self, run_id: str, plan: Plan, task: Task) -> None:
        """A step's ``max_parallel`` (7.51.00, optional): no launch while that many of its agents are at work (a task
        of the step launched or claimed at its attempt and not ended, this one aside)."""
        most = plan.flow.steps[task.flow_step].params.get('max_parallel')
        if type(most) is not int:
            return
        at_work = sum(1 for other in self.store.tasks(current_ws(), run_id)
                      if other.flow_step == task.flow_step and other.task_id != task.task_id and other.state not in FINAL
                      and (other.state != OPEN or (bool(other.launched_agent)
                                                    and other.launched_attempt == other.attempt)))
        if at_work >= most:
            raise BoardError('conflict', f'step {task.flow_step} runs at most {most} agents at once '
                                         f'(max_parallel): launch this one once one of them has ended')

    def view(self, run_id: str, actor: str) -> dict[str, Any]:
        """The ``flow`` op: the plan as data for the run coordinator; each step it passed as not yet run is recorded
        (once, create-only) on the way, and (8.00.00) each ready platform step run first (``platform_steps.py``). The
        run's tasks are listed once (7.608.00), so every record is paired with the tasks its plan was read from."""
        tasks = self.store.tasks(current_ws(), run_id)
        plan = self.plan(run_id, tasks)
        if plan is None:
            return {'flow': None, 'note': NO_FLOW}
        if self.steps is not None:   # (a platform step adds no task: the same list stands)
            plan = run_ready(plan, run_id, actor, self.steps, lambda: self.plan(run_id, tasks))
        at = self.store.now().isoformat()
        self.record.mark_not_yet_run(current_ws(), run_id, plan, actor=actor, at=at)
        if self.read is not None:   # (the verdicts read from their records, kept for the readers without them)
            self.record.record_verdicts(current_ws(), run_id, plan, tasks, actor=actor, at=at)
        if self.outputs is not None:   # (7.608.00: the plan checks' rounds read from their reviews, kept likewise;
            # paired with the very task list the plan read them from, never a second listing)
            self.record.record_plan_rounds(current_ws(), run_id, plan, tasks, actor=actor, at=at)
        if self.outputs is not None:   # (7.51.00: each done step's assertions, recorded once at its attempt)
            record_assertions(self.store.client, self.store.table, current_ws(), run_id, plan,
                              tasks, self.record.rows(current_ws(), run_id),
                              self.store.meta(current_ws(), run_id), self.record.definition(current_ws(), run_id),
                              self.outputs, actor=actor, at=at)
        return {'flow': plan.view()}

    def step(self, run_id: str, body: Mapping[str, Any], actor: str) -> dict[str, Any]:
        """The ``step`` op: ``{step, action: complete}`` (an agent step of the coordinator's own role, or a board it
        closes) or ``{step, action: fan_out, shards}`` (a map's shards: repository paths, each once, at most its
        ``shard_cap``), recorded create-only; the plan after it is answered."""
        step, action = _step_text(body, 'step'), body.get('action')
        tasks = self.store.tasks(current_ws(), run_id)   # (the plan's read, which a board's close is held to)
        plan = self.plan(run_id, tasks)
        if plan is None:
            raise BoardError('conflict', NO_FLOW)
        at = self.store.now().isoformat()
        if action == 'complete':
            refusal = plan.complete_refusal(step)
            if refusal is not None:
                raise BoardError('conflict', refusal)
            if plan.flow.steps[step].type == 'board':
                # Held in its own write to the tasks this plan read for it, all ended: a post since refuses it.
                recorded = self.record.close(current_ws(), run_id, step, read=tasks, actor=actor, at=at)
            else:
                recorded = self.record.record(current_ws(), run_id, step, DONE, actor=actor, at=at)
        elif action == 'fan_out':
            raw = body.get('shards')
            if not isinstance(raw, list) or not all(isinstance(shard, str) for shard in raw):
                raise BoardError('invalid', '"shards" is a list of repository paths')
            # (the fan-out fix: each path in its one normal form, so `./calculator` is the package `calculator`, whose
            # pack it is, never a second package of its own; a duplicate after it is refused as any is)
            shards = [posixpath.normpath(_path(shard)) for shard in raw]
            refusal = plan.fan_out_refusal(step, shards)
            if refusal is not None:
                raise BoardError('conflict', refusal)
            shards, added = self._with_packaged(run_id, plan, step, shards)
            extra, reason = _fan_out_read(plan, step, added)
            recorded = self.record.record(current_ws(), run_id, step, FAN_OUT, actor=actor, at=at, shards=shards,
                                          extra=extra, reason=reason)
            after = self.plan(run_id)
            return {'step': step, 'recorded': recorded, 'shards': shards, 'added': added,
                    'flow': None if after is None else after.view()}
        else:
            raise BoardError('invalid', '"action" is complete or fan_out')
        after = self.plan(run_id)
        return {'step': step, 'recorded': recorded, 'flow': None if after is None else after.view()}

    def _with_packaged(self, run_id: str, plan: Plan, step: str, shards: list[str]) -> tuple[list[str], list[str]]:
        """(the fan-out fix, the b- check of 7.218.00) A map step by packages covers every package the run's
        connection already has a pack for, whatever the coordinator listed: its shards, then those it left out, in
        order, up to the step's ``shard_cap``; and which were added. A refresh so never skips a package it has
        knowledge of (the coordinator once listed calculator only, and tests' notes were lost)."""
        flow_step = plan.flow.steps[step]
        if self.packaged is None or flow_step.params.get('shard_by') != 'packages':
            return shards, []
        cap = int(flow_step.params.get('shard_cap', 200))
        # (the shards are normal already, `step`; a stored path the shard rule refuses is never added, since its
        # mapper's task could never be posted and the map would wait for it for ever)
        missing = [package for package in self.packaged(run_id) if package not in shards and _plain(package)]
        added = missing[:max(0, cap - len(shards))]
        if len(added) < len(missing):
            logger.warning('engineering board: a map step\'s shard cap left packages with a pack out', extra={
                'run_id': run_id, 'step': step, 'left_out': len(missing) - len(added), 'cap': cap})
        return [*shards, *added], added
