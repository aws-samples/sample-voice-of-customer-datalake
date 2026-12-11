"""The public way into a workspace's boards, B3c-1 (7.514.00; shared/feature_boards_access.py ``scope_in``,
shared/workspace_routing.py ``route_workspace_slug``).

A workspace's public board page is visited by board-pool people, who are never its members, so the member header
(``X-Workspace-Id``, resolved by membership) answers them the one 404. The page names its workspace instead by its slug
in ``X-Board-Workspace``. The slug is only the key of the platform's own guard ``SLUG#{slug}`` / ``META``, whose
``workspace_id`` names the workspace, and the workspace must be ``active``. Each board is then judged by its audience,
as the deployment's are. A slug that routes nowhere (unknown, a deleted guard, a workspace being deleted, a slug of the
wrong shape) answers exactly as a board the visitor may not use: the one 404. An app-pool caller keeps the member path,
so the header is refused for it, as it is with ``X-Workspace-Id`` beside it. Since 7.557.00 (the owner's F3 (a)) a
visitor the audience admits files a request, +1s, edits their own request, and edits or removes their own +1 there, in
that workspace alone; every other route (a board admin's) is a 400, and nothing a visitor does seeds a workspace's
boards.
"""
from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import boto3
import pytest
from cross_workspace_worlds import _BOARD_IDS, A_MARK, B_MARK, WS_A, WS_B, engagement_world
from moto_helpers import invoke, rest_event

from shared.feature_boards_access import NOT_ON_PUBLIC_BOARD
from shared.feature_boards_store import BOARD_NOT_FOUND, board_key
from shared.ws_repo import WorkspaceScope

A_IDS, B_IDS = _BOARD_IDS['A'], _BOARD_IDS['B']
#: A's open board, made an ``anyone`` board here; A's other board keeps its ``company`` audience (A has no company
#: domains, so it admits no board-pool visitor).
OPEN_BOARD, HIDDEN_BOARD = A_IDS['board_ref'], A_IDS['empty_board']
OPEN_SLUG = OPEN_BOARD.replace('_', '-')
WS_DELETING = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DC'
#: An active workspace whose boards were never opened: it has none.
WS_EMPTY = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DE'
BOARD_ISSUER = 'https://cognito-idp.us-east-1.amazonaws.com/us-east-1_BoardPool1'
APP_ISSUER = 'https://cognito-idp.us-east-1.amazonaws.com/us-east-1_AppPool1'
VISITOR = {'sub': 'sub-visitor', 'iss': BOARD_ISSUER, 'email': 'visitor@elsewhere.example', 'email_verified': 'true'}
#: Ada, A's admin, signed in to the app.
APP_ADA = {'sub': 'sub-ada', 'cognito:username': 'ada', 'cognito:groups': '[admins, users]', 'iss': APP_ISSUER,
           'email': 'ada@example.com', 'email_verified': 'true'}


@pytest.fixture
def call(lambda_context: Any) -> Iterator[Any]:
    """The engagement world, A's guard ``acme`` and B's ``b-bikes``, a deleted guard naming A, a guard naming a
    workspace being deleted, and a guard naming no workspace id; ``call(method, path, headers=…)`` as a caller."""
    import engagement_handler

    with engagement_world(lambda_context):
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        workspaces, requests = resource.Table('workspaces'), resource.Table('requests')
        guards = (('acme', WS_A, {}), (f'{B_MARK}-bikes', WS_B, {}), ('acme-old', WS_A, {'deleted_at': 'x'}),
                  ('closing', WS_DELETING, {}), ('odd', 'not-a-workspace', {}), ('cedar', WS_EMPTY, {}),
                  # Guards no workspace may have, naming A: refused by the slug's shape before any read.
                  ('Acme', WS_A, {}), ('api', WS_A, {}), ('ac#me', WS_A, {}))
        for slug, ws, extra in guards:
            workspaces.put_item(Item={'pk': f'SLUG#{slug}', 'sk': 'META', 'workspace_id': ws, 'created_at': 'x',
                                      **extra})
        workspaces.put_item(Item={'pk': f'WS#{WS_DELETING}', 'sk': 'META', 'status': 'deleting', 'slug': 'closing'})
        workspaces.put_item(Item={'pk': f'WS#{WS_EMPTY}', 'sk': 'META', 'status': 'active', 'slug': 'cedar'})
        # A's open board and B's are anyone boards, so only the workspace can hide one from a visitor.
        for board, ws in ((OPEN_BOARD, WS_A), (B_IDS['board_ref'], WS_B)):
            requests.update_item(Key=board_key(board, workspace=WorkspaceScope(ws)),
                                 UpdateExpression='SET audience = :anyone',
                                 ExpressionAttributeValues={':anyone': {'mode': 'anyone'}})

        def run(method: str, path: str, *, headers: dict[str, str], caller: dict = VISITOR,
                query: dict[str, str] | None = None, body: dict | None = None) -> tuple[int, Any]:
            event = rest_event(method, path, claims=caller, body=body)
            event['queryStringParameters'] = query
            event['headers'].update(headers)
            return invoke(engagement_handler, event, lambda_context)

        yield run


