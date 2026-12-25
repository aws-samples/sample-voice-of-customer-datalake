"""Where an engineering scope's credentials live (shared/engineering_parameters.py; 8.00.00 per workspace, D8)."""
from __future__ import annotations

import pytest

from shared import engineering_parameters as names
from shared.engineering_scope import use_scope

WS_A = 'ws_01JDA7K3M9Q2R5T8V0W4X6Y1A1'
WS_B = 'ws_01JDA7K3M9Q2R5T8V0W4X6Y1B2'
PREFIX = '/voc/engineering/'
KIRO = '/voc/engineering-kiro/api-key'


def test_the_deployments_own_scope_keeps_the_names_of_before() -> None:
    assert names.scoped_prefix(PREFIX, 'default') == PREFIX
    assert names.scoped_name(KIRO, 'default') == KIRO
    assert names.app_parameter(PREFIX, '123', 'key', 'default') == '/voc/engineering/_github-app/123/key'
    assert names.credentials_workspace_id('default') is None


def test_a_workspaces_credentials_sit_under_its_own_segment() -> None:
    assert names.scoped_prefix(PREFIX, WS_A) == f'/voc/engineering/ws/{WS_A}/'
    assert names.scoped_name(KIRO, WS_A) == f'/voc/engineering-kiro/ws/{WS_A}/api-key'
    assert names.app_parameter(PREFIX, '123', 'webhook', WS_A) == f'/voc/engineering/ws/{WS_A}/_github-app/123/webhook'
    assert names.credentials_workspace_id(WS_A) == WS_A


def test_two_workspaces_never_share_a_name() -> None:
    assert names.scoped_prefix(PREFIX, WS_A) != names.scoped_prefix(PREFIX, WS_B)
    assert names.scoped_name(KIRO, WS_A) != names.scoped_name(KIRO, WS_B)


def test_the_running_scope_is_read_at_use_time() -> None:
    assert names.scoped_prefix(PREFIX) == PREFIX
    with use_scope(WS_A):
        assert names.scoped_prefix(PREFIX) == f'{PREFIX}ws/{WS_A}/'
        assert names.scoped_name(KIRO) == f'/voc/engineering-kiro/ws/{WS_A}/api-key'
    assert names.scoped_name(KIRO) == KIRO


def test_the_engineering_scopes_own_workspace_id_keeps_the_deployments_names(monkeypatch: pytest.MonkeyPatch) -> None:
    """With -c engineeringWorkspace (default's id) that id is the deployment's own scope: its names do not move."""
    monkeypatch.setattr(names, 'ENGINEERING_SCOPE', WS_A)
    assert names.scoped_prefix(PREFIX, WS_A) == PREFIX
    assert names.scoped_prefix(PREFIX, 'default') == PREFIX
    assert names.scoped_prefix(PREFIX, WS_B) == f'{PREFIX}ws/{WS_B}/'
    assert names.app_parameter_under(f'{PREFIX}_github-app/', '9', 'webhook', None) == f'{PREFIX}_github-app/9/webhook'


@pytest.mark.parametrize('scope', ['', 'ws_short', 'WS#ws_x', '../other', 'default/'])
def test_a_scope_that_is_neither_is_refused(scope: str) -> None:
    with pytest.raises(ValueError, match='one workspace id'):
        names.scoped_prefix(PREFIX, scope)


def test_no_prefix_stays_none_and_a_path_without_its_slash_is_refused() -> None:
    assert names.scoped_prefix('', WS_A) == ''
    assert names.scoped_name('', WS_A) == ''
    with pytest.raises(ValueError, match='ends in /'):
        names.scoped_prefix('/voc/engineering', WS_A)
    with pytest.raises(ValueError, match='a path and a last segment'):
        names.scoped_name('api-key', WS_A)


@pytest.mark.parametrize(('app_id', 'leaf'), [('12/../x', 'key'), ('', 'key'), ('012', 'key'), ('12', 'secret')])
def test_an_app_parameter_names_only_an_apps_key_or_webhook(app_id: str, leaf: str) -> None:
    with pytest.raises(ValueError, match="App's"):
        names.app_parameter(PREFIX, app_id, leaf, WS_A)


def test_the_webhooks_apps_path_gives_the_same_names() -> None:
    apps = f'{PREFIX}_github-app/'
    assert names.app_parameter_under(apps, '7', 'webhook', None) == names.app_parameter(PREFIX, '7', 'webhook', 'default')
    assert names.app_parameter_under(apps, '7', 'webhook', WS_A) == names.app_parameter(PREFIX, '7', 'webhook', WS_A)
    with pytest.raises(ValueError, match='ends in _github-app/'):
        names.app_parameter_under(PREFIX, '7', 'webhook', WS_A)
