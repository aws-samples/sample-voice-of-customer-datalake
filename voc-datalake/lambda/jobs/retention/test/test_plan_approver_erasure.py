"""voc-retention: an erasure by email takes the person off the plans they approved (7.498.00, VBF-2; 8.00.00, G68 and
G69; TENETS.md D5, D8; jobs/retention/plan_approvers.py, in board_ballots.py's walk).

Plan mode keeps the approver on the plan's ``META`` (``approver_sub``, ``approver_username``, never shown) and lists it
by ``gsi1pk`` ``PLANS#{sub}`` (a hidden plan, since 8.00.00, by ``PLANSHIDDEN#{sub}``); their cap row is
``PLANCAP#{sub}`` (shared/plans_store.py). End to end in moto, as test_agent_people_fields.py:

- each plan the person approved loses its approver and its listing key, every other field kept (its steps too), so it
  is off their list; counted once a plan in ``agent_people_fields_cleared`` (an active one then stops at its next step:
  agents/plan_identity.py ``require_approver``); then their cap row is tombstoned and deleted (``plan_caps_deleted``);
- a plan the person took off their list is reached by its hidden listing, its ``hidden_by`` taken off too;
- another person's plan and cap row are left; a rerun finds nothing;
- a workspace's own erasure takes the person off that workspace's plans (by its registry, each plan's ``META`` naming
  it), never another workspace's or the deployment's, and leaves the cap row (every scope's count);
- the requests are the ones IAM grants (lib/stacks/retention-people-fields.ts, the inline policy's cap row delete; the
  plans' text, 8.00.00 G90: test_plan_text_erasure.py).
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Final

from jobs.retention import plan_approvers
from jobs.retention.test import test_agent_people_fields as people
from jobs.retention.test.people_records_support import granted, matches, named, partition_of, partitions
from jobs.retention.test.test_board_ballots import ADDRESS, OTHER_ADDRESS, SECOND_JOB, _account, _erase
from jobs.retention.test.test_plan_text_erasure import erased_plan_calls
from jobs.retention.test.test_radar_people_fields import _job, erase_in_ws
from jobs.retention.test.test_workspace_erasure import WS, WS_TWO
from shared import plans_store
from shared.agents_store import AGENTS_INDEX
from shared.digests import sha256_hex
from shared.retention import PLAN_CAPS_COUNTER
from shared.test.plan_fixture_plans import active_slots, fixture_plan

CLEARED: Final = people.CLEARED
USERNAME: Final = people.USERNAME
NOW: Final = datetime(2026, 11, 20, 9, 0, tzinfo=UTC)
#: What the erasure takes off a plan the person approved.
GONE: Final = ('approver_sub', 'approver_username', 'gsi1pk')

pool = people.pool
agents = people.agents


def _plan(table: Any, sub: str, username: str, workspace: str | None = None) -> plans_store.PlanAt:
    """A plan ``sub`` approved (shared/plans_store.py ``create_plan``: its META, its steps, a slot of its cap row; in
    ``workspace``, its registry row too, and since 8.00.00 its rows in that workspace's layer): where it is."""
    return plans_store.at_of(plans_store.create_plan(
        table, fixture_plan(), approver=plans_store.Approver(sub=sub, username=username), conversation_id=None, now=NOW,
        approval_workspace=workspace))


def _meta(table: Any, plan: plans_store.PlanRef) -> dict[str, Any]:
    return table.get_item(Key=plans_store.plan_key(plan), ConsistentRead=True)['Item']


def _cap(table: Any, sub: str) -> dict[str, Any] | None:
    return table.get_item(Key=plans_store.cap_key(sub), ConsistentRead=True).get('Item')


class TestThePersonsPlans:
    def test_each_loses_its_approver_and_listing_key_and_the_cap_row_goes(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        plan_ids = [_plan(agents, avery, USERNAME), _plan(agents, avery, USERNAME)]
        before = {plan_id: _meta(agents, plan_id) for plan_id in plan_ids}
        assert _cap(agents, avery) is not None

        assert _erase(aws, worker_context)['status'] == 'completed'

        for plan_id in plan_ids:
            meta = _meta(agents, plan_id)
            assert [field in meta for field in GONE] == [False, False, False]
            assert meta == {name: value for name, value in before[plan_id].items() if name not in GONE}
            assert plans_store.get_steps(agents, plan_id) != []
        assert plans_store.list_plans(agents, avery, limit=10) == []
        # G69: the cap row deleted, after its tombstone (no content: the sub hashed), and counted.
        assert _cap(agents, avery) is None
        tombstone = aws['aggregates'].get_item(Key={'pk': f'AUDIT#tombstone#{plan_approvers.PLAN_CAP_SOURCE}',
                                                    'sk': f'{sha256_hex(avery)}#META'})['Item']
        assert avery not in str(tombstone)
        assert (_job(aws).get(CLEARED), _job(aws).get(PLAN_CAPS_COUNTER)) == (2, 1)

    def test_another_person_s_plan_and_cap_are_left_and_a_rerun_finds_nothing(self, aws, pool, agents,
                                                                              worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        blake = _account(pool, OTHER_ADDRESS, username='blake')
        _plan(agents, avery, USERNAME)
        theirs = _plan(agents, blake, 'blake')
        _erase(aws, worker_context)

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert (_meta(agents, theirs)['approver_sub'], active_slots(agents, blake)) == (blake, 1)
        assert [meta['plan_id'] for meta in plans_store.list_plans(agents, blake, limit=10)] == [theirs.plan_id]
        assert CLEARED not in _job(aws, SECOND_JOB)

    def test_a_workspace_s_own_erasure_reaches_its_own_plans_only(self, aws, pool, agents, worker_context):
        """G68 (D8): by its agents registry, each plan's META naming it; another workspace's plan, the deployment's
        and the cap row (a count of every scope's plans) are left."""
        avery = _account(pool, ADDRESS, username=USERNAME)
        mine = _plan(agents, avery, USERNAME, WS)
        hidden = _plan(agents, avery, USERNAME, WS)
        plans_store.cancel_plan(agents, hidden, now=NOW)
        plans_store.hide_plan(agents, hidden, hidden_by=avery, now=NOW)
        theirs = _plan(agents, avery, USERNAME, WS_TWO)
        deployments = _plan(agents, avery, USERNAME)

        erase_in_ws(aws, worker_context)

        for plan_id in (mine, hidden):
            meta = _meta(agents, plan_id)
            assert [field in meta for field in (*GONE, 'hidden_by')] == [False] * 4
        assert [_meta(agents, plan_id)['approver_sub'] for plan_id in (theirs, deployments)] == [avery, avery]
        assert active_slots(agents, avery) == 3

    def test_a_plan_taken_off_the_list_is_reached_by_its_hidden_listing(self, aws, pool, agents, worker_context):
        """G69: the hide lists the plan under ``PLANSHIDDEN#{approver}``; the erasure takes the approver and the
        person's ``hidden_by`` off it, and it leaves every listing."""
        avery = _account(pool, ADDRESS, username=USERNAME)
        plan_id = _plan(agents, avery, USERNAME)
        plans_store.cancel_plan(agents, plan_id, now=NOW)
        plans_store.hide_plan(agents, plan_id, hidden_by=avery, now=NOW)

        _erase(aws, worker_context)

        meta = _meta(agents, plan_id)
        assert [field in meta for field in (*GONE, 'hidden_by')] == [False] * 4
        assert (meta['hidden_at'], _job(aws).get(CLEARED)) == (plans_store.iso(NOW), 1)

    def test_the_calls_are_the_ones_iam_grants(self, aws, pool, agents, worker_context):
        avery, sent = erased_plan_calls(aws, pool, agents, worker_context, _plan)

        plans = [(op, request) for op, request in sent if partition_of(request).startswith('PLAN')
                 and not partition_of(request).startswith(plans_store.CAP_PREFIX)]
        assert sorted({op for op, _ in plans}) == ['Query', 'UpdateItem']
        caps = [(op, partition_of(request)) for op, request in sent
                if partition_of(request).startswith(plans_store.CAP_PREFIX)]
        assert caps == [('DeleteItem', f'{plans_store.CAP_PREFIX}{avery}')]
        for op, request in plans:
            if op == 'Query' and 'IndexName' not in request:
                # G90: the plan's own rows read for their text (test_plan_text_erasure.py pins those reads).
                assert matches(partition_of(request), partitions('PLAN_APPROVER_PARTITIONS'))
                assert named(request) <= granted('PLAN_TEXT_ATTRIBUTES')
                continue
            if op == 'Query':
                assert request['IndexName'] == AGENTS_INDEX
                assert matches(partition_of(request), partitions('AGENT_LISTING_PARTITIONS'))
                assert named(request) <= granted('AGENT_LISTING_ATTRIBUTES')
                continue
            assert matches(partition_of(request), partitions('PLAN_APPROVER_PARTITIONS'))
            assert named(request) <= granted('PLAN_WRITE_ATTRIBUTES')
            assert request.get('ReturnValues', 'NONE') == 'NONE'
