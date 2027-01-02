"""
Settings API Lambda - Handles /settings/*
Manages brand configuration and categories.
"""

import json
import os
import re
import sys
import uuid
from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

# Add shared module to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Category reprocess routes (see the section at the end of this module).
from aws_lambda_powertools.event_handler import Response, content_types

from shared import (
    adoption_routes,
    agent_decision_mail_routes,
    aggregates_rebuild_routes,
    app_feedback_routes,
    appearance_routes,
    assist_jobs,
    briefing_prefs,
    briefing_requests,
    briefing_store,
    briefing_subscription,
    category_access,
    company_context,
    company_logo,
    config_write_guard,
    deployment_freeze,
    design_assets,
    design_icons,
    design_logo,
    design_references,
    extracted_design,
    form_theme,
    forms_report_routes,
    forms_v2_draft,
    forms_v2_draft_routes,
    forms_v2_report_ai,
    image_model_quota,
    image_model_status,
    lineage_owed,
    model_agreements,
    model_capacity,
    model_check,
    model_pick,
    onboarding,
    reference_urls,
    reprocess_jobs,
    reprocess_slices,
    retention_windows_routes,
    web_search_model_probe,
    write_audit,
)
from shared import email_intake_settings as inbox
from shared.api import (
    ALL_TIME_DAYS,
    DAYS_NOT_AN_INTEGER_MESSAGE,
    MAX_FEEDBACK_WINDOW_DAYS,
    api_handler,
    caller_label,
    create_api_resolver,
    get_caller_subject,
    is_admin,
    require_admin,
    validate_bool,
)
from shared.app_feedback_tag import FEEDBACK_FORM_SOURCE
from shared.audit_rows import put_new_audit_row
from shared.aws import (
    cancelled_by_condition,
    get_dynamodb_resource,
    get_s3_client,
    get_ssm_client,
    invoke_lambda_async,
    is_action_event,
    is_conditional_check_failure,
)
from shared.caller_claims import first_claim
from shared.categories_key import CATEGORIES_SETTINGS_KEY
from shared.category_access import CategoryScope
from shared.category_config import validate_categories
from shared.category_gate import CATEGORIES_KIND, scope_in
from shared.data_version import bump_config_version
from shared.delete_audit import DELETE_NOT_RECORDED_CODE, actor_from_event, record_delete_first
from shared.design_references import DESIGN_CAPTURE_ACTION
from shared.digests import sha256_hex
from shared.dimension_config import (
    DIMENSIONS_KIND,
    DIMENSIONS_SETTINGS_KEY,
    load_dimensions_config,
    validate_dimensions,
    with_builtin_dimensions,
)
from shared.engagement_config import BRAND_KEY
from shared.erasure_jobs import job_stalled, stalled_error
from shared.erasure_lift import lift_requested
from shared.erasure_listing import erasure_page, parse_cursor
from shared.erasure_resolution import resolve_participants
from shared.erasure_scope import (
    fail_unstarted_job,
    job_event,
    listed_jobs,
    no_platform_admin_entry,
    put_job_row,
    refuse_field_in_workspace,
    require_erasure_admin,
    scoped_job_row,
    whole_source_in,
)
from shared.exceptions import (
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    NotFoundError,
    ServiceError,
    ServiceUnavailableError,
    ValidationError,
)
from shared.feature_requests_raw import erasure_reaches_boards
from shared.ingest_tables import table_view
from shared.legal_basis import required_legal_basis
from shared.logging import logger, tracer
from shared.model_config import (
    ALLOWED_MODEL_IDS,
    ALLOWED_MODELS,
    DEFAULT_SURFACE,
    MODEL_DEFAULT_KEY,
    WEB_SEARCH_MODEL_IDS,
    WEB_SEARCH_MODELS,
    WEB_SEARCH_SURFACE,
    automatic_model_id,
    check_enforced,
    clear_model_cache,
    fallback_chain,
    keeps_own_default,
    kept_verdicts,
    offered_picker_surfaces,
    surface_allowlist,
    surface_default,
    web_search_offered,
)
from shared.model_fallback import error_code
from shared.model_picks import deployment_floor, picks_key
from shared.model_profile import payload_fields
from shared.participant_supports import ORIGIN as PARTICIPANT_ORIGIN
from shared.participant_supports import is_participant_erasure
from shared.participants_tables import transact
from shared.prioritization_keys import ROOM_BALLOT_ID_RE
from shared.project_gate import caller_from_event
from shared.project_request_scope import DEPLOYMENT, ProjectScope, project_scope
from shared.request_body import json_body_value, json_object_body, reject_unknown_fields
from shared.request_workspace import request_workspace, require_settings_admin, require_workspace_writer
from shared.retention import (
    BALLOT_FIELD,
    ERASURE_ID_RE,
    ERASURE_JOB_COUNTERS,
    ERASURE_JOB_PK,
    ERASURE_JOB_PREFIX,
    ERASURE_OPTIONAL_COUNTERS,
    REQUEST_FIELDS,
    SOURCE_FIELD,
    reaches_workspaces,
)
from shared.retention_defaults import WINDOW_FIELDS, carried_windows, read_row
from shared.scope_names import (
    HiddenNames,
    component_names_hidden,
    hidden_names_for,
    scoped_company_context,
    scoped_design_system,
)
from shared.scoped_keys import link_seconds, scoped_pk
from shared.source_erasure import (
    SourceLocked,
    acquire_source_lock,
    blocking_job,
    known_sources,
    release_source_lock,
)
from shared.source_profiles import (
    PII_POLICIES,
    PII_REDACT,
    SOURCE_ID_RE,
    SOURCES_KIND,
    SOURCES_SETTINGS_KEY,
    clear_source_profiles_cache,
    default_pii_of,
    load_source_profiles,
    load_source_settings,
    profile_for,
    stored_default_pii,
    stored_profiles,
    validate_source_profiles,
    window_fields_problem,
    workspace_profiles_problem,
)
from shared.tables import configured_table, get_workspaces_table
from shared.timestamps import now_iso, parse_iso
from shared.url_policy import validate_url
from shared.workspace import WorkspaceContext, audit_sort_key, is_workspace_admin, put_workspace_audit_row
from shared.workspace_config import config_key, get_config_item, put_config_item
from shared.workspace_credentials import (
    DESIGN_TOOLS_CREDENTIALS,
    DESIGN_TOOLS_TOKENS,
    MalformedCredentials,
    checked_credentials,
    read_design_tools,
    read_object_parameter,
    save_design_tools,
    save_object_parameter,
)
from shared.workspace_plugin_store import (
    WORKSPACE_PARAMETER_KEY_ENV,
    WORKSPACE_PARAMETER_PREFIX_ENV,
    workspace_parameter_prefix,
)
from shared.workspace_request import RequestWorkspace
from shared.workspace_routing import CLAIMED, claim_inbox, claimed_by, release_inbox, workspace_payload
from shared.workspace_settings import settings_key
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, optional_scope, scope_of, ws_table

dynamodb = get_dynamodb_resource()
AGGREGATES_TABLE = os.environ.get("AGGREGATES_TABLE", "")
aggregates_table = dynamodb.Table(AGGREGATES_TABLE) if AGGREGATES_TABLE else None
CATEGORY_REPROCESS_FUNCTION = os.environ.get("CATEGORY_REPROCESS_FUNCTION", "")
# The retention / erasure worker (`voc-retention`), started by POST /settings/erasure.
RETENTION_FUNCTION = os.environ.get("RETENTION_FUNCTION", "")

# The brand is a workspace's (decision 6): its row is under the workspace the request names; a request that names
# none keeps the deployment's row, as before (shared/request_workspace.py), the one engagement_config reads.
BRAND_KIND = "brand"
FAILED_BRAND_READ = 'Failed to retrieve brand settings'
FAILED_BRAND_SAVE = 'Failed to save brand settings'
#: The brand's own fields: what every AI surface of the workspace reads (a full brand PUT writes them all).
BRAND_FIELDS: Final = ('brand_name', 'brand_handles', 'hashtags', 'urls_to_track')
#: The workspace's feedback-form brand (7.55.01, the forms builder's "Your brand" preset): a theme checked by
#: shared/form_theme.py, on the same row; a new form starts on it. A PUT naming only it changes only it.
FORM_THEME_FIELD: Final = 'form_theme'
# The resolved problems are a workspace's (docs/multi-workspace.md, "Per-workspace configuration"): their row is
# under the workspace the request names (shared/request_workspace.py), keyed by shared/workspace_settings.py. A request
# that names none keeps the deployment's row, as before.
RESOLVED_PROBLEMS_KIND = "resolved_problems"
DEPLOYMENT_RESOLVED_PROBLEMS_KEY: Final = {'pk': "SETTINGS#resolved_problems", 'sk': "config"}
FAILED_RESOLVED_READ = "Failed to retrieve resolved problems"
FAILED_RESOLVED_WRITE = "Failed to update problem resolution"
# The categories, the dimensions and the source profiles are a workspace's (docs/multi-workspace.md, since 7.08.00):
# with `X-Workspace-Id` the six routes read and write `WS#{ws}#SETTINGS#{kind}` (shared/workspace_config.py), any
# member reads and the workspace's admins write (`require_settings_admin`); without it, the deployment's rows and its
# `admins`, as before. A workspace that saved none of a kind has none (the deployment's row is never its default).
FAILED_CATEGORIES_READ = 'Failed to retrieve categories'
FAILED_CATEGORIES_SAVE = 'Failed to save categories'
FAILED_DIMENSIONS_READ = 'Failed to retrieve dimensions'
FAILED_DIMENSIONS_SAVE = 'Failed to save dimensions'
FAILED_SOURCES_READ = 'Failed to retrieve source profiles'
FAILED_SOURCES_SAVE = 'Failed to save source profiles'
# The category reprocess (since 7.13.00): a workspace's own job with `X-Workspace-Id`, for its admins
# (`require_settings_admin`), the deployment's without it, as before.
FAILED_REPROCESS_START = 'Failed to start reprocess job'
FAILED_REPROCESS_READ = 'Failed to retrieve the reprocess job'
FAILED_REPROCESS_CANCEL = 'Failed to cancel the reprocess job'

# Problem keys are client-built as "category|subcategory|normalized problem
# text". Bound their size in characters AND UTF-8 bytes (CJK text triples
# the byte cost) plus the entry count. 255 bytes keeps every key safely
# inside DynamoDB's strictest name-length constraints (the documented
# 255-byte expression limit measures the alias token, but capping the real
# name too costs nothing and removes the ambiguity) and shrinks the item
# math: worst case 500 entries x ~295 bytes ≈ 148KB, far under the 400KB cap.
MAX_PROBLEM_KEY_LEN = 255
MAX_PROBLEM_KEY_BYTES = 255
MAX_RESOLVED_ENTRIES = 500

# Resolution keys are derived CLIENT-side from similarity groups, so a key
# can be orphaned forever when its group re-forms differently (issue #159):
# nothing would ever unresolve it and it would hold one of the 500 slots.
# Entries therefore expire after this many days: GET filters them out (an
# old resolution resurfaces for re-review) and hitting the entry cap prunes
# them from storage. 0 disables expiry entirely.
RESOLVED_PROBLEMS_TTL_DAYS = 180
# REMOVE-expression chunk size when pruning (bounded so the update
# expression stays far below DynamoDB's 4KB expression limit).
_PRUNE_CHUNK_SIZE = 20

app = create_api_resolver()
# The deployment's start theme (shared/appearance_routes.py); reads the table at call time.
appearance_routes.bind_aggregates_table(lambda: aggregates_table)
app.include_router(appearance_routes.app)
# A feedback form's AI draft, POST /settings/form-drafts and GET /settings/form-drafts/{job_id}
# (shared/forms_v2_draft_routes.py, workspace-scoped like the form routes): served here, beside the job rows and the
# twin this role already owns, so the forms Lambda, which also serves the public widget routes, holds no worker invoke
# and no jobs-table action.
forms_v2_draft_routes.bind_aggregates_table(lambda: aggregates_table)
app.include_router(forms_v2_draft_routes.app)
# The platform's retention windows (7.133.00), GET and PUT /settings/retention-windows
# (shared/retention_windows_routes.py): the one route that sets a window, the deployment's admins' until the mark.
retention_windows_routes.bind_aggregates_table(lambda: aggregates_table)
app.include_router(retention_windows_routes.app)
# A form report's AI summary (7.63.00), POST /settings/form-reports and GET /settings/form-reports/{job_id}
# (shared/forms_report_routes.py): beside the drafts, on their table binding, workspace resolution and hourly counter.
app.include_router(forms_report_routes.app)
# In-app micro-feedback's settings (7.66.00), GET and PUT /settings/app-feedback (shared/app_feedback_routes.py).
app.include_router(app_feedback_routes.app)
# The leadership view's time-saved baselines (7.70.00), GET and PUT /settings/adoption (shared/adoption_routes.py).
app.include_router(adoption_routes.app)
# A person's own email for agent runs that wait for them (8.00.00, G258), GET and PUT /settings/my-decision-email
# (shared/agent_decision_mail_routes.py; on the forms routers' table binding above).
app.include_router(agent_decision_mail_routes.app)
# Replay limits (8.00.00, G135; shared/aggregates_rebuild_routes.py): what a reprocess job changed, item by item, and
# the admin-started rebuild of a scope's counters for a date range, on the drafts' table binding.
app.include_router(aggregates_rebuild_routes.app)
# Every accepted settings write gets its audit row, in the request's workspace or the deployment's voc-aggregates
# (D4, G136, shared/write_audit.py); a model test is one probe call that stores nothing.
audit_writes = write_audit.middleware(tables={'/': 'AGGREGATES_TABLE'},
                                      reads=frozenset({'POST /settings/model/test'}))
app.use(middlewares=[audit_writes])


def _configured_table():
    """The aggregates table, or a ConfigurationError when the Lambda has none."""
    return configured_table(aggregates_table, 'Aggregates')


@app.get("/settings/model")
@tracer.capture_method
def get_model_settings():
    """Get the per-surface model overrides and the curated allowlist (issue #96).

    Returns the allowlist plus, for each pickable surface, its built-in
    default (``built_in_default``: the model tuned for it, the page's "Recommended"; a catalogue id, no verdict,
    for any reader) and the admin-selected override (``selected`` is null when the
    surface is on Automatic). ``model_id`` is a legacy global override kept
    for backward compatibility with the earlier single-model picker; when
    set it applies to any surface left on Automatic, as the deployment's
    default does, except one whose ``own_default`` is true (7.104.00: the
    product extract and the web search surface keep their own default).

    Each surface names the list it picks from (``allowlist``): ``claude``
    (``available_models``) or, for the web search surface, ``web_search``
    (``web_search_models``, the OpenAI GPT models; empty, and the surface
    absent, unless a deployed plugin reads with it: shared/model_config.py).
    Only allowlisted models are offered.

    The model check (shared/model_pick.py): the lists hold only the usable models (a pass, a transient
    read or a quota not listed; with no check yet, or another release's row, every model), each saying whether the
    check kept it only on a transient read (``not_confirmed``); the models it fails are listed apart
    (``unavailable_models``, ``unavailable_web_search_models``) so every id the answer names has its label; each
    surface's ``default_id`` is its Automatic as its calls resolve it (the legacy global pick, the pinned default or its
    own default, walked by the check); a pick that stopped passing says
    what it falls to (``fallback``); ``model_check`` says when the check ran,
    whether it is past its day and under way. A stale check is started by this read, whoever reads, when a worker
    twin is there to hand it to (its reader logged).
    """
    event = app.current_event.raw_event
    # In a workspace (any member reads): the workspace's own picks, over the deployment's default (shared/model_picks.py).
    context = request_workspace(event, FAILED_MODEL_READ)
    if not aggregates_table:
        raise ConfigurationError('Aggregates table not configured')
    admin = is_admin(event) if context is None else is_workspace_admin(context)
    try:
        check, verdicts, check_read = _picker_check()
        item = _load_model_item(context)
        stored = item['surfaces']
        legacy_global = item.get('model_id')
        deployment_default = _deployment_default_model() if context is None else _workspace_floor()
        surfaces = [
            {
                'key': key,
                # Its Automatic as its calls run it (the model check's walk).
                **_default_of(automatic_model_id(key, legacy_global=legacy_global,
                                                 deployment_default=deployment_default), key, verdicts),
                # The model tuned for it, apart from what Automatic runs (a pin): the page's "Recommended".
                'built_in_default': surface_default(key),
                # Ignore any stored value that has since left the surface's allowlist.
                'selected': stored.get(key) if stored.get(key) in surface_allowlist(key) else None,
                'allowlist': 'web_search' if key == WEB_SEARCH_SURFACE else 'claude',
                # Whether Automatic keeps the surface's own default under the pick for all surfaces or the
                # deployment's default (7.104.00: the product extract and the web search surface).
                'own_default': keeps_own_default(key),
                **_fallback_key(_fallback_of(stored.get(key), key, check, verdicts, admin=admin)),
            }
            for key in offered_picker_surfaces()
        ]
        offered, unavailable = _rows_by_check(ALLOWED_MODELS, check, verdicts)
        web_offered, web_unavailable = (_rows_by_check(WEB_SEARCH_MODELS, check, verdicts) if web_search_offered()
                                        else ([], []))
        result = {
            'available_models': offered,
            # The models the check fails (to label every id this answer names; why is an administrator's, below).
            'unavailable_models': unavailable,
            'web_search_models': web_offered,
            'unavailable_web_search_models': web_unavailable,
            'model_check': _check_summary(check, read=check_read),
            # A legacy global pick, or the pinned default, that stopped passing: what it falls to on the default
            # surface (each surface's own fall is its ``default_id``: its home line is its own default's).
            **_fallback_key(_fallback_of(legacy_global, DEFAULT_SURFACE, check, verdicts, admin=admin),
                            'model_id_fallback'),
            **_fallback_key(_fallback_of(deployment_default, DEFAULT_SURFACE, check, verdicts, admin=admin),
                            'deployment_default_fallback'),
            'surfaces': surfaces,
            'model_id': legacy_global if legacy_global in ALLOWED_MODEL_IDS else None,
            # The deployment's default, pinned at deploy (SETTINGS#model_default): what a surface on Automatic uses
            # when no global pick is set (shared/model_config.py).
            'deployment_default': deployment_default,
            # The persona-avatar image model: fixed, not a picker choice (shared/image_model_status.py).
            'image_model': image_model_status.image_model_info(),
        }
    except ConfigurationError:
        raise
    except Exception as e:
        logger.exception(f"Failed to get model settings: {e}")
        raise ServiceError(FAILED_MODEL_READ) from e
    else:
        return result


@app.put("/settings/model")
@tracer.capture_method
def save_model_settings():
    """Set or clear a per-surface Bedrock model override (issue #96).

    Body shapes:
      - ``{'surface': <picker surface>, 'model_id': <allowlisted id>}`` — pin
        that surface to a model.
      - ``{'surface': <picker surface>, 'model_id': null}`` — clear the
        surface (back to Automatic / its default).
      - ``{'model_id': <allowlisted id>|null}`` (no ``surface``) — set/clear
        the legacy global override that applies to every un-pinned surface.

    The model must be in the surface's own allowlist: a Claude model for every
    surface and for the legacy global, a GPT model of ``WEB_SEARCH_MODELS`` for
    the web search surface (shared/model_config.py ``surface_allowlist``).

    Admin-only: this changes inference cost/quality for the scope, so it is gated server-side (not just in the UI):
    in a workspace its admins (``require_settings_admin``, never a delegated caller; the deployment's ``admins`` group
    grants nothing there) and the workspace's own picks (shared/model_picks.py); without one the ``admins`` Cognito
    group and the deployment's picks, as before.
    """
    context = _require_model_admin(FAILED_MODEL_SAVE, fresh=True)
    if not aggregates_table:
        raise ConfigurationError('Aggregates table not configured')
    body = json_object_body(app)
    if 'model_id' not in body:
        raise ValidationError('model_id is required (an allowlisted id, or null to clear)')
    model_id = body.get('model_id')
    surface = body.get('surface')
    surfaces = offered_picker_surfaces()
    if surface is not None and surface not in surfaces:
        raise ValidationError(
            f"surface must be null or one of: {', '.join(surfaces)}"
        )
    allowed = ALLOWED_MODEL_IDS if surface is None else surface_allowlist(surface)
    if model_id is not None and model_id not in allowed:
        raise ValidationError(
            f"model_id must be null or one of: {', '.join(sorted(allowed))}"
        )
    try:
        if model_id is not None:
            _refuse_a_failing_pick(model_id)
        _save_model_pick(context, surface, model_id)
        # Refresh this Lambda's own cache; other containers pick it up within the TTL.
        clear_model_cache()
        bump_config_version(aggregates_table, optional_scope(context))
    except ValidationError:
        raise
    except Exception as e:
        logger.exception(f"Failed to save model settings: {e}")
        raise ServiceError(FAILED_MODEL_SAVE) from e
    else:
        return {'success': True, 'surface': surface, 'model_id': model_id}


@app.post("/settings/model/test")
@tracer.capture_method
def run_model_test():
    """Send ONE minimal request to exactly one allowlisted model and report the outcome.

    Admin-only (it spends a model call). No fallback and no retry: the answer is
    about the model named in the body, never a stand-in (shared/model_capacity.py).
    ``probe`` (7.65.00) is ``basic`` (default), ``json`` or ``tools``: what the
    answer must be to pass, for a Claude model. The persona-avatar image
    model is accepted too, basic only: ONE minimal image call, nothing stored
    (shared/image_model_status.py). So is a GPT model of the web search surface while
    it is offered, basic only: ONE tiny Responses request on bedrock-mantle, no tool
    (shared/web_search_model_probe.py). In a workspace, its admins (they pick its models), else the ``admins`` group.
    """
    _require_model_admin(FAILED_MODEL_TEST)
    body = json_object_body(app)
    model_id = body.get('model_id')
    probe = body.get('probe', 'basic')
    if probe not in model_capacity.PROBES:
        raise ValidationError(f"probe must be one of: {', '.join(model_capacity.PROBES)}")
    image_model_id = image_model_status.image_model_info()['id']
    web_search_ids = WEB_SEARCH_MODEL_IDS if web_search_offered() else frozenset()
    if probe != 'basic' and (model_id == image_model_id or (isinstance(model_id, str) and model_id in web_search_ids)):
        raise ValidationError('probe json and tools test a Claude model; this model takes basic only')
    if model_id == image_model_id:
        return image_model_status.probe_image_model()
    if isinstance(model_id, str) and model_id in web_search_ids:
        return web_search_model_probe.probe_web_search_model(model_id)
    if not isinstance(model_id, str) or model_id not in ALLOWED_MODEL_IDS:
        allowed = ', '.join([*sorted(ALLOWED_MODEL_IDS), *sorted(web_search_ids), image_model_id])
        raise ValidationError(f"model_id must be one of: {allowed}")
    return model_capacity.probe_model(model_id, probe)


