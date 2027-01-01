"""The conductor: which steps of a run's flow come next, from the flow's graph and the board's state. Pure (no AWS).

A run started from a flow keeps a copy of its ``voc-workflow/2`` definition (``record.py``); the conductor reads that
copy and what the board holds for each step (the tasks posted for it, the run coordinator's own records of a step
it did, a map's shards, a person's decisions) and says, for every step, where it is:

- ``waiting``: a step before it has not finished;
- ``ready``: its turn (tasks may be posted and launched for it, or the run coordinator does it itself);
- ``running``: tasks of it are under way (more may still be posted where the step takes several);
- ``collecting``: a board whose posters are still at work: it takes their posts, and the coordinator's, before its
  turn comes;
- ``done``; ``not_yet_run``: a step the flow went on without (a step after a map a person passed without shards, or
  a memory or learning loop step a run started before 8.00.00 recorded so, ``BoardState.not_yet_run``); ``passed``: a
  person went past it (a human decision point, or a step that stopped);
- ``blocked``: one of its tasks ended without being done (failed, or needing a person) and nobody decided since;
  ``stopped``: the runtime cannot do it and the flow cannot go on without it; ``human``: a human decision point the
  flow reached. Each of these three puts the run at a person, the step named;
- ``awaiting_go`` (8.00.00, G173): a committing step of an AI-assisted run, at a person until a person's go on it
  (``dial_steps.py``); a Human-driven run's committing step is ``stopped`` before it. Both put the run at a person;
- ``skipped``: on a way the flow did not take (a quality gate's other arrow).

What each step type means here:

- ``agent``: one task for its role, done when that task is done. An agent of the coordinator's own role (a Feature's
  plan) is the run coordinator's to do: it records the step done itself (``complete``).
- ``map`` (``shard_by: packages``): the run coordinator lists the packages from its checkout (``fan_out``, at most the
  map's ``shard_cap``); every agent step between the map and its reduce then takes one task per shard and is done
  when every shard's task is. (8.00.00, G248) ``history`` and ``pr_pages``: the shards are pages, ``history/<n>`` and
  ``pr_pages/<n>`` (``outputs.page_shard``: the repository's history, 50 commits a page, and its pull requests, 20 a
  page), which the coordinator counts with ``read_history_page`` / ``read_pull_requests`` and lists, each from 1 to
  the cap, once (``fan_out_refusal``); such a map runs only when every step after it is a page reader's
  (``outputs.PAGE_READERS``: the mapper, whose tools read its page), else it stops at a person. (8.00.00)
  ``pr_files``: the shards are groups of the changed files of the pull request the run reviews (``pr_files/<n>``, 10
  files a page with their diff, the pull request its start recorded), which the coordinator counts with
  ``read_pull_request_files``; their reader is the PR reviewer. A map by ``pr_pages`` for the PR reviewer, in a run
  started on a pull request, is read as ``pr_files`` (``map_source``: ``shared/review_flows.py``'s rule
  ``PR_PAGES_REVIEW``, the PR review flow saved before 8.00.00), named in its view and on its ``fan_out`` row.
- ``reduce``: where the map's shards meet, done once every shard of the agent steps before it is (the next step reads
  their results).
- ``board``: tasks for its claimers, posted by the run coordinator and by its posters (each within the board's own
  rule of who posts for whom), while its posters still run too; done when the coordinator closes it, with nothing
  under way (``until: caps``: only once the run's task cap is reached; an empty board only when an agent other than
  the coordinator was to post on it).
- ``quality_gate``: the gate runner's and the revisers' tasks, and the final go's once a gate runner's task is done;
  its verdict is the GO ledger's (``ledger.py``, read for the conductor into ``BoardState.verdicts``): ``go`` (its
  ``pass`` arrow) only for a final go that ended done with a GO record, ``no_go`` (its ``fail`` arrow, to a human
  decision point) for anything else, and a verdict the reader could not read keeps the gate running, never a GO. The
  broker still opens a pull request only for a gate record's GO on the exact tree.
- ``plan_check`` (7.608.00): the planner's plan reviewed before any build. Each round is a plan reviewer's task,
  its verdict the one its ``voc-review/1`` record says (``BoardState.plan_rounds``, read for the conductor, the plan it
  judged named in it): ``approve`` takes its ``pass`` arrow; ``request_changes`` sends the plan back to the planner (a
  hunter's task at this step, or the run coordinator itself for a Feature's plan) and then to the reviewer again, at
  most ``max_rounds`` times (2); one more ``request_changes`` takes its ``fail`` arrow, to a person. A verdict not read
  yet keeps it running, never a pass.
- ``memory`` and ``learning_loop`` (8.00.00, the platform's steps, ``PLATFORM_STEPS``): ready when their turn comes,
  with no role, and done once the platform recorded them (``STEP#<step>#done``, with what they did:
  ``flow/step_memory.py``): the board runs a ready one as the run coordinator reads the flow (``board/flow_guard.py``),
  through the runtime's ``flow_step`` (``runtime/flow_steps.py``), and the supervisor's tick runs one still ready. A
  memory read recalls the memories for the steps after it (their agents' briefs take them); a memory write and a
  learning loop run the run's Learn over the attempts so far (``learning/loop.py`` ``learn_at_step``), so the lessons
  reach the later agents of those roles. A run started before 8.00.00 that recorded such a step ``not_yet_run``
  keeps it so (its release went on without it). ``self_improvement``: not run by a flow, and it is the whole of its
  flow's work, so it stops at a person.
- ``stop_at_pr``: the flow ends at the pull request, ready for review or a draft as the run's ``META`` says
  (``BoardState.draft_pr``, 7.71.04: its words were always "the draft pull request", which a run's coordinator
  repeated for one ready for review); the broker's dial still decides whether one is opened (and since 8.00.00
  the run's own, before each committing step: ``dial_steps.py``);
  ``end``: the flow ends, at a person when its status is ``needs_human``.

A child run (7.51.00: a person's Resume of an ended run) takes the steps its parent had done as done
(``BoardState.inherited``), never a quality gate's: a gate judges again in the run whose patch it judges.

A person's decision on a step (a Resume of the run at that step's decision point, ``runs.RunStore.resume``) passes a
human decision point or a stopped step, and gives a blocked step another try: since 7.104.00 a step is blocked only by
a task that ended without being done after its latest decision (``decided_since``: a task's ``updated_at`` never moves
once it has ended), so one decision covers every failed task the step had when it was decided, on every shard after a
map, a gate's or a board's two at a person included, and a decision recorded before 7.104.00 too (7.71.04 counted one
failed task per decision). A task that ends unfinished after the second the decision was recorded in blocks the step
again, on its own shard too (``decided_since`` states the window and why it is accepted).
After a decision the step is ready again, its task at a person posted again by the Resume itself
(``runtime/step_retry.py``): the conductor's plan says nothing more of it (7.104.00: 7.71.04's ``RETRY`` reason, which
told the coordinator to post it, repeated that post).
Several ways at once are followed together; a step after a join waits for every way that was taken. The flow has
finished when no step is live and an end was reached.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Final

from engineering.board.store import COORDINATOR
from engineering.flow.dial_steps import LEGACY, STOP, gate_commit_refusal, hold
from engineering.flow.ledger import FINAL_GO_ROLE
from engineering.flow.ledger import GATE_RUNNER_ROLE as GATE_RUNNER
from engineering.runtime.outputs import (
    APPROVE,
    PAGE_READERS,
    PAGE_SOURCES,
    PLAN_REVIEWER,
    REQUEST_CHANGES,
    page_shard,
)
from shared.review_flows import PR_PAGES_REVIEW, PR_PAGES_REVIEW_REASON, PR_PAGES_REVIEW_SOURCE, pr_pages_review_maps
from shared.timestamps import parse_iso
from shared.workflow_engineering import NODE_STOP_AT_PR, SCHEMA_V2, VERDICT_STEPS

#: A quality gate step's verdict, as the GO ledger reads it (``flow/ledger.py``; ``record.py`` reads it for the
#: conductor), and the one a reader without the gate records cannot tell yet.
GO, NO_GO, UNREAD = 'go', 'no_go', 'unread'
#: (7.608.00) A plan check round with no review of its own (its task done with none recorded: a person moved it, say):
#: never read as a verdict; the check stops for a person.
NO_RECORD: Final = 'no_record'

WAITING, READY, RUNNING, COLLECTING = 'waiting', 'ready', 'running', 'collecting'
DONE, NOT_YET_RUN, PASSED = 'done', 'not_yet_run', 'passed'
BLOCKED, STOPPED, HUMAN = 'blocked', 'stopped', 'human'
#: (8.00.00, G173) A committing step of an AI-assisted run whose turn has come: it waits for a person's go on it
#: (``dial_steps.py``), which only that go passes (a Resume alone does not).
AWAITING_GO: Final = 'awaiting_go'
SKIPPED = 'skipped'
#: A step whose way goes on past it.
COMPLETE: Final = frozenset({DONE, NOT_YET_RUN, PASSED})
#: A step that takes tasks now (posts and launches for it).
LIVE: Final = frozenset({READY, RUNNING, COLLECTING})
#: A step that puts the run at a person.
HALTED: Final = frozenset({BLOCKED, STOPPED, HUMAN, AWAITING_GO})

#: The run's outcome as the flow says it.
GOING, AT_A_PERSON, FINISHED = 'running', 'needs_human', 'finished'
#: The decision point a run waits at for a step of its flow (``RunStore.needs_human``): ``flow:<step>``.
DECISION_PREFIX: Final = 'flow:'

#: A board task's states (engineering.board.model; the board's tests hold the two together).
TASK_DONE: Final = 'done'
TASK_ENDED: Final = frozenset({'done', 'failed', 'needs_human'})

#: The map shard sources the runtime has: the run coordinator lists the repository's packages from its checkout, or
#: (8.00.00, G248) the pages of its history or of its pull requests, or (8.00.00) of the changed files of the pull
#: request the run reviews (``outputs.PAGE_SOURCES``).
SHARD_SOURCES: Final = frozenset({'packages', *PAGE_SOURCES})
#: A quality gate step's tasks: the gate runner's (packs and review rounds), the revisers' (a blocking finding's fix,
#: committed and reviewed) and, once a gate runner's task is done, the final go's.
GATE_ROLES: Final = (GATE_RUNNER, 'fixer', 'builder', 'committer', 'commit-reviewer', FINAL_GO_ROLE)
TERMINALS: Final = frozenset({'end', NODE_STOP_AT_PR})

#: (8.00.00) The steps the platform does itself, no agent's task: what each does while it is ready.
PLATFORM_STEPS: Final = frozenset({'memory', 'learning_loop'})
PLATFORM_READY: Final = {
    'memory': ('the platform runs this step as you read the flow: a read recalls the memories for the steps after '
               "it, a write the run's lessons so far"),
    'learning_loop': "the platform runs this step as you read the flow: the run's Learn over the attempts so far",
}
#: (8.00.00) A memory or learning loop step a run started before 8.00.00 recorded ``not_yet_run``: kept so.
PASSED_BEFORE: Final = 'passed without being run by the release this run started on (its record says so)'
#: (8.00.00) What the run coordinator does at a ready platform step.
PLATFORM_NEXT: Final = 'post nothing: the platform runs it as you read the flow (read the flow again while it is ready)'
#: Where a flow's ``stop_at_pr`` ends it, as the run's pull request opens (``BoardState.draft_pr``).
PR_END: Final = {False: 'the flow ends at the pull request, ready for review',
                 True: 'the flow ends at the draft pull request'}
SELF_IMPROVEMENT_STOP: Final = ("the coach's self-improvement step is not run by a flow yet, and the flow has nothing "
                                'to do without it: a person decides')
#: What the run coordinator does at a live step of each kind (platform text, shown with the step's settings).
NEXT: Final = {
    'agent': 'post one task for its role (post_task with this step), then launch its agent (launch_agent)',
    'coordinator': 'do this step yourself, then record it done (complete_step)',
    'map': "list the repository's packages from your checkout, at most its shard_cap, and record them (fan_out)",
    'shards': 'post one task per shard left (post_task with this step and the shard), then launch each one',
    'board': 'post tasks for its claimers and launch them; close it (complete_step) once everything on it is done',
    'quality_gate': "post the gate runner's task, the revisers' for a blocking finding, then the final go's",
    'plan_check': ("post the plan reviewer's task (it reads the newest plan); when it asks for changes, have the "
                   'planner write the plan again (a hunter task at this step, or write it yourself for your own plan), '
                   'then post the reviewer\'s task again'),
    'memory': PLATFORM_NEXT,
    'learning_loop': PLATFORM_NEXT,
}
#: (8.00.00, G248) What the run coordinator does at a ready map by pages, by its ``shard_by``.
NEXT_PAGES: Final = {
    'history': ('count the pages of the repository\'s history with read_history_page (page 1 says how many), then '
                'record history/1 to history/<the last>, at most its shard_cap (fan_out)'),
    'pr_pages': ('count the pages of the repository\'s pull requests with read_pull_requests (page 1 says how many), '
                 'then record pr_pages/1 to pr_pages/<the last>, at most its shard_cap (fan_out)'),
    'pr_files': ('count the pages of the changed files of the pull request the run reviews with '
                 'read_pull_request_files (page 1 says how many), then record pr_files/1 to pr_files/<the last>, at '
                 'most its shard_cap (fan_out)'),
}


class FlowError(ValueError):
    """A definition the conductor cannot follow (not an engineering flow, or one with a cycle)."""


@dataclass(frozen=True)
class Step:
    id: str
    type: str
    title: str
    params: Mapping[str, Any]
    instructions: str = ''


@dataclass(frozen=True)
class Arrow:
    source: str
    target: str
    label: str = ''


def _topological(ids: Sequence[str], arrows: Sequence[Arrow]) -> tuple[str, ...]:
    """The steps in an order where every arrow goes forward (definition order among equals); FlowError on a cycle."""
    into = dict.fromkeys(ids, 0)
    out: dict[str, list[str]] = {step: [] for step in ids}
    for arrow in arrows:
        into[arrow.target] += 1
        out[arrow.source].append(arrow.target)
    rank = {step: index for index, step in enumerate(ids)}
    ready = deque(step for step in ids if not into[step])
    order: list[str] = []
    while ready:
        step = ready.popleft()
        order.append(step)
        for after in sorted(out[step], key=rank.__getitem__):
            into[after] -= 1
            if not into[after]:
                ready.append(after)
    if len(order) != len(ids):
        raise FlowError('the flow has a cycle: the runtime follows only a flow whose arrows all go forward')
    return tuple(order)


def _regions(steps: Mapping[str, Step], arrows: Sequence[Arrow], order: Sequence[str]) -> dict[str, str]:
    """Each step between a map and the reduce its shards meet at, mapped to that map (the nearest one)."""
    out: dict[str, list[str]] = {step: [] for step in steps}
    for arrow in arrows:
        out[arrow.source].append(arrow.target)
    region: dict[str, str] = {}
    for map_id in (step for step in order if steps[step].type == 'map'):
        seen: set[str] = set()
        queue = deque(out[map_id])
        while queue:
            step = queue.popleft()
            if step in seen or steps[step].type in TERMINALS | {'reduce'}:
                continue
            seen.add(step)
            region[step] = map_id   # (a later map in the order is a nearer one)
            queue.extend(out[step])
    return region


def _texts(item: Mapping[str, Any], *keys: str) -> tuple[str, ...]:
    """The string values of ``keys`` in ``item``, '' for one missing or not a string."""
    return tuple(value if isinstance(value := item.get(key), str) else '' for key in keys)


@dataclass(frozen=True)
class Flow:
    """A ``voc-workflow/2`` definition as the conductor follows it."""

    steps: Mapping[str, Step]
    arrows: tuple[Arrow, ...]
    order: tuple[str, ...]
    #: The steps between a map and its reduce, each to its map: an agent step there takes one task per shard.
    region: Mapping[str, str]
    #: (8.00.00) Its maps by ``pr_pages`` for the PR reviewer (``review_flows.pr_pages_review_maps``), which a run
    #: started on a pull request reads as ``pr_files`` (``map_source``).
    pr_pages_reviews: frozenset[str] = frozenset()

    @classmethod
    def from_definition(cls, definition: Mapping[str, Any]) -> Flow:
        if definition.get('schema') != SCHEMA_V2:
            raise FlowError(f'a run follows an engineering flow ({SCHEMA_V2})')
        nodes, edges = definition.get('nodes'), definition.get('edges')
        if not isinstance(nodes, list) or not isinstance(edges, list):
            raise FlowError('a flow has its steps and its arrows')
        steps: dict[str, Step] = {}
        for node in nodes:
            data = node.get('data') if isinstance(node, Mapping) else None
            if not isinstance(data, Mapping) or not isinstance(node.get('id'), str) or node['id'] in steps:
                raise FlowError('every step has its own id and its data')
            params = data.get('params')
            (kind,), (title, instructions) = _texts(node, 'type'), _texts(data, 'title', 'instructions')
            steps[node['id']] = Step(id=node['id'], type=kind, title=title, instructions=instructions,
                                     params=params if isinstance(params, Mapping) else {})
        arrows = tuple(Arrow(*_texts(edge, 'source', 'target', 'label')) for edge in edges if isinstance(edge, Mapping))
        if len(arrows) != len(edges) or any(a.source not in steps or a.target not in steps for a in arrows):
            raise FlowError('every arrow joins two steps of the flow')
        order = _topological(list(steps), arrows)
        return cls(steps=steps, arrows=arrows, order=order, region=_regions(steps, arrows, order),
                   pr_pages_reviews=pr_pages_review_maps(definition))

    def into(self, step: str) -> list[Arrow]:
        return [arrow for arrow in self.arrows if arrow.target == step]


@dataclass(frozen=True)
class StepTask:
    """A board task as the conductor reads it: the step it was posted for, and the map's shard it works on."""

    task_id: str
    step: str
    role: str
    state: str
    shard: str = ''
    updated_at: str = ''