def _in(slug: str) -> dict[str, str]:
    return {'X-Board-Workspace': slug}


def test_a_visitor_opens_a_workspaces_open_board_by_its_slug(call):
    """The board, its requests and one request are A's own (A's mark), never the deployment's under the same ids."""
    status, listed = call('GET', '/feature-requests/boards', headers=_in('acme'))
    assert status == 200
    assert [board['board_id'] for board in listed['boards']] == [OPEN_BOARD]
    assert listed['boards'][0]['name'] == f'{A_MARK} roadmap'
    status, board = call('GET', f'/feature-requests/boards/{OPEN_SLUG}', headers=_in('acme'))
    assert (status, board['board']['name']) == (200, f'{A_MARK} roadmap')
    assert board['board']['share_url'] == f'https://voc.example.com/board/acme/{OPEN_SLUG}'  # 7.515.00: its own page
    status, requests = call('GET', '/feature-requests', headers=_in('acme'), query={'board': OPEN_SLUG})
    assert status == 200
    assert [request['title'] for request in requests['requests']] == [f'{A_MARK} offline mode']
    status, request = call('GET', f"/feature-requests/{A_IDS['request_id']}", headers=_in('acme'))
    assert (status, request['request']['title']) == (200, f'{A_MARK} offline mode')


def test_without_the_header_the_same_visitor_reads_the_deployments_boards_as_before(call):
    status, board = call('GET', f'/feature-requests/boards/{OPEN_SLUG}', headers={})
    assert status == 404  # the deployment's board of that slug is a company board: hidden from the visitor
    assert board['error'] == BOARD_NOT_FOUND


@pytest.mark.parametrize('slug', ['nobody-here', 'acme-old', 'closing', 'odd', 'Acme', 'api', 'ac#me', ''],
                         ids=['unknown', 'deleted-guard', 'deleting', 'not-a-workspace-id', 'upper', 'platform',
                              'hash', 'empty'])
def test_a_slug_that_routes_nowhere_answers_as_a_hidden_board(call, slug):
    """The one 404: the same status and body as A's hidden board, on the listing and on a board."""
    hidden = call('GET', f"/feature-requests/boards/{HIDDEN_BOARD}", headers=_in('acme'))
    assert hidden == (404, {'success': False, 'error': BOARD_NOT_FOUND})
    assert call('GET', f'/feature-requests/boards/{OPEN_SLUG}', headers=_in(slug)) == hidden
    assert call('GET', '/feature-requests/boards', headers=_in(slug)) == hidden


def test_another_workspaces_board_or_request_is_never_reached_through_a_slug(call):
    """B's ids through A's slug, and A's through B's: the one 404, though each board admits anyone (each
    workspace's rows are its own); through B's slug B's open board answers."""
    assert call('GET', f"/feature-requests/boards/{B_IDS['board_ref']}", headers=_in('acme'))[0] == 404
    assert call('GET', f"/feature-requests/{B_IDS['request_id']}", headers=_in('acme'))[0] == 404
    assert call('GET', f'/feature-requests/boards/{OPEN_SLUG}', headers=_in(f'{B_MARK}-bikes'))[0] == 404
    status, board = call('GET', f"/feature-requests/boards/{B_IDS['board_ref']}", headers=_in(f'{B_MARK}-bikes'))
    assert (status, board.get('board', {}).get('name')) == (200, f'{B_MARK} roadmap'), board


@pytest.mark.parametrize('headers', [_in('acme'), {**_in('acme'), 'X-Workspace-Id': WS_A}],
                         ids=['app-pool', 'app-pool-both-headers'])
