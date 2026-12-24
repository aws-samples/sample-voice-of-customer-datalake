"""(7.608.00) A plan check step in the server's rules (shared/workflow_engineering.py): its settings, its two labelled
arrows (pass to the board, fail to a person) and nothing else labelled."""
from __future__ import annotations

from typing import Any

import pytest

from shared.test.test_workflow_engineering import arrow, errors, flow, node
from shared.workflow_engineering import ONLY_VERDICT_LABELS, PLAN_CHECK_FAIL_TO_A_PERSON, PLAN_CHECK_NEEDS_BOTH_ARROWS


def _checked(check: dict[str, Any] | None = None, edges: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """start -> hunt -> plan check -> board -> gate -> stop at PR, the check's fail and the gate's to a person."""
    return flow([node('start', 'start'), node('hunt', 'agent', role='hunter', budget_share=0.3),
                 node('check', 'plan_check', **(check if check is not None
                                                else {'reviewer': 'plan-reviewer@latest', 'planner': 'hunter'})),
                 node('board', 'board', posters=['coordinator'], claimers=['fixer', 'committer']),
                 node('gate', 'quality_gate', max_rounds=3, packs='auto'), node('pr', 'stop_at_pr'),
                 node('human', 'end', status='needs_human')],
                edges if edges is not None else
                [arrow('start', 'hunt'), arrow('hunt', 'check'), arrow('check', 'board', 'pass'),
                 arrow('check', 'human', 'fail'), arrow('board', 'gate'), arrow('gate', 'pr', 'pass'),
                 arrow('gate', 'human', 'fail')])


def test_a_flow_with_a_plan_check_before_its_board_is_valid():
    assert errors(_checked()) == []
    assert errors(_checked({'reviewer': 'plan-reviewer@latest', 'planner': 'coordinator', 'max_rounds': 3})) == []


@pytest.mark.parametrize(('check', 'message'), [
    ({'reviewer': 'commit-reviewer@latest', 'planner': 'hunter'}, "a plan check's params.reviewer is plan-reviewer@latest"),
    ({'reviewer': 'plan-reviewer@latest', 'planner': 'builder'}, "a plan check's params.planner is one of coordinator, hunter"),
    ({'reviewer': 'plan-reviewer@latest', 'planner': 'hunter', 'max_rounds': 4},
     "a plan check's params.max_rounds is a whole number from 1 to 3"),
    ({'reviewer': 'plan-reviewer@latest', 'planner': 'hunter', 'packs': 'auto'},
     "a plan check's settings are assert, max_rounds, planner, reviewer"),
    ({'reviewer': 'plan-reviewer@latest', 'planner': 'hunter', 'max_parallel': 2},
     "a plan check's settings are assert, max_rounds, planner, reviewer"),
])
def test_a_plan_check_off_its_settings_names_what_to_change(check: dict[str, Any], message: str):
    assert (message, 'check') in errors(_checked(check))


def test_a_plan_check_takes_a_steps_shared_assert_checked_as_on_every_step():
    assert errors(_checked({'reviewer': 'plan-reviewer@latest', 'planner': 'hunter', 'assert': []})) == []
    wrong = errors(_checked({'reviewer': 'plan-reviewer@latest', 'planner': 'hunter', 'assert': 'all'}))
    assert any('params.assert' in message for message, step in wrong if step == 'check')


def test_a_plan_check_needs_both_labelled_arrows_and_its_fail_goes_to_a_person():
    one = [arrow('start', 'hunt'), arrow('hunt', 'check'), arrow('check', 'board', 'pass'), arrow('board', 'gate'),
           arrow('gate', 'pr', 'pass'), arrow('gate', 'human', 'fail')]
    assert (PLAN_CHECK_NEEDS_BOTH_ARROWS, 'check') in errors(_checked(edges=one))
    to_pr = [*one, arrow('check', 'pr', 'fail')]
    assert (PLAN_CHECK_FAIL_TO_A_PERSON, 'check') in errors(_checked(edges=to_pr))


def test_only_a_quality_gates_or_a_plan_checks_arrows_carry_a_label():
    labelled = [arrow('start', 'hunt'), arrow('hunt', 'check', 'pass'), arrow('check', 'board', 'pass'),
                arrow('check', 'human', 'fail'), arrow('board', 'gate'), arrow('gate', 'pr', 'pass'),
                arrow('gate', 'human', 'fail')]
    assert (ONLY_VERDICT_LABELS, 'hunt') in errors(_checked(edges=labelled))
