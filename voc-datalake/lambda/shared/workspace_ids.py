"""A workspace's id and the names built from it (docs/multi-workspace.md), with no import beyond the standard library.

Split out of shared/workspace.py (the request middleware, which imports the API helpers), so the asynchronous
workers that only need to check an id or build a name (the plugin ingestors, the processing-queue schema in
shared/ingest_schemas.py, the repository layer shared/ws_repo.py) carry none of the request path's imports.

* ``is_workspace_id``: ``ws_`` + a ULID, 26 Crockford base32 characters (no I, L, O, U), the first one 0-7.
* ``is_workspace_slug``: a slug a workspace may have (``WORKSPACE_SLUG``, not one of ``PLATFORM_SLUGS``), the
  ``<slug>`` of its pages' ``/workspace/<slug>`` (shared/platform_workspaces.py makes them; the engineering GitHub
  App's manifest returns into one, engineering/connectors/github_apps.py). A create also refuses the rest of
  ``RESERVED_WORKSPACE_SLUGS``: ``DEFAULT_WORKSPACE_SLUG`` (7.110.00) and ``BOARD_SIGN_IN_SLUG`` (``login``,
  8.00.00); a workspace made before either release may hold it, and its address keeps working.
* ``ws_key``: ``WS#{ws}#a#b``, a key inside the workspace.
* ``credentials_parameter_name``: where one plugin's credentials of one workspace live in SSM Parameter Store
  (decision 19): ``{prefix}/{ws}/credentials/{plugin}``, its keys as one JSON object (the webhook secret among them);
  ``credentials_path`` is their parent. The prefix is ``/voc/ws`` (``/<deployment prefix>-voc/ws`` in a prefixed
  deployment), which CDK hands every role that reads or writes them in ``WORKSPACE_PARAMETER_PREFIX``
  (lib/utils/workspace-secrets.ts). A plugin's config list is not a credential: it is a row (shared/plugin_configs.py).
* ``design_tools_parameter_name``: the workspace's design-tool tokens (Figma, GitHub; company context per workspace,
  part 2b), ``{prefix}/{ws}/credentials/_design_tools``: beside the plugins' under the same path, but no plugin id (a
  plugin id never starts with ``_``), so no plugin's name reaches it, a listing of the plugins' leaves it out, and the
  hard delete's sweep of the credentials path takes it.
* ``radar_exa_parameter_name``: the workspace's own Radar Exa key (docs/radar.md, "Exa"),
  ``{prefix}/{ws}/credentials/_radar_exa``: beside the design-tool tokens, under the same rule.
"""
from __future__ import annotations

import re
from typing import Final

# Standard library only as well (re): the plugin id rule, declared once.
from shared.plugin_identity import is_valid_plugin_identifier

#: The refusal's code when a workspace is not ``active`` (an ingestor's skip, the engineering module's fence).
WORKSPACE_NOT_ACTIVE: Final = 'workspace_not_active'

__all__ = [
    'ACTIVE',
    'ERASURE_REACHES',
    'RESERVED_WORKSPACE_SLUGS',
    'WORKSPACE_SLUG',
    'credentials_parameter_name',
    'credentials_path',
    'design_tools_parameter_name',
    'is_workspace_id',
    'is_workspace_slug',
    'radar_exa_parameter_name',
    'ws_key',
]

