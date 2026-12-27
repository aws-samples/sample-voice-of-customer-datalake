"""A project's delete takes its links to lists and people in voc-participants (7.558.00, TENETS.md D5), and since
8.00.00 (G116) a link route puts each link in one transaction with its project's check, so no link outlives it.

shared/participants_lists.py ``delete_project_links``: every row of the project's partition (``PROJECT#{p}``, or
``WS#{ws}#PROJECT#{p}`` in a workspace) that is a link, its list's or person's ``project_ids`` first, then the link;
the lists and people stay, another project's links and another scope's rows are untouched, and a delete stopped
between the two is finished by its rerun.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.indexes import PARTICIPANTS_LISTING_INDEX
from shared.participants_keys import list_key, person_key, project_link_key
from shared.participants_lists import (
    PROJECT_LINKS_READ,
    delete_project_links,
    link,
    link_while_project_stands,
    project_links,
)
from shared.project_keys import project_pk
from shared.test.moto_tables import create_table_with_gsi1
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
SCOPES = (None, A, B)
PROJECT = 'proj_gone'
OTHER = 'proj_kept'
LIST_ID = 'lst_0123456789abcdef'
PERSON_ID = 'per_0123456789abcdef'


@pytest.fixture
def table() -> Iterator[Any]:
    """In each scope: a list and a person, both linked to ``PROJECT``, the list to ``OTHER`` too."""
    with mock_aws():
        table = create_table_with_gsi1(boto3.resource('dynamodb', region_name='us-east-1'), 'test-participants',
                                       PARTICIPANTS_LISTING_INDEX)
        for scope in SCOPES:
            table.put_item(Item={**list_key(LIST_ID, workspace=scope), 'list_id': LIST_ID, 'name': 'Beta'})
            table.put_item(Item={**person_key(PERSON_ID, workspace=scope), 'person_id': PERSON_ID})
            link(table, PROJECT, 'LIST', LIST_ID, 'sub-ada', workspace=scope)
            link(table, PROJECT, 'PERSON', PERSON_ID, 'sub-ada', workspace=scope)
            link(table, OTHER, 'LIST', LIST_ID, 'sub-ada', workspace=scope)
        yield table


def _rows(table: Any, scope: WorkspaceScope | None) -> list[dict]:
    items = table.scan(ConsistentRead=True)['Items']
    if scope is None:
        return sorted((row for row in items if not str(row['pk']).startswith('WS#')), key=str)
    return sorted((row for row in items if str(row['pk']).startswith(scope.prefix)), key=str)


def _projects_of(table: Any, key: dict[str, str]) -> set[str]:
    return set(table.get_item(Key=key, ConsistentRead=True)['Item'].get('project_ids') or ())


@pytest.mark.parametrize('scope', [None, A], ids=['deployment', 'workspace'])
def test_the_projects_links_go_and_its_lists_and_people_forget_it(table, scope):
    others = {other: _rows(table, other) for other in SCOPES if other != scope}

    assert delete_project_links(table, PROJECT, workspace=scope) == 2

    assert project_links(table, PROJECT, workspace=scope) == ([], [])
    assert project_links(table, OTHER, workspace=scope) == ([LIST_ID], [])
    assert _projects_of(table, list_key(LIST_ID, workspace=scope)) == {OTHER}
    assert _projects_of(table, person_key(PERSON_ID, workspace=scope)) == set()
    assert {other: _rows(table, other) for other in others} == others


def test_a_second_run_finds_nothing_more(table):
    assert delete_project_links(table, PROJECT, workspace=None) == 2
    assert delete_project_links(table, PROJECT, workspace=None) == 0


def test_a_row_of_the_partition_that_is_no_link_stays(table):
    """No writer puts one; if one is there, it is not the delete's to judge."""
    stray = {'pk': project_pk(PROJECT, workspace=None), 'sk': 'META'}
    table.put_item(Item=stray)

    assert delete_project_links(table, PROJECT, workspace=None) == 2

    assert table.get_item(Key=stray, ConsistentRead=True).get('Item') == stray


class _StopsOnDelete:
    """The table, but its first DeleteItem fails: a delete stopped after a link's list forgot the project."""

    def __init__(self, table: Any) -> None:
        self._table = table
        self.stopped = False

    def __getattr__(self, name: str) -> Any:
        return getattr(self._table, name)

    def delete_item(self, **request: Any) -> Any:
        if not self.stopped:
            self.stopped = True
            raise RuntimeError('stopped')
        return self._table.delete_item(**request)


