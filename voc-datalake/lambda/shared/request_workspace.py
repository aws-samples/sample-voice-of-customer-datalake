"""The workspace a domain API request acts in (docs/multi-workspace.md, "Request flow", step 3).

A domain API Lambda (settings, and each one that moves into its workspace after it) calls ``request_workspace`` first
in a route. A request that names a workspace (``X-Workspace-Id``) is resolved by shared/workspace.py
``resolve_workspace`` on the ``voc-workspaces`` table its ``WORKSPACES_TABLE`` names, with this container's 30 s
membership cache and the live platform-admin check (shared/platform_admin_gate.py ``confirm_live_platform_admin``, in
the pool ``USER_POOL_ID`` names) for an entry that would elevate. So its answers are the workspaces API's: the one 404
for a malformed id, a missing or deleting workspace, or a caller who is not a member; a platform admin enters as
admin, audited (``AUDIT#WS#{ws}``: a non-member's entry when it is made, a member's only when a check uses the
elevation, since 7.241.00). ``fresh`` (a route that writes): resolved from the table, never from the warm
cache, so a member removed or demoted a moment ago in another container cannot write (the workspaces API's member
writes do the same; each fresh resolve is a new cache fill, so a
platform admin's write that needs the elevation is audited each time). A DynamoDB or Cognito fault
answers ``public_error`` (500), the AWS text only in the log. The route then keys its rows with the context's
workspace (shared/workspace_settings.py for settings).

A request that names none (no header, or a blank one) gets ``None``: the deployment as before (docs/multi-workspace.md,
"Per-workspace configuration": a web app with no workspace and a deployment from before workspaces send no header).
The route then keeps its deployment-wide row and today's rules, never a
workspace's row, so a request without the header reaches no workspace's data. It goes when every deployment runs
inside a workspace (the first workspace made at bootstrap, agreed with the multi-workspace lead).

The Lambda's role attaches the stack's workspace-resolution policy (lib/utils/workspace-resolution-grants.ts, the one
list: GetItem on ``voc-workspaces``' ``WS#*`` rows and on ``AUDIT#WS#*``, an audit row read back after a retried put;
PutItem on ``AUDIT#WS#*`` only) and has Cognito ``AdminListGroupsForUser`` and ``AdminGetUser`` on the user pool. A
Lambda that resolves only with ``elevate=False`` (no platform admin's entry: no live check, no audit row) needs only
the membership reads (``grantWorkspaceMembershipReads``: GetItem on ``WS#*``, held to the resolver's projections,
shared/workspace.py ``MEMBER_READ_ATTRIBUTES`` and ``META_READ_ATTRIBUTES``), and no Cognito.

``require_workspace_writer``: 403 for a viewer (docs/multi-workspace.md, Roles: a viewer reads, an editor writes).
``require_settings_admin``: who changes an admin's settings kind that moved into its workspace (the brand): an admin of
the workspace the request names (the deployment's ``admins`` group grants nothing there), never through a delegated
caller (an MCP token, an agent or a plan step), or, for a request that names none, the deployment's ``admins`` as
before. Both branches refuse (403), so the route-gate inventory counts it as a gate
(lambda/api/test/test_route_admin_gates.py ``GATE_PRIMITIVES``).
``board_page_workspace`` (7.514.00): the workspace a public board page names by its slug (``X-Board-Workspace``,
``names_a_board_page``), with no membership: through the platform's slug guard, active only
(shared/workspace_routing.py ``route_workspace_slug``); the boards' access (shared/feature_boards_access.py
``scope_in``) serves it to board-pool callers alone. Its Lambda needs GetItem on ``SLUG#*`` held to the
guard's attributes (lib/utils/workspace-resolution-grants.ts ``grantWorkspaceSlugGuardRead``) beside the status read.
"""
from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import usage_meter
from shared.api import require_admin
from shared.aws import get_dynamodb_resource
from shared.exceptions import AuthorizationError, ConfigurationError, ServiceError
from shared.http_cache import request_header
from shared.logging import logger
from shared.platform_admin_gate import confirm_live_platform_admin
from shared.project_gate import caller_from_event
from shared.tables import cached_table
from shared.workspace import (
    WORKSPACE_HEADER,
    MembershipCache,
    WorkspaceContext,
    can_edit,
    is_active,
    require_workspace_admin,
    resolve_workspace,
    stored_context,
    stored_role,
)
from shared.workspace_ids import ACTIVE, WORKSPACE_FIELD
from shared.workspace_routing import Unroutable, route_workspace_slug
from shared.ws_repo import WorkspaceScope, scope_from_message, scope_of, workspace_status

