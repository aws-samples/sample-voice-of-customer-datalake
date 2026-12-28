"""The erasure routes' suites' people and workspaces (test_erasure_workspace_routes.py,
test_erasure_participants_resolution.py, test_erasure_agent_memory_lift.py): two active workspaces on a moto
voc-workspaces, their members, and the settings API's erasure resolver over them."""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Final

from moto_helpers import pk_sk_table

from shared import erasure_scope
from shared.workspace_request import RequestWorkspace

WS_A: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
ADMIN_A: Final = {'sub': 'sub-ad', 'cognito:groups': 'users', 'cognito:username': 'ad'}
EDITOR_A: Final = {'sub': 'sub-ed', 'cognito:groups': 'users', 'cognito:username': 'ed'}
DEPLOYMENT_ADMIN: Final = {'sub': 'sub-dep', 'cognito:groups': 'admins', 'cognito:username': 'dep'}
USER: Final = {'sub': 'sub-us', 'cognito:groups': 'users', 'cognito:username': 'us'}
#: The default members: A's admin and editor.
A_MEMBERS: Final = ((WS_A, ADMIN_A, 'admin'), (WS_A, EDITOR_A, 'editor'))


def erasure_workspaces(members: Iterable[tuple[str, dict[str, str], str]] = A_MEMBERS) -> tuple[Any, Any]:
    """Inside ``mock_aws``: voc-workspaces (``workspaces``) with ``WS_A`` and ``WS_B`` active and each of ``members``
    (workspace, claims, role), and the erasure routes' resolver over it (it never enters a platform admin)."""
    workspaces = pk_sk_table('workspaces')
    for ws in (WS_A, WS_B):
        workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'status': 'active', 'name': ws, 'slug': ws[-6:]})
    for ws, member, role in members:
        workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': f"MEMBER#{member['sub']}", 'role': role})
    resolver = RequestWorkspace(table=lambda: workspaces, confirm_platform_admin=erasure_scope.no_platform_admin_entry)
    return workspaces, resolver
