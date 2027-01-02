"""The workspace a request acts in (docs/multi-workspace.md, "Control plane", "Request flow" and "Roles").

The web app names the workspace in the ``X-Workspace-Id`` header (looked up case-insensitively). A
workspace id is ``ws_`` plus a 26-character ULID in Crockford base32 (upper case, first character 0-7).

* No header (or an empty one): 400 ``ValidationError``.
* A malformed id, a workspace that does not exist, one whose status is not ``active`` (``deleting``), or a
  caller who is not a member: 404 ``NotFoundError``, with ONE message for all of them, so an answer never
  confirms that another team's workspace exists.
* A member gets the role of their ``MEMBER#{sub}`` row (``admin``, ``editor`` or ``viewer``); a row with any
  other role counts as no membership.
* A platform admin who is not a member, or a member below ``admin``, passes as ``admin`` (decision 2: full admin
  rights in any workspace), flagged ``platform_admin``. The token's ``platform-admins`` group only makes the caller
  a candidate: the elevation also needs the live check (``confirm_platform_admin``, the handler's call of
  shared/platform_admin.py ``is_live_platform_admin``: the live Cognito membership and an enabled account), run on
  each cache fill that would elevate, so a revoke or a disable ends new entries at once and cached ones within
  the TTL. A failed live check enters with the member's own role, or answers the one 404 for a non-member; a
  Cognito fault propagates (no entry, nothing cached). A member ``admin`` needs no elevation, so no look-up.
* The elevation is audited with a row ``AUDIT#WS#{ws}`` / ``{iso}#{random}`` (kind ``platform_admin_entry``,
  the actor's sub, the time), a conditional put, so it never overwrites a row. A non-member's entry is the elevation:
  its row is written on entering. A member's (a viewer or an editor) is not: they act as their own role until an
  access needs more (``is_workspace_admin``, ``can_edit``, shared/project_access.py ``ProjectAccess.allows``,
  ``admin_bypass``, ``membership_edits``: a write, an admin action, or a read that shows more than their role
  would, such as a project list with private projects), and the row is written then, once per cache fill
  (``record_elevation``, bound per request; ``elevation_audited``, shared by the requests the fill serves), never
  more often than a non-member's entry. A context no request resolved never acts above the member's own role. Since
  7.241.00: before, every cache fill of a member's page wrote one, needed or not (a live check: 15 rows in 5
  minutes). The partition starts with
  ``AUDIT#`` so the audit-row guard covers it (lib/utils/audit-row-guard.ts: no role may change or remove it,
  only this API's role may put one) and the role's PutItem is scoped (lib/stacks/api-workspaces-lambda.ts).
  When that row cannot be written, the entry is refused (the error propagates, nothing is cached); a retried put
  whose first attempt had landed (the same row now stored at that key) counts as written (shared/audit_rows.py).

Warm-container cache. A resolved membership is kept per ``(workspace, sub, candidate for elevation or not)`` (the
token's group, an ``elevate`` route and a caller who is not delegated) for ``MEMBERSHIP_TTL_SECONDS`` (30 s) in the
``MembershipCache`` the handler owns, so a page's burst of calls costs
two GetItems (and, for an elevated entry, the two Cognito look-ups) once. A non-member platform admin's entry writes
its audit row once per cache fill, not once per request: one row per entry and per 30 s of continued use, per warm
container; a member platform admin's, at most once per cache fill too, and only by a request that needs the
elevation (none for a fill whose requests their own role allows). Refusals are not cached, so a new membership works at once; a removed membership, a changed role, a
revoked platform admin or a workspace set to ``deleting`` takes effect within the TTL. A membership change through
the members routes (shared/workspace_members.py) drops the changed member's entry in the container that made it
(``MembershipCache.invalidate``); other warm containers keep theirs for up to the 30 s.

The table layout (``voc-workspaces``, VocCoreStack; the platform console's writes: shared/platform_workspaces.py;
the members' writes: shared/workspace_members.py):

    WS#{ws}       / META             name, slug, status
    WS#{ws}       / MEMBER#{sub}     role, invited_by, joined_at, email, name (this module reads role)
    USER#{sub}    / WS#{ws}          name, slug, role: the inverse row behind "my workspaces"
    AUDIT#WS#{ws} / {iso}#{random}   kind, actor, at: a platform admin's entry (and the workspace's creation and
                                     membership changes)

The caller's sub identifies a person: it is stored in the audit row and never logged. A delegated credential (an
MCP token, ``mcp:…``) or an agent (``agent:…``) has no membership of its own: the person it acts for does
(shared/project_access.py ``caller_from_claims``: the minter, the agent's owner), so their ``MEMBER#`` row decides
and a credential whose person was removed from the workspace gets the one 404 there. One acting for nobody gets the
404 too. Such a caller is never elevated (it carries no group) and acts at most as an ``editor`` (an admin's
credential administers nothing, as for projects).
"""
from __future__ import annotations

