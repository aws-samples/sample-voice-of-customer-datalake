"""An erasure by name (``author``) reaches every place the platform keeps a person's name as typed (8.00.00, G65;
TENETS.md D5; docs/source-policies.md "Erasure by name").

Before 8.00.00 an erasure by author matched a review's ``author`` only: a feedback form's response, which keeps its
submitter's name as ``metadata.submitter_name`` and no ``author``, was never reached, nor a board request's
``reporter_name``, a +1's ``name`` or a membership's ``name``. Now, matched exactly as ``author`` is:

- the form response is deleted with the other items (shared/retention.py ``erase_filter``);
- the deployment's job de-identifies the deployment's own board rows of that name (boards.py ``NAME_FIELD``), never a
  workspace's (a name is not unique across workspaces);
- a workspace's own job de-identifies its own board rows and its own memberships of that name (members.py
  ``applies_by_name``), never another workspace's.

In moto, through the handler.
"""
from __future__ import annotations

from typing import Any

from boto3.dynamodb.conditions import Key

from jobs.retention import boards, handler
from jobs.retention.test.conftest import erasure_job, put_feedback
from jobs.retention.test.test_named_workspace_erasure import _job
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, WS_TWO
from shared.feature_requests_store import request_key, requests_partition, support_id_for, support_key
from shared.retention import BOARD_COUNTER, MEMBER_COUNTER
from shared.ws_repo import WorkspaceScope

JANE = 'Jane Doe'
JOHN = 'John Roe'
CREATED = '2026-03-04T10:00:00+00:00'


def _request(table: Any, place: WorkspaceScope | None, request_id: str, reporter_name: str) -> None:
    table.put_item(Item={
        **request_key(request_id, workspace=place), 'request_id': request_id, 'board_id': 'brd_sales', 'version': 0,
        'title': 'Split invoices', 'status': 'new', 'created_at': CREATED, 'reporter_email': 'reporter@example.com',
        'reporter_name': reporter_name, 'totals': {'supporters': 1}, 'fields': {},
        'gsi1pk': requests_partition(workspace=place), 'gsi1sk': f'{CREATED}#{request_id}'})


def _support(table: Any, place: WorkspaceScope | None, request_id: str, email: str, name: str) -> str:
    support_id = support_id_for(request_id, email)
    table.put_item(Item={
        **support_key(request_id, support_id, workspace=place), 'support_id': support_id, 'request_id': request_id,
        'email': email, 'name': name, 'is_reporter': False, 'created_at': CREATED, 'updated_at': CREATED})
    return support_id


def _supports(table: Any, place: WorkspaceScope | None, request_id: str) -> list[dict[str, Any]]:
    pk = request_key(request_id, workspace=place)['pk']
    return table.query(KeyConditionExpression=Key('pk').eq(pk) & Key('sk').begins_with('SUP#'))['Items']


def _meta(table: Any, place: WorkspaceScope | None, request_id: str) -> dict[str, Any]:
    return table.get_item(Key=request_key(request_id, workspace=place))['Item']


def test_an_erasure_by_name_deletes_a_form_response_that_keeps_the_name_as_its_submitters(aws, worker_context):
    put_feedback(aws, 'form1', 'feedback_form', metadata={'submitter_name': JANE, 'submitter_email': 'j@example.com'})
    put_feedback(aws, 'form2', 'feedback_form', metadata={'submitter_name': JOHN})
    put_feedback(aws, 'web1', author=JANE)

    result = handler.handle_event(erasure_job(aws, JOB_ID, 'author', JANE, legal_basis=BASIS), worker_context)

    assert result['status'] == 'completed'
    assert result['deleted_items'] == 2
    left = {item['sk'] for item in aws['feedback'].scan()['Items']}
    assert left == {'FEEDBACK#form2'}


