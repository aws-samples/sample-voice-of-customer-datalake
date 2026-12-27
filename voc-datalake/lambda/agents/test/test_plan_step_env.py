"""The approving page's context in every voc-plan-step event (8.01.00, G183, shared/plan_env.py).

Before 8.01.00 the conductor sent no ``env``, so every plan write ran on the runner's defaults (a 30-day window, the
route's language, the imported-date basis) whatever page the plan was approved on. The approval now stores the page's
window, reply language and date basis on the plan's META (``env``), and the conductor hands them to each step
(plan_execution ``_event``); a plan approved without them, or a stored value outside the event's bounds, falls back
field by field, never failing the step.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

from agents.test.plan_fixtures import APPROVER, PlanEnv, conduct, drive, plan_env
from shared import agents_store
from shared import plans_store as ps
from shared.test.plan_fixture_plans import fixture_plan

PAGE = {'days': 90, 'response_language': 'pt-BR', 'date_basis': 'review'}


@pytest.fixture
def env() -> Iterator[PlanEnv]:
    with plan_env() as environment:
        yield environment


def _plan(env: PlanEnv, page: dict[str, Any] | None) -> str:
    return ps.create_plan(env.agents, fixture_plan('valid-small-non-admin'), approver=APPROVER, conversation_id=None,
                          now=agents_store.utc_now(), env=page)['plan_id']


def _decided_step(plan_id: str) -> str:
    """The first step the conductor decides to run (the decision also starts the plan)."""
    decided = conduct({'action': 'plan_decide', 'plan_id': plan_id})
    assert decided['kind'] == 'execute'
    return decided['steps'][0]


def _prepared_event(plan_id: str, step_id: str) -> dict[str, Any]:
    prepared = conduct({'action': 'plan_prepare', 'plan_id': plan_id, 'step_id': step_id})
    assert prepared['run'] is True
    return prepared['event']


def test_the_approval_s_page_context_is_stored_on_the_plan(env: PlanEnv):
    meta = ps.get_meta(env.agents, _plan(env, PAGE))
    assert meta is not None
    assert meta['env'] == PAGE


def test_each_step_s_event_carries_the_page_s_window_language_and_basis(env: PlanEnv):
    plan_id = _plan(env, PAGE)
    assert drive(env, plan_id) == {'kind': 'finish', 'status': ps.PLAN_COMPLETED}
    assert [event['env'] for event in env.plan_step.events] == [PAGE, PAGE]


def test_a_plan_approved_without_a_page_context_sends_none_and_runs_on_the_defaults(env: PlanEnv):
    plan_id = _plan(env, None)
    assert 'env' not in (ps.get_meta(env.agents, plan_id) or {})
    assert 'env' not in _prepared_event(plan_id, _decided_step(plan_id))


def test_a_stored_value_outside_its_bound_is_dropped_and_the_rest_is_sent(env: PlanEnv):
    plan_id = _plan(env, {'date_basis': 'review'})
    step_id = _decided_step(plan_id)
    ps.update_meta(env.agents, plan_id, ps.Change(
        {'env': {'days': 'ninety', 'response_language': 'not a tag', 'date_basis': 'review', 'other': 1}},
        (ps.PLAN_RUNNING,)), now=agents_store.utc_now())
    assert _prepared_event(plan_id, step_id)['env'] == {'date_basis': 'review'}
