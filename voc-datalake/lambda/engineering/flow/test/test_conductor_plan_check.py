"""(7.608.00) The plan check step in the conductor: the reviewer's round first; an approval takes the pass arrow to the
board; a request for changes sends the plan back to the planner (a hunter's task at the step, or the coordinator
itself) and then to the reviewer, at most twice; a third takes the fail arrow to a person; a verdict not read keeps it
running, never a pass; nothing reaches the board before the check passes."""
from __future__ import annotations

from typing import Any

from engineering.flow.conductor import (
    APPROVE,
    BLOCKED,
    DONE,
    GO,
    HUMAN,
    NO_GO,
    NO_RECORD,
    READY,
    REQUEST_CHANGES,
    RUNNING,
    SKIPPED,
    UNREAD,
    WAITING,
    BoardState,
    Flow,
    StepTask,
    conduct,
    decided_until,
)
from engineering.runtime.restart import inherited_steps


def _definition(planner: str) -> dict[str, Any]:
    first = {'role': 'coordinator'} if planner == 'coordinator' else {'role': 'hunter'}
    nodes = [('start', 'start', {}), ('plan', 'agent', first),
             ('check', 'plan_check', {'reviewer': 'plan-reviewer@latest', 'max_rounds': 2, 'planner': planner}),
             ('board', 'board', {'posters': ['coordinator'], 'claimers': ['builder'], 'until': 'drained'}),
             ('done', 'end', {'status': 'completed'}), ('human', 'end', {'status': 'needs_human'})]
    edges = [('start', 'plan'), ('plan', 'check'), ('check', 'board', 'pass'), ('check', 'human', 'fail'),
             ('board', 'done')]
    return {'schema': 'voc-workflow/2', 'name': 'Plan check', 'loops': [],
            'nodes': [{'id': node, 'type': kind, 'position': {'x': 0, 'y': 0}, 'data': {'title': node, 'params': params}}
                      for node, kind, params in nodes],
            'edges': [{'id': f'e{n}', 'source': edge[0], 'target': edge[1], **({'label': edge[2]} if len(edge) > 2 else {})}
                      for n, edge in enumerate(edges)]}


def _task(task_id: str, step: str, role: str, state: str = 'done', at: int = 0) -> StepTask:
    return StepTask(task_id=task_id, step=step, role=role, state=state, updated_at=f'2026-12-14T10:00:{at:02d}Z')


def _states(planner: str, tasks: tuple[StepTask, ...] = (), rounds: tuple[str, ...] = (), **board: Any) -> dict[str, Any]:
    completed = frozenset({'plan'}) if planner == 'coordinator' else frozenset()
    plan = conduct(Flow.from_definition(_definition(planner)),
                   BoardState(tasks=tasks, completed=completed, plan_rounds={'check': rounds} if rounds else {}, **board))
    return dict(plan.steps)


HUNT = (_task('h1', 'plan', 'hunter', at=1),)


def test_the_check_waits_for_the_plan_then_takes_the_reviewers_round_and_the_board_waits():
    waiting = _states('hunter')
    assert (waiting['check'].status, waiting['board'].status) == (WAITING, WAITING)
    ready = _states('hunter', HUNT)
    assert (ready['check'].status, ready['check'].roles, ready['board'].status) == (READY, ('plan-reviewer',), WAITING)


def test_an_approval_takes_the_pass_arrow_to_the_board_and_never_to_a_person():
    states = _states('hunter', (*HUNT, _task('r1', 'check', 'plan-reviewer', at=2)), (APPROVE,))
    assert (states['check'].status, states['check'].verdict) == (DONE, GO)
    assert (states['board'].status, states['human'].status) == (READY, SKIPPED)


def test_a_request_for_changes_sends_a_hunters_plan_back_to_the_hunter_then_to_the_reviewer():
    back = (*HUNT, _task('r1', 'check', 'plan-reviewer', at=2))
    sent = _states('hunter', back, (REQUEST_CHANGES,))
    assert (sent['check'].status, sent['check'].roles, sent['board'].status) == (READY, ('hunter',), WAITING)
    revised = _states('hunter', (*back, _task('h2', 'check', 'hunter', at=3)), (REQUEST_CHANGES,))
    assert (revised['check'].status, revised['check'].roles) == (READY, ('plan-reviewer',))


