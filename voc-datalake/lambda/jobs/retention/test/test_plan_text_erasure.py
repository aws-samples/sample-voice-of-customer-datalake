"""voc-retention: an erasure by email takes the erased address out of plan mode's plans' text (8.00.00, G90; TENETS.md
D5; jobs/retention/plan_text.py, in plan_approvers.py's walk).

End to end in moto, as test_plan_approver_erasure.py:

- a plan the person approved loses the address (any case) from its goal, its approved document, its summary, its
  steps' titles, outputs and errors and its journal's lines, each replaced by ``[removed]``, the text around it and
  every other address kept; each row changed counted once in ``free_text_redacted``; a rerun changes nothing;
- a workspace's erasure reaches every plan its registry lists, whoever approved it, its approver kept;
- (8.00.00, review retention-04 residual) a deployment plan someone else approved is reached through the deployment's
  plans registry; one approved before that registry keeps its text until the layout backfill lists it;
- a row that changed after it was read is read again and rewritten from its new value;
- the requests are the ones IAM grants (lib/stacks/retention-people-fields.ts ``PLAN_TEXT_ATTRIBUTES``,
  ``PLAN_WRITE_ATTRIBUTES``).
"""
from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, Final

from jobs.retention import plan_text
from jobs.retention.test import test_agent_people_fields as people
from jobs.retention.test.people_records_support import (
    PLANS_AT,
    approved_plan,
    granted,
    matches,
    named,
    partition_of,
    partitions,
    recorded,
)
from jobs.retention.test.test_board_ballots import ADDRESS, OTHER_ADDRESS, SECOND_JOB, _account, _erase
from jobs.retention.test.test_radar_people_fields import _job, erase_in_ws
from jobs.retention.test.test_workspace_erasure import WS
from shared import plans_store
from shared.erasure_redact import PLACEHOLDER, LiteralRedactor
from shared.retention import FREE_TEXT_COUNTER
from shared.test.plan_fixture_plans import fixture_plan

USERNAME: Final = people.USERNAME
#: The address as people typed it: another case than the erased value.
TYPED: Final = ADDRESS.upper()

pool = people.pool
agents = people.agents


def _plan(table: Any, sub: str, username: str, workspace: str | None = None) -> plans_store.PlanAt:
    """A plan ``sub`` approved whose goal, step title and arguments quote the address beside another one, with a step's
    output and error, a journal line and a summary that quote it too; where its rows are (8.00.00: a workspace's in
    its layer)."""
    plan = fixture_plan()
    plan['goal'] = f'Invite {TYPED} and {OTHER_ADDRESS} to the checkout project'
    plan['steps'][0]['title'] = f'Create the project for {TYPED}'
    plan['steps'][0]['write']['args']['name'] = f'Checkout ({TYPED})'
    plan_id = approved_plan(table, sub, username, workspace, plan=plan)
    table.update_item(Key=plans_store.step_key(plan_id, 's1'), UpdateExpression='SET outputs = :o, #e = :e',
                      ExpressionAttributeNames={'#e': 'error'},
                      ExpressionAttributeValues={':o': {'project_id': 'p1', 'note': f'made for {TYPED}'},
                                                 ':e': f'{TYPED} could not be reached'})
    plans_store.append_event(table, plan_id, 'step_finished', f'Wrote to {TYPED} about it', now=PLANS_AT, step_id='s1')
    plans_store.append_event(table, plan_id, 'step_started', 'Generating personas', now=PLANS_AT, step_id='s2')
    table.update_item(Key=plans_store.plan_key(plan_id), UpdateExpression='SET summary = :s',
                      ExpressionAttributeValues={':s': f'Done for {TYPED}.'})
    return plan_id


def _rows(table: Any, plan: plans_store.PlanRef) -> dict[str, dict[str, Any]]:
    found = table.query(KeyConditionExpression='pk = :p', ExpressionAttributeValues={':p': plans_store.at(plan).pk},
                        ConsistentRead=True)['Items']
    return {str(row['sk']): row for row in found}


def _holds_address(rows: dict[str, dict[str, Any]]) -> bool:
    return ADDRESS in json.dumps(rows, default=str).lower()


