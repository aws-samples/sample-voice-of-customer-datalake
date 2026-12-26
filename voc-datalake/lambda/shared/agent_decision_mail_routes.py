"""A person's own agent decision email (G258, docs/account-vs-admin.md, Account → Preferences), included by
``api/settings_handler.py``.

    GET /settings/my-decision-email                      (any signed-in user; in a workspace, any member)
        -> {available, enabled, language, updated_at}
    PUT /settings/my-decision-email {enabled?, language?}  (the person themselves, never a delegated caller)
        -> the same view

Self only, keyed by the caller's sub, in the scope ``X-Workspace-Id`` names (shared/request_workspace.py: the one 404
for a workspace the caller is not a member of); without it the deployment's. ``available`` says whether this
deployment sends them (``-c emailFrom``): without it the SPA hides the setting and the PUT is a 403. Who is mailed is
decided again at each send (agents/decision_mail/recipients.py): turning it on asks for the email, the decision card's
rule (the scope's admins for any agent, else the agent's owner) still decides who gets one.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from aws_lambda_powertools.event_handler.api_gateway import Router

from shared import agent_decision_mail as mail
from shared.briefing_subscription import site_url
from shared.forms_v2_draft_routes import aggregates
from shared.logging import logger, tracer
from shared.project_gate import require_person
from shared.request_body import json_object_body
from shared.request_workspace import request_workspace
from shared.ws_repo import optional_scope

__all__ = ['app']

FAILED_READ: Final = 'Failed to read the agent decision email setting'
FAILED_SAVE: Final = 'Failed to save the agent decision email setting'
DELEGATED: Final = 'The agent decision email setting is a person\'s own: a delegated caller cannot change it'

app = Router()
# voc-aggregates as the settings handler binds it for its routers (shared/forms_v2_draft_routes.py ``aggregates``, as
# shared/app_feedback_routes.py reads it): one binding, so a test that patches the handler's table patches this too.


@app.get('/settings/my-decision-email')
@tracer.capture_method
def get_my_decision_email():
    """The caller's own choice in the request's scope (no row: off)."""
    event = app.current_event.raw_event
    workspace = optional_scope(request_workspace(event, FAILED_READ))
    caller = require_person(event, DELEGATED)
    row = mail.get_preference(aggregates(), caller.subject, workspace=workspace)
    return mail.preference_view(row, is_available=mail.available())


@app.put('/settings/my-decision-email')
@tracer.capture_method
def put_my_decision_email():
    """Turn the caller's own decision email on or off, or change its language, in the request's scope."""
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_SAVE, fresh=True)
    caller = require_person(event, DELEGATED)
    changes = mail.validate_changes(json_object_body(app))
    origin = site_url()
    path = '' if context is None else f'/workspace/{context.slug}'
    view = mail.put_preference(aggregates(), sub=caller.subject, username=caller.username, changes=changes,
                               now=datetime.now(UTC), workspace=optional_scope(context),
                               site_url=f'{origin}{path}' if origin else '')
    logger.info('Agent decision email setting saved', extra={'enabled': view['enabled']})
    return view