__all__ = ['BOARD_WORKSPACE_HEADER', 'board_page_workspace', 'current_context', 'current_members', 'current_role',
           'current_role_by_status', 'is_current_member', 'is_live_workspace', 'names_a_board_page',
           'names_a_workspace', 'request_workspace', 'require_settings_admin', 'require_workspace_writer', 'route_scope',
           'route_workspace']

#: This warm container's resolved memberships (30 s, shared/workspace.py).
_MEMBERSHIPS: Final = MembershipCache()


def _names_a_workspace(event: dict) -> bool:
    value = request_header(event, WORKSPACE_HEADER)
    return isinstance(value, str) and bool(value.strip())


def names_a_workspace(event: Mapping[str, Any]) -> bool:
    """Whether ``X-Workspace-Id`` names a workspace (a non-blank value; a blank one is the deployment's, as none), as
    ``request_workspace`` reads it: for a refusal of what a workspace cannot do yet, unresolved
    (shared/feature_boards_access.py ``refuse_in_workspace``)."""
    return _names_a_workspace(dict(event))


def request_workspace(event: dict, public_error: str, *, fresh: bool = False,
                      elevate: bool = True) -> WorkspaceContext | None:
    """The workspace ``event``'s ``X-Workspace-Id`` names and the caller's role there; ``None`` when it names none
    (the deployment as before). ``fresh``: from the table, not the warm cache. ``elevate=False``: a platform admin
    enters only with their own membership (a non-member gets the one 404), for a route whose result must act as a
    member later (an MCP token's calls carry no group). See the module docstring."""
    if not _names_a_workspace(event):
        usage_meter.attribute(None)  # the deployment as before: its Bedrock calls are the deployment's (shared/usage_meter.py)
        return None
    table = _workspaces_table()
    try:
        return resolve_workspace(table, event,
                                 MembershipCache() if fresh else _MEMBERSHIPS,
                                 confirm_platform_admin=confirm_live_platform_admin if elevate else _never,
                                 elevate=elevate)
    except (ClientError, BotoCoreError) as exc:
        # A failed read, live check or entry audit row: the entry is refused, the AWS error stays in the log.
        logger.exception('Error resolving the workspace')
        raise ServiceError(public_error) from exc


#: The header a public board page names its workspace in, by slug (7.514.00; case-insensitive, as every header; the
#: gateway's CORS lists allow it, lib/stacks/api-gateway.ts ``BOARD_WORKSPACE_HEADER``, shared/api.py).
BOARD_WORKSPACE_HEADER: Final = 'x-board-workspace'


def names_a_board_page(event: Mapping[str, Any]) -> bool:
    """Whether ``event`` carries ``X-Board-Workspace`` at all (an empty value too: it then routes nowhere)."""
    return request_header(event, BOARD_WORKSPACE_HEADER) is not None


def board_page_workspace(event: Mapping[str, Any], public_error: str) -> WorkspaceScope | None:
    """The active workspace ``event``'s ``X-Board-Workspace`` slug routes to, or None when it routes nowhere (the
    caller answers that as an unknown board). No membership is read. A failed read raises
    ``ServiceError(public_error)``, the AWS error kept in the log."""
    try:
        routed = route_workspace_slug(_workspaces_table(), request_header(event, BOARD_WORKSPACE_HEADER))
    except Unroutable:
        return None
    except (ClientError, BotoCoreError) as exc:
        logger.exception('Error resolving the board page workspace')
        raise ServiceError(public_error) from exc
    usage_meter.attribute(routed.ws)
    return routed.scope


def route_workspace(app: Any) -> WorkspaceContext | None:
    """The workspace a handler's first middleware resolved for this request (its ``workspace`` context), or None
    for a request that names none."""
    context = app.context.get('workspace')
    return context if isinstance(context, WorkspaceContext) else None


def route_scope(app: Any) -> WorkspaceScope | None:
    """``route_workspace``'s scope, for the stores (None: the deployment's)."""
    context = route_workspace(app)
    return None if context is None else scope_of(context)


def _workspaces_table() -> Any:
    """voc-workspaces (``WORKSPACES_TABLE``); ``ConfigurationError`` when it is not configured."""
    table_name = os.environ.get('WORKSPACES_TABLE', '')
    if not table_name:
        raise ConfigurationError('Workspaces table not configured')
    return cached_table(get_dynamodb_resource(), table_name)


