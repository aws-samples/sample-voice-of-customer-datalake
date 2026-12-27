"""A project's delete takes its review links with it (7.148.00, from a live check, 2026-11-29).

Before 7.148.00 ``delete_project`` swept the project's partitions, its jobs and its objects and never a review link:
the link row (``DOCSHARE#{id}``), the series' pointer and the link's registry row (``DOCSHARE_IDS``) stayed, so a
reviewer's reply (``POST /review/{id}/comments/{comment_id}/replies``), which read only the link and the reviewer's own
thread, still wrote into the deleted project's series until the link expired. Now the delete removes every link of the
project, revoked ones too, with an ``AUDIT#delete`` row each, and every reviewer route checks the shared document, so a
link outliving its document answers the same 404 too. Since 7.200.00 the series' comment threads go as well
(test_project_delete_threads.py).

The cases drive the real handler through test_document_review_routes.py's world (project ``p1`` with a PR/FAQ series,
its owner, a reviewer on the board pool) and call ``delete_project`` itself for the delete, its object and job sweeps
stubbed (test_project_delete_lifecycle_moto.py proves those).
"""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from participant_links_stub import no_participant_links  # noqa: F401 (autouse: the delete's voc-participants)
from test_document_review_routes import OWNER, SHARE, _comment, _review_path, _reviewer, _share, call, table

import projects
from shared import document_share
from shared.exceptions import ConflictError
from shared.project_keys import (
    DEPLOYMENT_LINK_REGISTRY_PK,
    DEPLOYMENT_SERIES_REGISTRY_PK,
    deployment_link_registry_key,
    review_link_key,
)
from shared.review_share_audience import share_key_id

__all__ = ['call', 'table']

LINK_GONE = {'success': False, 'error': document_share.LINK_GONE}


def _delete_project(table: Any, project_id: str = 'p1') -> None:
    """``projects.delete_project`` on the world's table, its S3 and voc-jobs sweeps stubbed."""
    with patch.object(projects, 'projects_table', table), \
            patch.object(projects, '_sweep_project_objects'), patch.object(projects, '_delete_project_job_rows'):
        projects.delete_project(project_id, workspace=None, actor={'sub': 'owner-sub', 'kind': 'user'})


def _digest(share_id: str) -> str:
    return document_share.ProjectLink(share_id, 'ser_x').digest


def _stored(share: dict) -> str:
    """The id every row of the link is keyed by (8.00.00, G78): the hash of the id the share route answers."""
    return share_key_id(share['share_id'])


def _rows(table: Any, pk: str) -> list[dict]:
    return [row for row in table.scan(ConsistentRead=True)['Items'] if row['pk'] == pk]


def _reviewers_thread(call, share: dict) -> dict:
    return _comment(call, _reviewer(), path=_review_path(share, 'comments'))


@pytest.fixture
def linked(call) -> tuple[dict, dict]:
    """``p1``'s active link and a reviewer's own thread on it."""
    share = _share(call)
    return share, _reviewers_thread(call, share)


# ── The live hole: a reviewer's write through a deleted project's link ──────────────────────────────────────────

def test_a_reviewers_reply_through_a_deleted_projects_link_is_refused_and_writes_nothing(call, table, linked):
    share, thread = linked
    _delete_project(table)
    before = table.scan(ConsistentRead=True)['Items']
    response, body = call('POST', _review_path(share, 'comments', thread['comment_id'], 'replies'), _reviewer(),
                          {'text': 'still here?'})
    assert (response['statusCode'], body) == (404, LINK_GONE)
    assert table.scan(ConsistentRead=True)['Items'] == before


@pytest.mark.parametrize('route', ['read', 'comment', 'reply'])
def test_every_reviewer_route_answers_the_link_gone_404_once_the_project_is_deleted(call, table, linked, route):
    share, thread = linked
    _delete_project(table)
    method, path, body = {
        'read': ('GET', _review_path(share), None),
        'comment': ('POST', _review_path(share, 'comments'), {'text': 'one more'}),
        'reply': ('POST', _review_path(share, 'comments', thread['comment_id'], 'replies'), {'text': 'x'}),
    }[route]
    response, answer = call(method, path, _reviewer(), body)
    assert (response['statusCode'], answer) == (404, LINK_GONE)


