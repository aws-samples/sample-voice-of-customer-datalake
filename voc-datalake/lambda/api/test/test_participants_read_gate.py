"""Only a deployment administrator reads the deployment's participants (the owner's privacy fix, 12-02: their
people and emails, the lists and the asks were open to every signed-in user).

Each read route refuses anyone else, a workspace's member included, with a 403 that says why
(shared/participants_access.py ``PARTICIPANTS_ADMIN_ONLY``), and reads nothing. The gate does not lift at the flip
(``project_request_scope.RESOLVE``); inside a workspace its admins read its own participants (8.00.00), anyone else
refused. The gate is pinned in the routes' code too: each read calls
``require_participants_reader`` as its first statement, and that function is an admin check the route-gate
inventory accepts (test_route_admin_gates.py ``_is_admin_check``).
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

import pytest
from engagement_fixtures import USER, call, engagement_world, event, ok
from test_route_admin_gates import _is_admin_check, _module_functions

from shared.participants_access import PARTICIPANTS_ADMIN_ONLY

SHARED = Path(__file__).resolve().parents[2] / 'shared'
PROJECT = 'proj-public'
#: The seven reads of the deployment's participants (posted in ~/briefs/voc-lead.md before the fix).
READS = {
    'participants_routes.py': ('GET /participants/lists', 'GET /participants/lists/<list_id>',
                               'GET /participants/people', 'GET /participants/people/<person_id>'),
    'participants_ask_routes.py': ('GET /participants/projects/<project_id>', 'GET /participants/asks',
                                   'GET /participants/asks/<ask_id>'),
}


@pytest.fixture
def world():
    with engagement_world() as w:
        yield w


def _paths(ctx: Any) -> list[str]:
    """Each read's path, on a list, a person, a project link and an ask the admin made."""
    person = ok(ctx, 'POST', '/participants/people', 201, body={'email': 'pat@example.com', 'name': 'Pat'})
    person_id = person['person']['person_id']
    list_id = ok(ctx, 'POST', '/participants/lists', 201, body={'name': 'Panel', 'kind': 'paid'})['list']['list_id']
    ok(ctx, 'POST', f'/participants/lists/{list_id}/members', body={'person_ids': [person_id]})
    ok(ctx, 'POST', f'/participants/projects/{PROJECT}', body={'person_ids': [person_id]})
    ask = ok(ctx, 'POST', '/participants/asks', 202, body={
        'subject': 'Your opinion', 'message': 'Tell us more.', 'link': {'kind': 'form', 'form_id': 'form-1'},
        'person_ids': [person_id]})['ask']
    return ['/participants/lists', f'/participants/lists/{list_id}', '/participants/people',
            f'/participants/people/{person_id}', f'/participants/projects/{PROJECT}', '/participants/asks',
            f'/participants/asks/{ask["ask_id"]}']


@pytest.mark.usefixtures('world')
def test_an_administrator_reads_every_participants_route(lambda_context: Any) -> None:
    for path in _paths(lambda_context):
        assert call(lambda_context, 'GET', path)[0] == 200, path


@pytest.mark.usefixtures('world')
def test_a_signed_in_user_is_refused_every_participants_read_with_the_reason(lambda_context: Any) -> None:
    for path in _paths(lambda_context):
        status, body = call(lambda_context, 'GET', path, claims=USER)
        assert (status, body.get('error')) == (403, PARTICIPANTS_ADMIN_ONLY), path
        assert 'pat@example.com' not in json.dumps(body), path


@pytest.mark.usefixtures('world')
def test_a_workspaces_editor_is_refused_with_the_workspaces_reason(lambda_context: Any) -> None:
    # (8.00.00: a workspace's participants are its admins'; every route per workspace: test_participants_routes_workspace.py)
    from unittest.mock import patch

    import engagement_handler
    from shared import participants_access
    from shared.participants_access import WORKSPACE_PARTICIPANTS_ADMIN_ONLY
    from shared.workspace import WorkspaceContext
    editor = WorkspaceContext(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', role='editor', name='Team', slug='team',
                              platform_admin=False, sub=USER['sub'])
    for path in _paths(lambda_context):
        request = event('GET', path, claims=USER)
        request['headers']['X-Workspace-Id'] = editor.ws
        with patch.object(participants_access, 'request_workspace', return_value=editor):
            response = engagement_handler.lambda_handler(request, lambda_context)
        assert (response['statusCode'], json.loads(response['body']).get('error')) == (
            403, WORKSPACE_PARTICIPANTS_ADMIN_ONLY), path


