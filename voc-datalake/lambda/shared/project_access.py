"""Per-project access control: visibility, ownership and invited members.

This module is the ONE place that decides who may do what to a project. It is
pure (no AWS clients) so every caller — the projects API middleware, the list
filter, the chat-context route the streaming assistant reads through, and the
MCP delegation path — reaches the same answer from the same META item.

Model (stored on the project's ``META`` item):

- ``owner_sub`` / ``owner_username`` / ``owner_email`` — the creator. Display
  fields are captured at write time; only ``owner_sub`` is ever compared.
- ``visibility`` — ``'public'`` (every signed-in user may view AND edit, which
  is the pre-permissions behaviour) or ``'private'`` (owner, invited members
  and workspace admins only).
- ``members`` — a map ``{cognito_sub: {role, username, email, added_by,
  added_at}}`` with ``role`` in ``{'viewer', 'editor'}``.

Levels, from least to most privileged: ``view`` < ``edit`` < ``manage``.
``manage`` (change visibility, invite/remove members, transfer ownership,
delete the project) belongs to the owner and to workspace admins only.

Legacy projects created before this module have no ``visibility`` and no
``owner_sub``. They read as PUBLIC, so nobody loses access on deploy, and only
an admin can manage them until an admin transfers ownership to someone.

Identity is the Cognito ``sub``. The streaming assistant forwards the caller's
own claims, so the assistant can never see or touch more than the person
chatting with it. An MCP credential arrives with the synthetic subject
``mcp:{token_id}``; it acts as the user who minted it (``voc:acting_subject``),
never as an admin, and never above ``edit``.

An autonomous agent arrives the same way with ``agent:{agent_id}``: it acts as
the agent's OWNER (``voc:acting_subject``), never as an admin, never above
``edit``. Two things only an agent principal may additionally do, both carried
as claims the agents runtime sets on a direct (IAM-authorised) invoke:

- create a project owned by somebody else (``voc:agent_owner_sub`` — the
  category owner the run hands off to) with invited editors
  (``voc:agent_editor_subs``); the project records ``created_by_agent``;
- keep EDIT on the projects it created (``created_by_agent`` equals its agent
  id) even though its acting owner is not a member of them.

A run of a workspace's agent also carries ``voc:workspace`` (``AGENT_WORKSPACE_CLAIM``), the run's own workspace (the
runtime's bound scope, agents/principal.py ``agent_claims``): the one workspace where the agent may act, under the same
rules (as its owner, never admin, at most editor). Without that claim an agent acts in no workspace.

API Gateway builds ``requestContext.authorizer.claims`` from the verified JWT
alone, so none of these claims can be produced by a browser.

Everything above is the deployment's policy. A project kept in a workspace
(``WS#{ws}#PROJECT#{id}``, docs/multi-workspace.md "3h, the switch"; since
7.101.00) is decided from the caller's membership of THAT workspace, which the
route resolved and hands in as a ``WorkspaceMembership``: its admin bypass is
the workspace's admin role (a platform admin's audited entry included), never
the deployment's ``admins``; ``public`` means the workspace's members; the
owner and the members map count only while the person is still a member, the
workspace's viewer role caps them at view; a non-member, and an agent of
another workspace (or of none), get nothing. An agent running in that workspace
acts as its owner's membership there (capped at editor) and keeps edit on the
projects it created there, as in the deployment (8.00.00: the seeded Autonomous
Product agent runs in every workspace). The projects API's routes pass it for a request inside a workspace once
the projects' switch is on (``-c workspacesNative``, detected when unset: on for
a new deployment, off for an existing one).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Final

# claim_text(claims, key): the trimmed string claim ``key``, or '' for an absent or non-string one.
from shared.dynamo_values import trimmed_text as claim_text
from shared.project_keys import PROJECT_GATE_STORE, NotPerWorkspaceError, project_id_of, project_pk
from shared.ws_repo import is_workspace_key

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope

VISIBILITY_PUBLIC: Final = 'public'
VISIBILITY_PRIVATE: Final = 'private'
VISIBILITIES: Final = frozenset({VISIBILITY_PUBLIC, VISIBILITY_PRIVATE})
# New projects are private unless the creator chooses otherwise: the safe
# default for anything that may hold customer verbatims.
DEFAULT_NEW_PROJECT_VISIBILITY: Final = VISIBILITY_PRIVATE

ROLE_VIEWER: Final = 'viewer'
ROLE_EDITOR: Final = 'editor'
ROLE_OWNER: Final = 'owner'
ROLE_ADMIN: Final = 'admin'
MEMBER_ROLES: Final = frozenset({ROLE_VIEWER, ROLE_EDITOR})

LEVEL_VIEW: Final = 'view'
LEVEL_EDIT: Final = 'edit'
LEVEL_MANAGE: Final = 'manage'
_LEVEL_RANK: Final = {
    LEVEL_VIEW: 1,
    LEVEL_EDIT: 2,
    # Only the order matters; any rank above edit's is the same policy.
    LEVEL_MANAGE: 3,  # pragma: no mutate
}
_ROLE_LEVEL: Final = {
    ROLE_VIEWER: LEVEL_VIEW,
    ROLE_EDITOR: LEVEL_EDIT,
    ROLE_OWNER: LEVEL_MANAGE,
    ROLE_ADMIN: LEVEL_MANAGE,
}

MAX_PROJECT_MEMBERS: Final = 100

# The subject namespace of an MCP-token principal; shared.mcp_delegate mints subjects with it.
DELEGATED_SUBJECT_PREFIX: Final = 'mcp:'
# Claim the MCP Lambda sets to the minting user's sub. Honoured ONLY when the
# subject carries the delegated prefix, which a Cognito sub (a UUID) never does,
# and which only an IAM-authorised direct invoke can produce — API Gateway
# builds `requestContext.authorizer.claims` from the verified JWT alone.
ACTING_SUBJECT_CLAIM: Final = 'voc:acting_subject'
# Claim the GLOBAL MCP Lambda (api/mcp_global_handler.py) adds to the call of an admin-only tool, after it has
# verified, per call, that the token is a write token minted by an administrator who is STILL an administrator in
# Cognito: its value is the ONE operation the tool serves, one of MCP_DELEGATED_OPS, so a route admits the call for its
# own operation only (delegated_op_allowed). Honoured only beside a delegated `mcp:` subject acting for a person — API
# Gateway never produces either from a JWT. One claim for every such tool since 7.71.01 (before: `voc:mcp_agent_run`
# for the admin-only actions and `voc:mcp_engineering` for the engineering ones).
MCP_OP_CLAIM: Final = 'voc:mcp_op'
#: Every operation ``MCP_OP_CLAIM`` may name. The admin-only MCP actions: Run now on an agent (``agents_run``, POST
#: /agents/{id}/run) and the leadership view (``insights_get_adoption``, GET /metrics/adoption, the deployment's only).
#: The engineering operations a global-MCP write token may reach (7.53.00, "MCP for runs"), and nothing else of the
#: engineering routes: list the runs, read one run and its retrospective, steer it through its orchestrator, ask for a
#: Run now (which waits for an administrator's confirm in the app). Never a signal, a go, a restart, a Stop, an approval,
#: the registry, the connections, the dial or a request's confirm or decline.
MCP_DELEGATED_OPS: Final = frozenset({
    'agents_run', 'insights_get_adoption', 'runs_list', 'run_get', 'run_analysis', 'run_steer', 'run_request'})
ADMIN_GROUP: Final = 'admins'

# The autonomous-agent principal (see the module docstring). Like the MCP
# prefix, it can never collide with a Cognito sub (a UUID).
AGENT_SUBJECT_PREFIX: Final = 'agent:'
# Every synthetic subject namespace. A synthetic subject never owns, is never a
# member, and is never what another synthetic principal acts as.
SYNTHETIC_SUBJECT_PREFIXES: Final = (DELEGATED_SUBJECT_PREFIX, AGENT_SUBJECT_PREFIX)
# Honoured ONLY for an `agent:` subject, and only by project creation.
AGENT_OWNER_CLAIM: Final = 'voc:agent_owner_sub'
AGENT_EDITORS_CLAIM: Final = 'voc:agent_editor_subs'  # comma-separated subs
MAX_AGENT_EDITORS: Final = 10
#: The run's own workspace, on an ``agent:`` principal of a workspace's run (agents/principal.py ``agent_claims``; the
#: claim plans carry too, agents/plan_identity.py ``WORKSPACE_CLAIM``). Honoured ONLY for an ``agent:`` subject: the one
#: workspace the agent's project access is decided in (``workspace_admits``).
AGENT_WORKSPACE_CLAIM: Final = 'voc:workspace'
# META attribute recording the agent that created a project. Written only by
# create_project for an agent principal; update_project's allowlist never sets it.
CREATED_BY_AGENT_ATTRIBUTE: Final = 'created_by_agent'
_MAX_AGENT_ID_LENGTH: Final = 64


def is_synthetic_subject(sub: object) -> bool:
    """True for a service subject (``mcp:`` / ``agent:``), never a person."""
    return isinstance(sub, str) and sub.startswith(SYNTHETIC_SUBJECT_PREFIXES)

# META attributes this module reads. Exposed so readers can project only these.
ACCESS_ATTRIBUTES: Final = (
    'owner_sub', 'owner_username', 'owner_email', 'visibility', 'members',
    CREATED_BY_AGENT_ATTRIBUTE,
)
# `pk` is projected so a legacy META carrying none of the access attributes still
# comes back as a non-empty item (an empty projection reads as "missing").
_GATE_PROJECTION: Final = ', '.join(['pk', *ACCESS_ATTRIBUTES, '#status', '#deleting'])


def meta_gate_read(project_id: str, deletion_attribute: str, *, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """``get_item`` kwargs for the strongly consistent META read an access gate makes (the scope's ``META``).

    Shared by every Lambda that gates on a project (projects API, ballots), so
    they read the same attributes the same way. ``deletion_attribute`` is passed
    in to keep this module free of shared/project_writes.py (it imports only the
    key builder).
    """
    return {
        'Key': {'pk': project_pk(project_id, workspace=workspace), 'sk': 'META'},
        'ConsistentRead': True,
        'ProjectionExpression': _GATE_PROJECTION,
        'ExpressionAttributeNames': {
            '#status': 'status',
            '#deleting': deletion_attribute,
        },
    }


@dataclass(frozen=True)
class Caller:
    """The authenticated principal a request is evaluated for.

    ``subject`` is the Cognito sub permissions are evaluated against. For an MCP
    credential it is the minter's sub (or ``''`` when the token predates
    ``created_by``, which leaves only public projects reachable).
    """

    subject: str
    is_admin: bool = False
    username: str = ''
    email: str = ''
    delegated: bool = False
    # Set only for an `agent:` principal (see caller_from_claims).
    agent_id: str = ''
    agent_owner_sub: str = ''
    agent_editor_subs: tuple[str, ...] = ()
    #: The workspace the agent's run belongs to (``AGENT_WORKSPACE_CLAIM``), '' for the deployment's run.
    agent_workspace: str = ''


class WorkspaceMembershipError(NotPerWorkspaceError):
    """A project reached the gate in the wrong scope: a membership that is not its workspace's and its caller's (none
    for a workspace's project, another workspace's, another person's or nobody's, or one for the deployment's
    project), or a ``META`` of another scope than the one named. A programming error (500), never decided as the
    deployment's project or as a non-member's."""


@dataclass(frozen=True)
class WorkspaceMembership:
    """The caller's membership of the workspace a project lives in, as the request resolved it.

    Built only by shared/workspace.py ``membership_of`` from ``resolve_workspace``'s context (a static check holds
    every other module to it): ``scope`` the resolved workspace, ``subject`` whose ``MEMBER#`` row decided it (the
    caller's ``Caller.subject``: the person a credential acts for), ``role`` that row's role (``admin``, ``editor`` or
    ``viewer``; a platform admin who entered is ``admin``, live-checked there, and audited there for a non-member, else
    when an access here needs more than ``member_role``; a delegated caller's is
    capped at ``editor`` there), or None for no membership. The role is the one the route resolved: from the 30 s
    membership cache, or from the table when the route resolves fresh, so a removed member loses the project within
    those 30 s, at once on a fresh resolve. The gate reads no workspace table of its own. Any other role is none.
    """

    scope: WorkspaceScope
    subject: str
    role: object
    #: A platform admin who is also a member: their own row's role, which decides the project access the elevation is
    #: not needed for (``ProjectAccess.allows``); None otherwise.
    member_role: object = None
    #: That request's audit of the elevation (shared/workspace.py ``record_elevation``), run when an access needs it.
    record_elevation: Callable[[], None] | None = field(default=None, compare=False, repr=False)


#: The workspace roles (shared/workspace.py ``ROLES``), spelled like the project roles they share names with.
_WORKSPACE_ROLES: Final = frozenset({ROLE_VIEWER, ROLE_EDITOR, ROLE_ADMIN})


def workspace_admits(caller: Caller, membership: WorkspaceMembership) -> bool:
    """Whether a workspace's project may be decided for ``caller`` at all: a member there (``membership`` names one
    of the workspace's roles; anything else is no membership; an agent's is its owner's, capped at editor), and, for
    an agent, only in its own run's workspace (``Caller.agent_workspace``: since 8.00.00 a workspace's agents run in
    it, so an agent of another workspace, or of the deployment, gets nothing here, D8). The one predicate of the
    gate's early 404 and the policy."""
    role = membership.role
    if not isinstance(role, str) or role not in _WORKSPACE_ROLES:
        return False
    return not caller.agent_id or caller.agent_workspace == membership.scope.ws


