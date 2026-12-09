"""Radar's Exa key routes (included by ``radar_handler``, docs/radar.md → "Exa").

    PUT    /radar/settings/exa-key   {api_key}  (admin) -> {success: true, exa_configured: true}
    DELETE /radar/settings/exa-key              (admin) -> {success: true, exa_configured: false}

Outside a workspace the key is the deployment's (``shared.radar_exa_key``: ``RADAR_EXA_PARAMETER``), changed by the
deployment's admins, as before. Inside one (``X-Workspace-Id``) it is that workspace's own, changed by its admins acting
as themselves (``require_settings_admin``: a delegated caller, an MCP token or an agent, never changes it): a
SecureString in its credentials, ``/voc/ws/{ws}/credentials/_radar_exa`` (shared/workspace_credentials.py,
decision 19), under the deployment's customer-managed key; each change is recorded in the workspace's audit first (the
caller and the asked change, ``save`` or ``remove``, never the key), and a change that then fails gets a second row
saying so. A workspace never reads, sets or removes the deployment's key, and the deployment's admins never change a
workspace's.

The key is never returned, logged or echoed in an error. A change bumps the Radar version (the workspace's own inside
one), so the cached ``GET /radar`` shows the new ``settings.exa_configured`` (docs/caching.md).

``settings_view`` is the ``settings`` object ``GET /radar`` and ``GET /radar/settings`` answer: the scan settings plus
``exa_configured`` (the scope's own key, read WITHOUT decryption).
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any, Final

from aws_lambda_powertools.event_handler.api_gateway import Router
from botocore.exceptions import BotoCoreError, ClientError

from shared.audit_rows import put_new_audit_row
from shared.aws import get_ssm_client
from shared.data_version import bump_radar_version
from shared.delete_audit import actor_from_event
from shared.exceptions import ConfigurationError, ServiceError, ValidationError
from shared.logging import logger, tracer
from shared.radar_exa_key import delete_exa_key, exa_key_configured, put_exa_key, validate_exa_key
from shared.radar_settings import load_settings
from shared.request_body import json_body_value
from shared.request_workspace import request_workspace, require_settings_admin
from shared.tables import configured_table, get_workspaces_table
from shared.timestamps import now_iso
from shared.workspace import audit_key, audit_sort_key, scope_of
from shared.workspace_credentials import delete_radar_exa_key, radar_exa_key_stored, save_radar_exa_key
from shared.workspace_ids import radar_exa_parameter_name
from shared.workspace_plugin_store import WORKSPACE_PARAMETER_KEY_ENV, workspace_parameter_prefix
from shared.ws_repo import WorkspaceScope

__all__ = ['FAILED_WORKSPACE', 'app', 'bind_radar_table', 'settings_view']

app = Router()
_radar_table: dict[str, Callable[[], Any]] = {}

#: A request whose workspace could not be resolved (a DynamoDB fault).
FAILED_WORKSPACE = 'Failed to open Radar'
#: The kind of a workspace's audit row for a change of its Exa key (``action``: ``save`` or ``remove``, the asked
#: change; a second row with ``failed: true`` when it failed).
EXA_KEY_CHANGE_KIND: Final = 'radar_exa_key'


def bind_radar_table(source: Callable[[], Any]) -> None:
    """The including handler's voc-radar table getter (the version bump writes there)."""
    _radar_table['source'] = source


def _table() -> Any:
    return _radar_table['source']()


def _workspace_key_stored(workspace: WorkspaceScope) -> bool:
    """Whether the workspace saved its own key (read without decryption). Unreadable (logged by type, never a value)
    reads as not stored, as the deployment's does (``exa_key_configured``): the settings still open."""
    try:
        return radar_exa_key_stored(get_ssm_client(), workspace_parameter_prefix(), workspace.ws)
    except (ClientError, BotoCoreError, ConfigurationError, ValueError) as error:
        # ValueError: a prefix CDK handed malformed (shared/workspace_ids.py refuses it before any call).
        logger.warning("Radar: a workspace's Exa key status could not be read",
                       extra={'error_type': type(error).__name__})
        return False


