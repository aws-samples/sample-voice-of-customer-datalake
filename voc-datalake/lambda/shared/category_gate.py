"""The category-access gate: turn a request into a ``CategoryScope``.

``shared.category_access`` is the pure policy; this module does the single
read it needs (the caller's access row, plus the categories config only when
the row restricts them, for implicit owner access). Admins are decided without
any read, so admin paths cost nothing extra: deployment-wide the deployment's
``admins`` group, inside a workspace that workspace's admin role
(``workspace_admin``, from the request's resolved membership: ``workspace_admin_of``),
never the group (shared/category_access.py ``sees_every_category``).

A failed read is a 500, never "all categories": the gate must not widen access
on a transient failure.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from shared import category_access
from shared.api import get_raw_categories_config
from shared.category_access import CategoryScope
from shared.exceptions import ServiceError
from shared.gate_reads import read_gate_item
from shared.project_access import Caller
from shared.project_gate import caller_from_event
from shared.source_profiles import SOURCES_KIND, SOURCES_SETTINGS_KEY
from shared.workspace import WorkspaceContext, is_workspace_admin
from shared.workspace_config import get_config_item
from shared.ws_repo import WorkspaceScope, scope_of

CATEGORIES_PK = 'SETTINGS#categories'
CATEGORIES_SK = 'config'
#: A workspace's categories row is ``WS#{ws}#SETTINGS#categories`` (shared/workspace_config.py); the deployment's is
#: shared/categories_key.py ``CATEGORIES_SETTINGS_KEY``.
CATEGORIES_KIND = 'categories'


class _ScopedReader:
    """``get_item()`` of one configuration row of ``workspace`` (the deployment's when None), in the shape
    shared/gate_reads.py ``read_gate_item`` calls: a strong read through shared/workspace_config.py."""

    def __init__(self, table: Any, kind: str, deployment_key: Mapping[str, str],
                 workspace: WorkspaceScope | None) -> None:
        self._table, self._kind, self._key, self._workspace = table, kind, deployment_key, workspace

    def get_item(self) -> dict:
        return {'Item': get_config_item(self._table, self._kind, self._key, self._workspace) or None}


def read_categories_config(aggregates_table: Any, *, workspace: WorkspaceScope | None) -> list[dict]:
    """The stored categories config of ``workspace`` (the deployment's when None), read strongly (no cache),
    ``[]`` when unset.

    For write paths that validate against the config (granting access,
    correcting a review's category): a category added a moment ago must be
    usable at once, which the 5-minute cache in ``shared.api`` cannot promise.
    """
    item = read_gate_item(
        _ScopedReader(aggregates_table, CATEGORIES_KIND, {'pk': CATEGORIES_PK, 'sk': CATEGORIES_SK}, workspace),
        log_message='Categories config read failed',
        error_message='Could not read categories. Please retry.',
    )
    raw = item.get('categories') if item else None
    return [c for c in raw if isinstance(c, dict) and c.get('name')] if isinstance(raw, list) else []


def read_access_row(aggregates_table: Any, subject: str, *, workspace: WorkspaceScope | None) -> dict | None:
    """``subject``'s access row in ``workspace`` (the deployment's when None), or None when there is none. A
    workspace's request reads only its own row, never the deployment's (shared/category_access.py ``access_key``)."""
    return read_gate_item(
        aggregates_table, log_message='Category access read failed',
        error_message='Could not verify category access. Please retry.',
        Key=category_access.access_key(subject, workspace=workspace),
    )


def read_restricted_sources(aggregates_table: Any, *, workspace: WorkspaceScope | None) -> frozenset[str]:
    """Ids of the restricted sources of ``workspace`` (``SETTINGS#sources``, the deployment's when None),
    read strongly; empty when unset.

    Parsed leniently entry by entry so one malformed profile cannot un-restrict
    the others: any entry naming an id with ``restricted: true`` counts. A failed
    read is a 500, never "nothing restricted".
    """
    item = read_gate_item(
        _ScopedReader(aggregates_table, SOURCES_KIND, SOURCES_SETTINGS_KEY, workspace),
        log_message='Source profiles read failed', error_message='Could not verify source access. Please retry.',
    )
    raw = item.get('sources') if item else None
    if not isinstance(raw, list):
        return frozenset()
    return frozenset(
        entry['id'] for entry in raw
        if isinstance(entry, Mapping) and entry.get('restricted') is True
        and isinstance(entry.get('id'), str) and entry['id']
    )


def workspace_admin_of(context: WorkspaceContext | None) -> bool:
    """Whether the request's resolved membership acts as its workspace's admin (shared/workspace.py
    ``is_workspace_admin``: a member admin, or a platform admin who entered; a delegated caller is capped at editor
    there). False without a workspace: deployment-wide the deployment's ``admins`` group decides instead."""
    return context is not None and is_workspace_admin(context)


def scope_for_caller(caller: Caller, aggregates_table: Any, *, workspace: WorkspaceScope | None,
                     workspace_admin: bool) -> CategoryScope:
    """The scope ``caller`` sees (see ``category_access.resolve_scope``), from their access row, categories and
    restricted sources in ``workspace`` (the deployment's when None): no row in the workspace means every category
    there, whatever the deployment's row says.

    Who sees everything without a read: deployment-wide the deployment's ``admins`` group acting as themselves; in a
    workspace only its admin role (``workspace_admin``, the caller's resolved role there: ``workspace_admin_of`` for a
    request, the member row's role for a worker), never the deployment's group. ``workspace_admin`` is ignored without
    a workspace, and has no default: every caller says what it knows of the role (a request: ``scope_in``)."""
    in_workspace = None if workspace is None else workspace_admin
    if category_access.sees_every_category(caller, workspace_admin=in_workspace):
        return category_access.UNRESTRICTED
    if not caller.subject:
        return category_access.NOTHING
    if aggregates_table is None:
        # Fail closed: an unconfigured deployment cannot prove the row is absent.
        raise ServiceError('Could not verify category access. Please retry.')
    row = read_access_row(aggregates_table, caller.subject, workspace=workspace)
    # The categories config (cached up to 5 min by shared.api) is read only when
    # owner grants can matter, so an owner change reaches readers within that TTL.
    config = (
        get_raw_categories_config(aggregates_table, workspace=workspace)
        if category_access.needs_categories_config(caller, row, workspace_admin=in_workspace) else ()
    )
    # The restricted source ids matter only to a caller without an explicit
    # `sources` grant; read uncached, so restricting a source applies at once.
    restricted = (
        read_restricted_sources(aggregates_table, workspace=workspace)
        if category_access.needs_restricted_sources(caller, row, workspace_admin=in_workspace) else frozenset()
    )
    return category_access.resolve_scope(caller, row, config, restricted, workspace_admin=in_workspace)


def scope_for_event(event: Mapping[str, Any], aggregates_table: Any,
                    *, context: WorkspaceContext | None) -> CategoryScope:
    """The scope for an API Gateway proxy event (403 without a subject) in the request's resolved membership
    ``context`` (None: deployment-wide): ``scope_in``."""
    return scope_in(caller_from_event(event), aggregates_table, context)


def scope_in(caller: Caller, aggregates_table: Any, context: WorkspaceContext | None) -> CategoryScope:
    """``scope_for_caller`` in the request's resolved membership ``context`` (None: deployment-wide): its workspace
    and whether the caller acts as its admin there."""
    return scope_for_caller(caller, aggregates_table, workspace=None if context is None else scope_of(context),
                            workspace_admin=workspace_admin_of(context))
