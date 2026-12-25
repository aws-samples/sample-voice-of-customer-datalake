"""A project's delete takes its links to lists and people in voc-participants (7.558.00, TENETS.md D5).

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


def test_a_link_put_after_the_delete_began_is_taken_back(table):
    """The delete reads the links after its fence; a writer whose gate passed before it reads the project again after
    its puts (``link_while_project_stands``) and takes them back, list's and person's ``project_ids`` too."""
    targets = [('LIST', LIST_ID), ('PERSON', PERSON_ID)]
    assert delete_project_links(table, PROJECT, workspace=None) == 2

    assert link_while_project_stands(table, PROJECT, targets, 'sub-ada', stands=lambda: False, workspace=None) is False

    assert project_links(table, PROJECT, workspace=None) == ([], [])
    assert _projects_of(table, list_key(LIST_ID, workspace=None)) == {OTHER}
    assert _projects_of(table, person_key(PERSON_ID, workspace=None)) == set()


def test_a_link_to_a_standing_project_stays_and_the_check_comes_after_the_puts(table):
    seen: list[tuple[list[str], list[str]]] = []

    def stands() -> bool:
        seen.append(project_links(table, 'proj_new', workspace=None))
        return True

    assert link_while_project_stands(table, 'proj_new', [('LIST', LIST_ID)], 'sub-ada', stands=stands, workspace=None) is True

    assert seen == [([LIST_ID], [])]
    assert project_links(table, 'proj_new', workspace=None) == ([LIST_ID], [])


@pytest.mark.parametrize(('meta', 'stands'), [
    ({'status': 'active'}, True),
    ({'status': 'active', 'deletion_started_at': '2026-12-10T10:00:00+00:00'}, False),
    ({'status': 'deleted', 'deletion_started_at': '2026-12-10T10:00:00+00:00'}, False),
    (None, False),
], ids=['live', 'fenced', 'deleted', 'no-meta'])
def test_the_writers_read_again_whether_the_project_stands(meta, stands):
    """``project_stands`` (the deployment's scope): the project's ``META`` read strongly consistent; its delete's fence, its
    tombstone or no row means the links just put are taken back."""
    from shared import engagement_identity
    from shared.project_writes import project_meta_key
    from shared.test.moto_tables import create_pk_sk_table

    with mock_aws():
        projects = create_pk_sk_table('projects')
        if meta is not None:
            projects.put_item(Item={**project_meta_key(PROJECT, workspace=None), 'project_id': PROJECT, **meta})
        with patch.object(engagement_identity, 'get_projects_table', return_value=projects):
            assert engagement_identity.project_stands(PROJECT, workspace=None) is stands


class _Recording:
    """The table, recording each write's kind in order."""

    def __init__(self, table: Any, fail_on_put: int | None = None) -> None:
        self._table = table
        self.writes: list[str] = []
        self._fail_on_put = fail_on_put

    def __getattr__(self, name: str) -> Any:
        return getattr(self._table, name)

    def put_item(self, **request: Any) -> Any:
        if self._fail_on_put is not None and sum(1 for w in self.writes if w == 'put') == self._fail_on_put:
            raise RuntimeError('put failed')
        self.writes.append('put')
        return self._table.put_item(**request)

    def update_item(self, **request: Any) -> Any:
        self.writes.append('update')
        return self._table.update_item(**request)

    def delete_item(self, **request: Any) -> Any:
        self.writes.append('delete')
        return self._table.delete_item(**request)


def test_a_failed_check_takes_back_only_the_links_this_call_made(table):
    """The project may have gone meanwhile, so the links this call created go; one its key already held when this
    call put it (the list, linked to ``PROJECT`` in the fixture, as by another request) stays: a failure never
    removes a link that stood when it was put."""
    def stands() -> bool:
        raise RuntimeError('the read failed')

    with pytest.raises(RuntimeError, match='the read failed'):
        link_while_project_stands(table, PROJECT, [('LIST', LIST_ID), ('PERSON', 'per_ffffffffffffffff')], 'sub-ada',
                        stands=stands, workspace=None)

    assert project_links(table, PROJECT, workspace=None) == ([LIST_ID], [PERSON_ID])
    assert _projects_of(table, list_key(LIST_ID, workspace=None)) == {PROJECT, OTHER}


def test_a_put_that_fails_part_way_takes_back_the_links_already_put(table):
    recording = _Recording(table, fail_on_put=1)

    with pytest.raises(RuntimeError, match='put failed'):
        link_while_project_stands(recording, 'proj_new', [('LIST', LIST_ID), ('PERSON', PERSON_ID)], 'sub-ada',
                        stands=lambda: True, workspace=None)

    assert project_links(table, 'proj_new', workspace=None) == ([], [])
    assert 'proj_new' not in _projects_of(table, list_key(LIST_ID, workspace=None))


def test_a_take_back_goes_in_the_deletes_order(table):
    """``project_ids`` first, then the link: a stop between them leaves the link, which a rerun reads again."""
    recording = _Recording(table)

    assert link_while_project_stands(recording, 'proj_new', [('LIST', LIST_ID)], 'sub-ada', stands=lambda: False, workspace=None) is False

    assert recording.writes == ['put', 'update', 'update', 'delete']


def test_a_link_the_delete_removed_and_this_call_put_again_counts_as_created(table):
    """The delete read and removed the list's link; this call puts it again, then its check fails: the put created
    it, so it is taken back, and the deleted project keeps no link."""
    assert delete_project_links(table, PROJECT, workspace=None) == 2

    def stands() -> bool:
        raise RuntimeError('the read failed')

    with pytest.raises(RuntimeError, match='the read failed'):
        link_while_project_stands(table, PROJECT, [('LIST', LIST_ID)], 'sub-ada', stands=stands, workspace=None)

    assert project_links(table, PROJECT, workspace=None) == ([], [])
    assert _projects_of(table, list_key(LIST_ID, workspace=None)) == {OTHER}


class _FirstTakeBackFails(_Recording):
    def delete_item(self, **request: Any) -> Any:
        if 'failed' not in self.writes:
            self.writes.append('failed')
            raise RuntimeError('take-back failed')
        return super().delete_item(**request)


def test_a_take_back_that_fails_does_not_stop_the_others(table):
    """Every take-back is tried, then the first error is raised: the person's link goes though the list's failed."""
    recording = _FirstTakeBackFails(table)

    with pytest.raises(RuntimeError, match='take-back failed'):
        link_while_project_stands(recording, 'proj_new', [('LIST', LIST_ID), ('PERSON', PERSON_ID)], 'sub-ada',
                        stands=lambda: False, workspace=None)

    assert project_links(table, 'proj_new', workspace=None) == ([LIST_ID], [])
