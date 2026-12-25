"""The engineering agents' routes in default after the move (3g3-c Option A's rest, slice 3a; docs/multi-workspace.md,
the route split): while the engineering scope is the literal ``default``, an engineering route is moved even with a
header (409 ``moved_into_default``), as before; once the step 7 deploy makes the scope default's id, a request with
that id's header acts there (shared/api.py's freeze middleware and shared/engineering_workspace.py
``refuse_engineering_not_moved`` both let it through), and one naming no workspace or another keeps its 409, its
sentence pointing to default. Under the freeze every one is refused, as every write of default's."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from shared import (
    agent_runs_scope,
    deployment_freeze,
    deployment_freeze_routes,
    engineering_workspace,
    project_request_scope,
)
from shared.api import create_api_resolver
from shared.exceptions import ConflictError
from shared.test import freeze_fixtures
from shared.test.test_api_freeze import _event
from shared.test.test_api_mutation import ORIGIN
from shared.test.test_engineering_workspace import _passes
from shared.ws_repo import WorkspaceScope

DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
CARDS = '/agents/engineering/registry/cards'
#: Another family moved even with a header (a new user: default's members are its own; Promote honours the header
#: since 8.00.00).
NEW_USER = '/users'
freeze = freeze_fixtures.freeze


@pytest.fixture
def resolver():
    """A toy resolver with an engineering route and another moved-even one, each recording that it ran."""
    app = create_api_resolver(ORIGIN)
    app.ran = []  # pyright: ignore[reportAttributeAccessIssue]  (read by the tests)

    def named(path: str):
        def handler() -> dict:
            app.ran.append(path)  # pyright: ignore[reportAttributeAccessIssue]
            return {'ok': True}
        return handler

    for path in (CARDS, NEW_USER):
        app.post(path)(named(path))
    return app


@pytest.fixture
def resolved(monkeypatch: pytest.MonkeyPatch) -> list[str | None]:
    """The workspace each resolve the seam asks for names (7.583.00: a refused header is resolved first, so a caller
    who may not enter it answers the one 404, not the 409), answered as a workspace the caller may enter."""
    asked: list[str | None] = []

    def project_scope(event: Any, *, fresh: bool) -> project_request_scope.ProjectScope:
        del fresh
        named = deployment_freeze.named_workspace(event)
        asked.append(named)
        return project_request_scope.ProjectScope(workspace=WorkspaceScope(str(named)), membership=None)

    monkeypatch.setattr(project_request_scope, 'project_scope', project_scope)
    return asked


@pytest.fixture
def scope_is_default() -> Iterator[None]:
    """After the step 7 deploy: -c engineeringWorkspace names default's id."""
    with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', DEFAULT):
        yield


def _post(app, path: str, workspace: str | None) -> tuple[int, dict]:
    result = app.resolve(_event('POST', path, workspace=workspace), MagicMock())
    return result['statusCode'], json.loads(result['body'])


@pytest.mark.usefixtures('scope_is_default')
class TestOnceTheScopeIsDefaultsId:
    def test_after_the_move_defaults_header_acts_in_default(self, resolver, freeze):
        freeze(False, mark=DEFAULT)
        assert _post(resolver, CARDS, DEFAULT) == (200, {'ok': True})
        assert resolver.ran == [CARDS]

    @pytest.mark.parametrize('workspace', [None, OTHER], ids=['no-header', 'another-workspace'])
    def test_any_other_request_is_pointed_to_default(self, resolver, freeze, workspace):
        freeze(False, mark=DEFAULT)
        status, body = _post(resolver, CARDS, workspace)
        assert (status, body['code'], body['error']) == (
            409, 'moved_into_default', deployment_freeze_routes.ENGINEERING_IN_DEFAULT_MESSAGE)
        assert resolver.ran == []

    def test_under_the_freeze_defaults_header_is_refused_too(self, resolver, freeze):
        freeze(True, mark=DEFAULT)
        status, body = _post(resolver, CARDS, DEFAULT)
        assert (status, body['code'], resolver.ran) == (503, 'deployment_moving', [])

    def test_another_family_moved_even_keeps_its_409(self, resolver, freeze):
        freeze(False, mark=DEFAULT)
        status, body = _post(resolver, NEW_USER, DEFAULT)
        assert (status, body['code'], body['error']) == (
            409, 'moved_into_default', deployment_freeze_routes.MEMBERS_MOVED_MESSAGE)

    def test_the_seam_lets_the_scopes_own_header_through_and_refuses_another(self, monkeypatch, resolved):
        """The scope's own header goes on, nothing resolved here (the gate resolves it); another is resolved first,
        then refused (the caller may enter it: the 409, not the 404)."""
        monkeypatch.setenv('ENGINEERING_AGENTS', 'on')
        monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
        assert _passes('POST', '/agents/engineering/runs', DEFAULT)
        assert _passes('GET', '/agents/engineering/spend', f' {DEFAULT} ')  # trimmed, as the freeze reads it
        assert resolved == []
        with pytest.raises(ConflictError) as refused:
            _passes('POST', '/agents/engineering/runs', OTHER)
        assert (refused.value.code, resolved) == (engineering_workspace.NOT_MOVED_CODE, [OTHER])


class TestWhileTheScopeIsTheLiteralDefault:
    def test_defaults_header_is_still_moved(self, resolver, freeze):
        freeze(False, mark=DEFAULT)
        status, body = _post(resolver, CARDS, DEFAULT)
        assert (status, body['code'], body['error'], resolver.ran) == (
            409, 'moved_into_default', deployment_freeze_routes.ENGINEERING_MOVED_MESSAGE, [])

    def test_the_seam_refuses_every_workspaces_header(self, monkeypatch, resolved):
        """No engineering scope of a workspace yet: default's header too is resolved first, then refused."""
        monkeypatch.setenv('ENGINEERING_AGENTS', 'on')
        monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
        assert deployment_freeze_routes.engineering_workspace() is None
        with pytest.raises(ConflictError) as refused:
            _passes('POST', '/agents/engineering/runs', DEFAULT)
        assert (refused.value.code, resolved) == (engineering_workspace.NOT_MOVED_CODE, [DEFAULT])


def test_the_engineering_routes_are_every_moved_even_one_of_their_group():
    """``opened_in`` reaches only the engineering agents' routes, each of them."""
    group = {route for routes in deployment_freeze_routes.MOVED_EVEN_WITH_A_HEADER.values()
             for route, placement in routes.items()
             if placement.message == deployment_freeze_routes.ENGINEERING_MOVED_MESSAGE}
    with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', DEFAULT):
        opened = {route for routes in deployment_freeze_routes.MOVED_EVEN_WITH_A_HEADER.values() for route in routes
                  if deployment_freeze_routes.opened_in(route, DEFAULT)}
    assert opened == group
    assert len(group) > 30
    assert all('/agents/engineering/' in route for route in group)