@pytest.mark.usefixtures('world')
def test_the_gate_stays_after_the_flip(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    # (lifting it then would show every member of every workspace the deployment's people and emails)
    from shared import project_request_scope
    paths = _paths(lambda_context)
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    for path in paths:
        assert call(lambda_context, 'GET', path, claims=USER)[0] == 403, path


def _route(fn: ast.FunctionDef) -> str | None:
    for decorator in fn.decorator_list:
        if (isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute)
                and isinstance(decorator.func.value, ast.Name) and decorator.func.value.id == 'app'
                and decorator.args and isinstance(decorator.args[0], ast.Constant)):
            return f'{decorator.func.attr.upper()} {decorator.args[0].value}'
    return None


def _first_call(fn: ast.FunctionDef) -> str:
    body = fn.body[1:] if fn.body and isinstance(fn.body[0], ast.Expr) and isinstance(
        fn.body[0].value, ast.Constant) else fn.body
    statement = body[0]
    # (a bare call, or its result kept: ``scope = require_participants_reader(...)``, the scope the route acts in)
    called = statement.value if isinstance(statement, ast.Expr | ast.Assign) else None
    if isinstance(called, ast.Call) and isinstance(called.func, ast.Name):
        return called.func.id
    return ''


@pytest.mark.parametrize('module', sorted(READS))
def test_each_participants_read_is_gated_first_thing(module: str) -> None:
    functions = _module_functions(ast.parse((SHARED / module).read_text(encoding='utf-8')))
    routes = {route: fn for fn in functions.values() if (route := _route(fn)) is not None}
    assert {route: _first_call(routes[route]) for route in READS[module]} == dict.fromkeys(
        READS[module], 'require_participants_reader')


def test_the_participants_read_gate_is_an_admin_check() -> None:
    functions = _module_functions(ast.parse((SHARED / 'participants_access.py').read_text(encoding='utf-8')))
    assert _is_admin_check(functions['require_participants_reader'])


@pytest.mark.usefixtures('world')
def test_a_project_link_answers_its_view_to_an_administrator_only(lambda_context: Any) -> None:
    # (the project's view names every linked person's email: a read of the participants)
    from engagement_fixtures import OWNER
    person = ok(lambda_context, 'POST', '/participants/people', 201, body={'email': 'pat@example.com'})['person']
    admin = ok(lambda_context, 'POST', f'/participants/projects/{PROJECT}', body={'person_ids': [person['person_id']]})
    assert [p['email'] for p in admin['people']] == ['pat@example.com']
    owner = ok(lambda_context, 'POST', '/participants/projects/proj-private', claims=OWNER,
               body={'people': [{'email': 'quinn@example.com'}]})
    # (and never who was already a person: the email probes)
    assert owner == {'accepted': 1, 'rejected': []}


@pytest.mark.usefixtures('world')
def test_a_persons_edit_answers_the_stored_person_to_an_administrator_only(lambda_context: Any) -> None:
    # (round 1: the stored person, its email and notes, is a read of the participants)
    person = ok(lambda_context, 'POST', '/participants/people', 201,
                body={'email': 'pat@example.com', 'notes': 'Prefers mornings.'})['person']
    path = f"/participants/people/{person['person_id']}"
    admin = ok(lambda_context, 'PUT', path, body={'title': 'Engineer', 'company': 'Example Labs'})['person']
    assert (admin['email'], admin['notes'], admin['title']) == ('pat@example.com', 'Prefers mornings.', 'Engineer')
    # (and anyone else's edit by id is refused before anything is read or written: the email probes)
    status, answer = call(lambda_context, 'PUT', path, claims=USER, body={'company': 'Example Air'})
    assert (status, answer.get('error')) == (403, 'Admin access required')
    stored = ok(lambda_context, 'GET', path)['person']
    assert stored.get('company') == 'Example Labs'


@pytest.mark.usefixtures('world')
def test_a_lists_edit_answers_the_stored_list_to_an_administrator_only(lambda_context: Any) -> None:
    # (round 2: the stored list, its member count and who made it, is a read of the participants)
    made = ok(lambda_context, 'POST', '/participants/lists', 201,
              body={'name': 'Panel', 'kind': 'paid', 'description': 'Paid testers'})['list']
    path = f"/participants/lists/{made['list_id']}"
    admin = ok(lambda_context, 'PUT', path, body={'name': 'Panel A'})['list']
    assert (admin['name'], admin['description'], admin['member_count']) == ('Panel A', 'Paid testers', 0)
    # (anyone else's edit: of another's list, the unknown list's 404; of their own, only what they sent)
    assert call(lambda_context, 'PUT', path, claims=USER, body={'kind': 'beta'})[0] == 404
    mine = ok(lambda_context, 'POST', '/participants/lists', 201, claims=USER,
              body={'name': 'Mine', 'kind': 'paid'})['list']['list_id']
    user = ok(lambda_context, 'PUT', f'/participants/lists/{mine}', claims=USER, body={'kind': 'beta'})['list']
    assert user == {'list_id': mine, 'kind': 'beta'}