def admin_bypass(caller: Caller, membership: WorkspaceMembership | None) -> bool:
    """Whether ``caller`` holds the projects' admin bypass: for the deployment's project (no ``membership``) its
    ``admins`` group (never a delegated credential's: ``caller_from_claims`` gives one no group), in a workspace only
    that workspace's admin role (a platform admin's audited entry included; a delegated caller's is capped at editor
    when it is resolved), never the deployment's ``admins``. The one predicate the policy and the owner transfer use."""
    if not _holds_admin_bypass(caller, membership):
        return False
    if membership is None or not isinstance(membership.member_role, str) or membership.member_role == ROLE_ADMIN:
        return True
    # A platform admin who is a member below admin holds the bypass only through the elevation: audited first (its
    # failure propagates), and refused when no request bound an audit.
    if membership.record_elevation is None:
        return False
    membership.record_elevation()
    return True


#: The workspace roles that write (shared/workspace.py ``EDITING_ROLES``).
_WORKSPACE_EDITING_ROLES: Final = frozenset({ROLE_EDITOR, ROLE_ADMIN})


def membership_edits(membership: WorkspaceMembership) -> bool:
    """Whether ``membership`` may write in its workspace (an editor or an admin role). A platform admin who is a viewer
    member writes only through the elevation: audited first (its failure propagates), refused without an audit."""
    if membership.role not in _WORKSPACE_EDITING_ROLES:
        return False
    if not isinstance(membership.member_role, str) or membership.member_role in _WORKSPACE_EDITING_ROLES:
        return True
    if membership.record_elevation is None:
        return False
    membership.record_elevation()
    return True


