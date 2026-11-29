"""The platform's retention windows (7.133.00, projects 3h-M0c), included by ``api/settings_handler.py``.

    GET /settings/retention-windows                -> {windows: [{id, retention_days, retention_legal_basis}],
                                                       state, updated_at}
    PUT /settings/retention-windows {windows: [...]} -> {success, windows}

The one route that sets a window (docs/multi-workspace.md, "The retention windows' platform home"): the windows and
their legal bases are the platform's retention defaults, one row (shared/retention_defaults.py), which every scope's
items take. Until the migration's mark this is the deployment's admins' route (no ``X-Workspace-Id``: a request that
names a workspace is refused, 400, since a workspace's profile holds no window; not through a delegated caller, an
MCP token, an agent or a plan step, 403), as setting a window on a profile was; after the mark it becomes the
platform admins' (planned with the mark, not built).

Absent is not empty: before the upgrade step (scripts/retention/move_windows.py) has written the row, both answer
503 by name (``RetentionDefaultsMissing``). A change is refused (503, ``WindowsMoving``) while the step has written
the row but not yet stripped the profiles' copy, which older code may still read; it is written only while the row
still says so (a conditional put), and clears this container's profile and window caches and bumps the deployment's
config version, as a profile save does (other containers' caches follow within their 5 minutes).

Both ride the settings API's own ``/settings/{proxy+}`` (lib/stacks/api-routes.ts): no new API Gateway resource.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any, Final

from aws_lambda_powertools.event_handler.api_gateway import Router
from botocore.exceptions import ClientError

from shared.api import get_caller_subject, require_admin
from shared.aws import is_conditional_check_failure
from shared.data_version import bump_config_version
from shared.exceptions import AuthorizationError, ValidationError
from shared.http_cache import request_header
from shared.logging import logger, tracer
from shared.project_gate import caller_from_event
from shared.request_body import json_object_body
from shared.retention_defaults import (
    STATE_STRIPPED,
    WindowsMoving,
    clear_retention_defaults_cache,
    read_row,
    read_windows,
    refused,
    validate_windows,
)
from shared.source_profiles import clear_source_profiles_cache
from shared.tables import configured_table
from shared.timestamps import now_iso
from shared.workspace import WORKSPACE_HEADER

__all__ = ['app', 'bind_aggregates_table']

app = Router()
#: The including handler's voc-aggregates getter (``bind_aggregates_table``); empty until it binds one.
_bound: list[Callable[[], Any]] = []

NOT_IN_A_WORKSPACE: Final = ("The retention windows are the platform's and apply to every workspace's items: set them "
                             'in Administration, not in a workspace')


def bind_aggregates_table(source: Callable[[], Any]) -> None:
    """Read voc-aggregates through the including handler's own table (``source()``), so a test that patches the
    handler's table patches this router's too."""
    _bound[:] = [source]


def _table() -> Any:
    return configured_table(_bound[0]() if _bound else None, 'Aggregates')


def _require_window_admin(event: dict) -> None:
    """The deployment's admins, acting as themselves, and only for a request that names no workspace: a request with
    an ``X-Workspace-Id`` header is refused before anything is resolved or read (no workspace is ever entered here)."""
    named = request_header(event, WORKSPACE_HEADER)
    if isinstance(named, str) and named.strip():
        raise ValidationError(NOT_IN_A_WORKSPACE)
    require_admin(event)
    if caller_from_event(event).delegated:
        raise AuthorizationError('The retention windows cannot be read or changed by a delegated caller')


def _stored(row: dict[str, Any] | None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """The row and its windows sorted by source id; the named 503 when it is absent or corrupt (``read_windows``)."""
    windows, reason = read_windows(row)
    if row is None or windows is None:
        raise refused(reason)
    return row, [window for _id, window in sorted(windows.items())]


@app.get('/settings/retention-windows')
@tracer.capture_method
def get_retention_windows() -> dict[str, Any]:
    """The platform's windows, for the deployment's admins (the module docstring)."""
    event = app.current_event.raw_event
    _require_window_admin(event)
    row, windows = _stored(read_row(_table()))
    return {'windows': windows, 'state': row.get('state'), 'updated_at': row.get('updated_at')}


@app.put('/settings/retention-windows')
@tracer.capture_method
def put_retention_windows() -> dict[str, Any]:
    """Replace the platform's windows (body ``{windows}``, each with its legal basis), for the deployment's admins,
    once the upgrade step has finished (the module docstring)."""
    event = app.current_event.raw_event
    _require_window_admin(event)
    try:
        windows = validate_windows(json_object_body(app).get('windows'))
    except ValueError as e:
        raise ValidationError(str(e)) from e
    table = _table()
    row, _windows = _stored(read_row(table))
    if row.get('state') != STATE_STRIPPED:
        raise WindowsMoving
    # Who saved, by the caller's subject only: the row is kept for good and no erasure reaches it, so no name or
    # address (as the upgrade step records itself, scripts/retention/move_windows.py).
    item = {**row, 'windows': windows, 'updated_at': now_iso(), 'updated_by': get_caller_subject(event)}
    try:
        table.put_item(Item=item, ConditionExpression='#state = :stripped',
                       ExpressionAttributeNames={'#state': 'state'},
                       ExpressionAttributeValues={':stripped': STATE_STRIPPED})
    except ClientError as e:
        if is_conditional_check_failure(e):
            raise WindowsMoving from e
        raise
    clear_retention_defaults_cache()
    clear_source_profiles_cache()
    bump_config_version(table, None)
    logger.info('Retention windows saved', extra={'windows': len(windows)})
    return {'success': True, 'windows': windows}
