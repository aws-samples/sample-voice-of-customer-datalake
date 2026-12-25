"""The participants routes per workspace (8.00.00, docs/participants.md -> Workspaces).

A request naming a workspace (``X-Workspace-Id``) reads and writes that workspace's people, lists, project links,
asks and settings only, and only its admins (or a platform admin who entered it) may: an editor or a viewer is
refused with a 403, the deployment's ``admins`` group granting nothing there. A request naming none keeps the
deployment's rows. The workspace resolution itself (shared/request_workspace.py) is replaced by a resolver that answers
each caller's role from a table, so the routes' own rules are what is tested here.
"""
from __future__ import annotations

import json
from collections.abc import Generator, Iterator
from contextlib import contextmanager
from typing import Any
from unittest.mock import patch

import pytest
from engagement_fixtures import ADMIN, OWNER, USER, World, engagement_world, event

from shared import participants_access, participants_routes
from shared.exceptions import NotFoundError
from shared.participants_access import WORKSPACE_PARTICIPANTS_ADMIN_ONLY
from shared.participants_settings import SETTINGS_KEY, settings_key
from shared.workspace import WorkspaceContext
from shared.ws_repo import WorkspaceScope

WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
A = WorkspaceScope(WS_A)
B = WorkspaceScope(WS_B)
PLATFORM = {**USER, 'sub': 'platform-sub', 'cognito:username': 'pia', 'email': 'pia@example.com'}
#: Each caller's role per workspace: Ada administers both, Bob edits A, Olga views A; Pia enters as a platform admin.
ROLES = {(WS_A, 'admin-sub'): 'admin', (WS_B, 'admin-sub'): 'admin', (WS_A, 'user-sub'): 'editor',
         (WS_A, 'owner-sub'): 'viewer'}
WS_PROJECT = 'proj-ws'


def _resolve(request: dict, _error: str, **_options: Any) -> WorkspaceContext | None:
    ws = (request.get('headers') or {}).get('X-Workspace-Id')
    if not ws:
        return None
    sub = request['requestContext']['authorizer']['claims']['sub']
    if sub == PLATFORM['sub']:
        return WorkspaceContext(ws=ws, role='admin', name='Team', slug='team', platform_admin=True, sub=sub)
    role = ROLES.get((ws, sub))
    if role is None:
        raise NotFoundError('Workspace not found')
    return WorkspaceContext(ws=ws, role=role, name='Team', slug='team', platform_admin=False, sub=sub)


@contextmanager
def resolved_engagement_world() -> Generator[World]:
    """The engagement world with the participants routes' workspace resolution answered by ``_resolve``."""
    with engagement_world() as w, \
            patch.object(participants_access, 'request_workspace', _resolve), \
            patch.object(participants_routes, 'request_workspace', _resolve):
        yield w


@pytest.fixture
def world() -> Iterator[World]:
    with resolved_engagement_world() as w:
        w.projects.put_item(Item={'pk': f'WS#{WS_A}#PROJECT#{WS_PROJECT}', 'sk': 'META', 'visibility': 'public',
                                  'owner_sub': 'owner-sub'})
        yield w


def call_in(ctx: Any, ws: str | None, method: str, path: str, *, claims: dict = ADMIN,
            **kwargs: Any) -> tuple[int, Any]:
    import engagement_handler
    request = event(method, path, claims=claims, **kwargs)
    if ws is not None:
        request['headers']['X-Workspace-Id'] = ws
    response = engagement_handler.lambda_handler(request, ctx)
    body = response.get('body')
    return response['statusCode'], json.loads(body) if body else None


def ok_in(ctx: Any, ws: str | None, method: str, path: str, expected: int = 200, **kwargs: Any) -> Any:
    status, body = call_in(ctx, ws, method, path, **kwargs)
    assert status == expected, (method, path, status, body)
    return body


def _list_with(ctx: Any, ws: str | None, name: str, email: str) -> str:
    list_id = ok_in(ctx, ws, 'POST', '/participants/lists', 201, body={'name': name, 'kind': 'paid'})['list']['list_id']
    ok_in(ctx, ws, 'POST', f'/participants/lists/{list_id}/members', body={'people': [{'email': email}]})
    return list_id


def _names(ctx: Any, ws: str | None) -> list[str]:
    return [item['name'] for item in ok_in(ctx, ws, 'GET', '/participants/lists')['lists']]


def _emails(ctx: Any, ws: str | None) -> list[str]:
    return [item['email'] for item in ok_in(ctx, ws, 'GET', '/participants/people')['people']]


@pytest.mark.usefixtures('world')
def test_two_workspaces_and_the_deployment_never_see_each_others_lists_or_people(lambda_context: Any) -> None:
    _list_with(lambda_context, WS_A, 'A panel', 'ann@example.com')
    _list_with(lambda_context, WS_B, 'B panel', 'ben@example.com')
    _list_with(lambda_context, None, 'Deployment panel', 'dee@example.com')

    assert [_names(lambda_context, ws) for ws in (WS_A, WS_B, None)] == [['A panel'], ['B panel'], ['Deployment panel']]
    assert [_emails(lambda_context, ws) for ws in (WS_A, WS_B, None)] == [
        ['ann@example.com'], ['ben@example.com'], ['dee@example.com']]


def test_a_workspaces_rows_are_written_under_its_own_partitions(world: World, lambda_context: Any) -> None:
    _list_with(lambda_context, WS_A, 'A panel', 'ann@example.com')
    partitions = {str(item['pk']) for item in world.participants.scan()['Items']}
    assert partitions
    assert all(pk.startswith(f'WS#{WS_A}#') for pk in partitions), partitions


