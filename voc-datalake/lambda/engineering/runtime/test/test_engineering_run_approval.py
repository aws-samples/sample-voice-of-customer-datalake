"""The run control at a flow's approval step (7.149.00): when the supervisor sends a run to a decision point its flow
reached (an ``end`` step at a person, every step before it done), the control calls its ``on_approval`` once, so an
Understand run's packs are drafted for the approver; never at a blocked step, another decision point, or a point the
run waits at already, and a hook that fails never keeps the run from its decision point."""
from typing import Any

import boto3
import pytest

from engineering.board.store import BoardStore
from engineering.flow.test.fixtures import TEMPLATES
from engineering.runtime.runs import RunCaps, RunStore, TableRunControl
from engineering.runtime.test.conftest import RUN, TABLE
from shared.workflow_schema import encode_definition

PK = f'WS#default#RUN#{RUN}'


def _done(table: Any, task_id: str, step: str, *, shard: str = '') -> None:
    """One task of ``step`` (its role the step's name), posted by the coordinator and ended done."""
    board = BoardStore(boto3.client('dynamodb', region_name='us-east-1'), TABLE, new_id=lambda: task_id)
    board.post('default', RUN, step=step, shard=shard, role=step, title=step, actor='coordinator-1',
               spec={'task': task_id}, priority=0, parent_task='')
    done = {'state': 'done'}   # (the task's end, as its agent's last write leaves it)
    table.update_item(Key={'pk': PK, 'sk': f'TASK#{task_id}'}, UpdateExpression='SET #state = :state',
                      ExpressionAttributeNames={'#state': 'state'}, ExpressionAttributeValues={':state': done['state']})


def _mapped(table: Any) -> RunStore:
    """An Understand run whose map fanned out one package and whose mapper and understander are done: at its
    approval step."""
    runs = RunStore(table)
    runs.start(RUN, caps=RunCaps(max_tasks=10), now=86_400, flow='wf_understand',
               flow_definition=encode_definition(TEMPLATES['understand-repository']), flow_revision=4,
               actor='admin-1')
    table.put_item(Item={'pk': PK, 'sk': 'STEP#map#fan_out', 'kind': 'step_record', 'step': 'map',
                         'record': 'fan_out', 'shards': ['core'], 'by': 'coordinator-1', 'at': 'now'})
    _done(table, 'task-1', 'mapper', shard='core')
    _done(table, 'task-2', 'understander')
    return runs


def test_reaching_the_approval_step_calls_on_approval_once(aws):
    runs = _mapped(aws[1])
    reached: list[str] = []
    control = TableRunControl(runs, clock=lambda: 90_000.0, on_approval=reached.append)
    stop = control.flow_stop(RUN)
    assert stop is not None
    control.needs_human(RUN, stop.point)
    assert reached == [RUN]
    control.needs_human(RUN, stop.point)   # (waiting there already: nothing asked again)
    assert reached == [RUN]


def test_another_decision_point_calls_no_hook(aws):
    runs = _mapped(aws[1])
    reached: list[str] = []
    TableRunControl(runs, clock=lambda: 90_000.0, on_approval=reached.append).needs_human(RUN, 'budget')
    assert reached == []


def test_a_blocked_step_is_no_approval(aws):
    """A run whose flow is still mapping, sent to a flow point by name (a blocked step): not its approval."""
    runs = RunStore(aws[1])
    runs.start(RUN, caps=RunCaps(max_tasks=10), now=86_400, flow='wf_understand',
               flow_definition=encode_definition(TEMPLATES['understand-repository']), flow_revision=4)
    reached: list[str] = []
    TableRunControl(runs, clock=lambda: 90_000.0, on_approval=reached.append).needs_human(RUN, 'flow:map')
    assert reached == []


def test_a_hook_that_fails_never_keeps_the_run_from_its_decision_point(aws):
    runs = _mapped(aws[1])

    def failing(_run_id: str) -> None:
        raise RuntimeError('the hand-on failed')

    TableRunControl(runs, clock=lambda: 90_000.0, on_approval=failing).needs_human(RUN, 'flow:approval')
    run = runs.get(RUN)
    assert run is not None
    assert (run.status, run.waiting_at) == ('needs_human', 'flow:approval')


def test_a_control_built_without_the_hook_is_unchanged(aws):
    runs = _mapped(aws[1])
    TableRunControl(runs, clock=lambda: 90_000.0).needs_human(RUN, 'flow:approval')
    run = runs.get(RUN)
    assert run is not None
    assert run.status == 'needs_human'


def test_the_runtimes_control_hands_the_draft_on(monkeypatch: pytest.MonkeyPatch):
    from engineering.runtime import handler
    handed: list[dict[str, Any]] = []
    monkeypatch.setattr(handler, '_hand_on', handed.append)
    handler._draft_at_approval(RUN)
    assert handed == [{'action': 'draft_pack', 'run_id': RUN}]


def test_the_draft_action_reads_the_run_at_its_approval_step_again(aws, monkeypatch: pytest.MonkeyPatch):
    """The ``draft_pack`` action's own check (``handler._at_approval_step``), on the run's plan read now: at the
    approval step, yes; a run still mapping, or one with no flow, no."""
    from engineering.runtime import handler
    runs = _mapped(aws[1])
    monkeypatch.setattr(handler, '_runs', lambda: runs)
    TableRunControl(runs, clock=lambda: 90_000.0).needs_human(RUN, 'flow:approval')
    assert handler._at_approval_step(RUN) is True


def test_a_run_still_mapping_or_without_a_flow_is_not_at_its_approval_step(aws, monkeypatch: pytest.MonkeyPatch):
    from engineering.runtime import handler
    mapping = RunStore(aws[1])
    mapping.start(RUN, caps=RunCaps(max_tasks=10), now=86_400, flow='wf_understand',
                  flow_definition=encode_definition(TEMPLATES['understand-repository']), flow_revision=4)
    monkeypatch.setattr(handler, '_runs', lambda: mapping)
    other = '01JD3R4NZXQ7Y2W8K4M6P9T0AZ'
    RunStore(aws[1]).start(other, caps=RunCaps(max_tasks=10), now=86_400, flow='wf_x')
    assert [handler._at_approval_step(RUN), handler._at_approval_step(other)] == [False, False]
