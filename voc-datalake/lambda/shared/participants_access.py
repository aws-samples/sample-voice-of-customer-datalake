"""Who may see and change a scope's participants (the owner's privacy fix, 12-02; per workspace since 8.00.00).

Participants (docs/participants.md: people and their emails, the lists, the project links and the asks) belong to the
scope a request acts in: the workspace its ``X-Workspace-Id`` names, else the deployment's (a request naming none: an
existing deployment before its migration). Each participants route opens its scope first (``participants_scope``:
shared/request_workspace.py ``request_workspace``, from the table for a write, with the live platform-admin check)
and passes ``scope.workspace`` to every store call.

- In a workspace only its admins and a platform admin who entered it (shared/workspace.py ``is_workspace_admin``)
  read or change its participants. Every other member, an editor or a viewer, is refused with a 403 that says why
  (``WORKSPACE_PARTICIPANTS_ADMIN_ONLY``), the deployment's ``admins`` group granting nothing there; a non-member
  gets the workspace's one 404. Nothing is read first.
- Outside a workspace, the deployment's ``admins`` read them (``require_participants_reader``), and any signed-in
  user still adds to and names only the lists they made (``refuse_others_lists``) and people by their address only
  (``refuse_person_ids``, the email probes): an id is the deployment's people's, so anyone else names people by their
  address. Inside a workspace those two pass, since only its admins get that far.

The participants reads (and the admin writes) call ``require_participants_reader`` as their first statement
(shared/participants_routes.py, shared/participants_ask_routes.py): the reader of a scope's participants is the one who
administers them. The route-gate inventory reads it as an admin gate (api/test/test_route_admin_gates.py: its shape is
an ``_is_admin_check``, pinned by api/test/test_participants_read_gate.py).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Final

from shared import api
from shared.exceptions import AuthorizationError, NotFoundError
from shared.participants_lists import LIST_NOT_FOUND, get_lists
from shared.project_access import WorkspaceMembership
from shared.request_workspace import request_workspace
from shared.workspace import WorkspaceContext, is_workspace_admin, membership_of
from shared.ws_repo import WorkspaceScope, scope_of

#: What a refused reader outside a workspace is told: why, and who can.
PARTICIPANTS_ADMIN_ONLY: Final = (
    'Participants are shared across the deployment, so only an administrator can see people, lists and asks.'
)

#: What a workspace's editor or viewer is told (8.00.00): a workspace's participants are its admins'.
WORKSPACE_PARTICIPANTS_ADMIN_ONLY: Final = (
    "A workspace's participants are its admins' to see and change: ask an admin of this workspace."
)

#: What a caller who names people by their id is told when only an administrator may (the email probes, 7.276.00):
#: an id is the deployment's people's, never shown to anyone else, so anyone else adds people by their address.
PERSON_IDS_ADMIN_ONLY: Final = (
    'Participants are shared across the deployment, so only an administrator can name people by their id: add them '
    'by email instead.'
)

#: What anyone but a deployment administrator is told for an admin write outside a workspace (shared/api.py
#: ``require_admin``'s words, as before).
ADMIN_WRITE_ONLY: Final = 'Admin access required'

#: A request whose workspace could not be resolved (a DynamoDB or Cognito fault; the AWS text stays in the log).
FAILED_PARTICIPANTS_WORKSPACE: Final = 'Failed to open the participants'


@dataclass(frozen=True)
class ParticipantsScope:
    """The scope a participants request acts in, and whether its caller administers it.

    ``workspace``: the stores' scope (None: the deployment's). ``context``: the resolved membership (None outside a
    workspace). ``is_admin``: the caller reads the scope's participants (a workspace's admin, always True inside one,
    since anyone else is refused before; outside, the deployment's ``admins``)."""

    workspace: WorkspaceScope | None
    context: WorkspaceContext | None
    is_admin: bool

    @property
    def membership(self) -> WorkspaceMembership | None:
        """The project gate's membership of the request (None outside a workspace)."""
        return None if self.context is None else membership_of(self.context)