@pytest.mark.usefixtures('world')
def test_another_workspaces_list_answers_as_unknown(lambda_context: Any) -> None:
    list_id = _list_with(lambda_context, WS_A, 'A panel', 'ann@example.com')
    for ws in (WS_B, None):
        status, _ = call_in(lambda_context, ws, 'GET', f'/participants/lists/{list_id}')
        assert status == 404, ws


@pytest.mark.parametrize('claims', [USER, OWNER], ids=['editor', 'viewer'])
def test_an_editor_or_a_viewer_is_refused_every_participants_route(claims: dict, world: World,
                                                                     lambda_context: Any) -> None:
    list_id = _list_with(lambda_context, WS_A, 'A panel', 'ann@example.com')
    person_id = ok_in(lambda_context, WS_A, 'GET', '/participants/people')['people'][0]['person_id']
    before = world.participants.scan()['Items']
    routes = [('GET', '/participants/lists', None), ('POST', '/participants/lists', {'name': 'Mine', 'kind': 'paid'}),
              ('GET', f'/participants/lists/{list_id}', None), ('PUT', f'/participants/lists/{list_id}', {'name': 'X'}),
              ('DELETE', f'/participants/lists/{list_id}', None),
              ('POST', f'/participants/lists/{list_id}/members', {'people': [{'email': 'eve@example.com'}]}),
              ('GET', '/participants/people', None), ('POST', '/participants/people', {'email': 'eve@example.com'}),
              ('GET', f'/participants/people/{person_id}', None),
              ('PUT', f'/participants/people/{person_id}', {'name': 'X'}),
              ('PUT', '/participants/settings', {'daily_send_cap': 10}),
              ('GET', f'/participants/projects/{WS_PROJECT}', None),
              ('POST', f'/participants/projects/{WS_PROJECT}', {'list_ids': [list_id]}),
              ('GET', '/participants/asks', None)]
    for method, path, body in routes:
        status, answer = call_in(lambda_context, WS_A, method, path, claims=claims, body=body)
        assert (status, answer.get('error')) == (403, WORKSPACE_PARTICIPANTS_ADMIN_ONLY), (method, path)
    assert world.participants.scan()['Items'] == before   # nothing written


@pytest.mark.usefixtures('world')
def test_a_non_member_gets_the_workspaces_one_404(lambda_context: Any) -> None:
    assert call_in(lambda_context, WS_B, 'GET', '/participants/lists', claims=USER)[0] == 404


@pytest.mark.usefixtures('world')
def test_a_platform_admin_who_entered_reads_and_changes_the_workspaces_participants(lambda_context: Any) -> None:
    _list_with(lambda_context, WS_A, 'A panel', 'ann@example.com')
    ok_in(lambda_context, WS_A, 'POST', '/participants/lists', 201, claims=PLATFORM, body={'name': 'Pia', 'kind': 'paid'})
    lists = ok_in(lambda_context, WS_A, 'GET', '/participants/lists', claims=PLATFORM)['lists']
    assert sorted(item['name'] for item in lists) == ['A panel', 'Pia']


def test_a_request_naming_no_workspace_keeps_the_deployments_rows_and_rules(world: World,
                                                                           lambda_context: Any) -> None:
    ok_in(lambda_context, None, 'POST', '/participants/lists', 201, claims=USER, body={'name': 'Mine', 'kind': 'paid'})
    assert all(not str(item['pk']).startswith('WS#') for item in world.participants.scan()['Items'])
    # (outside a workspace a user still makes lists, and the deployment's reads stay its administrators')
    assert call_in(lambda_context, None, 'GET', '/participants/lists', claims=USER)[0] == 403


def test_the_settings_are_the_workspaces_own_row(world: World, lambda_context: Any) -> None:
    ok_in(lambda_context, WS_A, 'PUT', '/participants/settings', body={'company_domains': ['a.example'],
                                                                    'daily_send_cap': 25})
    assert world.participants.get_item(Key=SETTINGS_KEY).get('Item') is None   # the deployment's row untouched
    row = world.participants.get_item(Key=settings_key(workspace=A))['Item']
    assert (row['company_domains'], int(row['daily_send_cap'])) == (['a.example'], 25)
    # (any member reads the workspace's settings; another workspace has its own defaults)
    seen = ok_in(lambda_context, WS_A, 'GET', '/participants/settings', claims=OWNER)['settings']
    assert (seen['company_domains'], seen['daily_send_cap']) == (['a.example'], 25)
    assert ok_in(lambda_context, WS_B, 'GET', '/participants/settings')['settings']['company_domains'] == []


@pytest.mark.usefixtures('world')
def test_a_workspaces_project_links_its_own_lists(lambda_context: Any) -> None:
    list_id = _list_with(lambda_context, WS_A, 'A panel', 'ann@example.com')
    linked = ok_in(lambda_context, WS_A, 'POST', f'/participants/projects/{WS_PROJECT}', body={'list_ids': [list_id]})
    assert [item['name'] for item in linked['lists']] == ['A panel']
    view = ok_in(lambda_context, WS_A, 'GET', f'/participants/projects/{WS_PROJECT}')
    assert (view['reach'], [item['list_id'] for item in view['lists']]) == (1, [list_id])
    ok_in(lambda_context, WS_A, 'DELETE', f'/participants/projects/{WS_PROJECT}/lists/{list_id}')
    assert ok_in(lambda_context, WS_A, 'GET', f'/participants/projects/{WS_PROJECT}')['lists'] == []


@pytest.mark.usefixtures('world')
def test_another_scopes_project_is_not_found_in_a_workspace(lambda_context: Any) -> None:
    # (the deployment's project from inside A, and A's project from the deployment)
    assert call_in(lambda_context, WS_A, 'GET', '/participants/projects/proj-public')[0] == 404
    assert call_in(lambda_context, None, 'GET', f'/participants/projects/{WS_PROJECT}')[0] == 404
