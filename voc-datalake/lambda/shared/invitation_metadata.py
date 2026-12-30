"""The ``ClientMetadata`` an ``AdminCreateUser`` passes to the app pool's invitation trigger (lambda/auth/user_messages.py).

The trigger prints the inviter as "<name> invited you to …", and inside a workspace (8.00.00) it reads that
workspace's own brand, design system and logo and names the workspace when it set no brand. Two callers create an
account with an invitation: ``POST /users`` (api/users_handler.py, the deployment's) and ``POST
/me/workspaces/current/members`` for a new email (api/workspaces_handler.py, a workspace's).

The admin's email address is never sent, so an invitation does not expose it. ``ClientMetadata`` reaches only the
trigger (Cognito neither stores nor returns it), and only an admin API caller can set it.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Final

from shared.project_access import claims_from_event

if TYPE_CHECKING:
    from shared.workspace import WorkspaceContext

__all__ = ['invitation_metadata']

#: Longest inviter or workspace name passed (the trigger cuts its own copy to the same length).
MAX_NAME_CHARS: Final = 80


def _inviter(event: Mapping[str, Any]) -> str:
    """The inviting admin's name from their ID-token claims: ``name``, else given and family name; never an address."""
    claims = claims_from_event(event)
    parts = (claims.get('given_name'), claims.get('family_name'))
    full = ' '.join(p.strip() for p in parts if isinstance(p, str) and p.strip())
    raw_name = claims.get('name')
    name = raw_name.strip() if isinstance(raw_name, str) else ''
    return next((c for c in (name, full) if c and '@' not in c), '')[:MAX_NAME_CHARS]


def invitation_metadata(event: Mapping[str, Any], *, workspace: WorkspaceContext | None = None) -> dict[str, dict[str, str]]:
    """``{'ClientMetadata': {...}}`` for ``AdminCreateUser``: the inviter's name when the token has one, and, for a
    workspace's invitation, the workspace the request resolved (``workspace``: its id and name, never an id a body
    sent); ``{}`` when there is nothing to pass."""
    metadata: dict[str, str] = {}
    inviter = _inviter(event)
    if inviter:
        metadata['invited_by'] = inviter
    if workspace is not None:
        metadata['workspace_id'] = workspace.ws
        if workspace.name.strip():
            metadata['workspace_name'] = workspace.name.strip()[:MAX_NAME_CHARS]
    return {'ClientMetadata': metadata} if metadata else {}