import secrets
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import usage_meter
from shared.api import get_caller_subject
from shared.audit_rows import put_new_audit_row
from shared.deployment_freeze import WORKSPACE_HEADER
from shared.dynamo_paging import iter_query
from shared.exceptions import AuthorizationError, NotFoundError, ServiceError, ValidationError
from shared.http_cache import request_header
from shared.logging import logger
from shared.platform_admin import is_platform_admin
from shared.project_access import WorkspaceMembership, caller_from_claims, claims_from_event, is_synthetic_subject
from shared.timestamps import now_iso

# The id's form and the keys built from it live in shared/workspace_ids.py (no request-path imports), kept importable
# from here: the request path's modules take them with the middleware.
from shared.workspace_ids import ACTIVE, is_workspace_id, ws_key
from shared.ws_repo import scope_of

# WORKSPACE_HEADER, the request header that names the workspace (HTTP header names are case-insensitive), has its one
# home in shared/deployment_freeze.py, which the resolver's own middleware imports without this module.
ROLES: Final = frozenset({'viewer', 'editor', 'admin'})
#: A workspace member's admin role (``is_workspace_admin``), as a re-check of a stored role compares it.
WORKSPACE_ADMIN: Final = 'admin'
#: On a ``USER#{sub}`` / ``WS#{ws}`` row the migration's member pass wrote (M2c): True until M3 opens default, and
#: until then ``list_my_workspaces`` leaves the row out.
MIGRATION_PENDING: Final = 'migration_pending'
#: The roles that write a workspace's data (docs/multi-workspace.md, "Roles": an editor, or an admin).
EDITING_ROLES: Final = frozenset({'editor', 'admin'})
PLATFORM_ADMIN_ENTRY: Final = 'platform_admin_entry'
MEMBERSHIP_TTL_SECONDS: Final = 30.0
#: A warm container keeps at most this many memberships; a full cache starts again empty.
MAX_CACHED_MEMBERSHIPS: Final = 1024
#: The one answer for a malformed id, a missing or deleting workspace and a caller who is not a member.
NOT_FOUND: Final = 'Workspace not found'
#: The fixed 500 of a fault while a request's workspace is resolved (a failed read, live check or entry audit), and
#: of a member platform admin's elevation audit that cannot be written when a check needs it (``_once_per_fill``).
WORKSPACE_FAULT: Final = 'Failed to open the workspace'


@dataclass(frozen=True)
class WorkspaceContext:
    """The workspace a request acts in and the caller's role there."""

    ws: str
    role: str
    name: str
    slug: str
    #: True when a platform admin entered without being a member admin (audited).
    platform_admin: bool
    #: Whose membership decided it (``member_subject``: the caller, or the person a credential or an agent acts for;
    #: since 7.101.00, for ``membership_of``). '' on a context no request resolved (an audit's, a test's).
    sub: str = ''
    #: A platform admin who is also a member: the role of their own ``MEMBER#`` row ('' otherwise). Such an entry is
    #: not audited when it is made: an access their own role allows is theirs; one that needs more is audited then
    #: (``record_elevation``).
    member_role: str = ''
    #: The audit of the elevation (``resolve_workspace`` binds it per request, never cached): None on a context no
    #: request resolved, which then never acts above ``member_role``.
    record_elevation: Callable[[], None] | None = field(default=None, compare=False, repr=False)
    #: Set once this cache fill's elevation is audited: the requests the fill serves share it, so a member's elevated
    #: use writes at most one row per fill, the grain a non-member's entry has.
    elevation_audited: list[bool] = field(default_factory=list, compare=False, repr=False)


