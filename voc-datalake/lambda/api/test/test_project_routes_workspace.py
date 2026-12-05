"""The project core routes in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S3a).

The projects API takes its scope from shared/project_request_scope.py ``project_scope``, which answers the deployment
until the flip (3h-S12): ``RESOLVE`` is off, so ``X-Workspace-Id`` is ignored as it always was (pinned below, and
by every other suite of the API). These cases turn ``RESOLVE`` on and prove the routes that take the seam are ready:
in moto, two workspaces, A (``alderbrook``) and B (``bramblewood``), each with a project, and a deployment project
beside them. A's member sees A's projects only; B's member gets, for A's project, exactly the 404 of an id that
exists nowhere, on every threaded route; the deployment's ``admins`` group grants nothing in A; A's viewer reads and
does not write; a project's members and owner are A's members only; an agent creates nothing in A; and every route
the seam does not reach yet is refused by name in a workspace, never served from the deployment's rows.

The routes stay in cross_workspace_pending.py: in production they act deployment-wide until the flip.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Generator, Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from moto import mock_aws
from moto_helpers import pk_sk_table, rest_event, seed_workspaces, workspace_route_call

import projects_handler
from shared.indexes import PROJECTS_BY_TYPE_INDEX

WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
P_A = 'proj_20261127090000_aaaa0000'
P_B = 'proj_20261127090000_bbbb1111'
P_DEP = 'proj_20261127090000_dddd3333'
UNKNOWN = 'proj_20261127090000_eeee4444'
#: A project of A whose owner has since left A (seeded by its own case).
P_GONE = 'proj_20261127090000_ffff5555'
#: The workspace whose slug is ``default`` (seeded by its own case).
WS_DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DB'
NOW = '2026-11-27T09:00:00+00:00'

ADA = {'sub': 'sub-ada', 'cognito:username': 'ada', 'cognito:groups': 'users'}  # A's admin, owns A's project
ED = {'sub': 'sub-ed', 'cognito:username': 'ed', 'cognito:groups': 'users'}  # A's editor, an editor of it
#: A's viewer, an editor of A's project, and in the deployment's ``admins``: still only a viewer in A.
VI = {'sub': 'sub-vi', 'cognito:username': 'vi', 'cognito:groups': '[admins, users]'}
BEA = {'sub': 'sub-bramblewood-bea', 'cognito:username': 'bramblewood-bea', 'cognito:groups': 'users'}  # B's admin
#: In the deployment's ``admins``, no workspace's member.
DEPLOYMENT_ADMIN = {'sub': 'sub-dan', 'cognito:username': 'dan', 'cognito:groups': '[admins, users]'}
#: An agent acting for A's editor.
AGENT = {'sub': 'agent:agent-1', 'voc:acting_subject': 'sub-ed'}
OUTSIDER = 'sub-otto'  # a real account, in no workspace

#: Fay is A's editor and on none of its projects (the picker's and the add's member).
MEMBERS = {WS_A: {'sub-ada': 'admin', 'sub-ed': 'editor', 'sub-vi': 'viewer', 'sub-fay': 'editor'},
           WS_B: {'sub-bramblewood-bea': 'admin'}}


def _meta(pk: str, project_id: str, gsi1pk: str, name: str, owner: str, members: dict[str, str]) -> dict:
    return {'pk': pk, 'sk': 'META', 'gsi1pk': gsi1pk, 'gsi1sk': NOW, 'project_id': project_id, 'name': name,
            'description': '', 'status': 'active', 'created_at': NOW, 'updated_at': NOW, 'visibility': 'private',
            'owner_sub': owner, 'owner_username': owner.removeprefix('sub-'), 'owner_email': f'{owner}@example.com',
            'members': {sub: {'role': role, 'username': sub.removeprefix('sub-'), 'email': f'{sub}@example.com',
                              'added_by': owner, 'added_at': NOW} for sub, role in members.items()}}


def _seed(projects: Any, workspaces: Any) -> None:
    seed_workspaces(workspaces, MEMBERS)
    for ws, project_id, name, owner, members in (
            (WS_A, P_A, 'alderbrook launch', 'sub-ada', {'sub-ed': 'editor', 'sub-vi': 'editor'}),
            (WS_B, P_B, 'bramblewood launch', 'sub-bramblewood-bea', {})):
        pk = f'WS#{ws}#PROJECT#{project_id}'
        projects.put_item(Item=_meta(pk, project_id, f'WS#{ws}#TYPE#PROJECT', name, owner, members))
        projects.put_item(Item={'pk': pk, 'sk': 'PERSONA#pe1', 'persona_id': 'pe1', 'name': f'{name} persona'})
        projects.put_item(Item={'pk': pk, 'sk': 'DOC#d1', 'document_id': 'd1', 'document_type': 'custom',
                                'title': f'{name} notes', 'content': name, 'created_at': NOW,
                                'gsi1pk': f'{pk}#DOCUMENTS', 'gsi1sk': NOW})
    projects.put_item(Item={**_meta(f'PROJECT#{P_DEP}', P_DEP, 'TYPE#PROJECT', 'deployment launch', 'sub-dan', {}),
                            'visibility': 'public'})


def _cognito_user(sub: str) -> dict:
    return {'Username': sub.removeprefix('sub-'), 'Enabled': True,
            'Attributes': [{'Name': 'sub', 'Value': sub}, {'Name': 'email', 'Value': f'{sub}@example.com'}]}


def _list_users(**params: Any) -> dict:
    """ListUsers: a sub filter finds that account; a prefix search finds A's editor Fay and the outsider Otto."""
    field, _, value = params.get('Filter', '').partition(' ')
    if field == 'sub':
        return {'Users': [_cognito_user(value.split('"')[1])]}
    return {'Users': [_cognito_user('sub-fay'), _cognito_user(OUTSIDER)]}


