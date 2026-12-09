"""voc-retention: an erasure by email takes the person off the plans they approved (7.498.00, VBF-2, TENETS.md D5;
jobs/retention/person_walks.py, in board_ballots.py's walk of the deployment's scope).

Plan mode keeps the approver on the plan's ``META`` (``approver_sub``, ``approver_username``, never shown) and lists it
by ``gsi1pk`` ``PLANS#{sub}``; their cap row is ``PLANCAP#{sub}`` (shared/plans_store.py). End to end in moto, as
test_agent_people_fields.py:

- each plan the person approved loses its approver and its listing key, every other field kept (its steps too), so it
  is off their list; their cap row is left as it is (TENETS.md D5's named gap: plans_store's take and release need it);
  counted once a plan in ``agent_people_fields_cleared`` (an active one
  then stops at its next step: agents/plan_identity.py ``require_approver`` refuses a plan with no approver before it
  asks the directory anything);
- another person's plan and cap row are left; a rerun finds nothing; a workspace's own erasure leaves the plans (they
  are the deployment's rows);
- a plan the person took off their list is not reached (TENETS.md D5's gap: no index names it);
- the listing Query and the plan's update are the ones IAM grants, and nothing is sent to the cap row (lib/stacks/retention-people-fields.ts).
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Final

from jobs.retention.test import test_agent_people_fields as people
from jobs.retention.test.people_records_support import granted, matches, named, partition_of, partitions, recorded
from jobs.retention.test.test_board_ballots import ADDRESS, OTHER_ADDRESS, SECOND_JOB, _account, _erase
from jobs.retention.test.test_radar_people_fields import _job, erase_in_ws
from shared import plans_store
from shared.agents_store import AGENTS_INDEX
from shared.test.plan_fixture_plans import active_slots, fixture_plan

CLEARED: Final = people.CLEARED
USERNAME: Final = people.USERNAME
NOW: Final = datetime(2026, 11, 20, 9, 0, tzinfo=UTC)
#: What the erasure takes off a plan the person approved.
GONE: Final = ('approver_sub', 'approver_username', 'gsi1pk')

pool = people.pool
agents = people.agents


def _plan(table: Any, sub: str, username: str) -> str:
    """A plan ``sub`` approved (shared/plans_store.py ``create_plan``: its META, its steps, a slot of its cap row)."""
    return str(plans_store.create_plan(table, fixture_plan(), approver=plans_store.Approver(sub=sub, username=username),
                                       conversation_id=None, now=NOW)['plan_id'])


def _meta(table: Any, plan_id: str) -> dict[str, Any]:
    return table.get_item(Key=plans_store.plan_key(plan_id), ConsistentRead=True)['Item']


def _cap(table: Any, sub: str) -> dict[str, Any] | None:
    return table.get_item(Key=plans_store.cap_key(sub), ConsistentRead=True).get('Item')


class TestThePersonsPlans:
    def test_each_loses_its_approver_and_listing_key_the_cap_row_left(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        plan_ids = [_plan(agents, avery, USERNAME), _plan(agents, avery, USERNAME)]
        before = {plan_id: _meta(agents, plan_id) for plan_id in plan_ids}
        cap_before = _cap(agents, avery)
        assert cap_before is not None

        assert _erase(aws, worker_context)['status'] == 'completed'

        for plan_id in plan_ids:
            meta = _meta(agents, plan_id)
            assert [field in meta for field in GONE] == [False, False, False]
            assert meta == {name: value for name, value in before[plan_id].items() if name not in GONE}
            assert plans_store.get_steps(agents, plan_id) != []
        assert plans_store.list_plans(agents, avery, limit=10) == []
        assert _cap(agents, avery) == cap_before   # left as it was (TENETS.md D5's named gap)
        assert _job(aws).get(CLEARED) == 2

    def test_another_person_s_plan_and_cap_are_left_and_a_rerun_finds_nothing(self, aws, pool, agents,
                                                                              worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        blake = _account(pool, OTHER_ADDRESS, username='blake')
        _plan(agents, avery, USERNAME)
        theirs = _plan(agents, blake, 'blake')
        _erase(aws, worker_context)

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert (_meta(agents, theirs)['approver_sub'], active_slots(agents, blake)) == (blake, 1)
        assert [meta['plan_id'] for meta in plans_store.list_plans(agents, blake, limit=10)] == [theirs]
        assert CLEARED not in _job(aws, SECOND_JOB)

    def test_a_workspace_s_own_erasure_leaves_the_deployment_s_plans(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        plan_id = _plan(agents, avery, USERNAME)

        erase_in_ws(aws, worker_context)

        assert (_meta(agents, plan_id)['approver_sub'], active_slots(agents, avery)) == (avery, 1)

    def test_a_plan_taken_off_the_list_is_not_reached(self, aws, pool, agents, worker_context):
        """TENETS.md D5's gap: the hide removes the plan's listing key, and no other index names it."""
        avery = _account(pool, ADDRESS, username=USERNAME)
        plan_id = _plan(agents, avery, USERNAME)
        plans_store.cancel_plan(agents, plan_id, now=NOW)
        plans_store.hide_plan(agents, plan_id, hidden_by=avery, now=NOW)

        _erase(aws, worker_context)

        assert (_meta(agents, plan_id)['approver_sub'], _cap(agents, avery) is not None) == (avery, True)

    def test_the_calls_are_the_ones_iam_grants(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        _plan(agents, avery, USERNAME)

        with recorded(aws['aggregates'].meta.client, people.AGENTS_TABLE) as sent:
            _erase(aws, worker_context)

        plans = [(op, request) for op, request in sent if partition_of(request).startswith('PLAN')]
        assert sorted({op for op, _ in plans}) == ['Query', 'UpdateItem']
        assert not any(partition_of(request).startswith(plans_store.CAP_PREFIX) for _, request in plans)
        for op, request in plans:
            if op == 'Query':
                assert request['IndexName'] == AGENTS_INDEX
                assert matches(partition_of(request), partitions('AGENT_LISTING_PARTITIONS'))
                assert named(request) <= granted('AGENT_LISTING_ATTRIBUTES')
                continue
            assert matches(partition_of(request), partitions('PLAN_APPROVER_PARTITIONS'))
            assert named(request) <= granted('PLAN_APPROVER_ATTRIBUTES')
            assert request.get('ReturnValues', 'NONE') == 'NONE'
