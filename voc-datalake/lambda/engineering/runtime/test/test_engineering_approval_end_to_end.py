"""An Understand run reaches its approval step through the runtime's own path (7.149.00), on moto: voc-engineering-
runtime's ``tick`` action (``lambda_handler`` with a Lambda context, as the supervisor's rule invokes it) sends the run
to ``flow:approval``, hands the draft on as an invocation of its own (``draft_pack``), and that invocation drafts the
mapped package and writes the run's ``KPACKRUN#`` row. A second tick hands nothing more on, and the draft handed on
twice drafts once.

The gap this closes: 7.120.00's tests drafted only by calling the draft, never through the tick, so a run waiting at
its approval step drafted nothing in production and nothing showed it.
"""
from __future__ import annotations

from typing import Any

import boto3
import pytest

from engineering.board.store import BoardStore
from engineering.connectors.identity import DEFAULT_WORKSPACE as WORKSPACE
from engineering.flow.record import flow_item
from engineering.flow.test.fixtures import TEMPLATES
from engineering.knowledge.notes import Note
from engineering.knowledge.store import PackStore
from engineering.knowledge.test.fixtures import note_line
from engineering.runtime import handler
from engineering.runtime.runs import run_pk
from engineering.runtime.test.conftest import COMMIT, TABLE, WORKSPACE_BUCKET
from engineering.runtime.test.test_engineering_runtime_handler import (
    COORDINATOR_AGENT,
    OTHER_RUN,
    _Context,
    _handing_on,
    _runs,
)
from engineering.runtime.test.test_engineering_supervisor_ends import _coordinator_finished_through_the_handler
from engineering.workspace.store import WorkspaceStore
from engineering.workspace.test.agent_keys import agent_shard_key
from shared.workflow_schema import encode_definition

CONN = 'conn-1'
PACKAGE = 'core'
MAPPER = 'mapper-2'
NOTE = Note('convention', PACKAGE, 'Handlers live under core/handlers.', (f'{PACKAGE}/handlers/main.py:3',), 'routes')
DRAFT = ('voc-engineering-runtime', {'action': 'draft_pack', 'run_id': OTHER_RUN})


def _done_task(task_id: str, step: str, *, shard: str = '', agent: str = '', keys: tuple[str, ...] = ()) -> None:
    """One task of ``step`` posted by the coordinator and ended done (a mapper's with its launched agent and its
    recorded notes keys, as the board keeps them)."""
    board = BoardStore(boto3.client('dynamodb', region_name='us-east-1'), TABLE, new_id=lambda: task_id)
    board.post(WORKSPACE, OTHER_RUN, role=step, title=step, spec={'task': task_id}, parent_task='', priority=0,
               actor=COORDINATOR_AGENT, step=step, shard=shard)
    names: dict[str, str] = {'#state': 'state'}
    values: dict[str, Any] = {':state': 'done'}
    expression = 'SET #state = :state'
    if agent:
        names['#agent'] = 'launched_agent'
        values[':agent'] = agent
        expression += ', #agent = :agent'
    if keys:
        names['#keys'] = 'result_keys'
        values[':keys'] = set(keys)
        expression += ', #keys = :keys'
    boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE).update_item(
        Key={'pk': run_pk(OTHER_RUN), 'sk': f'TASK#{task_id}'}, UpdateExpression=expression,
        ExpressionAttributeNames=names, ExpressionAttributeValues=values)


def _at_its_approval_step(monkeypatch: pytest.MonkeyPatch) -> None:
    """A started run whose coordinator finished (the end tests' own setup; its flow not finished, as the conductor
    says of a flow at an end step at a person), on the Understand template, whose map fanned out ``core``, whose mapper
    recorded its notes and whose understander is done: the next tick finds its flow at ``approval``."""
    _coordinator_finished_through_the_handler(False, monkeypatch)
    table = boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)
    pk = run_pk(OTHER_RUN)
    table.put_item(Item=flow_item(pk, workflow_id='wf_understand', revision=1, at='2026-11-29T10:00:00Z',
                                  definition=encode_definition(TEMPLATES['understand-repository'])))
    table.put_item(Item={'pk': pk, 'sk': 'STEP#map#fan_out', 'kind': 'step_record', 'step': 'map',
                         'record': 'fan_out', 'shards': [PACKAGE], 'by': COORDINATOR_AGENT, 'at': 'now'})
    key = agent_shard_key(WORKSPACE, OTHER_RUN, MAPPER, COMMIT, PACKAGE, 1, 's1.jsonl')
    boto3.client('s3', region_name='us-east-1').put_object(
        Bucket=WORKSPACE_BUCKET, Key=key, Body=f'{note_line(NOTE)}\n'.encode())
    _done_task('task-map', 'mapper', shard=PACKAGE, agent=MAPPER, keys=(key,))
    _done_task('task-und', 'understander')


def _kpackrun() -> dict[str, Any] | None:
    return boto3.client('dynamodb', region_name='us-east-1').get_item(
        TableName=TABLE, Key={'pk': {'S': f'WS#{WORKSPACE}#REPO#{CONN}'}, 'sk': {'S': f'KPACKRUN#{OTHER_RUN}'}}).get('Item')


def _drafted() -> list[tuple[int, str]]:
    store = PackStore(boto3.client('dynamodb', region_name='us-east-1'), TABLE,
                      WorkspaceStore(boto3.client('s3', region_name='us-east-1'), WORKSPACE_BUCKET))
    return [(version.version, version.status) for version in store.versions(WORKSPACE, CONN, PACKAGE)]


def test_the_runtimes_tick_takes_a_run_to_its_approval_step_and_its_draft_is_made(
        wired: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    assert wired is not None
    _at_its_approval_step(monkeypatch)
    calls = _handing_on(monkeypatch)
    handler.lambda_handler({'action': 'tick'}, _Context())
    run = _runs().get(OTHER_RUN)
    assert run is not None
    assert (run.status, run.waiting_at) == ('needs_human', 'flow:approval')
    assert calls.count(DRAFT) == 1   # (handed on, as an invocation of its own: nothing drafted in the tick)
    assert (_kpackrun(), _drafted()) == (None, [])
    answer = handler.lambda_handler(DRAFT[1], _Context())   # (the invocation the tick handed on)
    assert answer == {'run_id': OTHER_RUN, 'outcome': 'drafted'}
    assert _drafted() == [(1, 'draft')]
    assert _kpackrun() is not None
    # The next tick finds the run waiting there already: nothing handed on again; the draft handed on twice drafts once.
    handler.lambda_handler({'action': 'tick'}, _Context())
    assert calls.count(DRAFT) == 1
    assert handler.lambda_handler(DRAFT[1], _Context())['outcome'] == 'kept'
    assert _drafted() == [(1, 'draft')]
