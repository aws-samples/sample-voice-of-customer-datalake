"""A workspace's own erasure by email walks its boards (7.506.00, B4b; jobs/retention/boards.py ``workspace_page``).

A job that names a workspace (its admin's erasure) reaches that workspace's board requests and +1s, and their raw
copies under its own ``ws/{ws}/raw/feature_requests/``, as the deployment's erasure does (7.491.00, 7.494.00), but reads
no Scan: a Query of the workspace's request listing (gsi1 ``WS#{ws}#FRS``, keys only) a page at a time, then each
request's own partition. It never reaches the deployment's rows or another workspace's. (Its exports, which copy that
raw folder, are closed at the job's start, as for every job that names a workspace.)
"""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest

from jobs.retention import boards, handler
from jobs.retention.test.conftest import BUCKET
from jobs.retention.test.test_board_workspace_erasure import _supports
from jobs.retention.test.test_named_workspace_erasure import WS, WS_TWO, _job
from shared import retention
from shared.archive_keys import archive_key_stem
from shared.feature_requests_store import request_key, requests_partition, support_id_for, support_key
from shared.project_keys import project_pk, project_type_pk
from shared.project_writes import create_workspace_project
from shared.retention import BOARD_COUNTER
from shared.ws_repo import WorkspaceScope

ADDRESS = 'rhea@example.com'
OTHER = 'kai@example.com'
CREATED = '2026-03-04T10:00:00+00:00'


@pytest.fixture
def table(aws: dict[str, Any]) -> Any:
    """The requests table (with its listing index, conftest.py)."""
    return aws['feature_requests']


def _seed(table: Any, place: WorkspaceScope | None, request_id: str, reporter: str, supporter: str) -> str:
    """One request filed by ``reporter`` (listed, as the store writes it) with a +1 by ``supporter``; the +1's id."""
    table.put_item(Item={
        **request_key(request_id, workspace=place), 'request_id': request_id, 'board_id': 'brd_sales', 'version': 0,
        'title': 'Split invoices', 'status': 'new', 'created_at': CREATED, 'reporter_email': reporter,
        'reporter_name': 'Reporter', 'totals': {'supporters': 1}, 'fields': {},
        'gsi1pk': requests_partition(workspace=place), 'gsi1sk': f'{CREATED}#{request_id}'})
    support_id = support_id_for(request_id, supporter)
    table.put_item(Item={
        **support_key(request_id, support_id, workspace=place), 'support_id': support_id, 'request_id': request_id,
        'email': supporter, 'name': 'Supporter', 'is_reporter': False, 'created_at': CREATED, 'updated_at': CREATED})
    return support_id


def _no_scan() -> Any:
    return patch.object(boards, 'scan_page', side_effect=AssertionError('a workspace job read a Scan'))


def _erase(aws: dict[str, Any], context: Any, value: str = ADDRESS) -> dict[str, Any]:
    """WS's own erasure of ``value``, with the boards' Scan refused: the walk must not read one."""
    with _no_scan():
        return handler.handle_event(_job(aws, 'email', value), context)


def test_a_workspaces_own_erasure_deidentifies_its_board_rows_in_place_and_sweeps_their_copies(table, aws,
                                                                                                  worker_context):
    here = WorkspaceScope(WS)
    old_id = _seed(table, here, 'fr_0000000000000ab1', reporter=ADDRESS, supporter=ADDRESS)
    folders = [f'ws/{WS}/raw/feature_requests/2026/03/04/{archive_key_stem(one)}/v1.json'
               for one in ('fr_0000000000000ab1', old_id)]
    for key in folders:
        aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=b'{}')

    result = _erase(aws, worker_context)

    assert result['status'] == 'completed'
    meta = table.get_item(Key=request_key('fr_0000000000000ab1', workspace=here))['Item']
    assert ('reporter_email' in meta, 'reporter_name' in meta) == (False, False)
    [support] = _supports(table, here, 'fr_0000000000000ab1')
    assert (support['support_id'] != old_id, support.get('email')) == (True, None)
    assert int(result[BOARD_COUNTER]) == 2
    left = {item['Key'] for item in aws['s3'].list_objects_v2(Bucket=BUCKET).get('Contents', [])}
    assert set(folders) & left == set()


def test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address(table, aws, worker_context):
    for place in (None, WorkspaceScope(WS_TWO)):
        _seed(table, place, 'fr_0000000000000ab2', reporter=ADDRESS, supporter=ADDRESS)

    _erase(aws, worker_context)

    # Read with .get: a break that removes a field fails at the check, not inside it.
    for place in (None, WorkspaceScope(WS_TWO)):
        meta = table.get_item(Key=request_key('fr_0000000000000ab2', workspace=place)).get('Item') or {}
        assert (meta.get('reporter_email'), meta.get('reporter_name')) == (ADDRESS, 'Reporter')
        assert [row.get('email') for row in _supports(table, place, 'fr_0000000000000ab2')] == [ADDRESS]


def test_every_page_of_the_workspaces_listing_is_walked(table, aws, worker_context):
    here = WorkspaceScope(WS)
    ids = [f'fr_00000000000000c{n}' for n in range(3)]
    for request_id in ids:
        _seed(table, here, request_id, reporter=ADDRESS, supporter=OTHER)

    with patch.object(boards, 'PAGE_SIZE', 1):
        result = _erase(aws, worker_context)

    assert result['status'] == 'completed'
    for request_id in ids:
        assert 'reporter_email' not in table.get_item(Key=request_key(request_id, workspace=here))['Item']
        assert [row['email'] for row in _supports(table, here, request_id)] == [OTHER]


