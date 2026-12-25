"""M3's freeze on the write routes that act in the request's workspace since M3-2's first build (M3-2, 7.551.00;
docs/multi-workspace.md, "The cut-over mark", steps 1 and 4): the feedback boards and a request's edits (7.455.00),
a workspace's category access (7.456.00), a workspace's own Radar Exa key (7.488.00), the insights' enrichment
(7.493.00, B2b-2), and a new request and a +1 (7.557.00, the owner's F3 (a)).

Under the freeze each is refused without a header (it then writes the deployment's rows) and in the workspace the
cut-over's mark names, before the route runs (its scope never resolved: nothing read, nothing written); in another
workspace it goes on to its route, which resolves that workspace. None of them removes access (a key's removal
removes a credential, not a person's access), so none stays open in the marked workspace. Promote stays the
deployment's whatever the header (test_feature_boards_workspace_routes.py).
"""
from __future__ import annotations

import json
from collections.abc import Generator
from contextlib import ExitStack, contextmanager
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from moto_helpers import rest_event
from test_freeze_route_inventory import HONOURS_THE_HEADER

from shared import deployment_freeze_routes as routes_table
from shared.exceptions import NotFoundError
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import GUARDED, MOVING

freeze = freeze_fixtures.freeze

ADMIN = {'sub': 'sub-dan', 'cognito:username': 'dan', 'cognito:groups': '[admins, users]'}
#: The workspace the cut-over's mark names, and another.
MARKED = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
REQUEST = 'fr_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
SUPPORT = 'fs_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'

#: Each route: the handler that serves it, its file and key, a path that matches it, and where its scope is first
#: resolved (the call the test stops at, so a route that went on reads and writes nothing). The board routes resolve
#: theirs through shared/feature_boards_access.py (request_board_scope / require_board_scope_admin).
ROUTES: tuple[tuple[str, str, str, str, tuple[str, ...]], ...] = (
    ('engagement_handler', 'feature_boards_routes.py', 'POST /feature-requests/boards', '/feature-requests/boards',
     ('shared.feature_boards_access.request_workspace',)),
    ('engagement_handler', 'feature_boards_routes.py', 'PUT /feature-requests/boards/<board_ref>',
     '/feature-requests/boards/ideas', ('shared.feature_boards_access.request_workspace',)),
    ('engagement_handler', 'feature_boards_routes.py', 'DELETE /feature-requests/boards/<board_ref>',
     '/feature-requests/boards/ideas', ('shared.feature_boards_access.request_workspace',)),
    # A new request and a +1 act in the request's workspace since 7.557.00 (the owner's F3 (a)).
    ('engagement_handler', 'feature_requests_routes.py', 'POST /feature-requests', '/feature-requests',
     ('shared.feature_boards_access.request_workspace',)),
    ('engagement_handler', 'feature_requests_routes.py', 'POST /feature-requests/<request_id>/supports',
     f'/feature-requests/{REQUEST}/supports', ('shared.feature_boards_access.request_workspace',)),
    ('engagement_handler', 'feature_requests_routes.py', 'PUT /feature-requests/<request_id>',
     f'/feature-requests/{REQUEST}', ('shared.feature_boards_access.request_workspace',)),
    ('engagement_handler', 'feature_requests_routes.py', 'DELETE /feature-requests/<request_id>',
     f'/feature-requests/{REQUEST}', ('shared.feature_boards_access.request_workspace',)),
    ('engagement_handler', 'feature_requests_routes.py', 'PUT /feature-requests/<request_id>/status',
     f'/feature-requests/{REQUEST}/status', ('shared.feature_boards_access.request_workspace',)),
    ('engagement_handler', 'feature_requests_routes.py', 'PUT /feature-requests/<request_id>/supports/<support_id>',
     f'/feature-requests/{REQUEST}/supports/{SUPPORT}', ('shared.feature_boards_access.request_workspace',)),
    ('engagement_handler', 'feature_requests_routes.py',
     'DELETE /feature-requests/<request_id>/supports/<support_id>', f'/feature-requests/{REQUEST}/supports/{SUPPORT}',
     ('shared.feature_boards_access.request_workspace',)),
    ('engagement_handler', 'feature_requests_insights_routes.py', 'POST /feature-requests/insights/enrich',
     '/feature-requests/insights/enrich', ('shared.feature_boards_access.request_workspace',)),
    ('users_handler', 'users_handler.py', 'PUT /users/<username>/category-access', '/users/ada/category-access',
     ('users_handler.request_workspace',)),
    ('radar_handler', 'radar_exa_routes.py', 'PUT /radar/settings/exa-key', '/radar/settings/exa-key',
     ('radar_handler.request_workspace', 'shared.radar_exa_routes.request_workspace')),
    ('radar_handler', 'radar_exa_routes.py', 'DELETE /radar/settings/exa-key', '/radar/settings/exa-key',
     ('radar_handler.request_workspace', 'shared.radar_exa_routes.request_workspace')),
)
#: Each route's test id: its key with the spaces, slashes and brackets dropped (``PUT-radar-settings-exa-key``).
IDS = [route.replace(' /', '-').replace('/', '-').replace('<', '').replace('>', '')
       for _handler, _file, route, _path, _targets in ROUTES]


class _Stopped(NotFoundError):
    """The scope's resolution, stood in for: the route went on, and stops here (a 404) before it reads anything."""


