"""Where an engineering scope's credentials live in SSM Parameter Store (8.00.00 per workspace, D8: no workspace reads
or changes another's credentials; docs/autonomous-engineering.md, "Repository connectors", and docs/multi-workspace.md).

Every credential the engineering agents store is one SecureString under one of three paths CDK hands down
(lib/stacks/engineering-broker.ts, engineering-kiro.ts): the connections' (``/[<prefix>-]voc/engineering/``: each
connection's credential and each GitHub App's ``_github-app/<app id>/key`` and ``…/webhook``), the fine-grained
connections' write tokens' (``/[<prefix>-]voc/engineering-token/``) and the Kiro API key's
(``/[<prefix>-]voc/engineering-kiro/api-key``). Each scope has its own:

* the deployment's own scope (``shared/engineering_scope.py`` ``ENGINEERING_SCOPE``: ``default``, or default's id on a
  deployment the migration moved; and ``default`` itself, whose rows M2 copied and whose credentials were always these)
  keeps the names of before, byte for byte: ``{prefix}<connection id>``, ``{prefix}_github-app/<app id>/key``,
  ``/voc/engineering-kiro/api-key``, so nothing moves for an existing deployment's own credentials;
* any other workspace's sit under its own segment, ``ws/<workspace id>/``: ``{prefix}ws/<ws>/<connection id>``,
  ``{prefix}ws/<ws>/_github-app/<app id>/key``, ``{token_prefix}ws/<ws>/<connection id>``,
  ``/voc/engineering-kiro/ws/<ws>/api-key``.

A connection id never holds a ``/`` (connections.py ``CONNECTION_ID``), and since 8.00.00 (W7d) no new connection may
be named ``ws`` (``RESERVED_CONNECTION_IDS``), so no connection's parameter is ever the segment itself. There is no
fallback across scopes: a workspace whose parameter is missing has none, never the deployment's.

The scope is the running request's or run's (``current_scope``: the Agents API's middleware, the broker's run, the
runtime's event), never a body's. Standard library, shared/engineering_scope.py and shared/github_rest.py only: the
github_issues webhook and the workspace hard delete build the same names from here.
"""
from __future__ import annotations

from typing import Final

from shared.engineering_scope import DEFAULT_ENGINEERING_SCOPE, ENGINEERING_SCOPE, current_scope
from shared.github_rest import GITHUB_NUMBER
from shared.workspace_ids import is_workspace_id

__all__ = [
    'RESERVED_CONNECTION_IDS', 'app_parameter', 'app_parameter_under', 'credentials_workspace_id', 'scoped_name',
    'scoped_prefix',
]

#: The segment a workspace's credentials sit under, before its id: ``ws/<workspace id>/``.
WORKSPACE_SEGMENT: Final = 'ws/'
#: (8.00.00, W7d) The connection ids a new connection may not take: the segment's own name, ``ws``. A connection named
#: ``ws`` of the deployment's own scope would be the parameter ``{prefix}ws``, the very path every workspace's segment
#: hangs from (``{prefix}ws/<ws>/…``). The AWS docs describe a hierarchy as nothing but a parameter name holding a
#: ``/``-separated path ("Working with parameter hierarchies in Parameter Store", sysman-paramstore-hierarchies.html)
#: and authorize GetParametersByPath against the requested path, not the parameters it returns ("How Parameter Store
#: authorizes parameter retrieval", ps-retrieval-authorization.html); they state no rule that keeps a name from also
#: being another name's path, so ``/x/engineering/ws`` and ``/x/engineering/ws/<id>/…`` are not kept apart by the
#: service. Whatever SSM allows, the id is refused at creation (connections.py ``check_new_connection_id``, a 400);
#: any other id cannot reach the segment (an id holds no ``/``, and ``_github-app`` starts with ``_``). A connection
#: stored as ``ws`` before 8.00.00 stays readable and removable.
RESERVED_CONNECTION_IDS: Final = frozenset({WORKSPACE_SEGMENT.removesuffix('/')})
#: A GitHub App's parameters under the connections' path of its scope.
APP_PARAMETERS: Final = '_github-app/'
#: An App's two parameters: its key and its webhook secret.
_APP_LEAVES: Final = frozenset({'key', 'webhook'})


def is_deployment_scope(scope: str) -> bool:
    """Whether ``scope`` keeps the deployment's own credentials' names: ``ENGINEERING_SCOPE`` or ``default``."""
    return scope in (ENGINEERING_SCOPE, DEFAULT_ENGINEERING_SCOPE)


def credentials_workspace_id(scope: str | None = None) -> str | None:
    """The workspace whose own credentials ``scope`` (default: the running one) names, or None for the deployment's
    own scope; ``ValueError`` for anything that is neither (fail closed: no name is built from it)."""
    found = current_scope() if scope is None else scope
    if is_deployment_scope(found):
        return None
    if not is_workspace_id(found):
        raise ValueError('an engineering credential is the deployment\'s or one workspace id\'s')
    return found


def scoped_prefix(prefix: str, scope: str | None = None) -> str:
    """The path of ``scope``'s credentials under ``prefix`` (a path ending in ``/``): ``prefix`` itself for the
    deployment's own scope, ``{prefix}ws/<ws>/`` for a workspace's. '' stays '' (a path the deployment names none
    of: the callers refuse it as before)."""
    if not prefix:
        return ''
    if not prefix.endswith('/'):
        raise ValueError('an engineering parameters\' path ends in /')
    workspace = credentials_workspace_id(scope)
    return prefix if workspace is None else f'{prefix}{WORKSPACE_SEGMENT}{workspace}/'


def scoped_name(name: str, scope: str | None = None) -> str:
    """One parameter's name in ``scope`` (the Kiro key's, ``/voc/engineering-kiro/api-key``): as it is for the
    deployment's own scope, its last segment under the workspace's segment for a workspace's
    (``/voc/engineering-kiro/ws/<ws>/api-key``). '' stays ''."""
    if not name:
        return ''
    head, _, leaf = name.rpartition('/')
    if not head or not leaf:
        raise ValueError('a parameter\'s name is a path and a last segment')
    return f'{scoped_prefix(f"{head}/", scope)}{leaf}'


def app_parameter(prefix: str, app_id: str, leaf: str, scope: str | None = None) -> str:
    """A GitHub App's ``key`` or ``webhook`` parameter in ``scope``, under the connections' path ``prefix``:
    ``{prefix}_github-app/<app id>/<leaf>``, or ``{prefix}ws/<ws>/_github-app/<app id>/<leaf>``."""
    if leaf not in _APP_LEAVES:
        raise ValueError('an App\'s parameter is its key or its webhook secret')
    if not GITHUB_NUMBER.fullmatch(app_id):
        raise ValueError('a GitHub App\'s id is digits (no other path is ever named)')
    return f'{scoped_prefix(prefix, scope)}{APP_PARAMETERS}{app_id}/{leaf}'


def app_parameter_under(apps_prefix: str, app_id: str, leaf: str, workspace_id: str | None) -> str:
    """The same name from the Apps' own path (``/voc/engineering/_github-app/``, the github_issues webhook's
    ``GITHUB_APP_PARAMETER_PREFIX``) and the workspace the delivery came in for (None: the deployment's address)."""
    if not apps_prefix.endswith(APP_PARAMETERS):
        raise ValueError('the Apps\' path ends in _github-app/')
    scope = ENGINEERING_SCOPE if workspace_id is None else workspace_id
    return app_parameter(apps_prefix.removesuffix(APP_PARAMETERS), app_id, leaf, scope)