@dataclass(frozen=True)
class BoardState:
    """What the run recorded for its flow's steps."""

    tasks: tuple[StepTask, ...] = ()
    #: A map's shards, as the run coordinator listed them (``fan_out``).
    fanned_out: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    #: The steps the run coordinator recorded done itself (its own agent steps, a closed board).
    completed: frozenset[str] = frozenset()
    #: The steps a person decided (a Resume at the step's decision point), each with the latest task end its latest
    #: decision covers (``decided_until``; None when none of its times reads): a task of it that ended without being
    #: done by then is covered (``decided_since``).
    decisions: Mapping[str, datetime | None] = field(default_factory=dict)
    #: The run's task cap is reached (a board ``until: caps`` closes only then).
    cap_reached: bool = False
    #: Each quality gate step's verdict, as the GO ledger reads it (``go``, ``no_go``; ``unread`` where the reader
    #: cannot read the gate records: never a GO).
    verdicts: Mapping[str, str] = field(default_factory=dict)
    #: (7.608.00) Each plan check step's rounds: its reviewers' verdicts (``APPROVE``, ``REQUEST_CHANGES``;
    #: ``NO_RECORD`` for no review that reads; ``UNREAD`` for one not read yet), by its done reviewer tasks in the order
    #: they ended.
    plan_rounds: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    #: A child run's steps its parent had done (7.51.00, ``record.py`` ``inherited``): done here without a task.
    inherited: frozenset[str] = frozenset()
    #: (7.71.04) The run's pull request opens as a draft (its ``META``'s ``pull_request``): how its end is worded.
    draft_pr: bool = False
    #: (8.00.00) The steps the run recorded ``not_yet_run`` (``STEP#<step>#not_yet_run``): a memory or learning loop
    #: step one names was passed by the release the run started on, and stays passed.
    not_yet_run: frozenset[str] = frozenset()
    #: (8.00.00) The run was started on a pull request it reviews (its ``META``'s ``review``): ``map_source``.
    review: bool = False
    #: (8.00.00, G173) The way of working the run started with (its META's ``dial``, ``dial_steps.run_dial``;
    #: ``dial_steps.LEGACY`` for a run started before 8.00.00): what the dial makes of its committing steps.
    dial: str = LEGACY
    #: (8.00.00) The committing steps a person gave their go on (``STEP#<step>#go``).
    gos: frozenset[str] = frozenset()


