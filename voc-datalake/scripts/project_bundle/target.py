"""Where an import writes: the deployment's own projects, or one workspace's (`--workspace`, docs/project-export.md).

Decided before anything is planned or written, from two records the platform keeps:

* **Whether the deployment is on workspaces.** With the projects' switch on (`-c workspacesNative=true`, the default
  for a new deployment), VocCoreStack writes the SSM parameter `/[<prefix>-]voc/projects/workspaces-native` =
  `"true"` (lib/utils/workspaces-native.ts `workspacesNativeParameterName`, `writeDeployedRecord`), the record a synth
  reads back. On, the projects API answers a request naming no workspace `workspace_required`, so a project in the
  deployment's own scope is one nobody sees: an import without `--workspace` is refused. Off (no parameter), a
  workspace's projects are the ones nobody sees: an import with `--workspace` is refused. Any other value, or a read
  that fails, refuses too: the import never guesses.
* **The workspace.** `--workspace` takes an id (`ws_…`) or a slug, resolved as the platform's own routes do
  (lambda/shared/workspace_routing.py `route_workspace_id`, `route_workspace_slug`: the slug guard
  `SLUG#{slug}` / `META`, then the workspace's `META`), so a workspace that does not exist, is not `active`
  (`deleting`, a `migrating` default) or whose slug guard is deleted is one refusal, worded once.

A person's role in the workspace is their `MEMBER#{sub}` row, read strongly consistent
(lambda/shared/workspace.py `stored_role`, a background worker's read: no platform admin's entry).

The workspace's helpers need the repo's virtualenv (`.venv/bin/python`); they are imported only for `--workspace`,
so a plain import of a deployment not on workspaces needs boto3 alone, as before.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from botocore.exceptions import BotoCoreError, ClientError

from project_bundle.deployment import Deployment, workspaces_table_name
from project_bundle.remap import lambda_on_path

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope

#: lib/utils/workspaces-native.ts `PARAMETER_PATH` and `DEPLOYED_ON` (LOCKSTEP: the test reads both from there).
NATIVE_PARAMETER_PATH = 'voc/projects/workspaces-native'
NATIVE_ON = 'true'
#: The roles that may own a project in a workspace (lambda/shared/workspace.py EDITING_ROLES: a viewer creates none).
OWNER_ROLES = frozenset({'editor', 'admin'})


class TargetRefusedError(Exception):
    """The import cannot write where it was asked to; nothing has been read from the bundle's projects or written."""


@dataclass(frozen=True)
class Target:
    """The deployment's own scope (`scope` None), or one active workspace: its scope, the name the operator gave it
    and voc-workspaces (a boto3 Table), where its members and its pin forms' lookup rows are."""

    scope: WorkspaceScope | None = None
    named: str = ''
    workspaces: Any = None

    def role_of(self, sub: str) -> str | None:
        """`sub`'s role in the workspace (`stored_role`: a `MEMBER#` row's admin, editor or viewer), else None."""
        lambda_on_path()
        from shared.workspace import stored_role

        if self.scope is None:
            raise ValueError('the deployment has no members of its own')
        return stored_role(self.workspaces, self.scope.ws, sub)


DEPLOYMENT = Target()


def add_target_arguments(parser: argparse.ArgumentParser) -> None:
    """`--workspace`: the workspace an import writes into (``resolve_target`` judges it against the target)."""
    parser.add_argument('--workspace', help='import into this workspace (its id or slug); required, and only '
                                            'accepted, on a deployment on workspaces')


def native_parameter_name(prefix: str) -> str:
    """`/voc/projects/workspaces-native`; `/<prefix>-voc/projects/workspaces-native` on a prefixed deployment."""
    return f'/{prefix}-{NATIVE_PARAMETER_PATH}' if prefix else f'/{NATIVE_PARAMETER_PATH}'


def on_workspaces(ssm: Any, prefix: str) -> bool:
    """Whether the deployment's projects live in workspaces, from its deployed record (the module docstring)."""
    name = native_parameter_name(prefix)
    try:
        value = ssm.get_parameter(Name=name)['Parameter'].get('Value')
    except ClientError as error:
        code = error.response.get('Error', {}).get('Code')
        if code == 'ParameterNotFound':
            return False
        raise TargetRefusedError(f'the SSM parameter {name} (whether this deployment is on workspaces) could not be '
                                 f'read ({code}); check the credentials and ssm:GetParameter on it') from error
    except BotoCoreError as error:
        raise TargetRefusedError(f'the SSM parameter {name} could not be read ({error})') from error
    if value != NATIVE_ON:
        raise TargetRefusedError(f'the SSM parameter {name} holds {value!r}, not "{NATIVE_ON}": the platform '
                                 'writes nothing else there; check the deployment before importing')
    return True


def _workspace(table: Any, named: str) -> WorkspaceScope:
    """The active workspace `named` (an id or a slug) names, as the platform routes to it; refused otherwise."""
    lambda_on_path()
    from shared.workspace_ids import is_workspace_id
    from shared.workspace_routing import Unroutable, route_workspace_id, route_workspace_slug

    try:
        routed = route_workspace_id(table, named) if is_workspace_id(named) else route_workspace_slug(table, named)
    except Unroutable as error:
        raise TargetRefusedError(f'workspace {named} does not exist on the target or is not active; '
                                 'nothing was written') from error
    return routed.scope


def resolve_target(session: Any, prefix: str, deployment: Deployment, workspace: str | None) -> Target:
    """Where the import writes (the module docstring), or TargetRefusedError saying why it may not."""
    native = on_workspaces(session.client('ssm'), prefix)
    if workspace is None:
        if native:
            raise TargetRefusedError(
                'the target deployment is on workspaces (its projects live in workspaces, and the app shows no '
                'project outside one): pass --workspace <workspace id or slug>; nothing was written')
        return DEPLOYMENT
    if not native:
        raise TargetRefusedError(
            'the target deployment is not on workspaces (its app shows the deployment\'s own projects, never a '
            'workspace\'s): import without --workspace; nothing was written')
    table = session.resource('dynamodb').Table(deployment.workspaces_table or workspaces_table_name(session, prefix))
    return Target(scope=_workspace(table, workspace), named=workspace, workspaces=table)
