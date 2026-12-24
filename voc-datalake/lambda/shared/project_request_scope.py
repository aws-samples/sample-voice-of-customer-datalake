"""The scope a projects API request acts in: the one seam the project routes take their workspace from
(docs/multi-workspace.md, "3h, the switch"; since 7.103.00, slice 3h-S3a).

``project_scope(event, fresh=…)`` answers a ``ProjectScope``: the request's workspace (a ``WorkspaceScope``) and the
caller's membership there (shared/workspace.py ``membership_of``, the gate's ``WorkspaceMembership``), or
``DEPLOYMENT`` (both None), the deployment's projects as before. While the deployment's switch is off (every
deployment today) it ALWAYS answers ``DEPLOYMENT``: the projects API keeps ignoring ``X-Workspace-Id``, as it always
has, so nothing a route does changes.

Why projects have a seam of their own, where the other domain APIs honour the header as soon as they move: a
workspace's projects may exist only once the switch's upgrade check has passed (shared/project_scope.py
``projects_switched``), and every project route must start honouring it in the same release, so one flag turns them
all on together.

The switch (3h-S12a-1): ``RESOLVE`` is read once, at start, from the deployment's configuration, ``PROJECTS_RESOLVE``
exactly ``true`` (``-c workspacesNative=true``, lib/utils/workspaces-native.ts, which sets it on every Lambda).
Anything else, absent included, is off: a typo keeps a deployment on its shared rows, the safe side. It splits the
projects only: the other shared stores keep their own flag, ``SHARED_STORES_SPLIT`` (below). A deployment born on workspaces turns it on from its
first deploy (S12a); an existing one only through the migration's cut-over (S12b), once its rows are in default. Then a request that names a
workspace is resolved by shared/request_workspace.py ``request_workspace`` (its answers: the one 404 for a malformed
id, an unknown or deleting workspace and a caller who is not a member; from the table, never the warm cache, when
``fresh``), with ``elevate=False``: the projects role has no live platform-admin check, so a platform admin who is not
a member gets the one 404, as in the Documents Library (shared/library_routes.py); and a request that names none
answers ``DEPLOYMENT`` here, which the projects API refuses while ``RESOLVE`` is on (since 3h-S12a-2a: a 409
``WORKSPACE_REQUIRED_CODE``, api/projects_handler.py ``_request_scope_of``), so the deployment's rows are never served
with the switch on. Tests turn ``RESOLVE`` on to prove the routes that take the seam are ready.

``is_workspace_member``, ``workspace_role`` and ``workspace_members``: who is a current member of the scope's workspace
and with which role (their ``MEMBER#`` rows and the workspace's status, read strongly consistent:
shared/request_workspace.py), what a project's members and its owner must be in a workspace.

``held_scope(context)``: the scope the projects API's middleware resolved for the request, as a route included from
another module reads it (its router's ``app.context``, under ``SCOPE_CONTEXT_KEY``; since 7.106.00, 3h-S3b, the
Product tab's routes). A scope's ``context`` is the resolved ``WorkspaceContext`` itself, what an asynchronous event
names its workspace from (shared/workspace_routing.py ``workspace_payload``), so the twin's workspace is always the one
the request resolved, never a field a caller sent.
"""
from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Final

from shared import deployment_freeze
from shared.deployment_freeze import WORKSPACE_REQUIRED_CODE
from shared.exceptions import AuthorizationError, ValidationError
from shared.project_access import WorkspaceMembership
from shared.request_workspace import current_members, current_role, request_workspace
from shared.workspace import WORKSPACE_FAULT, WorkspaceContext, membership_of
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG
from shared.ws_repo import WorkspaceScope, scope_of

__all__ = ['DEPLOYMENT', 'NOT_PER_WORKSPACE_YET_CODE', 'SCOPE_CONTEXT_KEY', 'WORKSPACE_REQUIRED_CODE', 'ProjectScope',
           'held_scope', 'is_workspace_member', 'project_scope',
           'refuse_deployment_write_in_workspace', 'shared_refused', 'workspace_members', 'workspace_role']

#: The 409's code of a route not per workspace yet, asked in a workspace (3h-S12a-1): the projects routes'
#: (api/projects_handler.py) and the engineering agents' (shared/engineering_workspace.py).
NOT_PER_WORKSPACE_YET_CODE: Final = 'not_per_workspace_yet'

#: Where the projects API's middleware keeps the request's ``ProjectScope`` in the resolver's context.
SCOPE_CONTEXT_KEY: Final = 'project_scope'

