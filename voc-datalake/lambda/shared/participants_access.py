"""Who may read the deployment's participants (the owner's privacy fix, 12-02).

Participants are the deployment's (docs/participants.md): their people and emails, the lists and the asks, one
store for every workspace. So only a deployment administrator reads them. Any other signed-in caller, a workspace's
member or admin included, is refused with a 403 that says why, and nothing is read.

The gate is admin-only, not tied to the flip (``project_request_scope.RESOLVE``): lifting it when workspaces are
switched on would show every member of every workspace the deployment's people and emails. It stays until
participants are per workspace (voc-lead 17:36; the owner's call, parked with that recommendation).

A write's ``person_ids`` are an administrator's too (``refuse_person_ids``, the email probes): an id is the
deployment's people's, so anyone else names people by their address.

The participants routes call ``require_participants_reader`` as their first statement (shared/participants_routes.py,
shared/participants_ask_routes.py), and the two writes by id (a member's removal, a person's edit)
``require_person_ids_reader``; their shape is an admin check the route-gate inventory reads
(api/test/test_route_admin_gates.py ``_is_admin_check``, pinned by api/test/test_participants_read_gate.py).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared import api
from shared.exceptions import AuthorizationError

#: What a refused reader is told: why, and who can (no promise of when it changes).
PARTICIPANTS_ADMIN_ONLY: Final = (
    'Participants are shared across the deployment, so only an administrator can see people, lists and asks.'
)


#: What a caller who names people by their id is told when only an administrator may (the email probes, 7.276.00):
#: an id is the deployment's people's, never shown to anyone else, so anyone else adds people by their address.
PERSON_IDS_ADMIN_ONLY: Final = (
    'Participants are shared across the deployment, so only an administrator can name people by their id: add them '
    'by email instead.'
)


#: What anyone else is told for a member's removal or a person's edit by id (the email probes).
PERSON_ID_WRITES_ADMIN_ONLY: Final = (
    'Participants are shared across the deployment, so only an administrator can remove or edit people by their id.'
)


def may_read_participants(event: dict[str, Any]) -> bool:
    """Whether the caller may read the deployment's participants: a deployment administrator."""
    return api.is_admin(event)


def require_participants_reader(event: dict[str, Any]) -> None:
    """Refuse a caller who may not read the deployment's participants: anyone but a deployment administrator
    (``AuthorizationError``, a 403 with ``PARTICIPANTS_ADMIN_ONLY``)."""
    if not api.is_admin(event):
        raise AuthorizationError(PARTICIPANTS_ADMIN_ONLY)


def require_person_ids_reader(event: dict[str, Any]) -> None:
    """Refuse a write by person id (the id in its path) from anyone but a deployment administrator, with
    ``PERSON_ID_WRITES_ADMIN_ONLY`` (a 403): a member's removal and a person's edit, whose answers would test a held id. Its
    shape is an admin check the route-gate inventory reads, as ``require_participants_reader``'s is."""
    if not api.is_admin(event):
        raise AuthorizationError(PERSON_ID_WRITES_ADMIN_ONLY)


def refuse_person_ids(event: dict[str, Any], body: Mapping[str, Any]) -> None:
    """Refuse ``person_ids`` in a write's body from anyone but a deployment administrator (``AuthorizationError``, a 403
    with ``PERSON_IDS_ADMIN_ONLY``): a list's members and an ask's recipients merge an id with its own address, so a
    held id would let a caller test an address against it (the email probes). Asked after the route's own checks."""
    if body.get('person_ids') and not may_read_participants(event):
        raise AuthorizationError(PERSON_IDS_ADMIN_ONLY)