def is_elevated(membership: WorkspaceMembership | None) -> bool:
    """Whether ``membership`` is a platform admin's elevation over their own lower member role."""
    return membership is not None and isinstance(membership.member_role, str) and membership.member_role != membership.role


def shows_admin_bypass(caller: Caller, membership: WorkspaceMembership | None) -> bool:
    """Whether a view may show ``caller`` the admin bypass's controls (``admin_bypass`` without its audit). Showing is
    not acting: the route that acts runs ``admin_bypass``, which audits. Never a decision."""
    return _holds_admin_bypass(caller, membership)


def _holds_admin_bypass(caller: Caller, membership: WorkspaceMembership | None) -> bool:
    """``admin_bypass`` as the policy computes a role (no audit: computing an access is not using it)."""
    if membership is None:
        return caller.is_admin
    return workspace_admits(caller, membership) and membership.role == ROLE_ADMIN


def require_membership(caller: Caller, *, workspace: WorkspaceScope | None,
                       membership: WorkspaceMembership | None) -> None:
    """Refuse (``WorkspaceMembershipError``) unless ``membership`` fits: None for the deployment's project, else
    ``workspace``'s own and ``caller``'s (its ``subject``, a non-empty text: a credential acting for nobody has no
    membership anywhere)."""
    if membership is None:
        fits = workspace is None
    else:
        subject = membership.subject
        fits = membership.scope == workspace and bool(subject) and subject == caller.subject
    if not fits:
        raise WorkspaceMembershipError(
            f"{PROJECT_GATE_STORE} decides a workspace's project from the caller's membership of that workspace "
            'only, and the deployment\'s without one')