def test_the_coordinators_own_plan_goes_back_to_the_reviewer_once_it_writes_it_again():
    states = _states('coordinator', (_task('r1', 'check', 'plan-reviewer', at=2),), (REQUEST_CHANGES,))
    assert (states['check'].status, states['check'].roles) == (READY, ('plan-reviewer',))


def test_two_returns_then_a_third_request_for_changes_takes_the_fail_arrow_to_a_person():
    rounds: list[StepTask] = [*HUNT]
    for n in range(1, 4):
        rounds.append(_task(f'r{n}', 'check', 'plan-reviewer', at=n * 2))
        if n < 3:
            rounds.append(_task(f'h{n + 1}', 'check', 'hunter', at=n * 2 + 1))
    two = _states('hunter', tuple(rounds[:-1]), (REQUEST_CHANGES, REQUEST_CHANGES))
    assert (two['check'].status, two['check'].roles) == (READY, ('plan-reviewer',))
    three = _states('hunter', tuple(rounds), (REQUEST_CHANGES,) * 3)
    assert (three['check'].status, three['check'].verdict) == (DONE, NO_GO)
    assert (three['human'].status, three['board'].status) == (HUMAN, SKIPPED)


def test_a_verdict_not_read_yet_keeps_the_check_running_never_a_pass():
    ended = (*HUNT, _task('r1', 'check', 'plan-reviewer', at=2))
    for rounds in ((), (UNREAD,)):
        states = _states('hunter', ended, rounds)
        assert (states['check'].status, states['board'].status) == (RUNNING, WAITING), rounds


def test_a_round_with_no_review_of_its_own_stops_the_check_for_a_person_never_running():
    states = _states('hunter', (*HUNT, _task('r1', 'check', 'plan-reviewer', at=2)), (NO_RECORD,))
    assert (states['check'].status, states['board'].status) == (BLOCKED, WAITING)


def test_a_persons_decision_covers_a_round_with_no_review_so_the_reviewer_is_asked_again():
    tasks = (*HUNT, _task('r1', 'check', 'plan-reviewer', at=2))
    decided = _states('hunter', tasks, (NO_RECORD,), decisions={'check': decided_until('2026-12-14T10:00:03Z')})
    assert (decided['check'].status, decided['check'].roles) == (READY, ('plan-reviewer',))
    # (a hunter that revised after a request for changes is not asked again for a round a decision passed over)
    revised = (*HUNT, _task('r1', 'check', 'plan-reviewer', at=2), _task('h2', 'check', 'hunter', at=3),
               _task('r2', 'check', 'plan-reviewer', at=4))
    again = _states('hunter', revised, (REQUEST_CHANGES, NO_RECORD),
                    decisions={'check': decided_until('2026-12-14T10:00:05Z')})
    assert (again['check'].status, again['check'].roles) == (READY, ('plan-reviewer',))
    # (a decision before the round ended does not cover it)
    before = _states('hunter', tasks, (NO_RECORD,), decisions={'check': decided_until('2026-12-14T10:00:01Z')})
    assert before['check'].status == BLOCKED


def test_a_live_round_runs_and_a_reviewer_that_could_not_review_stops_for_a_person():
    live = _states('hunter', (*HUNT, _task('r1', 'check', 'plan-reviewer', state='running', at=2)))
    assert live['check'].status == RUNNING
    stuck = _states('hunter', (*HUNT, _task('r1', 'check', 'plan-reviewer', state='needs_human', at=2)))
    assert (stuck['check'].status, stuck['board'].status) == (BLOCKED, WAITING)


def test_a_resumes_child_takes_a_passed_plan_check_as_passed_and_reaches_its_board():
    flow = Flow.from_definition(_definition('hunter'))
    passed = conduct(flow, BoardState(tasks=(*HUNT, _task('r1', 'check', 'plan-reviewer', at=2)),
                                      plan_rounds={'check': (APPROVE,)}))
    assert inherited_steps(passed) == ['plan', 'check']
    child = dict(conduct(flow, BoardState(inherited=frozenset({'plan', 'check'}))).steps)
    assert (child['check'].status, child['check'].verdict) == (DONE, GO)
    assert (child['board'].status, child['human'].status) == (READY, SKIPPED)


