"""(7.616.00) "Use Fable for the judgement seats" (engineering/judgement_fable.py), included by ``api/agents_handler.py``:

    GET /agents/engineering/judgement-fable        -> {on, by, at, seats: {<seat>: {applies, model, reason}}}
    PUT /agents/engineering/judgement-fable  {on}  -> the same, set

An administrator's of the request's scope (the engineering gate, as every engineering write:
``require_engineering_admin``), off by default. Since 8.00.00 the scope's own, as the roles' models: a request naming
no workspace reads and sets the deployment's row (``SETTINGS#engineering`` / ``JUDGEMENT_FABLE``), one inside a
workspace that workspace's (``WS#{ws}#SETTINGS#engineering``, shared/engineering_settings_rows.py, its registry row in
the same transaction), and a workspace that never set it reads it off, never the deployment's. Each set writes its
create-only audit row before the change (``judgement_fable.on`` or ``judgement_fable.off``: who, when, and inside a
workspace its ``workspace_id``; the deployment's in ``AUDIT#engineering``, a workspace's in its own
``WS#{ws}#AUDIT#engineering``, shared/engineering_settings_view.py ``audit_key``), and a ``failed`` row when the change fails (503). ``seats`` says, whether on or off, what turning it on does for each seat here: Fable natively where
the deployment runs it (``aws_review``), the listed Fable on Kiro, or why it can't apply. 404 while the engineering
agents are off. The engineering package is imported where a route needs it (8.00.00 review), so this module loads in
a bundle without it (``-c engineeringAgents=false``: api/agents_handler.py imports it in every build).
"""
from __future__ import annotations

import secrets as _token
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from aws_lambda_powertools.event_handler.api_gateway import Router
from botocore.exceptions import BotoCoreError, ClientError

from shared import engineering_kiro_key as kiro_key
from shared.agents_store import require_agents_table as _agents_table
from shared.api import get_caller_subject
from shared.engineering_gate import require_engineering_admin_name
from shared.engineering_settings_rows import read_setting, setting_key, transact_setting
from shared.engineering_settings_view import SettingsView
from shared.engineering_workspace import engineering_scope
from shared.exceptions import ServiceUnavailableError, ValidationError
from shared.logging import logger, tracer
from shared.request_body import json_object_body
from shared.ws_repo import WorkspaceScope

if TYPE_CHECKING:
    from engineering import judgement_fable

__all__ = ['app', 'stored_setting']

app = Router()


def _seats(table: Any) -> dict[str, dict[str, Any]]:
    """What turning the setting on does for each seat here (``judgement_fable.applied`` as if on), on the one env built
    for the request (``model_choices.request_env``: the retention record read from its parameter, as every Agents API
    reader of it does), so the seats show what a start would run."""
    from engineering import judgement_fable
    from engineering.model_choices import request_env
    from engineering.runtime import harness_switch

    env = request_env()
    on_kiro = judgement_fable.SEATS & harness_switch.kiro_roles(env.get(harness_switch.HARNESS_ENV))
    listed = kiro_key.stored_listing(table)['models'] if on_kiro else []
    found = judgement_fable.applied(judgement_fable.Setting(on=True), env, listed)
    return {seat: {'applies': seat in found.choices,
                   'model': found.choices.get(seat, '').removeprefix(judgement_fable.KIRO_FABLE) or None,
                   'reason': found.reasons.get(seat)} for seat in sorted(judgement_fable.SEATS)}


def stored_setting(table: Any, *, workspace: WorkspaceScope | None = None) -> judgement_fable.Setting:
    """The setting as stored in voc-agents (off when never set), the deployment's or (``workspace``) the workspace's
    own; the card's answer and readiness's run models (api/agents_handler.py ``_readiness_settings``, 7.617.00) read
    it. A failed read raises (ClientError)."""
    from engineering import judgement_fable

    return judgement_fable.read_setting(read_setting(table, 'engineering', judgement_fable.SETTING_SK, workspace))


def _workspace(*, fresh: bool) -> WorkspaceScope | None:
    """The request's workspace (shared/engineering_workspace.py ``engineering_scope``), None for the deployment's."""
    return engineering_scope(app.current_event.raw_event, fresh=fresh)[1]