class TestThePersonsPlans:
    def test_its_text_loses_the_address_and_keeps_the_rest(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        plan_id = _plan(agents, avery, USERNAME)

        assert _erase(aws, worker_context)['status'] == 'completed'

        rows = _rows(agents, plan_id)
        meta, step, events = rows['META'], rows['STEP#s1'], sorted(sk for sk in rows if sk.startswith('EVT#'))
        assert not _holds_address(rows)
        assert meta['goal'] == f'Invite {PLACEHOLDER} and {OTHER_ADDRESS} to the checkout project'
        stored = plans_store.stored_plan(meta)
        assert (stored['goal'], stored['steps'][0]['title'], stored['steps'][0]['write']['args']['name']) == (
            meta['goal'], f'Create the project for {PLACEHOLDER}', f'Checkout ({PLACEHOLDER})')
        assert meta['summary'] == f'Done for {PLACEHOLDER}.'
        assert (step['title'], step['outputs'], step['error']) == (
            f'Create the project for {PLACEHOLDER}', {'project_id': 'p1', 'note': f'made for {PLACEHOLDER}'},
            f'{PLACEHOLDER} could not be reached')
        assert [rows[sk]['summary'] for sk in events] == [f'Wrote to {PLACEHOLDER} about it', 'Generating personas']
        # META, the first step and the first journal line: one count each.
        assert _job(aws)[FREE_TEXT_COUNTER] == 3

    def test_a_rerun_changes_nothing(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        plan_id = _plan(agents, avery, USERNAME)
        _erase(aws, worker_context)
        before = _rows(agents, plan_id)

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert _rows(agents, plan_id) == before
        assert FREE_TEXT_COUNTER not in _job(aws, SECOND_JOB)


class TestOtherPeoplesPlans:
    def test_a_workspace_s_erasure_reaches_every_plan_its_registry_lists(self, aws, pool, agents, worker_context):
        _account(pool, ADDRESS, username=USERNAME)
        blake = _account(pool, OTHER_ADDRESS, username='blake')
        plan_id = _plan(agents, blake, 'blake', WS)

        erase_in_ws(aws, worker_context)

        rows = _rows(agents, plan_id)
        assert not _holds_address(rows)
        assert rows['META']['approver_sub'] == blake

    def test_a_deployment_plan_someone_else_approved_is_reached_through_the_deployments_registry(
            self, aws, pool, agents, worker_context):
        """Before 8.00.00's review fix (retention-04 residual) no listing named it, and it kept the address."""
        _account(pool, ADDRESS, username=USERNAME)
        blake = _account(pool, OTHER_ADDRESS, username='blake')
        plan_id = _plan(agents, blake, 'blake')

        assert _erase(aws, worker_context)['status'] == 'completed'

        rows = _rows(agents, plan_id)
        assert not _holds_address(rows)
        assert rows['META']['approver_sub'] == blake
        assert _job(aws)[FREE_TEXT_COUNTER] == 3

    def test_one_approved_before_the_registry_keeps_its_text_until_the_backfill_lists_it(
            self, aws, pool, agents, worker_context):
        _account(pool, ADDRESS, username=USERNAME)
        blake = _account(pool, OTHER_ADDRESS, username='blake')
        plan_id = _plan(agents, blake, 'blake')
        agents.delete_item(Key=plans_store.deployment_registry_key(plan_id.plan_id))
        before = _rows(agents, plan_id)

        _erase(aws, worker_context)

        assert _rows(agents, plan_id) == before


class TestARowChangedMeanwhile:
    def test_it_is_read_again_and_rewritten_from_its_new_value(self, agents):
        avery = 'sub-avery'
        plan_id = _plan(agents, avery, USERNAME)
        moved = f'Now for {TYPED} and more'

        class Racing:
            """The table, its first update preceded by another writer's change of the goal."""
            def __init__(self) -> None:
                self.raced = False

            def __getattr__(self, name: str) -> Any:
                return getattr(agents, name)

            def update_item(self, **request: Any) -> Any:
                if not self.raced and request['Key'] == plans_store.plan_key(plan_id):
                    self.raced = True
                    agents.update_item(Key=request['Key'], UpdateExpression='SET goal = :g',
                                       ExpressionAttributeValues={':g': moved})
                return agents.update_item(**request)

        run: dict[str, Any] = {}
        calls: list[int] = []
        plan_text.redact_plan(run, Racing(), plan_id, LiteralRedactor(ADDRESS), lambda: calls.append(1))

        assert _rows(agents, plan_id)['META']['goal'] == f'Now for {PLACEHOLDER} and more'
        assert not _holds_address(_rows(agents, plan_id))
        assert calls

    def test_no_address_no_write(self, agents):
        plan_id = _plan(agents, 'sub-avery', USERNAME)
        before = _rows(agents, plan_id)
        plan_text.redact_plan({}, agents, plan_id, LiteralRedactor(''), lambda: None)
        plan_text.redact_plan({}, agents, plan_id, None, lambda: None)
        assert _rows(agents, plan_id) == before


def erased_plan_calls(aws, pool, agents, worker_context,
                      plan: Callable[[Any, str, str], plans_store.PlanAt]) -> tuple[str, list]:
    """An approver's plan (``plan``: the suite's own fixture) erased by address: the approver's sub, and the calls the
    erasure made on voc-agents (test_plan_approver_erasure.py's IAM case too)."""
    avery = _account(pool, ADDRESS, username=USERNAME)
    plan(agents, avery, USERNAME)
    with recorded(aws['aggregates'].meta.client, people.AGENTS_TABLE) as sent:
        _erase(aws, worker_context)
    return avery, list(sent)


def test_the_calls_are_the_ones_iam_grants(aws, pool, agents, worker_context):
    _, sent = erased_plan_calls(aws, pool, agents, worker_context, _plan)
    texts = [(op, request) for op, request in sent if partition_of(request).startswith(plans_store.PLAN_PK_PREFIX)
             and 'IndexName' not in request]
    assert sorted({op for op, _ in texts}) == ['Query', 'UpdateItem']
    for op, request in texts:
        assert matches(partition_of(request), partitions('PLAN_APPROVER_PARTITIONS'))
        if op == 'Query':
            assert request['Select'] == 'SPECIFIC_ATTRIBUTES'
            assert named(request) <= granted('PLAN_TEXT_ATTRIBUTES')
            continue
        assert named(request) <= granted('PLAN_WRITE_ATTRIBUTES')
        assert request.get('ReturnValues', 'NONE') == 'NONE'
