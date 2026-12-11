"""``shared/workspace_deletes.py`` (7.497.00, the delete belt, for M3-2's refusal; voc-mp-d agreed): a workspace
delete moves the listing row only from ``active``, as it moves ``META``, and its cancel puts the listing row back to
``active`` only from ``deleting``. A marked default (7.476.00: ``META`` ``active``, the listing row ``migrating`` until
M3-5 opens writes) is never started into a delete, and no cancel turns its listing row ``active`` before step 7, which
would let the scheduled workers take it early."""
from __future__ import annotations

from unittest.mock import patch

from test_workspaces_delete_routes import (  # noqa: F401  (world: a fixture, taken by name)
    CANCEL,
    _call,
    _job,
    _listing,
    _lock,
    _meta,
    world,
)
from test_workspaces_members_routes import PAT, WS

from shared import workspace_deletes
from shared.workspace_deletes import (
    CHANGED_MEANWHILE,
    LISTING_NOT_ACTIVE,
    LISTING_OUT_OF_STEP,
    TOO_LATE_TO_CANCEL,
)


def _set_listing(tables, status: str) -> None:
    tables.workspaces.update_item(Key={'pk': 'WORKSPACES', 'sk': f'acme outfitters#{WS}'},
                                  UpdateExpression='SET #s = :s', ExpressionAttributeNames={'#s': 'status'},
                                  ExpressionAttributeValues={':s': status})


def _start_changed_before_commit(tables, lambda_context, change) -> tuple[int, str]:
    """A delete start whose transaction runs right after ``change()`` (another writer's commit landing first): its
    status and error."""
    real = tables.workspaces.meta.client.transact_write_items

    def first(**request):
        change()
        return real(**request)

    with patch.object(tables.workspaces.meta.client, 'transact_write_items', first):
        status, body = _call(tables, lambda_context)
    return status, body['error']


def test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing(
        world, lambda_context):  # noqa: F811 (the imported fixture)
    _set_listing(world, 'migrating')   # a marked default: META active, the listing row migrating until step 7
    status, body = _call(world, lambda_context)
    assert (status, body['error']) == (409, LISTING_NOT_ACTIVE)   # named: no "reload and try again"
    assert (_meta(world)['status'], _listing(world)['status'], _job(world)) == ('active', 'migrating', {})
    assert 'released_at' in _lock(world, 'export')
    assert 'released_at' in _lock(world, 'erasure')


def test_a_listing_row_moved_meanwhile_is_a_change_meanwhile_not_a_migration(
        world, lambda_context):  # noqa: F811 (the imported fixture)
    """A rename moves the listing row to a new sort key after the request read the name: the transaction's listing
    entry finds no row, META still active. That is a change meanwhile (a reload settles it), never
    LISTING_NOT_ACTIVE."""
    renamed = _start_changed_before_commit(world, lambda_context, lambda: world.workspaces.delete_item(
        Key={'pk': 'WORKSPACES', 'sk': f'acme outfitters#{WS}'}))
    assert renamed == (409, CHANGED_MEANWHILE)
    assert (_meta(world)['status'], _job(world)) == ('active', {})
    assert 'released_at' in _lock(world, 'export')
    assert 'released_at' in _lock(world, 'erasure')


def test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting(
        world, lambda_context):  # noqa: F811 (the imported fixture)
    assert _call(world, lambda_context)[0] == 202   # a delete in its fence: META and the listing row deleting
    _set_listing(world, 'migrating')   # the listing row moved meanwhile (by hand, or a slip of another writer)
    with patch.object(workspace_deletes.logger, 'warning') as warned:
        status, body = _call(world, lambda_context, path=CANCEL, claims=PAT, ws=None)
    # Nothing written (the cancel's one transaction is refused), named: not "too late to cancel".
    assert (status, body.get('error')) == (409, LISTING_OUT_OF_STEP)
    # said where an operator looks: the delete still runs (D5)
    assert warned.call_args.kwargs['extra'] == {'workspace_id': WS, 'fence_at': str(_job(world)['fence_at'])}
    assert (_meta(world)['status'], _listing(world)['status']) == ('deleting', 'migrating')
    assert _job(world)['status'] != 'cancelled'
    assert (_lock(world, 'export')['job_id'], _lock(world, 'erasure')['job_id']) == (f'delete-{WS}', f'delete-{WS}')
    assert 'released_at' not in _lock(world, 'export')   # the locks stay with the delete


def test_a_listing_row_in_another_status_than_migrating_is_a_change_meanwhile(
        world, lambda_context):  # noqa: F811 (the imported fixture)
    """Only a `migrating` listing row is the deployment's move: one that reads any other status (here `deleting`, as a
    concurrent delete would leave it) is a change meanwhile, never LISTING_NOT_ACTIVE."""
    _set_listing(world, 'deleting')
    status, body = _call(world, lambda_context)
    assert (status, body.get('error')) == (409, CHANGED_MEANWHILE)
    assert (_meta(world)['status'], _job(world)) == ('active', {})


def test_a_start_meta_and_the_listing_row_both_refused_is_a_change_meanwhile(
        world, lambda_context):  # noqa: F811 (the imported fixture)
    """META changed meanwhile too: the listing row's refusal is not the only one, so it is never named alone."""
    _set_listing(world, 'migrating')
    paused = _start_changed_before_commit(world, lambda_context, lambda: world.workspaces.update_item(
        Key={'pk': f'WS#{WS}', 'sk': 'META'}, UpdateExpression='SET #s = :p', ExpressionAttributeNames={'#s': 'status'},
        ExpressionAttributeValues={':p': 'paused'}))
    assert paused == (409, CHANGED_MEANWHILE)
    assert _job(world) == {}


def test_a_cancel_of_a_delete_that_began_is_too_late_whatever_its_listing_row_reads(
        world, lambda_context):  # noqa: F811 (the imported fixture)
    """The job row refuses too (the job began): too late to cancel, never the listing row's message."""
    assert _call(world, lambda_context)[0] == 202
    world.workspaces.put_item(Item={**_job(world), 'status': 'running', 'phase': 'feedback'})
    _set_listing(world, 'migrating')
    status, body = _call(world, lambda_context, path=CANCEL, claims=PAT, ws=None)
    assert (status, body['error']) == (409, TOO_LATE_TO_CANCEL)
    assert (_meta(world)['status'], _listing(world)['status']) == ('deleting', 'migrating')


def test_an_ordinary_delete_and_its_cancel_still_move_both_rows(
        world, lambda_context):  # noqa: F811 (the imported fixture)
    assert _call(world, lambda_context)[0] == 202
    assert (_meta(world)['status'], _listing(world)['status']) == ('deleting', 'deleting')
    assert _call(world, lambda_context, path=CANCEL, claims=PAT, ws=None)[0] == 200
    assert (_meta(world)['status'], _listing(world)['status']) == ('active', 'active')
