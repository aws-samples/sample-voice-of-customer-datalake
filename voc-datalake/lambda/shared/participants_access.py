"""Who may read the deployment's participants (the owner's privacy fix, 12-02).

Participants are the deployment's (docs/participants.md): their people and emails, the lists and the asks, one
store for every workspace. So only a deployment administrator reads them. Any other signed-in caller, a workspace's
member or admin included, is refused with a 403 that says why, and nothing is read.

The gate is admin-only, not tied to the flip (``project_request_scope.RESOLVE``): lifting it when workspaces are
switched on would show every member of every workspace the deployment's people and emails. It stays until
participants are per workspace (voc-lead 17:36; the owner's call, parked with that recommendation).

The participants routes call ``require_participants_reader`` as their first statement (shared/participants_routes.py,
shared/participants_ask_routes.py); its shape is an admin check the route-gate inventory reads
(api/test/test_route_admin_gates.py ``_is_admin_check``, pinned by api/test/test_participants_read_gate.py).
"""
from __future__ import annotations

from typing import Any, Final

from shared import api
from shared.exceptions import AuthorizationError

#: What a refused reader is told: why, and who can (no promise of when it changes).
PARTICIPANTS_ADMIN_ONLY: Final = (
    'Participants are shared across the deployment, so only an administrator can see people, lists and asks.'
)


def may_read_participants(event: dict[str, Any]) -> bool:
    """Whether the caller may read the deployment's participants: a deployment administrator."""
    return api.is_admin(event)


def require_participants_reader(event: dict[str, Any]) -> None:
    """Refuse a caller who may not read the deployment's participants: anyone but a deployment administrator
    (``AuthorizationError``, a 403 with ``PARTICIPANTS_ADMIN_ONLY``)."""
    if not api.is_admin(event):
        raise AuthorizationError(PARTICIPANTS_ADMIN_ONLY)