#: The status of a workspace in use (its ``META``'s ``status``): any other (``deleting``), or no ``META`` at all, is a
#: workspace nothing may enter or write (shared/workspace.py ``resolve_workspace``, shared/ws_repo.py
#: ``workspace_is_active``).
ACTIVE: Final = 'active'
#: The status of ``default`` while the migration copies the deployment's data into it (docs/multi-workspace.md, "The
#: migration into `default`": M2's create-default writes it, shared/platform_workspaces.py ``create_default``; M3's
#: mark ends it). Like any status but ``active``,
#: nothing may enter or write such a workspace; an erasure reaches it as it reaches an active one (precondition 8).
MIGRATING: Final = 'migrating'
#: The statuses whose workspace an erasure treats as in use (jobs/retention/exports.py: its exports' lock is taken):
#: ``active`` and ``migrating``, never ``deleting``.
ERASURE_REACHES: Final = frozenset({ACTIVE, MIGRATING})
#: ``ws_`` + a ULID: 26 Crockford base32 characters (no I, L, O, U), the first one 0-7 (128 bits).
WORKSPACE_ID_TEXT: Final = r'ws_[0-7][0-9A-HJKMNP-TV-Z]{25}'
#: The field an asynchronous message (SQS body, Lambda async payload) names its workspace in; every log line's tag too
#: (shared/system_log_scope.py). Re-exported by shared/ws_repo.py, where most modules import it from.
WORKSPACE_FIELD: Final = 'workspace_id'
_WORKSPACE_ID: Final = re.compile(WORKSPACE_ID_TEXT)
#: A parameter prefix: ``/`` then path segments of letters, digits, ``-`` and ``_`` (``/voc/ws``, ``/stg-voc/ws``).
_PREFIX: Final = re.compile(r'(?:/[A-Za-z0-9_-]+)+')
#: A workspace's slug: 3 to 40 of a-z, 0-9 and '-', neither first nor last a '-'.
WORKSPACE_SLUG: Final = re.compile(r'[a-z0-9][a-z0-9-]{1,38}[a-z0-9]')
#: Slugs that would read as a part of the platform in a ``/workspace/{slug}`` address or a mail address: no workspace
#: holds one, so none is ever an address.
PLATFORM_SLUGS: Final = frozenset({'admin', 'api', 'app', 'platform', 'www'})
#: The slug of the workspace a migrated deployment's data moves into (docs/multi-workspace.md decision 25, "The
#: migration into `default`"; reserved since 7.110.00). Unlike ``PLATFORM_SLUGS`` it is an address a workspace may
#: hold: default's own, once the migration makes it, or a workspace that took it before 7.110.00, which keeps it (a
#: slug is fixed at creation, decision 15).
DEFAULT_WORKSPACE_SLUG: Final = 'default'
#: The board pool's sign-in page, ``/board/login/…`` (frontend/src/pages/Board/boardHost.ts ``boardPlace``): a
#: workspace slugged so would have no public board page (its paths are the sign-in's), so no create takes it since
#: 8.00.00. Like ``DEFAULT_WORKSPACE_SLUG`` it stays an address: a workspace made before keeps its slug (decision 15)
#: and its pages, and its boards get no share link (shared/feature_boards_access.py ``share_base``).
BOARD_SIGN_IN_SLUG: Final = 'login'
#: Slugs no create may take (shared/platform_workspaces.py ``parse_new_workspace``: every create route, trials too).
RESERVED_WORKSPACE_SLUGS: Final = PLATFORM_SLUGS | {DEFAULT_WORKSPACE_SLUG, BOARD_SIGN_IN_SLUG}


def is_workspace_id(value: object) -> bool:
    """Whether ``value`` is a well-formed workspace id (``ws_`` + a ULID)."""
    return isinstance(value, str) and _WORKSPACE_ID.fullmatch(value) is not None


def is_workspace_slug(value: object) -> bool:
    """A slug a workspace may have, so an address: ``WORKSPACE_SLUG``'s shape and not one of ``PLATFORM_SLUGS``.
    ``default`` and ``login`` are: they are reserved for new workspaces only (``RESERVED_WORKSPACE_SLUGS``)."""
    return isinstance(value, str) and WORKSPACE_SLUG.fullmatch(value) is not None and value not in PLATFORM_SLUGS


def ws_key(ws: str, *parts: str) -> str:
    """``WS#{ws}#a#b``: a key inside the workspace. Refuses (ValueError) an id that is not well formed."""
    if not is_workspace_id(ws):
        raise ValueError('not a workspace id')
    return '#'.join(('WS', ws, *parts))


def credentials_path(prefix: str, ws: str) -> str:
    """``{prefix}/{ws}/credentials``, the parent of every plugin's credentials parameter in the workspace. Refuses
    (ValueError) an id that is not well formed, or a prefix that is not ``/a/b`` (empty, no leading ``/``, a trailing
    ``/``, ``..`` or any other character)."""
    if not is_workspace_id(ws):
        raise ValueError('not a workspace id')
    if not _PREFIX.fullmatch(prefix):
        raise ValueError('no parameter prefix')
    return f'{prefix}/{ws}/credentials'


def credentials_parameter_name(prefix: str, ws: str, plugin: str) -> str:
    """``{prefix}/{ws}/credentials/{plugin}``. Refuses (ValueError) a malformed workspace id or prefix, and a plugin id
    outside shared/plugin_identity.py's rule (so no ``/``, ``.`` or ``-`` can reach another plugin's name)."""
    path = credentials_path(prefix, ws)
    if not is_valid_plugin_identifier(plugin):
        raise ValueError('not a plugin id')
    return f'{path}/{plugin}'


#: The last segment of a workspace's design-tool tokens' name: outside the plugin id rule, so never a plugin's.
DESIGN_TOOLS_NAME: Final = '_design_tools'


def design_tools_parameter_name(prefix: str, ws: str) -> str:
    """``{prefix}/{ws}/credentials/_design_tools`` (see the module docstring). Refuses (ValueError) a malformed
    workspace id or prefix."""
    return f'{credentials_path(prefix, ws)}/{DESIGN_TOOLS_NAME}'


#: The last segment of a workspace's Radar Exa key's name: outside the plugin id rule, so never a plugin's.
RADAR_EXA_NAME: Final = '_radar_exa'


def radar_exa_parameter_name(prefix: str, ws: str) -> str:
    """``{prefix}/{ws}/credentials/_radar_exa`` (see the module docstring). Refuses (ValueError) a malformed workspace
    id or prefix."""
    return f'{credentials_path(prefix, ws)}/{RADAR_EXA_NAME}'