def test_an_address_only_as_a_customer_contact_is_found_and_removed_in_its_own_place(table, aws, worker_context):
    """The address only as the request's ``fields.contact_email`` and the +1's ``contact_email``, erased in another
    spelling: the walk's own matching finds both, each loses that field, and the reporter and supporter stay."""
    here = WorkspaceScope(WS)
    request_id = 'fr_0000000000000ab4'
    support_id = _seed(table, here, request_id, reporter=OTHER, supporter=OTHER)
    table.update_item(Key=request_key(request_id, workspace=here), UpdateExpression='SET #f = :f',
                      ExpressionAttributeNames={'#f': 'fields'},
                      ExpressionAttributeValues={':f': {'contact_email': ADDRESS, 'customer': 'Example'}})
    table.update_item(Key=support_key(request_id, support_id, workspace=here),
                      UpdateExpression='SET contact_email = :a', ExpressionAttributeValues={':a': ADDRESS})

    result = _erase(aws, worker_context, 'Rhea@Example.com')

    assert result['status'] == 'completed'
    meta = table.get_item(Key=request_key(request_id, workspace=here))['Item']
    assert (meta['reporter_email'], meta['fields']) == (OTHER, {'customer': 'Example'})
    support = table.get_item(Key=support_key(request_id, support_id, workspace=here))['Item']
    assert (support['email'], 'contact_email' in support) == (OTHER, False)


def test_a_hand_over_mid_page_reads_the_page_again_and_erases_each_row_once(table, aws, worker_context, invoke_mock):
    """Two requests a page, three requests: the time runs out after the first row is erased, and the hand-over reads
    that page again from where it was read. Every request ends de-identified and each is counted once."""
    here = WorkspaceScope(WS)
    ids = [f'fr_00000000000000d{n}' for n in range(3)]
    for request_id in ids:
        _seed(table, here, request_id, reporter=ADDRESS, supporter=OTHER)
    erased: list[str] = []
    real = boards.BoardEraser.erase
    handed: list[bool] = []

    def erase(eraser: boards.BoardEraser, row: dict[str, Any]) -> None:
        erased.append(str(row['pk']))
        real(eraser, row)

    worker_context.get_remaining_time_in_millis.side_effect = (
        lambda: 0 if len(erased) == 1 and not handed else 900_000)
    with _no_scan(), patch.object(boards, 'PAGE_SIZE', 2), patch.object(boards.BoardEraser, 'erase', erase):
        first = handler.handle_event(_job(aws, 'email', ADDRESS), worker_context)
        handed.append(True)
        assert first['status'] == 'continued'
        second = handler.handle_event(invoke_mock.call_args.args[1], worker_context)

    assert second['status'] == 'completed'
    for request_id in ids:
        assert 'reporter_email' not in table.get_item(Key=request_key(request_id, workspace=here))['Item']
    assert int(second[BOARD_COUNTER]) == len(ids)


def test_a_workspaces_own_erasure_marks_its_artifacts_citing_the_request(table, aws, worker_context):
    """A document in one of the workspace's projects read the request (``input_feature_request_ids``): the workspace's
    own erasure, which only de-identified the request (no item deleted), still marks it (7.512.00)."""
    here = WorkspaceScope(WS)
    _seed(table, here, 'fr_0000000000000ab5', reporter=ADDRESS, supporter=OTHER)
    create_workspace_project(aws['projects'], {
        'pk': project_pk('p_board1', workspace=here), 'sk': 'META', 'project_id': 'p_board1', 'name': 'Checkout',
        'gsi1pk': project_type_pk(workspace=here), 'gsi1sk': CREATED, 'created_at': CREATED, 'owner_sub': 'sub-ada',
        'owner_username': 'ada', 'owner_email': 'ada@example.com'}, workspace=here)
    document = {'pk': project_pk('p_board1', workspace=here), 'sk': 'PRD#doc_1'}
    aws['projects'].put_item(Item={**document, 'input_feature_request_ids': ['fr_0000000000000ab5', 'fr_000000000000kept']})

    result = _erase(aws, worker_context)

    assert result['status'] == 'completed'
    marked = aws['projects'].get_item(Key=document).get('Item') or {}
    assert marked.get('input_feature_request_ids') == ['fr_000000000000kept']


@pytest.mark.usefixtures('aws')
def test_a_named_workspaces_erasure_by_email_walks_its_boards_after_its_radar(worker_context):
    """A job that names a workspace: its items, form tests, Radar, then its boards (7.506.00), then its people phases,
    ballots, exports and lineage marks; the boards only for an erasure by email (no other source)."""
    run = {'mode': 'erase', 'field': 'email', 'workspace_id': WS}
    walk = handler.Walk(handler._tables(), worker_context, {}, run,
                        lambda store: retention.erase_filter('email', 'x', None, store), None,
                        handler._lambda_clock(worker_context))
    with patch.object(handler, 'USER_POOL_ID', 'us-east-1_TestPool1'):
        assert handler._phases(walk) == [handler.PHASE_ITEMS, handler.PHASE_FORM_TESTS, handler.PHASE_QUARANTINE,
                                         handler.PHASE_RADAR,
                                         handler.PHASE_BOARDS, handler.PHASE_SUPPORT_AUDIT_IDS,
                                         handler.PHASE_WORKSPACE_PROJECTS,
                                         handler.PHASE_BOARD_BALLOTS, handler.PHASE_EXPORTS,
                                         handler.PHASE_WORKSPACE_LINEAGE]
    # Without the user pool, no ballots (as the phase-list test this replaces held).
    with patch.object(handler, 'USER_POOL_ID', ''):
        assert handler.PHASE_BOARD_BALLOTS not in handler._phases(walk)
    run['source'] = 'web'
    assert handler.PHASE_BOARDS not in handler._phases(walk)