def test_an_app_pool_caller_keeps_the_member_path(call, headers):
    """Ada is A's admin, but the public header is the board pool's only: the one 404; she opens A by membership."""
    assert call('GET', f'/feature-requests/boards/{OPEN_SLUG}', headers=headers, caller=APP_ADA) == (
        404, {'success': False, 'error': BOARD_NOT_FOUND})
    status, board = call('GET', f'/feature-requests/boards/{OPEN_SLUG}', headers={'X-Workspace-Id': WS_A},
                         caller=APP_ADA)
    assert (status, board['board']['name']) == (200, f'{A_MARK} roadmap')


def test_a_visitor_naming_both_headers_gets_the_member_paths_404(call):
    """A visitor is no member: the member header's one 404 comes first, as without the public header."""
    member_only = call('GET', f'/feature-requests/boards/{OPEN_SLUG}', headers={'X-Workspace-Id': WS_A})
    assert member_only[0] == 404
    assert call('GET', f'/feature-requests/boards/{OPEN_SLUG}',
                headers={**_in('acme'), 'X-Workspace-Id': WS_A}) == member_only


#: A board admin's writes, each on A's rows: no board-pool caller is a board admin, so a public board page makes none
#: (7.557.00: the routes that do not opt in to ``public_write``).
ADMIN_WRITES = (
    pytest.param('PUT', f'/feature-requests/boards/{OPEN_SLUG}', {'name': 'Mine'}, id='board-edit'),
    pytest.param('POST', '/feature-requests/boards', {'name': 'Mine', 'template': 'blank'}, id='board-create'),
    pytest.param('DELETE', f"/feature-requests/boards/{A_IDS['empty_board']}", None, id='board-delete'),
    pytest.param('PUT', f"/feature-requests/{A_IDS['request_id']}/status", {'status': 'done'}, id='request-status'),
    pytest.param('DELETE', f"/feature-requests/{A_IDS['request_id']}", None, id='request-delete'),
    pytest.param('POST', '/feature-requests/insights/enrich', {}, id='enrich'),
)
#: Rhea, who filed A's request and its +1, signed in to the board pool (never A's member).
REPORTER = {**VISITOR, 'sub': 'sub-rhea', 'email': 'rhea@example.com'}
REQUEST, SUPPORT = f"/feature-requests/{A_IDS['request_id']}", f"/supports/{A_IDS['support_id']}"


def _every_row() -> list[dict[str, Any]]:
    """Every row of the boards' two tables (the requests and the participants), in key order."""
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    rows = [{'table': table, **item} for table in ('requests', 'participants')
            for item in resource.Table(table).scan()['Items']]
    return sorted(rows, key=lambda row: (row['table'], str(row['pk']), str(row['sk'])))


@pytest.mark.parametrize(('method', 'path', 'body'), ADMIN_WRITES)
def test_no_admin_write_is_made_from_a_public_board_page_and_it_changes_nothing(call, method, path, body):
    """A board admin's route on a workspace's public page is the 400 (no board-pool caller is a board admin); no row of
    either table, in any place, changes (the whole tables compared, not only A's)."""
    before = _every_row()
    status, answer = call(method, path, headers=_in('acme'), body=body, caller=REPORTER)
    assert (status, answer['error'], answer.get('code')) == (400, NOT_ON_PUBLIC_BOARD, 'not_on_public_board')
    assert _every_row() == before


