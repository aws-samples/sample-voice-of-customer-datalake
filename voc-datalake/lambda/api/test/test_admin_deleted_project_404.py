"""A deleted or never-made project answers the deployment's admins the same 404 on every route (7.197.00).

The gate decides a deployment admin without reading the project's META (shared/project_gate.py
``require_project_level``), so before 7.197.00 a deleted project's sub-routes (its product documents, its jobs, its
persona copy sources) answered an admin 200 with empty results, where every other caller got the project's 404. Now
the gate reads META for an admin too (shared/project_gate.py ``_require_live_for_admin``, since 7.198.00). The project's own
delete still reaches a project whose delete began and stopped, so an admin's retry finishes it, and since 7.199.00 a
finished one, whose admin's retry writes only its lost audit row (api/test/test_project_delete_audit_row.py).

The cases drive the real handler through test_document_review_routes.py's moto world (project ``p1``, its owner, a
PR/FAQ ``d1``).
"""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from participant_links_stub import no_participant_links  # noqa: F401 (autouse: the delete's voc-participants)
from test_document_review_routes import OWNER, call, table

import projects_handler
from projects import LATE_DELETE_RECORD_REASON
from shared.project_writes import PROJECT_DELETED_STATUS, PROJECT_DELETING_STATUS, PROJECT_DELETION_ATTRIBUTE

__all__ = ['call', 'table']

ADMIN = {'sub': 'sub-dan', 'cognito:username': 'dan', 'cognito:groups': '[admins, users]'}
NOT_FOUND = 404
#: The sub-routes the live check found answering an admin 200 for a deleted project, and two more kinds (a document
#: read, a write).
SUB_ROUTES = {
    'product-docs': ('GET', '/product-docs', None),
    'jobs': ('GET', '/jobs', None),
    'copy-sources': ('GET', '/personas/copy-sources', None),
    'document': ('GET', '/documents/d1/comments', None),
    'a-write': ('POST', '/documents/d1/comments', {'text': 'still here?'}),
    # A sub-route's DELETE is not the project's own: a project being deleted answers it 404 too.
    'a-delete': ('DELETE', '/documents/d1', None),
}


def _tombstone(table: Any, status: str) -> None:
    table.update_item(Key={'pk': 'PROJECT#p1', 'sk': 'META'},
                      UpdateExpression='SET #status = :status, #deleting = :at',
                      ExpressionAttributeNames={'#status': 'status', '#deleting': PROJECT_DELETION_ATTRIBUTE},
                      ExpressionAttributeValues={':status': status, ':at': '2026-11-29T10:00:00+00:00'})


@pytest.mark.parametrize('route', sorted(SUB_ROUTES))
@pytest.mark.parametrize('status', [PROJECT_DELETING_STATUS, PROJECT_DELETED_STATUS])
def test_a_deleted_projects_sub_routes_answer_an_admin_the_projects_404(call, table, route, status):
    _tombstone(table, status)
    method, rest, body = SUB_ROUTES[route]
    before = table.scan(ConsistentRead=True)['Items']
    assert call(method, f'/projects/p1{rest}', ADMIN, body)[0]['statusCode'] == NOT_FOUND
    assert table.scan(ConsistentRead=True)['Items'] == before


@pytest.mark.parametrize('route', sorted(SUB_ROUTES))
def test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404(call, route):
    method, rest, body = SUB_ROUTES[route]
    assert call(method, f'/projects/p-never{rest}', ADMIN, body)[0]['statusCode'] == NOT_FOUND


def test_an_admin_still_reaches_a_live_projects_routes(call):
    response, body = call('GET', '/projects/p1/documents/d1/comments', ADMIN)
    assert response['statusCode'] == 200, body


def test_an_admin_finishes_a_delete_that_began_and_stopped(call, table):
    """The project's own delete reaches a project whose delete began (its retry finishes it), never a finished one."""
    _tombstone(table, PROJECT_DELETING_STATUS)
    with patch.object(projects_handler, 'delete_project', return_value={'success': True}) as delete, \
            patch.object(projects_handler, 'close_project_sessions'):
        assert call('DELETE', '/projects/p1', ADMIN)[0]['statusCode'] == 200
    assert [entry.args[0] for entry in delete.call_args_list] == ['p1']


