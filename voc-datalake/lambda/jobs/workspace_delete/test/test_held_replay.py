"""voc-workspace-delete's replay of a cancelled delete's held messages (8.00.00, G107; held_replay.py): each held body
sent back to the processing queue as SQS first gave it, oldest first, its row then deleted; only while the delete
reads cancelled and the workspace active; recorded on the job row and in the platform's audit (moto)."""
from __future__ import annotations

import gzip
import json
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from moto import mock_aws

from jobs.workspace_delete import handler, held_replay
from shared import held_messages
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace_deletes import job_key
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
EVENT = {'workspace_id': WS, 'replay_held': True}
NOW = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)


@dataclass
class World:
    workspaces: Any
    sqs: Any
    queue_url: str
    invoke: MagicMock


@pytest.fixture
def world(monkeypatch) -> Iterator[World]:
    with mock_aws():
        workspaces = create_pk_sk_table('test-workspaces')
        sqs = boto3.client('sqs', region_name='us-east-1')
        queue_url = sqs.create_queue(QueueName='voc-processing')['QueueUrl']
        workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'status': 'active', 'slug': 'acme'})
        workspaces.put_item(Item={**job_key(WS), 'status': 'waiting', 'phase': 'fence', 'workspace_id': WS})
        monkeypatch.setenv('WORKSPACE_HARD_DELETE', 'true')
        monkeypatch.setenv('PROCESSING_QUEUE_URL', queue_url)
        invoke = MagicMock()
        with patch.object(held_replay, 'get_workspaces_table', return_value=workspaces), \
                patch.object(held_replay, 'get_sqs_client', return_value=sqs), \
                patch.object(held_replay, 'invoke_lambda_async', invoke):
            yield World(workspaces, sqs, queue_url, invoke)


def _hold(world: World, n: int) -> None:
    message = held_messages.held_message(f'msg-{n}', str(1_766_826_000_000 + n), json.dumps({'n': n}))
    assert message is not None
    assert held_messages.hold_message(world.workspaces, WorkspaceScope(WS), message, job_key(WS), NOW) == 'held'


def _cancel(world: World, held_replay_row: dict | None = None) -> None:
    item = world.workspaces.get_item(Key=job_key(WS))['Item']
    world.workspaces.put_item(Item={**item, 'status': 'cancelled',
                                    **({'held_replay': held_replay_row} if held_replay_row else {})})


def _context(remaining_ms: int = 10 * 60 * 1000) -> MagicMock:
    context = MagicMock(function_name='voc-workspace-delete')
    context.get_remaining_time_in_millis.return_value = remaining_ms
    return context


def _queued(world: World) -> list[dict]:
    got = world.sqs.receive_message(QueueUrl=world.queue_url, MaxNumberOfMessages=10).get('Messages', [])
    return [json.loads(message['Body']) for message in got]


def _held(world: World) -> list[dict]:
    return world.workspaces.query(KeyConditionExpression='pk = :pk AND begins_with(sk, :h)',
                                  ExpressionAttributeValues={':pk': f'WS#{WS}', ':h': 'HELD#'})['Items']


def _job(world: World) -> dict:
    return world.workspaces.get_item(Key=job_key(WS))['Item']


def test_a_cancelled_deletes_held_messages_go_back_to_the_queue_and_their_rows_go(world):
    for n in (2, 1, 3):
        _hold(world, n)
    _cancel(world, {'status': 'pending', 'at': NOW.isoformat()})
    assert handler.handle_event(dict(EVENT), _context()) == {'status': 'replayed', 'replayed': 3, 'unreadable': 0}
    assert sorted(body['n'] for body in _queued(world)) == [1, 2, 3]
    assert _held(world) == []
    assert (_job(world)['held_replay']['status'], _job(world)['held_replay']['replayed']) == ('completed', 3)
    (audit,) = world.workspaces.query(KeyConditionExpression='pk = :pk',
                                      ExpressionAttributeValues={':pk': 'AUDIT#workspace-deletes'})['Items']
    assert (audit['kind'], audit['workspace_id'], audit['replayed']) == ('held_replayed', WS, 3)
    # counts, never a body (a held message's body is {"n": …}; the row's own words, ``unreadable`` among them, may
    # hold the letter)
    assert '"n"' not in json.dumps(audit, default=str)


def test_the_delete_job_never_claims_a_generation_for_a_replay(world):
    _cancel(world)
    with patch.object(handler.workspace_deletes, 'claim_generation') as claim:
        handler.handle_event(dict(EVENT), _context())
    claim.assert_not_called()


@pytest.mark.parametrize(('status', 'meta'), [('waiting', 'deleting'), ('running', 'deleting'), ('cancelled', 'deleting')])
def test_nothing_is_sent_unless_the_delete_reads_cancelled_and_the_workspace_active(world, status, meta):
    _hold(world, 1)
    item = _job(world)
    world.workspaces.put_item(Item={**item, 'status': status})
    world.workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'status': meta, 'slug': 'acme'})
    assert handler.handle_event(dict(EVENT), _context()) == {'status': 'not_cancelled'}
    assert (_queued(world), len(_held(world))) == ([], 1)


def test_before_its_time_runs_out_it_hands_the_rest_over(world):
    _hold(world, 1)
    _cancel(world)
    assert handler.handle_event(dict(EVENT), _context(remaining_ms=1000))['status'] == 'continued'
    world.invoke.assert_called_once_with('voc-workspace-delete', {**EVENT, 'replayed': 0, 'unreadable': 0})
    assert (_job(world)['held_replay']['status'], len(_held(world))) == ('running', 1)


def test_a_failed_send_keeps_the_rows_and_says_how_to_resume(world):
    _hold(world, 1)
    _cancel(world)
    fault = boto3.client('sqs', region_name='us-east-1').exceptions.QueueDoesNotExist(
        {'Error': {'Code': 'AWS.SimpleQueueService.NonExistentQueue', 'Message': 'arn:aws:sqs:x'}}, 'SendMessage')
    with patch.object(world.sqs, 'send_message', side_effect=fault):
        assert handler.handle_event(dict(EVENT), _context())['status'] == 'failed'
    replay = _job(world)['held_replay']
    assert replay['status'] == 'failed'
    assert 'arn:' not in replay['error']
    assert 'cancel the delete again' in replay['error']
    assert len(_held(world)) == 1


def test_without_a_queue_it_keeps_the_rows_and_says_so(world, monkeypatch):
    _hold(world, 1)
    _cancel(world)
    monkeypatch.delenv('PROCESSING_QUEUE_URL')
    assert handler.handle_event(dict(EVENT), _context()) == {'status': 'not_configured'}
    assert (_job(world)['held_replay']['status'], len(_held(world))) == ('not_started', 1)


def test_a_body_is_sent_exactly_as_it_was_held(world):
    _hold(world, 7)
    (row,) = _held(world)
    _cancel(world)
    handler.handle_event(dict(EVENT), _context())
    (body,) = world.sqs.receive_message(QueueUrl=world.queue_url)['Messages']
    assert body['Body'] == gzip.decompress(row['held_body'].value).decode('utf-8')