def _outside(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The rows of every place but A (the deployment's and B's), with A's slug guard in neither table."""
    return [row for row in rows if not str(row['pk']).startswith(f'WS#{WS_A}#')]


def test_an_admitted_visitor_files_and_plus_ones_on_a_workspaces_open_board_in_it_alone(call, monkeypatch):
    """7.557.00, the owner's F3 (a): on A's open board (an ``anyone`` board) a visitor files a request and +1s A's
    request through A's slug. Both are A's own, keyed in A and recording the visitor as their actor (D4: the reporter's
    and the supporter's address and name, from the board pool), archived in A and enriched naming A, as a member's
    (``archive_*`` and ``queue_if_stale`` given A's scope); the anyone board's daily caps count in A (``RATE#…`` in A's
    partition); no row of any other place changes."""
    from unittest.mock import MagicMock

    from shared import feature_requests_routes as routes

    doubles = {name: MagicMock(name=name) for name in ('archive_request', 'archive_support', 'queue_if_stale')}
    for name, double in doubles.items():
        monkeypatch.setattr(routes, name, double)
    before = _outside(_every_row())
    body = {'board': OPEN_SLUG, 'title': 'Dark mode', 'description': 'Please', 'name': 'Sam'}
    status, created = call('POST', '/feature-requests', headers=_in('acme'), body=body)
    assert status == 201, created
    filed = created['request']['request_id']
    status, read = call('GET', f'/feature-requests/{filed}', headers=_in('acme'))
    assert (status, read['request']['title']) == (200, 'Dark mode')
    status, supported = call('POST', f"{REQUEST}/supports", headers=_in('acme'), body={'name': 'Sam'})
    assert status == 201, supported
    rows = _every_row()
    assert _outside(rows) == before
    mine = [row for row in rows if row.get('request_id') == filed and row['table'] == 'requests']
    assert {row.get('reporter_email') for row in mine if 'reporter_email' in row} == {VISITOR['email']}
    supports = [row for row in rows if row.get('request_id') == A_IDS['request_id'] and row.get('email')]
    assert VISITOR['email'] in {row['email'] for row in supports}
    rates = [row for row in rows if 'RATE#' in str(row['pk'])]
    assert rates
    assert all(str(row['pk']).startswith(f'WS#{WS_A}#RATE#') for row in rates)
    assert {name: double.call_args.args[1] for name, double in doubles.items()} == dict.fromkeys(
        doubles, WorkspaceScope(WS_A))


def test_the_reporter_edits_and_removes_her_own_on_the_public_page(call):
    """Rhea, who filed A's request and its +1 (on the deployment's boards before a migration moved them, say), edits
    the request and her +1 and removes the +1 there, as the deployment's boards allow her; another visitor may do none
    of it."""
    assert call('PUT', REQUEST, headers=_in('acme'), body={'title': 'Renamed'})[0] == 403
    assert call('PUT', f'{REQUEST}{SUPPORT}', headers=_in('acme'), body={'name': 'Sam'})[0] == 403
    assert call('DELETE', f'{REQUEST}{SUPPORT}', headers=_in('acme'))[0] == 403
    status, edited = call('PUT', REQUEST, headers=_in('acme'), body={'title': 'Renamed'}, caller=REPORTER)
    assert (status, edited['request']['title']) == (200, 'Renamed')
    assert call('PUT', f'{REQUEST}{SUPPORT}', headers=_in('acme'), body={'name': 'Rhea'}, caller=REPORTER)[0] == 200
    assert call('DELETE', f'{REQUEST}{SUPPORT}', headers=_in('acme'), caller=REPORTER)[0] == 200


def test_a_visitors_write_reaches_no_other_workspace_and_no_board_its_audience_hides(call):
    """Each of the five writes with B's board or request through A's slug, and a new request on A's company board (no
    company domains, so it admits no visitor) or through a slug that routes nowhere: the one 404, the very answer of
    a hidden board, nothing written anywhere. The workspace is the slug's alone, never ``X-Workspace-Id``'s: a visitor
    naming both gets the member path's 404, and an app-pool caller the page's."""
    before = _every_row()
    hidden = (404, {'success': False, 'error': BOARD_NOT_FOUND})
    b_request = f"/feature-requests/{B_IDS['request_id']}"
    b_support = f"{b_request}/supports/{B_IDS['support_id']}"
    new = {'title': 'Dark mode', 'description': 'Please'}
    assert call('POST', '/feature-requests', headers=_in('acme'), body={**new, 'board': B_IDS['board_ref']}) == hidden
    assert call('POST', '/feature-requests', headers=_in('acme'), body={**new, 'board': HIDDEN_BOARD}) == hidden
    assert call('POST', '/feature-requests', headers=_in('nobody-here'), body={**new, 'board': OPEN_SLUG}) == hidden
    for method, path, body in (('POST', f'{b_request}/supports', {}), ('PUT', b_request, {'title': 'Renamed'}),
                               ('PUT', b_support, {'name': 'Rhea'}), ('DELETE', b_support, None)):
        status, answer = call(method, path, headers=_in('acme'), body=body, caller=REPORTER)
        assert (method, path, status) == (method, path, 404)
        assert answer['success'] is False
    both = {**_in('acme'), 'X-Workspace-Id': WS_A}
    assert call('POST', '/feature-requests', headers=both, body={**new, 'board': OPEN_SLUG})[0] == 404
    assert call('POST', '/feature-requests', headers=_in('acme'), body={**new, 'board': OPEN_SLUG},
                caller=APP_ADA) == hidden
    assert _every_row() == before


def test_a_paused_board_takes_no_visitors_write(call):
    """A board's pause holds on its public page as on the deployment's: a new request, a +1 or an edit is the 409."""
    requests = boto3.resource('dynamodb', region_name='us-east-1').Table('requests')
    requests.update_item(Key=board_key(OPEN_BOARD, workspace=WorkspaceScope(WS_A)), UpdateExpression='SET paused = :yes',
                         ExpressionAttributeValues={':yes': True})
    before = _every_row()
    new = {'board': OPEN_SLUG, 'title': 'Dark mode', 'description': 'Please'}
    assert call('POST', '/feature-requests', headers=_in('acme'), body=new)[0] == 409
    assert call('POST', f'{REQUEST}/supports', headers=_in('acme'), body={})[0] == 409
    assert call('PUT', REQUEST, headers=_in('acme'), body={'title': 'Renamed'}, caller=REPORTER)[0] == 409
    assert _every_row() == before


def test_the_search_and_the_insights_read_the_slugs_workspace_alone(call):
    """The two reads every board route module serves: A's open board's request, never the deployment's or B's."""
    status, found = call('GET', '/feature-requests/search', headers=_in('acme'))
    assert status == 200
    assert [item.get('title') for item in found['items']] == [f'{A_MARK} offline mode']
    status, insights = call('GET', '/feature-requests/insights', headers=_in('acme'), query={'board': OPEN_SLUG})
    assert (status, insights['board']['label']) == (200, f'{A_MARK} roadmap')
    assert call('GET', '/feature-requests/search', headers=_in('nobody-here')) == (
        404, {'success': False, 'error': BOARD_NOT_FOUND})


def test_the_sign_up_triggers_guard_read_is_the_public_pages():
    """The PreSignUp trigger spells the guard's projection and the slug rule for its stdlib bundle (7.513.00): the
    router's own, so a sign-up and the page it came from resolve a slug alike."""
    from auth import board_triggers
    from shared import workspace_ids
    from shared.ws_repo import SLUG_GUARD_READ_ATTRIBUTES

    assert board_triggers.SLUG_GUARD_ATTRIBUTES == SLUG_GUARD_READ_ATTRIBUTES
    assert board_triggers.WORKSPACE_SLUG_RE.pattern == workspace_ids.WORKSPACE_SLUG.pattern
    assert board_triggers.PLATFORM_SLUGS == workspace_ids.PLATFORM_SLUGS


def test_promote_refuses_the_public_header_as_it_refuses_the_member_one(call):
    """Promote still acts only on the deployment's requests: the public header is its 400 (the one a member header to
    default gets), never the deployment's run, for the deployment's admin too."""
    from shared.feature_boards_access import NOT_IN_WORKSPACE_YET

    status, body = call('POST', f"/feature-requests/{A_IDS['request_id']}/promote", headers=_in('acme'),
                        body={'project_id': 'proj_1'}, caller=APP_ADA)
    assert (status, body['error']) == (400, NOT_IN_WORKSPACE_YET)


def test_a_visitors_read_never_seeds_a_workspaces_boards(call):
    """A non-member's call writes nothing there: no board, so the listing is empty and the default board is the one
    404; the workspace's partition stays empty (no Sales board, slug guard, seeded marker or audience row)."""
    assert call('GET', '/feature-requests/boards', headers=_in('cedar')) == (200, {'boards': [], 'viewer': {
        'email': VISITOR['email'], 'name': '', 'is_admin': False, 'pool': 'board'}})
    assert call('GET', '/feature-requests', headers=_in('cedar'))[0] == 404
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    written = [item for table in ('requests', 'participants') for item in resource.Table(table).scan()['Items']
               if str(item['pk']).startswith(f'WS#{WS_EMPTY}#')]
    assert written == []


@pytest.mark.parametrize(('slug', 'link'), [('acme', 'https://voc.example.com/board/acme'), ('login', ''), ('', '')],
                         ids=['a-workspace', 'slugged-login', 'no-slug'])
def test_a_workspace_slugged_like_the_sign_in_gets_no_share_link(monkeypatch, slug, link):
    """``/board/login/…`` is the SPA's sign-in, which would read a link there as the deployment's board of that slug
    (7.515.00): such a workspace's boards share none, as a workspace scope with no slug; the deployment's as before."""
    from shared.engagement_identity import BoardViewer
    from shared.feature_boards_access import BoardScope, share_base

    def scope(workspace: WorkspaceScope | None, workspace_slug: str) -> BoardScope:
        viewer = BoardViewer(email='visitor@elsewhere.example', name='', pool='board', is_admin=False, subject='s')
        return BoardScope(viewer, None, lambda: None, list, workspace, workspace_slug=workspace_slug)

    monkeypatch.setenv('FRONTEND_URL', 'https://voc.example.com')
    assert share_base(scope(WorkspaceScope(WS_A), slug)) == link
    assert share_base(scope(None, '')) == 'https://voc.example.com/board'



def test_a_route_that_does_not_say_it_is_a_public_read_is_refused_there(call, monkeypatch):
    """7.536.00: a public board page may make only the calls whose route says it is a public read
    (``_scope(public_read=True)``, the six board reads); any other route, a GET added later that writes included, is the
    400 there, default deny. Shown on the board listing made to behave as a route that did not opt in."""
    from shared import feature_boards_access, feature_boards_routes

    assert call('GET', '/feature-requests/boards', headers=_in('acme'))[0] == 200
    plain = feature_boards_access.scope_in
    monkeypatch.setattr(feature_boards_routes, 'scope_in', lambda event, context, **_: plain(event, context))
    status, body = call('GET', '/feature-requests/boards', headers=_in('acme'))
    assert (status, body['error']) == (400, NOT_ON_PUBLIC_BOARD)
    # the deployment's page and a member are untouched by it
    assert call('GET', '/feature-requests/boards', headers={})[0] == 200


#: The verbs a route decorator of the resolver names (``@app.get('/…')``).
_ROUTE_VERBS = frozenset({'get', 'post', 'put', 'delete', 'patch', 'route'})
_Function = ast.FunctionDef | ast.AsyncFunctionDef


def _own_calls(body: list[ast.stmt]) -> Iterator[ast.Call]:
    """The calls in ``body`` (a function's, or a module's with its classes'), never in a function defined inside it
    (that one is judged itself)."""
    stack: list[ast.AST] = [*body]
    while stack:
        node = stack.pop()
        if isinstance(node, _Function):
            continue
        if isinstance(node, ast.Call):
            yield node
        stack.extend(ast.iter_child_nodes(node))


def _routes_of(function: _Function) -> list[tuple[str, str]]:
    return [(decorator.func.attr, ast.literal_eval(decorator.args[0])) for decorator in function.decorator_list
            if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute)
            and decorator.func.attr in _ROUTE_VERBS and decorator.args]