@dataclass(frozen=True)
class World:
    """``world(method, path, claims, ws=None, body=None, query=None) -> (status, body)`` with the seam ON, and the
    projects table it reads."""

    call: Callable[..., tuple[int, Any]]
    table: Any

    def __call__(self, method: str, path: str, claims: dict, **options: Any) -> tuple[int, Any]:
        return self.call(method, path, claims, **options)


@pytest.fixture
def world(lambda_context, monkeypatch) -> Iterator[World]:
    """The two workspaces and the deployment project in moto, the projects API over them, the seam ON."""
    import projects
    from shared import project_request_scope, request_workspace
    from shared.workspace import MembershipCache

    monkeypatch.setenv('WORKSPACES_TABLE', 'workspaces')
    monkeypatch.setenv('PROJECTS_TABLE', 'projects')  # a workspace's create checks its claim's table by name
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    monkeypatch.setattr(request_workspace, '_MEMBERSHIPS', MembershipCache())
    cognito = MagicMock()
    cognito.list_users.side_effect = _list_users
    with mock_aws():
        table = pk_sk_table('projects', gsi1_index=PROJECTS_BY_TYPE_INDEX)
        workspaces = pk_sk_table('workspaces')
        _seed(table, workspaces)
        monkeypatch.setattr(request_workspace, 'cached_table', lambda *_: workspaces)
        monkeypatch.setattr(projects, 'projects_table', table)
        monkeypatch.setattr(projects, '_get_cognito_client', lambda: cognito)
        monkeypatch.setattr(projects_handler, 'get_projects_table', lambda: table)

        def call(method: str, path: str, claims: dict, *, ws: str | None = None, body: Any = None,
                 query: dict | None = None) -> tuple[int, Any]:
            return workspace_route_call(projects_handler, lambda_context, method, path, claims=claims, ws=ws,
                                        body=body, query=query)

        yield World(call, table)


def _rows(table: Any) -> list[dict]:
    return sorted(table.scan(ConsistentRead=True)['Items'], key=lambda row: (row['pk'], row['sk']))


def _ids(answer: dict) -> list[str]:
    return [project['project_id'] for project in answer['projects']]


@contextmanager
def seam_off() -> Generator[None, None, None]:
    """The switch off for the calls inside: a request naming no workspace acts on the deployment's rows, as on a
    deployment not on workspaces. With it on such a request is refused (3h-S12a-2a), so a case that needs the
    deployment's rows beside a workspace's makes them here (or puts them straight into the table)."""
    from shared import project_request_scope

    with patch.object(project_request_scope, 'RESOLVE', False):
        yield


@contextmanager
def _no_project_reads(table: Any) -> Generator[None, None, None]:
    """Every read through the world's table and its client fails while inside (the table's item, query and scan
    reads, the client's item, query, scan, batch and transactional ones), and so does the gate's META read."""
    read = AssertionError('a projects-table read')
    with ExitStack() as stack:
        for name in ('get_item', 'query', 'scan'):
            stack.enter_context(patch.object(table, name, side_effect=read))
        for name in ('get_item', 'query', 'scan', 'batch_get_item', 'transact_get_items'):
            stack.enter_context(patch.object(table.meta.client, name, side_effect=read))
        stack.enter_context(patch('projects_handler.project_gate.read_gate_meta', side_effect=read))
        yield


# ── The seam itself ───────────────────────────────────────────────────────────────────────────────────────────────

