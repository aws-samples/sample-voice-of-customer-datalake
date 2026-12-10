"""The API resolver's freeze middleware (shared/api.py ``_refuse_deployment_writes_while_frozen``; M3-2, 7.551.00):
under the freeze, a write that names no workspace answers 503 ``deployment_moving`` with ``Retry-After`` and its
route never runs; a workspace's write, a read and an exempt route go on; a route the deployment owns whatever the
header says is refused with one; without the freeze everything is as before. A read never reads the freeze. With the
cut-over's mark (read with the freeze, the same 30 seconds), a write naming the marked workspace is refused too, and
while the mark cannot be read a write naming any workspace is."""
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from shared.api import create_api_resolver
from shared.deployment_freeze import DeploymentMoving
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import MOVING
from shared.test.test_api_mutation import ORIGIN
from shared.test.test_api_mutation import _event as origin_event

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: Routes the tables name, mounted on a toy resolver: an exempt read, a row-routed public path, a route the
#: deployment owns whatever the header says, and one the tables do not name (the default rule).
EXEMPT_READ = '/workflows/validate'
ROW_ROUTED = '/feedback-forms/<form_id>/submit'
ALWAYS = '/participants/lists'
PLAIN = '/plain/<item_id>'
#: ``frozen(answer)`` installs a freeze read answering ``answer`` (shared/test/freeze_fixtures.py); ``freeze`` the
#: same fixture, by the name the mark's tests read better with (``freeze(True, mark=WS)``).
frozen = freeze_fixtures.freeze
freeze = freeze_fixtures.freeze


@pytest.fixture
def app():
    resolver = create_api_resolver(ORIGIN)
    ran: list[str] = []
    resolver.ran = ran  # pyright: ignore[reportAttributeAccessIssue]  (the toy routes' record, read by the tests)

    def plain(method: str):
        def handler(item_id: str) -> dict:
            ran.append(f'{method} plain')
            return {'ok': item_id}
        return handler

    def named(name: str):
        def handler() -> dict:
            ran.append(name)
            return {'ok': True}
        return handler

    def submit(form_id: str) -> dict:
        ran.append('row routed')
        return {'ok': form_id}

    for method in ('get', 'post', 'put', 'patch', 'delete'):
        getattr(resolver, method)(PLAIN)(plain(method))
    resolver.post(EXEMPT_READ)(named('exempt read'))
    resolver.post(ROW_ROUTED)(submit)
    resolver.post(ALWAYS)(named('always'))
    return resolver


def _event(method: str, path: str, *, workspace: str | None = None) -> dict:
    """test_api_mutation.py's event from ORIGIN, naming ``workspace`` when given."""
    event = origin_event(path, method)
    if workspace is not None:
        event['headers']['X-Workspace-Id'] = workspace
    return event


def _call(app, method: str, path: str, **kwargs) -> dict:
    return app.resolve(_event(method, path, **kwargs), MagicMock())


@pytest.mark.parametrize('method', ['POST', 'PUT', 'PATCH', 'DELETE'])
def test_a_deployment_write_is_refused_retryable_and_its_route_never_runs(app, frozen, method):
    frozen(True)
    with patch('shared.api.logger') as logger:
        result = _call(app, method, '/plain/i1')
    assert (result['statusCode'], json.loads(result['body'])) == (503, MOVING)
    # One body: the resolver's generic answer equals the class's own, which the webhooks send.
    assert json.loads(result['body']) == DeploymentMoving().body()
    assert result['multiValueHeaders']['Retry-After'] == ['60']
    assert result['multiValueHeaders']['Access-Control-Allow-Origin'] == [ORIGIN]
    assert app.ran == []
    # Logged at INFO, without a stack trace.
    assert [c[0] for c in logger.method_calls] == ['info']


@pytest.mark.parametrize('method', ['POST', 'PUT', 'PATCH', 'DELETE'])
def test_a_workspaces_write_goes_on(app, frozen, method):
    reads = frozen(True)
    result = _call(app, method, '/plain/i1', workspace=WS)
    assert result['statusCode'] == 200
    assert app.ran == [f'{method.lower()} plain']
    # Read once, with the mark (none here), to know whether the header names the marked workspace.
    assert reads.marks is not None
    assert (reads.count, reads.marks.count) == (1, 1)