class MembershipCache:
    """Resolved memberships of one warm container, per ``(workspace, sub, candidate or not)``, for
    ``ttl_seconds``. The third part is whether the caller is a candidate for elevation (``resolve_workspace``: the
    token's group, an ``elevate`` route and a caller who is not delegated; the live check may still refuse), not the
    token's group alone."""

    def __init__(self, ttl_seconds: float = MEMBERSHIP_TTL_SECONDS,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl = ttl_seconds
        self._clock = clock
        self._entries: dict[tuple[str, str, bool], tuple[float, WorkspaceContext]] = {}

    def get(self, ws: str, sub: str, elevation_candidate: bool = False) -> WorkspaceContext | None:
        key = (ws, sub, elevation_candidate)
        entry = self._entries.get(key)
        if entry is None:
            return None
        expires_at, context = entry
        if self._clock() >= expires_at:
            del self._entries[key]
            return None
        return context

    def put(self, ws: str, sub: str, context: WorkspaceContext, elevation_candidate: bool = False) -> None:
        if len(self._entries) >= MAX_CACHED_MEMBERSHIPS:
            self._entries.clear()
        self._entries[(ws, sub, elevation_candidate)] = (self._clock() + self._ttl, context)

    def invalidate(self, ws: str, sub: str) -> None:
        """Forget ``sub``'s membership of ``ws`` (both entries, as a candidate for elevation and not): a member added,
        changed or removed in this container is resolved again on their next request. Other warm containers keep
        theirs until the TTL ends (30 s)."""
        for elevation_candidate in (False, True):
            self._entries.pop((ws, sub, elevation_candidate), None)

    def invalidate_workspace(self, ws: str) -> None:
        """Forget every member's resolved ``ws`` in this container (a rename changes the name each holds). Other warm
        containers keep theirs until the TTL ends (30 s)."""
        for key in [key for key in self._entries if key[0] == ws]:
            del self._entries[key]


def _workspace_id(event: Mapping[str, Any]) -> str:
    value = request_header(event, WORKSPACE_HEADER)
    ws = value.strip() if isinstance(value, str) else ''
    if not ws:
        raise ValidationError('The X-Workspace-Id header is required')
    if not is_workspace_id(ws):
        raise NotFoundError(NOT_FOUND)
    return ws


def text_fields(item: Mapping[str, Any], *fields: str) -> list[str]:
    """Each ``item[field]`` that is text, else ``''``, in the order asked."""
    return [value if isinstance(value := item.get(field), str) else '' for field in fields]


#: Exactly what the resolver reads of a membership row (its role) and of a workspace's META (status, name, slug),
#: with the keys: never a member's email or name. A role may be held to attributes like these
#: (lib/utils/workspace-resolution-grants.ts ``grantWorkspaceAttributeRead``: ``dynamodb:Attributes``).
MEMBER_READ_ATTRIBUTES: Final = ('pk', 'sk', 'role')
META_READ_ATTRIBUTES: Final = ('pk', 'sk', 'status', 'name', 'slug')


def consistent_row(table: Any, pk: str, sk: str, attributes: tuple[str, ...]) -> dict:
    """One row's ``attributes``, read strongly consistent: a cache fill sees a removed member or a `deleting` status
    at once. Every attribute goes through a name placeholder (``status`` and ``name`` are reserved words)."""
    names = {f'#a{n}': attribute for n, attribute in enumerate(attributes)}
    found = table.get_item(Key={'pk': pk, 'sk': sk}, ConsistentRead=True, ProjectionExpression=', '.join(names),
                           ExpressionAttributeNames=names).get('Item')
    return found if isinstance(found, dict) else {}


def audit_key(ws: str) -> str:
    """``AUDIT#WS#{ws}``: the partition of a workspace's entry audit rows (under the audit-row guard)."""
    return f'AUDIT#{ws_key(ws)}'


def audit_sort_key(at: str) -> str:
    """``{iso}#{random}``: the sort key of a new audit row written at ``at`` (never the same twice)."""
    return f'{at}#{secrets.token_hex(8)}'


def put_workspace_audit_row(table: Any, ws: str, kind: str, fields: Mapping[str, Any]) -> None:
    """A new row of ``kind`` in ``ws``'s own audit (``AUDIT#WS#{ws}``) with ``fields`` and the time (``at``, also the
    sort key's start); raises when it cannot be written (shared/audit_rows.py ``put_new_audit_row``)."""
    at = now_iso()
    put_new_audit_row(table, {'pk': audit_key(ws), 'sk': audit_sort_key(at), 'kind': kind, **fields, 'at': at})


def _audit_platform_admin_entry(table: Any, ws: str, sub: str) -> None:
    at = now_iso()
    put_new_audit_row(table, {'pk': audit_key(ws), 'sk': audit_sort_key(at),
                              'kind': PLATFORM_ADMIN_ENTRY, 'actor': sub, 'at': at})
    logger.info('Platform admin entered a workspace', extra={'workspace_id': ws})


#: The live platform-admin check of a request (shared/platform_admin.py ``is_live_platform_admin``, bound to the
#: handler's Cognito client and user pool): True only for a platform admin now; a Cognito fault raises.
LivePlatformAdminCheck = Callable[[dict], bool]


#: The highest role a delegated credential or an agent acts with in a workspace.
DELEGATED_ROLE_CAP: Final = 'editor'


def stored_role(table: Any, ws: str, sub: str) -> str | None:
    """``sub``'s role in ``ws`` (its ``MEMBER#`` row, read strongly consistent), or None for a non-member. A platform
    admin's entry is not a role here: it is a request's, live-checked and audited, never a background worker's."""
    stored = consistent_row(table, ws_key(ws), f'MEMBER#{sub}', MEMBER_READ_ATTRIBUTES).get('role')
    return stored if isinstance(stored, str) and stored in ROLES else None


def stored_context(table: Any, ws: str, sub: str) -> WorkspaceContext | None:
    """The context ``sub`` acts in ``ws`` with now, from its stored membership (``stored_role``) while ``ws`` is
    active (``is_active``, read only for a member), or None: for a check of a workspace no request names
    (shared/request_workspace.py ``current_context``). No platform admin's entry, and no name or slug, which a caller
    never shows."""
    role = stored_role(table, ws, sub)
    if role is None or not is_active(table, ws):
        return None
    return WorkspaceContext(ws=ws, role=role, name='', slug='', platform_admin=False, sub=sub)


def is_active(table: Any, ws: str) -> bool:
    """True while ``ws`` is active (its ``META`` row, read strongly consistent): what a background worker checks before
    it goes on writing in a workspace (a deleted one's rows are being swept)."""
    return consistent_row(table, ws_key(ws), 'META', META_READ_ATTRIBUTES).get('status') == ACTIVE


def _load(table: Any, event: dict, ws: str, elevation_candidate: bool,
          confirm_platform_admin: LivePlatformAdminCheck) -> WorkspaceContext:
    sub = member_subject(event)
    role = stored_role(table, ws, sub)
    # Decision 2: a platform admin enters with full admin rights, a member with a lower role too (audited). The
    # token's group makes the caller a candidate; the live check decides (a revoked or disabled one is not).
    enters_as_platform_admin = elevation_candidate and role != 'admin' and confirm_platform_admin(event)
    if role is None and not enters_as_platform_admin:
        # Answered before the workspace row is read: a non-member costs the same one read whether or not the
        # workspace exists, so neither the answer nor its timing confirms another team's workspace.
        raise NotFoundError(NOT_FOUND)
    meta = consistent_row(table, ws_key(ws), 'META', META_READ_ATTRIBUTES)
    if meta.get('status') != ACTIVE:
        raise NotFoundError(NOT_FOUND)
    name, slug = text_fields(meta, 'name', 'slug')
    if enters_as_platform_admin:
        if role is None:
            # A non-member's entry is itself the elevation: audited now, once per cache fill.
            _audit_platform_admin_entry(table, ws, sub)
        # A member's entry is audited only when an access needs more than their own role (``_use_elevation``).
        return WorkspaceContext(ws=ws, role='admin', name=name, slug=slug, platform_admin=True, sub=sub,
                                member_role=role or '')
    return WorkspaceContext(ws=ws, role=role or '', name=name, slug=slug, platform_admin=False, sub=sub)


def _once_per_fill(cell: list[bool], record: Callable[[], None]) -> Callable[[], None]:
    """``record`` run at most once for the cache fill ``cell`` belongs to (every request it serves shares the cell); a
    failed run is not counted, so the next check tries again (and fails closed again). A DynamoDB fault answers the
    resolver's fixed ``WORKSPACE_FAULT`` (500), as a failed entry audit always has; the AWS text stays in the log."""
    def run() -> None:
        if cell:
            return
        try:
            record()
        except (ClientError, BotoCoreError) as exc:
            logger.exception('Error auditing a platform admin elevation')
            raise ServiceError(WORKSPACE_FAULT) from exc
        cell.append(True)
    return run


def _use_elevation(context: WorkspaceContext, allowed_by_member_role: bool) -> bool:
    """Whether an access the context's role allows may go on: always for an access the member's own role allows (or a
    context that is no member's elevation); for one that needs a member platform admin's elevation, once this
    request's audit row is written (``record_elevation``: its failure propagates, nothing is allowed), and never for a
    context no request resolved."""
    if allowed_by_member_role or not (context.platform_admin and context.member_role):
        return True
    if context.record_elevation is None:
        return False
    context.record_elevation()
    return True


def member_subject(event: dict) -> str:
    """Whose ``MEMBER#`` row decides the request: the caller's own sub, or the person a delegated credential or an
    agent acts for (see the module docstring); the one 404 when there is none."""
    sub = get_caller_subject(event)
    if not is_synthetic_subject(sub):
        return sub
    try:
        acting = caller_from_claims(claims_from_event(event), []).subject
    except ValueError:
        acting = ''
    if not acting or is_synthetic_subject(acting):
        raise NotFoundError(NOT_FOUND)
    return acting


def resolve_workspace(table: Any, event: dict, cache: MembershipCache, *,
                      confirm_platform_admin: LivePlatformAdminCheck, elevate: bool = True) -> WorkspaceContext:
    """The workspace ``event``'s ``X-Workspace-Id`` names and the caller's role in it (see the module docstring).

    ``confirm_platform_admin`` runs only on a cache fill where the token's group would elevate the caller.
    ``elevate=False``: the caller is resolved as no platform admin, whatever the token's group, in the cache key as
    in the load, so a non-elevating route reads (and fills) only the membership entry and never the elevated one an
    elevating route of the same container cached.
    """
    # Counted to no one until the workspace resolves (shared/usage_meter.py): a failed resolve leaves UNATTRIBUTED.
    usage_meter.attribute(usage_meter.UNATTRIBUTED)
    ws = _workspace_id(event)
    sub = member_subject(event)
    delegated = is_synthetic_subject(get_caller_subject(event))
    # The cache key's third part and the load's one value: a token that gained or lost the group is resolved again,
    # and a route without ``elevate`` never shares an entry with one that elevates. A delegated caller is never a
    # platform admin's candidate, whatever its claims carry: it acts as its person's membership only (no entry
    # audited in the person's name, no ``platform_admin`` context).
    elevation_candidate = elevate and is_platform_admin(event) and not delegated
    context = cache.get(ws, sub, elevation_candidate)
    if context is None:
        context = _load(table, event, ws, elevation_candidate, confirm_platform_admin)
        cache.put(ws, sub, context, elevation_candidate)
    if context.platform_admin and context.member_role:
        # The audit of the elevation, bound here: written only if a check needs it, once per cache fill.
        cell = context.elevation_audited
        context = replace(context, record_elevation=_once_per_fill(cell, lambda: _audit_platform_admin_entry(table, ws, sub)),
                          elevation_audited=cell)
    # The request's Bedrock calls are counted to the workspace it resolved to (shared/usage_meter.py).
    usage_meter.attribute(context.ws)
    if context.role == 'admin' and delegated:
        # A credential or an agent acts for its person at most as an editor, never as an admin (as for projects,
        # shared/project_access.py): it may write what its person may, but administers nothing. Capped after the
        # cache, which holds the person's own role (the person and their credential share the entry).
        return replace(context, role=DELEGATED_ROLE_CAP)
    return context


def membership_of(context: WorkspaceContext) -> WorkspaceMembership:
    """The access gate's membership (shared/project_access.py ``WorkspaceMembership``) of a context
    ``resolve_workspace`` resolved: its workspace, whose membership it is and the role it acts with (a platform
    admin's entry as ``admin``, a delegated caller's capped at ``editor``). The one builder a route uses (the keyword
    guard, ``MEMBERSHIP_BUILDERS``, refuses any other); a context no request resolved names nobody, which the gate
    refuses."""
    if context.platform_admin and context.member_role:
        # A platform admin who is also a member: their own role decides what needs no elevation (ProjectAccess).
        return WorkspaceMembership(scope=scope_of(context), subject=context.sub, role=context.role,
                                   member_role=context.member_role, record_elevation=context.record_elevation)
    return WorkspaceMembership(scope=scope_of(context), subject=context.sub, role=context.role)


def is_workspace_admin(context: WorkspaceContext) -> bool:
    """Whether the caller acts as ``admin`` in the workspace: a member admin, or a platform admin who entered
    (decision 2, live-checked by ``resolve_workspace``). The deployment's ``admins`` group grants nothing here."""
    return context.role == 'admin' and _use_elevation(context, context.member_role == 'admin')


def can_edit(context: WorkspaceContext) -> bool:
    """Whether the caller may write in the workspace (``EDITING_ROLES``): a member editor or admin, or a platform
    admin's entry (a viewer member's edit audited as the elevation it needs)."""
    return context.role in EDITING_ROLES and _use_elevation(context, context.member_role in EDITING_ROLES)


def require_workspace_admin(context: WorkspaceContext) -> None:
    """403 unless ``is_workspace_admin``."""
    if not is_workspace_admin(context):
        raise AuthorizationError('Workspace admin access required')


def list_my_workspaces(table: Any, sub: str) -> list[dict[str, str]]:
    """The caller's workspaces ``[{id, name, slug, role}]`` from their ``USER#{sub}`` rows, by name.

    One Query of the caller's own partition (every page). Each ``role`` is the membership row's; the role a
    platform admin acts with inside a workspace (``resolve_workspace``, decision 2) can be higher. A row whose id
    or role is not well formed is left out, and the count is logged. The rows carry no status: a workspace being deleted stays listed until the delete removes its
    rows, and entering it answers 404 (``resolve_workspace``). One exception: a row marked ``MIGRATION_PENDING``
    (default's membership M2's member pass made, shared/workspace_members.py ``add_migration_member``) is not listed,
    so nobody is sent to default while it is ``migrating``; M3's open removes the mark.
    """
    rows = iter_query(table, {
        'KeyConditionExpression': 'pk = :pk AND begins_with(sk, :ws)',
        'ExpressionAttributeValues': {':pk': f'USER#{sub}', ':ws': 'WS#'},
    })
    workspaces = []
    left_out = 0
    for row in rows:
        if row.get(MIGRATION_PENDING) is True:
            continue  # default's membership the migration made: listed only once M3 opens default
        sk, name, slug, role = text_fields(row, 'sk', 'name', 'slug', 'role')
        ws = sk.removeprefix('WS#')
        if is_workspace_id(ws) and role in ROLES:
            workspaces.append({'id': ws, 'name': name, 'slug': slug, 'role': role})
        else:
            left_out += 1
    if left_out:
        # A broken inverse row would otherwise only vanish from the picker. The count, never the caller's sub.
        logger.warning('Left out malformed my-workspaces rows', extra={'count': left_out})
    return sorted(workspaces, key=lambda workspace: (workspace['name'].casefold(), workspace['id']))