#: The deployment's switch (lib/utils/workspaces-native.ts ``PROJECTS_RESOLVE_ENV`` and its one value, LOCKSTEP).
RESOLVE_ENV: Final = 'PROJECTS_RESOLVE'
RESOLVE_ON: Final = 'true'


def resolve_switch(env: Mapping[str, str]) -> bool:
    """Whether ``env`` turns the projects seam on: ``PROJECTS_RESOLVE`` exactly ``true``; anything else is off."""
    return env.get(RESOLVE_ENV) == RESOLVE_ON


#: Whether the projects API resolves ``X-Workspace-Id`` at all: the deployment's switch, read once at start (off in
#: every deployment today). Never set anywhere else in production code; tests turn it on.
RESOLVE: bool = resolve_switch(os.environ)

#: Whether the deployment's other shared stores are split into workspaces: the participants (a new list, adding people,
#: linking them to a project), a board request's Promote and the automations (their calls carry no workspace header
#: until 3g3-ui-agents). False until their own slices: the projects' switch (``RESOLVE``) never turns it, so with the
#: switch on every workspace (default too, its projects being its own) is still refused a write that would land in
#: those stores' shared rows.
#: LOCKSTEP with the stream's copy (assistant/session/workspace-sharing.ts ``DEPLOYMENT_RESOLVED``).
SHARED_STORES_SPLIT: Final = False

#: The 400 of a deployment write made from a workspace other than default before the flip (the owner's item A).
SHARED_UNTIL_SWITCHED: Final = ('Projects, people and agents are shared across the deployment until workspaces are '
                                'switched on: do this outside a workspace or in the default workspace.')
#: The same refusal with the projects' switch on (``RESOLVE``): every workspace is refused then, default too, so it
#: names only the deployment; and a project's create is no longer one of them.
#: LOCKSTEP with the stream's copy and the web app's ``workspaces.sharedInEveryWorkspace``.
SHARED_IN_EVERY_WORKSPACE: Final = ('People and agents are shared across the deployment until workspaces are '
                                    'switched on: do this outside a workspace.')
#: The two refusals once the deployment has moved into default (a mark row and no freeze: shared/deployment_freeze.py
#: ``deployment_moved``; the route split, slice B, 7.567.00): outside a workspace such a write answers the move's 409
#: then, and default takes it (its people and agents being the deployment's own), so they point to default. Their codes
#: are the same (the web app gates on the code and gives its own copy, which slice E of the route split moves).
SHARED_UNTIL_SWITCHED_MOVED: Final = ('Projects, people and agents are shared across the deployment until workspaces '
                                      'are switched on: do this in the default workspace.')
SHARED_IN_EVERY_WORKSPACE_MOVED: Final = ('People and agents are shared across the deployment until workspaces are '
                                          'switched on: do this in the default workspace.')
#: The refusal once moved where pointing to default would be a dead end (slice B, 7.567.00, round 2): the workspace
#: is itself slugged ``default`` but not the mark's (one that took the slug before 7.110.00), or the mark names no
#: workspace (malformed, so default is refused too). Only an administrator can finish the move; the code is the
#: switch's, as above.
SHARED_MOVED_ASK_ADMINISTRATOR: Final = ("People and agents can't be changed in this workspace until the deployment's "
                                         'move into the default workspace is finished: ask your administrator.')
SHARED_UNTIL_SWITCHED_CODE: Final = 'shared_until_switched_on'
SHARED_IN_EVERY_WORKSPACE_CODE: Final = 'shared_in_every_workspace'
#: The 409 of a project request that names no workspace with the switch on (``RESOLVE``, 3h-S12a-2a): a deployment
#: born on workspaces holds no project of its own. Its words and code.
#: Its code is the route split's (shared/deployment_freeze.py ``WORKSPACE_REQUIRED_CODE``, its one home: this module
#: imports that one, never the other way).
WORKSPACE_REQUIRED: Final = 'Projects are kept in workspaces on this deployment: open a workspace first.'


@dataclass(frozen=True)
class ProjectScope:
    """Where a project request acts: ``workspace`` and the caller's ``membership`` there, both None for the
    deployment, and ``context``, the resolved ``WorkspaceContext`` they were built from (None for the deployment): what
    an asynchronous event's ``workspace_id`` is named from. Built only by ``project_scope`` (and ``DEPLOYMENT``), so the
    three always belong together."""

    workspace: WorkspaceScope | None
    membership: WorkspaceMembership | None
    context: WorkspaceContext | None = field(default=None, compare=False, repr=False)


#: The deployment's projects, as before: no workspace, no membership.
DEPLOYMENT: Final = ProjectScope(workspace=None, membership=None)