# ── The cut-over's mark (docs/multi-workspace.md, "The cut-over mark", step 4) ─────────────────────────────────

#: Another workspace than the marked one.
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


@pytest.mark.parametrize('method', ['POST', 'PUT', 'PATCH', 'DELETE'])
@pytest.mark.parametrize('header', [WS, f' {WS} '], ids=['as-sent', 'padded'])
def test_a_write_in_the_marked_workspace_is_refused_and_its_route_never_runs(app, freeze, method, header):
    freeze(True, mark=WS)
    result = _call(app, method, '/plain/i1', workspace=header)
    assert (result['statusCode'], json.loads(result['body'])) == (503, MOVING)
    assert result['multiValueHeaders']['Retry-After'] == ['60']
    assert app.ran == []


def test_under_the_mark_a_read_in_the_marked_workspace_and_another_workspaces_write_go_on(app, freeze):
    reads = freeze(True, mark=WS)
    assert _call(app, 'GET', '/plain/i1', workspace=WS)['statusCode'] == 200
    assert reads.count == 0     # a read never reads the freeze
    assert _call(app, 'POST', '/plain/i1', workspace=OTHER)['statusCode'] == 200
    assert app.ran == ['get plain', 'post plain']


def test_frozen_without_a_mark_a_write_in_any_workspace_goes_on(app, freeze):
    freeze(True, mark=None)
    assert _call(app, 'POST', '/plain/i1', workspace=WS)['statusCode'] == 200
    assert app.ran == ['post plain']


def test_marked_without_the_freeze_everything_goes_on_and_the_mark_is_never_read(app, freeze):
    """The owner's choice (a'), 2026-12-10: the freeze half only; after the close nothing here refuses a write."""
    reads = freeze(False, mark=WS)
    for method, workspace in [('POST', WS), ('DELETE', WS), ('POST', None), ('GET', WS)]:
        assert _call(app, method, '/plain/i1', workspace=workspace)['statusCode'] == 200
    assert reads.marks is not None
    assert reads.marks.count == 0