def _require_meta_in_scope(meta: Mapping[str, Any], workspace: WorkspaceScope | None) -> None:
    """Refuse (``WorkspaceMembershipError``) a ``META`` of another scope than ``workspace``: a workspace's (``WS#``
    key) read as the deployment's, or anything but that workspace's own project partition read as its project. A
    deployment META carrying no ``pk`` reads as before (the policy's callers and fixtures that project it away)."""
    partition = meta.get('pk')
    fits = (not is_workspace_key(partition) if workspace is None
            else project_id_of(partition, workspace=workspace) is not None)
    if not fits:
        raise WorkspaceMembershipError(
            f"{PROJECT_GATE_STORE} refuses another scope's META: a project is decided only in the scope it is kept in")


@dataclass(frozen=True)
class ProjectAccess:
    """The caller's effective permissions on one project.

    For a platform admin who is also a member of the project's workspace, ``member_role`` is the role their own
    membership gives (``elevated`` True): an access it allows is theirs, one only the elevation allows is audited
    first (``record_elevation``, once a request; its failure propagates) and refused when there is none to run. What a
    view shows (``to_dict``) is never an access, so it audits nothing."""

    role: str | None
    member_role: str | None = None
    elevated: bool = False
    record_elevation: Callable[[], None] | None = field(default=None, compare=False, repr=False)

    @property
    def level(self) -> str | None:
        return _ROLE_LEVEL.get(self.role) if self.role else None

    @staticmethod
    def _reaches(role: str | None, level: str) -> bool:
        mine = _ROLE_LEVEL.get(role) if role else None
        return mine is not None and _LEVEL_RANK[mine] >= _LEVEL_RANK[level]

    def allows(self, level: str) -> bool:
        mine = self.level
        if mine is None or _LEVEL_RANK[mine] < _LEVEL_RANK[level]:
            return False
        if not self.elevated or self._reaches(self.member_role, level):
            return True
        if self.record_elevation is None:
            return False
        self.record_elevation()
        return True

    @property
    def can_view(self) -> bool:
        return self.allows(LEVEL_VIEW)

    @property
    def can_edit(self) -> bool:
        return self.allows(LEVEL_EDIT)

    @property
    def can_manage(self) -> bool:
        return self.allows(LEVEL_MANAGE)

    def member_allows(self, level: str) -> bool:
        """Whether the caller's OWN access reaches ``level`` (a member platform admin's membership, never the
        elevation), with no audit: what a view decides to show them as a member (an email, a row), never an access
        decision (that is ``allows``)."""
        return self._reaches(self.member_role if self.elevated else self.role, level)

    def to_dict(self) -> dict[str, Any]:
        """What a view shows: the effective role's permissions, without auditing (showing is not acting)."""
        return {
            'role': self.role,
            'can_view': self._reaches(self.role, LEVEL_VIEW),
            'can_edit': self._reaches(self.role, LEVEL_EDIT),
            'can_manage': self._reaches(self.role, LEVEL_MANAGE),
        }