def test_the_seam_is_off_and_ignores_the_header_without_reading_anything():
    from shared import project_request_scope

    assert project_request_scope.RESOLVE is False
    event = rest_event('GET', '/projects', claims=ADA)
    event['headers']['X-Workspace-Id'] = WS_A
    with patch.object(project_request_scope, 'request_workspace', side_effect=AssertionError('resolved')):
        assert project_request_scope.project_scope(event, fresh=True) is project_request_scope.DEPLOYMENT


@pytest.mark.usefixtures('world')
def test_the_seam_on_resolves_a_named_workspace_and_leaves_a_request_naming_none_the_deployments():
    from shared import project_request_scope

    event = rest_event('GET', '/projects', claims=ED)
    assert project_request_scope.project_scope(event, fresh=False) is project_request_scope.DEPLOYMENT
    event['headers']['X-Workspace-Id'] = WS_A
    scope = project_request_scope.project_scope(event, fresh=True)
    assert scope.workspace is not None
    assert scope.membership is not None
    assert (scope.workspace.ws, scope.membership.subject, scope.membership.role) == (WS_A, 'sub-ed', 'editor')


def test_with_the_seam_off_a_header_changes_nothing(world, monkeypatch):
    """Production today: the list is the deployment's, whatever the header names, and A's project is not reachable."""
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert _ids(world('GET', '/projects', ED, ws=WS_A)[1]) == [P_DEP]
    assert world('GET', f'/projects/{P_A}', ADA, ws=WS_A)[0] == 404


@pytest.mark.parametrize(('method', 'path', 'query', 'fresh'), [
    ('GET', f'/projects/{P_A}', None, False), ('POST', f'/projects/{P_A}/chat-context', None, False),
    ('GET', f'/projects/{P_A}/members/candidates', {'q': 'fay'}, True), ('PUT', f'/projects/{P_A}', None, True),
])
def test_a_write_and_the_picker_resolve_fresh_and_a_read_from_the_warm_cache(world, method, path, query, fresh):
    """The chat context is a read (a POST for its body); the picker answers addresses, so it reads the table."""
    from shared import project_request_scope

    with patch.object(project_request_scope, 'request_workspace',
                      wraps=project_request_scope.request_workspace) as resolve:
        world(method, path, ED, ws=WS_A, body=None if method == 'GET' else {}, query=query)
    assert resolve.call_args.kwargs['fresh'] is fresh


# ── With the switch on, every project request names a workspace (3h-S12a-2a) ─────────────────────────────────────

#: One request of each kind the seam resolves: the list, the create, a project's read and edit, a route not per
#: workspace yet (3h-S3c) and the board.
NO_WORKSPACE_REQUESTS = [
    pytest.param('GET', '/projects', None, id='GET /projects'),
    pytest.param('POST', '/projects', {'name': 'Mine'}, id='POST /projects'),
    pytest.param('GET', f'/projects/{P_DEP}', None, id='GET /projects/<project_id>'),
    pytest.param('PUT', f'/projects/{P_DEP}', {'name': 'Renamed'}, id='PUT /projects/<project_id>'),
    pytest.param('GET', '/company-personas', None, id='GET /company-personas'),
    pytest.param('GET', '/projects/prioritization', None, id='GET /projects/prioritization'),
]


@pytest.mark.parametrize(('method', 'path', 'body'), NO_WORKSPACE_REQUESTS)
def test_with_the_switch_on_a_request_naming_no_workspace_is_refused_before_any_read(world, method, path, body):
    """A deployment born on workspaces holds no project of its own: a request without ``X-Workspace-Id`` (from the
    deployment's admin too) is the 409 ``workspace_required``, never the deployment's rows, a create included."""
    before = _rows(world.table)
    with _no_project_reads(world.table):
        status, answer = world(method, path, DEPLOYMENT_ADMIN, body=body)
    assert (status, answer.get('code')) == (409, 'workspace_required')
    assert answer.get('error') == 'Projects are kept in workspaces on this deployment: open a workspace first.'
    assert _rows(world.table) == before


def test_with_the_switch_on_the_documents_library_asks_for_no_workspace(world, monkeypatch):
    """The Documents Library resolves its own scope: with no header, the deployment's library (empty here). The
    reviewer routes, which also resolve their own: test_review_links_workspace.py
    ``test_a_deployments_link_never_reads_a_workspace_status``."""
    from shared import library_routes

    monkeypatch.setattr(library_routes, 'get_projects_table', lambda: world.table)
    status, answer = world('GET', '/projects/library', ED)
    assert (status, answer['items'], answer['total']) == (200, [], 0)


def test_with_the_switch_off_a_request_naming_no_workspace_is_the_deployments_as_before(world):
    with seam_off():
        assert _ids(world('GET', '/projects', ED)[1]) == [P_DEP]
        assert world('GET', f'/projects/{P_DEP}', ED)[0] == 200


