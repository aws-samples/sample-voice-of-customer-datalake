"""An erasure by email reaches a workspace's feedback boards (7.491.00's B4a; jobs/retention/boards.py, boards_rekey.py).

A workspace's request and +1 are the same rows under ``WS#{ws}#FR#{id}`` (shared/feature_requests_store.py). The
deployment's erasure by email finds them with its Scan, as it finds the deployment's, and changes each in its own
place: the request's reporter REMOVEd under its own key, the +1 re-keyed inside the workspace's partition (never into
the deployment's) and the workspace's request recounted. A workspace's rows' raw copies are under its own
ws/{ws}/raw/ (7.494.00), which their sweep deletes. Another person's rows, the deployment's and another workspace's, stay as they are.
"""
from __future__ import annotations

import json
from typing import Any

from boto3.dynamodb.conditions import Key

from jobs.retention import handler
from jobs.retention.test.conftest import BUCKET, erasure_job
from jobs.retention.test.test_export_erasure import DONE, RUNNING, _seed_exports, _statuses
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, WS_TWO, _versions
from shared.archive_keys import archive_key_stem
from shared.feature_boards_store import board_key
from shared.feature_requests_store import request_key, support_id_for, support_key
from shared.retention import BOARD_COUNTER
from shared.ws_repo import WorkspaceScope

ADDRESS = 'rhea@example.com'
OTHER = 'kai@example.com'
REQUEST = 'fr_0000000000000ab1'
CREATED = '2026-03-04T10:00:00+00:00'


def _seed(table: Any, workspace: WorkspaceScope | None, reporter: str, supporter: str) -> str:
    """One request filed by ``reporter`` with a +1 by ``supporter``, in ``workspace`` (the deployment's when None); the
    +1's id (derived from the supporter's address, as the store's)."""
    table.put_item(Item={
        **request_key(REQUEST, workspace=workspace), 'request_id': REQUEST, 'board_id': 'brd_sales', 'version': 0,
        'title': 'Split invoices', 'status': 'new', 'created_at': CREATED, 'reporter_email': reporter,
        'reporter_name': 'Reporter', 'totals': {'supporters': 1}, 'fields': {}})
    support_id = support_id_for(REQUEST, supporter)
    table.put_item(Item={
        **support_key(REQUEST, support_id, workspace=workspace), 'support_id': support_id, 'request_id': REQUEST,
        'email': supporter, 'name': 'Supporter', 'is_reporter': False, 'created_at': CREATED,
        'updated_at': CREATED})
    return support_id


def _supports(table: Any, workspace: WorkspaceScope | None, request_id: str = REQUEST) -> list[dict[str, Any]]:
    """The request's +1 rows in ``workspace`` (the deployment's when None)."""
    pk = request_key(request_id, workspace=workspace)['pk']
    return table.query(KeyConditionExpression=Key('pk').eq(pk) & Key('sk').begins_with('SUP#'))['Items']


def _erase(aws: dict[str, Any], context: Any) -> dict[str, Any]:
    return handler.handle_event(erasure_job(aws, JOB_ID, 'email', ADDRESS, legal_basis=BASIS,
                                            started_by_sub='sub-admin'), context)


def test_the_deployments_erasure_reaches_a_workspaces_request_and_support_in_their_own_place(aws, worker_context):
    table = aws['feature_requests']
    here = WorkspaceScope(WS)
    old_id = _seed(table, here, reporter=ADDRESS, supporter=ADDRESS)

    result = _erase(aws, worker_context)

    meta = table.get_item(Key=request_key(REQUEST, workspace=here))['Item']
    assert ('reporter_email' in meta, 'reporter_name' in meta, meta['title']) == (False, False, 'Split invoices')
    supports = _supports(table, here)
    # Re-keyed inside the workspace's partition: a new random id, no address, no name; the old id is gone.
    assert [row['support_id'] != old_id for row in supports] == [True]
    assert (supports[0].get('email'), supports[0].get('name')) == (None, None)
    assert table.get_item(Key=support_key(REQUEST, old_id, workspace=here)).get('Item') is None
    # Nothing was written into the deployment's partition of that id.
    assert _supports(table, None) == []
    assert table.get_item(Key=request_key(REQUEST)).get('Item') is None
    # The workspace's request was recounted: the de-identified +1 still counts.
    assert int(table.get_item(Key=request_key(REQUEST, workspace=here))['Item']['totals']['supporters']) == 1
    assert int(result[BOARD_COUNTER]) == 2
    assert ADDRESS not in json.dumps(table.scan()['Items'], default=str)


def test_another_persons_rows_in_the_deployment_and_another_workspace_stay_as_they_are(aws, worker_context):
    table = aws['feature_requests']
    _seed(table, WorkspaceScope(WS), reporter=ADDRESS, supporter=ADDRESS)
    kept = {place: _seed(table, place, reporter=OTHER, supporter=OTHER) for place in (None, WorkspaceScope(WS_TWO))}

    _erase(aws, worker_context)

    for place, support_id in kept.items():
        # read with .get: a row deleted, or a field removed, fails at the assertion, never before it
        meta = table.get_item(Key=request_key(REQUEST, workspace=place)).get('Item', {})
        assert meta.get('reporter_email') == OTHER
        support = table.get_item(Key=support_key(REQUEST, support_id, workspace=place)).get('Item', {})
        assert support.get('email') == OTHER