# ── What the delete removes, and what it keeps ──────────────────────────────────────────────────────────────────

def test_the_delete_removes_the_link_its_pointer_and_its_registry_row_and_records_each_link(table, linked):
    share, thread = linked
    _delete_project(table)
    share_id = share['share_id']
    gone = [review_link_key(_stored(share), workspace=None), deployment_link_registry_key(_stored(share))]
    assert [table.get_item(Key=key, ConsistentRead=True).get('Item') for key in gone] == [None, None]
    pointers = [row for row in table.scan(ConsistentRead=True)['Items'] if row.get('sk') == 'SHARE']
    assert pointers == []
    audits = [row for row in _rows(table, 'AUDIT#delete') if row.get('kind') == 'review_link']
    assert [row['target'] for row in audits] == [{'project_id': 'p1', 'link_digest': _digest(share_id)}]
    # Never the id itself, the secret the link's URL carries.
    assert share_id not in str(_rows(table, 'AUDIT#delete'))
    # Since 7.200.00 the series' threads go too (test_project_delete_threads.py).
    assert [row['comment_id'] for row in table.scan(ConsistentRead=True)['Items']
            if row.get('comment_id') == thread['comment_id'] and row['sk'].startswith('C#')] == []


def test_a_revoked_link_of_the_project_is_deleted_too(call, table):
    old = _share(call)
    assert call('DELETE', SHARE, OWNER)[0]['statusCode'] == 200
    new = _share(call)
    assert old['share_id'] != new['share_id']
    _delete_project(table)
    for share in (old, new):
        assert table.get_item(Key=review_link_key(_stored(share), workspace=None),
                              ConsistentRead=True).get('Item') is None
    assert [row['sk'] for row in _rows(table, DEPLOYMENT_LINK_REGISTRY_PK)] == []


def test_another_projects_link_is_left_alone(call, table):
    share = _share(call)
    stored = table.get_item(Key=review_link_key(_stored(share), workspace=None))['Item']
    # A real link's stored id (``new_share_id``'s, hashed), so only the project filter can tell the two links apart.
    other_id = share_key_id(document_share.new_share_id())
    other = {**stored, **review_link_key(other_id, workspace=None), 'share_id': other_id, 'project_id': 'p2'}
    table.put_item(Item=other)
    table.put_item(Item={**deployment_link_registry_key(other_id), 'project_id': 'p2',
                         'series_id': 'ser_000000000000000000000002'})
    _delete_project(table)
    assert table.get_item(Key=review_link_key(other_id, workspace=None)).get('Item') == other
    assert [row['sk'] for row in _rows(table, DEPLOYMENT_LINK_REGISTRY_PK)] == [other_id]


def test_a_link_made_before_the_registry_is_found_through_its_series_pointer(call, table):
    """A link made before 7.48.00 on a deployment whose backfill never ran is in neither registry (no ``DOCSHARE_IDS``
    row, its series in no ``COMMENT_SERIES_IDS`` row): the project's own PR/FAQ names its series, whose pointer names
    the link."""
    share = _share(call)
    table.delete_item(Key=deployment_link_registry_key(_stored(share)))
    for row in _rows(table, DEPLOYMENT_SERIES_REGISTRY_PK):
        table.delete_item(Key={'pk': row['pk'], 'sk': row['sk']})
    _delete_project(table)
    assert table.get_item(Key=review_link_key(_stored(share), workspace=None),
                          ConsistentRead=True).get('Item') is None