@app.get("/settings/model/capacity")
@tracer.capture_method
def get_model_capacity():
    """Every allowlisted model with its tokens-per-minute quota and agreement access
    (shared/model_agreements.py), plus the image model's access and requests-per-minute quota
    (no model call). Admin-only (in a workspace, its admins: the quotas are the account's, read only)."""
    _require_model_admin(FAILED_MODEL_CAPACITY)
    models = model_agreements.with_access(model_capacity.capacity_overview())
    return {'models': models, 'image': image_model_status.image_capacity()}


#: The deployment's audit partition of an admin's Check again (7.618.00; lib/utils/audit-row-guard.ts names it the
#: settings role's).
MODEL_CHECK_AUDIT_PK: Final = 'AUDIT#model_check'
MODEL_CHECK_AUDIT_KIND: Final = 'model_check.start'
#: Each outcome of a Check again: its status code and what the caller is told.
_MODEL_CHECK_ANSWERS: Final = {
    model_check.STARTED: (202, None),
    model_check.UNDER_WAY: (409, 'A model check is under way: look again in a minute.'),
    model_check.NOT_STARTED: (503, 'The model check could not be started: try again in a minute.'),
}


def _model_check_invoke(payload: dict[str, Any]) -> object:
    """Hand the check to the settings worker twin (shared/model_check.py ``CHECK_ACTION``)."""
    return invoke_lambda_async(os.environ.get('ASSIST_WORKER_FUNCTION', ''), payload)


@app.get("/settings/model/check")
@tracer.capture_method
def get_model_check():
    """Which models this deployment can call (shared/model_check.py): the stored check, each model with its verdict in
    words, and whether one is under way. A stale check starts a new one (none yet, another release's, one of other
    models than those offered now, 24 h old, or an hour old holding a transient read: ``model_check._stale_by``), the
    reader's kind logged as its starter; the answer is the stored one meanwhile. Admin-only: the deployment's ``admins``,
    in a workspace too (the check is the AWS account's, no workspace's)."""
    require_admin(app.current_event.raw_event)
    now, order = model_check.epoch_now(), [model_id for model_id, _ in model_check.offered_now()]
    check, started = _start_if_stale(now, order, model_check.BY_ADMIN)
    answer = model_check.view(check, now=now, order=order)
    answer['under_way'] = answer['under_way'] or started in (model_check.STARTED, model_check.UNDER_WAY)
    return answer


@app.post("/settings/model/check")
@tracer.capture_method
def start_model_check():
    """An admin's Check again: start the model check now (202), or say one is under way (409) or could not start (503).
    Each ask is recorded in ``AUDIT#model_check`` (who, when, the release, the outcome), a start's before the check is
    handed over (shared/model_check.py ``start``: a record that fails starts nothing). Admin-only: the deployment's
    ``admins``, in a workspace too (the check is the AWS account's, no workspace's)."""
    event = app.current_event.raw_event
    require_admin(event)
    table = _configured_table()
    actor = actor_from_event(event, admin=True)
    release = model_pick.release_now()

    def record(outcome: str) -> None:
        at = now_iso()
        put_new_audit_row(table, {'pk': MODEL_CHECK_AUDIT_PK, 'sk': audit_sort_key(at), 'kind': MODEL_CHECK_AUDIT_KIND,
                                  'outcome': outcome, 'actor': actor, 'release': release, 'at': at})

    try:
        outcome = model_check.start(table, now=model_check.epoch_now(), by=model_check.BY_ADMIN,
                                    trigger=model_check.ADMIN, invoke=_model_check_invoke, record=record)
    except (ClientError, BotoCoreError) as error:  # (the ask's audit row or its claim unwritable: nothing started)
        logger.warning('Check again not started: its start failed (the audit row or the claim)',
                       extra={'error_code': error_code(error), 'by': model_check.BY_ADMIN, 'release': release})
        outcome = model_check.NOT_STARTED
    status, reason = _MODEL_CHECK_ANSWERS[outcome]
    return Response(status_code=status, content_type=content_types.APPLICATION_JSON,
                    body=json.dumps({'status': outcome, **({'reason': reason} if reason else {})}))


#: Why a pick is refused or falls when the check's row could not be read: the verdicts this container last read.
UNREAD_WHY: Final = ('The model check could not be read just now; the last reading this server made fails this model. '
                     'Look again in a minute.')


def _start_if_stale(now: int, order: list[str], by: str) -> tuple[model_check.Check | None, str | None]:
    """The stored check, a new one started when it is stale (shared/model_check.py ``start_if_stale``), the reader's
    kind (``by``: an admin's read or a picker's, never their id, 8.00.00) logged as its starter; and the start's
    outcome. Both reads of the check, an admin's and a picker's, start it here."""
    return model_check.start_if_stale(_configured_table(), now=now, release=model_pick.release_now(), by=by,
                                      invoke=_model_check_invoke, offered_ids=frozenset(order))


def _picker_check() -> tuple[model_check.Check | None, dict[str, bool] | None, bool]:
    """The model check a picker reads, started by this read when stale (any signed-in reader, logged as ``member``;
    ``under_way`` then true), its verdicts (``{model id: usable}``, shared/model_pick.py; None: no check yet or
    enforcement off, every model usable) and whether the row was read. Each read is kept as the call path keeps its own
    (shared/model_config.py ``kept_verdicts``): a row that cannot be read answers what this container last read of it,
    never "no check yet" for a row it has read."""
    now = model_check.epoch_now()
    started = None
    try:
        if os.environ.get('ASSIST_WORKER_FUNCTION'):
            check, started = _start_if_stale(now, [model_id for model_id, _ in model_check.offered_now()],
                                             model_check.BY_MEMBER)
        else:  # (no worker twin to hand a check to: a local run reads what is stored)
            check = model_check.stored(_configured_table(), now=now)
    except (ClientError, BotoCoreError) as error:  # (kept_verdicts logs it, with its code)
        if not check_enforced():  # (nothing reads the verdicts: no kept answer, no log)
            return None, None, False
        return None, kept_verdicts(None, read=False, error=error_code(error)), False
    verdicts = kept_verdicts(_this_release_verdicts(check), read=True)
    if started in (model_check.STARTED, model_check.UNDER_WAY):  # (the first check too: no row, its claim just put)
        check = replace(check, under_way=True) if check is not None else model_check.Check(
            checked_at=None, release=None, models={}, under_way=True)
    if verdicts is None:
        logger.info('Model pickers: no check of this release yet, every model offered')
        return check, None, True
    return check, verdicts if check_enforced() else None, True


def _fallback_of(picked: object, surface: str, check: model_check.Check | None, verdicts: dict[str, bool] | None,
                 *, admin: bool) -> dict[str, object] | None:
    """What a saved pick that stopped passing falls to: ``{from, to}`` (``to`` the first model of the very walk its
    calls run, None when none is usable and they are refused), and ``why``, the check's words, for an administrator
    only (the account's state in words). None for a pick that passes, or none."""
    if not isinstance(picked, str) or picked not in surface_allowlist(surface) or model_pick.usable(verdicts, picked):
        return None
    try:
        to: str | None = fallback_chain(picked, surface, verdicts=verdicts)[0]
    except model_pick.NoModelAvailable:
        to = None
    fallback: dict[str, object] = {'from': picked, 'to': to}
    entry = check.models.get(picked) if check is not None else None
    if admin:  # (the row unread: the kept verdicts failed it, said so)
        fallback['why'] = (model_check.WHYS.get(entry.status, model_check.WHYS[model_check.MALFORMED])
                           if entry is not None else UNREAD_WHY)  # (a status the check never writes: no readable verdict)
    return fallback


def _rows_by_check(models: list[dict], check: model_check.Check | None,
                   verdicts: dict[str, bool] | None) -> tuple[list[dict], list[dict]]:
    """``models`` split by the check: the usable ones, each with ``not_confirmed`` (true when the check kept it only on
    a transient read: access or quota not read, a throttle; false with no check yet or enforcement off, ``verdicts``
    None), and the ones it fails (to label every id the answer names; their why is an administrator's)."""
    offered: list[dict] = []
    unavailable: list[dict] = []
    for model in models:
        if not model_pick.usable(verdicts, model['id']):
            unavailable.append(dict(model))
            continue
        entry = check.models.get(model['id']) if check is not None and verdicts is not None else None
        offered.append({**model, 'not_confirmed': entry is not None and entry.status in model_pick.TRANSIENT})
    return offered, unavailable


def _fallback_key(fallback: dict[str, object] | None, key: str = 'fallback') -> dict[str, object]:
    """``{key: fallback}`` when there is one, else nothing (the answer's shape unchanged for a pick that passes)."""
    return {key: fallback} if fallback is not None else {}


def _default_of(automatic: str, surface: str, verdicts: dict[str, bool] | None) -> dict[str, object]:
    """A surface's Automatic as its calls run it: ``default_id`` the first model of the walk of ``automatic`` (what it
    resolves to on Automatic, shared/model_config.py ``automatic_model_id``: then its default's line, newest first, then
    the capacity fallback's), always a model id; ``default_usable`` false when nothing of that walk is usable (its calls
    are refused) and ``default_id`` is then ``automatic``."""
    try:
        return {'default_id': fallback_chain(automatic, surface, verdicts=verdicts)[0], 'default_usable': True}
    except model_pick.NoModelAvailable:
        return {'default_id': automatic, 'default_usable': False}


def _this_release_verdicts(check: model_check.Check | None) -> dict[str, bool] | None:
    """The stored check's verdicts, or None (no check yet) for no row or another release's: the pickers read the row
    as the call path does (shared/model_pick.py ``of_this_release``, ruling S16-3)."""
    if check is None or check.release != model_pick.release_now():
        return None
    return check.verdicts


def _refuse_a_failing_pick(model_id: str) -> None:
    """Refuse a pick the stored model check fails lastingly, in its words; with no check yet, a model it does
    not hold, a transient read, enforcement off, or the check's row unread (logged), the
    pick stands."""
    if not check_enforced():
        return
    try:
        check = model_check.stored(_configured_table(), now=model_check.epoch_now())
    except (ClientError, BotoCoreError) as error:
        # (the verdicts this container last read decide, as on the call path; none read yet: the pick stands)
        kept = kept_verdicts(None, read=False, error=error_code(error))
        if not model_pick.usable(kept, model_id):
            raise ValidationError(_refused(model_id, UNREAD_WHY)) from None
        return
    verdicts = kept_verdicts(_this_release_verdicts(check), read=True)  # (kept, as the GET and the calls keep theirs)
    if check is None or model_pick.usable(verdicts, model_id):
        return
    status = check.models[model_id].status  # (held: ``usable`` answers yes for a model the row does not hold)
    raise ValidationError(_refused(model_id, model_check.WHYS.get(status, model_check.WHYS[model_check.MALFORMED])))


def _refused(model_id: str, why: str) -> str:
    """A refused pick's words: the model, the check's words for it, and what to do."""
    return (f"{model_id} does not pass the model check: {why} "
            'Pick a model that passes, or check again in Administration -> AI models.')


def _check_summary(check: model_check.Check | None, *, read: bool) -> dict[str, object]:
    """The model check as the page reads it: whether its row was read (``read``), whether calls and lists follow it
    (``enforced``: ``-c modelCheckEnforce=false`` turns it off), when it ran, whether it is past its day (its passes kept,
    flagged as old) and under way. ``checked_at`` None with ``read`` true: no check yet (or only its claim).
    ``this_release``: whether the stored row is this release's (False: another release's, which the lists and the calls
    read as no check yet until this release's check lands, ruling S16-3; None: none stored yet)."""
    now = model_check.epoch_now()
    return {'read': read, 'enforced': check_enforced(),
            'this_release': (check.release == model_pick.release_now()
                             if check is not None and check.checked_at is not None else None),
            'checked_at': check.checked_at if check is not None else None,
            # (a check that never ran is not past its day: None, as with no row)
            'expired': model_check.is_expired(check, now=now) if check is not None and check.checked_at is not None
            else None,
            'under_way': check.under_way if check is not None else False}


def _deployment_default_model() -> str | None:
    """The deployment's default model id (custom_resources/model_pin.py), or None when unset or not allowlisted."""
    try:
        item = _configured_table().get_item(Key=MODEL_DEFAULT_KEY).get('Item') or {}
    except (ClientError, BotoCoreError):
        # The picks still answer; the page labels Automatic without the default until the next read.
        logger.exception("Failed to read the deployment's default model")
        return None
    model_id = item.get('model_id')
    return model_id if isinstance(model_id, str) and model_id in ALLOWED_MODEL_IDS else None


FAILED_MODEL_READ: Final = 'Failed to retrieve model settings'
FAILED_MODEL_SAVE: Final = 'Failed to save model settings'
FAILED_MODEL_TEST: Final = 'Failed to test the model'
FAILED_MODEL_CAPACITY: Final = 'Failed to read model capacity'


def _require_model_admin(public_error: str, *, fresh: bool = False) -> WorkspaceContext | None:
    """The workspace the request names (None: the deployment's), once its caller may manage the scope's AI models:
    the workspace's admins acting as themselves, or, naming none, the ``admins`` group (``require_settings_admin``)."""
    event = app.current_event.raw_event
    context = request_workspace(event, public_error, fresh=fresh)
    require_settings_admin(event, context)
    return context


def _workspace_floor() -> str | None:
    """What a workspace's surface on Automatic runs below its own picks (shared/model_picks.py ``deployment_floor``):
    the deployment's pick for all surfaces, else the pin made at deploy."""
    try:
        deployment = _configured_table().get_item(Key=picks_key(None)).get('Item')
    except (ClientError, BotoCoreError):
        logger.exception("Failed to read the deployment's model picks")
        deployment = None
    return deployment_floor(deployment, _deployment_default_model())


def _load_model_item(context: WorkspaceContext | None) -> dict:
    """Read the scope's model-settings item (the workspace's, or the deployment's for None) as a dict with a
    guaranteed surfaces map.

    Config writes are a rare admin action, so read-modify-write is simpler and
    safer than nested-map update expressions (which ValidationException when
    the parent map doesn't exist yet).
    """
    response = _configured_table().get_item(Key=picks_key(None if context is None else context.ws))
    item = response.get('Item') or {}
    if not isinstance(item.get('surfaces'), dict):
        item['surfaces'] = {}
    return item


def _put_model_item(context: WorkspaceContext | None, item: dict) -> None:
    item.update(picks_key(None if context is None else context.ws))
    item['updated_at'] = now_iso()
    # Keep the item tidy: drop an empty surfaces map and a null legacy global.
    if not item.get('surfaces'):
        item.pop('surfaces', None)
    if item.get('model_id') is None:
        item.pop('model_id', None)
    _configured_table().put_item(Item=item)


def _save_model_pick(context: WorkspaceContext | None, surface: str | None, model_id: str | None) -> None:
    """Pin ``surface`` (None: the pick for all surfaces) of the scope to ``model_id``, or clear it (None)."""
    item = _load_model_item(context)
    picks = item if surface is None else item['surfaces']
    key = 'model_id' if surface is None else surface
    if model_id is None:
        picks.pop(key, None)
    else:
        picks[key] = model_id
    _put_model_item(context, item)


def _resolution_expiry_cutoff() -> str | None:
    """ISO-8601 cutoff below which resolutions are expired, or None when
    expiry is disabled. Stored timestamps are UTC isoformat, so plain
    lexicographic comparison is correct."""
    if RESOLVED_PROBLEMS_TTL_DAYS <= 0:
        return None
    return (datetime.now(UTC) - timedelta(days=RESOLVED_PROBLEMS_TTL_DAYS)).isoformat()


def _is_expired_entry(entry: Any, cutoff: str) -> bool:
    """An entry is expired when its resolved_at predates the cutoff.
    Malformed entries (missing/non-string resolved_at) count as expired:
    they can't be compared, can't be displayed meaningfully, and would
    otherwise hold a cap slot forever."""
    if not isinstance(entry, dict):
        return True
    resolved_at = entry.get('resolved_at')
    if not isinstance(resolved_at, str) or not resolved_at:
        return True
    return resolved_at < cutoff


def _without_expired(resolved: Any) -> dict:
    # Same malformed-storage guard as _prune_expired_entries (symmetry):
    # a non-dict value degrades to "nothing resolved", not a 500.
    if not isinstance(resolved, dict):
        return {}
    cutoff = _resolution_expiry_cutoff()
    if cutoff is None:
        return resolved
    return {key: entry for key, entry in resolved.items() if not _is_expired_entry(entry, cutoff)}


@app.get("/settings/resolved-problems")
@tracer.capture_method
def get_resolved_problems():
    """Get the map of problems marked as resolved on the Problem Analysis page.

    Shape: {'resolved': {problem_key: {'resolved_at': iso8601}}}. Shared
    by the workspace's members by design (issue #66) — resolving a problem
    clears it from their working view; another workspace has its own (a
    request that names no workspace: the deployment's, as before). Entries older than
    RESOLVED_PROBLEMS_TTL_DAYS are filtered out (issue #159): the problem
    resurfaces for re-review, and the stored entry is reclaimed the next
    time the entry cap is under pressure.
    """
    context = request_workspace(app.current_event.raw_event, FAILED_RESOLVED_READ)
    if not aggregates_table:
        raise ConfigurationError('Aggregates table not configured')
    try:
        response = aggregates_table.get_item(Key=_resolved_key(context))
        resolved = _without_expired(response.get('Item', {}).get('resolved', {}))
    except Exception as e:
        logger.exception("Failed to get resolved problems")
        raise ServiceError(FAILED_RESOLVED_READ) from e
    return {'resolved': _resolved_in_scope(resolved, context=context)}


def _resolved_key(context: WorkspaceContext | None) -> dict[str, str]:
    """The workspace's resolved-problems row; the deployment's when the request names no workspace."""
    if context is None:
        return dict(DEPLOYMENT_RESOLVED_PROBLEMS_KEY)
    return settings_key(context.ws, RESOLVED_PROBLEMS_KIND)


def _resolved_in_scope(resolved: dict, *, context: WorkspaceContext | None) -> dict:
    """Only the problems whose category the caller may see: a key is ``category:subcategory:problem``,
    so a hidden category's key would name it (owner rule 2026-10-21). Judged against the categories of the
    request's workspace (``context``; the deployment's without one), whose problems these are, where only its admin
    role (never the deployment's ``admins`` group) sees every category (shared/category_gate.py ``scope_in``)."""
    caller = caller_from_event(app.current_event.raw_event)
    scope = scope_in(caller, aggregates_table, context)
    if scope.categories_all:
        return resolved
    return {key: entry for key, entry in resolved.items()
            if category_access.admits(scope, str(key).split(':', 1)[0])}


@app.put("/settings/resolved-problems")
@tracer.capture_method
def set_problem_resolution():
    """Mark a single problem group resolved or unresolved.

    Body: {'key': str, 'resolved': bool}. The entry cap is enforced
    atomically via a ConditionExpression on the same write (no
    read-then-write race), and the steady state is exactly one write per
    request: the parent map is only materialized on the first-ever resolve.
    """
    if not aggregates_table:
        raise ConfigurationError('Aggregates table not configured')
    body = json_object_body(app)

    key = body.get('key')
    if not isinstance(key, str) or not key.strip():
        raise ValidationError('key must be a non-empty string')
    if len(key) > MAX_PROBLEM_KEY_LEN:
        raise ValidationError(f'key must be at most {MAX_PROBLEM_KEY_LEN} characters')
    try:
        # JSON happily carries unpaired surrogates ("\ud800"); encoding them
        # raises, which would 500 here and in the DynamoDB client. Reject
        # them as the client error they are.
        key_bytes = len(key.encode('utf-8'))
    except UnicodeEncodeError as encode_error:
        raise ValidationError(
            'key must be valid Unicode (no unpaired surrogates)'
        ) from encode_error
    if key_bytes > MAX_PROBLEM_KEY_BYTES:
        raise ValidationError(f'key must be at most {MAX_PROBLEM_KEY_BYTES} bytes (UTF-8)')
    resolved = body.get('resolved')
    if not isinstance(resolved, bool):
        raise ValidationError('resolved must be a boolean')
    # A write: the caller's role from the table, not the warm cache (a member removed a moment ago cannot write).
    context = request_workspace(app.current_event.raw_event, FAILED_RESOLVED_WRITE, fresh=True)
    if context is not None:
        # A viewer reads the workspace; marking a problem resolved is an editor's or an admin's (without a workspace,
        # every signed-in user, as before).
        require_workspace_writer(context)
    row = _resolved_key(context)

    try:
        if resolved:
            _resolve_problem_key(row, key)
        else:
            _unresolve_problem_key(row, key)
    except ValidationError:
        raise
    except Exception as e:
        logger.exception("Failed to update problem resolution")
        raise ServiceError(FAILED_RESOLVED_WRITE) from e
    else:
        return {'success': True, 'key': key, 'resolved': resolved}


def _error_code(error: ClientError) -> str | None:
    """The service error code of a boto failure (None when the response carries none)."""
    return error.response.get('Error', {}).get('Code')


def _set_resolved_entry(row: dict[str, str], key: str) -> None:
    """Single conditional write: overwrite is always allowed; NEW entries
    only while the map is under the cap. Atomic — two concurrent resolves
    at the cap can't both slip through (review feedback on #153)."""
    _configured_table().update_item(
        Key=row,
        UpdateExpression='SET #r.#k = :entry',
        ConditionExpression='attribute_exists(#r.#k) OR size(#r) < :max',
        ExpressionAttributeNames={'#r': 'resolved', '#k': key},
        ExpressionAttributeValues={
            ':entry': {'resolved_at': now_iso()},
            ':max': MAX_RESOLVED_ENTRIES,
        },
    )


