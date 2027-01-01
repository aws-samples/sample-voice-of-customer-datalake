"""(8.00.00, G173) The way of working in the conductor: every mode driven through the Bug hunt and fix flow, the rule's
edges (a board a committer claims, a decision at a go, a dial it does not know) and META's ``dial`` read."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pytest

from engineering.flow.conductor import (
    AT_A_PERSON,
    AWAITING_GO,
    COLLECTING,
    HALTED,
    PASSED,
    READY,
    SKIPPED,
    STOPPED,
    WAITING,
    BoardState,
    Plan,
    StepTask,
    conduct,
)
from engineering.flow.dial_steps import (
    AI_ASSISTED_GO,
    GATE_COMMIT_REFUSED,
    GO,
    HUMAN_DRIVEN_PR_END,
    HUMAN_DRIVEN_STOP,
    LEGACY,
    PR_END,
    STOP,
    commits,
    gate_commit_refusal,
    hold,
    pr_end,
    run_dial,
)
from engineering.flow.test.fixtures import TEMPLATES
from engineering.flow.test.test_conductor import BOARD_DONE_TO_PR, GATE, GATED, Run, _definition
from engineering.run_overview import awaiting_go
from engineering.runtime.restart import inherited_steps
from shared.ai_mode import MODE_AI_ASSISTED, MODE_AI_DRIVEN, MODE_HUMAN_DRIVEN

#: The Bug hunt and fix flow up to its board done, as every mode drives it the same way.
TO_THE_BOARD = [('task', 'hunt', 'hunter'), ('task', 'check', 'plan-reviewer'), ('task', 'board', 'fixer'),
                ('complete', 'board'), ('task', 'gate', 'gate-runner'), ('task', 'gate', 'final-go')]


class DialRun(Run):
    """A ``Run`` whose start recorded a way of working (``dial``), and whose person gives a go at each committing step
    that waits for one (``gives_go``), else decides there as at any decision point."""

    def __init__(self, definition: Mapping[str, Any], *, dial: str, gives_go: bool = True, **more: Any) -> None:
        super().__init__(definition, **more)
        self.dial = dial
        self.gives_go = gives_go
        self.gos: set[str] = set()

    def plan(self) -> Plan:
        plan = conduct(self.flow, BoardState(tuple(self.tasks), dict(self.fanned), frozenset(self.completed),
                                             dict(self.decisions), verdicts=dict(self.verdicts),
                                             plan_rounds=dict(self.rounds), review=self.review, dial=self.dial,
                                             gos=frozenset(self.gos)))
        halted = [state for state in plan.steps.values() if state.status in HALTED]
        if halted:   # (the run is at the person of the first step that halts it, as for every halted status)
            assert (plan.outcome, plan.at, plan.decision_point) == (AT_A_PERSON, halted[0].step,
                                                                    f'flow:{halted[0].step}')
        return plan

    def at_a_person(self, plan: Plan) -> bool:
        waits = plan.steps[plan.at].status == AWAITING_GO
        if waits and self.gives_go:
            self.gos.add(plan.at)
            self.log.append(('go', plan.at))
            return False
        if waits and ('person', plan.at) in self.log:
            self.log.append(('still waiting', plan.at))
            return True
        self.log.append(('person', plan.at))
        self.decisions[plan.at] = None
        return False


def _to_the_first_person(run: DialRun) -> Plan:
    """The run driven, its agents' tasks all done, until its flow first stops at a person: that plan."""
    for _ in range(60):
        plan = run.plan()
        if plan.outcome == AT_A_PERSON:
            return plan
        run.act(plan)
    raise AssertionError(f'the flow never stopped at a person: {run.log}')