def settings_view(table: Any, *, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """The scan settings (``workspace``'s with one) and whether that scope's own Exa key is stored."""
    configured = exa_key_configured() if workspace is None else _workspace_key_stored(workspace)
    return {**load_settings(table, workspace=workspace), 'exa_configured': configured}


def _admin_scope() -> WorkspaceScope | None:
    """The scope the caller changes the key of, after its admin gate: the request's workspace (its admins, acting as
    themselves), or None for the deployment's (its ``admins`` group). The including handler's middleware has just
    resolved the request fresh (lambda/api/radar_handler.py); this read is served from the warm cache that read filled,
    so it reads no row again and a platform admin's entry is checked and audited once."""
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_WORKSPACE)
    require_settings_admin(event, context)
    return None if context is None else scope_of(context)


def _record(workspace: WorkspaceScope, action: str, **more: Any) -> None:
    """A row in the workspace's own audit (``AUDIT#WS#{ws}``: the caller, the asked ``action``, ``save`` or
    ``remove``, the time, and ``more``); raises when it cannot be written."""
    at = now_iso()
    put_new_audit_row(configured_table(get_workspaces_table(), 'Workspaces'), {
        'pk': audit_key(workspace.ws), 'sk': audit_sort_key(at), 'kind': EXA_KEY_CHANGE_KIND,
        'actor': actor_from_event(app.current_event.raw_event), 'action': action, **more, 'at': at})


def _record_failure(workspace: WorkspaceScope, action: str) -> None:
    """The asked change failed: a second row says so (``failed: true``), so the trail never reads as a change made.
    Best effort: a row that cannot be written is logged, and the request's 500 stands."""
    try:
        _record(workspace, action, failed=True)
    except (ClientError, BotoCoreError) as error:
        logger.warning("Radar: a failed Exa key change's audit row could not be written",
                       extra={'error_type': type(error).__name__})


def _in_workspace(workspace: WorkspaceScope, action: str, said: str, change: Callable[[Any, str], None]) -> None:
    """Make ``change`` on the workspace's own parameter: its name built first (a malformed prefix is a 500 before
    anything is written), the asked ``action`` recorded BEFORE the change (so no change is ever without its row), then
    the change, then the workspace's Radar version. An AWS refusal or fault is a ``ServiceError`` (500, "could not be
    ``said``", the error's type in the log, never the key), and a second audit row records the failure."""
    prefix = workspace_parameter_prefix()
    try:
        radar_exa_parameter_name(prefix, workspace.ws)
    except ValueError as error:
        raise ConfigurationError('Workspace parameters not configured') from error
    _record(workspace, action)
    try:
        change(get_ssm_client(), prefix)
    except (ClientError, BotoCoreError) as error:
        logger.warning("Radar: a workspace's Exa key could not be changed", extra={'error_type': type(error).__name__})
        _record_failure(workspace, action)
        raise ServiceError(f'The Exa key could not be {said}') from error
    bump_radar_version(_table(), workspace)


@app.put('/radar/settings/exa-key')
@tracer.capture_method
def put_key():
    """Admin: store (or replace) the scope's Exa API key (the workspace's own inside one, by its admins)."""
    workspace = _admin_scope()
    try:
        key = validate_exa_key(json_body_value(app))
    except ValueError as exc:
        raise ValidationError(str(exc)) from None
    if workspace is None:
        put_exa_key(key)
        bump_radar_version(_table())
    else:
        key_id = os.environ.get(WORKSPACE_PARAMETER_KEY_ENV, '')
        if not key_id:
            raise ConfigurationError('Workspace parameters not configured')
        _in_workspace(workspace, 'save', 'saved',
                      lambda ssm, prefix: save_radar_exa_key(ssm, prefix, workspace.ws, key, key_id=key_id))
    logger.info('Radar: Exa key stored')
    return {'success': True, 'exa_configured': True}


@app.delete('/radar/settings/exa-key')
@tracer.capture_method
def delete_key():
    """Admin: remove the scope's Exa API key (its scan stops using Exa; the workspace's own inside one)."""
    workspace = _admin_scope()
    if workspace is None:
        delete_exa_key()
        bump_radar_version(_table())
    else:
        _in_workspace(workspace, 'remove', 'removed',
                      lambda ssm, prefix: delete_radar_exa_key(ssm, prefix, workspace.ws))
    logger.info('Radar: Exa key removed')
    return {'success': True, 'exa_configured': False}
