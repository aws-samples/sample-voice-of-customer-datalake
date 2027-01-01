"""(8.00.00) The platform's flow steps (``conductor.PLATFORM_STEPS``): a ready ``memory`` or ``learning_loop`` step of
an active run, run by voc-engineering-runtime's ``flow_step`` action (``runtime/handler.py``), which the board asks
for as the run coordinator reads the flow (``board/flow_guard.py``) and the supervisor's tick for one still ready.

- **A memory read** (``params.mode: read``, the step's ``scope`` and ``limit``): the engineering agents' approved
  memories of its scope for the run's connection, ranked and bounded as an agent's recall is
  (``agent_memory/recall.py`` ``assemble``: at most its ``limit``, capped at ``MAX_MEMORIES``): ``repo`` the
  repository's, ``role`` the lessons of every role of the steps after it, ``person`` those of the person who started
  the run (theirs, and those learned in this connection); and the run's scope's company memory for the run's goal,
  through the memory API (``company_memory.py``). What it recalled, by id, is the step's record; the agents of the
  steps after it take it in their briefs (``flow/step_memory.py`` ``brief``, the board's ``memory`` op).
- **A memory write and a learning loop**: a write saves by its ``scope`` (the owner's decision of 2026-12-26): ``repo``,
  what the run learned of the repository, as the connection's repository memory (``runtime/repo_memory.py``: the next
  run on that repository recalls it in its ``repo`` read); ``person``, a short note of what the run did in the run
  starter's own memory, through the memory API (``runtime/person_note.py``); ``role``, as a learning loop, the run's
  Learn at that point (``learning/loop.py`` ``learn_at_step``), within the run's one choice of three failures shared
  with its end; each lesson is drafted before the step is recorded, so the later agents of that role recall it, and
  each failure's coach call is handed on as the run's end hands them on (``retrospective`` with its key). The record
  lists what a write saved, by id (``step_memory.Saved``).

The step's ``done`` row (create-only, ``flow/record.py``) holds the record (``step_memory.StepMemory``) and its summary
as the reason: nothing recalled or learned passes and says so; a part that could not be done is a note, never a silent
gap (TENETS.md tenet 2). A second run of the same step (the board's read and the tick racing) records nothing and hands
nothing on.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Final, Protocol

from engineering.agent_memory.model import AgentMemoryError, Scope
from engineering.agent_memory.recall import MAX_CHARS, MAX_MEMORIES, Candidate, assemble
from engineering.agent_memory.store import AgentMemory
from engineering.flow.conductor import PLATFORM_STEPS, READY, Plan
from engineering.flow.record import DONE
from engineering.flow.settings import DEFAULT_MEMORY_LIMIT
from engineering.flow.step_memory import (
    LEARN,
    MEMORY_ATTRIBUTE,
    READ,
    SAVING_SCOPES,
    WRITE,
    AgentItem,
    CompanyItem,
    Saved,
    StepMemory,
)
from engineering.flow.step_memory import roles_after as later_roles
from engineering.learning.loop import StepLearned
from engineering.runtime.company_memory import CompanyAnswer, person_of
from shared.logging import logger

#: Who records a platform step (its ``done`` row's ``by``).
PLATFORM_ACTOR: Final = 'platform'

#: The company recall for a run: ``(run_id, ws, started_by, goal, k) -> CompanyAnswer``.
CompanyRecall = Callable[[str, str, str, str, int], CompanyAnswer]


@dataclass(frozen=True)
class Written:
    """(8.00.00) What a memory write of scope ``repo`` or ``person`` saved, and what it could not, and why."""

    saved: tuple[Saved, ...] = ()
    notes: tuple[str, ...] = ()


#: (8.00.00) A memory write's save for its scope (``runtime/repo_memory.py``, ``runtime/person_note.py``):
#: ``(ws, run_id, step, facts, plan) -> Written``, called by position.
type MemoryWriter = Callable[[str, str, str, RunFacts, Plan], Written]


class StepRecorder(Protocol):
    """Where a step's ``done`` row is written (``flow/record.py`` ``FlowRecord.record``): create-only, False when it
    was written already."""

    def record(self, ws: str, run_id: str, step: str, kind: str, *, actor: str, at: str,
               shards: Sequence[str] = (), reason: str = '', suffix: str = '',
               extra: Mapping[str, str] | None = None) -> bool: ...


class MemoryReads(Protocol):
    """The agent memory a read ranks (``agent_memory/store.py`` ``AgentMemoryStore``)."""

    @property
    def now(self) -> Callable[[], datetime]: ...

    def approved_heads(self, ws: str, scopes: Sequence[Scope]) -> list[AgentMemory]: ...


class StepLearner(Protocol):
    """The run's Learn at a step (``learning/loop.py`` ``LearningLoop.learn_at_step``)."""

    def learn_at_step(self, ws: str, run_id: str, step: str) -> StepLearned: ...


