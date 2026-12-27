"""workspaces_handler.py: a cancelled delete's held messages (8.01.00, G107): the cancel marks the job row's
``held_replay`` pending in its own transaction and asks the delete job to replay them; a repeat asks again until the
replay completes; a replay that cannot start is said on the row, never failing the cancel (moto-backed;
shared/workspace_deletes.py ``start_replay``, the job: lambda/jobs/workspace_delete/held_replay.py)."""
from collections.abc import Iterator

import pytest
from botocore.exceptions import ClientError
from test_workspaces_members_routes import WS
from workspace_delete_world import FUNCTION, DeleteWorld, call, delete_world, job_row, request_delete

from shared import workspace_deletes

CANCEL = f'/platform/workspaces/{WS}/delete/cancel'
REPLAY = {'workspace_id': WS, 'replay_held': True}
FAULT = ClientError({'Error': {'Code': 'ServiceException', 'Message': 'arn:aws:lambda:us-east-1:1:function:x'}},
                    'Invoke')


@pytest.fixture
def world() -> Iterator[DeleteWorld]:
    with delete_world() as built:
        yield built


def _cancel(world: DeleteWorld, lambda_context) -> dict:
    status, body = call(world, lambda_context, CANCEL, method='POST')
    assert (status, body['delete']['status']) == (200, 'cancelled')
    return body['delete']


def test_the_cancel_marks_the_replay_pending_and_asks_the_job_for_it(world, lambda_context):
    request_delete(world, lambda_context)
    world.invoke.reset_mock()
    delete = _cancel(world, lambda_context)
    world.invoke.assert_called_once_with(FUNCTION, REPLAY)
    assert job_row(world)['held_replay']['status'] == 'pending'
    assert delete['held_replay']['status'] == 'pending'   # the read and the cancel's answer show it


def test_a_repeat_asks_again_while_the_replay_has_not_completed(world, lambda_context):
    request_delete(world, lambda_context)
    _cancel(world, lambda_context)
    for status in ('running', 'failed', 'not_started'):
        world.workspaces.put_item(Item={**job_row(world), 'held_replay': {'status': status, 'at': 'x'}})
        world.invoke.reset_mock()
        _cancel(world, lambda_context)
        world.invoke.assert_called_once_with(FUNCTION, REPLAY)
        assert job_row(world)['held_replay']['status'] == 'pending'


def test_a_repeat_after_the_replay_completed_asks_nothing(world, lambda_context):
    request_delete(world, lambda_context)
    _cancel(world, lambda_context)
    world.workspaces.put_item(Item={**job_row(world), 'held_replay': {'status': 'completed', 'replayed': 4}})
    world.invoke.reset_mock()
    _cancel(world, lambda_context)
    world.invoke.assert_not_called()


def test_a_repeat_of_a_cancel_from_before_holds_asks_nothing(world, lambda_context):
    """A row cancelled before 8.01.00 names no replay: nothing was ever held for it."""
    request_delete(world, lambda_context)
    _cancel(world, lambda_context)
    row = job_row(world)
    del row['held_replay']
    world.workspaces.put_item(Item=row)
    world.invoke.reset_mock()
    _cancel(world, lambda_context)
    world.invoke.assert_not_called()


def test_a_replay_that_cannot_start_is_said_on_the_row_and_the_cancel_still_succeeds(world, lambda_context):
    request_delete(world, lambda_context)
    world.invoke.side_effect = FAULT
    _cancel(world, lambda_context)
    replay = job_row(world)['held_replay']
    assert (replay['status'], replay['error']) == ('not_started', workspace_deletes.REPLAY_INVOKE_FAILED)
    assert 'arn:' not in replay['error']


def test_without_the_delete_job_the_row_says_the_held_messages_are_kept(lambda_context):
    """The flag turned off after the request: the API is told no job (DELETE_FUNCTION empty), the cancel works. The
    delete left in its fence is written by hand (with no job the request itself is refused)."""
    with delete_world(function='') as world:
        world.workspaces.put_item(Item={'pk': 'WSDELETE', 'sk': WS, 'workspace_id': WS, 'status': 'waiting',
                                        'phase': 'fence', 'listing_sk': f'acme outfitters#{WS}', 'slug': 'acme',
                                        'name': 'Acme Outfitters', 'requested_at': '2026-12-27T09:00:00+00:00'})
        world.workspaces.update_item(Key={'pk': f'WS#{WS}', 'sk': 'META'}, UpdateExpression='SET #s = :d',
                                     ExpressionAttributeNames={'#s': 'status'},
                                     ExpressionAttributeValues={':d': 'deleting'})
        world.workspaces.update_item(Key={'pk': 'WORKSPACES', 'sk': f'acme outfitters#{WS}'},
                                     UpdateExpression='SET #s = :d', ExpressionAttributeNames={'#s': 'status'},
                                     ExpressionAttributeValues={':d': 'deleting'})
        _cancel(world, lambda_context)
        replay = job_row(world)['held_replay']
        world.invoke.assert_not_called()
    assert (replay['status'], replay['error']) == ('not_started', workspace_deletes.REPLAY_UNAVAILABLE)
