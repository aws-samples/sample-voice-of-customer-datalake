"""The public way into a workspace's boards, B3c-1 (7.514.00; shared/feature_boards_access.py ``scope_in``,
shared/workspace_routing.py ``route_workspace_slug``).

A workspace's public board page is visited by board-pool people, who are never its members, so the member header
(``X-Workspace-Id``, resolved by membership) answers them the one 404. The page names its workspace instead by its slug
in ``X-Board-Workspace``. The slug is only the key of the platform's own guard ``SLUG#{slug}`` / ``META``, whose
``workspace_id`` names the workspace, and the workspace must be ``active``. Each board is then judged by its audience,
as the deployment's are. A slug that routes nowhere (unknown, a deleted guard, a workspace being deleted, a slug of the
wrong shape) answers exactly as a board the visitor may not use: the one 404. An app-pool caller keeps the member path,
so the header is refused for it, as it is with ``X-Workspace-Id`` beside it. The page reads only until the owner's F3
(every write a 400), and a visitor's read never seeds a workspace's boards.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from cross_workspace_worlds import _BOARD_IDS, A_MARK, B_MARK, WS_A, WS_B, engagement_world
from moto_helpers import invoke, rest_event

from shared.feature_boards_access import NOT_ON_PUBLIC_BOARD_YET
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
    assert (status, board['board']['name']) == (200, f'{B_MARK} roadmap')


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


#: Every write a board-pool caller could make: a new request or +1, and the reporter's own edits and removal (Rhea's,
#: on A's request), then the admin writes (none is hers to make anyway).
PUBLIC_WRITES = (
    pytest.param('POST', '/feature-requests', {'board': OPEN_SLUG, 'title': 'Dark mode', 'description': 'P'}, id='new'),
    pytest.param('POST', f"/feature-requests/{A_IDS['request_id']}/supports", {}, id='plus-one'),
    pytest.param('PUT', f"/feature-requests/{A_IDS['request_id']}", {'title': 'Renamed'}, id='own-request-edit'),
    pytest.param('PUT', f"/feature-requests/{A_IDS['request_id']}/supports/{A_IDS['support_id']}", {}, id='own-plus-one-edit'),
    pytest.param('DELETE', f"/feature-requests/{A_IDS['request_id']}/supports/{A_IDS['support_id']}", None,
                 id='own-plus-one-delete'),
    pytest.param('PUT', f'/feature-requests/boards/{OPEN_SLUG}', {'name': 'Mine'}, id='board-edit'),
    pytest.param('POST', '/feature-requests/boards', {'name': 'Mine', 'template': 'blank'}, id='board-create'),
)
#: Rhea, who filed A's request and its +1, signed in to the board pool (never A's member).
REPORTER = {**VISITOR, 'sub': 'sub-rhea', 'email': 'rhea@example.com'}


def _every_row() -> list[dict[str, Any]]:
    """Every row of the boards' two tables (the requests and the participants), in key order."""
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    rows = [{'table': table, **item} for table in ('requests', 'participants')
            for item in resource.Table(table).scan()['Items']]
    return sorted(rows, key=lambda row: (row['table'], str(row['pk']), str(row['sk'])))


@pytest.mark.parametrize(('method', 'path', 'body'), PUBLIC_WRITES)
def test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing(call, method, path, body):
    """Reads only: the reporter's own edits too, which the deployment's boards allow her; no row of either table, in
    any place, changes (7.520.00: the whole tables compared, not only A's request)."""
    before = _every_row()
    status, answer = call(method, path, headers=_in('acme'), body=body, caller=REPORTER)
    assert (status, answer['error']) == (400, NOT_ON_PUBLIC_BOARD_YET)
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
    assert (status, body['error']) == (400, NOT_ON_PUBLIC_BOARD_YET)
    # the deployment's page and a member are untouched by it
    assert call('GET', '/feature-requests/boards', headers={})[0] == 200


def test_the_six_board_reads_are_the_routes_that_opt_in():
    """The routes that say they are a public read are exactly the six board reads (the listing, a board, the requests,
    one request, the search, the insights), each a GET; no write passes ``public_read``."""
    import ast
    import importlib
    import inspect

    opted = {}
    for name in ('feature_boards_routes', 'feature_requests_routes', 'feature_requests_insights_routes',
                 'feature_requests_search_routes'):
        module = importlib.import_module(f'shared.{name}')
        tree = ast.parse(inspect.getsource(module))
        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef):
                continue
            calls = [call for call in ast.walk(node) if isinstance(call, ast.Call)
                     and getattr(call.func, 'id', '') == '_scope'
                     and any(keyword.arg == 'public_read' for keyword in call.keywords)]
            if calls:
                routes = [(decorator.func.attr, ast.literal_eval(decorator.args[0]))
                          for decorator in node.decorator_list
                          if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute)
                          and decorator.func.attr in {'get', 'post', 'put', 'delete', 'patch', 'route'}]
                opted[node.name] = routes
    assert sorted(route for routes in opted.values() for route in routes) == sorted([
        ('get', '/feature-requests/boards'), ('get', '/feature-requests/boards/<board_ref>'),
        ('get', '/feature-requests'), ('get', '/feature-requests/<request_id>'),
        ('get', '/feature-requests/search'), ('get', '/feature-requests/insights')])