def test_the_deployments_erasure_by_name_deidentifies_its_own_board_rows_only(aws, worker_context):
    table = aws['feature_requests']
    here = WorkspaceScope(WS)
    _request(table, None, 'fr_0000000000000ab1', JANE)
    old = _support(table, None, 'fr_0000000000000ab1', 'jane@example.com', JANE)
    kept = _support(table, None, 'fr_0000000000000ab1', 'john@example.com', JOHN)
    _request(table, here, 'fr_0000000000000ab2', JANE)

    result = handler.handle_event(erasure_job(aws, JOB_ID, 'author', JANE, legal_basis=BASIS), worker_context)

    assert result['status'] == 'completed'
    meta = _meta(table, None, 'fr_0000000000000ab1')
    assert ('reporter_email' in meta, 'reporter_name' in meta, meta['title']) == (False, False, 'Split invoices')
    supports = {row['support_id']: row for row in _supports(table, None, 'fr_0000000000000ab1')}
    # The +1 of that name is re-keyed without its address and name; another person's stays as it was.
    assert old not in supports
    assert kept in supports
    assert supports[kept]['name'] == JOHN
    [rekeyed] = [row for key, row in supports.items() if key != kept]
    assert (rekeyed.get('email'), rekeyed.get('name')) == (None, None)
    # A workspace's request of the same name is that workspace's own: the deployment's erasure by name leaves it.
    assert _meta(table, here, 'fr_0000000000000ab2')['reporter_name'] == JANE
    assert int(result[BOARD_COUNTER]) == 2


def test_a_name_never_matches_another_spelling(aws, worker_context):
    table = aws['feature_requests']
    _request(table, None, 'fr_0000000000000ab1', 'jane doe')

    result = handler.handle_event(erasure_job(aws, JOB_ID, 'author', JANE, legal_basis=BASIS), worker_context)

    assert result['status'] == 'completed'
    assert _meta(table, None, 'fr_0000000000000ab1')['reporter_name'] == 'jane doe'
    assert BOARD_COUNTER not in result


def _no_scan(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
    raise AssertionError('a workspace job read the boards Scan')


def test_a_workspaces_own_erasure_by_name_reaches_its_boards_and_memberships_only(aws, worker_context, monkeypatch):
    table, directory = aws['feature_requests'], aws['workspaces']
    here = WorkspaceScope(WS)
    _request(table, here, 'fr_0000000000000ab1', JANE)
    _request(table, None, 'fr_0000000000000ab2', JANE)
    own = {'pk': f'WS#{WS}', 'sk': 'MEMBER#sub-jane', 'role': 'viewer', 'email': 'jane@example.com', 'name': JANE}
    other = {**own, 'pk': f'WS#{WS_TWO}'}
    namesake = {**own, 'sk': 'MEMBER#sub-john', 'name': JOHN}
    for row in (own, other, namesake):
        directory.put_item(Item=row)

    monkeypatch.setattr(boards, 'scan_page', _no_scan)
    result = handler.handle_event(_job(aws, 'author', JANE), worker_context)

    assert result['status'] == 'completed'
    meta = _meta(table, here, 'fr_0000000000000ab1')
    assert ('reporter_email' in meta, 'reporter_name' in meta) == (False, False)
    assert _meta(table, None, 'fr_0000000000000ab2')['reporter_name'] == JANE
    member = directory.get_item(Key={'pk': own['pk'], 'sk': own['sk']})['Item']
    assert ('email' in member, 'name' in member, member['role']) == (False, False, 'viewer')
    assert directory.get_item(Key={'pk': other['pk'], 'sk': other['sk']})['Item'] == other
    assert directory.get_item(Key={'pk': namesake['pk'], 'sk': namesake['sk']})['Item'] == namesake
    assert int(result[MEMBER_COUNTER]) == 1
    tombstones = aws['aggregates'].query(
        KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#workspace_members'))['Items']
    assert [row['sk'] for row in tombstones] == [f'{WS}#sub-jane#{JOB_ID}']