def _ensure_resolved_map(row: dict[str, str]) -> None:
    _configured_table().update_item(
        Key=row,
        UpdateExpression='SET #r = if_not_exists(#r, :empty)',
        ExpressionAttributeNames={'#r': 'resolved'},
        ExpressionAttributeValues={':empty': {}},
    )


@tracer.capture_method
def _prune_expired_entries(row: dict[str, str]) -> int:
    """Remove expired entries from storage; returns how many were removed.

    Called only under cap pressure (a resolve hit the entry cap), keeping
    the steady state at one write per request. Removals are chunked so the
    UpdateExpression stays small; each chunk is one atomic REMOVE.

    Known race, accepted: the stale list is a get_item snapshot, and GET
    already filters expired entries — so a user could re-resolve one of
    these keys (fresh resolved_at) between the snapshot and the REMOVE,
    losing the fresh entry. The window is milliseconds wide, requires the
    same key, and self-heals (resolving again just works); a per-key
    conditional REMOVE would trade that for N extra conditional writes.
    """
    cutoff = _resolution_expiry_cutoff()
    if cutoff is None:
        return 0
    response = _configured_table().get_item(
        Key=row
    )
    resolved = response.get('Item', {}).get('resolved', {})
    if not isinstance(resolved, dict):
        # Malformed storage — nothing safely prunable.
        return 0
    stale = [key for key, entry in resolved.items() if _is_expired_entry(entry, cutoff)]
    for start in range(0, len(stale), _PRUNE_CHUNK_SIZE):
        chunk = stale[start:start + _PRUNE_CHUNK_SIZE]
        names = {f'#k{i}': key for i, key in enumerate(chunk)}
        _configured_table().update_item(
            Key=row,
            UpdateExpression='REMOVE ' + ', '.join(f'#r.{alias}' for alias in names),
            ExpressionAttributeNames={'#r': 'resolved', **names},
        )
    if stale:
        logger.info(
            "Pruned expired resolved-problem entries under cap pressure",
            extra={"count": len(stale)},
        )
    return len(stale)


def _attempt_resolve(row: dict[str, str], key: str, tolerated_codes: tuple[str, ...]) -> ClientError | None:
    """One conditional resolve write: None on success, the error when its code
    is one of ``tolerated_codes``; any other failure propagates."""
    try:
        _set_resolved_entry(row, key)
    except ClientError as e:
        if _error_code(e) not in tolerated_codes:
            raise
        return e
    return None


def _resolve_problem_key(row: dict[str, str], key: str) -> None:
    """Conditionally set the entry, materializing the parent map on first use.

    DynamoDB reports a missing parent map either as a document-path
    ValidationException or as a failed condition (functions on missing
    attributes evaluate false), depending on evaluation order — so both
    first-attempt failures fall through to ensure-parent + one retry, and
    only a retry failure means the cap was genuinely reached. At that point
    expired entries are pruned (issue #159) and the write retried once more;
    the cap error only surfaces when the map is full of LIVE entries.
    """
    if _attempt_resolve(row, key, ('ConditionalCheckFailedException', 'ValidationException')) is None:
        return
    _ensure_resolved_map(row)
    cap_error = _attempt_resolve(row, key, ('ConditionalCheckFailedException',))
    if cap_error is None:
        return
    # Cap reached: reclaim slots held by expired (often orphaned) entries.
    if _prune_expired_entries(row) > 0:
        cap_error = _attempt_resolve(row, key, ('ConditionalCheckFailedException',))
        if cap_error is None:
            return
    raise ValidationError(
        f'Resolved-problem limit reached ({MAX_RESOLVED_ENTRIES}). '
        'Unresolve entries you no longer need first.'
    ) from cap_error


def _unresolve_problem_key(row: dict[str, str], key: str) -> None:
    """REMOVE the entry; a missing parent map just means nothing to remove.

    The no-op is detected by a ConditionExpression on the parent map —
    ConditionalCheckFailedException is a stable error CODE, unlike the
    document-path ValidationException message text, which is not
    contractual across SDK/service versions.
    """
    try:
        _configured_table().update_item(
            Key=row,
            UpdateExpression='REMOVE #r.#k',
            ConditionExpression='attribute_exists(#r)',
            ExpressionAttributeNames={'#r': 'resolved', '#k': key},
        )
    except ClientError as e:
        if _error_code(e) != 'ConditionalCheckFailedException':
            raise


@app.get("/settings/brand")
@tracer.capture_method
def get_brand_settings():
    """The brand of the workspace the request names (any member), or the deployment's when it names none."""
    context = request_workspace(app.current_event.raw_event, FAILED_BRAND_READ)
    if not aggregates_table:
        raise ConfigurationError('Aggregates table not configured')
    try:
        response = aggregates_table.get_item(Key=_brand_key(context))
        item = response.get('Item')
        if not item:
            return {**{name: _brand_value({}, name) for name in BRAND_FIELDS}, FORM_THEME_FIELD: None}
        result = {**{name: _brand_value(item, name) for name in BRAND_FIELDS}, FORM_THEME_FIELD: _stored_form_theme(item)}
    except ConfigurationError:
        raise
    except Exception as e:
        logger.exception(f"Failed to get brand settings: {e}")
        raise ServiceError(FAILED_BRAND_READ) from e
    else:
        return result


@app.put("/settings/brand")
@tracer.capture_method
def save_brand_settings():
    """Save the brand (an admin's).

    The brand name, handles, hashtags and tracked URLs are the configuration
    every AI surface of the workspace reads, so only its admins may change
    them (#242; with no workspace, the deployment's admins, as before). The
    gate runs before the body is parsed or anything is written. GET
    /settings/brand stays open to every member.

    The row also holds the workspace's feedback-form brand (``form_theme``, the
    forms builder's "Your brand"): a body naming only ``form_theme`` sets just
    that (null removes it); a full brand save writes the brand's own fields and
    keeps the stored ``form_theme`` unless it names one. Both are one UpdateItem,
    so neither save can undo the other.
    """
    event = app.current_event.raw_event
    # A write: the caller's role from the table, not the warm cache.
    context = request_workspace(event, FAILED_BRAND_SAVE, fresh=True)
    require_settings_admin(event, context)
    if not aggregates_table:
        raise ConfigurationError('Aggregates table not configured')
    body = json_object_body(app)
    theme = _form_theme_of(body)
    theme_only = set(body) == {FORM_THEME_FIELD}
    sets: dict[str, Any] = {} if theme_only else {name: _brand_value(body, name) for name in BRAND_FIELDS}
    settings = dict(sets)
    if FORM_THEME_FIELD in body:
        settings[FORM_THEME_FIELD] = theme
    try:
        _update_brand_row(aggregates_table, context, {**sets, 'updated_at': now_iso()}, body, theme)
        if not theme_only:
            bump_config_version(aggregates_table, optional_scope(context))
    except Exception as e:
        logger.exception(f"Failed to save brand settings: {e}")
        raise ServiceError(FAILED_BRAND_SAVE) from e
    else:
        return {'success': True, 'message': 'Brand settings saved', 'settings': settings}


def _brand_value(source: Mapping[str, Any], name: str) -> Any:
    """One of the brand's own fields from a row or a body: its value, else its empty one ('' for the name, [] for the
    handles, hashtags and tracked URLs)."""
    return source.get(name, '' if name == 'brand_name' else [])


def _form_theme_of(body: dict[str, Any]) -> dict[str, Any] | None:
    """A brand body's ``form_theme``: checked as a form's theme is (shared/form_theme.py) and stored whole (every
    field, its defaults filled), or None (absent, or null to remove it)."""
    theme = body.get(FORM_THEME_FIELD)
    if theme is None:
        return None
    form_theme.check_theme(theme, FORM_THEME_FIELD)
    return form_theme.with_defaults(theme)


def _stored_form_theme(item: dict[str, Any]) -> dict[str, Any] | None:
    """The brand row's form theme as the builder reads it (every field), or None when none was saved."""
    stored = item.get(FORM_THEME_FIELD)
    return form_theme.with_defaults(stored) if isinstance(stored, dict) else None


def _update_brand_row(table: Any, context: WorkspaceContext | None, sets: dict[str, Any], body: dict[str, Any],
                      theme: dict[str, Any] | None) -> None:
    """One UpdateItem of the brand row in ``table`` (the aggregates table, checked by the caller): ``sets``, and
    ``form_theme`` set (or removed, for a null) when the body names it; every other attribute stays."""
    names = {f'#f{i}': name for i, name in enumerate(sets)}
    values: dict[str, Any] = {f':f{i}': value for i, value in enumerate(sets.values())}
    expression = 'SET ' + ', '.join(f'#f{i} = :f{i}' for i in range(len(sets)))
    if FORM_THEME_FIELD in body:
        names['#theme'] = FORM_THEME_FIELD
        if theme is None:
            expression += ' REMOVE #theme'
        else:
            values[':theme'] = theme
            expression += ', #theme = :theme'
    table.update_item(Key=_brand_key(context), UpdateExpression=expression, ExpressionAttributeNames=names,
                      ExpressionAttributeValues=values)


def _brand_key(context: WorkspaceContext | None) -> dict[str, str]:
    """The workspace's brand row; the deployment's when the request names no workspace."""
    if context is None:
        return dict(BRAND_KEY)
    return settings_key(context.ws, BRAND_KIND)


def _sees_full_config(event: dict, context: WorkspaceContext | None) -> bool:
    """Whether the caller gets a configuration in full (category owners' subs and emails, every profile field): its
    editors. Without a workspace the deployment's ``admins`` (not delegated), as before; inside one the workspace's
    admins (``require_settings_admin``'s rule; the deployment's group grants nothing there), not delegated."""
    caller = caller_from_event(event)
    if context is None:
        return caller.is_admin and not caller.delegated
    return is_workspace_admin(context) and not caller.delegated


@app.get("/settings/categories")
@tracer.capture_method
def get_categories_config():
    """Get the categories configuration: the workspace's own with ``X-Workspace-Id`` (any member; a workspace that
    saved none has none), the deployment's without it.

    Its editors get the stored config verbatim (they edit it: the deployment's
    admins, or the workspace's). Everyone else gets only the categories in their
    category-access scope, with each owner reduced to ``{username}`` — owner subs
    and emails are admin-only data.
    """
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_CATEGORIES_READ)
    if not aggregates_table:
        return {'categories': [], 'error': 'Aggregates table not configured'}
    scope = optional_scope(context)
    caller = caller_from_event(event)
    try:
        item = get_config_item(aggregates_table, CATEGORIES_KIND, CATEGORIES_SETTINGS_KEY, scope, consistent=False)
    except Exception as e:
        logger.exception(f"Failed to get categories config: {e}")
        return {'categories': [], 'error': FAILED_CATEGORIES_READ}
    if not item:
        return {'categories': [], 'updated_at': None}
    categories = item.get('categories', [])
    if not _sees_full_config(event, context):
        access = scope_in(caller, aggregates_table, context)
        categories = _redacted_categories(categories, access)
    return {'categories': categories, 'updated_at': item.get('updated_at')}


def _public_owners(owners: object) -> list[dict]:
    """Owners as ``[{username}]`` (no sub/email); malformed entries dropped."""
    if not isinstance(owners, list):
        return []
    return [{'username': o.get('username') if isinstance(o.get('username'), str) else ''}
            for o in owners if isinstance(o, dict)]


def _redacted_categories(categories: object, scope: CategoryScope) -> list[dict]:
    """The categories ``scope`` may see, with owner identities reduced to usernames."""
    if not isinstance(categories, list):
        return []
    visible = []
    for category in categories:
        if not isinstance(category, dict) or not category_access.admits(scope, category.get('name')):
            continue
        entry = dict(category)
        if 'owners' in entry:
            entry['owners'] = _public_owners(entry['owners'])
        visible.append(entry)
    return visible


@app.put("/settings/categories")
@tracer.capture_method
def save_categories_config():
    """Save the categories configuration (an admin's): the workspace's own with ``X-Workspace-Id`` (its admins,
    ``require_settings_admin``), the deployment's without it (the deployment's ``admins``, as before).

    Categories decide how every review is classified, map to the product they
    belong to and its product owners, and drive per-user category access
    (owners see their categories), so only admins may change them. The body is
    validated and normalised by `shared.category_config.validate_categories`.
    """
    event = app.current_event.raw_event
    # A write: the caller's role from the table, not the warm cache.
    context = request_workspace(event, FAILED_CATEGORIES_SAVE, fresh=True)
    require_settings_admin(event, context)
    if not aggregates_table:
        raise ConfigurationError('Aggregates table not configured')
    body = json_body_value(app)
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object')
    try:
        categories = validate_categories(body.get('categories', []))
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    try:
        _put_config_row(CATEGORIES_KIND, CATEGORIES_SETTINGS_KEY, optional_scope(context), 'categories', categories,
                        event)
    except Exception as e:
        logger.exception(f"Failed to save categories config: {e}")
        raise ServiceError(FAILED_CATEGORIES_SAVE) from e
    else:
        return {'success': True, 'message': f'Saved {len(categories)} categories'}


@app.post("/settings/categories/generate")
@tracer.capture_method
def generate_categories():
    """Start generating category suggestions from a company description (admin only) → 202.

    Each call spends Bedrock, and the suggestions only feed the admin-only
    categories editor, so only admins may run it
    (#242). The gate and the required-field check answer synchronously, before
    any job exists; the model call runs in the settings worker
    (``generate_categories_work``) and the caller polls
    ``GET /settings/jobs/{job_id}`` for the old body.

    In a workspace (8.00.00): its admins (``require_settings_admin``; the deployment's ``admins`` group grants nothing
    there), the job the workspace's (``WS#{ws}#ASSIST#{sub}``, its model call counted to it); without the header the
    deployment's ``admins`` and the deployment's job, as before.
    """
    event = app.current_event.raw_event
    context = request_workspace(event, CATEGORIES_FAILURE, fresh=True)
    require_settings_admin(event, context)
    body = json_object_body(app)
    company_description = body.get('company_description', '')
    if not company_description:
        raise ValidationError('Company description is required')
    subject = get_caller_subject(event)
    return assist_jobs.accepted(assist_jobs.start_owned(
        subject, CATEGORIES_JOB, {'company_description': company_description}, workspace=context))


@app.get("/settings/jobs/<job_id>")
@tracer.capture_method
def get_settings_assist_job(job_id: str):
    """Poll one of the caller's own settings assists in the request's scope (404 for anyone else's, and for one of
    another scope: a workspace's job is polled inside it, the deployment's without the header)."""
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_SETTINGS_JOB_READ)
    return assist_jobs.get(assist_jobs.owner_pk(get_caller_subject(event), workspace=context), job_id,
                           workspace=context)


# ============================================
# Assist work, run by the settings worker twin (voc-settings-assist; shared/assist_jobs.py).
# Each work function gets the job's `config` (never the request) and returns
# exactly the body its route used to answer synchronously.
# ============================================

CATEGORIES_JOB: Final = 'assist_categories'
CATEGORIES_FAILURE: Final = 'Failed to generate categories'
FAILED_SETTINGS_JOB_READ: Final = 'Failed to read the job'


def _categories_prompt(company_description: object) -> str:
    return f"""Based on the following company/product description, generate a comprehensive list of feedback categories and subcategories.

Company Description:
{company_description}

Generate 6-10 main categories, each with 3-5 relevant subcategories.

Return ONLY valid JSON in this exact format (no markdown, no explanation):
{{
  "categories": [
    {{
      "id": "category_id_snake_case",
      "name": "category_id_snake_case",
      "description": "Human Readable Category Name",
      "subcategories": [
        {{"id": "subcategory_id_snake_case", "name": "subcategory_id_snake_case", "description": "Human Readable Subcategory Name"}}
      ]
    }}
  ]
}}"""


def _categories_from_response(response_text: str) -> object:
    """The ``categories`` of the first JSON object in the model reply (ServiceError when there is none)."""
    json_match = re.search(r"\{[\s\S]*\}", response_text)
    if not json_match:
        raise ServiceError("Could not parse categories from response")
    return json.loads(json_match.group()).get("categories", [])


def generate_categories_work(config: dict) -> dict:
    """Ask the model for categories for ``config['company_description']``; the route's old 200 body."""
    company_description = config.get('company_description')
    if not company_description:
        raise ValidationError('Company description is required')
    try:
        from shared.converse import converse
        # 4096: strict-JSON output must fit ONE call (see the strict-JSON
        # doctrine in shared/converse.py).
        response_text = converse(prompt=_categories_prompt(company_description), max_tokens=4096,
                                 temperature=0.3, surface='utility', step_name='generate_categories')
        categories = _categories_from_response(response_text)
    except (ValidationError, ServiceError):
        raise
    except Exception as e:
        logger.exception(f"Failed to generate categories: {e}")
        raise ServiceError(CATEGORIES_FAILURE) from e
    return {"success": True, "categories": categories}


ASSIST_WORK: Final = {  # job_type → the work the settings worker (ASSIST_WORKER_FUNCTION) runs
    # (it reads only its job's description, so it runs for a workspace's job too, counted to that workspace)
    CATEGORIES_JOB: assist_jobs.Work(generate_categories_work, CATEGORIES_FAILURE, per_workspace=True),
    # A feedback form's AI draft (7.55.00): started by POST /settings/form-drafts (shared/forms_v2_draft_routes.py, on
    # this Lambda), run here, on the twin that already holds the Bedrock grant; it reads only its request, so it runs
    # in a workspace too.
    forms_v2_draft.DRAFT_JOB: assist_jobs.Work(forms_v2_draft.run_job, forms_v2_draft.DRAFT_FAILURE, per_workspace=True),
    # A form report's AI summary (7.63.00): started by POST /settings/form-reports (shared/forms_report_routes.py), run
    # here on the answers its request carries, its report row written in the job's own scope's forms partition; the
    # job row's config (the respondents' answers) is removed once the job ends.
    forms_v2_report_ai.REPORT_JOB: assist_jobs.Work(forms_report_routes.run_job, forms_v2_report_ai.REPORT_FAILURE,
                                                    per_workspace=True, in_scope=True, forget_config=True),
}


# ============================================
# Category reprocess jobs (worker: lambda/jobs/category_reprocess)
# ============================================

def _reprocess_days(value: object) -> int:
    """``days`` must be an explicit integer 0-9999 (0 = all time): a missing or
    coerced value would silently pick how much billed work to start."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(DAYS_NOT_AN_INTEGER_MESSAGE)
    if not ALL_TIME_DAYS <= value <= MAX_FEEDBACK_WINDOW_DAYS:
        raise ValidationError(f'days must be between {ALL_TIME_DAYS} and {MAX_FEEDBACK_WINDOW_DAYS}')
    return value


@app.post("/settings/categories/reprocess")
@tracer.capture_method
def start_category_reprocess():
    """Start re-deriving stored feedback (admin). 202 ``{job}``; 409 while one of the same scope is active.

    With ``X-Workspace-Id`` (since 7.13.00) the workspace's own job, for its admins (``require_settings_admin``, the
    categories' own rule): its row and lock in the workspace's partition (shared/reprocess_jobs.py), the worker told
    the workspace through ``workspace_payload`` (from the resolved membership, never the body), so it replays that
    workspace's reviews only, with its own categories and dimensions. Without it the deployment's job, as before.
    """
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_REPROCESS_START, fresh=True)
    require_settings_admin(event, context)
    scope = optional_scope(context)
    table = _configured_table()
    if not CATEGORY_REPROCESS_FUNCTION:
        raise ConfigurationError('Category reprocess worker not configured')
    # Its own refusal wording is pinned, so only the parse comes from the helper;
    # `is None` (not `or {}`) so `[]`/`false` are refused rather than read as "no body".
    body = json_body_value(app)
    if body is None:
        body = {}
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object')
    job = (_resume_reprocess(table, body, event, scope) if 'resume' in body
           else _new_reprocess(table, body, event, scope))
    if job is None:
        raise ConflictError('A reprocess job is already queued or running')
    mode, days = job.get('mode'), job.get('days')
    try:
        invoke_lambda_async(CATEGORY_REPROCESS_FUNCTION,
                            workspace_payload({'job_id': job['sk'], **payload_fields()}, context))
    except Exception as e:
        logger.exception("Failed to start category reprocess worker")
        reprocess_jobs.finish_job(table, job['sk'], reprocess_jobs.STATUS_FAILED,
                                  error='Could not start the reprocess worker', **reprocess_jobs.scope_option(scope))
        raise ServiceError('Failed to start reprocess job') from e
    logger.info("Category reprocess started", extra={'job_id': job['sk'], 'mode': mode, 'days': days})
    return Response(
        status_code=202,
        content_type=content_types.APPLICATION_JSON,
        body=json.dumps({'job': reprocess_jobs.job_view(job)}),
    )


def _new_reprocess(table: Any, body: dict, event: dict, scope: WorkspaceScope | None = None) -> dict | None:
    """A new job for the body's mode and slice (``shared/reprocess_slices.py``); None while one is active."""
    mode = body.get('mode')
    if mode not in reprocess_jobs.MODES:
        raise ValidationError(f"mode must be one of: {', '.join(reprocess_jobs.MODES)}")
    try:
        job_slice = reprocess_slices.parse_slice(body, _reprocess_days)
    except ValueError as e:
        raise ValidationError(str(e)) from e
    include_manual = validate_bool(body.get('include_manual'), False, 'include_manual')
    return reprocess_jobs.start_job(
        table, mode=mode, days=job_slice.days or 0, include_manual=include_manual,
        started_by=caller_label(event), now=datetime.now(UTC), job_slice=job_slice,
        started_by_sub=get_caller_subject(event), **reprocess_jobs.scope_option(scope),
    )


