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
           'held_scope', 'is_workspace_member', 'project_scope', 'refuse_deployment_write_in_workspace',
           'workspace_members', 'workspace_role']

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
        # (the middleware refused such a write already: it named no workspace; a backstop, inside its requests only)
        deployment_freeze.pending_deployment_write()
        return DEPLOYMENT
    # (the middleware refused a write by a header naming default's workspace already; a backstop on the resolved one)
    deployment_freeze.pending_workspace_write(context.ws)
    return ProjectScope(workspace=scope_of(context), membership=membership_of(context), context=context)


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
    (a mark row and no freeze: then default goes on again, route split slice A); once those stores are split
    nothing is refused
    or resolved here. The workspace is resolved as the request names it (the one 404 for one it may
    not enter); a workspace that took the slug ``default`` before it was reserved reads as default."""
    if SHARED_STORES_SPLIT:
        return
    context = request_workspace(dict(event), WORKSPACE_FAULT, elevate=False)
    # (with the projects' switch on, default too: its projects are its own then, and these stores read the
    # deployment's; but after the move default goes on until the stores are split, the deployment's people being
    # default's own: shared/deployment_freeze.py ``deployment_moved``, a mark that cannot be read refusing as before)
    default_refused = RESOLVE and deployment_freeze.deployment_moved() is not True
    if context is not None and (default_refused or context.slug != DEFAULT_WORKSPACE_SLUG):
        if RESOLVE:
            raise ValidationError(SHARED_IN_EVERY_WORKSPACE, code=SHARED_IN_EVERY_WORKSPACE_CODE)
        raise ValidationError(SHARED_UNTIL_SWITCHED, code=SHARED_UNTIL_SWITCHED_CODE)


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
