"""voc-retention: an erasure by email declines a plan step whose waiting write names the erased address (8.00.00, review
retention-04 #2; TENETS.md D1, D5; jobs/retention/plan_steps.py, in plan_text.py's walk of each reached plan).

End to end in moto, as test_plan_text_erasure.py:

- a workspace's erasure reaches a plan another person approved; its step waiting on a write that names the address
  fails with the erasure's reason, its waiting write removed, a ``step_declined`` journal event records it (no
  address), the step counts once in ``plan_steps_declined``, and its approver can no longer approve it;
- a waiting retry whose reason quotes the address is declined the same way;
- a waiting write that names nobody erased stays waiting, untouched;
- a rerun changes nothing; a step its approver resolved after it was read is left as they left it;
- the requests are the ones IAM grants (lib/stacks/retention-people-fields.ts reads the step, retention-plan-steps.ts
  declines it and journals it).
"""
from __future__ import annotations

import json
import re
from typing import Any, Final

from jobs.retention import plan_steps
from jobs.retention.test import test_agent_people_fields as people
from jobs.retention.test.people_records_support import (
    PLANS_AT,
    STACKS,
    _list_body,
    approved_plan,
    granted,
    matches,
    named,
    partition_of,
    partitions,
)
from jobs.retention.test.test_board_ballots import ADDRESS, OTHER_ADDRESS, _account
from jobs.retention.test.test_named_workspace_erasure import _job_row as workspace_job_row
from jobs.retention.test.test_radar_people_fields import erase_in_ws
from jobs.retention.test.test_workspace_erasure import WS
from jobs.retention.test.wire_requests import wire_requests
from shared import plans_store
from shared.erasure_redact import LiteralRedactor
from shared.ingest_tables import table_view
from shared.retention import PLAN_STEPS_DECLINED_COUNTER

pool = people.pool
agents = people.agents

STEP: Final = 's1'
FINGERPRINT: Final = 'a' * 64


def _waiting(table: Any, plan: plans_store.PlanRef, pending: dict[str, Any]) -> None:
    """The plan's first step paused for its approver on ``pending`` (agents/conductor/plan_execution.py's pause)."""
    plans_store.update_step(table, plan, STEP, plans_store.Change(
        {'status': plans_store.STEP_NEEDS_APPROVAL, 'pending_json': json.dumps(pending, sort_keys=True),
         'pending_fingerprint': FINGERPRINT, 'pending_since': '2026-12-01T00:00:00+00:00'},
        (plans_store.STEP_PENDING,)), now=PLANS_AT)


def _write(address: str) -> dict[str, Any]:
    return {'tool': 'invite_participants', 'args': {'emails': [address.upper()]}, 'fingerprint': FINGERPRINT,
            'reason': 'The write differs from the approved plan.'}


def _blakes_plan(aws_agents: Any, pool_: Any, pending: dict[str, Any]) -> tuple[str, plans_store.PlanAt]:
    """A plan another person approved in ``WS``, its first step waiting on ``pending``; the approver's sub and where the
    plan is."""
    _account(pool_, ADDRESS, username=people.USERNAME)
    blake = _account(pool_, OTHER_ADDRESS, username='blake')
    plan = approved_plan(aws_agents, blake, 'blake', WS)
    _waiting(aws_agents, plan, pending)
    return blake, plan


def _declined_events(table: Any, plan: plans_store.PlanRef) -> list[dict[str, Any]]:
    """The plan's journal events that record an erasure's decline."""
    rows = table.query(KeyConditionExpression='pk = :p AND begins_with(sk, :e)', ConsistentRead=True,
                       ExpressionAttributeValues={':p': plans_store.at(plan).pk,
                                                  ':e': plans_store.EVENT_SK_PREFIX})['Items']
    return [row for row in rows if row['kind'] == plan_steps.EVENT_KIND]


class TestAnotherApproversWaitingWrite:
    def test_it_is_declined_journalled_and_counted(self, aws, pool, agents, worker_context):
        _, plan = _blakes_plan(agents, pool, _write(ADDRESS))

        erase_in_ws(aws, worker_context)

        step = plans_store.get_step(agents, plan, STEP) or {}
        assert step['status'] == plans_store.STEP_FAILED
        assert step['error'] == plans_store.ERASED_DECLINED_ERROR
        assert not set(plans_store.PENDING_FIELDS) & set(step)
        [event] = _declined_events(agents, plan)
        assert (event['step_id'], event['summary']) == (STEP, plan_steps.EVENT_SUMMARY)
        assert ADDRESS not in json.dumps(step, default=str).lower()
        assert workspace_job_row(aws).get(PLAN_STEPS_DECLINED_COUNTER) == 1

    def test_its_approver_can_no_longer_approve_it(self, aws, pool, agents, worker_context):
        _, plan = _blakes_plan(agents, pool, _write(ADDRESS))

        erase_in_ws(aws, worker_context)

        assert plans_store.approve_step(agents, plan, STEP, fingerprint=FINGERPRINT, now=PLANS_AT) is None

    def test_a_waiting_retry_quoting_the_address_is_declined_too(self, aws, pool, agents, worker_context):
        retry = plans_store.retry_pending(plans_store.RetryOffer(tool='create_project', args={'name': 'Checkout'}),
                                          f'{ADDRESS.upper()} could not be reached')
        _, plan = _blakes_plan(agents, pool, retry)

        erase_in_ws(aws, worker_context)

        step = plans_store.get_step(agents, plan, STEP) or {}
        assert (step['status'], step['error']) == (plans_store.STEP_FAILED, plans_store.ERASED_DECLINED_ERROR)

    def test_a_write_naming_nobody_erased_stays_waiting(self, aws, pool, agents, worker_context):
        _, plan = _blakes_plan(agents, pool, _write('someone.else@example.org'))
        before = plans_store.get_step(agents, plan, STEP)

        erase_in_ws(aws, worker_context)

        assert plans_store.get_step(agents, plan, STEP) == before
        assert PLAN_STEPS_DECLINED_COUNTER not in workspace_job_row(aws)