def test_a_never_made_projects_delete_answers_the_admin_404_and_writes_nothing(call, table):
    before = table.scan(ConsistentRead=True)['Items']
    assert call('DELETE', '/projects/p-never', ADMIN)[0]['statusCode'] == NOT_FOUND
    assert table.scan(ConsistentRead=True)['Items'] == before


@pytest.mark.parametrize('claims', [ADMIN, OWNER], ids=['deployment-admin', 'owner'])
def test_a_live_projects_route_reads_meta_once_for_an_admin_as_for_an_owner(call, claims):
    with patch.object(projects_handler, '_gate_meta', wraps=projects_handler._gate_meta) as read:
        assert call('GET', '/projects/p1/documents/d1/comments', claims)[0]['statusCode'] == 200
    assert read.call_count == 1


def test_an_admins_retry_of_a_finished_delete_writes_only_its_lost_row_once(call, table):
    """7.199.00: a finished delete whose audit row is missing gets it from the admin's retry, then answers 404."""
    _tombstone(table, PROJECT_DELETED_STATUS)
    meta = table.get_item(Key={'pk': 'PROJECT#p1', 'sk': 'META'}, ConsistentRead=True)['Item']
    with patch.object(projects_handler, 'close_project_sessions'), patch('projects.projects_table', table):
        assert call('DELETE', '/projects/p1', ADMIN)[0]['statusCode'] == 200
        after = table.scan(ConsistentRead=True)['Items']
        assert call('DELETE', '/projects/p1', ADMIN)[0]['statusCode'] == NOT_FOUND
    assert table.scan(ConsistentRead=True)['Items'] == after
    assert [(row['actor'], row['reason']) for row in after if row['pk'] == 'AUDIT#delete'] == [
        ({'sub': 'sub-dan', 'kind': 'admin'}, LATE_DELETE_RECORD_REASON)]
    assert table.get_item(Key={'pk': 'PROJECT#p1', 'sk': 'META'}, ConsistentRead=True)['Item'] == meta


def test_a_finished_delete_answers_the_admin_404(call, table):
    """A finished delete with its audit row (since 7.199.00 the row of its own key) answers 404 and writes nothing."""
    _tombstone(table, PROJECT_DELETED_STATUS)
    table.put_item(Item={'pk': 'AUDIT#delete', 'sk': 'project#p1', 'kind': 'project', 'target': {'project_id': 'p1'},
                         'actor': {'sub': 'owner-sub', 'kind': 'user'}, 'deleted_at': '2026-11-29T10:00:05+00:00'})
    before = table.scan(ConsistentRead=True)['Items']
    with patch.object(projects_handler, 'close_project_sessions'), patch('projects.projects_table', table):
        assert call('DELETE', '/projects/p1', ADMIN)[0]['statusCode'] == NOT_FOUND
    assert table.scan(ConsistentRead=True)['Items'] == before


#: The project's own routes beside its DELETE: a finished delete with no audit row still answers the admin 404 there
#: (7.199.00's reach is the project's own DELETE alone).
OTHER_ROUTES = {'read': ('GET', '', None), 'update': ('PUT', '', {'name': 'Back again'}),
                **{f'sub-{name}': route for name, route in SUB_ROUTES.items()}}


@pytest.mark.parametrize('route', sorted(OTHER_ROUTES))
def test_a_finished_delete_without_its_row_is_reached_by_no_other_route(call, table, route):
    _tombstone(table, PROJECT_DELETED_STATUS)
    method, rest, body = OTHER_ROUTES[route]
    path = f'/projects/p1{rest}'
    before = table.scan(ConsistentRead=True)['Items']
    with patch('projects.projects_table', table):
        assert call(method, path, ADMIN, body)[0]['statusCode'] == NOT_FOUND
    assert table.scan(ConsistentRead=True)['Items'] == before


def test_a_finished_delete_answers_its_owner_404_and_writes_nothing(call, table):
    _tombstone(table, PROJECT_DELETED_STATUS)
    before = table.scan(ConsistentRead=True)['Items']
    assert call('DELETE', '/projects/p1', OWNER)[0]['statusCode'] == NOT_FOUND
    assert table.scan(ConsistentRead=True)['Items'] == before
