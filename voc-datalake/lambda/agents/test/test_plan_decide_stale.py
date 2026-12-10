"""A stale approved plan never starts (M3-2, 7.551.00): the conductor's ``_start``
(agents/conductor/plan_decide.py) expires a plan past ``START_TTL`` whatever M3's freeze says (its role reads no
freeze row, so a freeze-gated expiry would fail closed and be skipped every time), and refuses to start one past it
even when the expiry's write changed nothing. Only the API's reads skip the expiry under the freeze
(``expire_if_stale(..., while_reading=True)``)."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from agents.test.plan_fixtures import PlanEnv, decide_at, plan_env, plan_of, write_step
from shared import deployment_freeze
from shared import plans_store as ps
from shared.test import freeze_fixtures

T0 = datetime(2026, 3, 2, 9, 0, tzinfo=UTC)
LATE = T0 + ps.START_TTL + timedelta(minutes=1)
freeze = freeze_fixtures.freeze


@pytest.fixture(name='env')
def plan_tables() -> Iterator[PlanEnv]:
    with plan_env() as tables:
        yield tables


def _status(env: PlanEnv, plan_id: str) -> str:
    meta = ps.get_meta(env.agents, plan_id)
    assert meta is not None
    return str(meta['status'])


def _plan(env: PlanEnv) -> str:
    return env.create(plan_of(write_step('s1', 'create_project', {'name': 'A'})), now=T0)


@pytest.mark.parametrize('answer', [True, ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'GetItem')],
                         ids=['frozen', 'the-freeze-read-fails'])
def test_a_stale_plan_is_expired_by_the_conductor_whatever_the_freeze_says(env, freeze, answer):
    freeze(answer)
    plan_id = _plan(env)
    decide_at(plan_id, LATE)
    assert _status(env, plan_id) == ps.PLAN_EXPIRED


def test_a_stale_plan_never_starts_when_its_expiry_writes_nothing(env):
    plan_id = _plan(env)
    with patch.object(ps, '_end_plan', return_value=None):
        decide_at(plan_id, LATE)
    assert _status(env, plan_id) == ps.PLAN_APPROVED   # not running: refused as stale, its expiry left for later


def test_only_the_apis_reads_skip_the_expiry_under_the_freeze(env):
    plan_id = _plan(env)
    meta = ps.get_meta(env.agents, plan_id)
    assert meta is not None
    with patch.object(deployment_freeze, 'read_may_write', return_value=False):
        assert ps.expire_if_stale(env.agents, meta, now=LATE, while_reading=True)['status'] == ps.PLAN_APPROVED
        assert ps.expire_if_stale(env.agents, meta, now=LATE)['status'] == ps.PLAN_EXPIRED


def test_a_fresh_plan_starts_as_before(env):
    plan_id = _plan(env)
    decide_at(plan_id, T0)
    assert _status(env, plan_id) == ps.PLAN_RUNNING   # started: its one step is handed to the Map next