def test_the_list_forgets_the_project_before_the_link_goes_so_a_rerun_finishes(table):
    stopping = _StopsOnDelete(table)
    with pytest.raises(RuntimeError, match='stopped'):
        delete_project_links(stopping, PROJECT, workspace=None)
    # The list already forgot it; the link is still there, so the rerun reads it again.
    assert _projects_of(table, list_key(LIST_ID, workspace=None)) == {OTHER}
    assert table.get_item(Key=project_link_key(PROJECT, 'LIST', LIST_ID, workspace=None)).get('Item') is not None

    assert delete_project_links(table, PROJECT, workspace=None) == 2
    assert project_links(table, PROJECT, workspace=None) == ([], [])


#: What each request may carry beside its key (the projects API's grant, lib/stacks/api-projects-participant-links.ts):
#: no returned values, and of the attributes only the key and ``project_ids``.
_NOTHING_BACK = ('ReturnValues', 'ReturnValuesOnConditionCheckFailure')


@pytest.mark.parametrize('scope', [None, A], ids=['deployment', 'workspace'])
def test_every_request_fits_the_grant(scope):
    """The Query keys only, strongly consistent, SPECIFIC_ATTRIBUTES; the UpdateItem names ``pk`` (its condition) and
    ``project_ids`` alone; the DeleteItem the key alone; none asks for anything back. Moto enforces no IAM, so this is
    what holds the code to the grant, the workspace view's own requests included."""
    recording = MagicMock()
    recording.query.return_value = {'Items': [{'pk': project_pk(PROJECT, workspace=scope), 'sk': f'LIST#{LIST_ID}'},
                                              {'pk': project_pk(PROJECT, workspace=scope), 'sk': f'PERSON#{PERSON_ID}'}]}

    assert delete_project_links(recording, PROJECT, workspace=scope) == 2

    (query,) = [call.kwargs for call in recording.query.call_args_list]
    assert {name: query.get(name) for name in PROJECT_LINKS_READ} == {
        'ConsistentRead': True, 'ProjectionExpression': 'pk, sk', 'Select': 'SPECIFIC_ATTRIBUTES'}
    assert 'IndexName' not in query
    assert 'FilterExpression' not in query
    updates = [call.kwargs for call in recording.update_item.call_args_list]
    # A list's row and a person's: the grant's `LIST#*` and `PERSON#*` (and one workspace id's).
    assert [update['Key'] for update in updates] == [list_key(LIST_ID, workspace=scope),
                                                     person_key(PERSON_ID, workspace=scope)]
    for update in updates:
        # The exact expressions: `project_ids` alone, `pk` in the condition, no other attribute named or written.
        assert (update['UpdateExpression'], update['ConditionExpression']) == (
            'DELETE project_ids :p', 'attribute_exists(pk)')
        assert not update.get('ExpressionAttributeNames')
        assert not set(update) & set(_NOTHING_BACK)
    deletes = [call.kwargs for call in recording.delete_item.call_args_list]
    assert [delete['Key'] for delete in deletes] == [project_link_key(PROJECT, 'LIST', LIST_ID, workspace=scope),
                                                     project_link_key(PROJECT, 'PERSON', PERSON_ID, workspace=scope)]
    for delete in deletes:
        assert not set(delete) & {*_NOTHING_BACK, 'ConditionExpression'}


@pytest.mark.parametrize(('meta', 'stands'), [
    ({'status': 'active'}, True),
    ({'status': 'active', 'deletion_started_at': '2026-12-10T10:00:00+00:00'}, False),
    ({'status': 'deleted', 'deletion_started_at': '2026-12-10T10:00:00+00:00'}, False),
    (None, False),
], ids=['live', 'fenced', 'deleted', 'no-meta'])
def test_the_writers_read_again_whether_the_project_stands(meta, stands):
    """``project_stands`` (the deployment's scope, the link route's read before its intake): the project's ``META``
    read strongly consistent; its delete's fence, its tombstone or no row means no person is created."""
    from shared import engagement_identity
    from shared.project_writes import project_meta_key
    from shared.test.moto_tables import create_pk_sk_table

    with mock_aws():
        projects = create_pk_sk_table('projects')
        if meta is not None:
            projects.put_item(Item={**project_meta_key(PROJECT, workspace=None), 'project_id': PROJECT, **meta})
        with patch.object(engagement_identity, 'get_projects_table', return_value=projects):
            assert engagement_identity.project_stands(PROJECT, workspace=None) is stands