def _limit(params: Mapping[str, Any]) -> int:
    value = params.get('limit', DEFAULT_MEMORY_LIMIT)
    whole = value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else DEFAULT_MEMORY_LIMIT
    return min(whole, MAX_MEMORIES)


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class RunFacts:
    """What a platform step reads of the run's ``META``."""

    connection: str
    goal: str
    started_by: str
    #: (8.00.00) The run's commit and its repository (``owner/name``), for a memory write's provenance and note.
    commit: str = ''
    repo: str = ''
    #: (8.00.00) The sentence hashes of the reviews the run cites (connectors/records.py ``cited_review_hashes``):
    #: a repository memory that quotes one is refused, as a learned memory is.
    review_hashes: tuple[str, ...] = ()

    @property
    def person(self) -> str:
        """The person who started the run ('' when it names none: an agent, a token, nobody)."""
        return person_of(self.started_by)


@dataclass(frozen=True)
class PlatformSteps:
    #: The run's plan (``RunStore.flow_plan``) and its META's facts, read for the step.
    plan: Callable[[str], Plan | None]
    facts: Callable[[str], RunFacts | None]
    record: StepRecorder
    memory: MemoryReads
    company: CompanyRecall
    learning: Callable[[], StepLearner]
    #: A failure's coach call handed on (``{'action': 'retrospective', 'run_id', 'failure'}``).
    hand_on: Callable[[dict[str, Any]], None]
    now: Callable[[], datetime] = _utc_now
    #: (8.00.00, the owner's decision of 2026-12-26) A memory write's save by its scope (``repo``, ``person``); a
    #: ``role`` write runs the run's Learn (``learning``).
    writers: Mapping[str, MemoryWriter] = field(default_factory=dict)

    def run(self, ws: str, run_id: str, step: str, *, actor: str = PLATFORM_ACTOR) -> dict[str, Any]:
        """Run ``step`` when it is a ready platform step of the active run, and record it; else say why not."""
        answer: dict[str, Any] = {'run_id': run_id, 'step': step}
        facts, plan = self.facts(run_id), self.plan(run_id)
        state = plan.steps.get(step) if plan is not None else None
        if facts is None or plan is None or state is None or state.type not in PLATFORM_STEPS:
            return {**answer, 'outcome': 'not_a_platform_step'}
        if state.status != READY:
            return {**answer, 'outcome': 'not_ready', 'status': state.status}
        params = plan.flow.steps[step].params
        scope = str(params.get('scope', 'repo'))
        keys: tuple[str, ...] = ()
        if state.type == 'memory' and params.get('mode') == READ:
            done = self._recall(ws, run_id, plan, step, params, facts)
        elif state.type == 'memory' and scope in SAVING_SCOPES:
            done = self._save(ws, run_id, step, scope, facts, plan)
        else:
            done, keys = self._learn(ws, run_id, step, state.type)
        written = self.record.record(ws, run_id, step, DONE, actor=actor, at=self.now().isoformat(),
                                     reason=done.summary(), extra={MEMORY_ATTRIBUTE: done.encode()})
        if written:
            for key in keys:   # (after the record: the step's lessons are in memory already)
                self.hand_on({'action': 'retrospective', 'run_id': run_id, 'failure': key})
        logger.info('engineering flow: a platform step ran', extra={**answer, 'recorded': written,
                                                                    'summary': done.summary()})
        return {**answer, 'outcome': 'done' if written else 'recorded_already', 'summary': done.summary()}

    def _scopes(self, plan: Plan, step: str, scope: str, facts: RunFacts) -> tuple[list[Scope], str]:
        """The agent memory scopes a read names, and a note when it names none it can read."""
        connection = facts.connection
        if scope == 'role':
            roles = later_roles(plan.flow, step)
            return [Scope('role', connection, role) for role in roles], '' if roles else \
                'no agent memory recalled: no agent step comes after this one'
        if scope == 'person':
            if not facts.person:
                return [], "no person's memory recalled: the run names no person who started it"
            return [Scope('person', '', person=facts.person), Scope('person', connection, person=facts.person)], ''
        return [Scope('repository', connection)], ''

    def _recall(self, ws: str, run_id: str, plan: Plan, step: str, params: Mapping[str, Any],
                facts: RunFacts) -> StepMemory:
        limit = _limit(params)
        agent, note = self._agent_recall(ws, plan, step, str(params.get('scope', 'repo')), facts, limit)
        answer = self.company(run_id, ws, facts.started_by, facts.goal, limit)
        company = tuple(CompanyItem(memory_id, kind, statement) for memory_id, kind, statement in answer.items)
        return StepMemory(READ, agent=agent, company=company, notes=tuple(filter(None, (note, answer.note))))

    def _agent_recall(self, ws: str, plan: Plan, step: str, scope: str, facts: RunFacts,
                      limit: int) -> tuple[tuple[AgentItem, ...], str]:
        """The agent memories a read keeps, and a note when it could read none."""
        try:
            scopes, note = self._scopes(plan, step, scope, facts)
            return self._agent_items(ws, scopes, limit), note
        except AgentMemoryError as refused:
            return (), f'no agent memory recalled: {str(refused)[:200]}'

    def _agent_items(self, ws: str, scopes: Sequence[Scope], limit: int) -> tuple[AgentItem, ...]:
        """The approved memories of ``scopes`` a recall keeps (``assemble``'s rank and bounds), by scope and id; none,
        and no read, for a recall that names no scope."""
        if not scopes:
            return ()
        heads: dict[str, AgentMemory] = {head.memory_id: head for head in self.memory.approved_heads(ws, scopes)}
        candidates = [Candidate(head.memory_id, head.approved_version, head.scope.label, head.kind, head.subject,
                                head.statement, head.confidence, head.confirmations, head.review_by)
                      for head in heads.values()]
        kept = assemble(candidates, self.memory.now().date(), max_memories=limit, max_chars=MAX_CHARS)
        chosen = [heads[recalled.candidate.memory_id] for recalled in kept.memories]
        return tuple(AgentItem(head.scope.kind, head.scope.connection, head.memory_id, head.approved_version,
                               head.scope.role, head.scope.person) for head in chosen)

    def _learn(self, ws: str, run_id: str, step: str, kind: str) -> tuple[StepMemory, tuple[str, ...]]:
        """A learning loop, or a memory write of scope ``role``: the run's Learn at this step."""
        mode = LEARN if kind == 'learning_loop' else WRITE
        learned = self.learning().learn_at_step(ws, run_id, step)
        notes = (learned.skipped,) if learned.skipped else ()
        done = StepMemory(mode, lessons=learned.lessons, notes=notes, scope='' if mode == LEARN else 'role')
        return done, learned.keys

    def _save(self, ws: str, run_id: str, step: str, scope: str, facts: RunFacts, plan: Plan) -> StepMemory:
        """A memory write of scope ``repo`` or ``person``: its writer's save, what it saved and why not."""
        writer = self.writers.get(scope)
        if writer is None:
            return StepMemory(WRITE, scope=scope, notes=(f'no {scope} memory writer is wired to this runtime',))
        written = writer(ws, run_id, step, facts, plan)
        return StepMemory(WRITE, scope=scope, saved=written.saved, notes=written.notes)