#: The two opt-ins a route of a public board page names (shared/feature_boards_access.py ``scope_in``): a public read
#: (7.536.00) and, since 7.557.00, a visitor's write.
PUBLIC_READ, PUBLIC_WRITE = 'public_read', 'public_write'


def _closed_parameters(function: _Function, keyword: str = PUBLIC_READ) -> set[str]:
    """``{keyword}`` when ``function`` has a keyword-only ``keyword`` parameter defaulting to nothing or to the
    literal ``False``, else nothing: handing that one on opts nothing in unless the caller names it. Never another
    parameter (``public_read=write`` opts in every write), a ``True`` default (it opts in every call naming none), or a
    positional one (a bare ``_helper(True)`` shows no keyword)."""
    args = function.args
    return {arg.arg for arg, default in zip(args.kwonlyargs, args.kw_defaults, strict=True)
            if arg.arg == keyword
            and (default is None or (isinstance(default, ast.Constant) and default.value is False))}


#: The functions that take the opt-ins: a ``**`` mapping handed to one of them may hold one.
_SCOPE_FUNCTIONS = frozenset({'scope_in', '_scope', '_page_scope'})


def _called(call: ast.Call) -> str:
    return call.func.id if isinstance(call.func, ast.Name) else call.func.attr if isinstance(
        call.func, ast.Attribute) else ''