# ── Isolation ─────────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_members_list_holds_their_workspaces_projects_only(world):
    status, answer = world('GET', '/projects', ED, ws=WS_A)
    assert (status, _ids(answer)) == (200, [P_A])
    assert answer['projects'][0]['access']['role'] == 'editor'
    assert (answer['projects'][0]['persona_count'], answer['projects'][0]['document_count']) == (1, 1)
    assert 'bramblewood' not in json.dumps(answer)
    assert 'deployment launch' not in json.dumps(answer)
    assert _ids(world('GET', '/projects', BEA, ws=WS_B)[1]) == [P_B]
    status, details = world('GET', '/projects', ED, ws=WS_A, query={'ids': f'{P_A},{P_B},{P_DEP}'})
    assert (status, [d['project']['project_id'] for d in details['details']]) == (200, [P_A])


def test_another_workspaces_header_is_the_one_404_of_a_workspace_that_does_not_exist(world):
    refused = world('GET', f'/projects/{P_B}', ED, ws=WS_B)
    assert refused == world('GET', f'/projects/{P_B}', ED, ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA')
    assert (refused[0], refused[1]['error']) == (404, 'Workspace not found')


#: A body (and query) valid inside A for each threaded route of one project (projects_handler.THREADED_ROUTES).
PROJECT_ROUTE_REQUESTS: dict[tuple[str, str], tuple[dict | None, dict | None]] = {
    ('GET', '/projects/<project_id>'): (None, None),
    ('PUT', '/projects/<project_id>'): ({'name': 'Renamed'}, None),
    ('POST', '/projects/<project_id>/chat-context'): ({'selected_document_ids': ['d1']}, None),
    ('PUT', '/projects/<project_id>/visibility'): ({'visibility': 'public'}, None),
    ('POST', '/projects/<project_id>/owner'): ({'sub': 'sub-ed'}, None),
    ('GET', '/projects/<project_id>/members'): (None, None),
    ('GET', '/projects/<project_id>/members/candidates'): (None, {'q': 'fay'}),
    ('POST', '/projects/<project_id>/members'): ({'sub': 'sub-fay', 'role': 'viewer'}, None),
    ('PUT', '/projects/<project_id>/members/<member_sub>'): ({'role': 'viewer'}, None),
    ('DELETE', '/projects/<project_id>/members/<member_sub>'): (None, None),
    ('POST', '/projects/<project_id>/documents'): ({'title': 'New', 'content': 'x'}, None),
    ('PUT', '/projects/<project_id>/documents/<document_id>'): ({'content': 'edited'}, None),
    ('GET', '/projects/<project_id>/documents/<document_id>/versions'): (None, None),
    ('POST', '/projects/<project_id>/documents/<document_id>/versions/<version_id>/restore'): ({}, None),
    ('POST', '/projects/<project_id>/documents/<document_id>/duplicate'): ({'target_project_id': P_A}, None),
    ('PUT', '/projects/<project_id>/personas/<persona_id>'): ({'tagline': 'Edited'}, None),
    ('PUT', '/projects/<project_id>/personas/<persona_id>/protection'): ({'protected': True}, None),
    ('POST', '/projects/<project_id>/personas/<persona_id>/notes'): ({'text': 'A note'}, None),
}
#: The ids a route template's placeholders take (the project's own is filled per case).
PLACEHOLDERS = {'<document_id>': 'd1', '<persona_id>': 'pe1', '<member_sub>': 'sub-ed', '<version_id>': 'v1'}


def _path(template: str, project_id: str) -> str:
    path = template.replace('<project_id>', project_id)
    for placeholder, value in PLACEHOLDERS.items():
        path = path.replace(placeholder, value)
    return path


def test_every_threaded_project_route_has_its_isolation_case():
    """The core routes' cases are here; each later family's are in the suite ``THREADED_FAMILIES`` names for it (the
    product routes, 3h-S3b; the decisions and the personas' evidence, 3h-S3c), which exists."""
    families = projects_handler.THREADED_FAMILIES
    assert all((Path(__file__).parent / name).is_file() for name in families)
    project_routes = {key for key in projects_handler.THREADED_ROUTES.difference(*families.values())
                      if key[1] != '/projects'}
    assert set(PROJECT_ROUTE_REQUESTS) == project_routes


@pytest.mark.parametrize('route', sorted(PROJECT_ROUTE_REQUESTS), ids=lambda route: f'{route[0]} {route[1]}')
def test_another_workspaces_member_gets_a_missing_projects_404_and_changes_nothing(world, route):
    method, template = route
    body, query = PROJECT_ROUTE_REQUESTS[route]
    before = _rows(world.table)
    refused = world(method, _path(template, P_A), BEA, ws=WS_B, body=body, query=query)
    unknown = world(method, _path(template, UNKNOWN), BEA, ws=WS_B, body=body, query=query)
    assert refused == unknown
    assert refused[0] == 404
    assert _rows(world.table) == before


def test_the_deployments_admins_get_nothing_in_a_workspace(world):
    assert world('GET', '/projects', DEPLOYMENT_ADMIN, ws=WS_A)[0] == 404
    assert world('GET', f'/projects/{P_A}', DEPLOYMENT_ADMIN, ws=WS_A)[0] == 404
    # ...nor lift a member's role there: Vi is in `admins` but A's viewer.
    status, answer = world('GET', f'/projects/{P_A}', VI, ws=WS_A)
    assert (status, answer['project']['access']['role']) == (200, 'viewer')


def test_a_workspace_viewer_reads_and_does_not_write(world):
    before = _rows(world.table)
    assert world('GET', f'/projects/{P_A}', VI, ws=WS_A)[0] == 200
    assert world('POST', f'/projects/{P_A}/chat-context', VI, ws=WS_A, body={})[1]['access']['can_edit'] is False
    assert world('PUT', f'/projects/{P_A}', VI, ws=WS_A, body={'name': 'Renamed'})[0] == 403
    assert world('PUT', f'/projects/{P_A}/personas/pe1', VI, ws=WS_A, body={'tagline': 'x'})[0] == 403
    assert world('POST', '/projects', VI, ws=WS_A, body={'name': 'Mine'})[0] == 403
    assert _rows(world.table) == before


def test_a_members_writes_land_in_their_workspaces_project(world):
    assert world('PUT', f'/projects/{P_A}', ED, ws=WS_A, body={'name': 'Renamed'})[0] == 200
    assert world('PUT', f'/projects/{P_A}/personas/pe1', ED, ws=WS_A, body={'tagline': 'Edited'})[0] == 200
    status, created = world('POST', f'/projects/{P_A}/documents', ED, ws=WS_A, body={'title': 'New', 'content': 'x'})
    assert status == 200
    pk = f'WS#{WS_A}#PROJECT#{P_A}'
    row = world.table.get_item(Key={'pk': pk, 'sk': 'META'})['Item']
    assert row['name'] == 'Renamed'
    assert world.table.get_item(Key={'pk': pk, 'sk': 'PERSONA#pe1'})['Item']['tagline'] == 'Edited'
    assert world.table.get_item(Key={'pk': pk, 'sk': f'DOC#{created["document"]["document_id"]}'}).get('Item')
    assert {r['pk'] for r in _rows(world.table) if r['pk'].startswith('PROJECT#')} == {f'PROJECT#{P_DEP}'}


# ── Members and owner: the workspace's members only ───────────────────────────────────────────────────────────────

def test_the_member_picker_lists_the_workspaces_members_only(world):
    status, answer = world('GET', f'/projects/{P_A}/members/candidates', ADA, ws=WS_A, query={'q': 'fay'})
    assert (status, [user['sub'] for user in answer['users']]) == (200, ['sub-fay'])


def test_adding_someone_outside_the_workspace_is_refused(world):
    before = _rows(world.table)
    status, answer = world('POST', f'/projects/{P_A}/members', ADA, ws=WS_A, body={'sub': OUTSIDER, 'role': 'viewer'})
    assert (status, answer['error']) == (400, 'Only a member of this workspace can be added to its projects')
    # B's admin is someone too, but not A's.
    assert world('POST', f'/projects/{P_A}/members', ADA, ws=WS_A,
                 body={'sub': 'sub-bramblewood-bea', 'role': 'viewer'})[0] == 400
    assert _rows(world.table) == before
    assert world('POST', f'/projects/{P_A}/members', ADA, ws=WS_A, body={'sub': 'sub-fay', 'role': 'viewer'})[0] == 200
    meta = world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': 'META'})['Item']
    assert meta['members']['sub-fay']['role'] == 'viewer'


def test_the_owner_transfer_takes_a_workspace_member_only(world):
    assert world('POST', f'/projects/{P_A}/owner', ADA, ws=WS_A, body={'sub': OUTSIDER})[0] == 400
    assert world('POST', f'/projects/{P_A}/owner', ADA, ws=WS_A, body={'sub': 'sub-ed'})[0] == 200
    meta = world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': 'META'})['Item']
    assert (meta['owner_sub'], meta['members']['sub-ada']['role']) == ('sub-ed', 'editor')
    # A's admin is the workspace's admin: they still manage the project they no longer own.
    assert world('POST', f'/projects/{P_A}/owner', ADA, ws=WS_A, body={'sub': 'sub-ada'})[0] == 200


def test_the_new_owner_must_write_in_the_workspace(world):
    import projects

    before = _rows(world.table)
    status, answer = world('POST', f'/projects/{P_A}/owner', ADA, ws=WS_A, body={'sub': 'sub-vi'})
    assert (status, answer['error']) == (400, projects.OWNER_NEEDS_AN_EDITOR)
    assert _rows(world.table) == before


def test_a_previous_owner_who_left_the_workspace_is_not_re_added(world):
    """The project's owner is no longer A's member: handing it over does not put them back in its members map."""
    pk = f'WS#{WS_A}#PROJECT#{P_GONE}'
    world.table.put_item(Item=_meta(pk, P_GONE, f'WS#{WS_A}#TYPE#PROJECT', 'left behind', 'sub-gone', {}))
    assert world('POST', f'/projects/{P_GONE}/owner', ADA, ws=WS_A, body={'sub': 'sub-ed'})[0] == 200
    meta = world.table.get_item(Key={'pk': pk, 'sk': 'META'})['Item']
    assert (meta['owner_sub'], meta['members']) == ('sub-ed', {})


# ── The create ────────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_workspace_editor_creates_in_the_workspace_and_an_agent_creates_nothing(world):
    import projects

    before = _rows(world.table)
    status, answer = world('POST', '/projects', AGENT, ws=WS_A, body={'name': 'By an agent'})
    assert (status, answer['error']) == (403, projects.AGENT_CREATE_REFUSED)
    assert _rows(world.table) == before
    status, answer = world('POST', '/projects', ED, ws=WS_A, body={'name': 'Mine'})
    assert status == 200
    project_id = answer['project']['project_id']
    assert world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{project_id}', 'sk': 'META'}).get('Item')
    assert project_id in _ids(world('GET', '/projects', ED, ws=WS_A)[1])
    assert project_id not in _ids(world('GET', '/projects', BEA, ws=WS_B)[1])


def _deployment_projects(table: Any) -> list[dict]:
    """The deployment's own project rows: its ``PROJECT#`` partitions and its registry, ``PROJECT_IDS``."""
    return [row for row in _rows(table) if row['pk'].startswith('PROJECT#') or row['pk'] == 'PROJECT_IDS']


def test_with_the_switch_on_a_create_in_default_lands_in_defaults_own_rows(world):
    """3h-S12a-2a: with the switch on, default (the workspace whose slug is ``default``) is a workspace like any
    other: its create is not refused as a shared write, and the project is default's own, under its ``WS#`` prefix and
    claimed by it, never among the deployment's rows."""
    from shared import request_workspace
    from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG
    from shared.ws_repo import WorkspaceScope, project_claim

    workspaces = request_workspace.cached_table(None, 'workspaces')
    workspaces.put_item(Item={'pk': f'WS#{WS_DEFAULT}', 'sk': 'META', 'name': 'Default',
                              'slug': DEFAULT_WORKSPACE_SLUG, 'status': 'active'})
    workspaces.put_item(Item={'pk': f'WS#{WS_DEFAULT}', 'sk': 'MEMBER#sub-ed', 'role': 'editor'})
    deployments = _deployment_projects(world.table)
    status, answer = world('POST', '/projects', ED, ws=WS_DEFAULT, body={'name': 'In default'})
    assert status == 200, answer
    project_id = answer['project']['project_id']
    assert world.table.get_item(Key={'pk': f'WS#{WS_DEFAULT}#PROJECT#{project_id}', 'sk': 'META'}).get('Item')
    assert project_claim(world.table, project_id) == WorkspaceScope(WS_DEFAULT)
    assert _deployment_projects(world.table) == deployments
    assert project_id in _ids(world('GET', '/projects', ED, ws=WS_DEFAULT)[1])
    assert project_id not in _ids(world('GET', '/projects', ED, ws=WS_A)[1])


# ── The routes the seam does not reach yet: refused by name ───────────────────────────────────────────────────────

def _registered_routes() -> set[tuple[str, str]]:
    """Every (method, template) the projects API's resolver serves, the included routers' too."""
    app = projects_handler.app
    return {(route.method.upper(), route.path) for route in [*app._static_routes, *app._dynamic_routes]}


def _library_routes() -> set[tuple[str, str]]:
    """The Documents Library's routes, which resolve their own scope (shared/library_routes.py)."""
    return {key for key in _registered_routes() if key[1] == '/projects/library'
            or key[1].startswith('/projects/library/')}


def test_every_route_is_threaded_or_waits_for_a_named_slice():
    """Each route of the API is in exactly one of THREADED_ROUTES, NOT_YET (with its 3h slice) or the Documents
    Library's own; no entry names a route that does not exist."""
    threaded, not_yet, library = set(projects_handler.THREADED_ROUTES), set(projects_handler.NOT_YET), _library_routes()
    registered = _registered_routes()
    assert sorted(registered - threaded - not_yet - library) == []
    assert sorted((threaded | not_yet) - registered) == []
    assert threaded.isdisjoint(not_yet)
    assert library.isdisjoint(threaded | not_yet)
    # 3h-S3b's routes are threaded since 7.106.00 (its extract waits for its job, 3h-S8), 3h-S5's since its part 2,
    # 3h-S8's since its part 5 (persona generation and research the last), 3h-S4's since its part 2 (the project's
    # delete).
    # (3h-S3c left whole in its part 5, 3h-S6 whole.)
    assert set(projects_handler.NOT_YET.values()) == {'3h-S7'}


@pytest.mark.xfail(strict=True, reason='3h-S12, the flip, needs every project route threaded: it empties NOT_YET and '
                                       'removes this mark (xfail_strict fails the run the day it passes)')
def test_the_flip_finds_no_route_waiting_for_a_slice():
    assert projects_handler.NOT_YET == {}


@pytest.mark.xfail(
    strict=True, raises=AssertionError,
    reason="3h-S7 serves a workspace's prototypes (its /ws/{one id}/prototypes/* behaviours and grants, the half of "
           "3h-S6 it took): owed before the flip, 3h-S12, though no NOT_YET entry names it; 3h-S7 removes this mark")
def test_the_flip_finds_a_workspaces_prototypes_served():
    """``NOT_YET`` empty is not enough for the flip: a workspace's prototype must have a URL too (shared/prototypes.py
    ``prototype_signed_url`` gives None in a workspace until 3h-S7)."""
    from shared.prototypes import prototype_signed_url
    from shared.ws_repo import WorkspaceScope

    with patch('shared.cloudfront_signing.sign_url', side_effect=lambda url: url):
        assert prototype_signed_url(P_A, 'd1', 'https://cdn.example.com/prototypes', workspace=WorkspaceScope(WS_A))


def _filled(template: str) -> str:
    return re.sub(r'<[a-z_]+>', 'x1', template.replace('<project_id>', P_A))


#: The reviewer routes never resolve a workspace (a reviewer is outside it): they are tested apart.
REFUSED = sorted(key for key in projects_handler.NOT_YET if not key[1].startswith('/review/'))


@pytest.mark.parametrize('route', REFUSED, ids=lambda route: f'{route[0]} {route[1]}')
def test_a_route_not_threaded_yet_is_refused_in_a_workspace_by_its_slice_and_reads_nothing(world, route):
    # (3h-S12a-1: the switch can be on, so a member reaches these: a 409 that names the route and its slice, never
    # the 500 of a store's refusal; 3h-S12a-2a: every read of the projects table fails meanwhile, not only the gate's)
    method, template = route
    before = _rows(world.table)
    with _no_project_reads(world.table):
        status, answer = world(method, _filled(template), ED, ws=WS_A, body={})
    assert (status, answer.get('code')) == (409, 'not_per_workspace_yet')
    assert answer.get('error') == (f'The projects route {method} {template} is not available inside a workspace yet: '
                                   f'it comes with {projects_handler.NOT_YET[route]}.')
    assert _rows(world.table) == before


def test_a_company_persona_called_library_is_no_documents_library_route(world):
    """Only ``/projects/library`` and below resolve their own scope: ``/company-personas/library`` is the company persona
    library's, resolved in the workspace as its routes are since 3h-S3c part 4 (A's editor gets its admin's 403)."""
    from shared import project_request_scope

    resolved = []
    real = project_request_scope.request_workspace

    def recording(*args, **kwargs):
        resolved.append(True)
        return real(*args, **kwargs)

    with patch.object(project_request_scope, 'request_workspace', side_effect=recording):
        assert world('PUT', '/company-personas/library', ED, ws=WS_A, body={'name': 'x'})[0] == 403
    assert resolved


@pytest.mark.parametrize(('env', 'on'), [
    ({'PROJECTS_RESOLVE': 'true'}, True), ({}, False), ({'PROJECTS_RESOLVE': ''}, False),
    ({'PROJECTS_RESOLVE': 'false'}, False), ({'PROJECTS_RESOLVE': 'True'}, False), ({'PROJECTS_RESOLVE': '1'}, False),
], ids=['true', 'absent', 'empty', 'false', 'capitalised', 'one'])
def test_the_switch_is_on_only_for_the_deployments_exact_value(env, on):
    """3h-S12a-1: ``RESOLVE`` is read from ``PROJECTS_RESOLVE`` (lib/utils/workspaces-native.ts sets it on every Lambda
    with ``-c workspacesNative=true``); anything but ``true`` keeps the deployment on its shared rows."""
    from shared import project_request_scope
    assert project_request_scope.resolve_switch(env) is on


def test_the_switch_is_read_from_the_environment_at_start(monkeypatch):
    """A fresh import under ``PROJECTS_RESOLVE=true`` resolves the header; the test process's own (unset) does not."""
    import importlib.util

    from shared import project_request_scope
    assert project_request_scope.RESOLVE is False
    monkeypatch.setenv('PROJECTS_RESOLVE', 'true')
    spec = importlib.util.find_spec('shared.project_request_scope')
    assert spec is not None
    assert spec.loader is not None
    fresh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fresh)
    assert fresh.RESOLVE is True