def _resume_reprocess(table: Any, body: dict, event: dict, scope: WorkspaceScope | None = None) -> dict | None:
    """``{resume: <job_id>}``: a new job continuing a partial one at its cursor, with its mode and slice.

    400 for other fields or a malformed id, 404 for an unknown job, 409 unless the job
    is partial and not resumed yet. None while another job is active.
    """
    if set(body) != {'resume'}:
        raise ValidationError('resume takes no other fields: the resumed job keeps its mode and slice')
    job_id = body.get('resume')
    if not reprocess_jobs.is_job_id(job_id):
        raise ValidationError('resume must be a reprocess job id')
    # The scope's own partition only: another workspace's job id is not found, as one that exists nowhere.
    previous = reprocess_jobs.get_job(table, str(job_id), scope)
    if previous is None:
        raise NotFoundError('Reprocess job not found')
    resume = reprocess_jobs.resume_point(previous)
    if resume is None:
        raise ConflictError('Only a partial job that has not been resumed yet can be resumed')
    job_slice = reprocess_slices.slice_from_job(previous).pinned_at(_started_at(previous))
    try:
        return reprocess_jobs.start_job(
            table, mode=str(previous.get('mode')), days=job_slice.days or 0,
            include_manual=previous.get('include_manual') is True, started_by=caller_label(event),
            now=datetime.now(UTC), job_slice=job_slice,
            started_by_sub=get_caller_subject(event), resume=resume, **reprocess_jobs.scope_option(scope),
        )
    except reprocess_jobs.ResumeRefused as e:
        raise ConflictError('This job was resumed already') from e


def _started_at(job: dict) -> datetime:
    """When ``job`` was created (its ``created_at``); now when that is missing or unreadable."""
    started = parse_iso(job.get('created_at'))
    if started is None:
        # A job row without a readable created_at: the resumed days window counts back from now instead.
        logger.warning('Reprocess job has no readable created_at; its resume window starts today',
                       extra={'job_id': job.get('sk')})
        return datetime.now(UTC)
    return started


@app.get("/settings/categories/reprocess")
@tracer.capture_method
def get_latest_category_reprocess():
    """Latest reprocess job (admin) — ``{job: Job | null, sources: [str] | null}``: the workspace's own with
    ``X-Workspace-Id`` (its admins, or a platform admin who entered it; another workspace's or the deployment's job is
    never shown there), the deployment's without it. ``sources`` (8.00.00, review frontend-06) are the ids a job's
    slice may name, the same scope's under this route's own gate (its profiles and counted sources, ``known_sources``),
    so the panel's picker never depends on the erasure route (which lets no platform admin's entry in); ``null`` when
    they cannot be read (the job still answers)."""
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_REPROCESS_READ)
    require_settings_admin(event, context)
    scope = optional_scope(context)
    table = _configured_table()
    sources = _strict_known_sources(scope, _listed_profile_ids(scope))
    job = reprocess_jobs.get_latest_job(table, scope)
    if not job:
        return {'job': None, 'sources': sources}
    view = reprocess_jobs.job_view(job)
    # A resumer that was cancelled or failed handed its partial job back: name it, so the SPA can offer Resume.
    handed_back = reprocess_jobs.handed_back_job(table, job, scope)
    if handed_back is not None:
        view['resumable_job_id'] = handed_back
    return {'job': view, 'sources': sources}


@app.post("/settings/categories/reprocess/<job_id>/cancel")
@tracer.capture_method
def cancel_category_reprocess(job_id: str):
    """Cancel a queued/running job (admin); a finished job is returned unchanged. With ``X-Workspace-Id`` only a job
    of that workspace (its admins; another workspace's id is the 404 of an id that exists nowhere)."""
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_REPROCESS_CANCEL, fresh=True)
    require_settings_admin(event, context)
    scope = optional_scope(context)
    job = (reprocess_jobs.cancel_job(_configured_table(), job_id, **reprocess_jobs.scope_option(scope))
           if reprocess_jobs.is_job_id(job_id) else None)
    if not job:
        raise NotFoundError('Reprocess job not found')
    return {'job': reprocess_jobs.job_view(job)}


# ============================================
# Company context, personal context and the design system
# (storage + validation + prompt blocks: shared/company_context.py;
#  reference fetching: shared/design_references.py)
# ============================================

RAW_DATA_BUCKET = os.environ.get('RAW_DATA_BUCKET', '')
# The deployment's design-tool tokens (8.00.00, G151): the SSM SecureString `/[<prefix>-]voc/design/integrations`
# (was the secret `voc/design-integrations`), and the key a save encrypts it with (lib/utils/deployment-parameters.ts).
DESIGN_INTEGRATIONS_PARAMETER = os.environ.get('DESIGN_INTEGRATIONS_PARAMETER', '')
DEPLOYMENT_PARAMETER_KEY = os.environ.get('DEPLOYMENT_PARAMETER_KEY_ARN', '')
# Direct (non-API Gateway) invocation this Lambda sends its worker twin
# (ASSIST_WORKER_FUNCTION) to refresh a design reference off the 29 s request path. An API Gateway event always
# carries `httpMethod`, so it can never take this branch.
DESIGN_REFRESH_ACTION = 'design_reference_refresh'
# Live-website references are read by `voc-design-capture` (VocIngestionStack, lambda/design_capture), which
# runs the AgentCore managed browser; this Lambda only starts it (async invoke by name).
DESIGN_CAPTURE_FUNCTION = os.environ.get('DESIGN_CAPTURE_FUNCTION', '')
UPLOAD_URL_TTL_SECONDS = 600
INTEGRATION_FIELDS = DESIGN_TOOLS_TOKENS  # each token's key and the flag the route answers for it
MAX_INTEGRATION_TOKEN_CHARS = 1_000


def _caller_username(event: dict) -> str | None:
    """Display username of the caller (never the sub or the email)."""
    return first_claim(event, ('cognito:username', 'username'))


# ── Company context, a person's objectives and the design system: a workspace's behind the projects seam ──
# The vision and objectives, a person's own objectives and the design system are a workspace's (docs/company-context.md,
# docs/multi-workspace.md "Per-workspace configuration"), and the generators that read them run on projects, so their
# routes flip with projects: each takes its scope from the projects seam (shared/project_request_scope.py
# ``project_scope``), which answers the deployment while ``RESOLVE`` is off (until the flip, 3h-S12), exactly as before.
# Once on, a request that names a workspace reads and writes that workspace's rows only (its members read, its admins
# write; a person's objectives are their own there), and one that names none keeps the deployment's rows and its
# ``admins``, as before. The one 404 answers a workspace the caller may not enter, before any read.

#: The routes that act in the request's workspace once the seam resolves it (pinned by
#: api/test/test_company_context_workspace.py against the app's routes).
CONTEXT_ROUTES: Final = frozenset({
    ('GET', '/settings/company-context'), ('PUT', '/settings/company-context'),
    ('GET', '/settings/my-context'), ('PUT', '/settings/my-context'),
    ('GET', '/settings/design-system'), ('PUT', '/settings/design-system'),
    # Since part 2a: the design objects of a workspace are its own, under ``ws/{ws}/company-context/design/``
    # (the uploaded logo and references, a reference's read copies: shared/design_assets.py ``design_prefix``).
    ('POST', '/settings/design-system/logo'), ('POST', '/settings/design-system/references'),
    ('POST', '/settings/design-system/references/<ref_id>/refresh'),
    ('DELETE', '/settings/design-system/references/<ref_id>'),
    ('POST', '/settings/design-system/references/<ref_id>/apply'),
    ('POST', '/settings/design-system/references/<ref_id>/logo'),
    # Since part 2b: a workspace's Figma and GitHub tokens are its own (its credentials parameter, ``_workspace_tokens``).
    ('PUT', '/settings/design-system/integrations'),
})


def _matched_route() -> tuple[str, str]:
    """``(method, template)`` of the route Powertools matched (``/settings/design-system/references/<ref_id>``)."""
    template = getattr(app.context.get('_route'), 'path', '')
    return app.current_event.http_method.upper(), template if isinstance(template, str) else ''


def _require_listed(routes: frozenset[tuple[str, str]], what: str) -> None:
    """Fail closed (a 500) when the matched route is not one of ``routes``: a route that takes this family's scope
    must be listed, so the families' suite (api/test/test_company_context_workspace.py) covers every one."""
    method, template = _matched_route()
    if (method, template) not in routes:
        raise ServiceError(f'{method} {template or "(none matched)"} is not one of the {what} routes')


def _context_scope(event: dict, *, fresh: bool) -> ProjectScope:
    """The scope a company-context or design-system route acts in (the projects seam's: ``DEPLOYMENT`` while
    ``RESOLVE`` is off or the request names no workspace; the one 404 for a workspace the caller may not enter).
    ``fresh`` for a write: the caller's role from the table, not the warm cache. Only a route of ``CONTEXT_ROUTES``
    may take it."""
    _require_listed(CONTEXT_ROUTES, 'company context')
    return project_scope(event, fresh=fresh)


def _require_design_admin() -> ProjectScope:
    """The gate of a design system write: the request's scope (resolved fresh: the one 404 for a workspace the caller
    may not enter), then its admins (the workspace's inside one, the deployment's ``admins`` without), before
    anything is read. → the scope the route acts in."""
    event = app.current_event.raw_event
    scope = _context_scope(event, fresh=True)
    require_settings_admin(event, scope.context)
    return scope


@app.get("/settings/company-context")
@tracer.capture_method
def get_company_context_route():
    """Company vision + objectives — readable by every signed-in user (in a workspace, by its members: its own).

    A reader restricted to some categories gets it without the vision paragraphs and the
    objectives that name a category they cannot see (``shared.scope_names``, owner rule
    2026-10-21); the assistant, MCP and the Company page all read it here.
    """
    scope = _context_scope(app.current_event.raw_event, fresh=False)
    table = _configured_table()
    return scoped_company_context(company_context.get_company_context(table, workspace=scope.workspace),
                                  _hidden_category_names(table, scope))


def _hidden_category_names(table: Any, scope: ProjectScope) -> HiddenNames | None:
    """The category names the caller may not see in ``scope`` (None for its admins and unrestricted callers): the
    deployment's categories and ``admins`` without a workspace, the workspace's categories and admins inside one."""
    event = app.current_event.raw_event
    if _sees_full_config(event, scope.context):
        return None
    caller = caller_from_event(event)
    return hidden_names_for(scope_in(caller, table, scope.context), table,
                            workspace=scope.workspace)


@app.put("/settings/company-context")
@tracer.capture_method
def put_company_context_route():
    """Replace the company vision + objectives (admin only: in a workspace, its admins, its own row)."""
    event = app.current_event.raw_event
    scope = _context_scope(event, fresh=True)
    require_settings_admin(event, scope.context)
    table = _configured_table()
    clean = company_context.validate_company_context(json_object_body(app))
    company_context.put_company_context(table, clean, updated_at=now_iso(), updated_by_username=_caller_username(event),
                                        workspace=scope.workspace)
    logger.info('Company context saved', extra={'objectives': len(clean['objectives'])})
    return company_context.get_company_context(table, workspace=scope.workspace)


#: What a credential or an agent that asks to change a person's objectives is told (8.00.00): they are the person's.
OBJECTIVES_SELF_ONLY: Final = "A person's objectives are changed by that person in the app"
_NO_OBJECTIVES: Final = {'objectives': [], 'updated_at': None}


def _objectives_owner(event: dict) -> str | None:
    """Whose own objectives ``GET /settings/my-context`` reads: a person's own (their verified sub); for a global MCP
    credential the person who minted it (``voc:acting_subject``, which shared/mcp_delegate.py ``synthetic_claims`` takes
    from the stored token row, never from the request: ``company_get_context`` with ``my_objectives``, 8.00.00); None
    for any other delegated principal (an agent) or a credential that names no minter, so nothing is read. Never
    anyone else's: no argument or header names the person."""
    caller = caller_from_event(event)
    if not caller.delegated:
        return get_caller_subject(event)
    if caller.agent_id or not caller.subject:
        return None
    return caller.subject


@app.get("/settings/my-context")
@tracer.capture_method
def get_my_context_route():
    """The caller's own objectives and KPIs (in a workspace, their own there; an MCP credential's minter's own)."""
    event = app.current_event.raw_event
    scope = _context_scope(event, fresh=False)
    sub = _objectives_owner(event)
    if sub is None:
        return dict(_NO_OBJECTIVES)
    return company_context.get_my_context(_configured_table(), sub, workspace=scope.workspace)


@app.put("/settings/my-context")
@tracer.capture_method
def put_my_context_route():
    """Replace the caller's own objectives and KPIs (self only — keyed by the caller's sub; in a workspace, their own
    there: any member, a viewer too, as each person's own objectives are theirs to write). A delegated caller (an MCP
    credential, an agent) is refused before anything is read: it never writes a person's objectives."""
    event = app.current_event.raw_event
    if caller_from_event(event).delegated:
        raise AuthorizationError(OBJECTIVES_SELF_ONLY)
    scope = _context_scope(event, fresh=True)
    sub = get_caller_subject(event)
    table = _configured_table()
    clean = company_context.validate_my_context(json_object_body(app))
    company_context.put_my_context(table, sub, clean, updated_at=now_iso(), workspace=scope.workspace)
    return company_context.get_my_context(table, sub, workspace=scope.workspace)


# The buddy's row is the caller's own (``USERCTX#{sub}``, every workspace); its signals are the request's workspace's
# (7.66.00: the role playbooks are workspace-aware), the deployment's for a request that names none, as before.
FAILED_ONBOARDING_READ: Final = 'Failed to read the onboarding checklist'
FAILED_ONBOARDING_SAVE: Final = 'Failed to save the onboarding checklist'


@app.get("/settings/my-onboarding")
@tracer.capture_method
def get_my_onboarding_route():
    """The caller's onboarding-buddy preference + first-run and playbook signals (self only; signals in the request's
    workspace)."""
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_ONBOARDING_READ)
    sub = get_caller_subject(event)
    return onboarding.get_onboarding(_configured_table(), sub, scope=optional_scope(context))


@app.put("/settings/my-onboarding")
@tracer.capture_method
def put_my_onboarding_route():
    """Set the caller's own buddy state, start page, guide, Home dismissals and/or role playbook.

    ``{state?, start_page?, guide?, subscribe_prompt?, dismiss_decision_run?, playbook?, playbook_done?}``
    (shared/onboarding.py).
    """
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_ONBOARDING_SAVE)
    sub = get_caller_subject(event)
    changes = onboarding.validate_preference(json_object_body(app))
    return onboarding.put_onboarding(_configured_table(), sub, changes, scope=optional_scope(context))


# ── Morning brief (docs/briefing.md): the caller's own preferences, brief and card states ──
# Each in the workspace ``X-Workspace-Id`` names, any member (the caller's own rows there, WS#{ws}#BRIEF; a person in
# two workspaces has a brief in each); a request that names none keeps the deployment's rows, as before.

FAILED_BRIEFING_READ: Final = 'Failed to read the morning brief'
FAILED_BRIEFING_SAVE: Final = 'Failed to save the morning brief'


def _brief_scope(public_error: str) -> tuple[WorkspaceScope | None, str]:
    """The workspace the request names (its resolved membership) and the app's path there for the mailed link."""
    context = request_workspace(app.current_event.raw_event, public_error)
    return optional_scope(context), '' if context is None else f'/workspace/{context.slug}'


@app.get("/settings/my-briefing")
@tracer.capture_method
def get_my_briefing_route():
    """The caller's brief preferences (self only); a pending email confirmation is re-checked."""
    workspace, _path = _brief_scope(FAILED_BRIEFING_READ)
    sub = get_caller_subject(app.current_event.raw_event)
    return briefing_subscription.get_preferences(_configured_table(), sub, workspace=workspace)


@app.put("/settings/my-briefing")
@tracer.capture_method
def put_my_briefing_route():
    """Set the caller's own brief preferences; email goes only to their own verified Cognito address."""
    workspace, path = _brief_scope(FAILED_BRIEFING_SAVE)
    caller = caller_from_event(app.current_event.raw_event)
    changes = briefing_prefs.validate_changes(json_object_body(app))
    return briefing_subscription.put_preferences(_configured_table(), caller, changes, datetime.now(UTC),
                                                 workspace=workspace, site_path=path)


@app.get("/settings/my-briefing/brief")
@tracer.capture_method
def get_my_brief_route():
    """The caller's newest brief (``status: none`` before the first one)."""
    workspace, _path = _brief_scope(FAILED_BRIEFING_READ)
    sub = get_caller_subject(app.current_event.raw_event)
    return briefing_requests.get_brief(_configured_table(), sub, datetime.now(UTC), workspace=workspace)


@app.post("/settings/my-briefing/refresh")
@tracer.capture_method
def refresh_my_brief_route():
    """Rebuild the caller's own brief now (anyone, no cap; ``up_to_date`` when nothing changed).

    Optional body ``{language}``: the reader's UI language, used unless they chose a brief language.
    """
    workspace, _path = _brief_scope(FAILED_BRIEFING_SAVE)
    caller = caller_from_event(app.current_event.raw_event)
    ui_language = briefing_prefs.validate_refresh(json_object_body(app))
    return briefing_requests.refresh(_configured_table(), caller, datetime.now(UTC), ui_language,
                                     workspace=workspace)


@app.put("/settings/my-briefing/cards")
@tracer.capture_method
def put_my_brief_cards_route():
    """Mark cards of the caller's own brief seen / dismissed / acted (``{day, states}``)."""
    workspace, _path = _brief_scope(FAILED_BRIEFING_SAVE)
    sub = get_caller_subject(app.current_event.raw_event)
    day, states = briefing_store.validate_card_states(json_object_body(app))
    return {'day': day, 'card_state': briefing_store.set_card_states(_configured_table(), sub, day, states,
                                                                     workspace=workspace)}


# ── Design-tool tokens (write-only through the API) ──────────────────────────

#: What a reference records when its scope's tokens cannot be read now (an SSM fault or throttle).
TOKENS_UNREADABLE: Final = 'The design-tool tokens could not be read; try Fetch again'


def _read_deployment_tokens(*, strict: bool) -> dict:
    """The deployment's tokens (its SecureString, ``DESIGN_INTEGRATIONS_PARAMETER``), read fresh (never cached: a token
    just saved by another container must be what the next refresh uses); ``{}`` when none is saved or no name is
    configured. One that cannot be read (logged by type) is ``{}`` for the design system's view and, ``strict``, a
    ``design_references.DepsUnavailable`` for the worker, as a workspace's (``_workspace_tokens``)."""
    if not DESIGN_INTEGRATIONS_PARAMETER:
        return {}
    try:
        return read_object_parameter(get_ssm_client(), DESIGN_INTEGRATIONS_PARAMETER)
    except (ClientError, BotoCoreError, MalformedCredentials) as e:
        logger.warning(f"The deployment's design-tool tokens are unreadable: {type(e).__name__}")
        if strict:
            raise design_references.DepsUnavailable(TOKENS_UNREADABLE) from e
        return {}


def _integrations_status(secret: dict) -> dict:
    """``{figma: bool, github: bool}`` — whether a token is set, never the token."""
    return {flag: bool(isinstance(secret.get(key), str) and secret.get(key))
            for key, flag in INTEGRATION_FIELDS.items()}


def _workspace_tokens(workspace: WorkspaceScope, *, strict: bool) -> dict:
    """A workspace's Figma and GitHub tokens (its own credentials parameter, shared/workspace_credentials.py
    ``read_design_tools``), read fresh like the deployment's secret; ``{}`` when none is saved or no prefix is
    configured (as an unset secret). One that cannot be read (logged by type) is ``{}`` for the design system's view,
    which shows only whether a token is set, and, ``strict``, a ``design_references.DepsUnavailable`` for the worker,
    so a reference records an error to try again rather than reading as a token-less one."""
    prefix = os.environ.get(WORKSPACE_PARAMETER_PREFIX_ENV, '')
    if not prefix:
        return {}
    try:
        return read_design_tools(get_ssm_client(), prefix, workspace.ws)
    except (ClientError, BotoCoreError, MalformedCredentials, ValueError) as e:
        # ValueError: a prefix CDK handed malformed (shared/workspace_ids.py refuses it before any call).
        logger.warning(f"A workspace's design-tool tokens are unreadable: {type(e).__name__}")
        if strict:
            raise design_references.DepsUnavailable(TOKENS_UNREADABLE) from e
        return {}


def _design_tokens(workspace: WorkspaceScope | None, *, strict: bool = False) -> dict:
    """The design-tool tokens of ``workspace``'s scope: the workspace's own or the deployment's (``strict`` for the
    worker, see ``_workspace_tokens``), never the other's."""
    if workspace is None:
        return _read_deployment_tokens(strict=strict)
    return _workspace_tokens(workspace, strict=strict)


def _updated_tokens(stored: dict, body: dict) -> dict:
    """``stored`` with ``body``'s tokens set (a string, trimmed) or cleared (null / ''); a ``ValidationError`` for
    any other value."""
    tokens = dict(stored)
    for key in INTEGRATION_FIELDS:
        if key not in body:
            continue
        value = body[key]
        if value in (None, ''):
            tokens.pop(key, None)
        elif isinstance(value, str) and len(value.strip()) <= MAX_INTEGRATION_TOKEN_CHARS and value.strip():
            tokens[key] = value.strip()
        else:
            raise ValidationError(f'{key} must be a string of at most {MAX_INTEGRATION_TOKEN_CHARS} characters, or null')
    return tokens


@app.put("/settings/design-system/integrations")
@tracer.capture_method
def put_design_integrations_route():
    """Set (string) or clear (null / '') the Figma and GitHub tokens (admin, write-only): in a workspace (its admins)
    the workspace's own parameter; without one the deployment's (its SecureString since 8.00.00). Each read and
    written fresh: a stored value that cannot be read is a 500, never overwritten. Neither ever reads or writes the
    other."""
    scope = _require_design_admin()
    workspace = scope.workspace
    if workspace is None and not (DESIGN_INTEGRATIONS_PARAMETER and DEPLOYMENT_PARAMETER_KEY):
        raise ConfigurationError('Design integrations parameter not configured')
    body = json_object_body(app)
    reject_unknown_fields(body, INTEGRATION_FIELDS)
    if workspace is None:
        tokens = _save_deployment_tokens(body)
    else:
        tokens = _save_workspace_tokens(workspace, body)
    logger.info('Design integrations updated', extra={'fields': sorted(k for k in body if k in INTEGRATION_FIELDS)})
    return {'integrations': _integrations_status(tokens)}


def _save_deployment_tokens(body: dict) -> dict:
    """Read the deployment's tokens, apply ``body`` and write them back (only a change is written) → the tokens now.
    A read or write AWS refuses, or a stored value that is not a JSON object, is a ``ServiceError`` (500, the error in
    the log), so an unreadable value is never overwritten; over 4096 bytes a 400."""
    ssm = get_ssm_client()
    try:
        stored = read_object_parameter(ssm, DESIGN_INTEGRATIONS_PARAMETER)
        tokens = _updated_tokens(stored, body)
        save_object_parameter(ssm, DESIGN_INTEGRATIONS_PARAMETER, what=DESIGN_TOOLS_CREDENTIALS, stored=stored,
                              values=tokens, key_id=DEPLOYMENT_PARAMETER_KEY)
    except (ClientError, BotoCoreError, MalformedCredentials) as e:
        logger.exception("The deployment's design-tool tokens could not be saved")
        raise ServiceError('Could not save the design-tool tokens') from e
    return tokens


