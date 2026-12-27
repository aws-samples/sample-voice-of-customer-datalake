"""(8.00.00) A flow's memory and learning steps' record and what the steps after them recall of it (pure)."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from engineering.agent_memory.model import Scope
from engineering.agent_memory.store import ACTIVE, ARCHIVED, PROPOSED, AgentMemory
from engineering.flow.conductor import Flow
from engineering.flow.step_memory import (
    MAX_BRIEF_CHARS,
    MEMORY_ATTRIBUTE,
    PREAMBLE,
    READ,
    AgentItem,
    CompanyItem,
    Lesson,
    Saved,
    StepMemory,
    brief,
    decode,
    roles_after,
)
from engineering.flow.test.fixtures import STORED_7_47, TEMPLATES

CONNECTION = 'repo-1'
FLOW = Flow.from_definition(STORED_7_47['issue-triage'])   # start → memory → classify → locate → propose → end


def memory(memory_id: str, scope: Scope, *, status: str = ACTIVE, statement: str = 'Run the tests with tox.',
           latest: str = '') -> AgentMemory:
    approved = 0 if status == PROPOSED else 1
    return AgentMemory(memory_id=memory_id, scope=scope, subject='testing', kind='lesson' if scope.kind == 'role'
                       else 'convention', status=status, latest_version=1, approved_version=approved,
                       statement=statement if approved else '', latest_statement=latest or statement,
                       confidence=0.9, review_by='2027-03-01', confirmations=2, revision=1,
                       created_at='2026-12-01T00:00:00Z', updated_at='2026-12-01T00:00:00Z')


class Store:
    """The memories as a store holds them now, by scope; each read counted."""

    def __init__(self, *found: AgentMemory) -> None:
        self.found = found
        self.reads: list[Scope] = []

    def __call__(self, scope: Scope, ids: Sequence[str]) -> Mapping[str, AgentMemory]:
        self.reads.append(scope)
        return {m.memory_id: m for m in self.found if m.scope == scope and m.memory_id in ids}


def row(step: str, record: StepMemory, kind: str = 'done') -> dict[str, Any]:
    return {'step': {'S': step}, 'record': {'S': kind}, MEMORY_ATTRIBUTE: {'S': record.encode()}}


REPO = Scope('repository', CONNECTION)
HUNTER = Scope('role', CONNECTION, 'hunter')
RECALLED = StepMemory(READ, agent=(AgentItem('repository', CONNECTION, 'amem_repo', 1),
                                   AgentItem('role', CONNECTION, 'amem_hunter', 1, role='hunter')),
                      company=(CompanyItem('mem_1', 'product', 'Checkout totals are shown in the shop currency.'),))


def test_a_record_round_trips_and_one_off_its_shape_is_never_guessed() -> None:
    record = StepMemory('learn', lessons=(Lesson('task-3#1#failed', 'fixer', CONNECTION, 'amem_1', 'drafted'),),
                        notes=('company memory not recalled: the memory API answered 404',))
    assert decode(record.encode()) == record
    assert decode(RECALLED.encode()) == RECALLED
    for broken in ('', 'not json', '{"schema": "voc-step-memory/2", "mode": "read"}', '{"schema": "voc-step-memory/1"}',
                   '[1, 2]'):
        assert decode(broken) is None


def test_the_summary_says_what_the_step_did_and_what_it_could_not() -> None:
    assert RECALLED.summary() == 'recalled 2 agent memories and 1 company memory'
    assert StepMemory(READ, notes=('no person',)).summary() == 'nothing to recall; no person'
    assert StepMemory('learn', notes=("Learn is off for this run's flow",)).summary() == (
        "no lesson to draft; Learn is off for this run's flow")
    lessons = (Lesson('a', 'fixer', CONNECTION, 'amem_1', 'drafted'), Lesson('b', 'hunter', CONNECTION, '', 'not kept'))
    assert StepMemory('learn', lessons=lessons).summary() == '1 lesson from 2 failures so far'


def test_a_writes_record_lists_what_it_saved_by_id_and_round_trips() -> None:
    """(8.00.00, the owner's decision of 2026-12-26) A ``repo`` or ``person`` write's evidence: what it saved."""
    repo = StepMemory('write', scope='repo', saved=(Saved('repository', 'amem_1', 2, 'build', 'superseded'),
                                                    Saved('repository', 'amem_2', 1, 'layout', 'unchanged'),
                                                    Saved('repository', '', 0, 'test', 'not saved: refused')))
    person = StepMemory('write', scope='person', saved=(Saved('person', 'mem_1', 0, '', 'active'),))
    assert (decode(repo.encode()), decode(person.encode())) == (repo, person)
    assert repo.summary() == 'saved 2 repository memories (1 superseded, 1 unchanged)'
    assert person.summary() == "saved a note to the starter's own memory (active)"
    assert StepMemory('write', scope='repo', notes=('no map fanned out a package',)).summary() == (
        'nothing saved; no map fanned out a package')
    assert StepMemory('write', scope='role').summary() == 'no lesson to draft'


def test_the_roles_after_a_step_are_its_later_steps_agents_each_once() -> None:
    assert roles_after(FLOW, 'memory') == ('understander', 'hunter')
    assert roles_after(FLOW, 'propose') == ()
    # (a board's claimers, a gate's roles, a plan check's reviewer and planner)
    bugs = Flow.from_definition(TEMPLATES['bug-hunt-and-fix'])
    assert {'plan-reviewer', 'fixer', 'commit-reviewer', 'gate-runner', 'final-go', 'committer', 'pr-author'} <= set(
        roles_after(bugs, 'hunt'))


def test_a_later_task_takes_the_repositorys_memories_its_own_roles_and_the_company_ones_fenced_as_data() -> None:
    store = Store(memory('amem_repo', REPO), memory('amem_hunter', HUNTER, statement='Reproduce before you locate.'))
    text = brief(FLOW, [row('memory', RECALLED)], 'locate', 'hunter', store)
    assert text.startswith(PREAMBLE)
    assert '<<<DATA flow-memory ' in text
    assert '<<<END DATA flow-memory ' in text
    for said in ('[amem_repo v1] repository · convention · testing: Run the tests with tox.',
                 '[amem_hunter v1] role:hunter · lesson · testing: Reproduce before you locate.',
                 '[mem_1] company · product: Checkout totals are shown in the shop currency.'):
        assert said in text
    # Another role's lessons are not its: the understander takes the repository's and the company's only, and its
    # brief reads the repository's scope alone.
    store.reads.clear()
    other = brief(FLOW, [row('memory', RECALLED)], 'classify', 'understander', store)
    assert 'amem_repo' in other
    assert 'amem_hunter' not in other
    assert store.reads == [REPO]


def test_a_memory_forgotten_since_and_a_step_after_the_task_give_nothing() -> None:
    store = Store(memory('amem_repo', REPO, status=ARCHIVED), memory('amem_hunter', HUNTER, status=ARCHIVED))
    only_agent = StepMemory(READ, agent=RECALLED.agent)
    assert brief(FLOW, [row('memory', only_agent)], 'locate', 'hunter', store) == ''
    # The memory step is before every agent step here; a task of the step itself, or of no step, takes nothing.
    assert brief(FLOW, [row('memory', RECALLED)], 'memory', 'hunter', store) == ''
    assert brief(FLOW, [row('memory', RECALLED)], '', 'hunter', store) == ''
    # A row that is no done row, or holds no record, is not a recall.
    assert brief(FLOW, [row('memory', RECALLED, kind='not_yet_run')], 'locate', 'hunter', store) == ''


def test_this_runs_drafted_lessons_reach_the_later_agents_of_their_role_marked() -> None:
    lesson = Lesson('task-2#1#failed', 'hunter', CONNECTION, 'amem_new', 'drafted')
    store = Store(memory('amem_new', HUNTER, status=PROPOSED, latest='A hunter attempt ended failed on its task.'))
    learned = StepMemory('learn', lessons=(lesson,))
    text = brief(FLOW, [row('memory', learned)], 'propose', 'hunter', store)
    assert '[amem_new] role:hunter · lesson · testing [this run]: A hunter attempt ended failed on its task.' in text
    assert brief(FLOW, [row('memory', learned)], 'propose', 'understander', store) == ''


def test_a_brief_keeps_whole_lines_up_to_its_bound() -> None:
    said = ('Checkout totals are shown in the shop currency. ' * 8)[:380]
    many = StepMemory(READ, company=tuple(CompanyItem(f'mem_{n}', 'product', said) for n in range(60)))
    text = brief(FLOW, [row('memory', many)], 'locate', 'hunter', Store())
    lines = [line for line in text.splitlines() if line.startswith('- [mem_')]
    assert 0 < len(lines) < 60
    assert sum(len(line) + 1 for line in lines) <= MAX_BRIEF_CHARS
    assert all(line.endswith(said) for line in lines)