@pytest.mark.parametrize(('method', 'path'), [('GET', '/review/library'), ('GET', '/review/share_x1'),
                                              ('POST', '/review/share_x1/comments')])
def test_the_reviewer_routes_never_resolve_a_workspace(world, method, path):
    """A reviewer is outside the workspace (3h-S5): their routes skip the seam, whatever header they send, as the
    Documents Library does; nothing is refused as a workspace's."""
    from shared import project_request_scope

    with patch.object(project_request_scope, 'request_workspace', side_effect=AssertionError('resolved')), \
            patch('projects_handler.logger') as log:
        status, answer = world(method, path, ED, ws=WS_A, body={})
    assert 'is not per workspace yet' not in str(log.exception.call_args)
    assert (status, answer.get('code') if isinstance(answer, dict) else None) != (409, 'not_per_workspace_yet')
    assert 'resolved' not in str(log.exception.call_args)


def test_the_documents_library_resolves_its_own_scope(world):
    from shared import project_request_scope

    with patch.object(project_request_scope, 'request_workspace', side_effect=AssertionError('resolved')), \
            patch('projects_handler.logger') as log:
        status, answer = world('GET', '/projects/library', ED, ws=WS_A)
    assert 'resolved' not in str(log.exception.call_args)
    assert (status, answer.get('code') if isinstance(answer, dict) else None) != (409, 'not_per_workspace_yet')