#: The kind of a workspace's audit row for a change of its design-tool tokens (the fields changed, never a value).
TOKENS_CHANGE_KIND: Final = 'design_tool_tokens'


def _save_workspace_tokens(workspace: WorkspaceScope, body: dict) -> dict:
    """Read the workspace's tokens, apply ``body`` and write them back → the tokens now. Only a change is written,
    and recorded in the workspace's audit (the caller and the fields changed, never a value). A read or write AWS
    refuses is a ``ServiceError`` (500, the AWS error in the log); over 4096 bytes a 400; no prefix or key a 500
    before anything is read."""
    ssm, prefix = get_ssm_client(), workspace_parameter_prefix()
    key_id = os.environ.get(WORKSPACE_PARAMETER_KEY_ENV, '')
    if not key_id:
        raise ConfigurationError('Workspace parameters not configured')
    try:
        stored = read_design_tools(ssm, prefix, workspace.ws)
        tokens = _updated_tokens(stored, body)
        changed = sorted(key for key in INTEGRATION_FIELDS if stored.get(key) != tokens.get(key))
        if changed:
            # Recorded BEFORE the write, so no change is ever without its row: a write that then fails is a 500 that
            # a retry repeats, row and write (a row may name a change that a failed write did not make).
            checked_credentials(DESIGN_TOOLS_CREDENTIALS, tokens)
            _record_in_workspace(workspace, TOKENS_CHANGE_KIND,
                                 {'actor': actor_from_event(app.current_event.raw_event), 'fields': changed})
        save_design_tools(ssm, prefix, workspace.ws, stored=stored, values=tokens, key_id=key_id)
    except (ClientError, BotoCoreError, MalformedCredentials) as e:
        logger.exception("A workspace's design-tool tokens could not be saved")
        raise ServiceError('Could not save the design-tool tokens') from e
    return tokens


# ── Design system + references ───────────────────────────────────────────────

def _design_view(table, scope: ProjectScope, *, include_archived: bool = False) -> dict:
    """The design system ``scope`` reads: its own rows, and its own objects signed (a workspace's under
    ``ws/{ws}/``; a key outside the scope's prefix is dropped, never signed), and ``integrations`` say whether the
    scope's own design-tool tokens are set (``_design_tokens``: a workspace's never the deployment's secret)."""
    # Scoped like GET /settings/company-context: a reader restricted to some categories
    # gets it without the guideline paragraphs, tokens and references that name a
    # category they cannot see (``shared.scope_names.scoped_design_system``).
    hidden = _hidden_category_names(table, scope)
    view = scoped_design_system(company_context.get_design_system(table, include_archived=include_archived,
                                                                  workspace=scope.workspace), hidden)
    if hidden is not None and not hidden.hides_nothing:
        view['references'] = [r for r in view.get('references', []) if not _design_names_hidden(r, hidden)]
    if isinstance(view.get('references'), list):
        view['references'] = [_with_logo_preview(r, scope.workspace) for r in view['references']]
    view['integrations'] = _integrations_status(_design_tokens(scope.workspace))
    logo_key = _current_logo_key(table, scope.workspace)
    if logo_key:
        view['logo_url'] = _signed_logo_url(logo_key)
    return view


def _with_logo_preview(reference: dict, workspace: WorkspaceScope | None) -> dict:
    """Every stored key of a reference's ``extracted_design`` under its scope's prefixes → a short-lived signed GET,
    like ``logo_url``: ``logo.preview_url``, ``logo.svg_preview_url`` (download-only: the URL pins ``image/svg+xml``
    and ``attachment``), ``icons[].url`` / ``icons[].svg_url`` (``shared.design_assets.with_asset_urls``); its top-level
    ``s3_key`` (an upload's) never leaves the API.

    The keys never leave the API; without a bucket, or for a key outside the scope's prefix (another scope's object),
    there is no URL.
    """
    shown = design_assets.with_asset_urls(
        reference, _signed_asset_url if RAW_DATA_BUCKET else None,
        preview_prefix=extracted_design.logo_preview_prefix(workspace),
        icons_prefix=extracted_design.icons_prefix(workspace))
    if workspace is None:
        return shown
    return _without_object_key(shown)


def _without_object_key(reference: dict) -> dict:
    """A workspace's reference as an answer shows it: its upload's object key never leaves the API (the deployment's
    answers keep it, as before)."""
    return {k: v for k, v in reference.items() if k != 's3_key'}


def _reference_answer(table: Any, ref_id: str, workspace: WorkspaceScope | None) -> dict:
    """The stored reference as a route answers it (``company_context.reference_view``; a workspace's without its
    object key)."""
    view = company_context.reference_view(_reference_or_404(table, ref_id, workspace))
    return view if workspace is None else _without_object_key(view)


def _signed_asset_url(key: str, as_svg_attachment: bool) -> str:
    return get_s3_client().generate_presigned_url(
        ClientMethod='get_object', Params=design_assets.signed_params(RAW_DATA_BUCKET, key, as_svg_attachment),
        ExpiresIn=link_seconds(key, LOGO_URL_TTL_SECONDS),
    )


def _design_names_hidden(reference: dict, hidden: HiddenNames) -> bool:
    """Whether a reference's ``extracted_design`` text (guidelines, components) names a hidden category."""
    design = reference.get('extracted_design')
    if not isinstance(design, dict):
        return False
    guidelines = design.get('guidelines_md')
    if isinstance(guidelines, str) and hidden.named_in(guidelines):
        return True
    return any(component_names_hidden(c, hidden) for c in design.get('components') or [])


# ── Company logo ─────────────────────────────────────────────────────────────
# An uploaded logo lives at company-context/design/logo_<12 hex>.{png,jpg,webp}; the
# bucket and that prefix are private, so it is served as a short-lived presigned
# GET minted on every read (a workspace's for at most WORKSPACE_LINK_SECONDS,
# 7.615.00). A new upload is recorded as PENDING and replaces the current logo
# only once the object exists, so an abandoned or failed upload never blanks the
# logo everyone sees.
LOGO_URL_TTL_SECONDS = 3600
# The row attributes and key prefix live in shared/company_logo.py (the prototype build reads them too).
LOGO_KEY_ATTR = company_logo.LOGO_KEY_ATTR
LOGO_PENDING_KEY_ATTR = company_logo.LOGO_PENDING_KEY_ATTR
# Read by this module's tests only since 7.439.00 (its check is company_logo.uploaded_logo_key); kept so their
# accepted verdicts stand (scripts/audit/allowlists/py_reachability.json).
LOGO_KEY_PREFIX = company_logo.LOGO_KEY_PREFIX
# A row's logo key is a logo here (signed, promoted, kept by a save, drafted) exactly when the prototype's reader
# takes it (``company_logo.uploaded_logo_key``): its scope's own ``logo_<12 hex>.<png|jpg|webp>``, never a
# reference's ``logo_preview_*`` or another scope's key.


def _uploaded(key: str) -> bool:
    try:
        get_s3_client().head_object(Bucket=RAW_DATA_BUCKET, Key=key)
    except ClientError:
        return False
    return True


def _current_logo_key(table, workspace: WorkspaceScope | None) -> str | None:
    """The logo object of ``workspace``'s design system to show, promoting a pending upload that has landed. Under
    M3's freeze, in the deployment's scope or default's (shared/deployment_freeze.py ``read_may_write``), the landed
    upload is shown but not promoted: the GET answers as before, and its write waits for the freeze to lift."""
    if not RAW_DATA_BUCKET:
        return None
    item = company_context.get_design_system_row(table, workspace=workspace)
    current = company_logo.uploaded_logo_key(item.get(LOGO_KEY_ATTR), workspace)
    pending = company_logo.uploaded_logo_key(item.get(LOGO_PENDING_KEY_ATTR), workspace)
    if pending and _uploaded(pending):
        if not deployment_freeze.read_may_write(None if workspace is None else workspace.ws):
            return pending
        try:
            table_view(workspace, table).update_item(
                company_context.design_system_key(workspace=workspace),
                UpdateExpression='SET #k = :p REMOVE #pk',
                ConditionExpression='#pk = :p',
                ExpressionAttributeNames={'#k': LOGO_KEY_ATTR, '#pk': LOGO_PENDING_KEY_ATTR},
                ExpressionAttributeValues={':p': pending},
            )
        except ClientError as e:
            if _error_code(e) != 'ConditionalCheckFailedException':
                raise
        return pending
    return current


def _signed_logo_url(key: str) -> str:
    return get_s3_client().generate_presigned_url(
        ClientMethod='get_object', Params={'Bucket': RAW_DATA_BUCKET, 'Key': key},
        ExpiresIn=link_seconds(key, LOGO_URL_TTL_SECONDS),
    )


@app.post("/settings/design-system/logo")
@tracer.capture_method
def create_logo_upload_route():
    """Start a logo upload (admin): ``{content_type, size_bytes}`` → 201 ``{upload}``.

    PNG, JPEG or WebP up to 1 MB (``design_logo.COMPANY_LOGO_MAX_BYTES``; no SVG — it can carry script). The presigned
    PUT is signed with the declared type and size, so S3 enforces both. In a workspace (its admins), the object and
    the pending key are the workspace's own.
    """
    scope = _require_design_admin()
    if not RAW_DATA_BUCKET:
        raise ConfigurationError('Raw data bucket not configured')
    body = json_object_body(app)
    try:
        ext, size_bytes = design_references.upload_spec('logo', body.get('content_type'), body.get('size_bytes'))
    except ValueError as e:
        raise ValidationError(str(e)) from e
    target = {'s3_key': design_references.upload_key(company_context.new_id('logo'), ext, workspace=scope.workspace),
              'content_type': body['content_type']}
    table_view(scope.workspace, _configured_table()).update_item(
        company_context.design_system_key(workspace=scope.workspace),
        UpdateExpression='SET #pk = :key, updated_at = :now',
        ExpressionAttributeNames={'#pk': LOGO_PENDING_KEY_ATTR},
        ExpressionAttributeValues={':key': target['s3_key'], ':now': now_iso()},
    )
    return Response(status_code=201, content_type=content_types.APPLICATION_JSON,
                    body=json.dumps({'upload': _upload_target(target, size_bytes)}))


@app.get("/settings/design-system")
@tracer.capture_method
def get_design_system_route():
    """Tokens, guidelines, references and integration status — every signed-in user.

    ``?include_archived=true`` adds archived references (admins only: in a workspace, its admins; others
    get the default view). In a workspace, its own design system (its members read it).
    """
    event = app.current_event.raw_event
    scope = _context_scope(event, fresh=False)
    params = app.current_event.query_string_parameters or {}
    include_archived = params.get('include_archived') == 'true' and _is_context_admin(event, scope)
    return _design_view(_configured_table(), scope, include_archived=include_archived)


def _is_context_admin(event: dict, scope: ProjectScope) -> bool:
    """Whether the caller administers ``scope``'s settings: the deployment's ``admins`` without a workspace, as
    before; inside one the workspace's admins acting as themselves (``_sees_full_config``'s rule)."""
    return is_admin(event) if scope.context is None else _sees_full_config(event, scope.context)


@app.put("/settings/design-system")
@tracer.capture_method
def put_design_system_route():
    """Replace tokens, guidelines and logo URL (admin: in a workspace, its admins, its own row). References are
    separate rows. A ``logo_id`` (the logo "Use this logo" drafted) names an object of the request's own scope."""
    scope = _require_design_admin()
    event = app.current_event.raw_event
    table = _configured_table()
    body = json_object_body(app)
    clean = company_context.validate_design_system(body)
    drafted_logo = _drafted_logo_key(body.get('logo_id'), scope.workspace)
    # The uploaded logo is not part of the PUT body: carry it over, so saving
    # tokens never drops the company logo — unless the draft carries a reference's logo.
    existing = company_context.get_design_system_row(table, workspace=scope.workspace)
    kept = {attr: existing[attr] for attr in (LOGO_KEY_ATTR, LOGO_PENDING_KEY_ATTR)
            if company_logo.uploaded_logo_key(existing.get(attr), scope.workspace)}
    if drafted_logo:
        kept = {LOGO_KEY_ATTR: drafted_logo}
    company_context.put_design_system(table, {
        **clean, **kept, 'updated_at': now_iso(), 'updated_by_username': _caller_username(event),
    }, workspace=scope.workspace)
    return _design_view(table, scope)


def _drafted_logo_key(logo_id: object, workspace: WorkspaceScope | None) -> str | None:
    """The object key of a ``logo_id`` from "Use this logo" (``logo_<12 hex>.<png|jpg|webp>``) in ``workspace``'s
    scope, or None when absent. A logo another scope drafted is not found there, as one that exists nowhere.

    400 when it is malformed (its key is no logo the prototype's reader takes) or its object does not exist (only the
    logo route writes one).
    """
    if logo_id in (None, ''):
        return None
    key = f'{design_assets.design_prefix(workspace)}{logo_id}' if isinstance(logo_id, str) else None
    if key is None or company_logo.uploaded_logo_key(key, workspace) is None:
        raise ValidationError('logo_id is not a logo from "Use this logo"')
    if not RAW_DATA_BUCKET or not _uploaded(key):
        raise ValidationError('logo_id: that logo file was not found; use the logo again')
    return key


def _reference_or_404(table, ref_id: str, workspace: WorkspaceScope | None) -> dict:
    """The reference of ``workspace``'s design system; another scope's id is the 404 of one that exists nowhere."""
    item = company_context.get_reference(table, ref_id, workspace=workspace)
    if not item:
        raise NotFoundError('Design reference not found')
    return item


def _start_reference_refresh(table, ref_id: str, kind: object, scope: ProjectScope, *,
                             started_by: str | None = None) -> None:
    """Hand the fetch + extraction to a worker (it can outlast the 29 s request).

    A live website goes to ``voc-design-capture`` (``DESIGN_CAPTURE_FUNCTION``); everything else to the settings
    worker twin (``ASSIST_WORKER_FUNCTION`` runs this same handler, so ``_process_reference_event`` runs there; unset,
    the API function invokes itself); either event names the request's workspace (``workspace_payload``, from the
    resolved membership, never the body), and (8.00.00) ``started_by``, who started the read: the route passes the
    verified caller's sub (``get_caller_subject``, never a body field), whom the worker tells when it ends
    (shared/design_references.py ``notify_reference_read``); None names no one, and nobody is told.
    A failure to START is recorded on the reference — never a 500.
    """
    workspace = scope.workspace
    if kind == 'website':
        if not DESIGN_CAPTURE_FUNCTION:
            design_references.record_outcome(table, ref_id, {
                'status': 'error', 'error': 'Reading live websites is not available in this deployment'}, now_iso(),
                workspace=workspace)
            return
        function_name, action = DESIGN_CAPTURE_FUNCTION, DESIGN_CAPTURE_ACTION
    else:
        function_name = os.environ.get('ASSIST_WORKER_FUNCTION') or os.environ.get('AWS_LAMBDA_FUNCTION_NAME', '')
        action = DESIGN_REFRESH_ACTION
    # The event names the request's workspace, from its resolved membership (the capture reads and writes there too
    # since part 2b's third slice).
    payload = workspace_payload({'action': action, 'ref_id': ref_id, **payload_fields(),
                                 **({design_references.STARTED_BY_FIELD: started_by} if started_by else {})},
                                scope.context)
    if not function_name:
        _record_refresh_start_failure(table, ref_id, RuntimeError.__name__, workspace)
        return
    try:
        invoke_lambda_async(function_name, payload)
    except Exception as e:  # noqa: BLE001 - recorded on the reference instead of failing the request
        _record_refresh_start_failure(table, ref_id, type(e).__name__, workspace)


def _record_refresh_start_failure(table, ref_id: str, error_type: str, workspace: WorkspaceScope | None) -> None:
    """Log the failure TYPE only (a message would never be read) and record it on the reference."""
    logger.warning(f'Could not start design reference refresh: {error_type}')
    design_references.record_outcome(
        table, ref_id, {'status': 'error', 'error': 'Could not start the refresh; try again'}, now_iso(),
        workspace=workspace)


def _require_uploaded(table, item: dict, workspace: WorkspaceScope | None) -> None:
    """An upload's refresh is its upload-complete call: the file must be in the bucket. When it is not (the call came
    before the PUT, or the PUT failed), the reference is marked failed with the reason, so it never stays "Reading…",
    and the answer is a 409 ``not_uploaded``; nothing is started (no model call)."""
    if design_references.upload_landed(get_s3_client(), RAW_DATA_BUCKET, item, workspace=workspace):
        return
    now = now_iso()
    design_references.record_outcome(table, item['id'], design_references.error_outcome(
        design_references.UPLOAD_NOT_ARRIVED, now), now, workspace=workspace)
    raise ConflictError(design_references.UPLOAD_NOT_ARRIVED, code=design_references.UPLOAD_NOT_ARRIVED_CODE)


def _upload_target(item: dict, size_bytes: int) -> dict:
    url = get_s3_client().generate_presigned_url(
        ClientMethod='put_object',
        Params={
            'Bucket': RAW_DATA_BUCKET, 'Key': item['s3_key'],
            'ContentType': item['content_type'],
            # Signed so S3 enforces the declared (validated) size.
            'ContentLength': size_bytes,
        },
        ExpiresIn=UPLOAD_URL_TTL_SECONDS,
    )
    return {'url': url, 'method': 'PUT', 'headers': {'Content-Type': item['content_type']},
            'expires_in': UPLOAD_URL_TTL_SECONDS}


def _attach_upload(item: dict, body: dict, workspace: WorkspaceScope | None) -> int:
    """Validate a declared upload, put its object key (in ``workspace``'s scope) and type on the reference row,
    and return the declared size (the presigned PUT is signed with it)."""
    if not RAW_DATA_BUCKET:
        raise ConfigurationError('Raw data bucket not configured')
    try:
        ext, size_bytes = design_references.upload_spec(
            item['kind'], body.get('content_type'), body.get('size_bytes'))
    except ValueError as e:
        raise ValidationError(str(e)) from e
    item['s3_key'] = design_references.upload_key(item['id'], ext, workspace=workspace)
    item['content_type'] = body['content_type']
    return size_bytes


def _require_public_url(url: str) -> None:
    """The SSRF guard (``shared.url_policy``) on a website reference's URL, at create time."""
    is_valid, error = validate_url(url)
    if not is_valid:
        raise ValidationError(f'url: {error}')


@app.post("/settings/design-system/references")
@tracer.capture_method
def create_design_reference_route():
    """Add a reference (admin). Uploads → 201 ``{reference, upload}`` (presigned PUT), then the client calls
    ``…/refresh`` once the PUT ends: that is the upload-complete call, which checks the file landed (409
    ``not_uploaded`` and the reference failed otherwise) and starts the read. Figma/GitHub → 201 ``{reference}`` with the
    fetch + AI summary started in the background (poll GET /settings/design-system). In a workspace (its admins)
    the row, the upload and what the read copies are the workspace's, a website's capture included (part 2b)."""
    scope = _require_design_admin()
    workspace = scope.workspace
    table = _configured_table()
    body = json_object_body(app)
    request = company_context.validate_reference_request(body)
    if request['kind'] == 'website':
        _require_public_url(request['url'])
    active = company_context.list_references(table, workspace=workspace)
    duplicate = reference_urls.duplicate_reference(active, request['url']) if request.get('url') else None
    if duplicate is not None:
        raise ConflictError(reference_urls.duplicate_message(duplicate))
    if len(active) >= company_context.MAX_REFERENCES:
        raise ValidationError(f'At most {company_context.MAX_REFERENCES} active references; archive one first')
    ref_id = company_context.new_id('ref')
    now = now_iso()
    item = {**company_context.reference_key(ref_id, workspace=workspace), 'id': ref_id, **request,
            'status': 'pending', 'created_at': now, 'updated_at': now}
    upload_bytes = _attach_upload(item, body, workspace) if request['kind'] in company_context.UPLOAD_KINDS else None
    table_view(workspace, table).put_item(item)
    result: dict = {}
    if upload_bytes is None:
        _start_reference_refresh(table, ref_id, request['kind'], scope,
                                 started_by=get_caller_subject(app.current_event.raw_event))
    else:
        result['upload'] = _upload_target(item, upload_bytes)
    result['reference'] = _reference_answer(table, ref_id, workspace)
    return Response(status_code=201, content_type=content_types.APPLICATION_JSON,
                    body=json.dumps(result, default=str))


@app.post("/settings/design-system/references/<ref_id>/refresh")
@tracer.capture_method
def refresh_design_reference_route(ref_id: str):
    """Re-fetch + re-summarise a reference in the background (admin) → 202 ``{reference}``; in a workspace, its own
    reference (another scope's id is the 404 of one that exists nowhere), a website's read by the capture there. For an
    upload it is also the upload-complete call: a file not in the bucket is the 409 ``not_uploaded`` (``_require_uploaded``)."""
    scope = _require_design_admin()
    workspace = scope.workspace
    table = _configured_table()
    item = _reference_or_404(table, ref_id, workspace)
    if item.get('status') == 'archived':
        raise ConflictError('Restore is not supported; add the reference again')
    if item.get('kind') in company_context.UPLOAD_KINDS:
        _require_uploaded(table, item, workspace)
    table_view(workspace, table).update_item(
        company_context.reference_key(ref_id, workspace=workspace),
        UpdateExpression='SET #st = :pending, #u = :u REMOVE #e',
        ExpressionAttributeNames={'#st': 'status', '#u': 'updated_at', '#e': 'error'},
        ExpressionAttributeValues={':pending': 'pending', ':u': now_iso()},
    )
    _start_reference_refresh(table, ref_id, item.get('kind'), scope,
                             started_by=get_caller_subject(app.current_event.raw_event))
    return Response(status_code=202, content_type=content_types.APPLICATION_JSON, body=json.dumps(
        {'reference': _reference_answer(table, ref_id, workspace)}, default=str))


