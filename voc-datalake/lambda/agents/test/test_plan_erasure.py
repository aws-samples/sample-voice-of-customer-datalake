"""A plan write step re-checked against erasures just before it runs (8.00.00, review retention-04 residual;
agents/conductor/plan_erasure.py, shared/erased_addresses.py; TENETS.md D1, D5).

An approved write (``approved_pending_json``) is never rewritten by voc-retention's plan walk. Before this check, a
write approved before an erasure of the address it names ran all the same; now ``plan_prepare`` fails it, with the
erasure's reason, and runs nothing. Moto, with the conductor role's own grants (strict IAM, plan_fixtures.py).
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import patch

import pytest

from agents.conductor import plan_erasure, plan_execution
from agents.test.plan_fixtures import PlanEnv, conduct, plan_env, plan_of, think_step, write_step
from shared import agents_store, erased_addresses
from shared import plans_store as ps

T0: Final = datetime(2026, 4, 1, 10, 0, tzinfo=UTC)
ADDRESS: Final = 'rhea@example.com'
HEX: Final = 'ab' * 32
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: An erasure's start half an hour after the plan's approval (T0).
AFTER_APPROVAL: Final = '2026-04-01T10:30:00+00:00'


@pytest.fixture
def env() -> Iterator[PlanEnv]:
    with plan_env() as environment, patch.object(agents_store, 'utc_now', return_value=T0):
        yield environment


def _invite() -> dict:
    return write_step('s1', 'create_project', {'name': 'Interviews'})


def _approved(env: PlanEnv, *steps: dict, address: str = ADDRESS) -> str:
    """A running plan whose s1 holds an approved write naming ``address``."""
    plan_id = env.create(plan_of(*steps), now=T0)
    conduct({'action': 'plan_decide', 'plan_id': plan_id})
    approved = {'tool': 'create_project', 'args': {'name': 'Interviews', 'description': f'Invite {address}'},
                'fingerprint': HEX}
    assert ps.update_step(env.agents, plan_id, 's1', ps.Change(
        {'approved_pending_json': json.dumps(approved)}, (ps.STEP_PENDING,)), now=T0) is not None
    return plan_id


def _erasure(env: PlanEnv, *, started: str, finished: str | None = None, workspace: str | None = None) -> None:
    hashed = erased_addresses.address_key(ADDRESS)
    erased_addresses.record(env.aggregates, hashed, 'run_1', erased_addresses.STARTED, started, workspace)
    if finished is not None:
        erased_addresses.record(env.aggregates, hashed, 'run_1', erased_addresses.FINISHED, finished, workspace)


def test_an_approved_write_naming_an_address_erased_since_the_approval_does_not_run(env: PlanEnv):
    plan_id = _approved(env, _invite(), write_step('s2', 'create_project', {'name': 'Next'}, after=['s1']))
    _erasure(env, started=AFTER_APPROVAL)

    assert plan_execution.prepare(plan_id, 's1') == {'run': False}
    row = env.steps(plan_id)['s1']
    assert (row['status'], row['error']) == (ps.STEP_FAILED, plan_erasure.ERASED_WRITE_ERROR)
    assert 'retry_offered' not in row
    conduct({'action': 'plan_decide', 'plan_id': plan_id})
    assert env.statuses(plan_id)['s2'] == ps.STEP_SKIPPED


def test_an_erasure_that_ended_before_the_approval_lets_it_run(env: PlanEnv):
    plan_id = _approved(env, _invite())
    _erasure(env, started='2026-04-01T09:00:00+00:00', finished='2026-04-01T09:30:00+00:00')

    assert plan_execution.prepare(plan_id, 's1')['run'] is True


def test_another_workspaces_erasure_lets_the_deployments_plan_run(env: PlanEnv):
    plan_id = _approved(env, _invite())
    _erasure(env, started=AFTER_APPROVAL, workspace=WS)

    assert plan_execution.prepare(plan_id, 's1')['run'] is True


def test_a_write_naming_no_erased_address_runs_and_a_think_step_is_not_checked(env: PlanEnv):
    _erasure(env, started=AFTER_APPROVAL)
    plan_id = env.create(plan_of(think_step('s1'), write_step('s2', 'create_project', {'name': 'bo@x.org'})), now=T0)
    conduct({'action': 'plan_decide', 'plan_id': plan_id})

    assert plan_execution.prepare(plan_id, 's1')['run'] is True
    assert plan_execution.prepare(plan_id, 's2')['run'] is True


def test_a_record_that_cannot_be_read_pauses_the_step_on_its_retry(env: PlanEnv):
    plan_id = _approved(env, _invite())
    with patch.object(erased_addresses, 'erased_since', side_effect=plan_erasure.Unchecked):
        assert plan_execution.prepare(plan_id, 's1') == {'run': False}
    row = env.steps(plan_id)['s1']
    assert (row['status'], row['error']) == (ps.STEP_NEEDS_APPROVAL, plan_erasure.UNCHECKED_ERROR)


def test_the_check_never_reads_the_approvers_claims():
    """The claims carry the approver's identity, never what the write names."""
    event: dict[str, Any] = {'step': {'kind': 'write'}, 'claims': {'email': ADDRESS}}
    assert erased_addresses.addresses_in({name: event.get(name) for name in plan_erasure.CHECKED_FIELDS}) == set()