def _opts_in(call: ast.Call, handed_on: set[str], keyword_name: str = PUBLIC_READ) -> bool:
    """A call that opts in: it passes ``keyword_name`` anything but the literal ``False`` or a parameter in
    ``handed_on``, or hands a scope function a ``**`` mapping (which may hold it)."""
    for keyword in call.keywords:
        if keyword.arg is None and _called(call) in _SCOPE_FUNCTIONS:
            return True
        value = keyword.value
        if keyword.arg == keyword_name and not ((isinstance(value, ast.Constant) and value.value is False)
                                                or (isinstance(value, ast.Name) and value.id in handed_on)):
            return True
    return False


def _public_read_opt_ins(source: str, keyword: str = PUBLIC_READ) -> tuple[list[tuple[str, str]], list[str]]:
    """``(the routes that opt in, the places that opt in but are no route)`` of a module's ``source``, for one opt-in
    (``keyword``: ``public_read``, or ``public_write``). A call opts in when it passes ``keyword`` anything but the
    literal ``False`` (``_scope(public_read=True)``, a direct ``scope_in(…, public_read=True)``, a variable) or a ``**``
    mapping, whatever it calls. A function that is no route and only hands on its own ``keyword`` parameter, defaulting
    to nothing or ``False`` (the modules' ``_scope``, ``scope_in`` itself), opts nothing in; any other opt-in outside a
    route is named (a function by its name, a module or class level call, a ``partial`` say, as ``<module>``), so a
    helper a route calls cannot carry one past this test."""
    tree = ast.parse(source)
    routes: list[tuple[str, str]] = []
    strays = ['<module>'] if any(_opts_in(call, set(), keyword) for call in _own_calls(tree.body)) else []
    for function in ast.walk(tree):
        if not isinstance(function, _Function):
            continue
        here = _routes_of(function)
        handed_on = set() if here else _closed_parameters(function, keyword)
        if any(_opts_in(call, handed_on, keyword) for call in _own_calls(function.body)):
            if here:
                routes += here
            else:
                strays.append(function.name)
    return routes, strays