@app.delete("/settings/design-system/references/<ref_id>")
@tracer.capture_method
def archive_design_reference_route(ref_id: str):
    """Archive a reference (admin). The row and any uploaded object are kept (keep-all); the copies made when
    it was read — the logo PREVIEW (``logo_preview_<ref id>.*``, its sanitised SVG included) and the copied
    icons (everything under ``icons_<ref id>/``) — are deleted and their keys dropped from the row. Repeating
    the call is safe: an already archived reference is archived again and its (absent) copies deleted again,
    so a 503 from the S3 step is fixed by retrying. In a workspace, its own reference, its own copies under its own
    ``ws/{ws}/`` (never another scope's under the same id), recorded in the workspace's audit (``AUDIT#WS#{ws}``)."""
    scope = _require_design_admin()
    workspace = scope.workspace
    table = _configured_table()
    item = _reference_or_404(table, ref_id, workspace)
    table_view(workspace, table).update_item(company_context.reference_key(ref_id, workspace=workspace),
                                             **_archive_update(item))
    _delete_reference_copies(table, ref_id, workspace)
    return {'reference': _reference_answer(table, ref_id, workspace)}


#: The kind of a reference's read copies' delete, in the deployment's ``AUDIT#delete`` or a workspace's audit.
REFERENCE_COPIES_DELETE_KIND: Final = 'design_reference_copies'
#: The answer when that delete's record cannot be written: the reference is archived, its copies all kept.
REFERENCE_COPIES_NOT_RECORDED: Final = 'The reference is archived, but its copies could not be removed; try again'


def _delete_reference_copies(table: Any, ref_id: str, workspace: WorkspaceScope | None) -> None:
    """Delete a reference's read copies in its scope (its logo previews and icons) and record it; 503 when S3
    refuses. The record is written BEFORE the delete, in both scopes (a workspace's since 7.323.00, in its own audit;
    the deployment's since 8.00.00, G115, in ``AUDIT#delete``, a new row per attempt), so no delete is ever without
    its row: a record that cannot be written is the 503 ``REFERENCE_COPIES_NOT_RECORDED`` with every copy kept (a 500
    before 8.00.00), and an S3 refusal after it leaves the attempt recorded (a retry records again)."""
    actor = actor_from_event(app.current_event.raw_event)
    target = {'ref_id': ref_id}
    try:
        if workspace is not None:
            _record_in_workspace(workspace, REFERENCE_COPIES_DELETE_KIND, {'actor': actor, 'target': target})
        else:
            record_delete_first(table, kind=REFERENCE_COPIES_DELETE_KIND, target=target, actor=actor)
    except (ClientError, BotoCoreError) as e:
        logger.exception("A reference copies' delete could not be recorded")
        raise ServiceUnavailableError(REFERENCE_COPIES_NOT_RECORDED, code=DELETE_NOT_RECORDED_CODE) from e
    if RAW_DATA_BUCKET:
        try:
            s3 = get_s3_client()
            icons = design_icons.stored_icon_keys(s3, RAW_DATA_BUCKET, ref_id, workspace=workspace)
            design_logo.delete_previews(s3, RAW_DATA_BUCKET, ref_id, icons, workspace=workspace)
        except design_logo.LogoPreviewDeleteError as e:
            raise ServiceUnavailableError('The reference is archived, but its logo preview could not be '
                                          'removed; try again') from e


def _record_in_workspace(workspace: WorkspaceScope, kind: str, fields: dict) -> None:
    """A new row of ``kind`` in the workspace's own audit (``AUDIT#WS#{ws}``, voc-workspaces; the settings role's
    PutItem there comes with its workspace resolution), with ``fields`` and the time; raises when it cannot be
    written."""
    put_workspace_audit_row(configured_table(get_workspaces_table(), 'Workspaces'), workspace.ws, kind, fields)


def _archive_update(item: dict) -> dict:
    """The archive ``update_item`` arguments: status + time, and REMOVE of ``extracted_design.logo.preview_key``
    / ``svg_preview_key`` and ``extracted_design.icons`` when the row has them (a REMOVE on a path whose parent
    is not a map would be refused, so each is only sent when its parent is a map carrying the key)."""
    names = {'#st': 'status', '#u': 'updated_at'}
    removes: list[str] = []
    design = item.get('extracted_design')
    logo = design.get('logo') if isinstance(design, dict) else None
    for attr in ('preview_key', 'svg_preview_key'):
        if isinstance(logo, dict) and attr in logo:
            names.update({'#d': 'extracted_design', '#l': 'logo', f'#{attr}': attr})
            removes.append(f'#d.#l.#{attr}')
    if isinstance(design, dict) and 'icons' in design:
        names.update({'#d': 'extracted_design', '#icons': 'icons'})
        removes.append('#d.#icons')
    expression = 'SET #st = :archived, #u = :u' + (' REMOVE ' + ', '.join(removes) if removes else '')
    return {'UpdateExpression': expression, 'ExpressionAttributeNames': names,
            'ExpressionAttributeValues': {':archived': 'archived', ':u': now_iso()}}


def _extracted_design_or_409(item: dict) -> dict:
    if item.get('status') == 'archived':
        raise ConflictError('This reference is archived')
    design = item.get('extracted_design')
    if not isinstance(design, dict):
        raise ConflictError('This reference has no extracted design yet; fetch it again')
    return design


@app.post("/settings/design-system/references/<ref_id>/apply")
@tracer.capture_method
def apply_design_reference_route(ref_id: str):
    """The current design system merged with a reference's ``extracted_design`` (admin), NOT saved.

    → 200 ``{draft: {tokens, guidelines, logo_candidate}, changes}``. A token with the same
    name / role is replaced, new ones are appended (≤ 40 per group); the guidelines gain a
    "## From <title>" section (or take the reference's as is when empty). The admin reviews the
    draft in the editor and saves it with ``PUT /settings/design-system``. In a workspace, its own reference
    merged into its own design system.
    """
    scope = _require_design_admin()
    table = _configured_table()
    item = _reference_or_404(table, ref_id, scope.workspace)
    design = _extracted_design_or_409(item)
    title = item.get('title') or item.get('url')
    return extracted_design.apply_to_draft(company_context.get_design_system(table, workspace=scope.workspace),
                                           design, title)


@app.post("/settings/design-system/references/<ref_id>/logo")
@tracer.capture_method
def use_reference_logo_route(ref_id: str):
    """Put a reference's logo candidate into the draft (admin) → 200 ``{logo_id, logo_url}``; NOTHING is saved.

    The candidate is downloaded server-side through the SSRF guard (``shared.design_logo``:
    https, every hop re-validated, ≤ 2 MB, PNG/JPEG/WebP by its bytes; refused over the 1 MB company-logo
    cap) and stored as an object ``company-context/design/logo_<12 hex>.<ext>``. The design-system row is untouched: the editor shows
    ``logo_url`` (a signed GET) and the admin's ``PUT /settings/design-system`` with ``logo_id``
    makes it the company logo; a discarded draft leaves the object unused (kept, like uploads).
    A RENDERED candidate (an SVG logo the capture worker drew as a PNG) is not downloaded: its stored
    preview PNG is copied (checked again by its bytes; over the 1 MB cap it is refused too); 409 when it is gone.
    In a workspace, its own reference, its own preview and the drafted object under its own ``ws/{ws}/``.
    """
    scope = _require_design_admin()
    workspace = scope.workspace
    if not RAW_DATA_BUCKET:
        raise ConfigurationError('Raw data bucket not configured')
    table = _configured_table()
    candidate = extracted_design.clean_logo(
        _extracted_design_or_409(_reference_or_404(table, ref_id, workspace)).get('logo'),
        preview_prefix=extracted_design.logo_preview_prefix(workspace))
    if candidate is None:
        raise ConflictError('This reference has no logo to use')
    data, content_type = _reference_logo_bytes(candidate, workspace)
    if len(data) > design_logo.COMPANY_LOGO_MAX_BYTES:
        # The company-logo cap (the upload route's too): every saved logo can be inlined into a prototype.
        raise ValidationError(design_logo.COMPANY_LOGO_TOO_LARGE)
    key = design_references.upload_key(company_context.new_id('logo'), design_logo.LOGO_EXTENSIONS[content_type],
                                       workspace=workspace)
    get_s3_client().put_object(Bucket=RAW_DATA_BUCKET, Key=key, Body=data, ContentType=content_type)
    logger.info('Design reference logo drafted', extra={'content_type': content_type, 'bytes': len(data)})
    return {'logo_id': key.removeprefix(design_assets.design_prefix(workspace)), 'logo_url': _signed_logo_url(key)}


def _reference_logo_bytes(candidate: dict, workspace: WorkspaceScope | None) -> tuple[bytes, str]:
    """A rendered SVG logo's stored PNG preview in ``workspace``'s scope (never downloaded: its source is an SVG),
    else the download."""
    try:
        if candidate.get('rendered') is True:
            png = design_logo.read_rendered_preview(get_s3_client(), RAW_DATA_BUCKET, candidate.get('preview_key'),
                                                    workspace=workspace)
            return png, design_logo.PNG_TYPE
        return design_logo.fetch_logo(candidate['source_url'])
    except design_logo.LogoPreviewMissing as e:
        raise ConflictError('Refresh the reference to read its logo again') from e
    except design_logo.LogoFetchError as e:
        raise ValidationError(str(e)) from e


def _process_reference_event(event: dict) -> dict:
    """Async worker branch: fetch + summarise one reference, record the outcome, in the scope its event names
    (``workspace_id``, written by ``_start_reference_refresh`` from the resolved membership; none: the deployment's).

    A reference reads with its own scope's design-tool tokens (a workspace's own since part 2b, never the deployment's:
    with none saved, a Figma file or a private repository reads as one the reader cannot open). A repository's SVG or
    large raster logo is handed to the browser with the reference's scope in its event (a workspace's too, since part
    2b), which draws it and stores it there. A reference that is not in the named scope (another's, or a deleted
    workspace's) is skipped."""
    # The workspace's status read rides the role's workspace resolution (its GetItem on voc-workspaces' ``WS#*``).
    return design_references.process_reference_event(_configured_table(), event, _reference_deps,
                                                     workspace_active=design_references.workspace_status_check())


def _reference_deps(workspace: WorkspaceScope | None, kind: object = None) -> design_references.ProcessDeps:
    """The settings worker's collaborators for a reference of ``workspace``'s scope and ``kind`` (see
    ``_process_reference_event``: its scope's own tokens, and the logo render hand-off whose event names the scope).
    The tokens are read, strictly, only for a kind that uses them (``design_references.TOKEN_KINDS``); any other kind
    reads none, so an unreadable token store never stops an upload's refresh. No kind (a caller outside the worker)
    reads them leniently, as the view does."""
    uses_tokens = isinstance(kind, str) and kind in design_references.TOKEN_KINDS
    if kind is None:
        secrets = _design_tokens(workspace)
    else:
        secrets = _design_tokens(workspace, strict=True) if uses_tokens else {}
    return design_references.ProcessDeps(
        s3=get_s3_client(), bucket=RAW_DATA_BUCKET, secrets=secrets,
        summarise=design_references.summarise_text, summarise_image=design_references.summarise_image,
        start_logo_render=_start_logo_render if DESIGN_CAPTURE_FUNCTION else None,
        workspace=workspace,
    )


def _start_logo_render(event: dict) -> bool:
    """Hand a GitHub reference's sanitised SVG logo, or its raster logo over 1 MB, to ``voc-design-capture``
    (async) → whether it started.

    The settings role already may invoke that function (website references); a failure is logged by type
    and the reference gets the "upload a PNG export" note instead (``design_references``).
    """
    try:
        invoke_lambda_async(DESIGN_CAPTURE_FUNCTION, event)
    except Exception as e:  # noqa: BLE001 - the reference stays usable; the caller records the note
        logger.warning(f'Could not start the logo render: {type(e).__name__}')
        return False
    return True


# ============================================
# Dimensions, source profiles and erasure jobs (docs/dimensions.md, docs/source-policies.md)
# ============================================

def _settings_row(key: dict) -> dict:
    return _configured_table().get_item(Key=key, ConsistentRead=True).get('Item') or {}


def _put_config_row(kind: str, deployment_key: dict, scope: WorkspaceScope | None, field: str, value: list,
                    event: dict) -> None:
    """Save a dimensions / source-profiles row (``scope``'s workspace's, the deployment's without one), then bump
    that scope's own config_version (cached reads depend on both; a workspace's save refreshes only its own cached
    reads, shared/data_version.py ``config_version_key``)."""
    table = _configured_table()
    put_config_item(table, kind, deployment_key, scope,
                    {field: value, 'updated_at': now_iso(), 'updated_by': caller_label(event)})
    bump_config_version(table, scope)


def _validated_list(body_field: str, validate) -> list:
    """``validate(body[body_field])`` for an admin PUT; 400 with the validator's message."""
    body = json_object_body(app)
    try:
        return validate(body.get(body_field))
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


def _stored_dimensions_or_500(scope: WorkspaceScope | None = None) -> list[dict]:
    """The dimensions config (``scope``'s workspace's, the deployment's without one) on a write path: a corrupt stored
    row is a 500, never "no dimensions"."""
    try:
        return load_dimensions_config(_configured_table(), scope)
    except ValueError as exc:
        logger.warning('Stored dimensions config is invalid')
        raise ServiceError('The stored dimensions configuration is invalid; save it again first') from exc


@app.get("/settings/dimensions")
@tracer.capture_method
def get_dimensions_route():
    """The built-in plus the configured dimensions — any signed-in user (filters and chips need them): the
    workspace's own with ``X-Workspace-Id`` (any member; only the built-ins until it saves some), the deployment's
    without it."""
    context = request_workspace(app.current_event.raw_event, FAILED_DIMENSIONS_READ)
    item = get_config_item(_configured_table(), DIMENSIONS_KIND, DIMENSIONS_SETTINGS_KEY, optional_scope(context))
    try:
        dimensions = validate_dimensions(item.get('dimensions'))
    except ValueError:
        logger.warning('Stored dimensions config is invalid; answering with the built-in ones only')
        dimensions = []
    return {'dimensions': with_builtin_dimensions(dimensions), 'updated_at': item.get('updated_at')}


@app.put("/settings/dimensions")
@tracer.capture_method
def put_dimensions_route():
    """Replace the dimensions (an admin's: the workspace's with ``X-Workspace-Id``, the deployment's without it).
    Body ``{dimensions}``, validated by ``shared.dimension_config``.

    Built-in dimensions in the body are ignored (never stored); the answer lists them first.
    """
    event = app.current_event.raw_event
    # A write: the caller's role from the table, not the warm cache.
    context = request_workspace(event, FAILED_DIMENSIONS_SAVE, fresh=True)
    require_settings_admin(event, context)
    dimensions = _validated_list('dimensions', validate_dimensions)
    _put_config_row(DIMENSIONS_KIND, DIMENSIONS_SETTINGS_KEY, optional_scope(context), 'dimensions', dimensions, event)
    logger.info('Dimensions saved', extra={'dimensions': len(dimensions)})
    return {'success': True, 'dimensions': with_builtin_dimensions(dimensions)}


@app.get("/settings/sources")
@tracer.capture_method
def get_sources_route():
    """Source profiles: the workspace's own with ``X-Workspace-Id`` (none until it saves some), the deployment's
    without it; in full for their editors (``_sees_full_config``), ``{id, label, restricted}`` for everyone else.

    Every answer also names ``feedback_form_pii`` (7.122.00), the policy a form response gets in this scope (the forms
    source's own profile, else the scope's default), so the form builder's notice reaches everyone who builds a form.
    The profiles and the default are read apart: corrupt profiles answer none, as before; a corrupt default is a 500
    for the editors (never "none saved": their page would offer to save over it) and leaves ``feedback_form_pii`` out
    of everyone else's answer.

    No profile answers a retention window (7.133.00): the windows are the platform's retention defaults, answered by
    ``GET /settings/retention-windows`` (shared/retention_windows_routes.py), so a window a profile still holds before
    the upgrade step strips it is never shown as the one that applies."""
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_SOURCES_READ)
    scope = optional_scope(context)
    item = get_config_item(_configured_table(), SOURCES_KIND, SOURCES_SETTINGS_KEY, scope)
    try:
        profiles = stored_profiles(item)
    except ValueError:
        logger.warning('Stored source profiles are invalid; answering with none')
        profiles = []
    try:
        saved, readable = stored_default_pii(item), True
    except ValueError:
        logger.exception('The stored default PII policy is invalid; ingestion stays closed until an admin saves one')
        saved, readable = None, False
    forms = ({'feedback_form_pii': profile_for(profiles, FEEDBACK_FORM_SOURCE, default_pii=saved,
                                               workspace=scope is not None)['pii']} if readable else {})
    if _sees_full_config(event, context):
        if not readable:
            raise ServiceError(_DEFAULT_UNREADABLE)
        # (8.00.00) ``etag``: the row's version as read, which a save sends back as ``base_etag``
        return {'sources': [_without_window(profile) for profile in profiles], **_default_view(saved, scope), **forms,
                'etag': _sources_etag(item)}
    return {'sources': [{key: p[key] for key in ('id', 'label', 'restricted')} for p in profiles], **forms}


def _without_window(profile: dict) -> dict:
    """``profile`` without its retention window and basis (they are the platform's, shared/retention_defaults.py)."""
    return {key: value for key, value in profile.items() if key not in WINDOW_FIELDS}


def _default_view(saved: str | None, scope: WorkspaceScope | None) -> dict[str, Any]:
    """``{default_pii, default_pii_saved}``: what a source without a profile in ``scope`` gets now (the stored default,
    else the scope's legacy one), and whether an admin (or a new deployment's seed) saved it."""
    return {'default_pii': default_pii_of(saved, workspace=scope is not None), 'default_pii_saved': saved is not None}


#: The audit partition of a change of a scope's default PII policy (a workspace's under ``WS#{ws}#``, through the
#: workspace layer): its writer is this Lambda's role (lib/utils/audit-row-guard.ts).
SOURCE_DEFAULT_AUDIT_PK: Final = 'AUDIT#source_default'
SOURCE_DEFAULT_AUDIT_KIND: Final = 'source_default_pii'
_DEFAULT_CHANGED = 'The default PII policy was changed by someone else meanwhile; reload and save again'
#: (8.00.00) Another save replaced the profiles since this page or this request read them.
_SOURCES_CHANGED = 'The source settings were changed by someone else meanwhile; reload and save again'
_DEFAULT_UNREADABLE = ('The stored default PII policy is invalid; save one (PUT /settings/sources with default_pii) '
                       'to repair it')


def _sources_etag(item: Mapping[str, Any]) -> str:
    """The profiles row's version (shared/config_write_guard.py ``etag`` of its ``updated_at``, which every save sets
    to its own microsecond; a row no save wrote has none): what ``GET`` answers its editors and a save may send back
    as ``base_etag``. Its ``updated_at`` alone, so the version a save answers is the one a read of its row answers
    (the row's numbers read back as decimals)."""
    return config_write_guard.etag({'updated_at': item.get('updated_at')})


@dataclass(frozen=True)
class _StoredSources:
    """``scope``'s profiles row as a save reads it: the ids and policies a save keeps (none when the profiles are
    corrupt: a reserved id is then refused, the safe side), the stored ``default_pii`` as read (any value, a corrupt
    one included: the write's condition and the carry use it exactly) and as a policy (None when absent or corrupt),
    and who set the default (``default_pii_set``, carried exactly while the default is kept). ``profiles``: the stored
    profiles themselves, whose windows a deployment's save carries until the upgrade step strips them (7.133.00)."""

    profiles: list[dict[str, Any]]
    ids: frozenset[str]
    pii: dict[str, str]
    raw_default: Any
    default: str | None
    default_set: Any
    #: (8.00.00) The row's ``updated_at`` as read (None: no row, or one no save wrote: a seed) and its version
    #: (``_sources_etag``): the write is conditional on the first, a ``base_etag`` compared with the second.
    updated_at: Any
    etag: str


def _stored_sources(scope: WorkspaceScope | None) -> _StoredSources:
    item = get_config_item(_configured_table(), SOURCES_KIND, SOURCES_SETTINGS_KEY, scope)
    try:
        profiles = stored_profiles(item)
    except ValueError:
        logger.warning('Stored source profiles are invalid; keeping no reserved id on save')
        profiles = []
    raw_default = item.get('default_pii')
    try:
        default = stored_default_pii(item)
    except ValueError:
        logger.warning('The stored default PII policy is invalid; a save without one keeps it')
        default = None
    return _StoredSources(profiles, frozenset(p['id'] for p in profiles), {p['id']: p['pii'] for p in profiles},
                          raw_default, default, item.get('default_pii_set'), item.get('updated_at'),
                          _sources_etag(item))


def _requested_default_pii(body: Mapping[str, Any]) -> str | None:
    """The body's ``default_pii``: None when absent (the stored value is kept), else one of ``PII_POLICIES`` (400)."""
    if 'default_pii' not in body:
        return None
    value = body['default_pii']
    if not isinstance(value, str) or value not in PII_POLICIES:
        raise ValidationError(f'default_pii must be one of {", ".join(PII_POLICIES)}')
    return value


#: The body's optional ``default_pii_read``: the default the page read (None: none saved), sent with ``default_pii``.
_READ_FIELD: Final = 'default_pii_read'


def _stale_read(body: Mapping[str, Any], raw_default: Any) -> bool:
    """Whether the page sent the default it read and that is no longer the stored one (400 on a bad value). Without
    the field (a script's call) nothing is stale: the write's own condition still guards the read-to-write window."""
    if _READ_FIELD not in body:
        return False
    read = body[_READ_FIELD]
    if read is not None and (not isinstance(read, str) or read not in PII_POLICIES):
        raise ValidationError(f'{_READ_FIELD} must be null or one of {", ".join(PII_POLICIES)}')
    return read != raw_default


def _default_condition(raw_default: Any) -> dict[str, Any]:
    """The write's condition: the stored default is still the one read (absent, or the same value)."""
    if raw_default is None:
        return {'ConditionExpression': 'attribute_not_exists(default_pii)'}
    return {'ConditionExpression': 'default_pii = :read', 'ExpressionAttributeValues': {':read': raw_default}}


