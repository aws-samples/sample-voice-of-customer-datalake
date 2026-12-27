"""(8.00.00) The platform's flow steps: a memory read recalls (agent memory by its scope, company memory of the run's
scope); a memory write saves by its scope (the owner's decision of 2026-12-26: ``repo`` and ``person`` with their
writers, ``role`` the run's Learn) and a learning loop runs the run's Learn, each recorded with what it did; a step that
is not a ready platform step of an active run is never run."""
from __future__ import annotations

import itertools
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from engineering.agent_memory.model import Scope
from engineering.agent_memory.store import ACTIVE, AgentMemory
from engineering.flow.conductor import BoardState, Flow, Plan, conduct
from engineering.flow.record import DONE
from engineering.flow.step_memory import MEMORY_ATTRIBUTE, Lesson, Saved, StepMemory, decode
from engineering.flow.test.fixtures import STORED_7_47
from engineering.learning.loop import StepLearned
from engineering.runtime.company_memory import CompanyAnswer
from engineering.runtime.flow_steps import PLATFORM_ACTOR, MemoryWriter, PlatformSteps, RunFacts, Written

RUN = '01J8ZQ5V9N3W7X2Y4Z6A8B0C1D'
WORKSPACE = 'ws_01J8ZQ5V9N3W7X2Y4Z6A8B0C1E'
CONNECTION = 'repo-1'
STARTER = '4f1c2d3e-0000-4000-8000-000000000001'
NOW = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)


def head(memory_id: str, scope: Scope, statement: str = 'Run the tests with tox.', confirmations: int = 1) -> AgentMemory:
    return AgentMemory(memory_id=memory_id, scope=scope, subject='testing', kind='convention' if scope.kind ==
                       'repository' else 'lesson', status=ACTIVE, latest_version=1, approved_version=1,
                       statement=statement, latest_statement=statement, confidence=0.9, review_by='2027-03-01',
                       confirmations=confirmations, revision=1, created_at='2026-12-01T00:00:00Z',
                       updated_at='2026-12-01T00:00:00Z')


@dataclass
class Memory:
    heads: tuple[AgentMemory, ...] = ()
    asked: list[tuple[Scope, ...]] = field(default_factory=list)

    @property
    def now(self) -> Callable[[], datetime]:
        return lambda: NOW

    def approved_heads(self, ws: str, scopes: Sequence[Scope]) -> list[AgentMemory]:
        assert ws in ('default', WORKSPACE)
        self.asked.append(tuple(scopes))
        return [one for one in self.heads if one.scope in scopes]


@dataclass
class Recorder:
    """The step's ``done`` row, create-only as ``FlowRecord.record`` writes it; ``lost_race``: another run of the step
    wrote it first (False, nothing written here)."""

    rows: dict[str, dict[str, Any]] = field(default_factory=dict)
    lost_race: bool = False

    def record(self, ws: str, run_id: str, step: str, kind: str, *, actor: str, at: str,
               shards: Sequence[str] = (), reason: str = '', suffix: str = '',
               extra: Mapping[str, str] | None = None) -> bool:
        assert (run_id, kind, shards, suffix) == (RUN, DONE, (), '')
        if self.lost_race or step in self.rows:
            return False
        self.rows[step] = {'ws': ws, 'actor': actor, 'at': at, 'reason': reason, **(extra or {})}
        return True

    def memory(self, step: str) -> StepMemory | None:
        return decode(self.rows[step][MEMORY_ATTRIBUTE])


@dataclass
class Learner:
    learned: StepLearned
    asked: list[str] = field(default_factory=list)

    def learn_at_step(self, ws: str, run_id: str, step: str) -> StepLearned:
        assert (ws in ('default', WORKSPACE), run_id) == (True, RUN)
        self.asked.append(step)
        return self.learned


