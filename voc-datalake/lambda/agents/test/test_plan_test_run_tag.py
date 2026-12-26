"""An e2e plan's run id on the conductor's lines and in every voc-plan-step event (8.00.00, G242).

The plan conductor and voc-plan-step are invoked with no User-Agent, so they cannot read the e2e suite's
``voc-e2e/<run id>`` token as the API Lambdas do (shared/e2e_tag.py). The approval stores its request's run id on the
plan's META (``test_run``, shared/plans_store.py ``create_plan``; api/test/test_agents_plans_routes.py pins that it is
the User-Agent's and never a body field's). Here: the conductor resets the key at each invocation
(``with_test_run_tag``), sets it from the META it reads (plan_state ``tag_lines``), so its lines carry it, and hands it
to each step's event (plan_execution ``_event``), which voc-plan-step's console lines carry (lambda/stream/src/lib/
log-tags.ts ``carriedRunId``). A stored value that is not a run id by the token's rule is dropped on both hops.
"""
from __future__ import annotations

from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest

from agents.conductor import handler
from agents.test.plan_fixtures import APPROVER, PlanEnv, drive, plan_env
from shared import agents_store
from shared import plans_store as ps
from shared.e2e_tag import TEST_RUN_KEY
from shared.test.plan_fixture_plans import fixture_plan

RUN = 'e2e-20261226T090000Z'


@pytest.fixture
def env() -> Iterator[PlanEnv]:
    with plan_env() as environment:
        yield environment


def _context() -> SimpleNamespace:
    return SimpleNamespace(
        function_name='voc-agent-conductor', memory_limit_in_mb=256,
        invoked_function_arn='arn:aws:lambda:us-east-1:123456789012:function:voc-agent-conductor',
        aws_request_id='req-1', get_remaining_time_in_millis=lambda: 600_000,
    )


def _plan(env: PlanEnv, test_run: str | None) -> str:
    return ps.create_plan(env.agents, fixture_plan('valid-small-non-admin'), approver=APPROVER, conversation_id=None,
                          now=agents_store.utc_now(), test_run=test_run)['plan_id']


def _invoke(event: dict[str, Any]) -> tuple[dict, list[object]]:
    """One whole conductor invocation (its entry point's decorators included): its directive and the ``test_run`` the
    shared logger carried at each INFO line it wrote (the directive's line among them)."""
    logger = handler.logger
    carried: list[object] = []
    with patch.object(logger, 'info', side_effect=lambda *_args, **_kwargs: carried.append(
            logger.get_current_keys().get(TEST_RUN_KEY))):
        directive = handler.lambda_handler(event, _context())
    return directive, carried


def _every_line_carries(carried: list[object], run: str | None) -> bool:
    """At least one line was written, and each carried ``run`` (None: no ``test_run`` key)."""
    return bool(carried) and set(carried) == {run}


def test_an_e2e_plans_conductor_lines_and_step_event_carry_its_run_id(env: PlanEnv):
    plan_id = _plan(env, RUN)
    decided, carried = _invoke({'action': 'plan_decide', 'plan_id': plan_id})
    assert decided['kind'] == 'execute'
    assert _every_line_carries(carried, RUN)
    prepared, carried = _invoke({'action': 'plan_prepare', 'plan_id': plan_id, 'step_id': decided['steps'][0]})
    assert prepared['run'] is True
    assert prepared['event'][TEST_RUN_KEY] == RUN
    assert _every_line_carries(carried, RUN)


def test_a_plan_approved_by_anyone_else_after_an_e2e_one_carries_none(env: PlanEnv):
    """The warm logger keeps no run id across invocations: each one starts reset."""
    _invoke({'action': 'plan_decide', 'plan_id': _plan(env, RUN)})
    plan_id = _plan(env, None)
    decided, carried = _invoke({'action': 'plan_decide', 'plan_id': plan_id})
    assert _every_line_carries(carried, None)
    prepared, carried = _invoke({'action': 'plan_prepare', 'plan_id': plan_id, 'step_id': decided['steps'][0]})
    assert TEST_RUN_KEY not in prepared['event']
    assert _every_line_carries(carried, None)


def test_a_stored_value_that_is_no_run_id_is_dropped_from_the_lines_and_the_event(env: PlanEnv):
    plan_id = _plan(env, None)
    decided, _carried = _invoke({'action': 'plan_decide', 'plan_id': plan_id})
    ps.update_meta(env.agents, plan_id, ps.Change({TEST_RUN_KEY: 'bad$id'}, (ps.PLAN_RUNNING,)),
                   now=agents_store.utc_now())
    prepared, carried = _invoke({'action': 'plan_prepare', 'plan_id': plan_id, 'step_id': decided['steps'][0]})
    assert prepared['run'] is True
    assert TEST_RUN_KEY not in prepared['event']
    assert _every_line_carries(carried, None)


def test_the_failure_recorder_s_lines_carry_it_too(env: PlanEnv):
    plan_id = _plan(env, RUN)
    _invoke({'action': 'plan_decide', 'plan_id': plan_id})
    finished, carried = _invoke({'action': 'plan_fail', 'plan_id': plan_id, 'error': {'Error': 'States.Timeout'}})
    assert finished == {'kind': 'finish', 'status': ps.PLAN_FAILED}
    assert _every_line_carries(carried, RUN)


def test_every_step_of_an_e2e_plan_is_handed_its_run_id(env: PlanEnv):
    plan_id = _plan(env, RUN)
    assert drive(env, plan_id) == {'kind': 'finish', 'status': ps.PLAN_COMPLETED}
    assert [event[TEST_RUN_KEY] for event in env.plan_step.events] == [RUN, RUN]
