"""workspaces_handler.py: GET /platform/workspaces/{ws}/delete (8.01.00, G110), a platform admin's read of a workspace's
delete job once the workspace answers its one 404 to everyone else (moto-backed; shared/workspace_deletes.py
``read_delete``; docs/multi-workspace.md, "Export and delete")."""
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError
from test_workspaces_members_routes import ADA, NOR, WS
from workspace_delete_world import DeleteWorld, call, delete_world, job_row, request_delete

from shared import platform_admin_gate
from shared.test.cognito_doubles import live_cognito

READ = f'/platform/workspaces/{WS}/delete'
NO_DELETE = (404, {'success': False, 'error': 'No delete of this workspace'})


@pytest.fixture
def world() -> Iterator[DeleteWorld]:
    with delete_world() as built:
        yield built


def test_a_platform_admin_reads_the_delete_waiting_in_its_fence(world, lambda_context):
    request_delete(world, lambda_context)
    status, body = call(world, lambda_context, READ)
    assert status == 200
    job = job_row(world)
    assert body['delete'] == {
        'job_id': WS, 'workspace_id': WS, 'status': 'waiting', 'phase': 'fence', 'requested_at': job['requested_at'],
        'deleting_at': job['deleting_at'], 'fence_at': job['fence_at'], 'progress_at': job['progress_at'],
        'counts': {}}


def test_the_read_never_shows_the_requester_the_checkpoint_or_the_request_token(world, lambda_context):
    request_delete(world, lambda_context)
    world.workspaces.put_item(Item={**job_row(world), 'status': 'running', 'phase': 'objects', 'generation': 4,
                                    'progress_at': datetime.now(UTC).isoformat(), 'counts': {'feedback': 12},
                                    'checkpoint': {'phase': 'objects', 'cursor': {'k': 'ws/x'}}})
    delete = call(world, lambda_context, READ)[1]['delete']
    assert (delete['status'], delete['phase'], delete['counts']) == ('running', 'objects', {'feedback': 12})
    for private in ('requested_by_sub', 'checkpoint', 'request_token', 'legal_basis', 'generation', 'listing_sk'):
        assert private not in delete


def test_a_delete_that_stopped_moving_reads_failed_with_what_to_do(world, lambda_context):
    request_delete(world, lambda_context)
    two_hours_ago = (datetime.now(UTC) - timedelta(hours=2)).isoformat()
    world.workspaces.put_item(Item={**job_row(world), 'status': 'running', 'phase': 'memory', 'generation': 2,
                                    'progress_at': two_hours_ago})
    delete = call(world, lambda_context, READ)[1]['delete']
    assert (delete['status'], delete['error']) == (
        'failed', 'The delete stopped before it finished. A platform admin can resume it.')
    assert job_row(world)['status'] == 'running'   # the view says so; the row is not changed by a read


def test_reading_writes_nothing(world, lambda_context):
    request_delete(world, lambda_context)
    before = world.workspaces.scan()['Items'], world.aggregates.scan()['Items']
    assert call(world, lambda_context, READ)[0] == 200
    assert (world.workspaces.scan()['Items'], world.aggregates.scan()['Items']) == before


@pytest.mark.parametrize('ws', ['ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', 'not-a-workspace'])
def test_a_workspace_with_no_delete_is_the_one_404(world, lambda_context, ws):
    assert call(world, lambda_context, READ.replace(WS, ws)) == NO_DELETE


@pytest.mark.parametrize('claims', [ADA, NOR], ids=['member-admin', 'deployment-admin'])
def test_the_read_is_for_platform_admins_only(world, lambda_context, claims):
    request_delete(world, lambda_context)
    assert call(world, lambda_context, READ, claims=claims)[0] == 403


@pytest.mark.parametrize('cognito', [live_cognito(('admins',)), live_cognito(enabled=False)],
                         ids=['revoked', 'disabled'])
def test_a_platform_admin_revoked_or_disabled_since_the_token_is_refused(world, lambda_context, cognito):
    request_delete(world, lambda_context)
    with patch.object(platform_admin_gate, 'get_cognito_idp_client', return_value=cognito):
        assert call(world, lambda_context, READ)[0] == 403


def test_the_read_works_with_the_flag_off(world, lambda_context):
    """As the cancel: a delete left waiting when the flag was turned off can still be seen."""
    request_delete(world, lambda_context)
    with patch.dict('os.environ', {'WORKSPACE_HARD_DELETE': 'false'}):
        assert call(world, lambda_context, READ)[1]['delete']['status'] == 'waiting'


def test_a_failed_read_is_a_fixed_500_never_the_aws_text(world, lambda_context):
    fault = ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'arn:aws:dynamodb:table/x'}}, 'GetItem')
    with patch.object(world.workspaces, 'get_item', side_effect=fault):
        assert call(world, lambda_context, READ) == (500, {'success': False, 'error': 'Failed to read the delete'})
