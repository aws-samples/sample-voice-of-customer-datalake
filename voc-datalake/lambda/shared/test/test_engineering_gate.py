"""Who may act on the engineering agents' routes (shared/engineering_gate.py; 3g3-c slice 3a, TENETS.md tenet 6): the
deployment's administrators while the engineering scope is ``default``; default's own admins, in default, once it is
default's id; the global MCP server's engineering operation in either. The seam's resolution is stubbed (its own tests
are shared/test/test_engineering_workspace.py and the routes')."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws

from shared import agent_runs_scope, engineering_gate, project_request_scope
from shared.deployment_freeze_routes import ENGINEERING_IN_DEFAULT_MESSAGE
from shared.exceptions import AuthorizationError, ConflictError, NotFoundError
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace import WorkspaceContext

DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
ADMIN = {'sub': 'sub-ada', 'cognito:groups': 'admins', 'cognito:username': 'ada'}
MEMBER = {'sub': 'sub-bea', 'cognito:groups': '', 'cognito:username': 'bea'}
MCP = {'sub': 'mcp:tok_0123456789ab', 'cognito:groups': '', 'voc:acting_subject': 'sub-ada', 'voc:mcp_op': 'run_get'}


def _event(claims: dict[str, str], method: str = 'POST', header: str | None = None) -> dict[str, Any]:
    return {'httpMethod': method, 'headers': {} if header is None else {'X-Workspace-Id': header},
            'requestContext': {'authorizer': {'claims': claims}}}


def _context(ws: str, role: str) -> WorkspaceContext:
    return WorkspaceContext(ws=ws, role=role, name='Default', slug='default', platform_admin=False)


@pytest.fixture
def scope_is_default() -> Iterator[None]:
    with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', DEFAULT):
        yield


@pytest.fixture
def resolved():
    """``resolved(context)`` makes the seam answer ``context`` (None: the deployment's) and records its ``fresh``."""
    calls: list[bool] = []

    def install(context: WorkspaceContext | None):
        def scope(_event: Any, *, fresh: bool):
            calls.append(fresh)
            return context, None
        return patch.object(engineering_gate, 'engineering_scope', scope)
    install.calls = calls  # pyright: ignore[reportFunctionMemberAccess]
    return install


class TestWhileTheScopeIsTheLiteralDefault:
    def test_the_deployments_admin_passes_and_anyone_else_is_refused(self):
        assert engineering_gate.require_engineering_admin(_event(ADMIN)).subject == 'sub-ada'
        with pytest.raises(AuthorizationError):
            engineering_gate.require_engineering_admin(_event(MEMBER))

    def test_a_workspaces_header_is_that_workspaces_own_engineering_agents(self, resolved):
        """(8.00.00, W4) The workspace's admin passes there; its editor does not; the deployment's group grants
        nothing there."""
        with resolved(_context(OTHER, 'admin')):
            assert engineering_gate.require_engineering_admin(_event(MEMBER, header=OTHER)).subject == 'sub-bea'
        with resolved(_context(OTHER, 'editor')), pytest.raises(AuthorizationError):
            engineering_gate.require_engineering_admin(_event(MEMBER, header=OTHER))
        with resolved(_context(OTHER, 'viewer')), pytest.raises(AuthorizationError):
            engineering_gate.require_engineering_admin(_event(ADMIN, header=OTHER))
        assert resolved.calls == [True, True, True]

    def test_the_mcp_operation_passes_for_its_own_operation_only(self):
        assert engineering_gate.require_engineering_admin(_event(MCP), op='run_get').delegated
        with pytest.raises(AuthorizationError):
            engineering_gate.require_engineering_admin(_event(MCP), op='runs_list')
        with pytest.raises(AuthorizationError):
            engineering_gate.require_engineering_admin(_event(MCP))


@pytest.mark.usefixtures('scope_is_default')
class TestOnceTheScopeIsDefaultsId:
    @pytest.mark.parametrize(('method', 'fresh'), [('POST', True), ('PUT', True), ('GET', False)])
    def test_defaults_admin_passes_in_default(self, resolved, method, fresh):
        with resolved(_context(DEFAULT, 'admin')):
            caller = engineering_gate.require_engineering_admin(_event(MEMBER, method, DEFAULT))
        assert (caller.subject, resolved.calls) == ('sub-bea', [fresh])

    def test_another_role_in_default_is_refused(self, resolved):
        with resolved(_context(DEFAULT, 'editor')), pytest.raises(AuthorizationError):
            engineering_gate.require_engineering_admin(_event(MEMBER, header=DEFAULT))

    def test_the_deployments_admin_group_grants_nothing_in_default(self, resolved):
        with resolved(_context(DEFAULT, 'viewer')), pytest.raises(AuthorizationError):
            engineering_gate.require_engineering_admin(_event(ADMIN, header=DEFAULT))

    def test_a_request_naming_no_workspace_is_pointed_to_default(self, resolved):
        with resolved(None), pytest.raises(ConflictError) as refused:
            engineering_gate.require_engineering_admin(_event(ADMIN, 'GET', None))
        assert (refused.value.code, str(refused.value)) == ('moved_into_default', ENGINEERING_IN_DEFAULT_MESSAGE)

    def test_another_workspaces_admin_acts_in_their_own(self, resolved):
        """(8.00.00, W4) Every workspace's engineering agents are its own, after the move too."""
        with resolved(_context(OTHER, 'admin')):
            assert engineering_gate.require_engineering_admin(_event(MEMBER, 'GET', OTHER)).subject == 'sub-bea'

    def test_the_mcp_operation_still_passes(self, resolved):
        with resolved(None):
            assert engineering_gate.require_engineering_admin(_event(MCP, 'GET', DEFAULT), op='run_get').delegated
        assert resolved.calls == []

    def test_the_mcp_operation_with_another_workspaces_header_passes_for_its_operation(self, resolved):
        """(8.00.00, W4) The MCP Lambda checked the minter's admin role in the token's workspace."""
        with resolved(None):
            assert engineering_gate.require_engineering_admin(_event(MCP, 'GET', OTHER), op='run_get').delegated

    def test_a_delegated_caller_without_its_operation_is_refused_in_default(self, resolved):
        with resolved(_context(DEFAULT, 'admin')), pytest.raises(AuthorizationError):
            engineering_gate.require_engineering_admin(_event(MCP, header=DEFAULT))


@pytest.fixture
def two_workspaces(monkeypatch: pytest.MonkeyPatch, scope_is_default: None) -> Iterator[None]:
    """Default (the engineering scope's own id) with ada as its admin, and another workspace with bea as its admin,
    resolved for real (shared/project_request_scope.py ``project_scope`` with the seam on, over moto's table)."""
    del scope_is_default
    with mock_aws():
        table = create_pk_sk_table('voc-workspaces')
        for ws, sub, slug in ((DEFAULT, 'sub-ada', 'default'), (OTHER, 'sub-bea', 'other')):
            table.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'status': 'active', 'name': slug, 'slug': slug})
            table.put_item(Item={'pk': f'WS#{ws}', 'sk': f'MEMBER#{sub}', 'role': 'admin'})
        monkeypatch.setenv('WORKSPACES_TABLE', 'voc-workspaces')
        monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
        yield