def _row_condition(stored: _StoredSources) -> dict[str, Any]:
    """The write's whole condition (8.00.00): the default as read (``_default_condition``) and the row unchanged since
    the read, by its ``updated_at`` (absent stays absent), so a save made meanwhile is a 409, never replaced whole."""
    default = _default_condition(stored.raw_default)
    values = dict(default.get('ExpressionAttributeValues', {}))
    if stored.updated_at is None:
        row = 'attribute_not_exists(updated_at)'
    else:
        row, values[':read_at'] = 'updated_at = :read_at', stored.updated_at
    condition: dict[str, Any] = {'ConditionExpression': f'({default["ConditionExpression"]}) AND {row}'}
    if values:
        condition['ExpressionAttributeValues'] = values
    return condition


def _audit_row(scope: WorkspaceScope | None, before: Any, after: str, event: dict, now: str) -> dict[str, Any]:
    """The audit row of a change of the default: policies, the actor's ``{sub, kind}`` and the time; never an email."""
    row: dict[str, Any] = {
        'pk': scoped_pk(scope, SOURCE_DEFAULT_AUDIT_PK), 'sk': f'{now}#{uuid.uuid4().hex}',
        'kind': SOURCE_DEFAULT_AUDIT_KIND, 'from': before if isinstance(before, str) else None, 'to': after,
        'effective_from': now, 'by': actor_from_event(event), 'at': now,
    }
    if scope is not None:
        row['workspace'] = scope.ws
    return row


def _conflict(scope: WorkspaceScope | None, read_default: Any) -> ConflictError:
    """The 409 of a save whose row changed since its read, saying what changed (8.00.00 review): the default PII
    policy when the stored one is no longer the one read, else the profiles (another admin's save)."""
    changed = _stored_sources(scope).raw_default != read_default
    return ConflictError(_DEFAULT_CHANGED if changed else _SOURCES_CHANGED)


def _write_sources_row(scope: WorkspaceScope | None, item: dict[str, Any], stored: _StoredSources,
                       audit: dict[str, Any] | None) -> None:
    """Put ``item`` (the scope's whole profiles row) on the read's condition (``_row_condition``); with ``audit``, in
    one transaction with that audit row, put only if new. A failed condition on the row is the 409 (``_conflict``)."""
    condition = _row_condition(stored)
    table = _configured_table()
    try:
        if audit is None:
            if scope is None:
                table.put_item(Item=item, **condition)
            else:
                ws_table(scope, table).put_item(item, **condition)
            return
        transact(table, [{'Put': {'Item': item, **condition}},
                         {'Put': {'Item': audit, 'ConditionExpression': 'attribute_not_exists(pk)'}}],
                 workspace=scope)
    except ClientError as error:
        if is_conditional_check_failure(error) or cancelled_by_condition(error, 0):
            raise _conflict(scope, stored.raw_default) from error
        raise


@app.put("/settings/sources")
@tracer.capture_method
def put_sources_route():
    """Replace the source profiles (an admin's: the workspace's with ``X-Workspace-Id``, the deployment's without
    it). ``dimension_defaults`` must name configured dimensions/values (the same scope's). A workspace's profile sets
    no retention window and no Radar brand (400, shared/source_profiles.py ``workspace_profiles_problem``): the
    platform's window binds every item, and a workspace names a Radar brand on its sources, never on a profile.

    ``default_pii`` (7.122.00, optional): what the scope's sources without a profile get, one of ``PII_POLICIES``
    (400 otherwise); absent, the stored value is kept exactly (absent stays absent). With it, ``default_pii_read``
    (optional, the app always sends it): the default the page read, null when none was saved; another one stored
    since is a 409, so a stale page never puts its old choice over a newer one. A profile sent without ``pii`` keeps
    its stored policy, or, new, starts at the scope's default once saved, else ``redact``. The row is written
    conditional on the stored default as read (409 when another save changed it meanwhile); a change of the default
    writes its audit row (``SOURCE_DEFAULT_AUDIT_PK``) in the same transaction and its ``default_pii_set`` ({by, at})
    on the row; a save that keeps the default carries ``default_pii_set`` exactly (a new deployment's seed's included).

    (8.00.00) The list is replaced whole, so a save never goes over another made since its read: the row is written
    conditional on its ``updated_at`` as read too (409 otherwise), and ``base_etag`` (optional, the app always sends
    it: the ``etag`` its ``GET`` answered) refuses a page that read the row before another save (409). The answer names
    the row's new ``etag``.

    The deployment's profiles set no window either since 7.133.00 (400, ``window_fields_problem``): the windows are
    the platform's retention defaults, set through ``PUT /settings/retention-windows``. Until the upgrade step has
    stripped the windows from the deployment's stored profiles, this save keeps each stored window on its profile
    (shared/retention_defaults.py ``carried_windows``), for the older code that still reads them there. A save that
    lands in the instant between reading the row and the step's strip puts that copy back after the strip: no reader
    takes it, and the step's next run names it (``windows_in_profiles``) until the next save drops it."""
    event = app.current_event.raw_event
    # A write: the caller's role from the table, not the warm cache.
    context = request_workspace(event, FAILED_SOURCES_SAVE, fresh=True)
    require_settings_admin(event, context)
    scope = optional_scope(context)
    body = json_object_body(app)
    # Checked on the list as sent: normalising drops a legal basis or Radar domains sent without their field.
    sent = body.get('sources')
    problem = workspace_profiles_problem(sent) if scope is not None else window_fields_problem(sent)
    if problem is not None:
        raise ValidationError(problem)
    requested = _requested_default_pii(body)
    base = config_write_guard.base_etag(body)
    dimensions = _stored_dimensions_or_500(scope)
    stored = _stored_sources(scope)
    if requested is not None and _stale_read(body, stored.raw_default):
        raise ConflictError(_DEFAULT_CHANGED)
    if base is not None and base != stored.etag:
        raise ConflictError(_SOURCES_CHANGED)
    saved = requested or stored.default
    sources = [_without_window(profile) for profile in _validated_list('sources', lambda value: validate_source_profiles(
        value, dimensions, stored.ids, stored_pii=stored.pii, new_pii=saved or PII_REDACT))]
    # The deployment's row keeps each stored window for the older code until the upgrade step strips them (7.133.00).
    written = sources if scope is not None else carried_windows(sources, stored.profiles, read_row(_configured_table()))
    now = now_iso()
    # A change of the default, and only a change, is audited, and names its setter on the row.
    audit = (_audit_row(scope, stored.raw_default, requested, event, now)
             if requested is not None and requested != stored.raw_default else None)
    changed = audit is not None
    kept = stored.raw_default if requested is None else requested
    setter = {'by': audit['by'], 'at': now} if audit is not None else stored.default_set
    item = {**config_key(SOURCES_KIND, SOURCES_SETTINGS_KEY, scope),
            'sources': written, 'updated_at': now, 'updated_by': caller_label(event),
            **({} if kept is None else {'default_pii': kept}),
            **({} if setter is None else {'default_pii_set': setter})}
    _write_sources_row(scope, item, stored, audit)
    bump_config_version(_configured_table(), scope)
    clear_source_profiles_cache()
    logger.info('Source profiles saved', extra={'sources': len(sources), 'default_pii_changed': changed})
    if kept is not None and saved is None:
        # A corrupt stored default, kept as it was (ingestion stays closed): never answered as "none saved".
        return {'success': True, 'sources': sources, 'etag': _sources_etag(item)}
    # The forms' policy as saved, as GET answers it: the page caches this answer for the form builder's notice too.
    forms = profile_for(sources, FEEDBACK_FORM_SOURCE, default_pii=saved, workspace=scope is not None)['pii']
    return {'success': True, 'sources': sources, **_default_view(saved, scope), 'feedback_form_pii': forms,
            'etag': _sources_etag(item)}


# Email inbox (docs/email-intake.md). The deploy flags reach this Lambda as env vars; an
# empty INBOUND_EMAIL_DOMAIN means the inbox is not deployed.
INBOUND_EMAIL_DOMAIN = os.environ.get('INBOUND_EMAIL_DOMAIN', '').strip().lower()
INBOUND_EMAIL_RULE_SET = os.environ.get('INBOUND_EMAIL_RULE_SET', '')
INBOUND_EMAIL_RULE_SET_OWNED = os.environ.get('INBOUND_EMAIL_RULE_SET_OWNED', '') == '1'


# ── The email inbox: a workspace's behind the projects seam (E1, docs/multi-workspace.md "Email intake per workspace")
# Its three routes take their scope from the projects seam (``project_scope``: the deployment while ``RESOLVE`` is off,
# exactly as before). In a workspace its own admins act for themselves: the workspace's caps and counters (its own
# rows), its source profile's PII policy, and one address, ``{slug}@<domain>``, which they turn on
# (``address_enabled``): turning it on claims the slug (``workspace_routing.claim_inbox``, a routing row in
# voc-aggregates, as a room vote's: never one another workspace holds, never a reserved local part), turning it off
# releases it. The email intake worker routes by that claim (E2).

#: The routes that act in the request's workspace once the seam resolves it (pinned by
#: api/test/test_email_inbox_workspace.py against the app's routes).
INBOX_ROUTES: Final = frozenset({
    ('GET', '/settings/email-inbox'), ('PUT', '/settings/email-inbox'),
    ('POST', '/settings/email-inbox/feedback-type-dimension'),
})


def _inbox_scope(event: dict) -> ProjectScope:
    """The scope an email-inbox route acts in (the projects seam's, its role read fresh: a warm context filled by
    another route's entry is never this route's; the one 404 for a workspace the caller may not enter). Only a route
    of ``INBOX_ROUTES`` may take it."""
    _require_listed(INBOX_ROUTES, 'email inbox')
    return project_scope(event, fresh=True)


def _inbox_pii(table: Any, scope: WorkspaceScope | None) -> tuple[dict, bool]:
    """The email source's PII policy in ``scope`` (its stored profile, else the built-in redact or the scope's stricter
    default), and whether a profile is stored."""
    settings = load_source_settings(table, scope)
    stored = next((p for p in settings.profiles if p['id'] == inbox.EMAIL_INTAKE_SOURCE), None)
    # Without a profile: its built-in redact, or the default when stricter (shared/source_profiles.py).
    return (stored or profile_for([], inbox.EMAIL_INTAKE_SOURCE, default_pii=settings.default_pii))['pii'], stored is not None


def _inbox_view(scope: ProjectScope = DEPLOYMENT) -> dict:
    table = _configured_table()
    day = inbox.today()
    if scope.workspace is None:
        caps_row = _settings_row(inbox.CONFIG_KEY)
        stats_row = _settings_row(inbox.stats_key(day))
        addresses = inbox.inbox_addresses(INBOUND_EMAIL_DOMAIN)
        extra: dict[str, Any] = {'rule_set': INBOUND_EMAIL_RULE_SET or None,
                                 'rule_set_needs_activation': bool(INBOUND_EMAIL_DOMAIN) and INBOUND_EMAIL_RULE_SET_OWNED}
    else:
        ws = scope.workspace.ws
        caps_row = _settings_row(inbox.workspace_config_key(ws))
        stats_row = _settings_row(inbox.workspace_stats_key(ws, day))
        slug = scope.context.slug if scope.context else ''
        address = inbox.workspace_address(slug, INBOUND_EMAIL_DOMAIN)
        on = _address_on(table, caps_row, slug, ws)
        addresses = [address] if on and address else []
        # (the receiving rule set is the deployment's: a workspace's admins never see or activate it)
        extra = {'address': address, 'address_enabled': on, 'rule_set': None, 'rule_set_needs_activation': False}
    pii, configured = _inbox_pii(table, scope.workspace)
    return {
        'enabled': bool(INBOUND_EMAIL_DOMAIN),
        'domain': INBOUND_EMAIL_DOMAIN or None,
        'addresses': addresses,
        **extra,
        'caps': inbox.caps_from_row(caps_row),
        'defaults': dict(inbox.DEFAULT_CAPS),
        'today': inbox.stats_view(day, stats_row),
        'pii': pii,
        'profile_configured': configured,
        # Built in since 5.45 (shared.feedback_types): always present.
        'feedback_type_dimension': True,
        'updated_at': caps_row.get('updated_at'),
    }


def _address_on(table: Any, caps_row: dict, slug: str, ws: str) -> bool:
    """A workspace's address is on only when its row says so and the claim names it: both, as the worker routes (E2),
    the page shows and a save that leaves ``address_enabled`` out keeps; off while the inbox is not deployed (no
    address to answer, and a caps-only save then never asks for one: E1's commit review)."""
    return (bool(INBOUND_EMAIL_DOMAIN) and caps_row.get(inbox.ADDRESS_ENABLED) is True and bool(slug)
            and claimed_by(table, slug) == ws)


def _wanted_address(body: dict, current: bool) -> bool:
    """``address_enabled`` as asked (``current`` when left out); a 400 for anything but a boolean."""
    wanted = body.get(inbox.ADDRESS_ENABLED, current)
    if not isinstance(wanted, bool):
        raise ValidationError(f'{inbox.ADDRESS_ENABLED} must be true or false')
    return wanted


def _address_slug(scope: ProjectScope) -> tuple[WorkspaceScope, str]:
    """The workspace and its slug (from its ``META``, as the request resolved it): a 500 when either is missing."""
    slug = scope.context.slug if scope.context else ''
    if scope.workspace is None or not slug:
        raise ServiceError("The workspace's address cannot be read")
    return scope.workspace, slug


def _claim_address(scope: ProjectScope) -> tuple[WorkspaceScope, str, bool]:
    """Claim ``scope``'s address before its row says it is on (and whether this call wrote the claim): a 409
    ``inbox_not_deployed``, ``inbox_address_reserved`` or ``inbox_address_taken`` before anything is written."""
    workspace, slug = _address_slug(scope)
    if not INBOUND_EMAIL_DOMAIN:
        raise ConflictError('The email inbox is not deployed here, so no address can be turned on.',
                            code='inbox_not_deployed')
    address = inbox.workspace_address(slug, INBOUND_EMAIL_DOMAIN)
    if inbox.is_reserved_local_part(slug):
        # (a slug never changes, so the admins cannot fix it themselves: they are told who can)
        raise ConflictError(f'{address} is reserved for the platform, so this workspace\'s inbox cannot use it: a '
                            'workspace\'s address is its slug, which never changes.', code='inbox_address_reserved')
    claimed = claim_inbox(_configured_table(), slug, workspace)
    if claimed is None:
        raise ConflictError(f'{address} is already in use.', code='inbox_address_taken')
    return workspace, slug, claimed == CLAIMED


@app.get("/settings/email-inbox")
@tracer.capture_method
def get_email_inbox_route():
    """The inbox: deployed or not, its addresses, caps, today's counters (admin: in a workspace, its admins, its
    own)."""
    event = app.current_event.raw_event
    scope = _inbox_scope(event)
    require_settings_admin(event, scope.context)
    return _inbox_view(scope)


@app.put("/settings/email-inbox")
@tracer.capture_method
def put_email_inbox_route():
    """Set the caps ``{daily_cap, sender_daily_cap, daily_model_calls}`` (admin); in a workspace, its admins, its own
    caps, and ``address_enabled`` turns its address on or off."""
    event = app.current_event.raw_event
    scope = _inbox_scope(event)
    require_settings_admin(event, scope.context)
    body = json_object_body(app)
    try:
        caps = inbox.validate_caps(body)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    by = caller_label(event)
    if scope.workspace is None:
        _configured_table().put_item(Item={**inbox.CONFIG_KEY, **caps, 'updated_at': now_iso(), 'updated_by': by})
    else:
        _save_workspace_inbox(scope, body, caps, by)
    logger.info('Email inbox caps saved', extra=caps)
    return {'success': True, **_inbox_view(scope)}


def _save_workspace_inbox(scope: ProjectScope, body: dict, caps: dict, by: str) -> None:
    """A workspace's caps and address, the claim kept in step with the row: turning it on claims first and releases
    the claim it wrote again when the row cannot be written; with it off the row is written, then any claim of this
    workspace's is released, every time (a claim left by a failed write or a concurrent save goes with the next save
    that leaves it off)."""
    ws = scope.workspace.ws if scope.workspace else ''
    key = inbox.workspace_config_key(ws)
    slug = scope.context.slug if scope.context else ''
    # (left out, it stays as the page shows it: a row saying on without its claim is off, never claimed again)
    wanted = _wanted_address(body, inbox.ADDRESS_ENABLED not in body
                             and _address_on(_configured_table(), _settings_row(key), slug, ws))
    item = {**key, **caps, inbox.ADDRESS_ENABLED: wanted, 'updated_at': now_iso(), 'updated_by': by}
    if not wanted:
        _configured_table().put_item(Item=item)
        if scope.context and scope.context.slug and scope.workspace:
            release_inbox(_configured_table(), scope.context.slug, scope.workspace)
        return
    workspace, slug, created = _claim_address(scope)
    try:
        _configured_table().put_item(Item=item)
    except Exception:
        # (only a claim this save wrote: an address already on keeps its claim when a caps save fails)
        if created:
            release_inbox(_configured_table(), slug, workspace)
        raise


@app.post("/settings/email-inbox/feedback-type-dimension")
@tracer.capture_method
def create_feedback_type_dimension_route():
    """Kept for older SPAs: ``feedback_type`` is built in since 5.45, so nothing is ever created (admin: in a
    workspace, its admins, its own dimensions)."""
    event = app.current_event.raw_event
    scope = _inbox_scope(event)
    require_settings_admin(event, scope.context)
    return {'success': True, 'created': False, 'dimensions': _stored_dimensions_or_500(scope.workspace)}


MAX_ERASURE_VALUE_CHARS = 1_000
MAX_LISTED_ERASURE_JOBS = 20
ERASURE_VIEW_FIELDS = (
    'job_id', 'status', 'field', 'source', 'value_hash', 'legal_basis', 'deleted_items', 'deleted_objects',
    # 7.538.00: the erasure the job runs (its own id, or the failed job's a restart continues).
    'erasure_id',
    'started_by', 'created_at', 'finished_at', 'error', 'phase', 'progress_at',
    # 7.332.00: a running job waiting for the migration lock (`migration_lock`, on the row since 7.316.00:
    # jobs/retention/runs.py `note_waiting`).
    'waiting_for',
    # 8.00.00 (FX5): when the worker claimed it (the panel's "started"), and, while its exports phase waits for its
    # last sweep, until when (jobs/retention/runs.py `note_exports_wait`).
    'started_at', 'waiting_until',
    # The one workspace a job erases in (shared/erasure_scope.py), on its row only when it names one.
    'workspace_id',
    # 7.48.00 (3g-d): whether the deployment's erasure by email without a source walked the deployment's own projects,
    # and how it found their rows (`registry` or `scan`; jobs/retention/runs.py `deployment_fields`), on its row only.
    'deployment_projects_walked', 'deployment_rows_found',
    # 7.98.00 (3g-pin): whether that walk began under 7.98.00 and so reached every prototype pin (`pins_walked`).
    'pins_walked',
    # 7.72.00 (3g2): whether an erasure by email without a source (the deployment's or a workspace's own) looked the
    # address up in voc-participants and erased whom it found (jobs/retention/runs.py `participant_fields`); the people
    # it erased are the optional counter `participants_erased`; `participants_complete`: walked, nobody refused
    # (`participants_not_erased` 0), no guard's index row left holding the address (`participant_index_rows_kept` 0)
    # and, since 7.72.03, no malformed guard, index or saved row skipped (`participant_guards_malformed` 0), the field
    # the rerun rule reads.
    'participants_walked', 'participants_complete',
    # 8.00.00: an admin's resolution of a participants part the worker could not finish (`{by, at, reason}`,
    # shared/erasure_resolution.py); `participants_complete` stays false beside it.
    'participants_resolution',
    # 7.84.00 (3g3-b, with the engineering agents): whether the deployment's erasure by email without a source walked
    # the engineering agents' memory (jobs/retention/runs.py `agent_memory_fields`) and left no account holding the
    # address unverified (`agent_memory_accounts_not_erased` 0): `agent_memory_complete`, the field its rerun rule reads.
    'agent_memory_walked', 'agent_memory_complete',
    # 7.170.00: whether an erasure by email without a source (the deployment's or a workspace's own) walked the
    # prioritization boards' ballots (jobs/retention/runs.py `board_ballots_fields`) and left no account holding the
    # address unverified (`board_ballots_accounts_not_erased` 0): `board_ballots_complete`, the field its rerun rule reads.
    'board_ballots_walked', 'board_ballots_complete',
    # 7.526.00: whether that walk's engineering runs part ended with no run under way naming the person
    # (`engineering_runs_under_way` 0): `engineering_runs_complete`, the field its own rerun rule reads.
    'engineering_runs_complete',
    # 7.93.00 (3g-d2): the run's review registries check (`complete`, `not_backfilled`, `incomplete`), and whether it
    # owed its deployment lineage marks (with why, and what happens next) or replayed what an earlier run owed
    # (jobs/retention/registries.py `fields`).
    'review_registries', 'lineage_owed', 'incomplete_reason', 'lineage_owed_replayed',
    # 7.97.00 (3g-ui): why, as a code the web app translates, and the run's mode (shared/lineage_owed.py; a row
    # written before 7.97.00 gets its code from `_owed_code`).
    'lineage_owed_reason', 'lineage_owed_mode',
)
# The erasure routes' workspace (shared/erasure_scope.py): read afresh per request, members only (no platform-admin
# entry, so nothing is written to voc-workspaces).
_erasure_workspace = RequestWorkspace(confirm_platform_admin=no_platform_admin_entry)


def _count(value: Any) -> int:
    """A counter of a job row as the view shows it: a whole number 0 or more, anything else 0 (a row in another shape
    never fails the list). A bool is no count, though Python makes it an int."""
    if isinstance(value, bool):
        return 0
    try:
        number = int(value or 0)
    except (TypeError, ValueError, OverflowError):
        return 0
    return max(number, 0)


def _owed_code(item: Mapping[str, Any]) -> str | None:
    """An owing row's code: the one it holds when it is known, else (a row written by 7.93.00 or 7.94.00) derived from
    its words and its registries check as the worker derives it, so an owe that could not be recorded reads
    ``owe_failed``; None for a row that owes nothing."""
    if item.get('lineage_owed') is not True:
        return None
    held = item.get(lineage_owed.OWED_REASON)
    if held in lineage_owed.OWED_CODES:
        return str(held)
    return lineage_owed.owed_code(item.get('incomplete_reason'), item.get('review_registries'))