def claims_from_event(event: Mapping[str, Any]) -> Mapping[str, Any]:
    """The API Gateway authorizer claims, or ``{}`` for any malformed shape."""
    request_context = event.get('requestContext')
    authorizer = request_context.get('authorizer') if isinstance(request_context, Mapping) else None
    claims = authorizer.get('claims') if isinstance(authorizer, Mapping) else None
    return claims if isinstance(claims, Mapping) else {}


def caller_from_claims(
    claims: Mapping[str, Any], groups: list[str],
) -> Caller:
    """Build a Caller from authorizer claims plus already-parsed groups.

    Raises ValueError when there is no subject at all; callers translate that
    into their own fail-closed error (the API layer already refused a blank sub
    before reaching here).
    """
    sub = claim_text(claims, 'sub')
    if not sub:
        raise ValueError('caller has no subject')
    if sub.startswith(AGENT_SUBJECT_PREFIX):
        return _agent_caller(claims, sub[len(AGENT_SUBJECT_PREFIX):])
    if sub.startswith(DELEGATED_SUBJECT_PREFIX):
        acting = claim_text(claims, ACTING_SUBJECT_CLAIM)
        if is_synthetic_subject(acting):
            acting = ''  # a credential can never act as another credential
        return Caller(subject=acting, is_admin=False, delegated=True)
    return Caller(
        subject=sub,
        is_admin=ADMIN_GROUP in groups,
        username=claim_text(claims, 'cognito:username') or claim_text(claims, 'username'),
        email=claim_text(claims, 'email'),
    )


def _human_sub(value: str) -> str:
    """``value`` when it can name a person, else ``''`` (blank or synthetic)."""
    return '' if not value or is_synthetic_subject(value) else value


def delegated_op_allowed(claims: Mapping[str, Any], op: str) -> bool:
    """True for a global-MCP call the MCP Lambda has cleared for exactly operation ``op``, one of
    ``MCP_DELEGATED_OPS``: an admin-only action (``agents_run``, ``insights_get_adoption``) or an engineering run
    operation (7.53.00).

    The delegated path to those operations, and deliberately narrow: an ``mcp:`` subject, acting for a real person,
    carrying ``MCP_OP_CLAIM`` equal to ``op`` (a call cleared for one operation never passes for another). The claim is
    never forwarded from a request; the MCP Lambda adds it from the stored token row after its own per-call admin check.
    The principal is still not an admin: a route that admits it does so for its one operation, and records who it is.
    """
    return (
        op in MCP_DELEGATED_OPS
        and claim_text(claims, 'sub').startswith(DELEGATED_SUBJECT_PREFIX)
        and claim_text(claims, MCP_OP_CLAIM) == op
        and bool(_human_sub(claim_text(claims, ACTING_SUBJECT_CLAIM)))
    )


def mcp_via(caller: Caller, claims: Mapping[str, Any]) -> str | None:
    """``mcp:<token>`` for a global-MCP call (its delegated subject, what an engineering route records as ``via``),
    None for anyone else."""
    sub = claim_text(claims, 'sub')
    return sub if caller.delegated and sub.startswith(DELEGATED_SUBJECT_PREFIX) else None


