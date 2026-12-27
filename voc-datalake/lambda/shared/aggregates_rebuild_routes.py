"""Replay limits on the settings API (8.00.00, G135; included by ``api/settings_handler.py``; docs/categories.md,
docs/processing-pipeline.md):

    GET  /settings/categories/reprocess/{job_id}/changes  (the scope's admins) -> {job_id, items, total, kept_limit,
                                                                                 truncated}
    POST /settings/aggregates/rebuild {date_from, date_to} (the scope's admins) -> 202 {job}
    GET  /settings/aggregates/rebuild                     (the scope's admins) -> {job | null, last_check | null}

With ``X-Workspace-Id`` the workspace's own (its admins, ``require_settings_admin``; another workspace's job id is the
404 of one that exists nowhere), without it the deployment's, for the deployment's ``admins``, as the reprocess routes.

The comparison is what a reprocess job rewrote, item by item (shared/reprocess_changes.py). The rebuild recounts the
scope's counters for the range from its stored items (shared/aggregates_rebuild_jobs.py, worker
``voc-aggregates-rebuild``): one replay of a scope at a time (409 while a rebuild or a reprocess runs), recorded on its
job row (who, when, the range, the progress), its end a job notice (``aggregates_rebuild``). The read answers the
newest job and the scope's newest daily check (shared/aggregates_check.py), so the panel shows what drifted.
"""
from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from typing import Final

from aws_lambda_powertools.event_handler import Response, content_types
from aws_lambda_powertools.event_handler.api_gateway import Router

from shared import aggregates_check
from shared import aggregates_rebuild_jobs as rebuild_jobs
from shared import reprocess_changes
from shared import reprocess_jobs
from shared.api import get_caller_subject
from shared.aws import invoke_lambda_async
from shared.caller_claims import first_claim
from shared.exceptions import ConfigurationError, ConflictError, NotFoundError, ServiceError
from shared.forms_v2_draft_routes import aggregates
from shared.logging import logger, tracer
from shared.model_profile import payload_fields
from shared.request_body import json_object_body
from shared.request_workspace import request_workspace, require_settings_admin
from shared.workspace_routing import workspace_payload
from shared.ws_repo import optional_scope

__all__ = ['app']

app = Router()

#: The worker (VocProcessingStack), started by async invoke of its deterministic name.
REBUILD_FUNCTION_ENV: Final = 'AGGREGATES_REBUILD_FUNCTION'
FAILED_CHANGES_READ: Final = 'Failed to retrieve what the reprocess changed'
FAILED_REBUILD_START: Final = 'Failed to start the rebuild'
FAILED_REBUILD_READ: Final = 'Failed to retrieve the rebuild'


def _caller_label(event: dict) -> str:
    """Who started a job, for the admins' job view (username, else email, else sub)."""
    return first_claim(event, ('cognito:username', 'username', 'email')) or get_caller_subject(event)


@app.get('/settings/categories/reprocess/<job_id>/changes')
@tracer.capture_method
def get_reprocess_changes(job_id: str):
    """What a reprocess job of the scope rewrote (404 for an id that is no job of the scope's)."""
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_CHANGES_READ)
    require_settings_admin(event, context)
    scope = optional_scope(context)
    table = aggregates()
    if not reprocess_jobs.is_job_id(job_id) or reprocess_jobs.get_job(table, job_id, scope) is None:
        raise NotFoundError('Reprocess job not found')
    return reprocess_changes.changes_view(table, job_id, scope)


@app.post('/settings/aggregates/rebuild')
@tracer.capture_method
def start_aggregates_rebuild():
    """Start a rebuild of the scope's counters for ``{date_from, date_to}`` (202); 409 while the scope replays."""
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_REBUILD_START, fresh=True)
    require_settings_admin(event, context)
    scope = optional_scope(context)
    function_name = os.environ.get(REBUILD_FUNCTION_ENV, '')
    if not function_name:
        raise ConfigurationError('Aggregates rebuild worker not configured')
    now = datetime.now(UTC)
    date_from, date_to = rebuild_jobs.parse_range(json_object_body(app), now.date())
    table = aggregates()
    job = rebuild_jobs.start_job(table, date_from=date_from, date_to=date_to, started_by=_caller_label(event),
                                 started_by_sub=get_caller_subject(event), now=now, scope=scope)
    if job is None:
        raise ConflictError('A rebuild or a reprocess of these counters is already queued or running')
    try:
        invoke_lambda_async(function_name, workspace_payload({'job_id': job['sk'], **payload_fields()}, context))
    except Exception as error:
        logger.exception('Failed to start the aggregates rebuild worker')
        reprocess_jobs.finish_job(table, job['sk'], reprocess_jobs.STATUS_FAILED, error='Could not start the worker',
                                  scope=scope, job_type=rebuild_jobs.JOB_TYPE)
        raise ServiceError(FAILED_REBUILD_START) from error
    logger.info('Aggregates rebuild started', extra={'job_id': job['sk'], 'date_from': date_from, 'date_to': date_to})
    return Response(status_code=202, content_type=content_types.APPLICATION_JSON,
                    body=json.dumps({'job': rebuild_jobs.job_view(job)}))


@app.get('/settings/aggregates/rebuild')
@tracer.capture_method
def get_aggregates_rebuild():
    """The scope's newest rebuild and its newest daily check."""
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_REBUILD_READ)
    require_settings_admin(event, context)
    scope = optional_scope(context)
    table = aggregates()
    job = rebuild_jobs.latest_job(table, scope)
    return {'job': rebuild_jobs.job_view(job) if job else None,
            'last_check': aggregates_check.result_view(aggregates_check.latest_result(table, scope))}
