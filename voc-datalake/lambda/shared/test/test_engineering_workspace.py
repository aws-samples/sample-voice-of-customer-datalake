"""The engineering agents' seam and settings rows (3g3-c, slice c1): shared/engineering_workspace.py and
shared/engineering_settings_rows.py, without a table. The routes' isolation is lambda/api/test/
test_engineering_settings_workspace.py's."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from shared import engineering_workspace, project_request_scope
from shared.engineering_settings_rows import registry_entry, setting_key, setting_partition
from shared.exceptions import ConflictError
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
                                                                 path: str) -> None:
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    with pytest.raises(ConflictError) as refused:
        _passes(method, path, WS_A)
    assert refused.value.code == engineering_workspace.NOT_MOVED_CODE


@pytest.mark.parametrize(('method', 'path', 'header'), [
    ('GET', '/agents/engineering/settings', WS_A), ('PUT', '/agents/engineering/setup', WS_A),
    ('GET', '/agents/engineering/spend', None), ('GET', '/agents/engineering/spend', '  '),
    ('OPTIONS', '/agents/engineering/spend', WS_A), ('GET', '/agents', WS_A), ('GET', '/workflows/wf_1', WS_A),
    ('GET', '/agents/engineeringx', WS_A), ('PUT', '/agents/engineering/settings/', WS_A),
], ids=['a-moved-read', 'a-moved-write', 'no-header', 'a-blank-header', 'a-preflight', 'the-general-agents',
        'a-workflow', 'another-path', 'a-moved-write-trailing-slash'])
def test_with_the_seam_on_everything_else_goes_on(monkeypatch: pytest.MonkeyPatch, method: str, path: str,
                                                  header: str | None) -> None:
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    assert _passes(method, path, header)


def test_where_the_module_is_off_nothing_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """Its routes answer their own 404 there, not the 409."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    monkeypatch.delenv('ENGINEERING_AGENTS')
    assert _passes('GET', '/agents/engineering/spend', WS_A)


def test_with_the_seam_off_nothing_is_refused() -> None:
    assert project_request_scope.RESOLVE is False
    assert _passes('GET', '/agents/engineering/spend', WS_A)


def test_with_the_seam_off_the_scope_is_the_deployments_whatever_the_header() -> None:
    assert engineering_workspace.engineering_scope({'headers': {'X-Workspace-Id': WS_A}}, fresh=True) == (None, None)
