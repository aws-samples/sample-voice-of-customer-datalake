"""A request acting in one workspace, for the tests of a route that resolves it (shared/request_workspace.py).

The resolution itself is pinned by shared/test/test_request_workspace.py and, route by route, by the cross-workspace
suite (test_cross_workspace_routes.py); a route's own tests stub it with ``act_in_workspace`` to test the rest.
"""
from __future__ import annotations

from typing import Any

import pytest

from shared.workspace import WorkspaceContext

#: The workspace a stubbed request acts in.
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


#: The forms' callers: the deployment's admin, a plain user, and ``WS``'s editor, viewer and admin.
ADMIN = {'sub': 'sub-ad', 'cognito:groups': 'admins', 'cognito:username': 'ad'}
USER = {'sub': 'sub-us', 'cognito:groups': 'users', 'cognito:username': 'us'}
EDITOR = {'sub': 'sub-ed', 'cognito:groups': 'users', 'cognito:username': 'ed'}
VIEWER = {'sub': 'sub-vi', 'cognito:groups': 'users', 'cognito:username': 'vi'}
WS_ADMIN = {'sub': 'sub-wa', 'cognito:groups': 'users', 'cognito:username': 'wa'}


def seed_ws(workspaces: Any) -> None:
    """``WS`` active in a moto voc-workspaces, named ``A``, with ``EDITOR``, ``VIEWER`` and ``WS_ADMIN`` its
    members."""
    workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'status': 'active', 'name': 'A', 'slug': 'a'})
    for member, role in ((EDITOR, 'editor'), (VIEWER, 'viewer'), (WS_ADMIN, 'admin')):
        workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': f"MEMBER#{member['sub']}", 'role': role})


def act_in_workspace(monkeypatch: pytest.MonkeyPatch, handler: Any, role: str = 'admin') -> WorkspaceContext:
    """Make ``handler.request_workspace`` answer ``WS`` with ``role`` (the caller's membership there)."""
    context = WorkspaceContext(ws=WS, role=role, name='Acme Outfitters', slug='acme', platform_admin=False)
    monkeypatch.setattr(handler, 'request_workspace', lambda _event, _public_error, **_options: context)
    return context
