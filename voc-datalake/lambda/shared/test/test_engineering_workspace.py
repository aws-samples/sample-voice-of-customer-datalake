"""The engineering agents' seam and settings rows (3g3-c, slice c1; W4, 8.00.00): shared/engineering_workspace.py
(the agents API's middleware entering the request's engineering scope) and shared/engineering_settings_rows.py,
without a table. The routes' isolation is lambda/api/test/test_engineering_settings_workspace.py's."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from shared import engineering_scope, engineering_workspace, project_request_scope
from shared.engineering_settings_rows import registry_entry, setting_key, setting_partition
from shared.exceptions import NotFoundError, ServiceError
from shared.workspace import NOT_FOUND, WorkspaceContext
from shared.ws_repo import WorkspaceScope

WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
A = WorkspaceScope(WS_A)


@pytest.fixture(autouse=True)
def _engineering_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('ENGINEERING_AGENTS', 'on')



def _app(method: str, path: str, header: str | None) -> Any:
    headers = {} if header is None else {'X-Workspace-Id': header}
    return SimpleNamespace(current_event=SimpleNamespace(http_method=method, path=path,
                                                         raw_event={'headers': headers}))


def _scope_seen(method: str, path: str, header: str | None) -> str:
    """The engineering scope the route behind the middleware runs in."""
    return engineering_workspace.engineering_scope_middleware(
        _app(method, path, header), lambda _app: engineering_scope.current_scope())


@pytest.fixture
def resolved(monkeypatch: pytest.MonkeyPatch) -> list[tuple[Any, bool]]:
    """Each workspace resolution the middleware asks for, ``(event, fresh)``, answered as A's workspace."""
    asked: list[tuple[Any, bool]] = []
    context = WorkspaceContext(ws=WS_A, role='admin', name='A', slug='a', platform_admin=False, member_role='admin')

    def project_scope(event: Any, *, fresh: bool) -> Any:
        asked.append((event, fresh))
        return project_request_scope.ProjectScope(workspace=A, membership=None, context=context)

    monkeypatch.setattr(project_request_scope, 'project_scope', project_scope)
    return asked


def test_the_deployments_settings_keys_are_byte_for_byte_as_before() -> None:
    assert setting_key('engineering', 'HARD_CAP', None) == {'pk': 'SETTINGS#engineering', 'sk': 'HARD_CAP'}
    assert setting_key('engineering_setup', 'config', None) == {'pk': 'SETTINGS#engineering_setup', 'sk': 'config'}


def test_a_workspaces_settings_keys_are_its_own() -> None:
    assert setting_partition('engineering', A) == f'WS#{WS_A}#SETTINGS#engineering'
    assert setting_partition('engineering_setup', A) == f'WS#{WS_A}#SETTINGS#engineering_setup'
    with pytest.raises(ValueError, match='not an engineering settings partition'):
        setting_partition('categories', A)


def test_a_save_lists_its_partition_in_the_workspaces_registry() -> None:
    entry = registry_entry('engineering', A, '2026-12-04T15:00:00+00:00')['Update']
    assert entry['Key'] == {'pk': f'WS#{WS_A}#AGENT_REGISTRY', 'sk': 'ENGINEERING#engineering'}



@pytest.mark.parametrize(('method', 'path', 'fresh'), [
    ('GET', '/agents/engineering/spend', False), ('POST', '/agents/engineering/runs', True),
    ('GET', '/workflows/templates', False), ('GET', '/workflows/wf_0123456789ab/expanded/', False),
    ('PUT', '/agents/engineering/connections/shop', True), ('GET', '/agents/ag_0123456789ab', False),
    ('POST', '/workflows', True), ('GET', '/agents/engineering', False),
])
def test_with_the_seam_on_a_request_naming_a_workspace_runs_in_its_engineering_scope(
        monkeypatch: pytest.MonkeyPatch, resolved: list, method: str, path: str, fresh: bool) -> None:
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    assert (_scope_seen(method, path, WS_A), [asked_fresh for _event, asked_fresh in resolved]) == (WS_A, [fresh])
    assert engineering_scope.current_scope() == 'default'   # (the scope ends with the request)


@pytest.mark.parametrize(('method', 'path', 'header'), [
    ('GET', '/agents/engineering/spend', None), ('GET', '/agents/engineering/spend', '  '),
    ('OPTIONS', '/agents/engineering/spend', WS_A), ('GET', '/agents/plans', WS_A),
    ('POST', '/agents/plans/pl_1/cancel', WS_A),
], ids=['no-header', 'a-blank-header', 'a-preflight', 'the-plans', 'a-plan-action'])
def test_with_the_seam_on_a_request_naming_no_workspace_keeps_the_deployments_scope(
        monkeypatch: pytest.MonkeyPatch, resolved: list, method: str, path: str, header: str | None) -> None:
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    assert (_scope_seen(method, path, header), resolved) == ('default', [])


def test_with_the_seam_on_a_workspace_the_caller_may_not_enter_is_its_404_and_nothing_runs(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    ran: list[str] = []

    def project_scope(_event: Any, **_options: Any) -> Any:
        raise NotFoundError(NOT_FOUND)

    monkeypatch.setattr(project_request_scope, 'project_scope', project_scope)
    with pytest.raises(NotFoundError):
        engineering_workspace.engineering_scope_middleware(_app('GET', '/agents/engineering/spend', WS_A),
                                                           lambda _app: ran.append('route'))
    assert ran == []


def test_with_the_seam_on_a_fault_while_resolving_is_the_resolvers_500(monkeypatch: pytest.MonkeyPatch) -> None:
    """The resolver's fault (its fixed 500, shared/project_request_scope.py ``WORKSPACE_FAULT``) goes out as it is."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)

    def project_scope(_event: Any, **_options: Any) -> Any:
        raise ServiceError(project_request_scope.WORKSPACE_FAULT)

    monkeypatch.setattr(project_request_scope, 'project_scope', project_scope)
    with pytest.raises(ServiceError, match=project_request_scope.WORKSPACE_FAULT):
        _scope_seen('GET', '/agents/engineering/spend', WS_A)


def test_where_the_module_is_off_nothing_is_resolved(monkeypatch: pytest.MonkeyPatch, resolved: list) -> None:
    """Its routes answer their own 404 there; nothing resolved, the deployment's scope."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    monkeypatch.delenv('ENGINEERING_AGENTS')
    assert (_scope_seen('GET', '/agents/engineering/spend', WS_A), resolved) == ('default', [])


def test_with_the_seam_off_the_header_is_not_read(resolved: list) -> None:
    assert project_request_scope.RESOLVE is False
    assert (_scope_seen('GET', '/agents/engineering/spend', WS_A), resolved) == ('default', [])


def test_with_the_seam_off_the_scope_is_the_deployments_whatever_the_header() -> None:
    assert engineering_workspace.engineering_scope({'headers': {'X-Workspace-Id': WS_A}}, fresh=True) == (None, None)
