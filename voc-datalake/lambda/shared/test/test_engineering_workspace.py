"""The engineering agents' seam and settings rows (3g3-c, slice c1): shared/engineering_workspace.py and
shared/engineering_settings_rows.py, without a table. The routes' isolation is lambda/api/test/
test_engineering_settings_workspace.py's."""
from __future__ import annotations

import ast
import inspect
import textwrap
from types import SimpleNamespace
from typing import Any

import pytest

from shared import engineering_workspace, project_request_scope
from shared.engineering_settings_rows import registry_entry, setting_key, setting_partition
from shared.exceptions import ApiError, ConflictError, NotFoundError, ServiceError
from shared.workspace import NOT_FOUND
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


def _passes(method: str, path: str, header: str | None) -> bool:
    return engineering_workspace.refuse_engineering_not_moved(_app(method, path, header), lambda _app: 'next') == 'next'


@pytest.fixture
def resolved(monkeypatch: pytest.MonkeyPatch) -> list[tuple[Any, bool]]:
    """Each workspace resolution the middleware asks for, ``(event, fresh)``, answered as A's workspace."""
    asked: list[tuple[Any, bool]] = []

    def project_scope(event: Any, *, fresh: bool) -> Any:
        asked.append((event, fresh))
        return project_request_scope.ProjectScope(workspace=A, membership=None)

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


@pytest.mark.parametrize(('method', 'path'), [
    ('GET', '/agents/engineering/spend'), ('POST', '/agents/engineering/runs'), ('GET', '/agents/engineering'),
    ('GET', '/workflows/templates'), ('GET', '/workflows/wf_0123456789ab/expanded'),
    ('PUT', '/agents/engineering/registry/fixer/model'), ('GET', '/workflows/templates/'),
    ('GET', '/workflows/wf_0123456789ab/expanded//'),
], ids=['spend', 'runs', 'the-family-root', 'templates', 'expanded', 'roles-model', 'templates-trailing-slash',
        'expanded-trailing-slashes'])
def test_with_the_seam_on_a_route_not_moved_refuses_a_workspace(monkeypatch: pytest.MonkeyPatch, method: str,
                                                                 path: str, resolved: list) -> None:
    """After resolving it once, from the cache (``fresh=False``): the refusal reads nothing more."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    app = _app(method, path, WS_A)
    with pytest.raises(ConflictError) as refused:
        engineering_workspace.refuse_engineering_not_moved(app, lambda _app: 'next')
    assert refused.value.code == engineering_workspace.NOT_MOVED_CODE
    assert resolved == [(app.current_event.raw_event, False)]


def test_the_refusal_resolves_only_to_refuse_and_keeps_nothing_of_it() -> None:
    """``refuse_if_not_moved``'s one resolve is a statement of its own whose answer is dropped, followed at once by
    the refusal, last in its block: the cross-module scan reads the helper as resolving only to refuse
    (api/test/cross_workspace_closure.py ``REFUSALS_ONLY``), so nothing of the resolve may be kept, handed on or
    followed by anything but the 409."""
    tree = ast.parse(textwrap.dedent(inspect.getsource(engineering_workspace.refuse_if_not_moved)))
    resolvers = {'project_scope', 'request_workspace', 'resolve_workspace', 'engineering_scope'}
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and getattr(node.func, 'attr', getattr(node.func, 'id', '')) in resolvers]
    assert len(calls) == 1, ast.dump(tree)
    blocks = [block for node in ast.walk(tree) for block in (getattr(node, 'body', None), getattr(node, 'orelse', None))
              if isinstance(block, list)]
    placed = [(block, at) for block in blocks for at, statement in enumerate(block)
              if isinstance(statement, ast.Expr) and statement.value is calls[0]]
    assert len(placed) == 1, 'the resolve is not a statement of its own'
    block, at = placed[0]
    assert len(block) == at + 2, 'the resolve is not the last statement but the refusal'
    assert isinstance(block[at + 1], ast.Raise), 'the resolve is not followed by the refusal'


def test_with_the_seam_on_a_workspace_the_caller_may_not_enter_is_its_404_not_the_409(
        monkeypatch: pytest.MonkeyPatch) -> None:
    """The resolution's refusal (the one 404 of shared/workspace.py) goes out as it is: never the 409."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)

    def project_scope(_event: Any, **_options: Any) -> Any:
        raise NotFoundError(NOT_FOUND)

    monkeypatch.setattr(project_request_scope, 'project_scope', project_scope)
    with pytest.raises(ApiError) as refused:
        _passes('GET', '/agents/engineering/spend', WS_A)
    assert isinstance(refused.value, NotFoundError), f'the 409, not the 404: {refused.value!r}'
    assert str(refused.value) == NOT_FOUND, refused.value


@pytest.mark.parametrize(('method', 'path', 'header'), [
    ('GET', '/agents/engineering/settings', WS_A), ('PUT', '/agents/engineering/setup', WS_A),
    ('GET', '/agents/engineering/spend', None), ('GET', '/agents/engineering/spend', '  '),
    ('OPTIONS', '/agents/engineering/spend', WS_A), ('GET', '/agents', WS_A), ('GET', '/workflows/wf_1', WS_A),
    ('GET', '/agents/engineeringx', WS_A), ('PUT', '/agents/engineering/settings/', WS_A),
], ids=['a-moved-read', 'a-moved-write', 'no-header', 'a-blank-header', 'a-preflight', 'the-general-agents',
        'a-workflow', 'another-path', 'a-moved-write-trailing-slash'])
def test_with_the_seam_on_everything_else_goes_on(monkeypatch: pytest.MonkeyPatch, method: str, path: str,
                                                  header: str | None, resolved: list) -> None:
    """Unchanged, and nothing resolved here (a moved route, no header, a preflight, any other path)."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    assert _passes(method, path, header)
    assert resolved == []


def test_with_the_seam_on_a_fault_while_resolving_is_the_resolvers_500_not_the_409(
        monkeypatch: pytest.MonkeyPatch) -> None:
    """The resolver's fault (its fixed 500, shared/project_request_scope.py ``WORKSPACE_FAULT``) goes out as it is."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)

    def project_scope(_event: Any, **_options: Any) -> Any:
        raise ServiceError(project_request_scope.WORKSPACE_FAULT)

    monkeypatch.setattr(project_request_scope, 'project_scope', project_scope)
    with pytest.raises(ServiceError, match=project_request_scope.WORKSPACE_FAULT):
        _passes('GET', '/agents/engineering/spend', WS_A)


def test_where_the_module_is_off_nothing_is_refused(monkeypatch: pytest.MonkeyPatch, resolved: list) -> None:
    """Its routes answer their own 404 there, not the 409; nothing resolved."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    monkeypatch.delenv('ENGINEERING_AGENTS')
    assert _passes('GET', '/agents/engineering/spend', WS_A)
    assert resolved == []


def test_with_the_seam_off_nothing_is_refused(resolved: list) -> None:
    assert project_request_scope.RESOLVE is False
    assert _passes('GET', '/agents/engineering/spend', WS_A)
    assert resolved == []


def test_with_the_seam_off_the_scope_is_the_deployments_whatever_the_header() -> None:
    assert engineering_workspace.engineering_scope({'headers': {'X-Workspace-Id': WS_A}}, fresh=True) == (None, None)