def is_current_member(ws: str, sub: str) -> bool:
    """Whether ``sub`` is a member of ``ws`` now and ``ws`` is active (its ``MEMBER#`` row, then its ``META``, each
    read strongly consistent: shared/workspace.py ``stored_role``, ``is_active``): the check of a person a stored
    record acts for with no request to resolve (a plan's approver before each of its steps and waits,
    agents/plan_identity.py). A platform admin's entry counts for nothing here, as in a worker. A DynamoDB error
    propagates; ``ConfigurationError`` without the table."""
    return current_role(ws, sub) is not None


def is_live_workspace(ws: str, public_error: str) -> bool:
    """Whether ``ws`` is an active workspace (its ``META``, read strongly consistent: shared/workspace.py
    ``is_active``), no membership and no platform admin's entry read: a read that answers a platform admin outside
    their memberships with nothing of theirs (api/chat_handler.py ``_reading_caller``) still answers a deleted or
    unknown workspace with the one 404, as every workspace route does (7.614.00). A failed read raises
    ``ServiceError(public_error)``, the AWS error kept in the log; ``ConfigurationError`` without the table."""
    try:
        return is_active(_workspaces_table(), ws)
    except (ClientError, BotoCoreError) as exc:
        logger.exception('Error reading the workspace status')
        raise ServiceError(public_error) from exc


def current_role(ws: str, sub: str) -> str | None:
    """``sub``'s role in ``ws`` now (``stored_role``), or None for a non-member or a workspace that is not active (its
    ``META`` read only for a member). Read strongly consistent, as ``is_current_member``."""
    table = _workspaces_table()
    role = stored_role(table, ws, sub)
    return role if role is not None and is_active(table, ws) else None


def current_role_by_status(ws: str, sub: str) -> str | None:
    """``current_role``'s answer for a reader held to a member row's role and a workspace's status alone (IAM's
    ``pk``, ``sk``, ``role``, ``status``: lib/utils/workspace-resolution-grants.ts ``grantWorkspaceRoleAndStatusReads``,
    the MCP endpoint's): the ``MEMBER#`` row as ``stored_role`` reads it, then the ``META``'s status alone
    (shared/ws_repo.py ``workspace_status``), never its name or slug. Read strongly consistent."""
    table = _workspaces_table()
    role = stored_role(table, ws, sub)
    if role is None:
        return None
    return role if workspace_status(table, scope_from_message({WORKSPACE_FIELD: ws})) == ACTIVE else None


def current_context(ws: str, sub: str) -> WorkspaceContext | None:
    """The context ``sub`` acts in ``ws`` with now (``current_role``: a member of an active workspace, read strongly
    consistent), or None. For a check of a workspace no request names (an MCP credential's pin that lives in another
    workspace, shared/mcp_workspace_pin.py), so its membership comes from ``membership_of`` as a route's does. No
    platform admin's entry, and no name or slug: nothing of it is shown (shared/workspace.py ``stored_context``)."""
    return stored_context(_workspaces_table(), ws, sub)


def current_members(ws: str, subs: Iterable[str]) -> set[str]:
    """Which of ``subs`` are members of ``ws`` now: the workspace's status read once, then each one's ``MEMBER#`` row
    (one GetItem each, the resolver's own projection), strongly consistent; nobody while ``ws`` is not active."""
    wanted = list(dict.fromkeys(subs))
    table = _workspaces_table()
    if not wanted or not is_active(table, ws):
        return set()
    return {sub for sub in wanted if stored_role(table, ws, sub) is not None}


def _never(_event: dict) -> bool:
    """The live check of a resolution that does not elevate: no one enters as a platform admin. Kept as a second
    guard: ``elevate=False`` already resolves the caller as no platform admin, so this never runs unless that
    guard is broken, and then it still refuses."""
    return False


def require_workspace_writer(context: WorkspaceContext) -> None:
    """403 unless the caller writes in the workspace: an editor or an admin (a viewer reads only)."""
    if not can_edit(context):
        raise AuthorizationError('Workspace editor access required')


def require_settings_admin(event: dict, context: WorkspaceContext | None) -> None:
    """403 unless the caller is an admin of the workspace the request names, or, when it names none (``context`` is
    ``None``: the deployment as before), in the deployment's ``admins`` group."""
    if context is None:
        require_admin(event)
    else:
        _require_workspace_settings_admin(event, context)


def _require_workspace_settings_admin(event: dict, context: WorkspaceContext) -> None:
    """403 unless the caller is an admin of ``context``'s workspace (``require_workspace_admin``) acting as
    themselves: a delegated caller (an MCP token, an agent or a plan step acting for the person) never changes a
    workspace's admin settings, as it gets no full configuration view either (settings_handler ``_sees_full_config``)."""
    require_workspace_admin(context)
    if caller_from_event(event).delegated:
        raise AuthorizationError('Workspace admin settings cannot be changed by a delegated caller')
