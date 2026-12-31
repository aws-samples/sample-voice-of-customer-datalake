"""A board row's delete takes its raw copies with it, and an edit's late copy of an erased row is taken too (8.00.00,
G82; shared/feature_requests_raw_gone.py, the routes in shared/feature_requests_routes.py).

On the old code a delete left the row's raw copies for good (and an erasure by email, which finds a folder through its
row, never reached them), and an edit archived after an erasure changed the row kept the erased address. Now the route
puts a sweep row in the scope's erasure job partition before the delete and invokes voc-retention after it; an edit
whose row reads erased (or gone) after its archive does the same for that folder.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from engagement_fixtures import ADMIN, BOARD, BOARD_2, call, ok, raw_boards_world

from shared import feature_requests_raw_gone as gone
from shared import feature_requests_routes
from shared.feature_requests_store import request_key


@pytest.fixture
def world() -> Iterator[Any]:
    with raw_boards_world() as (found, _s3):
        yield found


def _file(ctx: Any) -> dict[str, Any]:
    body = {'title': 'SSO with SAML', 'description': 'Needed', 'customer': 'Acme', 'impact': 'at_risk',
            'amount_usd': 1000, 'name': 'Sam'}
    return ok(ctx, 'POST', '/feature-requests', 201, claims=BOARD, body=body)


def _sweeps(world: Any) -> list[dict[str, Any]]:
    return world.aggregates.query(KeyConditionExpression=Key('pk').eq('JOB#erasure')
                                  & Key('sk').begins_with(gone.SWEEP_PREFIX))['Items']


def _stems(row: dict[str, Any]) -> set[str]:
    return {str(entry['folder']).rstrip('/').rsplit('/', 1)[-1] for entry in row['entries']}


def test_a_plus_ones_delete_queues_its_folder_and_invokes_the_sweep(world, lambda_context):
    request_id = _file(lambda_context)['request']['request_id']
    support = ok(lambda_context, 'POST', f'/feature-requests/{request_id}/supports', 201, claims=BOARD_2,
                 body={'customer': 'Example Air', 'impact': 'committed', 'amount_usd': 5, 'name': 'Kim'})['support']

    ok(lambda_context, 'DELETE', f"/feature-requests/{request_id}/supports/{support['support_id']}", claims=BOARD_2)

    [row] = _sweeps(world)
    [event] = [each.args[1] for each in world.sweep_invoke.call_args_list]
    assert (row['kind'], row['status'], _stems(row)) == (gone.KIND_DELETED, gone.STATUS_PENDING,
                                                          {support['support_id']})
    assert event == {'mode': gone.MODE, 'sweep': row['sk']}


def test_a_requests_delete_queues_its_own_folder_and_each_plus_ones(world, lambda_context):
    created = _file(lambda_context)
    request_id = created['request']['request_id']

    ok(lambda_context, 'DELETE', f'/feature-requests/{request_id}', claims=ADMIN)

    rows = _sweeps(world)
    assert set().union(*(_stems(row) for row in rows)) == {request_id, created['supports'][0]['support_id']}
    assert len(world.sweep_invoke.call_args_list) == len(rows)
    assert world.requests.get_item(Key=request_key(request_id)).get('Item') is None


def test_every_plus_one_the_delete_removes_is_queued_past_the_supports_read_cap(world, lambda_context):
    """8.00.00 review (engagement-forms-02): the sweep row was built from a read capped at MAX_SUPPORTS taken before
    the delete's mark, so a +1 past the cap (or given meanwhile) lost its row and kept its raw copy for good (D5). The
    sweep rows now come from the rows the delete itself reads after its mark."""
    from shared import feature_requests_store

    created = _file(lambda_context)
    request_id = created['request']['request_id']
    second = ok(lambda_context, 'POST', f'/feature-requests/{request_id}/supports', 201, claims=BOARD_2,
                body={'customer': 'Example Air', 'impact': 'committed', 'amount_usd': 5, 'name': 'Kim'})['support']

    with patch.object(feature_requests_store, 'MAX_SUPPORTS', 1):
        ok(lambda_context, 'DELETE', f'/feature-requests/{request_id}', claims=ADMIN)

    swept = set().union(*(_stems(row) for row in _sweeps(world)))
    assert swept == {request_id, created['supports'][0]['support_id'], second['support_id']}


def test_no_sweep_row_no_delete(world, lambda_context):
    """The sweep row is written before the delete: a put that fails deletes nothing (the request fails)."""
    request_id = _file(lambda_context)['request']['request_id']
    throttled = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'PutItem')
    with patch.object(world.aggregates, 'put_item', side_effect=throttled), pytest.raises(ClientError):
        call(lambda_context, 'DELETE', f'/feature-requests/{request_id}', claims=ADMIN)
    assert world.requests.get_item(Key=request_key(request_id)).get('Item') is not None


def test_an_edit_archived_after_an_erasure_changed_the_row_sweeps_its_folder(world, lambda_context):
    request_id = _file(lambda_context)['request']['request_id']
    archive = feature_requests_routes.archive_request

    def erased_meanwhile(request: dict[str, Any], scope: Any) -> str | None:
        uri = archive(request, scope)
        # the erasure's de-identify lands between the route's write and its read after the archive
        world.requests.update_item(Key=request_key(request_id), UpdateExpression='SET erased_at = :at REMOVE '
                                   'reporter_email', ExpressionAttributeValues={':at': '2999-01-01T00:00:00+00:00'})
        return uri

    with patch.object(feature_requests_routes, 'archive_request', erased_meanwhile):
        ok(lambda_context, 'PUT', f'/feature-requests/{request_id}', claims=BOARD, body={'title': 'SAML SSO'})

    [row] = _sweeps(world)
    assert (row['kind'], _stems(row), bool(row.get('cutoff'))) == (gone.KIND_LATE, {request_id}, True)


def test_an_edit_of_a_row_no_erasure_touched_queues_nothing(world, lambda_context):
    request_id = _file(lambda_context)['request']['request_id']
    ok(lambda_context, 'PUT', f'/feature-requests/{request_id}', claims=BOARD, body={'title': 'SAML SSO'})
    assert (_sweeps(world), world.sweep_invoke.call_count) == ([], 0)


def test_a_sweep_row_holds_only_the_attributes_the_engagement_role_may_put():
    """(8.00.00, review cdk-02) The role's one write in the erasure job partitions is a PutItem held by
    ``dynamodb:Attributes`` to ``SWEEP_ROW_ATTRIBUTES`` (lib/stacks/api-participants-lambda.ts, LOCKSTEP): a sweep row
    with every optional field fits it, and an erasure job row (its field, hash and basis) would not."""
    from shared.ws_repo import WorkspaceScope

    row = gone.sweep_row(WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'), gone.KIND_LATE,
                         [{'folder': 'ws/x/raw/feature_requests/2026/12/09/fr_1/', 'pk': 'FR#1', 'sk': 'META'}],
                         cutoff='2026-12-09T10:00:00+00:00')
    assert set(row) == set(gone.SWEEP_ROW_ATTRIBUTES)
    assert not {'field', 'value_hash', 'legal_basis'} & set(gone.SWEEP_ROW_ATTRIBUTES)
