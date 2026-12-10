"""M3's freeze on the users API and the MCP credentials (M3-2, 7.551.00).

The members (Cognito's groups and accounts become default's ``MEMBER#`` rows) and the MCP tokens and grants
(rewritten at M3 with default's ``workspace``) are families the migration copies (docs/multi-workspace.md). Under the
freeze, a write that creates or raises access is refused: a new user, a group change (a promotion and a demotion
alike: the verify counts people per role, so a swap would pass unseen), an edit of the attributes the member pass
copies, an enable, the category access, the flags and way of working, a token's mint and an OAuth consent outside a
workspace, and the OAuth register and token exchange whatever the header. What removes access goes on (a disable or a
delete takes effect at the next sign-in; a token's revoke, a grant's revoke, the OAuth revoke), and so does a
password reset. Each route is pinned below; the refusals are answered before the route runs (no AWS call).
"""
from __future__ import annotations

import json
from typing import Any

import pytest
from moto_helpers import rest_event

from shared import deployment_freeze_routes as routes_table
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import MOVING

frozen = freeze_fixtures.frozen
freeze = freeze_fixtures.freeze

ADMIN = {'sub': 'sub-dan', 'cognito:username': 'dan', 'cognito:groups': '[admins, users]'}
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'

#: Refused under the freeze, by the handler that serves each (their path parameters filled in).
REFUSED: tuple[tuple[str, str, str], ...] = (
    ('users_handler', 'POST', '/users'),
    ('users_handler', 'PUT', '/users/ada'),
    ('users_handler', 'PUT', '/users/ada/group'),
    ('users_handler', 'PUT', '/users/ada/enable'),
    ('users_handler', 'PUT', '/users/ada/category-access'),
    ('users_handler', 'PUT', '/users/ada/flags'),
    ('users_handler', 'PUT', '/users/me/ai-mode'),
    ('mcp_tokens_handler', 'POST', '/connect/tokens'),
    ('mcp_tokens_handler', 'POST', '/connect/oauth/consent'),
    ('mcp_tokens_handler', 'POST', '/oauth/register'),
    ('mcp_tokens_handler', 'POST', '/oauth/token'),
)
#: Refused with a header too: the OAuth facade's writes are no workspace's.
REFUSED_WITH_A_HEADER = (('mcp_tokens_handler', 'POST', '/oauth/register'),
                         ('mcp_tokens_handler', 'POST', '/oauth/token'))
#: Still exempt, as route keys.
KEPT: frozenset[str] = frozenset({
    'DELETE /users/<username>', 'PUT /users/<username>/disable', 'POST /users/<username>/reset-password',
    'PUT /users/<username>/platform-admin', 'DELETE /connect/tokens/<token_id>',
    'DELETE /connect/oauth/grants/<grant_id>', 'POST /oauth/revoke',
})
#: No longer exempt, as route keys.
NO_LONGER_EXEMPT: frozenset[str] = frozenset({
    'POST /users', 'PUT /users/<username>', 'PUT /users/<username>/group', 'PUT /users/<username>/enable',
    'PUT /users/<username>/category-access', 'PUT /users/<username>/flags', 'PUT /users/me/ai-mode',
    'POST /connect/tokens', 'POST /connect/oauth/consent', 'POST /oauth/register', 'POST /oauth/token',
})


def _call(lambda_context: Any, handler: str, method: str, path: str, *, ws: str | None = None) -> tuple[int, Any]:
    module = __import__(handler)
    event = rest_event(method, path, claims=ADMIN, body={})
    if ws is not None:
        event['headers']['X-Workspace-Id'] = ws
    response = module.lambda_handler(event, lambda_context)
    return response['statusCode'], json.loads(response['body'])


@pytest.mark.usefixtures('frozen')
@pytest.mark.parametrize(('handler', 'method', 'path'), REFUSED, ids=[f'{m} {p}' for _h, m, p in REFUSED])
def test_under_the_freeze_a_write_that_creates_or_raises_access_is_refused(lambda_context, handler, method, path):
    assert _call(lambda_context, handler, method, path) == (503, MOVING)


@pytest.mark.usefixtures('frozen')
@pytest.mark.parametrize(('handler', 'method', 'path'), REFUSED_WITH_A_HEADER,
                         ids=[f'{m} {p}' for _h, m, p in REFUSED_WITH_A_HEADER])
def test_under_the_freeze_the_oauth_facades_writes_are_refused_with_a_header_too(lambda_context, handler, method,
                                                                                 path):
    assert _call(lambda_context, handler, method, path, ws=WS) == (503, MOVING)


def test_what_removes_access_stays_exempt_and_what_grants_it_does_not():
    assert sorted(route for route in KEPT if not routes_table.exempt(route)) == []
    assert sorted(route for route in NO_LONGER_EXEMPT if routes_table.exempt(route)) == []
    assert routes_table.always_refused('POST /oauth/register')
    assert routes_table.always_refused('POST /oauth/token')