def test_a_link_whose_record_cannot_be_written_is_kept_for_the_retry(table, linked):
    """The link's audit row comes BEFORE its rows go: when it cannot be written the delete stops with the link and its
    registry row still there, so the retry finds and records it."""
    share, _thread = linked
    real_record = projects.record_delete_once

    def link_record_down(*args: Any, **kwargs: Any) -> bool:
        # Only the link's: the project's own row comes first since 7.199.00, and is written.
        if kwargs.get('kind') == 'review_link':
            raise RuntimeError('audit down')
        return real_record(*args, **kwargs)

    with patch.object(projects, 'record_delete_once', side_effect=link_record_down), pytest.raises(RuntimeError):
        _delete_project(table)
    assert [row['kind'] for row in _rows(table, 'AUDIT#delete')] == ['project']
    for key in (review_link_key(_stored(share), workspace=None), deployment_link_registry_key(_stored(share))):
        assert table.get_item(Key=key, ConsistentRead=True).get('Item') is not None
    _delete_project(table)
    assert [row['target'] for row in _rows(table, 'AUDIT#delete') if row.get('kind') == 'review_link'] == \
        [{'project_id': 'p1', 'link_digest': _digest(share['share_id'])}]


def test_a_delete_stopped_at_a_revoked_links_row_finds_it_again_on_the_retry(call, table):
    """A revoked link is found through its registry row alone (its series' pointer is gone), so that row goes last: a
    delete stopped at the link row leaves it, and the retry deletes the link and records it once."""
    share = _share(call)
    assert call('DELETE', SHARE, OWNER)[0]['statusCode'] == 200
    link_key = review_link_key(_stored(share), workspace=None)
    real_delete = table.delete_item
    failed: list[dict] = []

    def delete_once_failing(**kwargs):
        if kwargs.get('Key') == link_key and not failed:
            failed.append(kwargs)
            raise RuntimeError('throttled')
        return real_delete(**kwargs)

    with patch.object(table, 'delete_item', side_effect=delete_once_failing), pytest.raises(RuntimeError):
        _delete_project(table)
    assert table.get_item(Key=deployment_link_registry_key(_stored(share))).get('Item') is not None
    _delete_project(table)
    assert [table.get_item(Key=key).get('Item') for key in (link_key, deployment_link_registry_key(_stored(share)))] \
        == [None, None]
    audits = [row for row in _rows(table, 'AUDIT#delete') if row.get('kind') == 'review_link']
    assert [(row['target'], row['actor']) for row in audits] == \
        [({'project_id': 'p1', 'link_digest': _digest(share['share_id'])}, {'sub': 'owner-sub', 'kind': 'user'})]


def test_a_series_pointer_naming_another_link_is_kept():
    """``delete_deployment_link`` removes the series' pointer only while it names that link."""
    from moto import mock_aws

    from shared.test.moto_tables import create_pk_sk_table
    with mock_aws():
        projects_table = create_pk_sk_table('projects')
        pointer = {'pk': 'DCOMMENTS#p1#ser_000000000000000000000001', 'sk': 'SHARE', 'share_id': 'shr_newer'}
        projects_table.put_item(Item=pointer)
        document_share.delete_deployment_link(projects_table, 'p1',
                                              document_share.ProjectLink('shr_older', 'ser_000000000000000000000001'))
        assert projects_table.get_item(Key={'pk': pointer['pk'], 'sk': 'SHARE'}).get('Item') == pointer


def _create_launch_share(table: Any, series_id: str) -> None:
    """The owner makes an anyone link, for 30 days, to ``d1`` of the deployment's PR/FAQ series ``series_id``."""
    series = {'series_id': series_id, 'document_type': 'prfaq', 'base_title': 'Launch'}
    document_share.create_share(table, project_id='p1', series=series, document_id='d1',
                                creator={'sub': 'owner-sub', 'name': 'Olive'},
                                values={'expires_in_days': 30, 'audience': {'mode': 'anyone'}}, workspace=None)


@pytest.mark.usefixtures('call')
def test_no_link_is_made_once_the_projects_delete_has_begun(table):
    """The delete's fence (shared/project_writes.py) is in a link's create transaction: a link made after the delete
    swept the project's links would outlive it."""
    with patch.object(projects, 'projects_table', table):
        projects._start_project_deletion('p1', {'pk': 'PROJECT#p1', 'sk': 'META'}, '2026-11-29T10:00:00+00:00')
    with pytest.raises(ConflictError, match='being deleted'):
        _create_launch_share(table, 'ser_000000000000000000000001')
    assert [row for row in table.scan(ConsistentRead=True)['Items'] if row['pk'].startswith('DOCSHARE')] == []