def test_a_failed_mark_read_refuses_a_write_in_any_workspace_and_a_read_goes_on(app, freeze):
    reads = freeze(True, mark=ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem'))
    assert _call(app, 'GET', '/plain/i1', workspace=OTHER)['statusCode'] == 200
    result = _call(app, 'POST', '/plain/i1', workspace=OTHER)
    assert (result['statusCode'], json.loads(result['body'])['code']) == (503, 'deployment_moving')
    assert app.ran == ['get plain']
    assert reads.count == 1


def test_an_exempt_route_goes_on_in_the_marked_workspace(app, freeze):
    """A posted read stays open there, and never reads the freeze (shared/deployment_freeze_routes.py; what removes
    access: test_in_the_marked_workspace_the_control_plane_is_refused_but_what_removes_access)."""
    reads = freeze(True, mark=WS)
    assert _call(app, 'POST', EXEMPT_READ, workspace=WS)['statusCode'] == 200
    assert reads.count == 0


@pytest.mark.parametrize(('method', 'path', 'refused'), [
    ('put', '/settings/appearance', True), ('post', '/users/<username>/reset-password', True),
    ('put', '/logs/alerts', True), ('delete', '/connect/tokens/<token_id>', False),
    ('post', '/oauth/revoke', False), ('put', '/users/<username>/disable', False), ('delete', '/users/<username>', False),
], ids=str)
def test_in_the_marked_workspace_the_control_plane_is_refused_but_what_removes_access(freeze, method, path, refused):
    """The control plane's exemption does not hold in the marked workspace, but for its removals; in
    another workspace, and without a header, it goes on."""
    resolver = create_api_resolver(ORIGIN)
    ran: list[str] = []

    def plain() -> dict:
        ran.append(path)
        return {'ok': True}

    def by_username(username: str) -> dict:
        return {'ok': username, **plain()}

    def by_token(token_id: str) -> dict:
        return {'ok': token_id, **plain()}

    handler = by_username if '<username>' in path else by_token if '<token_id>' in path else plain
    getattr(resolver, method)(path)(handler)
    concrete = path.replace('<username>', 'ada').replace('<token_id>', 't1')

    freeze(True, mark=WS)
    status = resolver.resolve(_event(method.upper(), concrete, workspace=WS), MagicMock())['statusCode']
    assert (status, ran) == ((503, []) if refused else (200, [path]))
    ran.clear()
    for workspace in (OTHER, None):
        assert resolver.resolve(_event(method.upper(), concrete, workspace=workspace), MagicMock())['statusCode'] == 200
    assert ran == [path, path]


def test_the_freeze_and_the_mark_are_read_once_in_30_seconds(app, freeze):
    clock = freeze_fixtures.Clock()
    reads = freeze(True, mark=WS, clock=clock)
    for workspace in (WS, OTHER, None, OTHER):
        _call(app, 'POST', '/plain/i1', workspace=workspace)
        clock.now += 9.999
    assert reads.marks is not None
    assert (reads.count, reads.marks.count) == (1, 1)
    clock.now += 0.004  # 30 seconds after the first read
    _call(app, 'POST', '/plain/i1', workspace=WS)
    assert (reads.count, reads.marks.count) == (2, 2)
    assert app.ran == ['post plain', 'post plain']


def test_a_read_goes_on_and_never_reads_the_freeze(app, frozen):
    reads = frozen(True)
    assert _call(app, 'GET', '/plain/i1')['statusCode'] == 200
    assert app.ran == ['get plain']
    assert reads.count == 0


def test_an_exempt_route_and_a_row_routed_path_go_on(app, frozen):
    reads = frozen(True)
    assert _call(app, 'POST', EXEMPT_READ)['statusCode'] == 200
    assert _call(app, 'POST', '/feedback-forms/ff_1/submit')['statusCode'] == 200
    assert app.ran == ['exempt read', 'row routed']
    assert reads.count == 0


def test_a_route_the_deployment_owns_is_refused_with_a_header_too(app, frozen):
    frozen(True)
    result = _call(app, 'POST', ALWAYS, workspace=WS)
    assert result['statusCode'] == 503
    assert app.ran == []


def test_without_the_freeze_everything_is_as_before(app, frozen):
    frozen(False)
    for method, path, workspace in [('POST', '/plain/i1', None), ('DELETE', '/plain/i1', None),
                                    ('POST', ALWAYS, WS), ('POST', ALWAYS, None), ('GET', '/plain/i1', None)]:
        assert _call(app, method, path, workspace=workspace)['statusCode'] == 200
    assert app.ran == ['post plain', 'delete plain', 'always', 'always', 'get plain']


def test_a_failed_read_refuses_a_write_and_a_read_never_reads(app, frozen):
    reads = frozen(ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem'))
    assert _call(app, 'GET', '/plain/i1')['statusCode'] == 200
    assert reads.count == 0
    result = _call(app, 'POST', '/plain/i1')
    assert (result['statusCode'], json.loads(result['body'])['code']) == (503, 'deployment_moving')
    assert reads.count == 1
    assert app.ran == ['get plain']


def test_a_workspace_write_is_marked_for_the_projects_seam(frozen):
    """Inside the route of a write that named a workspace, a scope that lands in the deployment's rows is refused
    (shared/project_request_scope.py project_scope with its switch off)."""
    frozen(True)
    from shared import project_request_scope

    resolver = create_api_resolver(ORIGIN)

    @resolver.post('/seam')
    def seam() -> dict:
        project_request_scope.project_scope(resolver.current_event.raw_event, fresh=True)
        return {'ok': True}

    assert project_request_scope.RESOLVE is False
    assert resolver.resolve(_event('POST', '/seam', workspace=WS), MagicMock())['statusCode'] == 503
    frozen(False)
    assert resolver.resolve(_event('POST', '/seam', workspace=WS), MagicMock())['statusCode'] == 200
    # No freeze and a mark (after the close, the owner's (a')): allowed, and the mark is never read.
    reads = frozen(False, mark=WS)
    assert resolver.resolve(_event('POST', '/seam', workspace=WS), MagicMock())['statusCode'] == 200
    assert reads.marks is not None
    assert reads.marks.count == 0
