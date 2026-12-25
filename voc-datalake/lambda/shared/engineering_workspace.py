"""The engineering agents' routes inside a workspace, behind the projects seam (docs/multi-workspace.md, the project
plan 3g3-c; slice c1).

``engineering_scope(event, fresh=…)``: the workspace an ``/agents/engineering/*`` request acts in, through the projects
seam (shared/project_request_scope.py ``project_scope``): ``(None, None)`` while ``RESOLVE`` is off (every deployment
until the flip: the header is ignored, as since 7.47.00) or when the request names no workspace (the deployment's, as
before); else the resolved ``WorkspaceContext`` and its store scope (the one 404 for a malformed id, an unknown or
deleting workspace and a caller who is not a member; ``elevate=False``, so a platform admin enters only as a member).
The route then gates on shared/agents_gate.py ``require_agents_admin``: in a workspace its admins acting for
themselves (the deployment's ``admins`` group and a delegated caller grant nothing there).

``engineering_scope_middleware`` (8.00.00, W4: every workspace has its own engineering agents): a middleware of the
agents API, after the shared app-client check. With the seam on and the engineering agents on, a request naming a
workspace (every agents and workflows route but the assistant plans', which read no header) is resolved first (the one
404 for a malformed id, an unknown or deleting workspace and a caller who is not a member; ``elevate=False``) and runs
inside that workspace's engineering scope (shared/engineering_scope.py ``use_scope``), so every engineering key the
route builds is the workspace's own (``WS#<ws>#…``, ``ws/<ws>/…``, ``CONNECTIONS#<ws>``, ``ISSUE_RUN#<ws>``). A
request naming none keeps the deployment's own scope (``default``, or default's id on a deployment the migration
moved). Off, it changes nothing.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Final

from shared import deployment_freeze, project_request_scope
from shared.engineering_agents import engineering_agents_on
from shared.engineering_scope import scope_of, use_scope
from shared.workspace import WorkspaceContext
from shared.ws_repo import WorkspaceScope

__all__ = ['engineering_scope', 'engineering_scope_middleware']

#: The routes that read no header (the assistant plans': shared/agents_plans_*; the engineering scope never applies).
_NO_HEADER: Final = re.compile(r'/agents/plans(?:/.*)?')
_READS: Final = frozenset({'GET', 'HEAD'})


def engineering_scope(event: Mapping[str, Any], *,
                      fresh: bool) -> tuple[WorkspaceContext | None, WorkspaceScope | None]:
    """The workspace the request acts in and its store scope (the module docstring); ``(None, None)``: the
    deployment's."""
    scope = project_request_scope.project_scope(event, fresh=fresh)
    return scope.context, scope.workspace


def engineering_scope_middleware(app: Any, next_middleware: Any) -> Any:
    """The agents API's middleware: the request runs in the engineering scope of the workspace it names, once
    resolved (the module docstring), else in the deployment's own."""
    event = app.current_event
    ws = request_engineering_workspace(event)
    if ws is None:
        return next_middleware(app)
    with use_scope(scope_of(ws)):
        return next_middleware(app)


def request_engineering_workspace(event: Any) -> str | None:
    """The workspace id an agents API request acts in for the engineering agents, resolved (the one 404 otherwise):
    None while the seam or the engineering agents are off, for a preflight, the plans' routes and a request naming no
    workspace."""
    method = event.http_method.upper()
    # (the router takes a path with trailing slashes as the route's: `^<route>/*$`, so the check reads it the same way)
    path = (event.path or '').rstrip('/') or '/'
    if (not project_request_scope.RESOLVE or not engineering_agents_on() or method == 'OPTIONS'
            or _NO_HEADER.fullmatch(path) or not deployment_freeze.names_a_workspace(event.raw_event)):
        return None
    context, _workspace = engineering_scope(event.raw_event, fresh=method not in _READS)
    return None if context is None else context.ws
