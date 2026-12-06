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
on, a request naming a workspace on an engineering route that has not moved yet (``MOVED`` lists those that have) answers 409 ``not_per_workspace_yet``
before any route runs, from its header alone, so nothing acts on the deployment's engineering rows from inside a
workspace. Off, it changes nothing.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Final

from shared import project_request_scope
from shared.engineering_agents import engineering_agents_on
from shared.exceptions import ConflictError
from shared.http_cache import request_header
from shared.workspace import WORKSPACE_HEADER, WorkspaceContext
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


def _names_a_workspace(event: Mapping[str, Any]) -> bool:
    named = request_header(dict(event), WORKSPACE_HEADER)
    return isinstance(named, str) and bool(named.strip())


def refuse_engineering_not_moved(app: Any, next_middleware: Any) -> Any:
    """409 ``not_per_workspace_yet`` for an engineering route not in ``MOVED`` when the seam is on and the request
    names a workspace (where the module is on: off, its routes answer their own 404); every other request goes on
    unchanged."""
    event = app.current_event
    method = event.http_method.upper()
    # (the router takes a path with trailing slashes as the route's: `^<route>/*$`, so the check reads it the same way)
    path = (event.path or '').rstrip('/') or '/'
    if (project_request_scope.RESOLVE and engineering_agents_on() and method != 'OPTIONS' and _FAMILY.fullmatch(path)
            and (method, path) not in MOVED and _names_a_workspace(event.raw_event)):
        raise ConflictError(NOT_MOVED, code=NOT_MOVED_CODE)
    return next_middleware(app)