def _board_modules() -> list[Path]:
    """Every production module that can reach a board scope: shared/feature_boards_access.py, each module naming it
    (the four route modules today; a new one tomorrow), and each module naming one of those that passes
    ``public_read`` (one that takes a route module's ``_scope``). A module naming the access module only in prose
    (shared/request_workspace.py, imported everywhere) passes none, so its importers are not read."""
    lambda_root = Path(__file__).resolve().parents[2]
    sources = {path: path.read_text(encoding='utf-8') for path in sorted(lambda_root.rglob('*.py'))
               if 'test' not in path.relative_to(lambda_root).parts[:-1] and not path.name.startswith('test_')}
    first = {path for path, text in sources.items()
             if path.name == 'feature_boards_access.py' or 'feature_boards_access' in text}
    stems = {path.stem for path in first if 'public_read=' in sources[path] or 'public_write=' in sources[path]}
    return sorted(first | {path for path, text in sources.items() if any(stem in text for stem in stems)})


def test_the_six_board_reads_are_the_routes_that_opt_in():
    """The routes that say they are a public read are exactly the six board reads (the listing, a board, the requests,
    one request, the search, the insights), each a GET, in every module that can reach a board scope; no write and no
    helper opts in."""
    routes: list[tuple[str, str]] = []
    strays: dict[str, list[str]] = {}
    modules = _board_modules()
    for path in modules:
        found, stray = _public_read_opt_ins(path.read_text(encoding='utf-8'))
        routes += found
        if stray:
            strays[path.name] = stray
    assert {path.name for path in modules} >= {
        'feature_boards_access.py', 'feature_boards_routes.py', 'feature_requests_routes.py',
        'feature_requests_insights_routes.py', 'feature_requests_search_routes.py'}
    assert strays == {}
    assert sorted(routes) == sorted([
        ('get', '/feature-requests/boards'), ('get', '/feature-requests/boards/<board_ref>'),
        ('get', '/feature-requests'), ('get', '/feature-requests/<request_id>'),
        ('get', '/feature-requests/search'), ('get', '/feature-requests/insights')])


def test_the_visitors_five_writes_are_the_routes_that_opt_in_to_write():
    """7.557.00 (the owner's F3 (a)): the routes that say a public board page's visitor may write are exactly a new
    request, the edit of one's own, a +1, and the edit and removal of one's own +1, in every module that can reach a
    board scope; no admin route (a status, a delete, a board's settings, Promote, the enrich) and no helper opts in."""
    routes: list[tuple[str, str]] = []
    strays: dict[str, list[str]] = {}
    for path in _board_modules():
        found, stray = _public_read_opt_ins(path.read_text(encoding='utf-8'), PUBLIC_WRITE)
        routes += found
        if stray:
            strays[path.name] = stray
    assert strays == {}
    assert sorted(routes) == sorted([
        ('post', '/feature-requests'), ('put', '/feature-requests/<request_id>'),
        ('post', '/feature-requests/<request_id>/supports'),
        ('put', '/feature-requests/<request_id>/supports/<support_id>'),
        ('delete', '/feature-requests/<request_id>/supports/<support_id>')])