def test_a_workspaces_request_is_recounted_with_its_own_boards_template(aws, worker_context):
    """The recount reads the request and its board in the workspace: a service board's totals (``affected``), from a
    stale count; read in the deployment's partition it would find no request and leave the count as it was."""
    table = aws['feature_requests']
    here = WorkspaceScope(WS)
    table.put_item(Item={**board_key('brd_sales', workspace=here), 'board_id': 'brd_sales', 'template': 'service'})
    _seed(table, here, reporter=OTHER, supporter=ADDRESS)
    table.update_item(Key=request_key(REQUEST, workspace=here), UpdateExpression='SET totals = :stale',
                      ExpressionAttributeValues={':stale': {'supporters': 0}})

    _erase(aws, worker_context)

    totals = table.get_item(Key=request_key(REQUEST, workspace=here))['Item']['totals']
    assert (int(totals['supporters']), 'affected' in totals) == (1, True)


def test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids(aws, worker_context):
    """The address as a customer contact only: a +1's ``contact_email`` REMOVEd under its own workspace key, its id
    and supporter kept; a request's ``fields.contact_email`` too, its reporter kept; each record names the
    workspace."""
    table = aws['feature_requests']
    here = WorkspaceScope(WS)
    support_id = _seed(table, here, reporter=OTHER, supporter=OTHER)
    table.update_item(Key=support_key(REQUEST, support_id, workspace=here), UpdateExpression='SET contact_email = :a',
                      ExpressionAttributeValues={':a': ADDRESS})
    table.update_item(Key=request_key(REQUEST, workspace=here), UpdateExpression='SET #f = :f',
                      ExpressionAttributeNames={'#f': 'fields'},
                      ExpressionAttributeValues={':f': {'contact_email': ADDRESS, 'customer': 'Example'}})

    _erase(aws, worker_context)

    support = table.get_item(Key=support_key(REQUEST, support_id, workspace=here))['Item']
    assert (support['email'], 'contact_email' in support) == (OTHER, False)
    meta = table.get_item(Key=request_key(REQUEST, workspace=here))['Item']
    assert (meta['reporter_email'], meta['fields']) == (OTHER, {'customer': 'Example'})
    stones = aws['aggregates'].query(
        KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#feature_requests'))['Items']
    assert stones
    assert {row.get('workspace_id') for row in stones} == {WS}


def test_a_workspaces_rows_raw_folders_are_swept_in_the_workspace_never_the_deployments(aws, worker_context):
    """A workspace's request and +1 keep their raw copies under its own ws/{ws}/raw/feature_requests/ (7.494.00): the
    erasure deletes every version there, and the deployment's folder of the same ids is never touched."""
    table = aws['feature_requests']
    support_id = _seed(table, WorkspaceScope(WS), reporter=ADDRESS, supporter=ADDRESS)
    stems = [archive_key_stem(one) for one in (REQUEST, support_id)]
    own = [f'ws/{WS}/raw/feature_requests/2026/03/04/{stem}/v1.json' for stem in stems]
    deployments = [f'raw/feature_requests/2026/03/04/{stem}/v1.json' for stem in stems]
    for key in own + deployments:
        aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=b'{}')

    result = _erase(aws, worker_context)

    assert int(result['deleted_objects']) == 2
    left = {item['Key'] for item in aws['s3'].list_objects_v2(Bucket=BUCKET).get('Contents', [])}
    assert (set(own) & left, set(deployments) <= left) == (set(), True)


def test_erasing_a_workspaces_board_rows_clears_that_workspaces_exports_only(aws, worker_context):
    """A workspace's export copies its ws/{ws}/raw/, the board rows' copies with it (7.494.00): the erasure that
    de-identifies its rows marks its exports erased and deletes them; another workspace's stay."""
    _seed(aws['feature_requests'], WorkspaceScope(WS), reporter=ADDRESS, supporter=OTHER)
    _seed_exports(aws, WS)
    _seed_exports(aws, WS_TWO)

    result = _erase(aws, worker_context)

    assert result['status'] == 'completed'
    assert (_statuses(aws, WS), _versions(aws, f'ws/{WS}/exports/')) == ({DONE: 'erased', RUNNING: 'erased'}, [])
    assert _statuses(aws, WS_TWO) == {DONE: 'completed', RUNNING: 'running'}


def test_a_ws_key_naming_no_workspace_fails_the_job_and_changes_nothing(aws, worker_context):
    table = aws['feature_requests']
    row = {'pk': f'WS#not-a-workspace#FR#{REQUEST}', 'sk': 'META', 'request_id': REQUEST, 'created_at': CREATED,
           'reporter_email': ADDRESS, 'reporter_name': 'Reporter'}
    table.put_item(Item=row)

    result = _erase(aws, worker_context)

    assert result['status'] == 'failed'
    assert table.get_item(Key={'pk': row['pk'], 'sk': 'META'})['Item'] == row


def test_a_malformed_support_fails_the_job_before_any_row_of_its_page_changes(aws, worker_context):
    """Every row's place is checked before any record or change of the page: a good deployment request beside a +1
    under a ``WS#`` key naming no workspace keeps its reporter, and no record is put."""
    table = aws['feature_requests']
    _seed(table, None, reporter=ADDRESS, supporter=OTHER)
    bad = {'pk': f'WS#not-a-workspace#FR#{REQUEST}', 'sk': f"SUP#{support_id_for(REQUEST, ADDRESS)}",
           'request_id': REQUEST, 'support_id': support_id_for(REQUEST, ADDRESS), 'email': ADDRESS,
           'created_at': CREATED, 'updated_at': CREATED}
    table.put_item(Item=bad)

    result = _erase(aws, worker_context)

    assert result['status'] == 'failed'
    assert table.get_item(Key=request_key(REQUEST))['Item']['reporter_email'] == ADDRESS
    assert table.get_item(Key={'pk': bad['pk'], 'sk': bad['sk']})['Item'] == bad
    assert aws['aggregates'].query(
        KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#feature_requests'))['Items'] == []
