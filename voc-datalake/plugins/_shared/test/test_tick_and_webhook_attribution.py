"""The plugin tick's fan-out and an accepted webhook delivery are attributed to their workspace (8.00.00, G8;
TENETS.md D8).

``fan_out_tick`` starts each workspace's scheduled run inside ``usage_meter.attributed(<its id>)``, so the status read,
the self-invoke and a failure's line are that workspace's, and the tick's own lines after it are the deployment's
again (the tick event attributes DEPLOYMENT, shared/ws_repo.py ``message_scope``). A webhook delivery the stored rows
accept (``_enabled_delivery``) is its workspace's from then on, the deployment's when it routes to none; a refused one
attributes nothing. The call sites are pinned in lambda/shared/test/test_usage_meter.py ``ATTRIBUTING_FUNCTIONS``.
"""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from _shared import base_ingestor, base_webhook
from _shared.test.workspace_fixtures import OTHER_WS, WS
from shared import usage_meter
from shared.exceptions import ConflictError
from shared.usage_meter import DEPLOYMENT, UNATTRIBUTED, current_attribution
from shared.workspace_routing import RoutedWorkspace
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message


@pytest.fixture(autouse=True)
def fresh_invocation() -> Iterator[None]:
    """Each test starts as a new invocation (nothing attributed)."""
    usage_meter.reset()
    yield
    usage_meter.reset()


# ── The scheduled tick's fan-out ────────────────────────────────────────────

def test_each_workspace_s_run_is_started_inside_that_workspace(monkeypatch):
    checked: list[tuple[str, str]] = []
    invoked: list[tuple[str, str]] = []
    failed: list[str] = []

    def workspace_active(scope: WorkspaceScope) -> bool:
        checked.append((scope.ws, current_attribution()))
        return True

    def invoke_self(message: dict) -> None:
        invoked.append((message[WORKSPACE_FIELD], current_attribution()))
        if message[WORKSPACE_FIELD] == OTHER_WS:
            raise ClientError({'Error': {'Code': 'TooManyRequestsException', 'Message': 'slow down'}}, 'Invoke')

    monkeypatch.setattr(base_ingestor, 'WORKSPACES_TABLE', 'voc-workspaces')
    monkeypatch.setattr(base_ingestor, '_workspaces_table', object)
    monkeypatch.setattr(base_ingestor, 'workspaces_with_plugin', lambda _table, _plugin: [WS, OTHER_WS])
    monkeypatch.setattr(base_ingestor, 'workspace_active', workspace_active)
    monkeypatch.setattr(base_ingestor, 'invoke_self', invoke_self)
    monkeypatch.setattr(base_ingestor, 'metrics', MagicMock())
    monkeypatch.setattr(base_ingestor.logger, 'exception',
                        lambda *_args, **_kwargs: failed.append(current_attribution()))
    usage_meter.attribute(None)  # the tick's own event: the deployment's

    result = base_ingestor.fan_out_tick('test_source')

    assert result == {'status': 'fanned_out', 'workspaces': 1, 'failed': 1, 'skipped': 0}
    assert checked == [(WS, WS), (OTHER_WS, OTHER_WS)]
    assert invoked == [(WS, WS), (OTHER_WS, OTHER_WS)]
    assert failed == [OTHER_WS]
    # The tick's own run goes on as the deployment's.
    assert current_attribution() == DEPLOYMENT


# ── A webhook delivery ──────────────────────────────────────────────────────

def _routed(ws: str) -> RoutedWorkspace:
    return RoutedWorkspace(scope_from_message({WORKSPACE_FIELD: ws}))


@pytest.mark.parametrize(('routed', 'attributed'), [(_routed(WS), WS), (None, DEPLOYMENT)],
                         ids=['workspace-delivery', 'deployment-delivery'])
def test_an_accepted_delivery_is_its_workspace_s(monkeypatch, routed, attributed):
    enabled: list[str] = []
    monkeypatch.setattr(base_webhook, 'require_plugin_enabled', lambda _table, ws, _plugin: enabled.append(ws))
    assert base_webhook._enabled_delivery(object(), lambda: routed) == (False, routed)
    assert enabled == ([] if routed is None else [WS])
    assert current_attribution() == attributed


def test_a_delivery_refused_by_its_plugin_switch_attributes_nothing(monkeypatch):
    def disabled(_table: object, _ws: str, _plugin: str) -> None:
        raise ConflictError('the plugin is off in this workspace')

    monkeypatch.setattr(base_webhook, 'require_plugin_enabled', disabled)
    assert base_webhook._enabled_delivery(object(), lambda: _routed(WS)) == (True, None)
    assert current_attribution() == UNATTRIBUTED