@contextmanager
def _stand_in(targets: tuple[str, ...]) -> Generator[MagicMock, None, None]:
    resolve = MagicMock(side_effect=_Stopped('stopped at the scope'))
    with ExitStack() as stack:
        for target in targets:
            stack.enter_context(patch(target, resolve))
        yield resolve


def _call(lambda_context: Any, handler: str, route: str, path: str, targets: tuple[str, ...], *,
          ws: str | None) -> tuple[int, Any, Any, MagicMock]:
    module = __import__(handler)
    event = rest_event(route.split(' ', 1)[0], path, claims=ADMIN, body={})
    if ws is not None:
        event['headers']['X-Workspace-Id'] = ws
    with _stand_in(targets) as resolve:
        response = module.lambda_handler(event, lambda_context)
    headers = response.get('multiValueHeaders') or {}
    return response['statusCode'], json.loads(response['body']), headers.get('Retry-After'), resolve


def _refused_before_it_runs(lambda_context: Any, handler: str, route: str, path: str, targets: tuple[str, ...], *,
                            ws: str | None) -> None:
    """The route answered the retryable 503 and never resolved its scope."""
    status, body, retry_after, resolve = _call(lambda_context, handler, route, path, targets, ws=ws)
    assert (status, body, retry_after) == (503, MOVING, ['60'])
    resolve.assert_not_called()


@pytest.mark.parametrize(('handler', 'file', 'route', 'path', 'targets'), ROUTES, ids=IDS)
def test_each_is_classed_as_honouring_the_header(handler, file, route, path, targets):
    del handler, path, targets
    assert route in HONOURS_THE_HEADER[file][1]
    assert not routes_table.always_refused(route)
    assert not routes_table.exempt(route)
    assert route not in routes_table.REMOVES_ACCESS


@pytest.mark.parametrize(('handler', 'file', 'route', 'path', 'targets'), ROUTES, ids=IDS)
def test_under_the_freeze_without_a_header_each_is_refused_before_it_runs(freeze, lambda_context, handler, file,
                                                                           route, path, targets):
    del file
    freeze(True, mark=MARKED)
    _refused_before_it_runs(lambda_context, handler, route, path, targets, ws=None)


@pytest.mark.parametrize(('handler', 'file', 'route', 'path', 'targets'), ROUTES, ids=IDS)
def test_under_the_freeze_in_the_marked_workspace_each_is_refused_before_it_runs(freeze, lambda_context, handler,
                                                                                  file, route, path, targets):
    """Default's workspace: the one the mark names, and the one the ``default`` slug's guard names."""
    del file
    freeze(True, mark=MARKED)
    _refused_before_it_runs(lambda_context, handler, route, path, targets, ws=MARKED)
    _refused_before_it_runs(lambda_context, handler, route, path, targets, ws=GUARDED)


@pytest.mark.parametrize(('handler', 'file', 'route', 'path', 'targets'), ROUTES, ids=IDS)
def test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope(freeze, lambda_context, handler, file,
                                                                          route, path, targets):
    del file
    reads = freeze(True, mark=MARKED)
    status, body, _retry_after, resolve = _call(lambda_context, handler, route, path, targets, ws=OTHER)
    assert status == 404
    assert body.get('code') != MOVING['code']
    assert resolve.call_args_list[0].args[0]['headers']['X-Workspace-Id'] == OTHER
    assert (reads.count, reads.marks.count if reads.marks else None) == (1, 1)


@pytest.mark.parametrize(('handler', 'file', 'route', 'path', 'targets'), ROUTES, ids=IDS)
def test_with_a_mark_that_cannot_be_read_each_is_refused_in_any_workspace(freeze, lambda_context, handler, file,
                                                                           route, path, targets):
    """A malformed mark (shared/migration_mark.py ``MalformedMark``, 7.483.00's strict reader) cannot tell whether it
    names this workspace: fail closed."""
    del file
    from shared.migration_mark import MalformedMark
    freeze(True, mark=MalformedMark())
    status, body, _retry_after, resolve = _call(lambda_context, handler, route, path, targets, ws=OTHER)
    assert (status, body) == (503, MOVING)
    resolve.assert_not_called()


@pytest.mark.parametrize(('handler', 'file', 'route', 'path', 'targets'), ROUTES, ids=IDS)
def test_without_the_freeze_each_goes_on_without_a_header_too(freeze, lambda_context, handler, file, route, path,
                                                              targets):
    """Before the move (no freeze, no mark): the mark is read once, to tell the move."""
    del file
    reads = freeze(False, mark=None)
    status, _body, _retry_after, resolve = _call(lambda_context, handler, route, path, targets, ws=None)
    assert status == 404
    resolve.assert_called()
    assert reads.marks is not None
    assert reads.marks.count == 1


@pytest.mark.parametrize(('handler', 'file', 'route', 'path', 'targets'), ROUTES, ids=IDS)
def test_after_the_move_each_is_refused_without_a_header_409_and_goes_on_with_one(freeze, lambda_context, handler,
                                                                                file, route, path, targets):
    """The route split (slice A, 7.566.00): a mark and no freeze; each of these routes is moved."""
    del file
    freeze(False, mark=MARKED)
    status, body, retry_after, resolve = _call(lambda_context, handler, route, path, targets, ws=None)
    assert (status, body.get('code'), retry_after) == (409, 'workspace_required', None)
    resolve.assert_not_called()
    status, _body, _retry_after, resolve = _call(lambda_context, handler, route, path, targets, ws=MARKED)
    assert status == 404
    resolve.assert_called()