@dataclass(frozen=True)
class StepState:
    step: str
    type: str
    status: str
    reason: str = ''
    #: The roles it takes tasks for now (none: the run coordinator does it itself, or it takes none).
    roles: tuple[str, ...] = ()
    #: A step after a map: the shards with no task under way or done yet.
    shards_left: tuple[str, ...] = ()
    #: A quality gate's: ``go`` or ``no_go``.
    verdict: str = ''
    #: The tasks posted for it so far (a board's: an empty board closes only when an agent other than the coordinator
    #: was to post on it).
    task_count: int = 0
    #: (8.00.00) A map's: the source its shards come from, as read (``map_source``), and the compatibility rule that
    #: read it so ('' for none: its ``shard_by``).
    source: str = ''
    rule: str = ''


@dataclass(frozen=True)
class _Tally:
    done: bool
    live: bool
    failures: int


def map_source(flow: Flow, board: BoardState, step: Step) -> tuple[str, str]:
    """(8.00.00) The source a map step's shards come from, and the compatibility rule that read it ('' for none).

    The one rule (``shared/review_flows.py`` ``PR_PAGES_REVIEW``): a map by ``pr_pages`` with only PR reviewer steps up
    to its reduce (``Flow.pr_pages_reviews``), in a run started on a pull request (``BoardState.review``), is the PR
    review flow saved before 8.00.00, whose map meant the pages of that one pull request: it reads ``pr_files``. Every
    other map reads its ``shard_by`` (a ``pr_pages`` map for mappers: the repository's pull requests, G248). The
    stored flow is never changed (D1); the view and the map's ``fan_out`` row name the rule (tenet 2)."""
    shard_by = str(step.params.get('shard_by', ''))
    if board.review and step.id in flow.pr_pages_reviews:
        return PR_PAGES_REVIEW_SOURCE, PR_PAGES_REVIEW
    return shard_by, ''