def project_scope(event: Mapping[str, Any], *, fresh: bool) -> ProjectScope:
    """The request's ``ProjectScope``: ``DEPLOYMENT`` while ``RESOLVE`` is off (today) or the request names no
    workspace; else its resolved workspace and the caller's membership (see the module docstring).

    While M3's freeze stands, a write that named a workspace but lands here in the deployment's rows (the switch
    off) is refused (shared/deployment_freeze.py ``pending_deployment_write``: a retryable 503), before anything is
    read: the header makes no write a workspace's while ``RESOLVE`` is off, default's included. With ``RESOLVE`` on,
    such a write resolved into the workspace the cut-over's mark or the ``default`` slug's guard names is refused the
    same way, after it is resolved (``pending_workspace_write``; docs/multi-workspace.md, "The cut-over mark",
    step 4)."""
    if not RESOLVE:
        deployment_freeze.pending_deployment_write()
        return DEPLOYMENT
    # A fault while resolving answers the resolver's fixed 500 (the AWS text stays in the log).
    context = request_workspace(dict(event), WORKSPACE_FAULT, fresh=fresh, elevate=False)
    if context is None:
        # (the middleware refused such a write already: it named no workspace; a backstop, inside its requests only:
        # after the move, workspace_required, the switch being on; route split slice B, 7.567.00)
        deployment_freeze.pending_deployment_write(switched=True)
        return DEPLOYMENT
    # (the middleware refused a write by a header naming default's workspace already; a backstop on the resolved one)
    deployment_freeze.pending_workspace_write(context.ws)
    return ProjectScope(workspace=scope_of(context), membership=membership_of(context), context=context)


def is_moved_default(context: WorkspaceContext, state: deployment_freeze.FreezeState | None) -> bool:
    """Whether ``context`` is the default workspace the deployment has moved into, by ``state`` (the freeze's answer,
    shared/deployment_freeze.py ``move_state``; the route split, slice B, 7.567.00): a mark row and no freeze, and
    the workspace both slugged ``default`` and the one the mark names. Then the shared stores' rows are default's own
    until they are split: default's write to them goes on, and its banner says nothing. The one rule for
    ``refuse_deployment_write_in_workspace`` and api/workspaces_handler.py ``deployment_shared``. A workspace that took
    the slug ``default`` before it was reserved (7.110.00) is not the mark's, so it is not; nor is any workspace when
    the move cannot be told (``state`` None, a failed mark read) or the mark names no workspace (malformed): fail
    closed. (``moved`` is never True under the freeze, and a workspace's id is never None, so neither a freeze nor a
    malformed mark's None can match.)"""
    return (state is not None and state.moved is True and context.slug == DEFAULT_WORKSPACE_SLUG
            and context.ws == state.marked)


def shared_refused(context: WorkspaceContext, state: deployment_freeze.FreezeState | None) -> bool:
    """Whether ``context``'s write to the deployment's shared stores is refused, by ``state``
    (shared/deployment_freeze.py ``move_state``): the one rule ``refuse_deployment_write_in_workspace`` refuses by and api/workspaces_handler.py
    ``deployment_shared`` shows the banner by (slice B, 7.567.00). Nothing once those stores are split; every
    workspace not slugged ``default`` (``state`` is not consulted for one, so a caller need not read it); the moved
    default (``is_moved_default``) never. Any other workspace slugged ``default`` (the real one before the move, a
    malformed mark, or one that took the slug before 7.110.00): with the projects' switch on, refused (its projects
    are its own); with it off, refused only once moved (a mark row and no freeze), so a squatter is refused either
    way, and before the move default goes on as before. A move that cannot be told (``state`` None, or ``moved``
    None) reads as not moved here: with the switch on refused; with it off the rule lets a workspace slugged
    ``default`` through (its banner says nothing), and the write itself is the retryable 503
    (``refuse_deployment_write_in_workspace``, 7.576.00: it may be the squatter after the move)."""
    if SHARED_STORES_SPLIT:
        return False
    if context.slug != DEFAULT_WORKSPACE_SLUG:
        return True
    if is_moved_default(context, state):
        return False
    return RESOLVE or (state is not None and state.moved is True)


def _refusal_sentence(context: WorkspaceContext, state: deployment_freeze.FreezeState | None) -> str:
    """The refusal's sentence: before the move (or a move that cannot be told) the switch's own; once moved, pointing
    to default only from a workspace not slugged ``default`` under a mark that names one, else asking an
    administrator (``SHARED_MOVED_ASK_ADMINISTRATOR``)."""
    if state is None or state.moved is not True:
        return SHARED_IN_EVERY_WORKSPACE if RESOLVE else SHARED_UNTIL_SWITCHED
    if context.slug == DEFAULT_WORKSPACE_SLUG or state.marked is None:
        return SHARED_MOVED_ASK_ADMINISTRATOR
    return SHARED_IN_EVERY_WORKSPACE_MOVED if RESOLVE else SHARED_UNTIL_SWITCHED_MOVED


