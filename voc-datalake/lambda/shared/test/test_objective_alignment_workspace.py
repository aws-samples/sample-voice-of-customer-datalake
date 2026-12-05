"""A workspace memory's objective alignment reads its own workspace's company objectives once the projects seam is on
(shared/memory_store.py ``objective_vectors``; company context per workspace flips with projects), the deployment's
until then, exactly as before."""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import MagicMock

import pytest

from shared import memory_store, project_request_scope
from shared.ws_repo import WorkspaceScope

WS_A: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
ROWS: Final = {
    'SETTINGS#company_context': {'updated_at': 'd', 'objectives': [{'id': 'obj_dep', 'title': 'deployment goal'}]},
    f'WS#{WS_A}#SETTINGS#company_context': {'updated_at': 'a', 'objectives': [{'id': 'obj_a', 'title': 'A goal'}]},
    f'WS#{WS_B}#SETTINGS#company_context': {'updated_at': 'b', 'objectives': [{'id': 'obj_b', 'title': 'B goal'}]},
}


def _table() -> Any:
    table = MagicMock(name='aggregates')
    table.get_item.side_effect = lambda Key, **_kw: {'Item': ROWS[Key['pk']]} if Key['pk'] in ROWS else {}
    return table


@pytest.fixture(autouse=True)
def _fresh_cache():
    memory_store.clear_objective_cache()
    yield
    memory_store.clear_objective_cache()


def _ids(workspace: WorkspaceScope | None) -> list[str]:
    return [oid for oid, _vec in memory_store.objective_vectors(_table(), lambda _t: [1.0], workspace=workspace)]


def test_with_the_seam_on_a_workspace_memory_aligns_with_its_own_objectives(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    assert _ids(WorkspaceScope(WS_A)) == ['obj_a']


def test_each_workspaces_objectives_are_cached_apart(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    assert (_ids(WorkspaceScope(WS_A)), _ids(WorkspaceScope(WS_B)), _ids(None)) == (['obj_a'], ['obj_b'], ['obj_dep'])


def test_with_the_seam_off_a_workspace_memory_aligns_with_the_deployments_objectives(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert _ids(WorkspaceScope(WS_A)) == ['obj_dep']