@pytest.mark.parametrize('dial', [MODE_AI_DRIVEN, LEGACY])
def test_ai_driven_and_a_run_started_before_8_00_run_the_flow_to_its_pull_request_unchanged(dial: str):
    run = DialRun(TEMPLATES['bug-hunt-and-fix'], dial=dial)
    assert run.drive() == [('task', 'hunt', 'hunter'), ('task', 'check', 'plan-reviewer'), ('task', 'board', 'fixer'),
                           *BOARD_DONE_TO_PR]
    assert run.gos == set()


def test_human_driven_stops_before_the_commit_and_never_posts_a_committing_task():
    run = DialRun(TEMPLATES['bug-hunt-and-fix'], dial=MODE_HUMAN_DRIVEN)
    first = _to_the_first_person(run)
    # The run stops at the commit itself, the gate's GO taken: before any committer task (not at push time).
    assert (first.at, first.steps['commit'].status, first.steps['pr_author'].status) == ('commit', STOPPED, WAITING)
    assert first.steps['commit'].reason == HUMAN_DRIVEN_STOP.format(step='commit')
    assert first.steps['commit'].roles == ()
    assert run.log == TO_THE_BOARD
    # A person's decision goes on without each committing step; the flow ends at its stop at PR with no push.
    assert run.drive()[len(TO_THE_BOARD):] == [('person', 'commit'), ('person', 'pr_author'), ('finished', 'pr')]
    plan = run.plan()
    assert (plan.steps['commit'].status, plan.steps['pr_author'].status) == (PASSED, PASSED)
    assert [task.role for task in run.tasks if task.role in {'committer', 'pr-author'}] == []
    # ... and its end says no pull request was opened (it used to claim one, "ready for review")
    assert plan.reason == plan.steps['pr'].reason == HUMAN_DRIVEN_PR_END


@pytest.mark.parametrize(('dial', 'draft', 'said'), [
    (MODE_AI_DRIVEN, False, PR_END[False]), (MODE_AI_ASSISTED, True, PR_END[True]), (LEGACY, False, PR_END[False]),
    (MODE_HUMAN_DRIVEN, False, HUMAN_DRIVEN_PR_END), ('ai_mostly', True, HUMAN_DRIVEN_PR_END)])
def test_the_stop_at_pr_names_a_pull_request_only_for_a_run_that_opens_one(dial: str, draft: bool, said: str):
    assert pr_end(dial, draft) == said


def test_ai_assisted_waits_for_one_go_on_each_committing_step_and_runs_each_once_given():
    run = DialRun(TEMPLATES['bug-hunt-and-fix'], dial=MODE_AI_ASSISTED)
    assert run.drive() == [*TO_THE_BOARD, ('go', 'commit'), ('task', 'commit', 'committer'),
                           ('go', 'pr_author'), ('task', 'pr_author', 'pr-author'), ('finished', 'pr')]
    assert run.gos == {'commit', 'pr_author'}


def test_an_ai_assisted_step_waiting_for_its_go_takes_no_task_and_a_decision_never_passes_it():
    run = DialRun(TEMPLATES['bug-hunt-and-fix'], dial=MODE_AI_ASSISTED, gives_go=False)
    log = run.drive()
    # (the person decides at the go once; the step still waits: only its go lets it run)
    assert log[len(TO_THE_BOARD):] == [('person', 'commit'), ('still waiting', 'commit')]
    plan = run.plan()
    state = plan.steps['commit']
    assert (state.status, state.roles, state.reason) == (AWAITING_GO, (), AI_ASSISTED_GO.format(step='commit'))
    assert plan.post_refusal('commit', 'committer', poster='coordinator') == (
        'conflict', 'step commit is awaiting_go: only a ready step takes tasks (read the flow)')
    assert plan.launch_refusal('commit') is not None
    # Its go, and its turn has come.
    run.gos.add('commit')
    after = run.plan()
    assert (after.steps['commit'].status, after.steps['commit'].roles) == (READY, ('committer',))
    assert after.post_refusal('commit', 'committer', poster='coordinator') is None