#: The project's META as each test puts it: live, fenced by its delete, deleted, or none at all.
_LIVE = {'status': 'active'}
_FENCED = {'status': 'active', 'deletion_started_at': '2026-12-10T10:00:00+00:00'}
_DELETED = {'status': 'deleted', 'deletion_started_at': '2026-12-10T10:00:00+00:00'}
NEW = 'proj_new'


@pytest.fixture
def projects(table) -> Any:
    """voc-projects beside ``table`` (the same mock, its region): the link's transaction checks its project's
    ``META`` there."""
    from shared.test.moto_tables import create_pk_sk_table

    region = table.meta.client.meta.region_name
    return create_pk_sk_table('test-projects', boto3.resource('dynamodb', region_name=region))


def _put_meta(projects: Any, project_id: str, meta: dict[str, str] | None, scope: WorkspaceScope | None) -> None:
    from shared.project_writes import project_meta_key

    if meta is not None:
        projects.put_item(Item={**project_meta_key(project_id, workspace=scope), 'project_id': project_id, **meta})


def _fence(projects: Any, project_id: str, scope: WorkspaceScope | None) -> None:
    """The delete's fence (api/projects.py ``delete_project``): its deletion mark on the project's ``META``."""
    from shared.project_writes import project_meta_key

    projects.update_item(Key=project_meta_key(project_id, workspace=scope), UpdateExpression='SET #d = :d',
                         ExpressionAttributeNames={'#d': 'deletion_started_at'},
                         ExpressionAttributeValues={':d': '2026-12-10T10:00:00+00:00'})


@pytest.mark.parametrize('scope', [None, A], ids=['deployment', 'workspace'])
def test_a_link_to_a_standing_project_is_put_with_its_list_and_persons_project_ids(table, projects, scope):
    _put_meta(projects, NEW, _LIVE, scope)

    assert link_while_project_stands(table, NEW, [('LIST', LIST_ID), ('PERSON', PERSON_ID)], 'sub-ada',
                                     projects=projects, workspace=scope) is True

    assert project_links(table, NEW, workspace=scope) == ([LIST_ID], [PERSON_ID])
    assert _projects_of(table, list_key(LIST_ID, workspace=scope)) == {PROJECT, OTHER, NEW}
    assert _projects_of(table, person_key(PERSON_ID, workspace=scope)) == {PROJECT, NEW}


@pytest.mark.parametrize('meta', [_FENCED, _DELETED, None], ids=['fenced', 'deleted', 'no-meta'])
@pytest.mark.parametrize('scope', [None, A], ids=['deployment', 'workspace'])
def test_a_link_to_a_project_its_delete_fenced_writes_nothing(table, projects, scope, meta):
    """8.00.00 (G116): the project's check is in the link's own transaction, so a delete's fence, its tombstone or no
    row refuses the whole link: no row put, no ``project_ids`` moved, nothing for a later sweep to find."""
    _put_meta(projects, NEW, meta, scope)
    before = _rows(table, scope)

    assert link_while_project_stands(table, NEW, [('LIST', LIST_ID), ('PERSON', PERSON_ID)], 'sub-ada',
                                     projects=projects, workspace=scope) is False

    assert _rows(table, scope) == before
    assert project_links(table, NEW, workspace=scope) == ([], [])


def test_a_workspaces_link_checks_its_own_workspaces_project(table, projects):
    """The view names the project's key from its own scope: a live project of the same id in the deployment or in
    another workspace never lets a link of workspace A land."""
    _put_meta(projects, NEW, _LIVE, None)
    _put_meta(projects, NEW, _LIVE, B)
    _put_meta(projects, NEW, _FENCED, A)

    assert link_while_project_stands(table, NEW, [('LIST', LIST_ID)], 'sub-ada', projects=projects, workspace=A) is False

    assert project_links(table, NEW, workspace=A) == ([], [])


def test_a_fence_between_two_links_refuses_the_second_and_the_delete_reads_the_first(table, projects):
    """The first link committed before the fence, so the delete, which reads the links after its fence, removes it; the
    second is refused whole. No link outlives the project, whatever happens to the writer after either transaction."""
    from shared import participants_lists

    _put_meta(projects, NEW, _LIVE, None)
    real = participants_lists._link_while_standing
    sent: list[str] = []

    def fence_after_the_first(*args: Any, **kwargs: Any) -> bool:
        if sent:
            _fence(projects, NEW, None)
        sent.append(args[4])
        return real(*args, **kwargs)

    with patch.object(participants_lists, '_link_while_standing', side_effect=fence_after_the_first):
        assert link_while_project_stands(table, NEW, [('LIST', LIST_ID), ('PERSON', PERSON_ID)], 'sub-ada',
                                         projects=projects, workspace=None) is False

    assert project_links(table, NEW, workspace=None) == ([LIST_ID], [])
    assert delete_project_links(table, NEW, workspace=None) == 1
    assert project_links(table, NEW, workspace=None) == ([], [])
    assert NEW not in _projects_of(table, list_key(LIST_ID, workspace=None))