class TestNothingTwice:
    def test_a_rerun_declines_nothing_more(self, agents):
        plan = approved_plan(agents, 'sub-blake', 'blake')
        _waiting(agents, plan, _write(ADDRESS))
        row = _step_row(agents, plan)
        assert _decline(agents, plan, row)
        after = plans_store.get_step(agents, plan, STEP)

        run: dict[str, Any] = {}
        assert not _decline(agents, plan, row, run)

        assert plans_store.get_step(agents, plan, STEP) == after
        assert PLAN_STEPS_DECLINED_COUNTER not in json.dumps(run)
        assert len(_declined_events(agents, plan)) == 1

    def test_a_step_its_approver_resolved_meanwhile_is_left_as_they_left_it(self, agents):
        plan = approved_plan(agents, 'sub-blake', 'blake')
        _waiting(agents, plan, _write(ADDRESS))
        row = _step_row(agents, plan)
        plans_store.decline_step(agents, plan, STEP, now=PLANS_AT)
        resolved = plans_store.get_step(agents, plan, STEP)

        assert not _decline(agents, plan, row)

        assert plans_store.get_step(agents, plan, STEP) == resolved
        assert not _declined_events(agents, plan)


def _decline(table: Any, plan: plans_store.PlanAt, row: dict[str, Any], run: dict[str, Any] | None = None) -> bool:
    """plan_steps.py's decline of ``row`` by the address, as plan_text.py calls it."""
    return plan_steps.decline_if_erased({} if run is None else run, table_view(None, table), table, plan, row,
                                        LiteralRedactor(ADDRESS), lambda: None)


def _step_row(table: Any, plan: plans_store.PlanRef) -> dict[str, Any]:
    """The step as plan_text.py's Query reads it (the fields plan_steps.py reads, with its key)."""
    step = plans_store.get_step(table, plan, STEP) or {}
    return {'pk': plans_store.at(plan).pk, 'sk': f'{plans_store.STEP_SK_PREFIX}{STEP}',
            **{name: step[name] for name in plan_steps.READ_FIELDS}}


def test_the_calls_are_the_ones_iam_grants(aws, pool, agents, worker_context):
    _, plan = _blakes_plan(agents, pool, _write(ADDRESS))
    pk = plans_store.at(plan).pk
    with wire_requests(aws['aggregates'].meta.client, lambda operation, body: body.get('TableName')
                       == people.AGENTS_TABLE and operation in ('Query', 'UpdateItem', 'PutItem')) as sent:
        erase_in_ws(aws, worker_context)

    reads = [request for op, request in sent if op == 'Query' and partition_of(request) == pk]
    assert reads
    assert all(named(request) <= granted('PLAN_TEXT_ATTRIBUTES') for request in reads)
    writes = [(op, request) for op, request in sent if op != 'Query' and _partition(request) == pk]
    updates = [request for op, request in writes if op == 'UpdateItem']
    puts = [request for op, request in writes if op == 'PutItem']
    declines = [request for request in updates if request['Key']['sk'] == {'S': f'{plans_store.STEP_SK_PREFIX}{STEP}'}
                and 'REMOVE' in request['UpdateExpression']]
    # (the journal's counter names its attribute bare, ``ADD event_seq :one``: no placeholder ``named`` reads)
    counters = [request for request in updates if request['UpdateExpression'] == 'ADD event_seq :one']
    assert len(declines) == len(counters) == len(puts) == 1
    # the grants' literal partition and their imported workspace one (workspace-delete-grants.ts
    # WORKSPACE_PLAN_PARTITION, one workspace id's layer)
    allowed = [*partitions('PLAN_APPROVER_PARTITIONS'), f"WS#ws_{'?' * 26}#PLAN#*"]
    assert 'PLAN#*' in _list_body(STACKS / 'retention-plan-steps.ts', 'PLAN_STEP_PARTITIONS')
    assert all(matches(_partition(request), allowed) for _, request in writes)
    assert named(declines[0]) <= _plan_steps_list('PLAN_STEP_DECLINE_ATTRIBUTES')
    assert declines[0].get('ReturnValues', 'NONE') == 'NONE'
    assert named(counters[0]) | {'event_seq'} <= _plan_steps_list('PLAN_STEP_DECLINE_ATTRIBUTES')
    assert counters[0]['ReturnValues'] == 'UPDATED_NEW'
    assert set(puts[0]['Item']) <= _plan_steps_list('PLAN_EVENT_ATTRIBUTES')
    assert puts[0]['ConditionExpression'] == 'attribute_not_exists(pk)'
    assert puts[0].get('ReturnValues', 'NONE') == 'NONE'


def _plan_steps_list(constant: str) -> set[str]:
    """The strings a list of retention-plan-steps.ts names."""
    return set(re.findall(r"'([^']+)'", _list_body(STACKS / 'retention-plan-steps.ts', constant)))


def _partition(request: dict[str, Any]) -> str:
    key = request.get('Key') or request.get('Item') or {}
    return str((key.get('pk') or {}).get('S') or '')