def test_a_resumes_child_never_inherits_a_plan_check_that_failed():
    rounds = (REQUEST_CHANGES, REQUEST_CHANGES, REQUEST_CHANGES)
    tasks = (*HUNT, *(_task(f'r{n}', 'check', 'plan-reviewer', at=n + 1) for n in range(1, 4)))
    failed = conduct(Flow.from_definition(_definition('hunter')), BoardState(tasks=tasks, plan_rounds={'check': rounds}))
    assert failed.steps['check'].verdict == NO_GO
    # (its planner's step is not inherited either: the child's reviewer reads only the child's own plans)
    assert inherited_steps(failed) == []


def test_a_resumes_child_never_inherits_the_planner_of_a_plan_check_still_under_way_or_blocked():
    flow = Flow.from_definition(_definition('hunter'))
    running = conduct(flow, BoardState(tasks=(*HUNT, _task('r1', 'check', 'plan-reviewer', state='claimed', at=2))))
    assert running.steps['check'].status == RUNNING
    blocked = conduct(flow, BoardState(tasks=(*HUNT, _task('r1', 'check', 'plan-reviewer', at=2)),
                                       plan_rounds={'check': (NO_RECORD,)}))
    assert blocked.steps['check'].status == BLOCKED
    assert inherited_steps(running) == inherited_steps(blocked) == []


def test_a_round_not_read_yet_anywhere_in_the_check_keeps_it_running_never_counted():
    tasks = (*HUNT, *(_task(f'r{n}', 'check', 'plan-reviewer', at=2 * n) for n in range(1, 4)),
             *(_task(f'h{n}', 'check', 'hunter', at=2 * n + 1) for n in range(1, 3)))
    states = _states('hunter', tasks, (UNREAD, REQUEST_CHANGES, REQUEST_CHANGES))
    assert states['check'].status == RUNNING


def test_a_resumes_child_drops_the_checks_planner_even_when_another_step_sits_between_them():
    definition = _definition('hunter')
    definition['nodes'].append({'id': 'recall', 'type': 'agent', 'position': {'x': 0, 'y': 0},
                                'data': {'title': 'recall', 'params': {'role': 'coach'}}})
    for edge in definition['edges']:
        if (edge['source'], edge['target']) == ('plan', 'check'):
            edge['target'] = 'recall'
    definition['edges'].append({'id': 'e-recall', 'source': 'recall', 'target': 'check'})
    flow = Flow.from_definition(definition)
    running = conduct(flow, BoardState(tasks=(*HUNT, _task('c1', 'recall', 'coach', at=2),
                                              _task('r1', 'check', 'plan-reviewer', state='claimed', at=3))))
    assert (running.steps['recall'].status, running.steps['check'].status) == (DONE, RUNNING)
    inherited = inherited_steps(running)
    assert inherited == []   # (a prefix of the flow: the step after the planner is not taken as done either)
    child = dict(conduct(flow, BoardState(inherited=frozenset(inherited))).steps)
    assert (child['plan'].status, child['check'].status) == (READY, WAITING)


# -- (7.608.00 B3) the fail reason's words ---------------------------------------------------------------------

def _max_rounds(most: int) -> Flow:
    definition = _definition('hunter')
    for node in definition['nodes']:
        if node['id'] == 'check':
            node['data']['params']['max_rounds'] = most
    return Flow.from_definition(definition)


def _rounds(requests: int) -> tuple[StepTask, ...]:
    """The hunt, then ``requests`` reviews each followed by the hunter's revision (the last one's none)."""
    tasks: list[StepTask] = [*HUNT]
    for n in range(1, requests + 1):
        tasks.append(_task(f'r{n}', 'check', 'plan-reviewer', at=n * 2))
        if n < requests:
            tasks.append(_task(f'h{n + 1}', 'check', 'hunter', at=n * 2 + 1))
    return tuple(tasks)


def test_the_fail_reason_counts_the_requests_and_the_returns_the_checks_max_rounds_allows():
    for most, said in ((2, ('its reviewer asked for changes 3 times, and the plan went back to its planner 2 times, '
                            'the most its check allows (max_rounds 2): its fail arrow goes to a person')),
                       (1, ('its reviewer asked for changes 2 times, and the plan went back to its planner 1 time, '
                            'the most its check allows (max_rounds 1): its fail arrow goes to a person'))):
        plan = conduct(_max_rounds(most), BoardState(tasks=_rounds(most + 1),
                                                     plan_rounds={'check': (REQUEST_CHANGES,) * (most + 1)}))
        assert (plan.steps['check'].verdict, plan.steps['check'].reason) == (NO_GO, said)