def decided_until(at: str | int) -> datetime | None:
    """The latest task end a person's decision covers (``decided_since``): the end of the second it was recorded in.
    ``at`` is a board time (a decision row's, ISO 8601; one without a zone read as UTC) or whole epoch seconds (a
    Resume's ``resumed_epoch``; 0: none). None when ``at`` does not read."""
    if isinstance(at, str):
        moment = parse_iso(at)
    else:
        moment = datetime.fromtimestamp(at, UTC) if at > 0 else None
    return None if moment is None else moment.replace(microsecond=999_999)


def decided_since(decided: datetime | None, at: str) -> bool:
    """A person's decision covering task ends until ``decided`` (``decided_until``; None: none) came at or after the
    board time ``at`` (a task's ``updated_at``, which never moves once the task has ended): the rule both for a step's
    decision covering its failed tasks (7.104.00) and for a Resume reopening a done coordinate task
    (``runtime/board_bus.py``). Never for a time that does not parse.

    The accepted window: a decision is recorded in whole seconds (its row's ``at`` and the run's ``resumed_epoch``,
    ``RunStore.resume``) and covers through the end of its second, so a task that ends without being done after the
    decision, within the rest of that second, is covered as if it had ended before it and does not block its step (its
    shard) again. Accepted because a run's agents are held while it waits at a person, and a Resume's
    ``signal_detailed`` resumes them before the decision is recorded (``runtime/handler.py`` ``signal_action``): only
    an agent that Resume itself has just continued could end a task in that window. The coordinate task's reopen
    accepts the same window: a coordinate task a coordinator finished done in the second of a person's Resume is
    reopened for the coordinator that Resume launches, which is what the Resume asked for."""
    ended = parse_iso(at)
    return decided is not None and ended is not None and ended <= decided