def _agent_caller(claims: Mapping[str, Any], agent_id: str) -> Caller:
    """An ``agent:{agent_id}`` principal: acts as its owner, never admin.

    Groups are ignored entirely (an agent never administers). The owner and
    editor claims are dropped when they name a synthetic subject, so an agent
    can never hand a project to a credential or to another agent.
    """
    if not agent_id or len(agent_id) > _MAX_AGENT_ID_LENGTH or ',' in agent_id:
        raise ValueError('agent principal has no usable agent id')
    editors: list[str] = []
    for raw in claim_text(claims, AGENT_EDITORS_CLAIM).split(','):
        sub = _human_sub(raw.strip())
        if sub and sub not in editors:
            editors.append(sub)
    return Caller(
        subject=_human_sub(claim_text(claims, ACTING_SUBJECT_CLAIM)),
        is_admin=False,
        delegated=True,
        agent_id=agent_id,
        agent_owner_sub=_human_sub(claim_text(claims, AGENT_OWNER_CLAIM)),
        agent_editor_subs=tuple(editors[:MAX_AGENT_EDITORS]),
        agent_workspace=claim_text(claims, AGENT_WORKSPACE_CLAIM),
    )


def project_visibility(meta: Mapping[str, Any]) -> str:
    """Stored visibility, with legacy (absent/unknown) projects reading public."""
    value = meta.get('visibility')
    return value if value in VISIBILITIES else VISIBILITY_PUBLIC


