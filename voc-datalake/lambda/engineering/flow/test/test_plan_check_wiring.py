"""(7.608.00) A plan check's review reader wired through its two readers: the board's ``flow`` view (FlowGuard, over
the recorded outputs) reads each round from its own review and records it, and the runtime's plan (RunStore, over
the workspace) keeps the rounds it read once the run is at a person, so the run monitor, which reads no review,
shows the run where it is."""
from __future__ import annotations

import copy
import json
from typing import Any

import boto3

from engineering.board.flow_guard import FlowGuard
from engineering.board.store import BoardStore, slot_sk
from engineering.board.test.table import RUN, TABLE, engineering_table
from engineering.flow.conductor import APPROVE, DONE, GO, REQUEST_CHANGES
from engineering.flow.record import review_reader
from engineering.flow.test.fixtures import put_flow
from engineering.flow.test.test_conductor_plan_check import _definition
from engineering.rows import run_pk
from engineering.runtime.runs import RunStore
from shared.workflow_schema import encode_definition

COMMIT = 'a' * 40


def _key(agent: str) -> str:
    return f'ws/default/runs/{RUN}/{agent}/commits/{COMMIT}/_review/attempt-1/review.json'


def _review(verdict: str) -> bytes:
    return json.dumps({'schema': 'voc-review/1', 'verdict': verdict, 'reasons': [], 'findings': 0}).encode()


def _done(client: Any, rows: list[tuple[str, str, str, int, str]], max_rounds: int = 2) -> None:
    """The run's flow (a hunter's plan, then its check) and its tasks, each ended done: (id, step, role, second,
    holder), a holder's review key its result."""
    definition = copy.deepcopy(_definition('hunter'))
    check = next(node for node in definition['nodes'] if node['id'] == 'check')
    check['data']['params']['max_rounds'] = max_rounds
    put_flow(client, TABLE, RUN, definition=encode_definition(definition))
    table = boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)
    for task_id, step, role, second, holder in rows:
        BoardStore(client, TABLE, new_id=lambda task_id=task_id: task_id).post(
            'default', RUN, role=role, title=step, spec={'n': task_id}, parent_task='', priority=0,
            actor='coordinator-1', step=step)
        table.update_item(Key={'pk': run_pk('default', RUN), 'sk': f'TASK#{task_id}'},
                          UpdateExpression='SET #s = :done, lease_agent = :holder, result_keys = :keys, updated_at = :at',
                          ExpressionAttributeNames={'#s': 'state'},
                          ExpressionAttributeValues={':done': 'done', ':holder': holder, ':keys': {_key(holder)},
                                                     ':at': f'2026-12-14T10:00:{second:02d}+00:00'})


def _plan_rounds(client: Any) -> list[tuple[str, str]]:
    rows = client.query(TableName=TABLE, KeyConditionExpression='pk = :pk AND begins_with(sk, :p)',
                        ExpressionAttributeValues={':pk': {'S': run_pk('default', RUN)},
                                                   ':p': {'S': 'STEP#check#plan_round#'}})['Items']
    return sorted((row['task_id']['S'], row['verdict']['S']) for row in rows)


def test_the_boards_flow_view_reads_each_round_from_its_own_review_and_records_it():
    with engineering_table() as client:
        _done(client, [('task-1', 'plan', 'hunter', 1, 'hunter-1'), ('task-2', 'check', 'plan-reviewer', 2,
                                                                       'plan-reviewer-2')])
        objects = {_key('plan-reviewer-2'): _review(APPROVE)}
        store = BoardStore(client, TABLE, new_id=lambda: 'task-9')
        view = FlowGuard(store, outputs=lambda key, _limit: objects.get(key)).view(RUN, 'coordinator-1')
        assert {step['step']: step['status'] for step in view['flow']['steps']}['check'] == DONE
        assert _plan_rounds(client) == [('task-2', APPROVE)]
        # (a board with no outputs reader reads the round the view recorded)
        plan = FlowGuard(store).plan(RUN)
        assert plan is not None
        assert (plan.steps['check'].status, plan.steps['check'].verdict) == (DONE, GO)


def test_the_runtime_keeps_the_rounds_it_read_once_the_run_is_at_a_person_for_the_run_monitor():
    with engineering_table() as client:
        _done(client, [('task-1', 'plan', 'hunter', 1, 'hunter-1'),
                       ('task-2', 'check', 'plan-reviewer', 2, 'plan-reviewer-2'),
                       ('task-3', 'check', 'hunter', 3, 'hunter-3'),
                       ('task-4', 'check', 'plan-reviewer', 4, 'plan-reviewer-4')], max_rounds=1)
        objects = {_key('plan-reviewer-2'): _review(REQUEST_CHANGES), _key('plan-reviewer-4'): _review(REQUEST_CHANGES)}
        table = boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)
        monitor = RunStore(table).flow_plan(RUN)   # (before: no review read, never past the check)
        assert monitor is not None
        assert monitor.decision_point == ''
        reading = RunStore(table, reviews=review_reader(lambda key, _limit: objects.get(key)))
        plan = reading.flow_plan(RUN, keep_verdicts=True)
        assert plan is not None
        assert plan.decision_point == 'flow:human'
        reading.keep_verdicts(RUN)
        assert _plan_rounds(client) == [('task-2', REQUEST_CHANGES), ('task-4', REQUEST_CHANGES)]
        after = RunStore(table).flow_plan(RUN)
        assert after is not None
        assert after.decision_point == 'flow:human'


def test_a_plan_checks_post_takes_its_slot_so_one_task_at_a_time_lands():
    with engineering_table() as client:
        _done(client, [('task-1', 'plan', 'hunter', 1, 'hunter-1')])
        fields = FlowGuard(BoardStore(client, TABLE, new_id=lambda: 'task-9')).post_fields(
            RUN, {'flow_step': 'check'}, role='plan-reviewer', poster='coordinator', spec={'n': 'review'},
            parent_task='')
        assert (fields.step, fields.slot) == ('check', slot_sk('check', '', 0))
