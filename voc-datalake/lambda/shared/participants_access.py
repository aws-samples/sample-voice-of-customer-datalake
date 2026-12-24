"""Who may read the deployment's participants (the owner's privacy fix, 12-02).

Participants are the deployment's (docs/participants.md): their people and emails, the lists and the asks, one
store for every workspace. So only a deployment administrator reads them. Any other signed-in caller, a workspace's
member or admin included, is refused with a 403 that says why, and nothing is read.

The gate is admin-only, not tied to the flip (``project_request_scope.RESOLVE``): lifting it when workspaces are
switched on would show every member of every workspace the deployment's people and emails. It stays until
participants are per workspace (voc-lead 17:36; the owner's call, parked with that recommendation).

A write's ``person_ids`` are an administrator's too (``refuse_person_ids``, the email probes): an id is the
deployment's people's, so anyone else names people by their address. And a list anyone else names or changes must
be their own (``refuse_others_lists``).

The participants reads call ``require_participants_reader`` as their first statement (shared/participants_routes.py,
shared/participants_ask_routes.py), and the two writes by id (a member's removal, a person's edit) ``api.require_admin``,
as the file's other admin routes do. The route-gate inventory reads both as admin gates
(api/test/test_route_admin_gates.py): ``require_participants_reader``'s shape is an ``_is_admin_check`` (pinned by
api/test/test_participants_read_gate.py), ``api.require_admin`` is its own gate primitive, pinned there.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Final

from shared import api
from shared.exceptions import AuthorizationError, NotFoundError
from shared.participants_lists import LIST_NOT_FOUND, get_lists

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


def may_read_participants(event: dict[str, Any]) -> bool:
    """Whether the caller may read the deployment's participants: a deployment administrator."""
    return api.is_admin(event)


def require_participants_reader(event: dict[str, Any]) -> None:
    """Refuse a caller who may not read the deployment's participants: anyone but a deployment administrator
    (``AuthorizationError``, a 403 with ``PARTICIPANTS_ADMIN_ONLY``)."""
    if not api.is_admin(event):
        raise AuthorizationError(PARTICIPANTS_ADMIN_ONLY)


def refuse_person_ids(event: dict[str, Any], body: Mapping[str, Any]) -> None:
    """Refuse ``person_ids`` in a write's body from anyone but a deployment administrator (``AuthorizationError``, a 403
    with ``PERSON_IDS_ADMIN_ONLY``): a list's members and an ask's recipients merge an id with its own address, so a
    held id would let a caller test an address against it (the email probes). Asked after the route's own checks."""
    if body.get('person_ids') and not may_read_participants(event):
        raise AuthorizationError(PERSON_IDS_ADMIN_ONLY)


def refuse_others_lists(event: dict[str, Any], lists: Iterable[Mapping[str, Any]]) -> None:
    """Answer a list someone else made as an unknown one (``NotFoundError``, ``LIST_NOT_FOUND``) to anyone but a
    deployment administrator: a list a caller names or changes must be their own, an ask's lists included (they
    come through ``own_lists`` too). Without it, anyone could add addresses to another's list, which its
    owner then emails, and rename it. Asked after the list was read (an unknown list is the same 404). Fails closed: a
    list that names no maker (a legacy row) is no one's but an administrator's, and a caller with no subject owns
    nothing."""
    if api.is_admin(event):
        return
    caller = api.get_caller_subject(event)
    if not caller or any(item.get('created_by') != caller for item in lists):
        raise NotFoundError(LIST_NOT_FOUND)


def own_lists(event: dict[str, Any], table: Any, list_ids: list[str]) -> dict[str, dict[str, Any]]:
    """The lists named (the deployment's), read in one batch; an unknown one, or to anyone but an administrator
    another's (``refuse_others_lists``), answers ``NotFoundError`` ``LIST_NOT_FOUND``. ``list_ids`` without repeats
    (``id_list``'s)."""
    lists = get_lists(table, list_ids, workspace=None)
    if len(lists) != len(list_ids):
        raise NotFoundError(LIST_NOT_FOUND)
    refuse_others_lists(event, lists.values())
    return lists
