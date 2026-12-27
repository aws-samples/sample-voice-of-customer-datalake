"""The workspace a data-path API request acts in, on either of its two paths (docs/multi-workspace.md,
"Request flow").

The read and edit routes of the data path (``/feedback/*``, ``/metrics/*``; lambda/api/metrics_handler.py and
lambda/api/feedback_edit_handler.py) serve both paths, the deployment-wide one kept for a deployment not on
workspaces yet (not migrated):

* a request that sends ``X-Workspace-Id`` acts in that workspace, as shared/workspace.py ``resolve_workspace``
  decides: 400 for an empty header, the one 404 for a malformed id, an unknown or ``deleting`` workspace and a caller
  who is not a member (the deployment's ``admins`` group included); a platform admin enters as admin once the live
  check confirms them (shared/platform_admin_gate.py ``confirm_live_platform_admin``, the one the settings API's
  shared/request_workspace.py runs too), the entry audited ``AUDIT#WS#{ws}``. Every read and write of the
  request then goes through shared/ws_repo.py ``ws_table`` on the workspace's partitions;
* a request that sends no such header acts deployment-wide, exactly as before.

A header that is there but names no workspace is never read as "no header": the request is refused, not served
deployment-wide (the rule the ingestors and the processor keep for a message's ``workspace_id``).

A DynamoDB or Cognito fault while resolving answers a fixed 500 (shared/workspace.py ``WORKSPACE_FAULT``), never the
AWS text, which is logged; nothing is read for the request. Reads use the warm container's membership cache (30 s);
a write resolves the caller's role from the table (``fresh``).

The operator routes that start and watch ingestion (lambda/api/integrations_handler.py,
lambda/api/scrapers_handler.py, and the manual import API since 7.67.00) serve both paths the same way, through one
shared ``ResolvedRoutes`` (their resolver middleware, admin gate, stored credentials and, since 7.339.00, the Radar
brand-list check); its rules:

* ``ResolvedRoutes.require_request_admin``: an admin-only route's gate on either path: the deployment's ``admins`` group without
  the header, the caller's admin role in the workspace with it (a member admin or an entered platform admin; the
  deployment's ``admins`` group grants nothing inside a workspace);
* ``workspace_payload`` (shared/workspace_routing.py): the one way a request-facing module names a workspace on an asynchronous invoke payload,
  from the request's RESOLVED membership (a ``WorkspaceContext``, which only shared/workspace.py and
  shared/workspace_members.py build), set after every other field, so a body's ``workspace_id`` never chooses it;
* ``ResolvedRoutes.check_radar_brand``: a workspace may save only a Radar brand its own brand list names (Radar's
  brand claims, R3a: its Radar stores those reviews, and the processor would dead-letter a message stamped with any
  other key); another workspace's key, the deployment's or one listed nowhere is one 400
  (``RADAR_BRAND_NOT_IN_WORKSPACE``);
* ``ResolvedRoutes.credentials``: on a deployment on workspaces (8.00.00, ``PROJECTS_RESOLVE`` on) there is no shared
  plugin-credentials secret (no ``SECRETS_ARN``), so a request naming no workspace is refused, 409
  ``workspace_required`` (``PLUGIN_SETTINGS_IN_WORKSPACES``), before anything is read; ``credentials_or_none`` answers
  None for it, as for a store that is not configured (an empty list);
* ``ResolvedRoutes.require_plugin_enabled``: a run in a workspace runs only a plugin the workspace enabled
  (shared/workspace_plugin_settings.py ``PLUGIN_NOT_ENABLED``, 409), before anything is read, written or invoked;
* ``DEPLOYMENT_ONLY``: the one fixed 400 of a route that does not act in a workspace yet (the integrations API's
  Run now of ``s3_import``), answered before anything is read, whoever sends it, so it confirms no workspace. (The
  module-wide middleware that answered it, ``deployment_only``, went with its last user: the S3 import API serves
  both paths through ``ResolvedRoutes``.)
"""
from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.api import get_caller_subject, require_admin
from shared.deployment_freeze import WorkspaceRequired
from shared.exceptions import ConfigurationError, ServiceError, ValidationError
from shared.http_cache import request_header
from shared.logging import logger
from shared.platform_admin_gate import confirm_live_platform_admin
from shared.project_request_scope import resolve_switch
from shared.radar_brands import workspace_lists_brand
from shared.tables import configured_table, get_radar_table, get_workspaces_table
from shared.workspace import (
    WORKSPACE_FAULT,
    WORKSPACE_HEADER,
    MembershipCache,
    WorkspaceContext,
    require_workspace_admin,
    resolve_workspace,
)
from shared.workspace_plugin_settings import require_plugin_enabled
from shared.workspace_plugin_store import CredentialsStore, StoreClients, credentials_store
from shared.ws_repo import WorkspaceScope, scope_of

__all__ = [
    'PLUGIN_SETTINGS_IN_WORKSPACES',
    'RequestWorkspace',
    'ResolvedRoutes',
]