@pytest.mark.parametrize(('source', 'routes', 'strays'), [
    ("@app.post('/a')\ndef a():\n    return _scope(write=True, public_write=True)\n", [('post', '/a')], []),
    ("@app.post('/a')\ndef a():\n    return _scope(write=True, public_read=True)\n", [], []),
    ('def _scope(*, write=False, public_write=False):\n    return scope_in(event, context, public_write=public_write)\n',
     [], []),
    ('def _scope(*, write=False, public_read=False):\n    return scope_in(event, context, public_write=public_read)\n',
     [], ['_scope']),
    ('def _helper():\n    return scope_in(event, context, public_write=True)\n', [], ['_helper']),
], ids=['a-write-opting-in', 'a-read-opt-in-is-no-write', 'the-write-pass-on-helper', 'the-read-flag-handed-on-as-write',
        'a-write-helper'])
def test_the_opt_in_reader_tells_a_write_from_a_read(source, routes, strays):
    assert _public_read_opt_ins(source, PUBLIC_WRITE) == (routes, strays)


_PASS_ON = '''
def _scope(*, write=False, public_read=False):
    return scope_in(event, context, public_read=public_read)
'''
_OPEN_DEFAULT = '''
def _public(*, public_read=True):
    return scope_in(event, context, public_read=public_read)
'''
_NESTED = '''
@app.get('/a')
def a():
    def inner():
        return _scope(public_read=True)
    return inner()
'''
_CLASS_LEVEL = '''
class Pages:
    read = staticmethod(partial(scope_in, public_read=True))
'''


@pytest.mark.parametrize(('source', 'routes', 'strays'), [
    ("@app.get('/a')\ndef a():\n    return _scope(public_read=True)\n", [('get', '/a')], []),
    ("@app.get('/a')\ndef a():\n    return scope_in(event, context, public_read=True)\n", [('get', '/a')], []),
    ("@app.post('/a')\ndef a():\n    return board.scope_in(event, context, public_read=flag)\n", [('post', '/a')], []),
    ("@app.get('/a')\ndef a(public_read):\n    return _scope(public_read=public_read)\n", [('get', '/a')], []),
    ("@app.get('/a')\ndef a():\n    return _scope(public_read=False)\n", [], []),
    ("@app.get('/a')\ndef a():\n    return _scope(write=True)\n", [], []),
    (_PASS_ON, [], []),
    ("def _helper():\n    return scope_in(event, context, public_read=True)\n", [], ['_helper']),
    (_NESTED, [], ['inner']),
    (_OPEN_DEFAULT, [], ['_public']),
    ('def _h(public_read=False):\n    return scope_in(event, context, public_read=public_read)\n', [], ['_h']),
    ('def _scope(*, write=False):\n    return scope_in(event, context, public_read=write)\n', [], ['_scope']),
    ('_public = partial(scope_in, public_read=True)\n', [], ['<module>']),
    (_CLASS_LEVEL, [], ['<module>']),
    ("@app.get('/a')\ndef a():\n    return _scope(**options)\n", [('get', '/a')], []),
    ('def _helper(options):\n    return scope_in(event, context, **options)\n', [], ['_helper']),
    ('def _helper(options):\n    return describe(**options)\n', [], []),
], ids=['through-_scope', 'scope_in-direct', 'a-variable-on-a-write', 'a-route-passing-its-own-parameter',
        'an-explicit-false', 'no-keyword', 'the-pass-on-helper', 'a-helper', 'a-nested-function',
        'a-pass-on-defaulting-to-true', 'a-positional-pass-on', 'another-parameter-handed-on',
        'a-module-level-partial', 'a-class-level-partial', 'a-route-unpacking-a-mapping',
        'a-helper-unpacking-into-scope_in', 'unpacking-into-another-function'])
def test_the_opt_in_reader_sees_every_way_to_opt_in(source, routes, strays):
    assert _public_read_opt_ins(source) == (routes, strays)