SOURCE_SCOPED_ERASURE_FIELDS: Final = frozenset({'source_id', 'csv_row_id'})


@dataclass(frozen=True)
class ErasureRequest:
    """A validated ``POST /settings/erasure`` body (the value is never echoed or stored)."""

    field: str
    value: str
    source: str | None
    legal_basis: str
    #: (review cdk-02) ``participant``: a participant's erasure by id, started through this route by the engagement
    #: API as its caller (shared/participant_supports.py); the boards erasure of an address only. Kept on the row.
    origin: str | None = None


def _erasure_request(body: dict, context: WorkspaceContext | None) -> ErasureRequest:
    """The request from a POST body, or 400. ``legal_basis`` is required (shared/legal_basis.py)."""
    try:
        legal_basis = required_legal_basis(body.get('legal_basis'))
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    field, value, source = _erasure_target(body, context)
    origin = body.get('origin')
    if origin is not None and (origin != PARTICIPANT_ORIGIN or not is_participant_erasure(field, source)):
        raise ValidationError(f"origin may only be '{PARTICIPANT_ORIGIN}', on an erasure by email in feature_requests")
    return ErasureRequest(field, value, source, legal_basis, origin)


def _erasure_target(body: dict, context: WorkspaceContext | None) -> tuple[str, str, str | None]:
    """``(field, value, source)`` from a POST body, or 400."""
    field = body.get('field')
    if field not in REQUEST_FIELDS:
        raise ValidationError(f"field must be one of: {', '.join(REQUEST_FIELDS)}")
    value = body.get('value')
    if not isinstance(value, str) or not value.strip() or len(value) > MAX_ERASURE_VALUE_CHARS:
        raise ValidationError(f'value must be a non-empty string of at most {MAX_ERASURE_VALUE_CHARS} characters')
    source = body.get('source')
    if source is not None and (not isinstance(source, str) or not SOURCE_ID_RE.match(source)):
        raise ValidationError('source must be a source id')
    # An item id or CSV row id is only unique WITHIN a source: erasing it across
    # every source could delete another source's unrelated item.
    if field in SOURCE_SCOPED_ERASURE_FIELDS and not source:
        raise ValidationError(f'source is required when field is {field}')
    if field == SOURCE_FIELD:
        source_value, source_id = _whole_source_request(body, value.strip(), source, context)
        return field, source_value, source_id
    if field == BALLOT_FIELD:
        # (8.00.00, G85) a room vote's ballot id, as the vote page shows it: the boards' room ballots only, no source
        if source is not None or not ROOM_BALLOT_ID_RE.fullmatch(value.strip().lower()):
            raise ValidationError('ballot_id must be the 32-character id the vote page shows, with no source')
        return field, value.strip().lower(), None
    return field, value.strip(), source


def _profile_ids(scope: WorkspaceScope | None) -> list[str]:
    """The ids of ``scope``'s stored source profiles (the deployment's for none); invalid stored profiles list none."""
    try:
        return [profile['id'] for profile in load_source_profiles(_configured_table(), scope)]
    except ValueError:
        logger.warning('Stored source profiles are invalid; listing counted sources only')
        return []


def _erasable_sources(context: WorkspaceContext | None = None) -> list[str]:
    """The source ids a whole-source erasure may name (shared/source_erasure.py): the deployment's, or, inside a
    workspace (default's since 7.475.00, any other's since 7.615.00), its own profiles and counted sources."""
    scope = scope_of(context) if context is not None else None
    return known_sources(_configured_table(), _profile_ids(scope), scope)


def _listed_profile_ids(scope: WorkspaceScope | None) -> list[str] | None:
    """``scope``'s profile ids for ``GET /settings/erasure``'s two lists, read once (7.613.00's review); ``None`` when
    the read fails, logged by the error's type, never its message (which can quote a key)."""
    try:
        return _profile_ids(scope)
    except (ClientError, BotoCoreError) as error:
        logger.warning('Source profiles not read', extra={'error_type': type(error).__name__})
        return None


def _listed_person_sources(scope: WorkspaceScope | None, profile_ids: list[str] | None) -> list[str]:
    """``GET /settings/erasure``'s ``person_sources`` (7.613.00): the scope's profiles (``profile_ids``, read once by
    the route) and counted sources, in every workspace. A failed store read lists less and never fails the route, whose
    jobs (waiting and failed ones included) still answer: unread profiles list none, a failed read of the counted
    sources lists the profiles' ids, logged by the error's type."""
    if profile_ids is None:
        return []
    try:
        return known_sources(_configured_table(), profile_ids, scope)
    except (ClientError, BotoCoreError) as error:
        logger.warning('Counted sources not read; listing the source profiles only',
                       extra={'error_type': type(error).__name__})
        return sorted(set(profile_ids))


def _whole_source_request(body: dict, value: str, source: str | None,
                          context: WorkspaceContext | None) -> tuple[str, str]:
    """``(value, source)`` of a whole-source erasure: confirmed, known where it is asked (the deployment's sources,
    or a workspace's own: default's since 7.475.00, any other's since 7.615.00), and, deployment-wide, not already
    being erased (a workspace's own job takes its one-live-erasure lock instead: shared/erasure_scope.py
    ``put_job_row``)."""
    if not SOURCE_ID_RE.match(value):
        raise ValidationError('value must be a source id when field is source')
    if source is not None and source != value:
        raise ValidationError('source must equal value when field is source')
    if body.get('confirm') != value:
        raise ValidationError('confirm must repeat the source id')
    if value not in _erasable_sources(context):
        raise ValidationError('Unknown source')
    if context is None and blocking_job(_configured_table(), value, datetime.now(UTC)) is not None:
        raise ConflictError('An erasure of this source is already running')
    return value, value


def erasure_job_view(item: dict) -> dict:
    """The API's erasure ``Job`` (no keys; the erased value is never stored, only its hash)."""
    view = {field: item.get(field) for field in ERASURE_VIEW_FIELDS if item.get(field) is not None}
    for counter in ERASURE_JOB_COUNTERS:
        view[counter] = _count(item.get(counter))
    # An erasure by email's de-identified board rows and workspace membership rows, and how many of the deleted items
    # were a workspace's (shared/retention.py): on the job row only once above 0, so shown only then.
    for counter in ERASURE_OPTIONAL_COUNTERS:
        if counted := _count(item.get(counter)):
            view[counter] = counted
    # The keys the job kept for review (whole-file uploads that hold erased rows AND others, an import's originals
    # folders, the product documents that hold the address) and, since 7.97.00 (3g-ui), those it could not judge:
    # keys only, never content, each list with its `more` (the job keeps at most 200 keys a list, no count past them).
    # (7.582.00's landing review) And the live child runs that held a reached engineering run: run ids only.
    for name in ('files_needing_review', 'files_not_checked', 'engineering_runs_holding'):
        listed = item.get(name)
        if isinstance(listed, dict):
            keys = listed.get('keys')
            view[name] = {
                'count': _count(listed.get('count')),
                # A list of strings only, as the web app reads it (a key in another shape is dropped, never split).
                'keys': [key for key in keys if isinstance(key, str)] if isinstance(keys, list) else [],
                'more': listed.get('more') is True,
            }
    code = _owed_code(item)
    if code is not None:
        view[lineage_owed.OWED_REASON] = code
    # (8.00.00, G80) A queued or running job that has not moved for an hour stopped (its invocation died, its hand-over
    # was dropped past the worker's maxEventAge): shown failed, with why, as an export is (shared/erasure_jobs.py).
    if job_stalled(item, datetime.now(UTC)):
        view.update(status='failed', error=stalled_error(item))
    return view


def _restart_source(field: object, source: object) -> str | None:
    """(7.548.00) The source as a restart's lookup reads it: none, or the one named; an erasure that reaches the
    boards (shared/feature_requests_raw.py ``erasure_reaches_boards``, the worker's rule too) reads as unlimited, since
    any such erasure re-keys the boards' +1s and so must share their secret."""
    named = source if isinstance(source, str) and source else None
    return None if erasure_reaches_boards(field, named) else named


def _restart_hash(field: str, value: str) -> str:
    """(7.550.00) The value's hash as a restart's lookup compares it: an email's lower-cased, the spelling the erasure
    matches beside the value as typed (shared/retention.py ``erase_filter``: ``strip().lower()``; never ``casefold``,
    which would make one erasure of addresses ``lower`` keeps apart, ß and ss among them); any other value's as typed."""
    return sha256_hex(value.lower() if field == 'email' else value)


def _continued_erasure(request: ErasureRequest, context: WorkspaceContext | None) -> str | None:
    """(7.538.00) The erasure a restart continues: when the newest job of the same erasure (value hash, field and
    source, as ``_restart_hash`` and ``_restart_source`` read them) in the request's scope failed (or, 8.00.00, G80,
    stalled: ``erasure_job_view`` shows it failed), its ``erasure_id`` (a row from before 7.538.00 has none: its own job id);
    None otherwise (none of the newest ``MAX_LISTED_ERASURE_JOBS``, or one completed, queued or running), so the new
    job is an erasure of its own. The list's one Query of the scope's own partition (shared/erasure_scope.py
    ``listed_jobs``)."""
    lowered = _restart_hash(request.field, request.value)
    # A row from before 7.550.00 has no restart_hash: its value_hash, of the value as typed then, matches this value as
    # typed now, or lower-cased.
    hashes = {lowered, sha256_hex(request.value)}
    source = _restart_source(request.field, request.source)
    for job in listed_jobs(_configured_table(), context, MAX_LISTED_ERASURE_JOBS):
        restart_hash = job.get('restart_hash')
        same_value = restart_hash == lowered if restart_hash is not None else job.get('value_hash') in hashes
        if not same_value or (job.get('field'), _restart_source(job.get('field'), job.get('source'))) != (
                request.field, source):
            continue
        if job.get('status') != 'failed' and not job_stalled(job, datetime.now(UTC)):
            return None
        carried = job.get('erasure_id') or job.get('job_id')
        return carried if isinstance(carried, str) and ERASURE_ID_RE.match(carried) else None
    return None


def _new_erasure_job(request: ErasureRequest, event: dict, context: WorkspaceContext | None) -> dict:
    now = datetime.now(UTC)
    job_id = f'{ERASURE_JOB_PREFIX}{int(now.timestamp() * 1000):012x}'
    value_hash = sha256_hex(request.value)
    item = {
        'pk': ERASURE_JOB_PK, 'sk': job_id, 'job_id': job_id, 'status': 'queued', 'field': request.field,
        'value_hash': value_hash, 'legal_basis': request.legal_basis, 'deleted_items': 0,
        'deleted_objects': 0, 'started_by': caller_label(event), 'created_at': now.isoformat(),
        # 7.538.00: the erasure this job runs, kept by a restart (``_continued_erasure``), else this job's own id.
        'erasure_id': _continued_erasure(request, context) or job_id,
        # 7.550.00: the value's hash as a restart's lookup compares it (an email's lower-cased); never in the view or an export.
        'restart_hash': _restart_hash(request.field, request.value),
    }
    # Who to tell when the job ends (shared/job_notices.py); never in the job view (ERASURE_VIEW_FIELDS).
    starter_sub = get_caller_subject(event)
    if starter_sub:
        item['started_by_sub'] = starter_sub
    if request.source:
        item['source'] = request.source
    if request.origin:
        item['origin'] = request.origin
    # The workspace the job erases in: the request's resolved membership only, never the body (shared/erasure_scope.py).
    item = scoped_job_row(item, context, _configured_table())
    if request.field == SOURCE_FIELD and context is None:
        # Closes the race the live-job check leaves open (shared/source_erasure.py). A workspace's own job holds its
        # one-live-erasure lock instead (``put_job_row``).
        try:
            acquire_source_lock(_configured_table(), request.value, job_id, now)
        except SourceLocked as exc:
            raise ConflictError('An erasure of this source is already running') from exc
    try:
        # In a workspace: its own job partition and its one-live-erasure lock (409, shared/erasure_scope.py).
        put_job_row(_configured_table(), item, context, now)
    except ClientError as exc:
        _release_erasure_lock(item)
        if _error_code(exc) == 'ConditionalCheckFailedException':
            raise ConflictError('An erasure job was started at the same moment; retry') from exc
        raise
    return item


def _release_erasure_lock(job: dict) -> None:
    """Free a whole-source job's lock when the job never reaches the worker.

    Best effort on an error path: a failed release must not hide the original
    error, and an unreleased lock goes stale after ``STALE_AFTER`` anyway.
    """
    if job.get('field') != SOURCE_FIELD or job.get(WORKSPACE_FIELD):
        return
    try:
        release_source_lock(_configured_table(), str(job.get('source')), job['job_id'], datetime.now(UTC))
    except ClientError as exc:
        logger.warning('Could not release the source erasure lock', extra={'error_type': type(exc).__name__})


#: The answer to a deployment erasure by a field that stays the deployment's, after the move (the route split,
#: 7.566.00): the retention worker would fail it (jobs/retention/handler.py ``DeploymentMoved``), so it is refused here.
#: Started again from default it is a new erasure, with its own id (train 47's restart lookup, 7.548.00 and 7.550.00,
#: finds none of the deployment's there); one started here before keeps its record (slice B, 7.567.00, says so).
ERASURE_PAST_THE_MOVE: Final = ('This deployment has moved into its default workspace: start an erasure by author, '
                                "source id or row from the default workspace (it reaches the deployment's originals "
                                'too; it is a new erasure with its own id, and one started here before keeps its '
                                'record); an erasure by email still runs here.')
#: A whole source's (``SOURCE_FIELD``): it no longer runs from the deployment, and is started from default, where it
#: reaches default's own keys only (TENETS D5, 7.475.00; the deployment's originals stay until the cleanup, as the
#: worker's ``DeploymentMoved`` says, jobs/retention/handler.py, and the sentence says so: the person knows the
#: erasure is not complete before the cleanup, M4's, which an operator runs and reviews after the move's 30 days,
#: never automatically: the sentence names who). Worded in slice B (7.567.00).
WHOLE_SOURCE_PAST_THE_MOVE: Final = ('This deployment has moved into its default workspace: erase a whole source from '
                                     "the default workspace, where it reaches the default workspace's own data only; "
                                     "an erasure by email still runs here. The deployment's original copies of that "
                                     "source's data stay until the move's cleanup, which your deployment's operator "
                                     "runs after the move's 30 days, so the erasure is not complete until then.")


def _refuse_a_deployment_erasure_past_the_move(field: object) -> None:
    """Refuse (409 ``moved_into_default``) a deployment erasure by a field other than ``email`` once the deployment has
    moved, and answer the retryable 503 while that cannot be told: only an erasure by email reaches every workspace
    (shared/retention.py ``reaches_workspaces``); any other would fail in the worker. Nothing read for email."""
    if not isinstance(field, str) or reaches_workspaces(field):
        return
    moved = deployment_freeze.deployment_moved(reason='write')
    if moved is None:
        raise deployment_freeze.DeploymentMoving
    if moved:
        message = WHOLE_SOURCE_PAST_THE_MOVE if field == SOURCE_FIELD else ERASURE_PAST_THE_MOVE
        raise ConflictError(message, code=deployment_freeze.MOVED_INTO_DEFAULT_CODE)


@app.post("/settings/erasure")
@tracer.capture_method
def start_erasure_route():
    """Erase every item matching ``field == value`` (admin): 202 ``{job}``.

    The body states the request's ``legal_basis`` (required since 6.00.00, kept on
    the job row, its audit row and every tombstone).

    The retention worker (``RETENTION_FUNCTION``) does the deleting; the value
    travels in its async event only — the job row keeps a SHA-256 of it, and
    nothing here logs it.

    With ``X-Workspace-Id`` (shared/erasure_scope.py): the workspace's member admins, by author, source_id,
    csv_row_id or email, and by one of its own whole sources too (default's since 7.475.00, any other's since
    7.615.00; not in a workspace that only holds the ``default`` slug); the job erases that workspace's items only.
    Without it the deployment's admins, as before.
    """
    event = app.current_event.raw_event
    context = require_erasure_admin(_erasure_workspace, event, write=True)
    if not RETENTION_FUNCTION:
        raise ConfigurationError('Retention worker not configured')
    body = json_object_body(app)
    refuse_field_in_workspace(body.get('field'), context, _configured_table())
    if context is None:
        _refuse_a_deployment_erasure_past_the_move(body.get('field'))
    request = _erasure_request(body, context)
    job = _new_erasure_job(request, event, context)
    try:
        invoke_lambda_async(RETENTION_FUNCTION, job_event(job['job_id'], request.value, context))
    except Exception as e:
        logger.warning('Failed to start the erasure worker', extra={'error_type': type(e).__name__})
        fail_unstarted_job(_configured_table(), job, context, datetime.now(UTC))
        _release_erasure_lock(job)
        raise ServiceError('Failed to start the erasure job') from e
    logger.info('Erasure job started', extra={'job_id': job['job_id'], 'field': request.field})
    return Response(
        status_code=202,
        content_type=content_types.APPLICATION_JSON,
        body=json.dumps({'job': erasure_job_view(job)}),
    )


@app.post("/settings/erasure/<job_id>/resolve-participants")
@tracer.capture_method
def resolve_erasure_participants_route(job_id: str):
    """Resolve a completed erasure's unfinished participants part with a reason (admin): ``{success, job_id,
    participants_resolution}`` (shared/erasure_resolution.py: recorded first, the legal basis kept; 404 for a job not
    in the request's scope, 409 ``already_resolved`` / ``not_resolvable``, 400 for a reason the legal basis's rules
    refuse). In a workspace its member admins, never a delegated caller, as for a start."""
    context = require_erasure_admin(_erasure_workspace, app.current_event.raw_event, write=True)
    body = json_object_body(app)
    try:
        reason = required_legal_basis(body.get('reason'), 'reason')
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    scope = scope_of(context) if context is not None else None
    resolution = resolve_participants(
        _configured_table(), get_workspaces_table() if scope is not None else None, job_id, scope=scope,
        by_sub=get_caller_subject(app.current_event.raw_event), reason=reason, now=now_iso())
    logger.info('Erasure participants resolved', extra={'job_id': job_id})
    return {'success': True, 'job_id': job_id, 'participants_resolution': resolution}


@app.post("/settings/erasure/agent-memory-lift")
@tracer.capture_method
def lift_agent_memory_refusal_route():
    """Lift a person's refusal to the engineering agents' memory (8.00.00, shared/erasure_lift.py): ``{email,
    reason}`` → ``{success, lift}``, recorded first. Without ``X-Workspace-Id`` the deployment's admins and its
    deployment-wide tombstone; with it the workspace's member admins and its own; never a delegated caller (403). 404
    for no verified account, no refusal or no engineering agents, 409 ``already_lifted``, 400 for a reason the legal
    basis's rules refuse."""
    event = app.current_event.raw_event
    context = require_erasure_admin(_erasure_workspace, event, write=True)
    lift = lift_requested(json_object_body(app), event, context, _configured_table(), now=now_iso())
    logger.info('Agent memory refusal lifted', extra={'workspace_id': context.ws if context is not None else None})
    return {'success': True, 'lift': lift}


@app.get("/settings/erasure")
@tracer.capture_method
def list_erasure_route():
    """The newest erasure jobs (admin), 20 a page (``?cursor=``: the page after that job id; ``next_cursor``, the next
    page's, null at the last), each with its ``report`` (8.00.00, shared/erasure_listing.py: what it still needs, what
    a later job or the deployment's owed row resolved, its outcome; ``lineage``, the deployment's owed lineage), the
    sources a whole-source erasure may name, and the sources a person's erasure by source id or CSV row id may name.

    With ``X-Workspace-Id`` the workspace's admins see that workspace's jobs only, and its own sources (default's
    since 7.475.00, any other's since 7.615.00; none in one that only holds the ``default`` slug); without it the
    deployment's admins see the jobs that name no workspace. ``person_sources`` (7.613.00) are the caller's
    scope's own, in every workspace: its profiles and its counted sources (``known_sources``, its own
    ``WS#{ws}#source`` partition of the metric-type index, under its warm-container memo), so a person's erasure
    within a source with no profile can be started; a
    failed read of them lists less, never fails the route (``_listed_person_sources``). ``sources`` stays strict where a
    whole source may be erased: never a shortened list, and ``null`` when it cannot be read (``_strict_known_sources``), so
    the panel says so; the jobs and ``person_sources`` still answer."""
    context = require_erasure_admin(_erasure_workspace, app.current_event.raw_event)
    cursor = parse_cursor((app.current_event.query_string_parameters or {}).get('cursor'))
    page = erasure_page(_configured_table(), context, limit=MAX_LISTED_ERASURE_JOBS, cursor=cursor,
                        view_of=erasure_job_view)
    scope = scope_of(context) if context is not None else None
    profile_ids = _listed_profile_ids(scope)
    return {**page,
            'sources': (_strict_known_sources(scope, profile_ids) if whole_source_in(context, _configured_table())
                        else []),
            'person_sources': _listed_person_sources(scope, profile_ids)}


def _strict_known_sources(scope: WorkspaceScope | None, profile_ids: list[str] | None) -> list[str] | None:
    """``scope``'s known sources, strict: ``GET /settings/erasure``'s ``sources`` where a whole source may be erased
    (7.613.00's review) and, since 8.00.00, ``GET /settings/categories/reprocess``'s: ``known_sources`` over the
    profiles the route read once, or ``None`` when either read fails, the counted read logged by the error's type;
    never a list shortened by a failed read (default, with no profile once moved, would answer none and its panel
    would say "no sources")."""
    if profile_ids is None:
        return None
    try:
        return known_sources(_configured_table(), profile_ids, scope)
    except (ClientError, BotoCoreError) as error:
        logger.warning('Known sources not read', extra={'error_type': type(error).__name__})
        return None


@api_handler
def lambda_handler(event: dict, context: Any) -> dict:
    if assist_jobs.is_assist_event(event):
        return assist_jobs.run(event, ASSIST_WORK)
    if is_action_event(event, model_capacity.REFRESH_ACTION):
        return model_capacity.run_refresh_event()
    if is_action_event(event, model_check.CHECK_ACTION):
        return model_check.run_check_event(event, _configured_table())
    if is_action_event(event, image_model_quota.REFRESH_ACTION):
        return image_model_quota.run_refresh_event(event)
    if is_action_event(event, DESIGN_REFRESH_ACTION):
        return _process_reference_event(event)
    return app.resolve(event, context)
