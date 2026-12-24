"""Who may act on the engineering agents' routes (3g3-c Option A's rest, slice 3a; TENETS.md tenet 6; docs/multi-workspace.md,
3g3-c).

While the engineering scope is the literal ``default`` (before M3's step 7 deploy), the engineering agents are the
deployment's: an administrator of the deployment acting for themselves, as since 7.47.00. Once the scope is default's
id (``-c engineeringWorkspace``, shared/deployment_freeze_routes.py ``engineering_workspace``), they are default's: the
request names default's id (``X-Workspace-Id``, resolved through the projects seam, shared/engineering_workspace.py
``engineering_scope``: the one 404 for a caller who is no member) and the caller is one of default's admins acting for
themselves (shared/agents_gate.py ``require_agents_admin``), as the settings and setup routes gate; the deployment's
``admins`` group grants nothing there. A request naming no workspace or another one is answered 409
``moved_into_default`` with the engineering sentence (the freeze middleware answers a write so already; a read is
answered here), and while the seam cannot resolve the header (it is off) every request is refused: fail closed.

The global MCP server's engineering tools (7.53.00) pass for their one operation (``op``) before either rule, once
the scope is default's id only with default's own header: the MCP Lambda clears each call after its own admin check
(api/mcp_global_handler.py: in default, the minter's admin role there), a token made anywhere but the engineering
agents' scope is never offered them (``engineering_offered``), and a delegated caller is never an admin here.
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
    seam's 404 otherwise, and ConflictError 409 ``moved_into_default`` for a request in the wrong place once the scope
    is default's id."""
    caller = caller_from_event(event)
    own = deployment_freeze_routes.engineering_workspace()
    if op is not None and caller.delegated and not caller.agent_id and delegated_op_allowed(
            claims_from_event(event), op) and (own is None or deployment_freeze.named_workspace(event) == own):
        return caller
    if own is None:
        require_admin_caller(caller)
        return caller
    method = str(event.get('httpMethod') or '').upper()
    context, _scope = engineering_scope(event, fresh=method not in _READS)
    if context is None or context.ws != own:
        raise ConflictError(deployment_freeze_routes.ENGINEERING_IN_DEFAULT_MESSAGE,
                            code=deployment_freeze.MOVED_INTO_DEFAULT_CODE)
    require_agents_admin(event, context)
    return caller


def require_engineering_admin_name(event: Mapping[str, Any]) -> str:
    """The name an engineering write is stored and audited under (the Kiro key's and the judgement seats' routes,
    7.615.00 and 7.616.00): 404 while the engineering agents are off, before the caller is checked
    (``require_engineering_on``), then the engineering gate (``require_engineering_admin``: 403 for anyone else); the
    caller's username, else its subject."""
    require_engineering_on()
    caller = require_engineering_admin(event)
    return caller.username or caller.subject