def test_a_threaded_route_reaching_another_slices_store_refuses_it_by_name(world):
    """A focus group's transcript (checked against the deployment's feedback) and a prototype's restore or duplicate
    are not per workspace yet: refused, nothing written. (A revise pass's proposal saved through the document's edit
    is threaded since 3h-S8 part 3: test_document_assists_workspace.py.)"""
    target = world('POST', '/projects', ED, ws=WS_A, body={'name': 'Target'})[1]['project']['project_id']
    world.table.put_item(Item={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': 'PROTOTYPE#pr1', 'document_id': 'pr1',
                               'document_type': 'prototype', 'title': 'Proto v1', 'base_title': 'Proto',
                               'version': 1})
    before = _rows(world.table)
    for method, rest, body in (
            ('POST', '/documents', {'document_type': 'focus_group', 'title': 'FG', 'content': 'x'}),
            ('POST', '/documents/pr1/duplicate', {'target_project_id': target}),
            ('POST', '/documents/pr1/versions/v1/restore', {})):
        with patch('projects_handler.logger') as log:
            status, _ = world(method, f'/projects/{P_A}{rest}', ED, ws=WS_A, body=body)
        assert status == 500, (method, rest)
        assert 'is not per workspace yet' in str(log.exception.call_args), (method, rest)
    assert _rows(world.table) == before


def test_a_document_is_duplicated_into_another_project_of_the_same_workspace(world):
    target = world('POST', '/projects', ED, ws=WS_A, body={'name': 'Target'})[1]['project']['project_id']
    status, answer = world('POST', f'/projects/{P_A}/documents/d1/duplicate', ED, ws=WS_A,
                           body={'target_project_id': target})
    assert status == 200
    copy = world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{target}',
                                     'sk': f'DOC#{answer["document"]["document_id"]}'})['Item']
    assert (copy['content'], copy['gsi1pk']) == ('alderbrook launch', f'WS#{WS_A}#PROJECT#{target}#DOCUMENTS')
    # B's project is no target from A: the one 404, as for an id that exists nowhere.
    assert world('POST', f'/projects/{P_A}/documents/d1/duplicate', ED, ws=WS_A,
                 body={'target_project_id': P_B}) == world('POST', f'/projects/{P_A}/documents/d1/duplicate', ED,
                                                           ws=WS_A, body={'target_project_id': UNKNOWN})
