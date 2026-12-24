"""Test support for the memory workers inside a workspace (test_extraction_workspaces.py,
test_extractor_category_workspace.py)."""
from typing import Any

from api.test.moto_helpers import pk_sk_table
from memory.extractor import handler as extractor
from shared.ws_repo import WorkspaceScope


def workspace_with_editor(monkeypatch: Any, scope: WorkspaceScope, owner: str) -> Any:
    """voc-workspaces (inside the memory world's moto) with ``scope`` active, named Alpha, and ``owner`` an editor
    there, read by the extractor: the table."""
    table = pk_sk_table('workspaces')
    table.put_item(Item={'pk': f'WS#{scope.ws}', 'sk': 'META', 'status': 'active', 'name': 'Alpha'})
    table.put_item(Item={'pk': f'WS#{scope.ws}', 'sk': f'MEMBER#{owner}', 'role': 'editor'})
    monkeypatch.setattr(extractor, 'get_workspaces_table', lambda: table)
    return table
