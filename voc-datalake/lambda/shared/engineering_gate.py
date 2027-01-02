"""Who may act on the engineering agents' routes (TENETS.md tenet 6; docs/multi-workspace.md, 3g3-c and W4).

Since 8.00.00 (W4) every workspace has its own engineering agents. A request naming a workspace (``X-Workspace-Id``,
resolved through the projects seam, shared/engineering_workspace.py ``engineering_scope``: the one 404 for a caller who
is no member) passes for that workspace's admins acting for themselves (shared/agents_gate.py ``require_agents_admin``;
the deployment's ``admins`` group grants nothing there). A request naming none is the deployment's: an administrator
of the deployment acting for themselves, as since 7.47.00, unless the migration moved the deployment's engineering
agents into default (``-c engineeringWorkspace``, shared/deployment_freeze_routes.py ``engineering_workspace``): then
it is answered 409 ``moved_into_default`` with the engineering sentence.

The global MCP server's engineering tools (7.53.00) pass for their one operation (``op``) before either rule: the MCP
Lambda clears each call after its own admin check (api/mcp_global_handler.py: the minter's admin role in the token's
workspace, or the deployment's ``admins`` for a token made outside one) and sends the token's workspace, whose
engineering scope the agents API's middleware enters; a delegated caller is never an admin here.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared import deployment_freeze, deployment_freeze_routes
from shared.agents_gate import require_agents_admin
from shared.engineering_agents import require_engineering_on
from shared.engineering_workspace import engineering_scope
from shared.exceptions import ConflictError
from shared.project_access import Caller, claims_from_event, delegated_op_allowed
from shared.project_gate import caller_from_event, require_admin_caller

__all__ = ['require_engineering_admin', 'require_engineering_admin_name']

#: The methods that read: a write resolves the caller's role strongly consistent (``fresh``), a read from the cache.
_READS: Final = frozenset({'GET', 'HEAD', 'OPTIONS'})


def require_engineering_admin(event: Mapping[str, Any], *, op: str | None = None) -> Caller:
    """The caller, once it may act on the engineering agents (the module docstring); AuthorizationError (403) or the
    seam's 404 otherwise, and ConflictError 409 ``moved_into_default`` for a request naming no workspace once the
    deployment's engineering agents moved into default."""
    caller = caller_from_event(event)
    if op is not None and caller.delegated and not caller.agent_id and delegated_op_allowed(claims_from_event(event), op):
        return caller
    method = str(event.get('httpMethod') or '').upper()
    context, _scope = engineering_scope(event, fresh=method not in _READS)
    if context is not None:
        require_agents_admin(event, context)
        return caller
    if deployment_freeze_routes.engineering_workspace() is not None:
        raise ConflictError(deployment_freeze_routes.ENGINEERING_IN_DEFAULT_MESSAGE,
                            code=deployment_freeze.MOVED_INTO_DEFAULT_CODE)
    require_admin_caller(caller)
    return caller


def require_engineering_admin_name(event: Mapping[str, Any]) -> str:
    """The name an engineering write is stored and audited under (the Kiro key's and the judgement seats' routes,
    7.615.00 and 7.616.00): 404 while the engineering agents are off, before the caller is checked
    (``require_engineering_on``), then the engineering gate (``require_engineering_admin``: 403 for anyone else); the
    caller's username, else its subject."""
    require_engineering_on()
    caller = require_engineering_admin(event)
    return caller.username or caller.subject


def require_engineering_on_admin(event: Mapping[str, Any]) -> Caller:
    """404 while the module is off, then the engineering gate (403 for anyone but an administrator)."""
    require_engineering_on()
    return require_engineering_admin(event)


def person_actor(caller: Caller) -> Any:
    """An administrator acting for themselves, as the engineering knowledge and memory stores record their acts."""
    from engineering.knowledge.store import Actor
    return Actor(caller.subject, 'person', admin=True)