@pytest.mark.parametrize('dial', [MODE_HUMAN_DRIVEN, MODE_AI_ASSISTED])
def test_a_no_go_never_reaches_a_committing_step_in_any_mode(dial: str):
    run = DialRun(TEMPLATES['bug-hunt-and-fix'], dial=dial, verdict='no_go')
    assert run.drive()[-2:] == [('person', 'human'), ('finished', 'human')]
    plan = run.plan()
    assert (plan.steps['commit'].status, plan.steps['pr_author'].status) == (SKIPPED, SKIPPED)


def _board_flow(claimers: list[str]) -> dict[str, Any]:
    """A hunter posting on a board while it hunts, the board's claimers as given, then a stop at PR."""
    return _definition([('start', 'start', {}), ('hunt', 'agent', {'role': 'hunter'}),
                        ('board', 'board', {'posters': ['hunter'], 'claimers': claimers, 'until': 'drained'}),
                        ('pr', 'stop_at_pr', {})],
                       [('start', 'hunt'), ('hunt', 'board'), ('board', 'pr')])


def test_a_board_a_committer_claims_takes_no_posts_before_its_turn_while_the_dial_holds_it():
    hunting = (StepTask('t1', 'hunt', 'hunter', 'claimed'),)
    held = conduct(Run(_board_flow(['fixer', 'committer'])).flow,
                   BoardState(tasks=hunting, dial=MODE_HUMAN_DRIVEN))
    free = conduct(Run(_board_flow(['fixer', 'committer'])).flow, BoardState(tasks=hunting, dial=MODE_AI_DRIVEN))
    plain = conduct(Run(_board_flow(['fixer'])).flow, BoardState(tasks=hunting, dial=MODE_HUMAN_DRIVEN))
    assert (held.steps['board'].status, free.steps['board'].status, plain.steps['board'].status) == (
        WAITING, COLLECTING, COLLECTING)


@pytest.mark.parametrize(('kind', 'params', 'committing'), [
    ('agent', {'role': 'committer'}, True),
    ('agent', {'role': 'pr-author'}, True),
    ('agent', {'role': 'fixer'}, False),
    ('board', {'claimers': ['fixer', 'committer']}, True),
    ('board', {'claimers': ['fixer', 'commit-reviewer']}, False),
    ('board', {'claimers': 'committer'}, False),
    ('quality_gate', {}, False),
])
def test_the_committing_steps_are_the_committers_and_the_pr_authors(kind: str, params: dict[str, Any],
                                                                     committing: bool):
    assert commits(kind, params) is committing


def test_a_dial_the_conductor_does_not_know_holds_a_committing_step_as_human_driven():
    assert hold('agent', {'role': 'committer'}, 'commit', 'ai_mostly', frozenset()) == (
        STOP, HUMAN_DRIVEN_STOP.format(step='commit'))
    assert hold('agent', {'role': 'committer'}, 'commit', MODE_AI_ASSISTED, frozenset()) == (
        GO, AI_ASSISTED_GO.format(step='commit'))
    assert hold('agent', {'role': 'committer'}, 'commit', MODE_AI_ASSISTED, frozenset({'commit'})) is None
    assert hold('agent', {'role': 'fixer'}, 'fix', MODE_HUMAN_DRIVEN, frozenset()) is None


@pytest.mark.parametrize(('meta', 'dial'), [
    (None, LEGACY),
    ({}, LEGACY),
    ({'dial': {'S': MODE_AI_ASSISTED}}, MODE_AI_ASSISTED),
    ({'dial': {'S': MODE_AI_DRIVEN}}, MODE_AI_DRIVEN),
    ({'dial': {'S': MODE_HUMAN_DRIVEN}}, MODE_HUMAN_DRIVEN),
    ({'dial': {'S': 'turbo'}}, MODE_HUMAN_DRIVEN),
    ({'dial': {'N': '1'}}, MODE_HUMAN_DRIVEN),
])
def test_metas_dial_reads_failing_closed_and_a_run_without_one_as_before(meta: dict[str, Any] | None, dial: str):
    assert run_dial(meta) == dial