#: The 409 ``workspace_required`` of a plugin-settings request naming no workspace on a deployment on workspaces
#: (8.00.00): there is no shared secret to read or write.
PLUGIN_SETTINGS_IN_WORKSPACES: Final = ('Plugin settings are kept in workspaces on this deployment: open a workspace '
                                        'first.')

#: The one answer of a route that does not act in a workspace yet to a request that sends ``X-Workspace-Id``.
DEPLOYMENT_ONLY: Final = ('This API acts deployment-wide only, not in a workspace yet: '
                          'send the request without X-Workspace-Id.')


def names_a_workspace(event: dict) -> bool:
    """Whether the request sent ``X-Workspace-Id`` at all (empty or not): it then acts in a workspace or is refused."""
    return request_header(event, WORKSPACE_HEADER) is not None


def _workspaces_table() -> Any:
    table = get_workspaces_table()
    if table is None:
        raise ConfigurationError('Workspaces table not configured')
    return table


class RequestWorkspace:
    """One API Lambda's resolution of a request's workspace (its warm container's membership cache)."""

    def __init__(self, *, table: Callable[[], Any] = _workspaces_table,
                 confirm_platform_admin: Callable[[dict], bool] = confirm_live_platform_admin,
                 memberships: MembershipCache | None = None) -> None:
        self._table = table
        self._confirm = confirm_platform_admin
        self.memberships = memberships if memberships is not None else MembershipCache()

    def require_plugin_enabled(self, context: WorkspaceContext, plugin_id: str) -> None:
        """409 unless ``context``'s workspace enabled ``plugin_id`` (shared/workspace_plugin_settings.py), read in
        the table this resolver reads; a DynamoDB fault the fixed 500, as for a resolution."""
        try:
            require_plugin_enabled(self._table(), context.ws, plugin_id)
        except (ClientError, BotoCoreError) as exc:
            logger.exception('Error reading whether a workspace enabled a plugin')
            raise ServiceError(WORKSPACE_FAULT) from exc

    def context(self, event: dict, *, fresh: bool = False) -> WorkspaceContext | None:
        """The resolved membership, or None for a request that names no workspace (see the module docstring).

        ``fresh`` (a write: the feedback edits): resolved from the table, never from the 30 s warm cache, so a
        member demoted or removed a moment ago in another container cannot write with the old role (the members
        routes do the same; a platform admin's write is then audited as an entry each time).
        """
        if not names_a_workspace(event):
            return None
        memberships = MembershipCache() if fresh else self.memberships
        try:
            return resolve_workspace(self._table(), event, memberships, confirm_platform_admin=self._confirm)
        except (ClientError, BotoCoreError) as exc:
            # A failed read, a failed live platform-admin check or an entry audit row that could not be written:
            # the request is refused, the AWS error stays in the log.
            logger.exception('Error resolving the workspace of a data request')
            raise ServiceError(WORKSPACE_FAULT) from exc

    def scope(self, event: dict) -> WorkspaceScope | None:
        """The request's ``WorkspaceScope`` (``scope_of`` its resolved membership), or None deployment-wide."""
        context = self.context(event)
        return scope_of(context) if context is not None else None


#: Where ``ResolvedRoutes.middleware`` keeps a request's resolved membership on its resolver's context.
WORKSPACE_CONTEXT_KEY: Final = 'workspace_context'
WORKSPACE_NOT_RESOLVED: Final = 'Could not open the workspace. Please retry.'


#: A Radar brand key the workspace's own brand list does not name (another workspace's, the deployment's, or none's:
#: one answer, so it confirms no other scope's brand).
RADAR_BRAND_NOT_IN_WORKSPACE: Final = ("This workspace's Radar has no brand with this key. Add the brand to this "
                                       "workspace's Radar brand list first, or save this without radar_brand.")


class WorkspaceNotResolved(ServiceError):
    """A programming error: a route reached without its module's ``ResolvedRoutes.middleware`` (a fixed 500)."""