def test_a_list_or_person_gone_meanwhile_is_not_linked_and_the_rest_are(table, projects):
    _put_meta(projects, NEW, _LIVE, None)
    gone = 'per_ffffffffffffffff'

    assert link_while_project_stands(table, NEW, [('PERSON', gone), ('LIST', LIST_ID)], 'sub-ada',
                                     projects=projects, workspace=None) is True

    assert project_links(table, NEW, workspace=None) == ([LIST_ID], [])
    assert table.get_item(Key=person_key(gone, workspace=None)).get('Item') is None


def _recording(transact: Any = None) -> MagicMock:
    recording = MagicMock()
    recording.name = 'test-participants'
    if transact is not None:
        recording.meta.client.transact_write_items.side_effect = transact
    return recording


def test_each_link_is_one_transaction_with_its_projects_check_last_and_nothing_else_is_written():
    """The writer a timeout kills mid-call leaves nothing (the gap before 8.00.00: puts, then a second read and a
    take-back): the link row, its list's ``project_ids`` and the project's check go in one TransactWriteItems, and no
    single-item write is sent."""
    from shared.project_writes import PROJECT_WRITABLE_CONDITION

    recording, projects = _recording(), MagicMock()
    projects.name = 'test-projects'

    assert link_while_project_stands(recording, NEW, [('LIST', LIST_ID)], 'sub-ada', projects=projects,
                                     workspace=None) is True

    (call,) = recording.meta.client.transact_write_items.call_args_list
    put, update, check = call.kwargs['TransactItems']
    assert put['Put']['TableName'] == 'test-participants'
    assert {name: put['Put']['Item'][name] for name in ('pk', 'sk', 'target_id', 'added_by')} == {
        **project_link_key(NEW, 'LIST', LIST_ID, workspace=None), 'target_id': LIST_ID, 'added_by': 'sub-ada'}
    assert update['Update'] == {'TableName': 'test-participants', 'Key': list_key(LIST_ID, workspace=None),
                                'UpdateExpression': 'ADD project_ids :p', 'ConditionExpression': 'attribute_exists(pk)',
                                'ExpressionAttributeValues': {':p': {NEW}}}
    assert check['ConditionCheck']['TableName'] == 'test-projects'
    assert check['ConditionCheck']['Key'] == {'pk': project_pk(NEW, workspace=None), 'sk': 'META'}
    assert check['ConditionCheck']['ConditionExpression'] == PROJECT_WRITABLE_CONDITION
    assert recording.put_item.call_args_list == []
    assert recording.update_item.call_args_list == []
    assert recording.delete_item.call_args_list == []


def _cancelled(*codes: str) -> ClientError:
    return ClientError({'Error': {'Code': 'TransactionCanceledException', 'Message': 'cancelled'},
                        'CancellationReasons': [{'Code': code} for code in codes]}, 'TransactWriteItems')


def test_a_transaction_a_concurrent_write_cancelled_is_sent_again():
    recording = _recording([_cancelled('TransactionConflict', 'None', 'None'), {}])
    projects = MagicMock()
    projects.name = 'test-projects'

    assert link_while_project_stands(recording, NEW, [('LIST', LIST_ID)], 'sub-ada', projects=projects,
                                     workspace=None) is True

    assert recording.meta.client.transact_write_items.call_count == 2


def test_a_conflict_on_every_try_is_raised_after_the_last():
    recording = _recording([_cancelled('TransactionConflict', 'None', 'None')] * 3)
    projects = MagicMock()
    projects.name = 'test-projects'

    with pytest.raises(ClientError):
        link_while_project_stands(recording, NEW, [('LIST', LIST_ID)], 'sub-ada', projects=projects, workspace=None)

    assert recording.meta.client.transact_write_items.call_count == 3


def test_the_projects_refusal_wins_over_a_gone_list():
    """Both checks failed: the project is gone, so the route answers its 404 (False), not a skipped list."""
    recording = _recording([_cancelled('None', 'ConditionalCheckFailed', 'ConditionalCheckFailed')])
    projects = MagicMock()
    projects.name = 'test-projects'

    assert link_while_project_stands(recording, NEW, [('LIST', LIST_ID)], 'sub-ada', projects=projects,
                                     workspace=None) is False