def _save(table: Any, item: dict[str, Any], workspace: WorkspaceScope | None, at: str) -> None:
    """The setting's row: the deployment's put as before, a workspace's through its view with its registry row."""
    from engineering import judgement_fable

    key = setting_key('engineering', judgement_fable.SETTING_SK, workspace)
    if workspace is None:
        table.put_item(Item={**key, **item})
        return
    transact_setting(table, [{'Put': {'Item': {**key, **item}}}], which='engineering', workspace=workspace, at=at)


def _state(table: Any, workspace: WorkspaceScope | None) -> dict[str, Any]:
    return {**stored_setting(table, workspace=workspace).view(), 'seats': _seats(table)}


def _audit(table: Any, kind: str, status: str, *, by: str, at: datetime, row_id: str, error: str = '',
           workspace: WorkspaceScope | None = None) -> None:
    """The audit row in the request's scope (8.00.00 review): the deployment's ``AUDIT#engineering``, or inside a
    workspace its own ``WS#{ws}#AUDIT#engineering`` through its view (D8; since 8.00.00's decision #14 an audit partition
    the audit-row guard covers, kept when the workspace is deleted). ``by``: the caller's sub (stream R3A: an audit row
    no erasure can rewrite never holds a username; the setting's row keeps the name it shows)."""
    extra: dict[str, str] = {'workspace_id': workspace.ws} if workspace is not None else {}
    if error:
        extra['error_code'] = error
    SettingsView(table, workspace).put_audit(kind, status, by=by, at=at, row_id=row_id, extra=extra)


@app.get('/agents/engineering/judgement-fable')
@tracer.capture_method(capture_response=False)
def get_judgement_fable():
    """→ the setting and what it does for each seat here."""
    require_engineering_admin_name(app.current_event.raw_event)
    try:
        return _state(_agents_table(), _workspace(fresh=False))
    except (ClientError, BotoCoreError) as error:
        logger.warning('engineering: the judgement seats\' Fable setting could not be read',
                       extra={'error_type': type(error).__name__})
        raise ServiceUnavailableError('the judgement seats\' Fable setting could not be read: retry') from None


@app.put('/agents/engineering/judgement-fable')
@tracer.capture_method(capture_response=False)
def put_judgement_fable():
    """``{on: bool}`` → the setting, set and audited; 400 for any other body."""
    from engineering import judgement_fable

    by = require_engineering_admin_name(app.current_event.raw_event)
    by_sub = get_caller_subject(app.current_event.raw_event)
    body = json_object_body(app)
    if set(body) != {'on'} or not isinstance(body['on'], bool):
        raise ValidationError('the body is {on: true | false}')
    table, at, row_id = _agents_table(), datetime.now(UTC), _token.token_hex(4)
    workspace = _workspace(fresh=True)
    kind = 'judgement_fable.on' if body['on'] else 'judgement_fable.off'
    try:
        _audit(table, kind, 'requested', by=by_sub, at=at, row_id=row_id, workspace=workspace)
        try:
            _save(table, {'on': body['on'], 'by': by, 'at': at.isoformat()}, workspace, at.isoformat())
        except (ClientError, BotoCoreError) as error:
            code = error.response.get('Error', {}).get('Code', '') if isinstance(error, ClientError) else ''
            _audit(table, kind, 'failed', by=by_sub, at=at, row_id=row_id, error=str(code or type(error).__name__),
                   workspace=workspace)
            raise
        logger.info('engineering: the judgement seats\' Fable setting set', extra={'kind': kind})
    except (ClientError, BotoCoreError) as error:
        logger.warning('engineering: the judgement seats\' Fable setting could not be set',
                       extra={'error_type': type(error).__name__})
        raise ServiceUnavailableError('the judgement seats\' Fable setting could not be saved: retry') from None
    saved = judgement_fable.Setting(on=body['on'], by=by, at=at.isoformat()).view()
    try:
        return {**saved, 'seats': _seats(table)}
    except (ClientError, BotoCoreError) as error:
        # (voc-eval2's 11:21: saved and audited, only its effect unread: never "could not be saved")
        logger.warning('engineering: the judgement seats\' Fable setting saved, its effect unread',
                       extra={'error_type': type(error).__name__})
        return {**saved, 'seats': {}, 'seats_unread': True}