@dataclass
class World:
    definition: Mapping[str, Any]
    memory: Memory = field(default_factory=Memory)
    company: CompanyAnswer = field(default_factory=CompanyAnswer)
    learner: Learner = field(default_factory=lambda: Learner(StepLearned('learn')))
    facts: RunFacts | None = field(default_factory=lambda: RunFacts(CONNECTION, 'Fix the refund total', STARTER))
    recorder: Recorder = field(default_factory=Recorder)
    handed: list[dict[str, Any]] = field(default_factory=list)
    recalls: list[tuple[str, str, str, str, int]] = field(default_factory=list)

    def plan(self, run_id: str) -> Plan:
        assert run_id == RUN
        return conduct(Flow.from_definition(self.definition), BoardState(completed=frozenset(self.recorder.rows)))

    def recall(self, run_id: str, ws: str, started_by: str, goal: str, k: int) -> CompanyAnswer:
        self.recalls.append((run_id, ws, started_by, goal, k))
        return self.company

    def steps(self, writers: Mapping[str, MemoryWriter] | None = None) -> PlatformSteps:
        return PlatformSteps(plan=self.plan, facts=lambda _run: self.facts, record=self.recorder, memory=self.memory,
                             company=self.recall, learning=lambda: self.learner, hand_on=self.handed.append,
                             now=lambda: NOW, writers=writers or {})


def _flow(*steps: tuple[str, str, dict[str, Any]]) -> dict[str, Any]:
    """start, ``steps`` in a row, then an agent of each role named, then the end."""
    nodes = [{'id': 'start', 'type': 'start', 'data': {'title': 'Start', 'params': {}}},
             *({'id': sid, 'type': kind, 'data': {'title': sid, 'params': params}} for sid, kind, params in steps),
             {'id': 'fix', 'type': 'agent', 'data': {'title': 'Fix', 'params': {'role': 'fixer'}}},
             {'id': 'end', 'type': 'end', 'data': {'title': 'End', 'params': {'status': 'completed'}}}]
    ids = [node['id'] for node in nodes]
    return {'schema': 'voc-workflow/2', 'nodes': nodes,
            'edges': [{'id': f'e{n}', 'source': a, 'target': b} for n, (a, b) in enumerate(itertools.pairwise(ids))]}


REPO = Scope('repository', CONNECTION)
FIXER = Scope('role', CONNECTION, 'fixer')


def test_a_7_47_issue_triages_memory_step_recalls_the_repository_and_the_companys_memory_and_records_it_by_id():
    world = World(STORED_7_47['issue-triage'], memory=Memory((head('amem_1', REPO), head('amem_2', FIXER))),
                  company=CompanyAnswer(items=(('mem_1', 'product', 'Refunds are shown in the shop currency.'),)))
    answer = world.steps().run('default', RUN, 'memory')
    assert (answer['outcome'], answer['summary']) == ('done', 'recalled 1 agent memory and 1 company memory')
    assert world.memory.asked == [(REPO,)]   # (its scope: the repository's, never a role's)
    assert world.recalls == [(RUN, 'default', STARTER, 'Fix the refund total', 10)]   # (its stored limit)
    recorded = world.recorder.memory('memory')
    assert recorded is not None
    assert [(item.scope, item.memory_id, item.version) for item in recorded.agent] == [('repository', 'amem_1', 1)]
    assert [item.memory_id for item in recorded.company] == ['mem_1']
    assert (world.recorder.rows['memory']['actor'], world.handed) == (PLATFORM_ACTOR, [])
    # Recorded once: a second run of it (the board's read and the tick racing) records nothing more.
    assert world.steps().run('default', RUN, 'memory')['outcome'] == 'not_ready'


def test_nothing_to_recall_passes_and_says_why():
    world = World(STORED_7_47['issue-triage'],
                  company=CompanyAnswer(note='no company memory relevant to the goal in the deployment\'s company memory'))
    answer = world.steps().run('default', RUN, 'memory')
    assert answer['outcome'] == 'done'
    assert answer['summary'] == ("nothing to recall; no company memory relevant to the goal in the deployment's "
                                 'company memory')