def refuse_deployment_write_in_workspace(event: Mapping[str, Any]) -> None:
    """Refuse (``SHARED_UNTIL_SWITCHED``, with the switch on ``SHARED_IN_EVERY_WORKSPACE``; a 400) a write that
    lands in the deployment's shared rows when the request
    names a workspace other than default, while its store is shared: a Promote, a new list, adding people or linking
    them to a project (``SHARED_STORES_SPLIT``), and a project's create while the projects' switch is off (its route
    asks only then: api/projects_handler.py). Called first in each route (before its own checks: a non-admin in such a
    workspace reads this 400, not the route's 403). Such a person would write the deployment's data without knowing it
    (the pages' note says so; frontend/src/workspace/DeploymentDataNotice.tsx). Not a security boundary: the same
    person may make it outside a workspace or (the projects' switch off) in default, where it goes on as before; with
    the switch on default is refused too, its projects being its own, until the deployment has moved into default
    (a mark row and no freeze, and the workspace the mark names: ``is_moved_default``; then default goes on again,
    route split slices A and B); once those stores are split
    nothing is refused
    or resolved here. The workspace is resolved as the request names it (the one 404 for one it may
    not enter); who is refused is ``shared_refused``'s one rule: a workspace that took the slug ``default`` before it
    was reserved reads as default before the move (with the switch off), and after the move it is not the mark's
    workspace, so it is refused, the switch on or off. Once moved, the refusal's sentence points to default
    (``SHARED_UNTIL_SWITCHED_MOVED``, ``SHARED_IN_EVERY_WORKSPACE_MOVED``; slice B, 7.567.00), the code the same, unless
    that is a dead end (a workspace slugged ``default``, or a malformed mark: ``SHARED_MOVED_ASK_ADMINISTRATOR``); a
    move that cannot be told keeps the sentence before the move, and where the rule would let the write through it
    answers the retryable 503 (``deployment_freeze.refuse_while_the_move_is_unknown``, 7.576.00). The freeze's cached
    answer is read once, for every workspace a request names."""
    if SHARED_STORES_SPLIT:
        return
    context = request_workspace(dict(event), WORKSPACE_FAULT, elevate=False)
    if context is None:
        return
    # (with the projects' switch on, default too: its projects are its own then, and these stores read the
    # deployment's; but after the move default goes on until the stores are split, the deployment's people being
    # default's own; a mark that cannot be read refusing as before. One read of the freeze's answer for both.)
    state = deployment_freeze.move_state()
    if not shared_refused(context, state):
        # the rule let it through: a workspace slugged ``default``, which may be the squatter after the move or
        # default under a malformed mark when the move cannot be told: the retryable 503 then (fail closed)
        deployment_freeze.refuse_while_the_move_is_unknown(state)
        return
    raise ValidationError(_refusal_sentence(context, state),
                          code=SHARED_IN_EVERY_WORKSPACE_CODE if RESOLVE else SHARED_UNTIL_SWITCHED_CODE)


def held_scope(context: Mapping[str, Any]) -> ProjectScope:
    """The request's scope as the projects API's middleware resolved it (``context``: the resolver's or an included
    router's ``app.context``); an ``AuthorizationError`` when it is not there (unreachable: the middleware sets it for
    every routed request), never the deployment's in its place."""
    scope = context.get(SCOPE_CONTEXT_KEY)
    if not isinstance(scope, ProjectScope):
        raise AuthorizationError("The request's project scope could not be determined")
    return scope


def workspace_role(workspace: WorkspaceScope, sub: str) -> str | None:
    """``sub``'s role in ``workspace`` now (``admin``, ``editor`` or ``viewer``), or None for a non-member or a
    workspace that is not active; read strongly consistent."""
    return current_role(workspace.ws, sub) if sub else None


def is_workspace_member(workspace: WorkspaceScope, sub: str) -> bool:
    """Whether ``sub`` is a current member of ``workspace`` (read strongly consistent; any role)."""
    return workspace_role(workspace, sub) is not None


def workspace_members(workspace: WorkspaceScope, subs: Iterable[str]) -> set[str]:
    """Which of ``subs`` are current members of ``workspace``: its status read once, then each one's ``MEMBER#`` row."""
    return current_members(workspace.ws, [sub for sub in subs if sub])