def project_members(meta: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """The members map, dropping malformed entries rather than trusting them."""
    raw = meta.get('members')
    if not isinstance(raw, Mapping):
        return {}
    members: dict[str, dict[str, Any]] = {}
    for sub, entry in raw.items():
        if (
            isinstance(sub, str) and sub
            and isinstance(entry, Mapping)
            and entry.get('role') in MEMBER_ROLES
        ):
            members[sub] = dict(entry)
    return members


def resolve_access(meta: Mapping[str, Any] | None, caller: Caller, *,
                   workspace: WorkspaceScope | None,
                   membership: WorkspaceMembership | None) -> ProjectAccess:
    """Effective access for ``caller`` on the project described by ``meta``.

    ``meta`` of None (missing project) yields no access; existence checks and
    tombstones are the caller's concern so this stays a pure policy function.

    The deployment's project (``workspace`` None, ``membership`` None) by the deployment's policy, as before: its
    ``admins`` group, ``public`` for every signed-in user. A workspace's project (docs/multi-workspace.md, "3h, the
    switch"; since 7.101.00) only from ``membership``, the caller's of that workspace: see ``_workspace_role``. Either
    way ``meta`` must be the scope's own (``_require_meta_in_scope``) and ``membership`` the scope's and the caller's
    (``require_membership``), else ``WorkspaceMembershipError``.
    """
    require_membership(caller, workspace=workspace, membership=membership)
    if not meta:
        return ProjectAccess(role=None)
    _require_meta_in_scope(meta, workspace)
    role = _base_role(meta, caller) if membership is None else _workspace_role(meta, caller, membership)
    if caller.delegated and role in (ROLE_OWNER, ROLE_ADMIN):
        # A bearer credential acts for its minter but never administers.
        role = ROLE_EDITOR
    if is_elevated(membership) and membership is not None and isinstance(membership.member_role, str):
        # A platform admin who is also a member (never a delegated caller: it is never elevated): the access their own
        # membership gives, beside the elevated one, so only an access that needs the elevation is audited.
        own = _workspace_role(meta, caller, replace(membership, role=membership.member_role))
        return ProjectAccess(role=role, member_role=own, elevated=True, record_elevation=membership.record_elevation)
    return ProjectAccess(role=role)


def _owner_role(meta: Mapping[str, Any], caller: Caller) -> str | None:
    """``owner`` for the project's owner (a real subject equal to ``owner_sub``), else None."""
    subject = caller.subject
    owner = meta.get('owner_sub')
    return ROLE_OWNER if subject and isinstance(owner, str) and owner == subject else None


def _member_role(meta: Mapping[str, Any], caller: Caller) -> str | None:
    """The caller's role in the project's members map, or None."""
    member = project_members(meta).get(caller.subject) if caller.subject else None
    return member.get('role') if member else None


def _base_role(meta: Mapping[str, Any], caller: Caller) -> str | None:
    """The deployment's policy: the owner, the deployment's admins, an agent on what it created, public, members."""
    if owner := _owner_role(meta, caller):
        return owner
    if admin_bypass(caller, None):
        return ROLE_ADMIN
    if caller.agent_id and meta.get(CREATED_BY_AGENT_ATTRIBUTE) == caller.agent_id:
        # The agent keeps working on what it created after handing it off.
        return ROLE_EDITOR
    if project_visibility(meta) == VISIBILITY_PUBLIC:
        # Public grants edit to every signed-in user; membership cannot lower it.
        return ROLE_EDITOR
    return _member_role(meta, caller)


def _workspace_role(meta: Mapping[str, Any], caller: Caller, membership: WorkspaceMembership) -> str | None:
    """The caller's role on a workspace's project, from their membership of that workspace. In this order:

    1. a non-member, or an agent of another run's scope (``workspace_admits``), gets nothing, whatever the project
       says: the deployment's ``admins`` group, ``public``, the owner or a members entry of someone since removed from
       the workspace, and ``created_by_agent``;
    2. the owner;
    3. the workspace's admin role (its admin bypass);
    4. the agent that created the project (``created_by_agent``), an editor, as in the deployment;
    5. on a ``public`` project, an editor (public means the workspace's members);
    6. the members map;
    7. the workspace's viewer role is a project viewer ("Roles": a viewer reads the projects shared with them and
       comments on their documents, the VIEW routes of ``_ROUTE_OVERRIDES``), so it caps whatever 2 to 6 gave at
       viewer.

    A delegated credential is then capped at editor by ``resolve_access``, as in the deployment.
    """
    if not workspace_admits(caller, membership):
        return None
    workspace_role = membership.role
    role = _owner_role(meta, caller)
    if role is None and _holds_admin_bypass(caller, membership):
        role = ROLE_ADMIN
    if role is None and caller.agent_id and meta.get(CREATED_BY_AGENT_ATTRIBUTE) == caller.agent_id:
        role = ROLE_EDITOR
    if role is None and project_visibility(meta) == VISIBILITY_PUBLIC:
        role = ROLE_EDITOR
    if role is None:
        role = _member_role(meta, caller)
    return ROLE_VIEWER if role and workspace_role == ROLE_VIEWER else role


def public_owner(meta: Mapping[str, Any]) -> dict[str, str] | None:
    owner = meta.get('owner_sub')
    if not isinstance(owner, str) or not owner:
        return None
    return {
        'sub': owner,
        'username': str(meta.get('owner_username') or ''),
        'email': str(meta.get('owner_email') or ''),
    }


def public_members(meta: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Members as a stable, client-facing list (sorted by username then sub)."""
    rows = [
        {
            'sub': sub,
            'role': entry['role'],
            'username': str(entry.get('username') or ''),
            'email': str(entry.get('email') or ''),
            'added_by': str(entry.get('added_by') or ''),
            'added_at': str(entry.get('added_at') or ''),
        }
        for sub, entry in project_members(meta).items()
    ]
    return sorted(rows, key=lambda row: (row['username'].lower(), row['sub']))


def sharing_summary(meta: Mapping[str, Any], caller: Caller, *, workspace: WorkspaceScope | None,
                    membership: WorkspaceMembership | None) -> dict[str, Any]:
    """Computed, never-stored fields every project read attaches to META; its ``access`` decided in the project's
    scope (``resolve_access``)."""
    return {
        'visibility': project_visibility(meta),
        'owner': public_owner(meta),
        'access': resolve_access(meta, caller, workspace=workspace, membership=membership).to_dict(),
        'member_count': len(project_members(meta)),
    }


def owner_attributes(caller: Caller) -> dict[str, str]:
    """META attributes recording ``caller`` as a new project's owner."""
    if not caller.subject or caller.delegated:
        raise ValueError('only a signed-in user can own a project')
    return {
        'owner_sub': caller.subject,
        'owner_username': caller.username,
        'owner_email': caller.email,
    }


def agent_project_owner_sub(caller: Caller) -> str:
    """Who owns a project an agent principal creates.

    The handoff target (``voc:agent_owner_sub``) when given, else the agent's
    owner (the acting subject). Raises ValueError for any non-agent caller or
    when neither names a person — the caller translates that into a refusal.
    """
    if not caller.agent_id:
        raise ValueError('only an agent principal may name a project owner')
    owner = caller.agent_owner_sub or caller.subject
    if not owner:
        raise ValueError('agent principal has no owner to hand the project to')
    return owner


def validate_visibility(value: object) -> str:
    if value not in VISIBILITIES:
        raise ValueError("visibility must be 'public' or 'private'")
    return str(value)


def validate_member_role(value: object) -> str:
    if value not in MEMBER_ROLES:
        raise ValueError("role must be 'viewer' or 'editor'")
    return str(value)


# --------------------------------------------------------------------------
# Route policy: which level each /projects/{id}/... route requires.
# --------------------------------------------------------------------------

# First path segments under /projects that are NOT project ids. These routes are
# workspace-wide and keep their own checks (prioritization uses require_admin
# and per-reviewer subjects; the Documents Library, shared/library_routes.py, its
# scope's roles; the voice sessions' month, shared/voice_session_routes.py, admins).
NON_PROJECT_SEGMENTS: Final = frozenset({'prioritization', 'library', 'voice'})
#: The segments never a project's id: the Documents Library's (shared/library_routes.py) and the voice sessions'
#: month (shared/voice_session_routes.py, 7.69.00). A project route one of them reaches (``/projects/library/jobs``,
#: ``/projects/voice/documents``) answers the one 404 (a legacy project called ``prioritization`` keeps its routes).
RESERVED_SEGMENTS: Final = frozenset({'library', 'voice'})


def is_reserved_path(path: str) -> bool:
    """Whether ``path`` is under ``/projects/library`` or ``/projects/voice``."""
    segments = [part for part in path.split('/') if part]
    return len(segments) >= 2 and segments[0] == 'projects' and segments[1] in RESERVED_SEGMENTS


# (method, sub-path after /projects/{id}, level). `*` matches one segment.
# Anything not listed falls back to: GET -> view, everything else -> edit.
# Listing a route here is how a write-looking route is declared read-only, or a
# write is promoted to manage.
_ROUTE_OVERRIDES: Final = (
    ('POST', ('chat-context',), LEVEL_VIEW),
    # The personas' evidence pack (shared/persona_grounding_routes.py): a read with a body, the focus groups' own.
    ('POST', ('personas', 'evidence-pack'), LEVEL_VIEW),
    ('DELETE', (), LEVEL_MANAGE),
    ('PUT', ('visibility',), LEVEL_MANAGE),
    ('POST', ('owner',), LEVEL_MANAGE),
    ('GET', ('members', 'candidates'), LEVEL_MANAGE),
    ('POST', ('members',), LEVEL_MANAGE),
    ('PUT', ('members', '*'), LEVEL_MANAGE),
    # Removing a member is manage, EXCEPT a member leaving on their own; the
    # route enforces that distinction, so the gate only requires view here.
    ('DELETE', ('members', '*'), LEVEL_VIEW),
    # Document comments (shared/document_review_routes.py): a viewer may comment, reply, resolve and
    # reopen; deleting a thread needs view here and its author (or edit) in the route.
    ('POST', ('documents', '*', 'comments'), LEVEL_VIEW),
    ('POST', ('documents', '*', 'comments', '*', 'replies'), LEVEL_VIEW),
    ('POST', ('documents', '*', 'comments', '*', 'resolve'), LEVEL_VIEW),
    ('POST', ('documents', '*', 'comments', '*', 'reopen'), LEVEL_VIEW),
    ('DELETE', ('documents', '*', 'comments', '*'), LEVEL_VIEW),
    # A prototype draft (docs/prototype-builder.md, part 2) is for editors: its summary is model text
    # about a change no one has applied yet, and its preview URL signs model HTML not yet a version.
    ('GET', ('prototypes', '*', 'drafts', '*'), LEVEL_EDIT),
    # A prototype series' feedback quotes what testers typed: read at edit, as its pins are.
    ('GET', ('prototypes', '*', 'feedback'), LEVEL_EDIT),
    # The Validate step's results (7.68.00, shared/project_validation_routes.py) quote what testers typed, as pins do.
    ('GET', ('validation',), LEVEL_EDIT),
)


def project_route(path: str) -> tuple[str, tuple[str, ...]] | None:
    """Split ``/projects/{id}/a/b`` into ``(id, ('a', 'b'))``.

    Returns None for paths that do not address one project (the collection,
    the reserved workspace routes, anything outside /projects).
    """
    segments = [part for part in path.split('/') if part]
    if len(segments) < 2 or segments[0] != 'projects':
        return None
    project_id = segments[1]
    if project_id in NON_PROJECT_SEGMENTS:
        return None
    return project_id, tuple(segments[2:])


def required_level(method: str, rest: tuple[str, ...]) -> str:
    method = method.upper()
    for override_method, pattern, level in _ROUTE_OVERRIDES:
        # Lengths are equal by the check just before, so strict= cannot fire.
        if override_method == method and len(pattern) == len(rest) and all(
            want in ('*', got) for want, got in zip(pattern, rest, strict=True)  # pragma: no mutate
        ):
            return level
    return LEVEL_VIEW if method in ('GET', 'HEAD') else LEVEL_EDIT