def test_a_role_read_recalls_the_lessons_of_the_roles_after_it_within_its_limit():
    lessons = tuple(head(f'amem_{n}', FIXER, f'Lesson {n}.', confirmations=n) for n in range(5))
    world = World(_flow(('recall', 'memory', {'mode': 'read', 'scope': 'role', 'limit': 2})),
                  memory=Memory(lessons))
    world.steps().run('default', RUN, 'recall')
    assert world.memory.asked == [(FIXER,)]
    recorded = world.recorder.memory('recall')
    assert recorded is not None
    assert [item.memory_id for item in recorded.agent] == ['amem_4', 'amem_3']   # (the most confirmed first)
    assert world.recalls[0][4] == 2


def test_a_person_read_recalls_the_starters_own_memories_and_a_run_with_no_person_says_so():
    world = World(_flow(('recall', 'memory', {'mode': 'read', 'scope': 'person'})))
    world.steps().run('default', RUN, 'recall')
    assert world.memory.asked == [(Scope('person', '', person=STARTER), Scope('person', CONNECTION, person=STARTER))]
    nobody = World(_flow(('recall', 'memory', {'mode': 'read', 'scope': 'person'})),
                   facts=RunFacts(CONNECTION, 'Fix it', 'agent:fixer'))
    nobody.steps().run('default', RUN, 'recall')
    recorded = nobody.recorder.memory('recall')
    assert nobody.memory.asked == []
    assert recorded is not None
    assert "no person's memory recalled: the run names no person who started it" in recorded.notes


def test_a_workspaces_run_recalls_in_its_own_scope():
    world = World(STORED_7_47['issue-triage'], memory=Memory((head('amem_1', REPO),)))
    world.steps().run(WORKSPACE, RUN, 'memory')
    assert world.recalls[0][1] == WORKSPACE
    assert world.recorder.rows['memory']['ws'] == WORKSPACE


def test_a_learning_loop_records_its_lessons_then_hands_each_coach_call_on():
    learned = StepLearned('learn', ('task-2#1#failed',),
                          (Lesson('task-2#1#failed', 'fixer', CONNECTION, 'amem_9', 'drafted'),))
    world = World(_flow(('learn', 'learning_loop', {})), learner=Learner(learned))
    answer = world.steps().run('default', RUN, 'learn')
    assert (answer['summary'], world.learner.asked) == ('1 lesson from 1 failure so far', ['learn'])
    recorded = world.recorder.memory('learn')
    assert recorded is not None
    assert recorded.lessons == learned.lessons
    assert recorded.mode == 'learn'
    assert world.handed == [{'action': 'retrospective', 'run_id': RUN, 'failure': 'task-2#1#failed'}]


def test_a_step_whose_record_another_run_of_it_wrote_first_hands_nothing_on():
    learned = StepLearned('learn', ('task-2#1#failed',))
    world = World(_flow(('learn', 'learning_loop', {})), learner=Learner(learned), recorder=Recorder(lost_race=True))
    assert world.steps().run('default', RUN, 'learn')['outcome'] == 'recorded_already'
    assert world.handed == []


def test_learn_off_passes_and_says_so():
    world = World(_flow(('learn', 'learning_loop', {})),
                  learner=Learner(StepLearned('learn', skipped="Learn is off for this run's flow: no lesson is drafted "
                                                               'here')))
    answer = world.steps().run('default', RUN, 'learn')
    assert answer['summary'] == "no lesson to draft; Learn is off for this run's flow: no lesson is drafted here"
    assert world.handed == []