def test_a_create_cancelled_for_another_reason_keeps_its_own_message(call, table):
    """Only the fence's own refusal says the project is being deleted: a clash of link ids says what it always said."""
    first = _share(call)
    assert call('DELETE', SHARE, OWNER)[0]['statusCode'] == 200
    with patch.object(document_share, 'new_share_id', return_value=first['share_id']), \
            pytest.raises(ConflictError, match='changed meanwhile'):
        _create_launch_share(table, first['series_id'])


def test_a_workspaces_link_is_not_made_once_its_projects_delete_has_begun(monkeypatch):
    """The same fence on a workspace's create: its outside entry (the route) goes first, the fence still last."""
    from moto import mock_aws

    from shared.project_writes import PROJECT_DELETION_ATTRIBUTE, project_meta_key
    from shared.test.moto_tables import create_pk_sk_table
    from shared.ws_repo import WorkspaceScope
    scope = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
    monkeypatch.setenv('PROJECTS_TABLE', 'projects-ws')
    with mock_aws():
        projects_table = create_pk_sk_table('projects-ws')
        projects_table.put_item(Item={**project_meta_key('p1', workspace=scope), 'project_id': 'p1',
                                      PROJECT_DELETION_ATTRIBUTE: '2026-11-29T10:00:00+00:00'})
        series = {'series_id': 'ser_000000000000000000000001', 'document_type': 'prfaq', 'base_title': 'Launch'}
        with pytest.raises(ConflictError, match='being deleted'):
            document_share.create_share(projects_table, project_id='p1', series=series, document_id='d1',
                                        creator={'sub': 'owner-sub', 'name': 'Olive'},
                                        values={'expires_in_days': 30, 'audience': {'mode': 'anyone'}},
                                        workspace=scope)
        assert [row['sk'] for row in projects_table.scan(ConsistentRead=True)['Items']] == ['META']


def test_the_share_route_makes_no_link_once_the_projects_delete_has_begun(call, table):
    with patch.object(projects, 'projects_table', table):
        projects._start_project_deletion('p1', {'pk': 'PROJECT#p1', 'sk': 'META'}, '2026-11-29T10:00:00+00:00')
    response, _body = call('POST', SHARE, OWNER, {'expires_in_days': 30})
    assert response['statusCode'] == 404
    assert [row for row in table.scan(ConsistentRead=True)['Items'] if row['pk'].startswith('DOCSHARE')] == []


def test_a_delete_run_twice_removes_nothing_more_and_records_no_link_twice(table, linked):
    """A delete stopped between a link's record and its rows, then run again: the link is found again and recorded
    once (``record_delete_once``'s one row per link), and a third run finds nothing more."""
    share, _thread = linked
    with patch.object(document_share, 'delete_deployment_link', side_effect=RuntimeError('stopped')), \
            pytest.raises(RuntimeError):
        _delete_project(table)
    _delete_project(table)
    _delete_project(table)
    audits = [row for row in _rows(table, 'AUDIT#delete') if row.get('kind') == 'review_link']
    assert [row['target']['link_digest'] for row in audits] == [_digest(share['share_id'])]
    assert table.get_item(Key=review_link_key(_stored(share), workspace=None)).get('Item') is None


# ── A link outliving its document ───────────────────────────────────────────────────────────────────────────────

def test_a_reply_through_a_link_whose_document_is_gone_answers_the_link_gone_404(call, table, linked):
    """Every version of the shared series deleted (the project stays): GET answered 404 before 7.148.00, a reply did
    not."""
    share, thread = linked
    for sk in ('PRFAQ#d1', 'PRFAQ#d2'):
        table.delete_item(Key={'pk': 'PROJECT#p1', 'sk': sk})
    for method, path, body in (('GET', _review_path(share), None),
                               ('POST', _review_path(share, 'comments', thread['comment_id'], 'replies'), {'text': 'x'})):
        response, answer = call(method, path, _reviewer(), body)
        assert (response['statusCode'], answer) == (404, LINK_GONE)