def test_the_overview_names_the_step_a_run_waits_at_for_its_go_and_no_other():
    # (8.00.00, G174) the run workspace's Give the go reads it: only an AI-assisted step's go, never a decision point
    waiting = DialRun(TEMPLATES['bug-hunt-and-fix'], dial=MODE_AI_ASSISTED, gives_go=False)
    waiting.drive()
    stopped = _to_the_first_person(DialRun(TEMPLATES['bug-hunt-and-fix'], dial=MODE_HUMAN_DRIVEN))
    assert (awaiting_go(waiting.plan()), awaiting_go(stopped),
            awaiting_go(DialRun(TEMPLATES['bug-hunt-and-fix'], dial=MODE_AI_ASSISTED).plan())) == ('commit', None, None)


def test_a_restart_never_takes_a_committing_step_a_person_went_past_as_done():
    # (a Human-driven run's commit was never run: the child runs it under its own way of working; no gate here, which
    # in the templates already ends what a child inherits before the commit)
    flow = _definition([('start', 'start', {}), ('hunt', 'agent', {'role': 'hunter'}),
                        ('commit', 'agent', {'role': 'committer'}), ('pr', 'stop_at_pr', {})],
                       [('start', 'hunt'), ('hunt', 'commit'), ('commit', 'pr')])
    run = DialRun(flow, dial=MODE_HUMAN_DRIVEN)
    assert run.drive() == [('task', 'hunt', 'hunter'), ('person', 'commit'), ('finished', 'pr')]
    plan = run.plan()
    assert (plan.steps['hunt'].status, plan.steps['commit'].status) == ('done', PASSED)
    assert inherited_steps(plan) == ['hunt']


@pytest.mark.parametrize(('dial', 'mode'), [(MODE_HUMAN_DRIVEN, 'Human-driven'), ('ai_mostly', 'Human-driven'),
                                            (MODE_AI_ASSISTED, 'AI-assisted')])
def test_a_gates_committer_is_refused_while_the_dial_holds_a_commit_and_its_fixer_is_not(dial: str, mode: str):
    # (8.00.00, the owner's decision #12; review engineering-09) a gate is no committing step, so its reviser's commit
    # would run with no go: the committer's post is refused there, and the fixer's patch is what the coordinator posts
    plan = conduct(Run(GATE).flow, BoardState(tasks=(GATED,), dial=dial))
    refusal = plan.post_refusal('gate', 'committer', poster='coordinator')
    assert refusal is not None
    assert refusal[0] == 'forbidden'
    assert refusal[1].startswith(f'this run works {mode}: a committer\'s task at quality gate gate')
    assert "Post the fix as a fixer's patch instead (role fixer)" in refusal[1]
    assert plan.post_refusal('gate', 'fixer', poster='coordinator') is None
    assert plan.post_refusal('gate', 'gate-runner', poster='coordinator') is None


@pytest.mark.parametrize('dial', [MODE_AI_DRIVEN, LEGACY])
def test_a_gates_committer_is_posted_as_before_where_the_dial_holds_nothing(dial: str):
    plan = conduct(Run(GATE).flow, BoardState(tasks=(GATED,), dial=dial))
    assert plan.post_refusal('gate', 'committer', poster='coordinator') is None


def test_the_gate_refusal_reads_the_dial_as_the_step_hold_does():
    assert gate_commit_refusal('fixer', 'gate', MODE_HUMAN_DRIVEN, frozenset()) is None
    assert gate_commit_refusal('committer', 'gate', MODE_AI_ASSISTED, frozenset({'gate'})) is None
    assert gate_commit_refusal('committer', 'gate', MODE_AI_ASSISTED, frozenset({'commit'})) == GATE_COMMIT_REFUSED.format(
        mode='AI-assisted', step='gate', when='a person gives their go on that step')