def _tally(tasks: Sequence[StepTask], decided: datetime | None) -> _Tally:
    """``failures``: the tasks that ended without being done after the step's latest decision (``decided``)."""
    return _Tally(done=any(task.state == TASK_DONE for task in tasks),
                  live=any(task.state not in TASK_ENDED for task in tasks),
                  failures=sum(task.state in TASK_ENDED and task.state != TASK_DONE
                               and not decided_since(decided, task.updated_at) for task in tasks))


def _times(count: int) -> str:
    return f'{count} time' if count == 1 else f'{count} times'


def no_go_reason(requests: int, most: int) -> str:
    """(7.608.00) Why a plan check takes its fail arrow: its reviewer asked for changes ``requests`` times, and the
    plan went back to its planner ``most`` times (``max_rounds``, the most its check allows)."""
    return (f'its reviewer asked for changes {_times(requests)}, and the plan went back to its planner '
            f'{_times(most)}, the most its check allows (max_rounds {most}): its fail arrow goes to a person')


Refusal = tuple[str, str]


@dataclass(frozen=True)
class Plan:
    """Every step's state, in the flow's order, and where the run stands: ``running``, ``needs_human`` at ``at``, or
    ``finished`` at ``at`` (the end it reached)."""

    flow: Flow
    steps: Mapping[str, StepState]
    outcome: str
    at: str = ''
    reason: str = ''
    #: The gates' verdicts it was given (``BoardState.verdicts``), whether or not their turn has come.
    verdicts: Mapping[str, str] = field(default_factory=dict)
    #: (7.608.00) The plan checks' rounds it was given (``BoardState.plan_rounds``), to keep for the readers without
    #: the reviews (``FlowRecord.record_plan_rounds``).
    plan_rounds: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    #: The run's task cap is reached (a board ``until: caps`` closes only then).
    cap_reached: bool = False
    #: (8.00.00, the owner's decision #12) The run's way of working and its steps' gos (``BoardState.dial``,
    #: ``BoardState.gos``): a quality gate's committing task is refused while the dial would hold it.
    dial: str = LEGACY
    gos: frozenset[str] = frozenset()

    def live(self) -> list[StepState]:
        return [state for state in self.steps.values() if state.status in LIVE]

    def not_yet_run(self) -> list[StepState]:
        return [state for state in self.steps.values() if state.status == NOT_YET_RUN]

    def platform_ready(self) -> list[StepState]:
        """(8.00.00) The memory and learning loop steps whose turn has come, in the flow's order: the platform's to
        run (``runtime/flow_steps.py``)."""
        return [state for state in self.steps.values() if state.type in PLATFORM_STEPS and state.status == READY]

    @property
    def decision_point(self) -> str:
        """The run's decision point while the flow waits at a person (``flow:<step>``), else ''."""
        return f'{DECISION_PREFIX}{self.at}' if self.outcome == AT_A_PERSON else ''

    def lit(self) -> dict[str, str]:
        """Each step's status, for the run monitor's flow (its steps lit)."""
        return {step: state.status for step, state in self.steps.items()}

    def post_refusal(self, step: str, role: str, *, poster: str, shard: str = '') -> Refusal | None:
        """Why a task for ``role`` may not be posted for ``step`` now (``(kind, message)``), or None. ``poster``: the
        posting agent's role, ``coordinator`` for the run coordinator and a person (who post for any role a live step
        takes)."""
        state = self.steps.get(step)
        if state is None:
            return 'invalid', f'the run\'s flow has no step {step!r}'
        flow_step = self.flow.steps[step]
        per_shard = flow_step.type == 'agent' and step in self.flow.region
        poster_allowed = poster == COORDINATOR or (flow_step.type == 'board'
                                                   and poster in (flow_step.params.get('posters') or ()))
        takes = ', '.join(state.roles) or ('none: the platform runs it' if flow_step.type in PLATFORM_STEPS
                                           else 'none: the run coordinator does it itself')
        left = ', '.join(state.shards_left[:5]) or 'none'
        # (the first that holds is the refusal, in this order)
        checks: tuple[tuple[bool, Refusal], ...] = (
            (state.status not in LIVE,
             ('conflict', f'step {step} is {state.status}: only a ready step takes tasks (read the flow)')),
            (role not in state.roles, ('forbidden', f'step {step} takes tasks for {takes}, not for {role}')),
            (not poster_allowed, ('forbidden', f'a {poster} posts only on a board step that names it a poster')),
            (per_shard and shard not in state.shards_left,
             ('conflict', f'step {step} takes one task per shard of its map: name a shard left ({left})')),
            (bool(shard) and not per_shard, ('invalid', f'only a step after a map takes a shard, not {step}')),
            (flow_step.type == 'agent' and not per_shard and state.status == RUNNING,
             ('conflict', f'step {step} has its task under way')),
        )
        refusal = next((refusal for holds, refusal in checks if holds), None)
        held = gate_commit_refusal(role, step, self.dial, self.gos) if flow_step.type == 'quality_gate' else None
        return refusal if refusal is not None or held is None else ('forbidden', held)

    def launch_refusal(self, step: str) -> str | None:
        state = self.steps.get(step)
        if state is None:
            return f'the run\'s flow has no step {step!r}'
        if state.status not in LIVE:
            return f'step {step} is {state.status}: agents are launched only for a ready step (read the flow)'
        return None

    def complete_refusal(self, step: str) -> str | None:
        """Why the run coordinator may not record ``step`` done now: only its own agent step, or a board it closes
        with nothing under way (``until: caps``, only at the run's task cap)."""
        state, flow_step = self.steps.get(step), self.flow.steps.get(step)
        if state is None or flow_step is None:
            return f'the run\'s flow has no step {step!r}'
        board = flow_step.type == 'board'
        own = flow_step.type == 'agent' and flow_step.params.get('role') == COORDINATOR
        # (an empty board's work was the coordinator's to post when it is the board's only poster)
        others_post = bool(set(flow_step.params.get('posters') or ()) - {COORDINATOR})
        checks: tuple[tuple[bool, str], ...] = (
            (flow_step.type in PLATFORM_STEPS,
             f'step {step} is the platform\'s: it runs as you read the flow (read_flow), never by complete_step'),
            (not (own or board), f'step {step} is not one the run coordinator records done: its tasks do'),
            (state.status != READY, f'step {step} is {state.status}: a board closes only once its turn has come and '
                                    'nothing on it is under way' if board else f'step {step} is {state.status}, not ready'),
            (board and flow_step.params.get('until') == 'caps' and not self.cap_reached,
             f'board {step} runs until the run\'s caps: it closes only at the run\'s task cap'),
            (board and not state.task_count and not others_post,
             f'board {step} has no task yet, and only you post on it: post its work before you close it'),
        )
        return next((refusal for holds, refusal in checks if holds), None)

    def fan_out_refusal(self, step: str, shards: Sequence[str]) -> str | None:
        state, flow_step = self.steps.get(step), self.flow.steps.get(step)
        if state is None or flow_step is None or flow_step.type != 'map':
            return f'{step!r} is not a map step of the run\'s flow'
        if state.status != READY:
            return f'map {step} is {state.status}: its shards are listed once, when its turn comes'
        cap = flow_step.params.get('shard_cap', 200)
        if not 0 < len(shards) <= cap or len(set(shards)) != len(shards):
            return f'map {step} takes 1 to {cap} shards, each once'
        source = state.source   # (as the conductor read it: ``map_source``)
        if source in PAGE_SOURCES:
            # (8.00.00, G248) a map by pages takes its own pages, each a page number from 1 to its cap
            wrong = next((shard for shard in shards
                          if (page := page_shard(shard)) is None or page[0] != source or page[1] > cap), None)
            if wrong is not None:
                return (f'map {step} takes the pages {source}/1 to {source}/{cap}, not {wrong[:80]!r}: count them '
                        'first (page 1 says how many)')
        return None

    def view(self) -> dict[str, Any]:
        """The plan as the run coordinator reads it (as data): the outcome, then every step, the live ones with their
        settings and what to do at them."""
        steps = []
        for step_id, state in self.steps.items():
            flow_step = self.flow.steps[step_id]
            item: dict[str, Any] = {'step': step_id, 'type': state.type, 'title': flow_step.title,
                                    'status': state.status}
            if state.reason:
                item['reason'] = state.reason
            if state.verdict:
                item['verdict'] = state.verdict
            if state.rule:   # (8.00.00: a map a compatibility rule read, and what it stores: ``map_source``)
                item.update(source=state.source, rule=state.rule, stored={'shard_by': flow_step.params.get('shard_by')})
            if state.status in LIVE:
                settings = {**flow_step.params, 'shard_by': state.source} if state.rule else dict(flow_step.params)
                item.update(roles=list(state.roles), settings=settings, next=self._next(flow_step))
                if flow_step.instructions:
                    item['instructions'] = flow_step.instructions
                if step_id in self.flow.region and flow_step.type == 'agent':
                    item['shards_left'] = list(state.shards_left)
            steps.append(item)
        return {'outcome': self.outcome, 'at': self.at or None, 'reason': self.reason or None, 'steps': steps}

    def _next(self, step: Step) -> str:
        if step.type == 'agent' and step.params.get('role') == COORDINATOR:
            return NEXT['coordinator']
        if step.type == 'agent' and step.id in self.flow.region:
            return NEXT['shards']
        if step.type == 'map':
            return NEXT_PAGES.get(self.steps[step.id].source, NEXT['map'])
        return NEXT.get(step.type, '')


