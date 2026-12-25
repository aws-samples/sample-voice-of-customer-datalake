"""The engineering agents' routes inside a workspace, behind the projects seam (docs/multi-workspace.md, the project
plan 3g3-c; slice c1).

``engineering_scope(event, fresh=…)``: the workspace an ``/agents/engineering/*`` request acts in, through the projects
seam (shared/project_request_scope.py ``project_scope``): ``(None, None)`` while ``RESOLVE`` is off (every deployment
until the flip: the header is ignored, as since 7.47.00) or when the request names no workspace (the deployment's, as
before); else the resolved ``WorkspaceContext`` and its store scope (the one 404 for a malformed id, an unknown or
deleting workspace and a caller who is not a member; ``elevate=False``, so a platform admin enters only as a member).
The route then gates on shared/agents_gate.py ``require_agents_admin``: in a workspace its admins acting for
themselves (the deployment's ``admins`` group and a delegated caller grant nothing there).

``refuse_engineering_not_moved``: a middleware of the agents API, after the shared app-client check. With the seam
on, a request naming a workspace on an engineering route that has not moved yet (``MOVED`` lists those that have)
answers 409 ``not_per_workspace_yet`` before any route runs, once the workspace is resolved (a workspace the caller may
not enter answers the one 404 of every switched route instead), so nothing acts on the deployment's engineering rows
from inside a workspace; once the engineering scope is a workspace's id (default's, 3g3-c slice 3a), that workspace's
own header goes on, since the rows are its own. Off, it changes nothing.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Final

from shared import deployment_freeze, deployment_freeze_routes, project_request_scope
from shared.engineering_agents import engineering_agents_on
from shared.exceptions import ConflictError
from shared.workspace import WorkspaceContext
from shared.ws_repo import WorkspaceScope

__all__ = ['engineering_scope', 'refuse_engineering_not_moved']

#: The engineering routes that act in the workspace the request names (with the seam on), by method and path.
MOVED: Final = frozenset({
    ('GET', '/agents/engineering/settings'), ('PUT', '/agents/engineering/settings'),
    ('GET', '/agents/engineering/setup'), ('PUT', '/agents/engineering/setup'),
})
#: The engineering family's paths: every ``/agents/engineering/…`` route, the engineering flow templates and a flow's
#: expansion (cross_workspace_pending.py names each route).
_FAMILY: Final = re.compile(r'/agents/engineering(?:/.*)?|/workflows/templates|/workflows/[^/]+/expanded')
NOT_MOVED: Final = ('The engineering agents are not per workspace yet for this page: open it outside a workspace.')
NOT_MOVED_CODE: Final = project_request_scope.NOT_PER_WORKSPACE_YET_CODE  # the projects routes' 409 code


def engineering_scope(event: Mapping[str, Any], *,
                      fresh: bool) -> tuple[WorkspaceContext | None, WorkspaceScope | None]:
    """The workspace the request acts in and its store scope (the module docstring); ``(None, None)``: the
    deployment's."""
    scope = project_request_scope.project_scope(event, fresh=fresh)
    return scope.context, scope.workspace


def refuse_engineering_not_moved(app: Any, next_middleware: Any) -> Any:
    """The agents API's middleware: ``refuse_if_not_moved``, then the request goes on unchanged."""
    refuse_if_not_moved(app.current_event)
    return next_middleware(app)


def refuse_if_not_moved(event: Any) -> None:
    """409 ``not_per_workspace_yet`` for an engineering route not in ``MOVED`` when the seam is on and the request
    names a workspace other than the engineering scope's own (where the module is on: off, its routes answer their own
    404), once the workspace is resolved: a workspace the caller may not enter answers the one 404 of every switched
    route, never the 409 (from the membership cache, ``fresh=False``: only a request about to be refused resolves
    here; while M3's freeze stands, a write into the workspace the cut-over's mark names may meet the resolve's
    retryable 503 first, still a refusal). It resolves only to refuse and grants no scope (cross_workspace_closure.py
    ``REFUSALS_ONLY``); every other request, nothing resolved."""
    method = event.http_method.upper()
    # (the router takes a path with trailing slashes as the route's: `^<route>/*$`, so the check reads it the same way)
    path = (event.path or '').rstrip('/') or '/'
    if (project_request_scope.RESOLVE and engineering_agents_on() and method != 'OPTIONS' and _FAMILY.fullmatch(path)
            and (method, path) not in MOVED and deployment_freeze.names_a_workspace(event.raw_event)
            and deployment_freeze.named_workspace(event.raw_event) != deployment_freeze_routes.engineering_workspace()):
        project_request_scope.project_scope(event.raw_event, fresh=False)
        raise ConflictError(NOT_MOVED, code=NOT_MOVED_CODE)