def participants_scope(event: dict[str, Any], *, write: bool) -> ParticipantsScope:
    """The request's scope: the workspace ``X-Workspace-Id`` names, its membership read from the table for a ``write``
    (a member removed a moment ago writes nothing) and from the warm cache for a read; a non-member gets the one 404.
    Inside a workspace anyone but its admin (or an entered platform admin) is refused, a 403 with
    ``WORKSPACE_PARTICIPANTS_ADMIN_ONLY``. Outside one, the deployment's, ``is_admin`` its ``admins`` group."""
    context = request_workspace(event, FAILED_PARTICIPANTS_WORKSPACE, fresh=write)
    if context is None:
        return ParticipantsScope(workspace=None, context=None, is_admin=api.is_admin(event))
    if not is_workspace_admin(context):
        raise AuthorizationError(WORKSPACE_PARTICIPANTS_ADMIN_ONLY)
    return ParticipantsScope(workspace=scope_of(context), context=context, is_admin=True)


def require_participants_reader(event: dict[str, Any], *, write: bool = False) -> ParticipantsScope:
    """The request's scope (``participants_scope``) when the caller administers its participants, else a 403: inside
    a workspace ``WORKSPACE_PARTICIPANTS_ADMIN_ONLY`` (from ``participants_scope``), outside one
    ``PARTICIPANTS_ADMIN_ONLY`` for anyone but a deployment administrator (``ADMIN_WRITE_ONLY`` for a ``write``, a
    route that changes them)."""
    scope = participants_scope(event, write=write)
    if not scope.is_admin:
        raise AuthorizationError(ADMIN_WRITE_ONLY if write else PARTICIPANTS_ADMIN_ONLY)
    return scope


def refuse_person_ids(scope: ParticipantsScope, body: Mapping[str, Any]) -> None:
    """Refuse ``person_ids`` in a write's body from anyone but the scope's administrator (``AuthorizationError``, a 403
    with ``PERSON_IDS_ADMIN_ONLY``): a list's members and an ask's recipients merge an id with its own address, so a
    held id would let a caller test an address against it (the email probes). Asked after the route's own checks."""
    if body.get('person_ids') and not scope.is_admin:
        raise AuthorizationError(PERSON_IDS_ADMIN_ONLY)


def refuse_others_lists(scope: ParticipantsScope, event: dict[str, Any], lists: Iterable[Mapping[str, Any]]) -> None:
    """Answer a list someone else made as an unknown one (``NotFoundError``, ``LIST_NOT_FOUND``) to anyone but the
    scope's administrator: a list a caller names or changes must be their own, an ask's lists included (they come
    through ``own_lists`` too). Without it, anyone could add addresses to another's list, which its owner then emails,
    and rename it. Asked after the list was read (an unknown list is the same 404). Fails closed: a list that names no
    maker (a legacy row) is no one's but an administrator's, and a caller with no subject owns nothing."""
    if scope.is_admin:
        return
    caller = api.get_caller_subject(event)
    if not caller or any(item.get('created_by') != caller for item in lists):
        raise NotFoundError(LIST_NOT_FOUND)


def own_lists(scope: ParticipantsScope, event: dict[str, Any], table: Any,
              list_ids: list[str]) -> dict[str, dict[str, Any]]:
    """The lists named, the scope's, read in one batch; an unknown one, or to anyone but its administrator another's
    (``refuse_others_lists``), answers ``NotFoundError`` ``LIST_NOT_FOUND``. ``list_ids`` without repeats
    (``id_list``'s)."""
    lists = get_lists(table, list_ids, workspace=scope.workspace)
    if len(lists) != len(list_ids):
        raise NotFoundError(LIST_NOT_FOUND)
    refuse_others_lists(scope, event, lists.values())
    return lists