class ResolvedRoutes:
    """One two-path operator module's view of each request (the integrations and scrapers APIs), the one
    implementation both share: its resolver middleware (``middleware``, installed with
    ``app.use(middlewares=[_request.middleware])``), its admin gate (``require_request_admin``), and what the routes
    read of the current request: its membership as the middleware kept it, its scope and its stored plugin settings
    (shared/workspace_plugin_store.py: the shared secret deployment-wide, the workspace's own parameters in a
    workspace)."""

    def __init__(self, resolver: Any, workspace: RequestWorkspace | None = None,
                 clients: Callable[[], StoreClients] | None = None) -> None:
        self._resolver = resolver
        #: The module's resolution of a request's workspace (its warm container's memberships, 30 s).
        self.workspace = workspace if workspace is not None else RequestWorkspace()
        #: The module's shared secret and clients (shared/workspace_plugin_store.py), read at each ``credentials``; a
        #: module sets it right after installing the resolver (``_request.clients = lambda: StoreClients(...)``).
        self.clients = clients

    def middleware(self, resolver: Any, next_middleware: Callable[[Any], Any]) -> Any:
        """Before every route of the module: the request's membership is resolved (or refused: 400, the one 404, a
        fixed 500), afresh for each request, and kept on the resolver's context for that request only (Powertools
        clears it after each one). A read may use the 30 s membership cache; any other method resolves the role
        from the table (``fresh``), so a member demoted a moment ago cannot write."""
        event = resolver.current_event
        context = self.workspace.context(event.raw_event, fresh=event.http_method != 'GET')
        resolver.append_context(**{WORKSPACE_CONTEXT_KEY: context})
        return next_middleware(resolver)

    def require_request_admin(self) -> None:
        """The admin gate of a route that serves both paths (403 otherwise).

        Deployment-wide (no header) the deployment's ``admins`` group, as before (shared/api.py ``require_admin``).
        In a workspace the caller's role there (shared/workspace.py ``require_workspace_admin``: a member admin, or
        a platform admin who entered, live-checked and audited); the deployment's ``admins`` group grants nothing
        inside a workspace (docs/multi-workspace.md, Roles).
        """
        context = self.context()
        if context is None:
            require_admin(self._resolver.current_event.raw_event)
        else:
            require_workspace_admin(context)

    def context(self) -> WorkspaceContext | None:
        """The membership the current request acts in (None: deployment-wide), as ``middleware`` kept it. Fails
        closed (``WorkspaceNotResolved``) when the middleware did not run: never resolves the header again
        (Powertools keeps the last event after a request, so that could be an EARLIER request's) and never falls
        back to deployment-wide."""
        if WORKSPACE_CONTEXT_KEY not in self._resolver.context:
            raise WorkspaceNotResolved(WORKSPACE_NOT_RESOLVED)
        return self._resolver.context[WORKSPACE_CONTEXT_KEY]

    def scope(self) -> WorkspaceScope | None:
        context = self.context()
        return scope_of(context) if context is not None else None

    def credentials(self, *plugins: str) -> CredentialsStore:
        """The request's stored plugin settings of ``plugins`` (validated plugin ids; none: every plugin, read only):
        the shared secret deployment-wide, the resolved workspace's own in a workspace, named from that membership
        only (``ConfigurationError`` when what it needs is not configured). The module's ``clients`` are read at
        each call, so a module's own names (and its tests' stand-ins) are the ones used. A saved config list is
        stamped with the caller's sub from the request's authorizer claims (``get_caller_subject``), never a body
        field; read only when a list is saved."""
        if self.clients is None:
            raise ConfigurationError('Secrets not configured')
        context, clients = self.context(), self.clients()
        if context is None and not clients.shared_secret and resolve_switch(os.environ):
            # On workspaces (8.00.00) the deployment holds no plugin settings: the request names a workspace or nothing.
            raise WorkspaceRequired(message=PLUGIN_SETTINGS_IN_WORKSPACES)
        event = self._resolver.current_event.raw_event
        return credentials_store(context, clients, plugins, actor=lambda: get_caller_subject(event))

    def credentials_or_none(self, *plugins: str) -> CredentialsStore | None:
        """``credentials`` for a read route, or None where none is configured: it then answers an empty list, as
        before."""
        try:
            return self.credentials(*plugins)
        except (ConfigurationError, WorkspaceRequired):
            return None

    def check_radar_brand(self, radar_brand: object) -> None:
        """In a workspace, 400 (``RADAR_BRAND_NOT_IN_WORKSPACE``) for a non-empty Radar brand key the workspace's own
        brand list does not name (shared/radar_brands.py ``workspace_lists_brand``): the processor would dead-letter
        every message it stamps. Deployment-wide nothing is read, as before. With no voc-radar configured
        (``RADAR_TABLE``) a workspace's brand is refused as a configuration error, never saved unchecked."""
        scope = self.scope()
        # Stripped, as the setting and the stamp send it (shared/radar_brands.py radar_brand_setting, radar_stamp).
        key = str(radar_brand).strip() if radar_brand else ''
        if scope is None or not key:
            return
        table = configured_table(get_radar_table(), 'RADAR_TABLE')
        try:
            listed = workspace_lists_brand(table, scope, key)
        except (ClientError, BotoCoreError, ValueError) as exc:
            # A DynamoDB fault or a malformed stored list: the fixed 500, as for a resolution; nothing saved.
            logger.exception('Error reading the workspace Radar brand list')
            raise ServiceError(WORKSPACE_FAULT) from exc
        if not listed:
            raise ValidationError(RADAR_BRAND_NOT_IN_WORKSPACE)

    def require_plugin_enabled(self, plugin_id: str) -> None:
        """In a workspace, 409 ``PLUGIN_NOT_ENABLED`` unless it enabled ``plugin_id`` (a validated plugin id or a
        module constant): a run there runs only a plugin its admins turned on. Deployment-wide nothing is read."""
        context = self.context()
        if context is not None:
            self.workspace.require_plugin_enabled(context, plugin_id)