class _Conductor:
    def __init__(self, flow: Flow, board: BoardState) -> None:
        self.flow = flow
        self.board = board
        self.states: dict[str, StepState] = {}
        self.tasks: dict[str, list[StepTask]] = {}
        for task in board.tasks:
            self.tasks.setdefault(task.step, []).append(task)

    def _decided(self, step: str) -> bool:
        return step in self.board.decisions

    def _tally(self, step: str, tasks: Sequence[StepTask]) -> _Tally:
        return _tally(tasks, self.board.decisions.get(step))

    def _state(self, step: Step, status: str, **more: Any) -> StepState:
        return StepState(step=step.id, type=step.type, status=status, task_count=len(self.tasks.get(step.id, ())),
                         **more)

    def run(self) -> dict[str, StepState]:
        for step_id in self.flow.order:
            step = self.flow.steps[step_id]
            self.states[step_id] = self._evaluate(step)
        return self.states

    def _ways_in(self, step: Step) -> tuple[list[str], int]:
        """The steps before ``step`` still under way (pending), and how many ways into it the flow took (a skipped
        step's way, and a quality gate's arrow its verdict did not take, are not taken)."""
        pending: list[str] = []
        taken = 0
        for arrow in self.flow.into(step.id):
            before = self.states[arrow.source]
            if before.status in COMPLETE:
                labelled = self.flow.steps[arrow.source].type in VERDICT_STEPS
                taken += not labelled or arrow.label == ('pass' if before.verdict == GO else 'fail')
            elif before.status != SKIPPED:
                pending.append(arrow.source)
        return pending, taken

    def _evaluate(self, step: Step) -> StepState:
        if step.type == 'start':
            return self._state(step, DONE)
        if step.id in self.board.inherited:
            # (7.608.00: a plan check is inherited only when it passed, ``restart.inherited_steps``: its pass arrow)
            verdict = GO if step.type == 'plan_check' else ''
            return self._state(step, DONE, verdict=verdict, reason='done in the run this one resumes')
        pending, taken = self._ways_in(step)
        held = hold(step.type, step.params, step.id, self.board.dial, self.board.gos)
        if pending:
            # (a committing board the dial holds takes no posts before its turn either)
            if step.type == 'board' and held is None and self._collecting(step, pending):
                return self._state(step, COLLECTING, roles=self._claimers(step))
            return self._state(step, WAITING)
        if not taken:
            return self._state(step, SKIPPED)
        if held is not None:
            # (8.00.00, G173) Human-driven: stopped before it, a person's decision going on without it; AI-assisted:
            # at a person until its go, which a decision never stands in for
            kind, reason = held
            return self._passed_or(step, reason) if kind == STOP else self._state(step, AWAITING_GO, reason=reason)
        return self._reached(step)

    @staticmethod
    def _claimers(step: Step) -> tuple[str, ...]:
        return tuple(str(role) for role in step.params.get('claimers') or ())

    def _collecting(self, step: Step, pending: Sequence[str]) -> bool:
        """A board takes posts before its turn while each step still under way before it is an agent of one of its
        posters, at work (the hunter posts the fixes as it finds the bugs)."""
        posters = set(step.params.get('posters') or ())
        return all(self.flow.steps[before].type == 'agent' and self.flow.steps[before].params.get('role') in posters
                   and self.states[before].status in LIVE for before in pending)

    def _reached(self, step: Step) -> StepState:
        """A step whose turn has come, by its kind."""
        kinds: dict[str, Callable[[Step], StepState]] = {
            'end': self._end, 'agent': self._agent, 'map': self._map, 'board': self._board, 'quality_gate': self._gate,
            'plan_check': self._plan_check,
            NODE_STOP_AT_PR: lambda s: self._state(s, DONE, reason=PR_END[self.board.draft_pr]),
            'reduce': lambda s: self._state(s, DONE),
            'self_improvement': lambda s: self._passed_or(s, SELF_IMPROVEMENT_STOP),
            **dict.fromkeys(PLATFORM_STEPS, self._platform),
        }
        unknown = f'the runtime does not run {step.type or "this kind of"} step'
        return kinds.get(step.type, lambda s: self._passed_or(s, unknown))(step)

    def _platform(self, step: Step) -> StepState:
        """(8.00.00) A memory or learning loop step: done once the platform recorded it, ready (no role) until then;
        passed when a run started before 8.00.00 recorded it ``not_yet_run``."""
        if step.id in self.board.completed:
            return self._state(step, DONE)
        if step.id in self.board.not_yet_run:
            return self._state(step, NOT_YET_RUN, reason=PASSED_BEFORE)
        return self._state(step, READY, reason=PLATFORM_READY[step.type])

    def _end(self, step: Step) -> StepState:
        if step.params.get('status') != 'needs_human':
            return self._state(step, DONE)
        if self._decided(step.id):
            return self._state(step, PASSED, reason='a person decided')
        return self._state(step, HUMAN, reason=f'the flow reached the decision point {step.title or step.id}')

    def _passed_or(self, step: Step, reason: str) -> StepState:
        """A step the flow cannot go on without: stopped at a person, passed once one decides."""
        if self._decided(step.id):
            return self._state(step, PASSED, reason=f'a person went on without it ({reason.partition(":")[0]})')
        return self._state(step, STOPPED, reason=reason)

    def _agent(self, step: Step) -> StepState:
        role = str(step.params.get('role', ''))
        if role == COORDINATOR:
            return self._state(step, DONE if step.id in self.board.completed else READY)
        if step.id in self.flow.region:
            return self._shards(step, role, self.flow.region[step.id])
        tally = self._tally(step.id, self.tasks.get(step.id, ()))
        if tally.done:
            return self._state(step, DONE)
        if tally.live:
            return self._state(step, RUNNING, roles=(role,))
        if tally.failures:
            return self._state(step, BLOCKED, reason=f'its {role} task ended without being done: a person decides')
        return self._state(step, READY, roles=(role,))

    def _shards(self, step: Step, role: str, map_id: str) -> StepState:
        shards = self.board.fanned_out.get(map_id, ())
        if not shards:   # (its map was passed by a person without shards)
            return self._state(step, NOT_YET_RUN, reason=f'its map {map_id} did not run')
        mine = self.tasks.get(step.id, [])
        left: list[str] = []
        live = False
        for shard in shards:
            tally = self._tally(step.id, [task for task in mine if task.shard == shard])
            if tally.done:
                continue
            if tally.live:
                live = True
            elif tally.failures:
                return self._state(step, BLOCKED,
                                   reason=f'its {role} task for {shard} ended without being done: a person decides')
            else:
                left.append(shard)
        if not left and not live:
            return self._state(step, DONE)
        return self._state(step, RUNNING if live else READY, roles=(role,) if left else (), shards_left=tuple(left))

    def _map(self, step: Step) -> StepState:
        shard_by, rule = map_source(self.flow, self.board, step)
        read = {'source': shard_by, 'rule': rule, 'reason': PR_PAGES_REVIEW_REASON if rule else ''}
        if step.id in self.board.fanned_out:
            return self._state(step, DONE, **read)
        if shard_by not in SHARD_SOURCES:
            return self._passed_or(step, f'no shard source for {shard_by or "this map"} yet (the runtime lists a '
                                         "repository's packages, or its history's, pull requests' or reviewed pull "
                                         "request's files' pages): a person decides")
        unread = self._page_steps_unread(step, shard_by)
        return self._state(step, READY, **read) if not unread else self._passed_or(step, unread)

    def _page_steps_unread(self, step: Step, shard_by: str) -> str:
        """(8.00.00, G248) Why a map by pages cannot run: a step after it that is no agent step of a reader of its
        source's pages (``outputs.PAGE_READERS``), whose task could not read its page; '' when there is none, or for
        a map by packages."""
        if shard_by not in PAGE_SOURCES:
            return ''
        roles = PAGE_READERS[shard_by]
        after = (self.flow.steps[s] for s in self.flow.order if self.flow.region.get(s) == step.id)
        other = next((s for s in after if s.type != 'agent' or s.params.get('role') not in roles), None)
        if other is None:
            return ''
        readers = ', '.join(sorted(roles))
        return (f'a map by {shard_by} gives each shard a page, which only a {readers} task reads, and step {other.id} '
                'after it is not one: a person decides')

    def _board(self, step: Step) -> StepState:
        tally = self._tally(step.id, self.tasks.get(step.id, ()))
        claimers = self._claimers(step)
        if tally.live:
            return self._state(step, RUNNING, roles=claimers)
        if tally.failures:
            return self._state(step, BLOCKED, reason='a task on the board ended without being done: a person decides')
        if step.id in self.board.completed:
            return self._state(step, DONE)
        return self._state(step, READY, roles=claimers)

    def _gate(self, step: Step) -> StepState:
        """Its verdict is the GO ledger's (``BoardState.verdicts``): only a final go that ended done with a GO record
        takes the ``pass`` arrow; one whose record cannot be read here waits (never a GO on a guess)."""
        tasks = self.tasks.get(step.id, [])
        if any(task.role == FINAL_GO_ROLE and task.state in TASK_ENDED for task in tasks):
            verdict = self.board.verdicts.get(step.id, UNREAD)
            if verdict == GO:
                return self._state(step, DONE, verdict=GO)
            if verdict == NO_GO:
                return self._state(step, DONE, verdict=NO_GO,
                                   reason='the final go answered NO-GO: its fail arrow goes to a person')
            return self._state(step, RUNNING, reason='its final go ended: its gate record is read where the GO ledger '
                                                     'is (the board)')
        # The final go only once a gate runner's task is done: it judges a gated change, never none.
        gated = any(task.role == GATE_RUNNER and task.state == TASK_DONE for task in tasks)
        roles = GATE_ROLES if gated else tuple(role for role in GATE_ROLES if role != FINAL_GO_ROLE)
        tally = self._tally(step.id, tasks)
        if tally.live:
            return self._state(step, RUNNING, roles=roles)
        if tally.failures:
            return self._state(step, BLOCKED, reason='a task of the gate ended without being done: a person decides')
        return self._state(step, READY, roles=roles)

    def _plan_check(self, step: Step) -> StepState:
        """(7.608.00) Its rounds are its reviewers' verdicts (``BoardState.plan_rounds``): an approval passes; a
        request for changes within ``max_rounds`` asks the planner, then the reviewer again; one past it fails."""
        tasks = self.tasks.get(step.id, [])
        planner = str(step.params.get('planner') or COORDINATOR)
        tally = self._tally(step.id, tasks)
        if tally.failures:
            return self._state(step, BLOCKED, reason='a task of the plan check ended without being done: a person decides')
        reviews = sorted((task for task in tasks if task.role == PLAN_REVIEWER and task.state == TASK_DONE),
                         key=lambda task: (task.updated_at, task.task_id))
        read = self.board.plan_rounds.get(step.id, ())
        decided = self.board.decisions.get(step.id)
        # (a round with no review of its own stops the check until a person's decision covers its end, as a failed
        # task's does; a covered one is passed over, so a Resume asks the reviewer again)
        counted = [(verdict, review) for verdict, review in zip(read, reviews, strict=False)
                   if verdict != NO_RECORD or not decided_since(decided, review.updated_at)]
        rounds = tuple(verdict for verdict, _ in counted)
        if NO_RECORD in rounds:
            return self._state(step, BLOCKED, reason='a round of the plan check ended with no review of its own: a '
                                                     'person decides')
        if len(read) < len(reviews) or UNREAD in rounds:   # (any round not read yet: never counted on a guess)
            return self._state(step, RUNNING, reason="its reviewer's verdict is read where the reviews are (never a pass "
                                                     'on a guess)')
        if rounds and rounds[-1] == APPROVE:
            return self._state(step, DONE, verdict=GO)
        sent_back = sum(verdict == REQUEST_CHANGES for verdict in rounds)
        most = int(step.params.get('max_rounds', 2))
        if sent_back > most:
            return self._state(step, DONE, verdict=NO_GO, reason=no_go_reason(sent_back, most))
        if tally.live:
            return self._state(step, RUNNING, roles=())
        last_review = counted[-1][1].updated_at if counted else ''   # (a round a decision passed over is no round)
        revised = any(task.role == planner and task.state == TASK_DONE and task.updated_at > last_review
                      for task in tasks)
        # (the planner writes again after each request for changes: a hunter's task here, or the coordinator itself)
        if sent_back and planner != COORDINATOR and not revised:
            return self._state(step, READY, roles=(planner,), reason='the plan was sent back: the planner writes it again')
        return self._state(step, READY, roles=(PLAN_REVIEWER,))


def conduct(flow: Flow, board: BoardState) -> Plan:
    """The plan: every step's state, and where the run stands."""
    states = _Conductor(flow, board).run()
    ordered = {step: states[step] for step in flow.order}
    halted = [state for state in ordered.values() if state.status in HALTED]
    live = [state for state in ordered.values() if state.status in LIVE]
    ends = [state for state in ordered.values()
            if flow.steps[state.step].type in TERMINALS and state.status in COMPLETE]
    if halted:
        outcome, at, reason = AT_A_PERSON, halted[0].step, halted[0].reason
    elif live:
        outcome, at, reason = GOING, '', ''
    elif ends:
        outcome, at, reason = FINISHED, ends[0].step, ends[0].reason or 'the flow reached its end'
    else:   # (nothing live and no end reached: never for a flow the server validated)
        outcome, at, reason = AT_A_PERSON, '', 'the flow cannot go on: no step is ready'
    return Plan(flow=flow, steps=ordered, outcome=outcome, at=at, reason=reason, cap_reached=board.cap_reached,
                verdicts=dict(board.verdicts), plan_rounds=dict(board.plan_rounds), dial=board.dial, gos=board.gos)