def test_a_role_write_runs_the_runs_learn_and_records_its_lessons():
    learned = StepLearned('remember', ('task-2#1#failed',),
                          (Lesson('task-2#1#failed', 'fixer', CONNECTION, 'amem_9', 'drafted'),))
    world = World(_flow(('remember', 'memory', {'mode': 'write', 'scope': 'role'})), learner=Learner(learned))
    world.steps().run('default', RUN, 'remember')
    recorded = world.recorder.memory('remember')
    assert recorded is not None
    assert (recorded.mode, recorded.scope) == ('write', 'role')
    assert (recorded.lessons, recorded.saved, world.learner.asked) == (learned.lessons, (), ['remember'])
    assert world.handed == [{'action': 'retrospective', 'run_id': RUN, 'failure': 'task-2#1#failed'}]


@dataclass
class Writer:
    """A memory write's save: what it answers, and what it was asked."""

    written: Written
    asked: list[tuple[str, str, str, RunFacts]] = field(default_factory=list)

    def __call__(self, ws: str, run_id: str, step: str, facts: RunFacts, plan: Plan) -> Written:
        assert step in plan.steps
        self.asked.append((ws, run_id, step, facts))
        return self.written


def test_a_repo_write_saves_with_its_writer_never_runs_learn_and_records_what_it_saved_by_id():
    repo = Writer(Written(saved=(Saved('repository', 'amem_1', 2, 'build', 'superseded'),
                                 Saved('repository', 'amem_2', 1, 'layout', 'created'),
                                 Saved('repository', 'amem_3', 0, 'test', 'forgotten'))))
    world = World(_flow(('remember', 'memory', {'mode': 'write', 'scope': 'repo'})))
    answer = world.steps(writers={'repo': repo}).run(WORKSPACE, RUN, 'remember')
    assert answer['summary'] == 'saved 2 repository memories (1 created, 1 superseded)'
    assert [call[:3] for call in repo.asked] == [(WORKSPACE, RUN, 'remember')]
    recorded = world.recorder.memory('remember')
    assert recorded is not None
    assert (recorded.mode, recorded.scope) == ('write', 'repo')
    assert recorded.saved == repo.written.saved   # (its evidence: every id and version, the forgotten one too)
    assert (world.learner.asked, world.handed) == ([], [])


def test_a_person_write_records_the_note_and_whether_it_waits_for_its_owner():
    person = Writer(Written(saved=(Saved('person', 'mem_1', 0, '', 'proposed'),)))
    world = World(_flow(('note', 'memory', {'mode': 'write', 'scope': 'person'})))
    answer = world.steps(writers={'person': person}).run('default', RUN, 'note')
    assert answer['summary'] == "saved a note to the starter's own memory (proposed, for them to confirm)"
    recorded = world.recorder.memory('note')
    assert recorded is not None
    assert [item.memory_id for item in recorded.saved] == ['mem_1']


def test_nothing_saved_passes_and_says_why():
    nobody = Writer(Written(notes=('the run names no person who started it',)))
    world = World(_flow(('note', 'memory', {'mode': 'write', 'scope': 'person'})))
    assert world.steps(writers={'person': nobody}).run('default', RUN, 'note')['summary'] == (
        'nothing saved; the run names no person who started it')
    unwired = World(_flow(('remember', 'memory', {'mode': 'write', 'scope': 'repo'})))
    assert unwired.steps().run('default', RUN, 'remember')['summary'] == (
        'nothing saved; no repo memory writer is wired to this runtime')


def test_only_a_ready_platform_step_of_an_active_run_is_run():
    world = World(STORED_7_47['issue-triage'])
    assert world.steps().run('default', RUN, 'classify')['outcome'] == 'not_a_platform_step'
    assert world.steps().run('default', RUN, 'nope')['outcome'] == 'not_a_platform_step'
    ended = World(STORED_7_47['issue-triage'], facts=None)
    assert ended.steps().run('default', RUN, 'memory')['outcome'] == 'not_a_platform_step'
    assert (world.recorder.rows, ended.recorder.rows) == ({}, {})