def _outcome(sub: str, header: str | None) -> str:
    """What the gate answers a write (resolved fresh) by ``sub`` naming ``header``: ``passes``, or the error's kind."""
    claims = {'sub': sub, 'cognito:groups': '', 'cognito:username': sub.removeprefix('sub-')}
    try:
        engineering_gate.require_engineering_admin(_event(claims, 'POST', header))
    except (AuthorizationError, ConflictError, NotFoundError) as refused:
        return getattr(refused, 'code', None) or type(refused).__name__
    return 'passes'


@pytest.mark.usefixtures('two_workspaces')
def test_with_two_workspaces_the_scopes_own_header_acts_for_its_admins_alone():
    """Once the scope is default's id, default's admin naming default goes on; the other workspace's admin naming
    default is not a member there (the one 404); naming their own workspace goes on there (8.00.00, W4); naming none
    is pointed to default (``moved_into_default``)."""
    assert {case: _outcome(*case) for case in (('sub-ada', DEFAULT), ('sub-bea', DEFAULT), ('sub-bea', OTHER),
                                               ('sub-ada', None))} == {
        ('sub-ada', DEFAULT): 'passes', ('sub-bea', DEFAULT): 'NotFoundError',
        ('sub-bea', OTHER): 'passes', ('sub-ada', None): 'moved_into_default'}
