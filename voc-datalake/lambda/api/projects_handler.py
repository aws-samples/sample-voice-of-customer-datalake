"""
Projects API Lambda Handler
Separate Lambda to handle projects endpoints and avoid policy size limits.
"""

import importlib
import json
import math
import os
import re
import secrets
import time
from collections.abc import Callable, Iterable
from typing import Any, Final

import boto3
from aws_lambda_powertools.event_handler import Response, content_types
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

import projects
from product_context import (
    # Imported rather than re-declared: the `sk` prefix a product doc is written
    # under is the same string that has to be read back to validate a selection,
    # and a second copy of the literal here would be a silent partition split.
    DOC_SK_PREFIX as PRODUCT_DOC_SK_PREFIX,
)
from product_context import (
    # Same reasoning, and it earned it: this bound was declared here and the
    # visual-brief character budget was chosen independently over there, so the
    # budget silently refused the FOURTH visual the bound had already allowed.
    # The budget is now derived from this number, which is why the number lives
    # beside it.
    MAX_SELECTED_PRODUCT_DOC_IDS,
)
from product_context import (
    create_upload_url as pc_create_upload_url,
)
from product_context import (
    delete_doc as pc_delete_doc,
)
from product_context import (
    get_context as pc_get_context,
)
from product_context import (
    list_docs as pc_list_docs,
)
from product_context import (
    update_context as pc_update_context,
)
from projects import (
    add_persona_note,
    add_project_member,
    check_document_text,
    check_new_document_text,
    create_document,
    create_project,
    delete_document,
    delete_persona,
    delete_project,
    document_saver,
    duplicate_document,
    ensure_document_feedback,
    ensure_persona_feedback,
    ensure_research_feedback,
    feedback_filters_from_body,
    get_document_versions,
    get_project,
    get_project_chat_context,
    get_project_details,
    get_project_members,
    list_projects,
    parse_project_detail_ids,
    remove_project_member,
    require_persona,
    restore_document,
    search_member_candidates,
    set_project_visibility,
    stored_document_type,
    transfer_project_owner,
    update_document,
    update_persona,
    update_project,
    update_project_member,
)
from shared import (
    ai_mode,
    ai_writing,
    artifact_ai_mode,
    assist_jobs,
    category_access,
    category_gate,
    company_personas_routes,
    decision_records,
    document_comments,
    document_history,
    document_lineage_routes,
    document_review,
    document_review_routes,
    document_revision,
    document_series,
    draft_intent,
    feature_request_context,
    library_routes,
    library_worker,
    methodology,
    model_profile,
    persona_copy_routes,
    persona_evidence_marker,
    persona_grounding_routes,
    product_proposal_routes,
    product_source_routes,
    product_source_worker,
    project_access,
    project_gate,
    project_object_retry,
    project_request_scope,
    project_validation_routes,
    prototype_draft_discard,
    prototype_drafts,
    prototype_feedback,
    prototype_outline,
    prototype_pins,
    prototype_walkthrough,
    prototype_walkthrough_draft,
    row_lineage_ack,
    voice_session_routes,
    write_audit,
)
from shared import prioritization_axes as axes_mod
from shared.actor_stamp import REQUESTED_BY_CONFIG
from shared.api import (
    MAX_PERSONAS_PER_GENERATION,
    RESEARCH_FEEDBACK_DAYS,
    api_handler,
    create_api_resolver,
    decimal_default,
    get_caller_subject,
    # Appended rather than sorted in, to avoid a conflict with #344 and #330 while
    # they are open; sort this block once both have landed.
    require_admin,
    validate_bool,
    validate_date_basis,
    validate_int,
    validate_requested_days,
    validate_string_list,
)
from shared.aws import (
    CONDITION_FAILED,
    cancellation_codes,
    cancelled_by_condition,
    get_dynamodb_resource,
    invoke_lambda_async,
    is_conditional_check_failure,
)
from shared.caller_claims import first_claim
from shared.company_personas import is_company_container
from shared.concurrency import ordered_map
from shared.data_version import bump_config_version
from shared.delete_audit import actor_from_event
from shared.document_comments import TEAM_MEMBER_NAME
from shared.document_feedback import DOCUMENT_FEEDBACK_DAYS, validated_feedback_lists
from shared.document_save_checks import Saver
from shared.document_versions import MERGE_OUTPUT_TYPES, MERGE_VERSIONED_DOCUMENT_TYPES, split_versioned_title
from shared.dynamo_paging import query_all
from shared.exceptions import (
    ApiError,
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    NotFoundError,
    ServiceError,
    ValidationError,
)
from shared.focus_group_documents import FOCUS_GROUP_TYPE
from shared.http_statuses import NOT_FOUND_MESSAGE
from shared.human_documents import HUMAN_DOC_TYPES
from shared.ingest_tables import scoped_calls
from shared.jobs import create_job
from shared.logging import logger, tracer
from shared.persona_import import PDF_MEDIA_TYPE, PDF_TEXT_FLAG, validate_import_config
from shared.persona_import_pdf import pdf_text
from shared.prioritization_ballots import ballots_moved, ballots_pk, board_ballots, is_ballot, is_moved_marker
from shared.prioritization_keys import (
    BALLOT_SK_PREFIX,
    BALLOT_TRANSACT_ROW_INDEX,
    LEGACY_SCORES_SK,
    PRIORITIZATION_PK,
    ROW_BALLOT_WRITES_FIELD,
    ROW_FROZEN_AT_FIELD,
    ROW_SK_PREFIX,
    parse_ballot_sk,
)
from shared.prioritization_row_batch import batch_project_ids, ensure_rows_batch
from shared.prioritization_row_counts import decrement_entry, ensure_row_count, increment_entry, read_row_count
from shared.project_access import Caller, ProjectAccess
from shared.project_keys import (
    PROTOTYPE_SK_PREFIX,
    REFERENCE_DOCUMENT_PREFIXES,
    project_id_of,
    project_pk,
)
from shared.project_request_scope import DEPLOYMENT, ProjectScope, refuse_project_create_elsewhere
from shared.project_writes import (
    PROJECT_DELETION_ATTRIBUTE,
    is_project_tombstone,
    is_verification_fixture,
)
from shared.prototype_versions import save_walkthrough, version_html
from shared.prototypes import prototype_draft_signed_url
from shared.request_body import json_body_value, json_object_body
from shared.row_ids import MAX_KEY_SEGMENT_ID_LEN, is_clampable_number, validated_row_id
from shared.scoped_keys import scoped_pk
from shared.scoped_query import iter_partition
from shared.subcategory_scope import subcategory_selection
from shared.tables import configured_table, get_aggregates_table, get_jobs_table, get_projects_table
from shared.timestamps import now_iso
from shared.voting_session_close import close_project_sessions, close_row_sessions
from shared.warm_init import warm_at_init
from shared.workspace_config import get_scoped_item
from shared.workspace_routing import workspace_payload
from shared.ws_repo import WorkspaceScope

# API resolver with standard CORS
app = create_api_resolver()


# ============================================
# Per-project access gate
# ============================================
#
# ONE middleware decides access for every /projects/{id}/... route, so a route
# added later cannot forget the check: Powertools runs `app.use` middlewares for
# every matched route, and `test_project_permissions.py` enumerates the routes
# in this file to pin that each one is classified. Levels come from
# `project_access.required_level`; the decision from `resolve_access`.

_CALLER_CONTEXT_KEY = document_review_routes.CALLER_CONTEXT_KEY
#: The document types ``POST /projects/{id}/documents`` files with the reviews they cite, checked against the caller's
#: categories: a saved focus group and (8.00.00) a hand-written PR/FAQ / PRD.
CITING_DOC_TYPES: Final = (FOCUS_GROUP_TYPE, *HUMAN_DOC_TYPES)
_ACCESS_CONTEXT_KEY = document_review_routes.ACCESS_CONTEXT_KEY


def _caller_from_event(event: dict) -> Caller:
    return project_gate.caller_from_event(event)


def _caller_category_scope() -> dict:
    """The caller's category scope, as stored config.

    Captured into a job's config at job start, and passed to the synchronous AI
    assists (autofill, suggest-brief, suggest-questions, the research fallback).
    A job reads feedback long after the request is gone, so it carries the
    scope of the user who started it (`shared.feedback.get_feedback_context`
    applies it); a restricted user's persona/research/document job therefore
    never quotes a review they could not see. Admins cost no read.
    """
    # In a workspace: its categories, restricted sources and the person's row there, where its admin role (never the
    # deployment's `admins` group) sees everything (shared/category_gate.py ``scope_in``).
    scope = category_gate.scope_for_event(app.current_event.raw_event, get_aggregates_table(),
                                          context=_request_scope().context)
    return category_access.scope_to_config(scope)


_SCOPE_CONTEXT_KEY = project_request_scope.SCOPE_CONTEXT_KEY


def _gate_meta(project_id: str, workspace: WorkspaceScope | None) -> dict | None:
    table = get_projects_table()
    if not table:
        raise ConfigurationError('Projects table not configured')
    return project_gate.read_gate_meta(table, project_id, workspace=workspace)


def _project_access_for(project_id: str, caller: Caller, level: str, scope: ProjectScope, *,
                        reach_a_stopped_delete: bool = False, for_cleanup: bool = False) -> ProjectAccess:
    """The caller's access, or the refusal the HTTP contract prescribes, decided in the request's ``scope`` (the
    deployment's projects, or a workspace's from the caller's membership there: shared/project_request_scope.py).

    The company persona library's reserved container (shared/company_personas.py) is not a
    project: every ``/projects/{id}/...`` route answers it 404, admins included. A deployment admin's missing or
    deleted project is the same 404 (the gate reads its META, since 7.197.00 here and 7.198.00 in the gate itself);
    ``reach_a_stopped_delete``: the project's own delete still reaches a delete that began and stopped;
    ``for_cleanup``: a route that tidies what a delete left (the board admin's row delete) keeps the admin's pass.
    """
    if is_company_container(project_id):
        raise NotFoundError(project_gate.PROJECT_NOT_FOUND)
    return project_gate.require_project_level(
        lambda: _gate_meta(project_id, scope.workspace), caller, level,
        workspace=scope.workspace, membership=scope.membership, reach_a_stopped_delete=reach_a_stopped_delete,
        for_cleanup=for_cleanup,
    )


_P = '/projects/<project_id>'
_DOC = f'{_P}/documents/<document_id>'
_PROTO = f'{_P}/prototypes/<document_id>'
_PERSONA = f'{_P}/personas/<persona_id>'

#: The product documents and the Product tab's sources and proposals (3h-S3b, 7.106.00): api/product_context.py,
#: shared/product_source_routes.py and shared/product_proposal_routes.py, each passing the request's scope to every
#: store, the twin's event naming the resolved workspace. The extract is not among them: its job is 3h-S8's.
PRODUCT_ROUTES: Final = frozenset({
    ('GET', f'{_P}/product-context'), ('PUT', f'{_P}/product-context'), ('GET', f'{_P}/product-docs'),
    ('POST', f'{_P}/product-docs/upload-url'), ('DELETE', f'{_P}/product-docs/<doc_id>'),
    ('POST', f'{_P}/product-docs/<doc_id>/uploaded'), ('POST', f'{_P}/product-docs/<doc_id>/refresh'),
    ('POST', f'{_P}/product-docs/urls'), ('POST', f'{_P}/product-docs/answers'),
    ('GET', f'{_P}/product-proposals/latest'), ('POST', f'{_P}/product-proposals/<proposal_id>/accept'),
    ('POST', f'{_P}/product-proposals/<proposal_id>/dismiss'),
})

#: A project's decisions (3h-S3c, 7.116.00): the create and the edit pass the request's scope to
#: shared/decision_records.py, which reads and writes the project's partition in it. Pursue is not among them: it
#: starts the PR/FAQ generation, a job of 3h-S8's.
DECISION_ROUTES: Final = frozenset({('POST', f'{_P}/decisions'), ('PUT', f'{_P}/decisions/<document_id>')})

#: The personas' evidence (3h-S3c, 7.121.00): the pack, its freshness and the refresh (shared/persona_grounding_routes.py)
#: read the persona, the project's filters and the reviews in the request's scope, and the caller's category scope
#: against that workspace's configuration.
GROUNDING_ROUTES: Final = frozenset({
    ('POST', f'{_P}/personas/evidence-pack'), ('GET', f'{_PERSONA}/evidence-freshness'),
    ('POST', f'{_PERSONA}/evidence/refresh'),
})

#: A document's lineage (8.00.00, G138): its cited sentences and their reviews' Silver rows and raw bucket keys
#: (shared/document_lineage_routes.py) read the document, the reviews and the caller's category scope in the request's
#: scope.
LINEAGE_ROUTES: Final = frozenset({('GET', f'{_DOC}/lineage')})

#: The prioritization board (3h-S3c, part 3): its rows, the ballots cast on the page and its scoring setup are rows of
#: the request's scope's own board partition (``_board_pk``), a row's project is read and gated in that scope, and the
#: "every row" bypass is that scope's admin (``_board_admin``). The room votes (api/ballots_handler.py) score the same
#: board: the deployment's, or a workspace's own (``WS#{ws}#PRIORITIZATION``, its sessions and ballots in that scope).
BOARD_ROUTES: Final = frozenset({
    ('GET', '/projects/prioritization'), ('PUT', '/projects/prioritization'), ('PATCH', '/projects/prioritization'),
    ('POST', '/projects/prioritization/rows'), ('POST', '/projects/prioritization/rows/compose'),
    ('PATCH', '/projects/prioritization/rows/<row_id>'), ('PUT', '/projects/prioritization/rows/<row_id>/lineage-ack'),
    ('DELETE', '/projects/prioritization/rows/<row_id>'), ('GET', '/projects/prioritization/config'),
    ('PUT', '/projects/prioritization/config'),
})

#: A document's and a persona's delete (3h-S4, part 1): api/projects.py ``delete_document`` and ``delete_persona`` in
#: the request's scope (the row, the counter, the saved revisions, the avatar objects, the citing documents, the
#: ``AUDIT#delete`` row naming the workspace; a prototype's HTML object under ``ws/{ws}/`` since 3h-S7's part 2b). The
#: project's delete (3h-S4, part 2): ``delete_project`` in the request's scope (its META and fence, its registry
#: row's mark, its review links and comment threads, its partition and voice session rows, objects, versions and job
#: rows, its records naming the workspace); its open room votes are closed on its own board only
#: (``api_delete_project``).
DELETE_ROUTES: Final = frozenset({('DELETE', _DOC), ('DELETE', _PERSONA), ('DELETE', _P)})
#: A document's comment threads (3h-S5, part 1): the list, a new thread, a reply, resolve and reopen, the marks of
#: what a saved version addressed and a thread's delete (shared/document_review_routes.py) read and write the series'
#: comment partition in the request's scope (``WS#{ws}#DCOMMENTS#{project}#{series}``, listed in the project's own
#: partition).
COMMENT_ROUTES: Final = frozenset({
    ('GET', f'{_DOC}/comments'), ('POST', f'{_DOC}/comments'), ('POST', f'{_DOC}/comments/<comment_id>/replies'),
    ('POST', f'{_DOC}/comments/<comment_id>/resolve'), ('POST', f'{_DOC}/comments/<comment_id>/reopen'),
    ('POST', f'{_DOC}/comments/addressed'), ('DELETE', f'{_DOC}/comments/<comment_id>'),
})

#: A series' review link (3h-S5, part 2): its read, create and revoke (shared/document_review_routes.py) act in the
#: request's scope; a workspace's link is its own row, routed from the deployment-wide ``DOCSHARE#{id}`` (3e).
LINK_ROUTES: Final = frozenset({('GET', f'{_DOC}/share'), ('POST', f'{_DOC}/share'), ('DELETE', f'{_DOC}/share')})

#: The reviewer routes (3h-S5, part 2): a reviewer is outside every workspace, so these never resolve one from the
#: request (``_resolves_its_own_scope``); they act in the workspace the link's routing row names, once its status says
#: ``active`` (shared/document_share.py ``require_share_for``).
REVIEWER_ROUTES: Final = frozenset({
    ('GET', '/review/<share_id>'), ('POST', '/review/<share_id>/comments'),
    ('POST', '/review/<share_id>/comments/<comment_id>/replies'),
})

#: A project's jobs and the first job that runs in a workspace (3h-S8, part 1): the job list and a job's status read
#: the request's scope's rows (``WS#{ws}#PROJECT#{id}`` / ``JOB#…`` in voc-jobs), and the Product tab's extract starts
#: its document-generator job there, its event naming the workspace (``_job_event``). Every other job's start stays
#: refused here by name, and its worker refuses the work too (shared/jobs.py ``job_handler``).
JOB_ROUTES: Final = frozenset({
    ('GET', f'{_P}/jobs'), ('GET', f'{_P}/jobs/<job_id>'), ('POST', f'{_P}/product-extract'),
})

#: The three feedback assists (3h-S8, part 2): the PR/FAQ autofill, the document brief and the research questions
#: start their assist job in the request's scope, and its work reads that workspace's project, feedback (its own
#: by-date, by-category and by-channel partitions), labels and product context, under the caller's category scope there.
ASSIST_ROUTES: Final = frozenset({
    ('POST', f'{_P}/prfaq-autofill'), ('POST', f'{_P}/documents/suggest-brief'),
    ('POST', f'{_P}/research/suggest-questions'),
})
#: A document's two assists (3h-S8, part 3): its persona review and "Revise from comments" (with a pass's proposal
#: saved through the document's PUT, already threaded).
DOC_ASSIST_ROUTES: Final = frozenset({('POST', f'{_DOC}/persona-review'), ('POST', f'{_DOC}/revise-from-comments')})
#: The document generator's written documents (3h-S8, part 4): the PRD and the PR/FAQ, the product report and a Pursue
#: decision's seeded PR/FAQ start their job in the request's scope (the AI-writing check's owner, the methodology's
#: artifacts and Pursue's decision read there, the job row there, its event or state machine input naming the
#: workspace), and the generator runs them there, grounded in that workspace's own company context with no memory.
GENERATOR_ROUTES: Final = frozenset({
    ('POST', f'{_P}/document'), ('POST', f'{_P}/product-report'), ('POST', f'{_P}/decisions/<document_id>/pursue'),
})
#: A job's delete, the wizards' live count, the persona import and a documents merge (3h-S8, part 5): the delete
#: removes the request's scope's job row, the count reads that workspace's feedback (its cache keyed by the scope), and
#: the import and the merge start their job there (the AI-writing check's owner read there, the job row there, the
#: worker's event naming the workspace), and their workers run there.
JOB_WORK_ROUTES: Final = frozenset({
    ('DELETE', f'{_P}/jobs/<job_id>'), ('POST', f'{_P}/feedback-preview'), ('POST', f'{_P}/personas/import'),
    ('POST', f'{_P}/documents/merge'),
})
#: Persona generation and research (3h-S8, the second half of part 5): the no-feedback pre-check reads the request's
#: scope's feedback, a start asking for the feedback boards' requests is a 400 there (the boards' one table is the
#: deployment's), the job row is there and the worker's event (or the research state machine's input) names the
#: workspace; the persona generator and the research steps run there, and so does research's synchronous fallback.
PERSONA_RESEARCH_ROUTES: Final = frozenset({('POST', f'{_P}/personas/generate'), ('POST', f'{_P}/research')})
#: The Validate step (3h-S3c, shared/project_validation_routes.py): the view, the criteria (a job, or by hand), the plan
#: (a job, or a blank one), the synthetic run and the report. The project's META and its block, its PRDs, personas,
#: prototypes and documents are the request's scope's; the four jobs run in their job's workspace; the testers' card
#: (`PUT …/validation/form`, since 3h-S7's card) is on the version's own pin form in the scope's forms partition, and
#: its results are the scope's own testers' answers (shared/prototype_validation.py).
VALIDATION_ROUTES: Final = frozenset({
    ('GET', f'{_P}/validation'), ('POST', f'{_P}/validation/criteria'), ('PUT', f'{_P}/validation/criteria'),
    ('POST', f'{_P}/validation/plan'), ('POST', f'{_P}/validation/synthetic'), ('POST', f'{_P}/validation/report'),
    ('PUT', f'{_P}/validation/form'),
})
#: The voice sessions (3h-S3c, the voice; shared/voice_session_routes.py): a persona's four routes, the product
#: interview's four and the month's usage. The project's rows (the persona, the pointer, the evidence pack under the
#: workspace's categories and restricted sources, the product form and sources) and the transcript's job and what it
#: saves are the request's scope's; the session row names its workspace; the month, the live set and a person's
#: counters stay the deployment's (one runtime, one bill), and so does the month's usage route.
_VOICE = f'{_PERSONA}/voice-sessions'
_INTERVIEW = f'{_P}/product-interview/voice-sessions'
VOICE_ROUTES: Final = frozenset({
    ('GET', _VOICE), ('POST', _VOICE), ('GET', f'{_VOICE}/<session_id>'), ('POST', f'{_VOICE}/<session_id>/end'),
    ('GET', _INTERVIEW), ('POST', _INTERVIEW), ('GET', f'{_INTERVIEW}/<session_id>'),
    ('POST', f'{_INTERVIEW}/<session_id>/end'), ('GET', '/projects/voice/usage'),
})
#: A prototype's pins (3h-S7, part 1): the list, the series' feedback, a reply, resolve and reopen, and the two batch
#: moves read the prototype's row in the request's scope's project and its pins in that scope's own pin partitions
#: in voc-aggregates (``WS#{ws}#PINS#{form_id}``, shared/prototype_pins.py ``pins_pk``).
PIN_ROUTES: Final = frozenset({
    ('GET', f'{_PROTO}/pins'), ('GET', f'{_PROTO}/feedback'), ('POST', f'{_PROTO}/pins/<pin_id>/replies'),
    ('POST', f'{_PROTO}/pins/<pin_id>/resolve'), ('POST', f'{_PROTO}/pins/<pin_id>/reopen'),
    ('POST', f'{_PROTO}/pins/addressed'), ('POST', f'{_PROTO}/pins/resolve'),
})
#: A prototype's own reads and its walkthrough save (3h-S7, part 2): the outline and the walkthrough read the version's
#: row in the request's scope's project and its object under that scope's prefix; a save is a new version there, with
#: its pin form in that scope's forms partition under the scope's own form id, stored on the row
#: (shared/prototype_pins.py ``scoped_pin_form_id``, ``form_id_of``). A prototype's delete (3h-S7 part 2b), Back to vN
#: and duplicate (part 2c) act in the request's scope through their own threaded routes.
PROTOTYPE_ROUTES: Final = frozenset({
    ('GET', f'{_PROTO}/outline'), ('GET', f'{_PROTO}/walkthrough'), ('PUT', f'{_PROTO}/walkthrough'),
})
#: A prototype's drafts (3h-S7's drafts, part 1): the read, Apply and the discard read the prototype, its series, the
#: draft's job row and the draft's object in the request's scope (shared/prototype_drafts.py); Apply's version goes
#: through that scope's prototype store and its marks and replies to that scope's pins
#: (shared/prototype_incorporation.py). The start (part 2) reads its series, pins and HTML there and records its job
#: there; the document generator runs that job in its scope (``_per_workspace_work``). With them the walkthrough's draft (an assist job, ``_walkthrough_draft_work``): its start reads the version in the
#: request's scope and its work the version, its HTML and its PRD / PR/FAQ sources in its job's scope.
DRAFT_ROUTES: Final = frozenset({
    ('GET', f'{_PROTO}/drafts/<draft_id>'), ('POST', f'{_PROTO}/drafts/<draft_id>/apply'),
    ('DELETE', f'{_PROTO}/drafts/<draft_id>'), ('POST', f'{_PROTO}/walkthrough/draft'), ('POST', f'{_PROTO}/drafts'),
})
#: A prototype's build (3h-S7's build): its sources (the PRD and PR/FAQ, research, visuals and the base a revision
#: names) are checked in the request's scope's project and the job row is there; the document generator runs the job in
#: its scope (``_per_workspace_work``): it reads those sources, its grounding, design system and logo there, writes the
#: version, its object under ``ws/{ws}/prototypes/`` and its pin form there, and claims the form's lookup row naming the
#: workspace (shared/workspace_routing.py ``hold_lookup``) before the version.
BUILD_ROUTES: Final = frozenset({('POST', f'{_P}/build-prototype')})

#: The avatars (3h-S6): a project persona's and a library persona's regenerate check the persona in the request's
#: scope and start its assist job there; the work regenerates in the job's workspace, the image under that scope's
#: ``ws/{ws}/avatars/`` (shared/avatar.py ``avatar_prefix``), signed for the ``/ws/{one id}/avatars/*`` behaviour.
AVATAR_ROUTES: Final = frozenset({
    ('POST', f'{_PERSONA}/regenerate-avatar'), ('POST', '/company-personas/<persona_id>/regenerate-avatar'),
})

#: The company persona library (3h-S3c part 4, shared/company_personas_routes.py): a workspace's own, read by its
#: members, written by its admin; its avatar regenerate is AVATAR_ROUTES'.
COMPANY_PERSONA_ROUTES: Final = frozenset({
    ('GET', '/company-personas'), ('POST', '/company-personas/generate'), ('POST', '/company-personas/import'),
    ('GET', '/company-personas/jobs'), ('GET', '/company-personas/jobs/<job_id>'),
    ('PUT', '/company-personas/<persona_id>'), ('DELETE', '/company-personas/<persona_id>'),
    ('POST', '/company-personas/<persona_id>/notes'),
})

#: The persona copy and promote (3h-S3c part 5, shared/persona_copy_routes.py): within the request's scope only (the
#: workspace's library and its projects the caller owns or is a member of); the promote is the library admin's.
PERSONA_COPY_ROUTES: Final = frozenset({
    ('POST', f'{_PERSONA}/promote'), ('GET', f'{_P}/personas/copy-sources'), ('POST', f'{_P}/personas/copy'),
})

#: The route families threaded after 3h-S3a, each proved by an isolation suite of its own (the file named), so the
#: core routes' suite (test_project_routes_workspace.py) covers exactly ``THREADED_ROUTES`` minus these.
THREADED_FAMILIES: Final[dict[str, frozenset[tuple[str, str]]]] = {
    'test_product_routes_workspace.py': PRODUCT_ROUTES,
    'test_decision_routes_workspace.py': DECISION_ROUTES,
    'test_persona_grounding_workspace.py': GROUNDING_ROUTES,
    'test_document_lineage_workspace.py': LINEAGE_ROUTES,
    'test_board_routes_workspace.py': BOARD_ROUTES,
    'test_deletes_workspace.py': DELETE_ROUTES,
    'test_comment_routes_workspace.py': COMMENT_ROUTES,
    'test_review_links_workspace.py': LINK_ROUTES | REVIEWER_ROUTES,
    'test_jobs_workspace.py': JOB_ROUTES,
    'test_assists_workspace.py': ASSIST_ROUTES,
    'test_document_assists_workspace.py': DOC_ASSIST_ROUTES,
    'test_generator_routes_workspace.py': GENERATOR_ROUTES,
    'test_job_work_routes_workspace.py': JOB_WORK_ROUTES,
    'test_persona_research_routes_workspace.py': PERSONA_RESEARCH_ROUTES,
    'test_voice_routes_workspace.py': VOICE_ROUTES,
    'test_validation_routes_workspace.py': VALIDATION_ROUTES,
    'test_company_personas_workspace.py': COMPANY_PERSONA_ROUTES,
    'test_persona_copy_routes_workspace.py': PERSONA_COPY_ROUTES,
    'test_prototype_pins_workspace.py': PIN_ROUTES,
    'test_prototype_routes_workspace.py': PROTOTYPE_ROUTES,
    'test_avatar_routes_workspace.py': AVATAR_ROUTES,
    'test_prototype_drafts_workspace.py': DRAFT_ROUTES,
    'test_prototype_build_workspace.py': BUILD_ROUTES,
}

#: The routes that act in the request's workspace (3h-S3a; the product routes since 3h-S3b, the decisions, the
#: personas' evidence and the board since 3h-S3c, a document's comment threads, its review link and the reviewer
#: routes, in the link's own workspace, since 3h-S5), as ``(method, Powertools
#: route template)``: each passes the request's scope to every store and gate call it makes.
THREADED_ROUTES: Final = frozenset({
    ('GET', '/projects'), ('POST', '/projects'), ('GET', _P), ('PUT', _P), ('POST', f'{_P}/chat-context'),
    ('PUT', f'{_P}/visibility'), ('POST', f'{_P}/owner'),
    ('GET', f'{_P}/members'), ('GET', f'{_P}/members/candidates'), ('POST', f'{_P}/members'),
    ('PUT', f'{_P}/members/<member_sub>'), ('DELETE', f'{_P}/members/<member_sub>'),
    ('POST', f'{_P}/documents'), ('PUT', _DOC), ('POST', f'{_DOC}/quote-check'), ('GET', f'{_DOC}/versions'),
    ('POST', f'{_P}/documents/quote-check'),
    ('POST', f'{_DOC}/versions/<version_id>/restore'), ('POST', f'{_DOC}/duplicate'),
    ('PUT', _PERSONA), ('PUT', f'{_PERSONA}/protection'), ('POST', f'{_PERSONA}/notes'),
}).union(*THREADED_FAMILIES.values())


#: Every other route of this API, by the 3h slice that moves it (docs/multi-workspace.md, "3h, the switch"). In a
#: workspace each is refused by name before any project row is read (``_request_scope_of``), never served from the
#: deployment's rows; the flip (3h-S12) needs this map empty.
NOT_YET: Final[dict[tuple[str, str], str]] = {
    # (3h-S3c has left whole: the library, the persona copy and promote, the voice and the Validate step are
    # COMPANY_PERSONA_ROUTES, PERSONA_COPY_ROUTES, VOICE_ROUTES and VALIDATION_ROUTES.)
    # (3h-S7 has left whole: the prototypes' pins (part 1), reads (part 2), drafts, build (BUILD_ROUTES) and the
    # Validate step's testers' card (VALIDATION_ROUTES).)
    # (3h-S4 has left whole: the project's delete, its part 2, is DELETE_ROUTES'.)
    # (3h-S6, the avatars, has left whole: both regenerate routes are AVATAR_ROUTES.)
    # (3h-S8, the jobs and the assists, has left whole: the job list and status and the Product tab's extract in its
    # part 1, the three feedback assists in its part 2, a document's persona review and "Revise from comments" in its
    # part 3, the PRD / PR-FAQ, the product report and a decision's Pursue in its part 4, a job's delete, the live
    # count, the persona import, a documents merge, persona generation and research in its part 5.)
}
#: The reads that resolve fresh anyway: the member picker answers addresses, so a member removed a moment ago in
#: another container must not list them; and the voice offers and a session's state, GETs that write
#: (shared/voice_sessions.py ``offer`` saves the caller's sessions left without End, ``status`` ends a URL never used
#: and saves an ended one), so such a member is not let write from the warm cache (7.109.01).
_FRESH_READS: Final = frozenset({('GET', f'{_P}/members/candidates')}).union(
    (method, template) for method, template in VOICE_ROUTES if method == 'GET' and template != '/projects/voice/usage')
#: The writes by method that are reads: the chat context (a POST for its body) resolves from the warm cache.
#: (8.00.00, Q5) and a document's text checked for the assistant's card (``api_check_document_text``; a new one's,
#: ``api_check_new_document_text``, REVIEW-3).
_POSTED_READS: Final = frozenset({('POST', f'{_P}/chat-context'), ('POST', f'{_DOC}/quote-check'),
                                   ('POST', f'{_P}/documents/quote-check')})


def _route_template() -> str:
    """The template Powertools matched (``/projects/<project_id>``), or '' when no route matched: Powertools then runs
    the middleware on its own catch-all route, whose rule matches every path (the empty one too, which no registered
    route's rule, each starting with ``/``, does) and whose ``path`` is the request's own."""
    route = app.context.get('_route')
    rule = getattr(route, 'rule', None)
    if rule is None or rule.match('') is not None:
        return ''
    template = getattr(route, 'path', '')
    return template if isinstance(template, str) else ''


def _resolves_its_own_scope(path: str) -> bool:
    """The Documents Library (``/projects/library`` and below: shared/library_routes.py resolves its own scope) and
    the reviewer routes (``/review/…``: a reviewer is outside the workspace, the link names it, 3h-S5)."""
    segments = [part for part in path.split('/') if part]
    return segments[:2] == ['projects', 'library'] or segments[:1] == ['review']


#: The 409 of a route asked in a workspace it does not serve (3h-S12a-1; a fail-safe: ``NOT_YET`` is empty): its code
#: (shared/project_request_scope.py), and the answer naming the route and the slice that brings it.
NOT_PER_WORKSPACE_YET_CODE: Final = project_request_scope.NOT_PER_WORKSPACE_YET_CODE


#: The answer to a path no route of the projects API matches.
UNKNOWN_ROUTE: Final = NOT_FOUND_MESSAGE


def not_per_workspace_yet(method: str, template: str) -> str:
    """The refusal's text for ``(method, template)``: the route and the slice that brings it to a workspace."""
    return (f'The projects route {method} {template or "(none matched)"} is not available inside a workspace yet: '
            f'it comes with {NOT_YET.get((method, template), "a later release")}.')


def _request_scope_of(raw_event: dict, method: str, path: str, template: str) -> ProjectScope:
    """The request's scope (shared/project_request_scope.py; the deployment's while the switch is off), never resolved
    for a route that resolves its own (``_resolves_its_own_scope``). In a workspace a route not in ``THREADED_ROUTES``
    is refused by name, with its slice (a 409 ``not_per_workspace_yet``, since 3h-S12a-1: the switch can now be on,
    so a member can reach it), before the gate reads anything. With the switch on, a request that names no workspace
    is refused too (a 409 ``workspace_required``, since 3h-S12a-2a: a project lives in a workspace then, and the
    deployment's rows are never served), before anything is read; the routes that resolve their own scope are not."""
    if _resolves_its_own_scope(path):
        return DEPLOYMENT
    key = (method, template)
    # A write resolves the membership from the table, never the warm cache; so does the picker (it answers addresses).
    fresh = (method not in ('GET', 'HEAD') and key not in _POSTED_READS) or key in _FRESH_READS
    scope = project_request_scope.project_scope(raw_event, fresh=fresh)
    if scope.workspace is None and project_request_scope.RESOLVE:
        raise ConflictError(project_request_scope.WORKSPACE_REQUIRED,
                            code=project_request_scope.WORKSPACE_REQUIRED_CODE)
    if scope.workspace is not None and key not in THREADED_ROUTES:
        raise ConflictError(not_per_workspace_yet(method, template), code=NOT_PER_WORKSPACE_YET_CODE)
    return scope


def project_access_middleware(app, next_middleware):
    """Powertools middleware enforcing per-project permissions.

    EVERY context key is written on every non-preflight request, gated or not.
    Powertools clears `app.context` only after a SUCCESSFUL resolve, so a request
    that raised could otherwise leave its caller behind in a warm container for
    the next request's ungated route (list/create) to pick up.
    """
    event = app.current_event
    method = event.http_method.upper()
    if method == 'OPTIONS':
        return next_middleware(app)
    template = _route_template()
    if not template:
        # No route matched (a retired one, /projects/{id}/api-tokens, or a typo): the 404 of any unknown path, in a
        # workspace or not, before the scope is resolved or anything read (never a 409 naming "(none matched)").
        raise NotFoundError(UNKNOWN_ROUTE)
    caller = _caller_from_event(event.raw_event)
    access = None  # pragma: no mutate  every reader isinstance-checks, so any non-ProjectAccess is this
    route = project_access.project_route(event.path)
    if (project_access.is_reserved_path(event.path)
            and '<project_id>' in str(getattr(app.context.get('_route'), 'path', ''))):
        # /projects/library/jobs (or /projects/voice/…) reached a project route with a reserved segment as its id: no
        # such project.
        raise NotFoundError(project_gate.PROJECT_NOT_FOUND)
    scope = _request_scope_of(event.raw_event, method, event.path, template)
    if route is not None:
        # Powertools' `<project_id>` group captures exactly this path segment, so
        # the gate and the route address one project.
        project_id, rest = route
        level = project_access.required_level(method, rest)
        access = _project_access_for(project_id, caller, level, scope,
                                     reach_a_stopped_delete=method == 'DELETE' and not rest)
    app.append_context(**{_CALLER_CONTEXT_KEY: caller, _ACCESS_CONTEXT_KEY: access, _SCOPE_CONTEXT_KEY: scope})
    return next_middleware(app)


app.use(middlewares=[project_access_middleware])

#: The POSTs that answer data and write nothing, so no write audit row (shared/write_audit.py); a literal, read by
#: api/test/test_write_audit_contract.py. The chat context is also in ``_POSTED_READS`` (its warm-cache resolution).
_UNAUDITED_POSTS = frozenset({
    'POST /projects/<project_id>/chat-context', 'POST /projects/<project_id>/feedback-preview',
    'POST /projects/<project_id>/personas/evidence-pack', 'POST /projects/library/context',
    # (8.00.00, Q5) a document's text checked, not saved (the assistant's update_document card).
    'POST /projects/<project_id>/documents/<document_id>/quote-check',
    # (REVIEW-3 documents-01) a new document's text checked (the assistant's create_document card).
    'POST /projects/<project_id>/documents/quote-check',
})
# Every accepted write of this API (projects, documents, the library, review links, the company personas,
# prioritization) gets its audit row, in the request's workspace or the deployment's voc-projects (D4, G136).
audit_writes = write_audit.middleware(tables={'/': 'PROJECTS_TABLE'}, reads=_UNAUDITED_POSTS)
app.use(middlewares=[audit_writes])


def _request_caller() -> Caller:
    caller = app.context.get(_CALLER_CONTEXT_KEY)
    if not isinstance(caller, Caller):
        # Unreachable: the middleware sets it for every routed request.
        raise AuthorizationError('Caller identity could not be determined')
    return caller


def _request_scope() -> ProjectScope:
    """The scope the middleware resolved for this request (``DEPLOYMENT`` until the flip, 3h-S12)."""
    return project_request_scope.held_scope(app.context)


def _require_ai_writing(project_id: str, doc_type: object, workspace: WorkspaceScope | None) -> ai_mode.AiMode | None:
    """403 with a coaching message unless the AI may write ``doc_type`` here (shared/ai_writing.py), the project's
    owner read in ``workspace`` (the request's scope).

    Only prfaq / prd are gated, and (8.00.00) a custom document for an autonomous caller. An autonomous call (agent,
    plan step, MCP token) writes for the person it acts as AND for the project's owner when that is someone else (an
    agent hands its project to a category owner): both must work AI-driven. Answers the caller's mode it read (None
    for an ungated type).
    """
    kind = ai_writing.writing_kind(app.current_event.raw_event)
    if not ai_writing.is_gated(doc_type, kind):
        return None
    subject = _request_caller().subject
    table = get_aggregates_table()
    caller_mode = ai_writing.require_ai_writing(table, subject, doc_type, kind)
    if kind == ai_writing.KIND_AUTONOMOUS:
        for owner in ai_writing.written_for(subject, (_gate_meta(project_id, workspace) or {}).get('owner_sub'))[1:]:
            ai_writing.require_ai_writing(table, owner, doc_type, kind)
    return caller_mode


def _require_autonomous_edit_allowed(project_id: str, document_id: str, workspace: WorkspaceScope | None) -> None:
    """An agent, plan step or MCP token editing a PR/FAQ / PRD, or (8.00.00) a custom document, is AI writing for its
    person (the document read in ``workspace``, the request's scope).

    A person's own PUT (the editor, or an assistant card they approved) is their text and
    stays allowed in every mode, so the document is read only for an autonomous caller.
    """
    if ai_writing.writing_kind(app.current_event.raw_event) != ai_writing.KIND_AUTONOMOUS:
        return
    _require_ai_writing(project_id, stored_document_type(project_id, document_id, workspace=workspace), workspace)


def _document_saver(workspace: WorkspaceScope | None) -> Saver:
    """Who saves a document's text in this request (8.00.00, Q4; shared/document_save_checks.py): the caller's own
    category and source access in the request's scope, never wider, and whether they are an autonomous writer (an
    agent, plan step or MCP token), whose PR/FAQ or PRD has its quotations checked. Nothing is read until a save cites
    a review its document does not list, or an autonomous writer saves one."""
    autonomous = ai_writing.writing_kind(app.current_event.raw_event) == ai_writing.KIND_AUTONOMOUS
    return document_saver(_caller_category_scope, workspace=workspace, autonomous=autonomous)


def _request_access() -> ProjectAccess:
    access = app.context.get(_ACCESS_CONTEXT_KEY)
    if not isinstance(access, ProjectAccess):
        # Unreachable for a gated route; fail closed if it ever is.
        raise AuthorizationError('You do not have permission to manage this project')
    return access


# ---- The prioritization board's per-project checks ------------------------
#
# /projects/prioritization* is a workspace route the middleware skips, but every
# row names ONE project (`project_id`) and carries that project's document ids.
# So the board applies the same policy per row: composing or recomposing needs
# EDIT on the project, scoring needs VIEW, and the page read only returns rows
# whose project the caller can VIEW. Admins skip every check, exactly as the gate.

# BatchGetItem's per-request key ceiling.
_GATE_BATCH_SIZE = 100
# Retries of UnprocessedKeys before failing closed. A refusal to answer is the
# safe failure here: treating an unread project as visible would leak it.
_GATE_BATCH_ATTEMPTS = 5
_GATE_BATCH_BACKOFF_SECONDS = 0.05


def _gate_meta_batch_chunk(table, project_ids: list[str], workspace: WorkspaceScope | None) -> dict[str, dict]:
    """Gate projections for up to 100 projects of ``workspace``, keyed by project id.

    Issued on the RESOURCE's client, which (like the ballot transaction's) takes and
    returns native Python values rather than `{'S': ...}` wire types.
    """
    client = table.meta.client
    gate_read = [
        project_access.meta_gate_read(project_id, PROJECT_DELETION_ATTRIBUTE, workspace=workspace)
        for project_id in project_ids
    ]
    request: dict[str, Any] = {
        table.name: {
            'Keys': [read['Key'] for read in gate_read],
            'ConsistentRead': True,
            'ProjectionExpression': gate_read[0]['ProjectionExpression'],
            'ExpressionAttributeNames': gate_read[0]['ExpressionAttributeNames'],
        }
    }
    metas: dict[str, dict] = {}
    for attempt in range(_GATE_BATCH_ATTEMPTS):
        if attempt:
            # AWS's guidance for UnprocessedKeys: back off before re-asking.
            time.sleep(_GATE_BATCH_BACKOFF_SECONDS * 2 ** attempt)
        response = client.batch_get_item(RequestItems=request)
        for item in (response.get('Responses') or {}).get(table.name, []):
            pk = item.get('pk') if isinstance(item, dict) else None
            if (project_id := project_id_of(pk, workspace=workspace)) is not None:
                metas[project_id] = item
        unprocessed = response.get('UnprocessedKeys') or {}
        if not unprocessed.get(table.name, {}).get('Keys'):
            return metas
        request = unprocessed
    logger.error('Project access check left keys unprocessed after %d attempts',
                 _GATE_BATCH_ATTEMPTS)
    raise ServiceError('Failed to check project access')


def _viewable_project_ids(project_ids: Iterable[str], caller: Caller, scope: ProjectScope) -> set[str]:
    """Which of ``project_ids`` the (non-admin) caller may VIEW in the request's ``scope`` (the board's rows are that
    scope's own board's, `_board_pk`, 3h-S3c).

    Each distinct id is read once. A missing or tombstoned META is not viewable.
    """
    table = get_projects_table()
    if not table:
        raise ConfigurationError('Projects table not configured')
    distinct = sorted({pid for pid in project_ids if pid})
    viewable: set[str] = set()
    for start in range(0, len(distinct), _GATE_BATCH_SIZE):
        metas = _gate_meta_batch_chunk(table, distinct[start:start + _GATE_BATCH_SIZE], scope.workspace)
        # The caller's OWN view (``member_allows``): a row only the admin bypass shows is hidden here, and the board
        # read audits that elevation once, in ``_rows_hidden_from_caller``.
        viewable.update(
            project_id for project_id, meta in metas.items()
            if not is_project_tombstone(meta)
            and project_access.resolve_access(meta, caller, workspace=scope.workspace,
                                              membership=scope.membership).member_allows(project_access.LEVEL_VIEW)
        )
    return viewable


def _board_pk() -> str:
    """The board's partition in voc-aggregates for the request's scope: the deployment's ``PRIORITIZATION``, or the
    workspace's own copy of it (``WS#{ws}#PRIORITIZATION``, 3h-S3c), which holds that workspace's rows, ballots,
    scoring setup and legacy scores, and nothing else."""
    return scoped_pk(_request_scope().workspace, PRIORITIZATION_PK)


def _board_admin(caller: Caller) -> bool:
    """Whether ``caller`` sees every row of the board: the deployment's ``admins`` group on the deployment's board,
    only the workspace's admin role on a workspace's (shared/project_access.py ``admin_bypass``), as the gate."""
    return project_access.admin_bypass(caller, _request_scope().membership)


def _ballots_pk() -> str:
    """(8.00.00, G164) The ballots' own partition for the request's scope (``PRIORITIZATION_BALLOTS``, a workspace's
    ``WS#{ws}#PRIORITIZATION_BALLOTS``; shared/prioritization_ballots.py): where every ballot is written."""
    return ballots_pk(_request_scope().workspace)


def _ballot_partitions(table) -> tuple[str, ...]:
    """The partitions a row's ballots are read and deleted in: the ballots' own, and the board's while the scope's
    move is not done (its marker, one strongly consistent GetItem; scripts/projects/move_ballots.py writes it once no
    ballot is left in the board's partition)."""
    if ballots_moved(table, _request_scope().workspace):
        return (_ballots_pk(),)
    return (_ballots_pk(), _board_pk())


def _row_ballots_condition(pk: str, row_id: str) -> Any:
    """The key condition of one row's ballots in one of the scope's ballot partitions (``BALLOT#{row_id}#…``)."""
    return Key('pk').eq(pk) & Key('sk').begins_with(f'{BALLOT_SK_PREFIX}{row_id}#')


def _require_board_admin() -> None:
    """403 unless the caller administers the board: on the deployment's, the ``admins`` group as before
    (``require_admin``); on a workspace's, only that workspace's admin role, never the deployment's group (a two-path
    gate, pinned by test_route_admin_gates.py)."""
    if _request_scope().workspace is None:
        require_admin(app.current_event.raw_event)
    else:
        _require_workspace_board_admin()


def is_board_admin() -> bool:
    """Whether ``_require_board_admin`` lets the caller through: the gate itself, run, never a second reading of the
    claims. The board's answer says it as ``board_admin``, so the page offers the board admin's controls (the scoring
    setup's editor, a row's delete) exactly to whom their routes accept (test_board_routes_workspace.py pins them
    together, role by role). In a workspace it shows what ``admin_bypass`` would allow without auditing it: a member
    platform admin's elevation is audited when a board admin route acts on it, not on every board read."""
    if _request_scope().workspace is not None:
        return project_access.shows_admin_bypass(_request_caller(), _request_scope().membership)
    try:
        _require_board_admin()
    except AuthorizationError:
        return False
    return True


def _require_workspace_board_admin() -> None:
    """403 unless the caller is the request's workspace's admin (shared/project_access.py ``admin_bypass``)."""
    if not project_access.admin_bypass(_request_caller(), _request_scope().membership):
        raise AuthorizationError('Admin access required')


def _require_row_project_edit(project_id: str, *, for_cleanup: bool = False) -> None:
    """EDIT on the project a row is composed from; 404 without view, 403 view-only. ``for_cleanup``: the board
    admin's delete of a row whose project was deleted still passes (7.198.00)."""
    _project_access_for(project_id, _request_caller(), project_access.LEVEL_EDIT, _request_scope(),
                        for_cleanup=for_cleanup)


def _require_project_exists(project_id: str, workspace: WorkspaceScope | None) -> None:
    """404 unless the project's META exists in ``workspace`` and is not a tombstone.

    The projects API's middleware has already read META for every caller of a project route (for a deployment
    admin since 7.197.00, in the gate since 7.198.00: shared/project_gate.py ``_require_live_for_admin``); this
    second, cheap read stays for the routes that write a record keyed to the project before they look it up, so none
    of them writes for a project that does not exist.

    The company persona library's container is reached only through ``/company-personas``,
    whose admin-only writes create its META first (``ensure_company_personas_meta``); the
    gate's META read treats it as missing on purpose, so it is not read here.
    """
    if is_company_container(project_id):
        return
    meta = _gate_meta(project_id, workspace)
    if not meta or is_project_tombstone(meta):
        raise NotFoundError(project_gate.PROJECT_NOT_FOUND)


#: The artifact rows the methodology and the document's other evidence read (shared/methodology.py's steps and the
#: reference documents, ``document_has_other_evidence``), in partition order.
METHODOLOGY_PREFIXES: Final = tuple(sorted({*methodology.ARTIFACT_PREFIXES, *REFERENCE_DOCUMENT_PREFIXES}))


def _methodology_items(project_id: str, *, workspace: WorkspaceScope | None) -> list[dict]:
    """The keys of one project's artifacts, enough for shared/methodology.py (no content read), in ``workspace``'s
    project (the request's scope): one consistent ``begins_with`` query per artifact prefix, so the partition's META,
    jobs' notes, comments and any other row are never read (tenet 7: a project's partition grows with its work). The
    queries run side by side (shared/concurrency.py ``ordered_map``, results in prefix order), so the request waits for
    the slowest, not their sum."""
    table = get_projects_table()
    pk = Key('pk').eq(project_pk(project_id, workspace=workspace))

    def under(prefix: str) -> list[dict]:
        return query_all(table, {
            'KeyConditionExpression': pk & Key('sk').begins_with(prefix),
            'ConsistentRead': True,
            # A persona's evidence marker too (8.00.00): the methodology warns of personas with none behind them.
            'ProjectionExpression': 'sk, document_id, persona_id, #evidence',
            'ExpressionAttributeNames': {'#evidence': 'evidence'},
        })

    return [item for rows in ordered_map(under, METHODOLOGY_PREFIXES) for item in rows]


def _started_job(
    project_id: str, job_type: str, config_key: str, config: dict,
    *, precheck: Callable[[], None] | None = None, **kwargs,
) -> str:
    """Record a job for ``project_id`` as the calling user, and return its id.

    EVERY route that starts an async job records it through here, which is what
    makes two properties hold for all of them rather than for the ones somebody
    remembered:

    * The project EXISTS before any JOB row is written. The access gate has
      already refused a non-admin who cannot view the project (and so a missing
      project, as 404); this read was added when the gate still decided a deployment admin without reading META, so
      an admin hitting a mistyped id left a JOB row (and an async Lambda invocation) behind for a project that was
      never there. Since 7.197.00 the middleware reads it for an admin too; this one stays as the job store's own
      guard.
    * The job carries `initiated_by`: the subject of the caller whose request was
      gated. Jobs run later, under the Lambda's role, on behalf of someone; the
      membership that allowed the start can change before the job finishes, and
      this is the one durable record of who that someone was.

    ``precheck`` runs after the existence read and before the row: a route's
    synchronous "would this job only fail?" check (F1, the no-feedback 400), so
    a missing project still answers 404 rather than 400.

    The project and the job row are the request's scope's (3h-S8): the deployment's until the flip, a workspace's
    for the job routes threaded there (``JOB_ROUTES``; every other job route is refused there by name, and its worker
    refuses the work too, shared/jobs.py ``job_handler``).
    """
    workspace = _request_scope().workspace
    _require_project_exists(project_id, workspace)
    if precheck is not None:
        precheck()
    # The job config carries the starter's model profile (and never a client-sent one), so the job
    # Lambda / every Step Functions step runs on the same models as the request (shared/model_profile.py).
    model_profile.stamp_config(config)
    _stamp_requester_mode(config)
    # The request's scope's job row, as `_job_event` names the same workspace.
    job_id, _ = create_job(
        project_id, job_type, config_key, config,
        initiated_by=_request_caller().subject, workspace=workspace, **kwargs,
    )
    return job_id


def _job_event(fields: dict[str, Any]) -> dict[str, Any]:
    """A project job's worker event or state machine input: ``fields``, its workspace named only by
    shared/workspace_routing.py ``workspace_payload`` (since 7.29.00), from the request's resolved membership (3h-S8:
    the deployment's until the flip, so exactly ``fields`` as before).

    The seam with assistant plans: a plan's project-job wait reads the job row where this event puts it, so the wait
    follows the same seam (agents/plan_waits.py ``SEAM_KINDS``, agents/conductor/plan_decide.py);
    agents/test/test_plan_workspace_waits.py pins that the two move together."""
    return workspace_payload(fields, _request_scope().context)


def _stamp_requester_mode(config: dict) -> None:
    """(8.00.00, G179) The caller's way of working on a job's config (shared/artifact_ai_mode.py): what the job makes
    with AI records it, for the leadership view's With AI split. A client-sent value is dropped."""
    artifact_ai_mode.stamp_config(config, artifact_ai_mode.requester_mode(
        get_aggregates_table(), _request_caller().subject, ai_writing.writing_kind(app.current_event.raw_event)))


def _started_assist(project_id: str, job_type: str, config: dict) -> Response:
    """Start a project assist job (shared/assist_jobs.py) and answer 202 ``{success, job_id, status}``.

    The worker runs ``ASSIST_WORK[job_type]``; the client polls
    ``GET /projects/{id}/jobs/{job_id}``. Every synchronous refusal (400/403/404)
    has already been answered by the caller, and the project's existence is
    checked here for the admin the gate decides without a META read, in the request's scope (3h-S8: the job row
    and its event name the request's workspace; a work not ``per_workspace`` still refuses one in the worker,
    shared/assist_jobs.py).
    """
    scope = _request_scope()
    _require_project_exists(project_id, scope.workspace)
    # A revision the pass applies, or a proposal its starter saves, records the starter's way of working (8.00.00).
    _stamp_requester_mode(config)
    started = assist_jobs.start(
        project_pk(project_id, workspace=scope.workspace), job_type, config,
        worker_function=assist_jobs.worker_function(),
        initiated_by=_request_caller().subject, project_id=project_id, workspace=scope.context,
    )
    return assist_jobs.accepted(started)


def _rows_hidden_from_caller(rows_by_id: dict[str, dict]) -> set[str]:
    """Row ids whose project the caller cannot VIEW (none for an admin).

    A row with no readable `project_id`, or whose project META is missing or
    tombstoned, is hidden from non-admins: fail closed.
    """
    caller = _request_caller()
    scope = _request_scope()
    if not rows_by_id:
        return set()
    # An admin in their own right sees every row (no META read); a member platform admin first as their membership
    # does, and only rows that hides need the elevation, audited then (``_board_admin``: ``admin_bypass``).
    if project_access.shows_admin_bypass(caller, scope.membership) and not project_access.is_elevated(scope.membership):
        return set()
    viewable = _viewable_project_ids(
        (
            project_id for row in rows_by_id.values()
            if isinstance(project_id := row.get('project_id'), str)
        ),
        caller, scope,
    )
    hidden = {
        row_id for row_id, row in rows_by_id.items()
        if row.get('project_id') not in viewable
    }
    return set() if hidden and _board_admin(caller) else hidden

# Environment - Job Lambda function names
PERSONA_GENERATOR_FUNCTION = os.environ.get('PERSONA_GENERATOR_FUNCTION', '')
DOCUMENT_GENERATOR_FUNCTION = os.environ.get('DOCUMENT_GENERATOR_FUNCTION', '')
DOCUMENT_MERGER_FUNCTION = os.environ.get('DOCUMENT_MERGER_FUNCTION', '')
PERSONA_IMPORTER_FUNCTION = os.environ.get('PERSONA_IMPORTER_FUNCTION', '')

# Leave one MiB of headroom under Lambda's six-MiB synchronous response limit.
MAX_CHAT_CONTEXT_LAMBDA_RESPONSE_BYTES = 5 * 1024 * 1024
_CHAT_CONTEXT_PATH_SUFFIX = '/chat-context'


def validate_persona_count(value, default=3):
    """Validate persona count parameter.

    The ceiling is shared: the avatar fan-out's worker count and the image-model client's
    connection pool both size themselves against it, so it cannot live here as a literal.
    """
    return validate_int(
        value, default=default, min_val=1, max_val=MAX_PERSONAS_PER_GENERATION
    )


# ============================================
# Project CRUD Routes
# ============================================

@app.get("/projects")
@tracer.capture_method
def api_list_projects():
    """The project list — or, with ``?ids=a,b``, those projects' details in ONE read.

    The batch form is the Prioritization board's: one request instead of one
    ``GET /projects/{id}`` per project. Reusing this explicitly wired route adds no
    API Gateway resource (VocApiStack sits near CloudFormation's 500 ceiling).
    """
    params = app.current_event.query_string_parameters or {}
    scope = _request_scope()
    if 'ids' in params:
        return get_project_details(parse_project_detail_ids(params.get('ids') or ''), _request_caller(),
                                   workspace=scope.workspace, membership=scope.membership)
    return list_projects(_request_caller(), workspace=scope.workspace, membership=scope.membership)


@app.post("/projects")
@tracer.capture_method
def api_create_project():
    """Create a project in the request's scope (in a workspace ``create_project`` refuses a viewer and an agent of
    another run's scope).
    With the projects' switch off (an existing deployment before its migration) one asked from a workspace other than
    default is refused on the server, 400 (shared/project_request_scope.py ``refuse_project_create_elsewhere``): it
    would land in the deployment's rows."""
    refuse_project_create_elsewhere(app.current_event.raw_event)
    scope = _request_scope()
    return create_project(json_object_body(app), _request_caller(), workspace=scope.workspace,
                          membership=scope.membership)


@app.get("/projects/<project_id>")
@tracer.capture_method
def api_get_project(project_id: str):
    scope = _request_scope()
    return get_project(project_id, _request_caller(), workspace=scope.workspace, membership=scope.membership)


@app.post("/projects/<project_id>/chat-context")
@tracer.capture_method
def api_project_chat_context(project_id: str):
    body = json_object_body(app)
    scope = _request_scope()
    return get_project_chat_context(
        project_id, body.get('selected_document_ids', []), _request_caller(),
        workspace=scope.workspace, membership=scope.membership,
    )


@app.put("/projects/<project_id>")
@tracer.capture_method
def api_update_project(project_id: str):
    return update_project(project_id, json_object_body(app), workspace=_request_scope().workspace)


@app.delete("/projects/<project_id>")
@tracer.capture_method
def api_delete_project(project_id: str):
    """Delete the project in the request's scope (``delete_project``; a workspace's since 3h-S4 part 2)."""
    scope = _request_scope()
    workspace = scope.workspace
    result = delete_project(project_id, workspace=workspace, actor=_delete_actor(), source=scope.context)
    if result.get('recorded') is False:
        # A finished delete whose audit row is there: nothing was written, and the project is gone (7.199.00).
        raise NotFoundError(project_gate.PROJECT_NOT_FOUND)
    # Its rows stay in the prioritization partition; their open room votes must not
    # (best effort, `shared.voting_session_close`; the ballot routes also refuse them). On its own scope's board only
    # (7.301.00): a workspace's project never closes the deployment's vote of a row of the same project id.
    close_project_sessions(get_aggregates_table(), project_id, workspace=workspace)
    return result


# ============================================
# Sharing Routes (visibility, members, owner)
# ============================================

@app.put("/projects/<project_id>/visibility")
@tracer.capture_method
def api_set_project_visibility(project_id: str):
    return set_project_visibility(project_id, json_body_value(app), workspace=_request_scope().workspace)


@app.get("/projects/<project_id>/members")
@tracer.capture_method
def api_list_project_members(project_id: str):
    scope = _request_scope()
    return get_project_members(project_id, _request_caller(), workspace=scope.workspace, membership=scope.membership)


@app.get("/projects/<project_id>/members/candidates")
@tracer.capture_method
def api_member_candidates(project_id: str):
    params = app.current_event.query_string_parameters or {}
    return search_member_candidates(project_id, params.get('q', ''), workspace=_request_scope().workspace)


@app.post("/projects/<project_id>/members")
@tracer.capture_method
def api_add_project_member(project_id: str):
    return add_project_member(project_id, json_body_value(app), _request_caller(), workspace=_request_scope().workspace)


@app.put("/projects/<project_id>/members/<member_sub>")
@tracer.capture_method
def api_update_project_member(project_id: str, member_sub: str):
    return update_project_member(project_id, member_sub, json_body_value(app), workspace=_request_scope().workspace)


@app.delete("/projects/<project_id>/members/<member_sub>")
@tracer.capture_method
def api_remove_project_member(project_id: str, member_sub: str):
    return remove_project_member(
        project_id, member_sub, _request_caller(), _request_access(), workspace=_request_scope().workspace,
    )


@app.post("/projects/<project_id>/owner")
@tracer.capture_method
def api_transfer_project_owner(project_id: str):
    scope = _request_scope()
    return transfer_project_owner(project_id, json_body_value(app), _request_caller(), workspace=scope.workspace,
                                  membership=scope.membership)


# ============================================
# Persona Routes
# ============================================

@app.post("/projects/<project_id>/personas/import")
@tracer.capture_method
def api_import_persona(project_id: str):
    """Import a persona from an image, a PDF or pasted text - runs as background job."""
    return _start_persona_import(project_id, json_object_body(app))


def _start_persona_import(project_id: str, body: dict) -> dict:
    """Validate an import body and start its job (the project route and the company library)."""
    content = body.get('content', '')
    media_type = body.get('media_type', '')
    # INVARIANT (tested): validated BEFORE create_job, so a refused import leaves
    # no job row behind, no Lambda invoke and no Bedrock spend. Rejecting only
    # inside the job would still cost all three per attempt, and the user would
    # watch a job run and fail instead of being told at the click. The rules live
    # in shared/persona_import.py because the job checks them again.
    input_type = validate_import_config(body.get('input_type'), content, media_type)
    # A PDF's text is read here, with the Documents Library's extraction (G187), so the job gets text, never the file.
    pdf = input_type == 'pdf'
    config = {
        'input_type': input_type,
        'content': pdf_text(content) if pdf else content,
        'media_type': PDF_MEDIA_TYPE if pdf else media_type,
        **({PDF_TEXT_FLAG: True} if pdf else {}),
    }
    job_id = _started_job(project_id, 'import_persona', 'import_config', config)
    invoke_lambda_async(PERSONA_IMPORTER_FUNCTION, _job_event({
        'project_id': project_id,
        'job_id': job_id,
        'import_config': config
    }))
    return {'success': True, 'job_id': job_id, 'status': 'running', 'message': 'Persona import started.',
            # An import cites no customer feedback: said at the start, like every methodology step.
            'methodology': persona_evidence_marker.import_start()}


@app.put("/projects/<project_id>/personas/<persona_id>")
@tracer.capture_method
def api_update_persona(project_id: str, persona_id: str):
    return update_persona(project_id, persona_id, json_object_body(app), workspace=_request_scope().workspace)


@app.put("/projects/<project_id>/personas/<persona_id>/protection")
@tracer.capture_method
def api_set_persona_protection(project_id: str, persona_id: str):
    """Protect a persona (or release it): a replace regeneration keeps a protected one."""
    return projects.set_persona_protection(project_id, persona_id, json_object_body(app),
                                           workspace=_request_scope().workspace)


@app.delete("/projects/<project_id>/personas/<persona_id>")
@tracer.capture_method
def api_delete_persona(project_id: str, persona_id: str):
    return _delete_persona_as_caller(project_id, persona_id)


def _delete_actor() -> dict[str, str]:
    """The request's caller, an agent / MCP token / plan as such: who is deleting (``shared.delete_audit``), and who
    wrote a product field (``field_meta``), added a product source (``created_by``) or asked for a prototype build
    (``REQUESTED_BY_CONFIG``)."""
    return actor_from_event(app.current_event.raw_event)


def _delete_persona_as_caller(project_id: str, persona_id: str) -> dict:
    """``delete_persona`` recorded as the request's caller (the project route and the company library)."""
    return delete_persona(project_id, persona_id, workspace=_request_scope().workspace, actor=_delete_actor())


@app.post("/projects/<project_id>/personas/<persona_id>/notes")
@tracer.capture_method
def api_add_persona_note(project_id: str, persona_id: str):
    return add_persona_note(project_id, persona_id, json_object_body(app), workspace=_request_scope().workspace)


@app.post("/projects/<project_id>/personas/<persona_id>/regenerate-avatar")
@tracer.capture_method
def api_regenerate_persona_avatar(project_id: str, persona_id: str):
    """202 + an assist job; the 404 for a missing persona stays synchronous. In the request's scope (3h-S6): the
    persona checked there, the job its workspace's, and its work regenerates there (``_avatar_assist_work``)."""
    require_persona(project_id, persona_id, workspace=_request_scope().workspace)
    return _start_avatar_assist(project_id, persona_id)


def _start_avatar_assist(project_id: str, persona_id: str) -> Response:
    return _started_assist(project_id, ASSIST_PERSONA_AVATAR, {'project_id': project_id, 'persona_id': persona_id})


@app.post("/projects/<project_id>/feedback-preview")
@tracer.capture_method
def api_preview_feedback(project_id: str):
    """The persona / research wizards' live "N reviews match" (``mode``: estimate | exact), of the request's scope's
    feedback (3h-S8, part 5)."""
    body = json_object_body(app)
    filters = {
        **feedback_filters_from_body(body),
        'date_basis': validate_date_basis(body.get('date_basis')),
        category_access.SCOPE_CONFIG_KEY: _caller_category_scope(),
    }
    return projects.preview_feedback(project_id, filters, body.get('mode'), body.get('purpose', 'personas'),
                                     workspace=_request_scope().workspace)


@app.post("/projects/<project_id>/personas/generate")
@tracer.capture_method
def api_generate_personas(project_id: str):
    """Start async persona generation."""
    return _start_persona_generation(project_id, json_object_body(app))


def _start_persona_generation(project_id: str, body: dict) -> dict:
    """Validate a generation body and start its job (the project route and the company library)."""
    filters = {
        **feedback_filters_from_body(body),
        'date_basis': validate_date_basis(body.get('date_basis')),
        'persona_count': validate_persona_count(body.get('persona_count')),
        'custom_instructions': body.get('custom_instructions', ''),
        # Forward the user's selected language so the persona generator's Bedrock
        # call emits Korean (or whatever locale) names + descriptions, matching
        # the rest of the project. Without this, generated personas were always
        # English even when Settings → Language was set to 한국어.
        'response_language': body.get('response_language'),
        # generate_personas already honoured this flag, but it never reached the filters
        # dict, so every request paid for the image model.
        #
        # Validated, not coerced. Every other field here is defaulted or validated, and
        # this one gates billed image-model calls: `"false"` from a form post or an
        # over-eager serialiser means "no avatars" to the caller, so accepting it as True
        # bills N image generations nobody asked for, silently. So an explicit
        # non-boolean is a 400, while an omitted field still means "avatars on" and no
        # existing client changes behaviour. (JSON `null` reads as absent — dict.get
        # cannot tell it from a missing key.)
        #
        # Deliberately API/script-only: no SPA caller sends it, and the frontend type
        # does not declare it. The dashboard always wants avatars, so there is no UI to
        # add; this exists for scripted and backfill callers that want personas without
        # paying for images. Not an oversight — if the SPA ever grows a "skip avatars"
        # toggle, that is when the field earns a place in the TS type.
        'generate_avatars': validate_bool(
            body.get('generate_avatars'), default=True, field='generate_avatars'
        ),
        # Append instead of replace; validated like the avatar flag. Absent means keep (8.00.00, D5): a replace
        # deletes personas someone may have reviewed, so only an explicit false asks for it. The job always gets the
        # bool, so its own reading (projects._is_additive) never meets an absent key from this route.
        'keep_existing_personas': validate_bool(
            body.get('keep_existing_personas'), default=True, field='keep_existing_personas'
        ),
        category_access.SCOPE_CONFIG_KEY: _caller_category_scope(),
        # Who started it: a replace run records the personas it deletes as theirs.
        projects.REQUESTED_BY_FILTER: _delete_actor(),
        # Feedback-board requests as a separate evidence source (opt-in, shared/feature_request_context.py).
        **feature_request_context.evidence_options(body),
    }
    workspace = _request_scope().workspace
    # 400 before any job row or invoke when nothing matches (F1): the job
    # would only fail with this same message after the caller had moved on.
    job_id = _started_job(
        project_id, 'generate_personas', 'filters', filters, ttl_minutes=30*24*60,
        precheck=lambda: ensure_persona_feedback(filters, workspace=workspace),
    )
    invoke_lambda_async(PERSONA_GENERATOR_FUNCTION, _job_event({
        'project_id': project_id,
        'job_id': job_id,
        'filters': filters
    }))
    return {'success': True, 'job_id': job_id, 'status': 'running', 'message': 'Persona generation started.'}


# ============================================
# Document Routes
# ============================================

#: The research job's own ceiling on executed web searches (shared/agentic_search.py MAX_TOTAL_QUERIES).
MAX_RESEARCH_WEB_QUERIES = 8


def _web_query_cap(body: dict) -> dict:
    """``{'web_query_cap': n}`` when the caller capped the job's web searches, else ``{}``.

    An agent step sends what its run's web budget granted (agents/nodes/web.py).
    Anything but an int in 0..8 is ignored (the job's own ceiling applies).
    """
    value = body.get('web_query_cap')
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_RESEARCH_WEB_QUERIES:
        return {}
    return {'web_query_cap': value}


@app.post("/projects/<project_id>/research")
@tracer.capture_method
def api_run_research(project_id: str):
    """Start research via Step Functions."""
    body = json_object_body(app)
    research_config = {
        'question': body.get('question', 'What are the main customer pain points?'),
        'title': body.get('title', ''),
        # Each a list of strings, absent or null read as all, else a 400 before any job (7.618.00).
        'sources': validate_string_list(body.get('sources'), 'sources'),
        'categories': validate_string_list(body.get('categories'), 'categories'),
        'sentiments': validate_string_list(body.get('sentiments'), 'sentiments'),
        # (8.00.00) The subcategories its categories are narrowed to (an agent's scope), else a 400.
        **subcategory_selection(body),
        # A bool, a negative, digits past six or no whole number is a 400; a window is bounded and stored (7.617.00,
        # 7.618.00).
        'days': validate_requested_days(body.get('days'), default=RESEARCH_FEEDBACK_DAYS),
        'date_basis': validate_date_basis(body.get('date_basis')),
        'selected_persona_ids': body.get('selected_persona_ids', []),
        'selected_document_ids': body.get('selected_document_ids', []),
        'response_language': body.get('response_language'),
        # ON when omitted (research grounds itself on
        # the public web by default; skipped when the gateway is not deployed).
        # Otherwise strict boolean (mirrors the stream side's Zod validation):
        # an explicit false, null or the string "false" keeps it off.
        'use_web_search': body.get('use_web_search', True) is True,
        **_web_query_cap(body),
        # (8.00.00) An agent's, plan step's or MCP client's run that names no flag inherits it from the personas and
        # documents it reads (shared/feature_request_context.py).
        **feature_request_context.evidence_options(body, inherit=_inherits_board_requests()),
        # No copy of the whole body (7.618.00): nothing reads one, and a job's export carried it.
        category_access.SCOPE_CONFIG_KEY: _caller_category_scope(),
    }
    # The research workflow is the only path (8.00.00): the stack always sets its ARN
    # (lib/stacks/api-projects-lambda.ts), and the synchronous fallback, which could not read the feedback boards, is
    # gone. Without it nothing starts: a 500 before any read, job row or paid run.
    state_machine_arn = os.environ.get('RESEARCH_STATE_MACHINE_ARN', '')
    if not state_machine_arn:
        raise ConfigurationError('Research workflow not configured')
    workspace = _request_scope().workspace
    # The methodology is read before anything starts: a failed read is a 500 with no job and no paid run.
    # Research reads personas only when some are selected: say so when it runs without.
    selected_personas = research_config['selected_persona_ids']
    assessment = methodology.assess('research', _methodology_items(project_id, workspace=workspace),
                                    used={'personas': bool(selected_personas)},
                                    read_persona_ids=({str(i) for i in selected_personas}
                                                      if isinstance(selected_personas, list) else None))
    # 400 before any job row or execution when nothing matches (F1).
    job_id = _started_job(
        project_id, 'research', 'research_config', research_config, status='pending',
        precheck=lambda: ensure_research_feedback(research_config, workspace=workspace),
    )
    boto3.client('stepfunctions').start_execution(
        stateMachineArn=state_machine_arn,
        name=job_id,
        input=json.dumps(_job_event({'job_id': job_id, 'project_id': project_id,
                                     'research_config': research_config}))
    )
    return {'success': True, 'job_id': job_id, 'status': 'pending', 'message': 'Research started.',
            'methodology': assessment}


DEFAULT_GENERATED_DOC_TYPE = 'prd'

# What POST /projects/{id}/document accepts in `doc_type`. Mirrored in the
# frontend's `DocType` union; `test_doc_type_lockstep.py` fails if the two drift.
#
# ⚠️ WIDENING THIS TUPLE TAKES THREE FURTHER EDITS, and only the generator's is gated.
# Adding a member here and to `DocType` together leaves `tsc` at exit 0 and the
# lockstep tests green (measured).
#
# THE GENERATOR: `CHAIN_DOC_TYPES` in lambda/jobs/document_generator/handler.py must
# gain an entry (step builder + assembler); `test_document_generator_dispatch.py` fails
# until it does, and an unmapped type fails the job before any model call.
#
# THE PICKER is the other, and it is benign by comparison — dead capability rather than
# wrong content, but still an edit the widening needs.
# `frontend/src/pages/ProjectDetail/DocWizard.tsx` names its members as LITERALS:
# `hasPrfaq`/`hasPrd`, the two `toggleDocType('...')` buttons in `renderFinalStep`, the
# `bothSelected`/`singleTitle`/`singleSubmitLabel` copy, and `useDocWizardDrafts`' brief's
# `doc_type` ternary — all written as a PRD-or-PR-FAQ binary, so a third member selected
# alone falls into the PR-FAQ branch: labelled as one by the copy, and drafted as one by
# `suggest-brief`. `tsc` accepts a narrower argument to `includes`/`filter`, so the
# widening compiles clean while the picker keeps offering the OLD set (measured): the new
# type is accepted here but never offered to a user. That file documents this from its
# own side, beside the literals.
#
# THE WIRE TYPE is the third: `ProjectDocument.document_type` in
# `frontend/src/api/types.ts` restates the doc types as literals and is a SUPERSET of
# `DocType` (it also carries `research`, `custom`, `product_report`, `prototype`, which
# this route never accepts). The generator writes that field straight from `doc_type`, so
# a widened `DocType` produces rows the wire type does not admit — latent, since `tsc` is
# clean until some code makes the two unions meet, at which point it is a TS2322.
# Referencing `DocType` there would remove the edit; it was ruled out while a
# Kiro-export lockstep test parsed that union as literals (deleted with the Export /
# MCP tab), and the reason still sits at the field.
#
# ⚠️ NOT FOUR. The generator serves four doc types (`prd`, `prfaq`,
# `build_prototype`, `product_report`) and this route's docstring names the
# latter two, which reads like an argument for admitting them here. It isn't:
#   * `build_prototype` and `product_report` have their OWN routes
#     (POST .../build-prototype, POST .../product-report). Each builds its own
#     `doc_config` with its own hardcoded `doc_type` and validates its own
#     inputs before invoking the generator directly.
#   * `api_generate_document` has no internal callers — the only occurrence of
#     the symbol in `lambda/` is its own `def`.
#   * The only frontend caller types the field as `DocType`, declared once in
#     `frontend/src/api/types.ts` (issue #381).
# So narrowing this route cannot affect prototype building or product reports,
# while widening it would re-open here the unvalidated entry those two
# deliberately avoid. The docstring sentence is about which generator paths stay
# single-shot, not about what this route accepts.
#
# NOT SHARED with POST .../documents/suggest-brief, which reads `doc_type`
# unchecked too (`projects.suggest_document_brief`). There the value only picks a
# prompt label (`'PR-FAQ' if doc_type == 'prfaq' else 'PRD'`) and never reaches a
# key, a job type or a routing decision, so an unrecognised value mislabels one
# prompt rather than writing an unrecognised sort key — a different blast radius,
# and a separate change if it is wanted.
GENERATED_DOC_TYPES = ('prd', 'prfaq')


def _validated_doc_type(raw: Any) -> str:
    """Resolve the `doc_type` a document-generation request asked for.

    This one body field steers the job type (`generate_{doc_type}`), the
    execution path (chain vs single-shot invoke) and the generator's DynamoDB
    sort key (`{doc_type.upper()}#{doc_id}`) — and every attempt bills a Bedrock
    call, which is why it is matched rather than coerced.

    Absent (or JSON null — `dict.get` cannot tell one from the other) means
    `prd`, which is the behaviour this route has always had. Anything outside
    GENERATED_DOC_TYPES is a 400: matched EXACTLY, with no case folding or
    trimming, because the generator compares the value with `==` and the value
    it does not recognise still becomes half of a sort key.
    """
    if raw is None:
        return DEFAULT_GENERATED_DOC_TYPE
    if raw not in GENERATED_DOC_TYPES:
        # Type name but NOT the value, following `validate_bool`'s reasoning in
        # shared/api.py: the type is the diagnostic a caller sending `[]` or `7`
        # needs, while the value is unbounded caller input that echoing back
        # buys nothing they do not already have. The resolver's ValidationError
        # handler logs this same message, so the type reaches CloudWatch too.
        raise ValidationError(
            f'doc_type must be one of: {", ".join(GENERATED_DOC_TYPES)} '
            f'(got {type(raw).__name__})'
        )
    return raw


@app.post("/projects/<project_id>/document")
@tracer.capture_method
def api_generate_document(project_id: str):
    """Generate PRD or PR-FAQ document.

    Runs as a Step Functions workflow when DOCUMENT_STATE_MACHINE_ARN is set:
    each LLM step is its own Lambda invocation, so long CJK documents don't
    overrun the 15-minute Lambda ceiling. Falls back to the legacy single-shot
    async Lambda invoke when the state machine isn't configured.

    `build_prototype` and `product_report` doc_types stay on the single-shot
    Lambda path (they aren't multi-step LLM chains) — a statement about the
    generator's dispatch, NOT about this route's input: see
    GENERATED_DOC_TYPES above for why this route accepts two values.
    """
    # The file's existing helper rather than a third spelling of it: it already
    # answers 400 for the three ways this body can fail to be an object
    # (unparseable, absent, parses-to-not-a-dict), and hand-rolling a subset here
    # omitted its unparseable-JSON branch — `{not json` raised JSONDecodeError at
    # the `json_body` read and the catch-all reported a malformed REQUEST as a
    # server fault. See its docstring for the full reasoning.
    body = json_object_body(app)
    # Validated BEFORE create_job, so a rejected request leaves no job row
    # describing work nobody will do, and bills no Bedrock call.
    doc_type = _validated_doc_type(body.get('doc_type'))
    _require_ai_writing(project_id, doc_type, _request_scope().workspace)
    title, _ = split_versioned_title(body.get('title', 'Untitled'))
    # A COPY, so the resolved values reach the stored config without rewriting
    # the request as received: `json_body` is a cached_property, and mutating it
    # would mean any later read (middleware, an audit log, a second handler
    # read) silently sees this route's rewrite rather than what the caller sent.
    #
    # The resolved value has to be in it either way — the generator's own
    # `doc_config.get('doc_type', 'prd')` reads an explicit null as null rather
    # than as the default, and a null crashes it on `.upper()` after the job row
    # already exists.
    # (8.00.00) An agent's, plan step's or MCP client's request that names no board-requests flag inherits it from the
    # documents and personas it reads; a person's keeps the explicit default, off (shared/feature_request_context.py).
    options = feature_request_context.document_options(body, inherit=_inherits_board_requests())
    # Feedback ON unless the body says false (M1): a headless POST that names no
    # data sources still grounds the document in customer evidence.
    options['data_sources'] = methodology.data_sources_with_defaults(options['data_sources'])
    doc_config = {
        **body, 'doc_type': doc_type, 'title': title,
        # Bounded and stored, as research's: the job and the no-feedback check read one window (7.616.00); a bool, a
        # negative, digits past six or no whole number is a 400 (7.617.00, 7.618.00).
        'days': validate_requested_days(body.get('days'), default=DOCUMENT_FEEDBACK_DAYS),
        # The feedback lists it names, each a list of strings within the caps, else a 400 before any job (7.620.00).
        **validated_feedback_lists(body),
        **options,
        category_access.SCOPE_CONFIG_KEY: _caller_category_scope(),
    }
    job_id, assessment = _start_document_generation(project_id, doc_config)
    return {'success': True, 'job_id': job_id, 'status': 'pending', 'message': f'{doc_type.upper()} generation started.',
            'methodology': assessment}


def _inherits_board_requests() -> bool:
    """Whether a request that names no board-requests flag inherits it (8.00.00): an agent's, a plan step's or an MCP
    client's, which build on the project's work without choosing; a person chooses in the wizard."""
    return ai_writing.writing_kind(app.current_event.raw_event) == ai_writing.KIND_AUTONOMOUS


def _start_document_generation(project_id: str, doc_config: dict) -> tuple[str, dict]:
    """Create the job row and start a validated PRD / PR-FAQ generation.

    Answers the job id and the request's methodology assessment (shared/methodology.py),
    which also rides in the job config so the generator can finish it on the document.
    The project's artifacts, the job row and its event are the request's scope's (3h-S8, part 4).
    """
    doc_type = doc_config['doc_type']
    items = _methodology_items(project_id, workspace=_request_scope().workspace)
    assessment = methodology.for_document_request(doc_type, items, doc_config)
    doc_config['methodology'] = assessment
    # A document with the feedback as its only evidence is refused on an empty window, as personas' are (7.616.00).
    job_id = _started_job(
        project_id, f'generate_{doc_type}', 'doc_config', doc_config, status='pending',
        precheck=lambda: ensure_document_feedback(doc_config, items, workspace=_request_scope().workspace),
    )

    state_machine_arn = os.environ.get('DOCUMENT_STATE_MACHINE_ARN', '')
    # The constant, not a second copy of its literal: a re-declared allowlist
    # here could disagree with the one the route validates against, sending a
    # newly accepted value down the single-shot path with nothing saying why.
    # After `_validated_doc_type` this is always true today, so the branch below
    # turns solely on the state machine being configured — it is kept because
    # "which doc types are multi-step chains" and "which doc types this route
    # accepts" are two questions that happen to share an answer, not one.
    is_chain = doc_type in GENERATED_DOC_TYPES

    if state_machine_arn and is_chain:
        boto3.client('stepfunctions').start_execution(
            stateMachineArn=state_machine_arn,
            name=job_id,
            input=json.dumps(_job_event({'job_id': job_id, 'project_id': project_id, 'doc_config': doc_config}))
        )
    else:
        invoke_lambda_async(DOCUMENT_GENERATOR_FUNCTION, _job_event({
            'project_id': project_id,
            'job_id': job_id,
            'doc_config': doc_config
        }))
    return job_id, assessment


# ============================================
# Decision records (docs/decisions-and-release-watch.md)
# ============================================

@app.post("/projects/<project_id>/decisions")
@tracer.capture_method
def api_create_decision(project_id: str):
    """Create a decision document (edit access, enforced by the project middleware), in the request's scope."""
    workspace = _request_scope().workspace
    return decision_records.create_decision(get_projects_table(), project_id, json_object_body(app), _request_caller(),
                                            workspace=workspace)


@app.put("/projects/<project_id>/decisions/<document_id>")
@tracer.capture_method
def api_update_decision(project_id: str, document_id: str):
    """Edit a decision in place, in the request's scope; ``expected_revision`` guards a stale editor (409)."""
    workspace = _request_scope().workspace
    return decision_records.update_decision(
        get_projects_table(), project_id, document_id, json_object_body(app), _request_caller(), workspace=workspace)


@app.post("/projects/<project_id>/decisions/<document_id>/pursue")
@tracer.capture_method
def api_pursue_decision(project_id: str, document_id: str):
    """Seed the PR/FAQ chain from a Pursue decision: the ordinary PR/FAQ generation,
    with the decision as its first reference document. A user action, never automatic. In the request's scope (3h-S8,
    part 4): its decision is read there, the job starts there and the seeded job is noted on that decision."""
    workspace = _request_scope().workspace
    _require_ai_writing(project_id, 'prfaq', workspace)
    table = get_projects_table()
    decision = decision_records.stored_decision(table, project_id, document_id, workspace=workspace)
    doc_config = {
        **decision_records.pursue_doc_config(decision, json_object_body(app)),
        category_access.SCOPE_CONFIG_KEY: _caller_category_scope(),
    }
    job_id, assessment = _start_document_generation(project_id, doc_config)
    decision_records.record_seeded_prfaq(table, decision, job_id, workspace=workspace)
    return Response(
        status_code=202,
        content_type=content_types.APPLICATION_JSON,
        body=json.dumps({'success': True, 'job_id': job_id, 'status': 'pending', 'methodology': assessment}),
    )


@app.post("/projects/<project_id>/documents")
@tracer.capture_method
def api_create_document(project_id: str):
    """A custom document, or a hand-written PR/FAQ / PRD (blank template, ``origin: human``).

    Writing one by hand is allowed in every way of working; an autonomous caller that
    files PR/FAQ / PRD text, or (8.00.00) a custom document (MCP ``documents_create``, an agent's
    ``custom_llm`` step), is AI writing and is gated like any other. A body that names no type is a
    custom document (``create_document``'s default), so the gate reads it as one."""
    body = json_object_body(app)
    caller = _request_caller()
    workspace = _request_scope().workspace
    if ai_writing.writing_kind(app.current_event.raw_event) == ai_writing.KIND_AUTONOMOUS:
        _require_ai_writing(project_id, body.get('document_type', ai_writing.CUSTOM_DOC_TYPE), workspace)
    # A saved focus group, and (8.00.00) a hand-written PR/FAQ / PRD, keep only the cited reviews their saver may see
    # (shared/focus_group_documents.py, shared/human_documents.py): in a workspace, its categories and its reviews.
    categories = _caller_category_scope() if body.get('document_type') in CITING_DOC_TYPES else None
    # Every created text's citations stay in its lineage, an autonomous PR/FAQ's or PRD's quotations checked (Q4).
    return create_document(project_id, body, creator_sub=caller.subject, category_scope=categories,
                           workspace=workspace, saver=_document_saver(workspace))


@app.post("/projects/<project_id>/documents/merge")
@tracer.capture_method
def api_merge_documents(project_id: str):
    """Merge multiple documents."""
    body = json_object_body(app)
    output_type = body.get('output_type', 'custom')
    if not isinstance(output_type, str) or output_type not in MERGE_OUTPUT_TYPES:
        raise ValidationError(
            f'output_type must be one of: {", ".join(MERGE_OUTPUT_TYPES)} '
            f'(got {type(output_type).__name__})'
        )
    _require_ai_writing(project_id, output_type, _request_scope().workspace)
    # Always a copy carrying the starter's scope (never the request body itself), and the feedback lists it names,
    # each a list of strings within the caps, else a 400 before any job (7.620.00); its window bounded and stored, a
    # bool, a negative or no whole number a 400, as a document's generation (7.621.00).
    merge_config = {**body, 'days': validate_requested_days(body.get('days'), default=DOCUMENT_FEEDBACK_DAYS),
                    **validated_feedback_lists(body), category_access.SCOPE_CONFIG_KEY: _caller_category_scope(),
                    # (8.00.00) The board requests: as named (validated), else inherited from the documents it merges
                    # (the merger decides, jobs/document_merger/handler.py).
                    **{key: value for key, value in feature_request_context.evidence_options(body, inherit=True).items()
                       if value is not None}}
    if output_type in MERGE_VERSIONED_DOCUMENT_TYPES:
        title, _ = split_versioned_title(
            body.get('title', 'Merged Document'),
        )
        merge_config = {**merge_config, 'title': title}

    job_id = _started_job(
        project_id,
        'merge_documents',
        'merge_config',
        merge_config,
        status='pending',
    )
    invoke_lambda_async(DOCUMENT_MERGER_FUNCTION, _job_event({
        'project_id': project_id,
        'job_id': job_id,
        'merge_config': merge_config,
    }))
    return {
        'success': True,
        'job_id': job_id,
        'status': 'pending',
        'message': 'Document merge started.',
    }


@app.put("/projects/<project_id>/documents/<document_id>")
@tracer.capture_method
def api_update_document(project_id: str, document_id: str):
    """``{title?, content?, edit_id?, expected_revision?, revise_job_id?}``: one new version.

    ``revise_job_id`` = the "Revise from comments" pass whose proposal the person accepted on the
    canvas: the server checks the pass (docs/document-review.md) and records ``edit_kind`` ``revise``,
    ``edited_by`` them and the job id (D4), or answers 400. ``edit_kind`` is the server's to record:
    one in the body is ignored, like any other key the route does not read.
    """
    body = json_object_body(app)
    revise_job_id = document_history.validated_revise_job_id(body.get('revise_job_id'))
    workspace = _request_scope().workspace
    _require_autonomous_edit_allowed(project_id, document_id, workspace)
    proposal = None if revise_job_id is None else document_revision.ProposalSave(
        job_id=revise_job_id, job=_project_job_row(project_id, revise_job_id, workspace=workspace),
        caller_sub=_request_caller().subject, actor=actor_from_event(app.current_event.raw_event))
    return update_document(project_id, document_id, body, proposal=proposal, workspace=workspace,
                           saver=_document_saver(workspace))


@app.post("/projects/<project_id>/documents/<document_id>/quote-check")
@tracer.capture_method
def api_check_document_text(project_id: str, document_id: str):
    """``{content}`` → ``{content, quotes}``: the text a save over the document would store, its quotations checked
    as a model's are (8.00.00, Q5; ``check_document_text``). A read that carries a body: it writes nothing. The
    assistant's ``update_document`` card shows its answer, so the person approves the exact text their save stores."""
    workspace = _request_scope().workspace
    saver = document_saver(_caller_category_scope, workspace=workspace, autonomous=True)
    return check_document_text(project_id, document_id, json_object_body(app), workspace=workspace, saver=saver)


@app.post("/projects/<project_id>/documents/quote-check")
@tracer.capture_method
def api_check_new_document_text(project_id: str):
    """``{content}`` → ``{content, quotes}``: the text a new custom document would be created with, its quotations
    checked as a model's are (REVIEW-3 documents-01; ``check_new_document_text``). A read that carries a body: it
    writes nothing. The assistant's ``create_document`` card shows its answer. ``project_id``: gated by the access
    middleware (edit, as the create), in the request's workspace."""
    saver = document_saver(_caller_category_scope, workspace=_request_scope().workspace, autonomous=True)
    return check_new_document_text(project_id, json_object_body(app), saver=saver)


@app.get("/projects/<project_id>/documents/<document_id>/versions")
@tracer.capture_method
def api_document_versions(project_id: str, document_id: str):
    """Every version of a document, newest first, with content (open / compare)."""
    return get_document_versions(project_id, document_id, workspace=_request_scope().workspace)


@app.post("/projects/<project_id>/documents/<document_id>/versions/<version_id>/restore")
@tracer.capture_method
def api_restore_document_version(project_id: str, document_id: str, version_id: str):
    """Restore = a NEW version carrying that version's content; nothing is rewritten (a prototype: Back to vN)."""
    workspace = _request_scope().workspace
    _require_autonomous_edit_allowed(project_id, document_id, workspace)
    return restore_document(project_id, document_id, version_id, json_object_body(app),
                            actor=actor_from_event(app.current_event.raw_event), workspace=workspace,
                            saver=_document_saver(workspace))


@app.delete("/projects/<project_id>/documents/<document_id>")
@tracer.capture_method
def api_delete_document(project_id: str, document_id: str):
    return delete_document(project_id, document_id, workspace=_request_scope().workspace, actor=_delete_actor())


_MAX_TARGET_PROJECT_ID_LENGTH = 128


@app.post("/projects/<project_id>/documents/<document_id>/duplicate")
@tracer.capture_method
def api_duplicate_document(project_id: str, document_id: str):
    """Copy a document into another project.

    The gate already required EDIT on the source (a POST); EDIT on the target is
    checked here with the same 404/403 answers, so a caller cannot learn that a
    private target exists. Nothing is moved or deleted.
    """
    body = json_object_body(app)
    target = body.get('target_project_id')
    if (
        not isinstance(target, str) or not target or target != target.strip()
        or len(target) > _MAX_TARGET_PROJECT_ID_LENGTH
    ):
        raise ValidationError('target_project_id is required')
    scope = _request_scope()
    # The gate reads the target's META for every caller (an admin's since 7.198.00): a missing target is its 404.
    _project_access_for(target, _request_caller(), project_access.LEVEL_EDIT, scope)
    return duplicate_document(project_id, document_id, target, workspace=scope.workspace)


# ============================================
# Job Routes
# ============================================

@app.get("/projects/<project_id>/jobs/<job_id>")
@tracer.capture_method
def api_get_job_status(project_id: str, job_id: str):
    return _job_status(project_id, job_id)


def _project_job_row(project_id: str, job_id: str, *, workspace: WorkspaceScope | None) -> dict | None:
    """The project's job row in ``workspace`` (config included: never answered as is), or None."""
    # Consistent: an assist's first poll lands milliseconds after its start wrote the row.
    item = get_scoped_item(get_jobs_table(), {'pk': project_pk(project_id, workspace=workspace), 'sk': f'JOB#{job_id}'},
                           workspace, ConsistentRead=True)
    return item or None


def _job_status(project_id: str, job_id: str) -> dict:
    """A job's status in the request's scope (3h-S8)."""
    item = _project_job_row(project_id, job_id, workspace=_request_scope().workspace)
    if not item:
        raise NotFoundError('Job not found')
    return {
        'success': True, 'job_id': job_id, 'status': item.get('status'),
        'progress': item.get('progress', 0), 'current_step': item.get('current_step'),
        'job_type': item.get('job_type'), 'created_at': item.get('created_at'),
        'updated_at': item.get('updated_at'), 'completed_at': item.get('completed_at'),
        'error': item.get('error'), 'error_code': item.get('error_code'), 'result': item.get('result'),
        'initiated_by': item.get('initiated_by'),
    }


JOBS_LIST_LIMIT = 50
# Job rows expire (TTL), so a project's partition stays small; the cap only bounds
# a pathological one. Read in full because the sort key is `JOB#{random id}`.
JOBS_LIST_SCAN_CAP = 1000


def _project_job_rows(project_id: str, *, workspace: WorkspaceScope | None) -> list[dict]:
    """The project's job rows in ``workspace``, newest ``created_at`` first, at most JOBS_LIST_LIMIT.

    The sort key orders by a random job id, so a key-ordered page of 50 was neither
    the newest 50 nor in time order. Every row is read (bounded by the scan cap) and
    sorted by its creation time; a row without one sorts last. Assist rows
    (``assist_*``) are request plumbing, not work a user started, so they are left
    out before the limit. In a workspace (3h-S8) every page is read through its view of voc-jobs
    (shared/scoped_query.py ``iter_partition``; without one the Query sent before).
    """
    items = iter_partition(workspace, get_jobs_table(), 'pk', project_pk(project_id, workspace=workspace),
                           max_items=JOBS_LIST_SCAN_CAP)
    rows = [row for row in items if not assist_jobs.is_assist_job_type(row.get('job_type'))]
    rows.sort(key=lambda row: str(row.get('created_at') or ''), reverse=True)
    return rows[:JOBS_LIST_LIMIT]


@app.get("/projects/<project_id>/jobs")
@tracer.capture_method
def api_list_jobs(project_id: str):
    return _job_list(project_id)


def _job_list(project_id: str) -> dict:
    jobs = [{
        'job_id': i.get('job_id') or i.get('sk', '').removeprefix('JOB#') or None,
        'job_type': i.get('job_type'), 'status': i.get('status'),
        'progress': i.get('progress', 0), 'current_step': i.get('current_step'),
        'created_at': i.get('created_at'), 'updated_at': i.get('updated_at'),
        'completed_at': i.get('completed_at'), 'error': i.get('error'), 'error_code': i.get('error_code'),
        'result': i.get('result'), 'initiated_by': i.get('initiated_by'),
    } for i in _project_job_rows(project_id, workspace=_request_scope().workspace)]
    return {'success': True, 'jobs': jobs}


@app.delete("/projects/<project_id>/jobs/<job_id>")
@tracer.capture_method
def api_delete_job(project_id: str, job_id: str):
    """Delete a job row; a prototype draft's job is a Discard (its record and its object first, 8.00.00)."""
    workspace = _request_scope().workspace
    if prototype_draft_discard.is_draft_job(_project_job_row(project_id, job_id, workspace=workspace)):
        _discard_draft_objects(project_id, job_id, workspace)
    return _delete_job_row(project_id, job_id, workspace=workspace)


def _discard_draft_objects(project_id: str, job_id: str, workspace: WorkspaceScope | None) -> None:
    """A draft's Discard before its job row goes: its delete recorded, every version of its object deleted, in
    ``workspace``'s (shared/prototype_draft_discard.py)."""
    store = projects.prototype_store(workspace=workspace)
    prototype_draft_discard.discard_draft_objects(store.table, store.s3, store.bucket, project_id, job_id,
                                                  actor=_delete_actor(), workspace=workspace)


def _delete_job_row(project_id: str, job_id: str, *, workspace: WorkspaceScope | None) -> dict:
    """Delete one job row of the project in ``workspace`` (a missing row is no error); the job DELETE (the request's
    scope, 3h-S8 part 5) and a draft's Discard. In a workspace through its view of voc-jobs, which refuses a key
    outside it; without one the request sent before."""
    scoped_calls(get_jobs_table(), workspace).delete_item(
        Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'JOB#{job_id}'})
    return {'success': True}


# ============================================
# Prioritization Routes
# ============================================
#
# A ROW is the thing that gets scored, and a row is a PROJECT'S SET OF DOCUMENTS.
# One ballot per reviewer per row, not one shared score map, and not one row per
# document — a project whose PRD and PR/FAQ describe one idea used to appear twice
# and be scored twice, and a room voting from their phones scored whichever half
# the QR happened to sit on.
#
# Storage lives in ONE partition, with the identity in the sort key (the keys are declared
# once in `shared.prioritization_keys`, which the anonymous ballots handler imports too):
#
#     pk is 'PRIORITIZATION'
#     sk is 'ROW#{row_id}'                       — the row: which documents it holds
#     sk is 'BALLOT#{row_id}#user:{cognito_sub}' — one reviewer's ballot ON that row
#
# Why this shape:
#   * A reviewer's save is a single `update_item` on its OWN key, so two
#     reviewers saving at the same moment cannot lose each other's edits. The
#     previous shape was a read-modify-write of one shared `scores` map, which
#     silently dropped the slower writer's numbers and recorded nobody's name.
#   * The page's read stays ONE paginated query on `pk = 'PRIORITIZATION'`,
#     which returns the ROWS, every ballot and the legacy `SCORES` item in the
#     same call — so the page learns what each row holds without a second round
#     trip per row. Partitioning per row would instead cost one read per row, on
#     a page that already fans out per project.
#   * The reviewer segment is namespaced by KIND ('user:' here, 'anon:' in
#     `ballots_handler`) so an anonymous ballot can never land on a signed-in
#     reviewer's key.
#
# Parsing assumption: row ids and Cognito subjects are both server-minted and
# contain no '#', which is what makes `BALLOT#{id}#{kind}:{subject}` safely
# splittable. BOTH halves are CHECKED against that assumption rather than trusted
# — row ids in `shared.row_ids.validated_row_id` (and, at the point one is minted, in
# `shared.row_ids.validated_row_id`), the reviewer subject in
# `_caller_reviewer_subject`. A '#' in either half mis-splits the key silently:
# the write succeeds, the ballot becomes unreadable, and a phantom row id appears
# in `aggregates`.
#
# Scale ceiling: ballots grow as rows x reviewers inside a single partition. That
# suits a team-sized backlog (tens of projects, tens of reviewers) and is read in
# one paginated query. A much larger deployment would need re-keying — e.g. a
# partition per period, or per row once the read is already fanned out — not a
# bigger page size. Making a row a project rather than a document is itself a
# reduction: the partition now grows with projects, not with every document of
# every project.

# The pre-ballot item: one map of document_id -> score, written by every
# reviewer. Read through (INVARIANT: nothing looks lost) and migrated away entry
# by entry on first write, so there is no migration script to run.

REVIEWER_KIND_USER = 'user'

# The DEFAULT row of a project: the one every project with scorable documents gets
# without anybody performing a setup step.
#
# DERIVED from the project id rather than minted at random, which is what makes
# "ask for the default row twice and get the same row" true by construction rather
# than by a read-then-write that two simultaneous callers would both lose. The
# create is an idempotent conditional write on this exact key; a second caller's
# condition fails and it is handed the row that already exists.
#
# Phase 2 adds rows for other combinations. Those get minted ids under the same
# prefix; nothing here assumes a row id is derivable from its project, which is
# why the row record carries `project_id` as a field and the read never parses it
# back out of the id.
DEFAULT_ROW_ID_PREFIX = 'row_'
DEFAULT_ROW_ID_SUFFIX = '_default'

# How many random bytes a NON-default row's id carries, and how one is spelled.
#
# Minted server-side, never accepted from a caller, for the reason
# `shared.row_ids.validated_row_id` records at length: the row id becomes the FIRST SEGMENT
# of every ballot sort key on that row, so a caller-chosen id puts the shape of that
# key under a caller's control. Hex under the same DEFAULT_ROW_ID_PREFIX namespace,
# so every row id in the partition reads alike and none of them can contain the '#'
# the key is split on.
#
# The DEFAULT suffix is deliberately NOT appended: a minted id must never be able to
# collide with the derived default id of any project, and `_default_row_id` is the
# only thing that composes that spelling.
ROW_ID_BYTES = 16

# `ROW_FROZEN_AT_FIELD` (`first_ballot_at`): the mark a row carries once a ballot has
# landed on it, and what the composition change asserts about.
#
# THIS ATTRIBUTE IS THE FREEZE'S RACE HALF. A composition change is one conditional
# `update_item` carrying `attribute_not_exists(first_ballot_at)`, so the DATABASE is
# what refuses a change racing the first ballot — a read of a ballot count followed
# by a write would land in the gap and leave a row whose documents nobody balloting
# on it ever saw. Written by the ballot save in the SAME transaction as the ballot
# itself (`_ballot_transact_items`), which is what makes "the first ballot froze it"
# true at the instant the ballot lands rather than on a later reconciliation.
#
# IT IS NOT THE WHOLE FREEZE, because it has an epoch: ballots written by the code
# deployed before this attribute existed stamped nothing, and nothing migrates a
# mark in until the next save against that row. So "is this row frozen?" is the
# mark OR a stored value-bearing ballot (`_is_frozen_row`,
# `_row_holds_a_value_bearing_ballot`) — the recompose asks the ballots before its
# conditional write, and the page read answers off the ballots it already holds.
# Asking the mark alone recomposes exactly the rows that already carry real votes.
#
# `if_not_exists`, so it records the FIRST ballot and every later one leaves it
# alone: it is the freeze instant, not a last-modified stamp.
#
# `ROW_BALLOT_WRITES_FIELD` (`ballot_writes`): how many ballot writes a row has taken. Not a reviewer count and not shown to
# anybody — it exists so a DELETE can be fenced on the row not having changed
# between the read that enumerated its ballots and the write that removes them (see
# `api_delete_prioritization_row`). Incremented with `ADD` in the ballot
# transaction, so two concurrent ballots each move it.
#
# `BALLOT_TRANSACT_ROW_INDEX`: where the ROW's write sits in the ballot transaction
# `_ballot_transact_items` builds — the ballot's own write is first, the row's second.
#
# Named because the save READS THE CANCELLATION REASON AT THIS INDEX. A
# `TransactionCanceledException` does not mean a condition failed (contention and
# throttling cancel with it too, and botocore does not retry it: see
# `shared.aws.cancelled_by_condition`), and the only condition in that transaction is on the
# row, so "the row went away" is a claim about this position specifically rather
# than about the exception.

# What a `TransactItems[].Update` accepts, per the DynamoDB API — a NARROWER set than
# `update_item` takes, which is why it is stated. `_ballot_transact_items` spreads the
# kwargs `_ballot_update_kwargs` built for `update_item` into one of these, so a
# resource-only key added there later (`ReturnValues`, `ReturnConsumedCapacity`) would
# have DynamoDB reject the whole transaction. CHECKED against rather than filtered:
# dropping such a key silently would discard part of what that function decided to
# write while still answering 200. Checked with a raise rather than an `assert`, so it
# survives `python -O` and logs like every other failure here.
#
# `TableName` is supplied by the caller of this list rather than by the kwargs.
TRANSACT_UPDATE_KEYS = frozenset({
    'TableName',
    'Key',
    'UpdateExpression',
    'ConditionExpression',
    'ExpressionAttributeNames',
    'ExpressionAttributeValues',
    'ReturnValuesOnConditionCheckFailure',
})

# How many documents one row may hold. A row is a project's scorable documents
# plus its latest prototype, and the composition is stored verbatim and read back
# on every page load. Generous next to any real project (a handful of PRDs and
# PR/FAQs) and small enough that a row stays one readable item.
MAX_ROW_DOCUMENT_IDS = 25

# The fields every ballot save stamps whatever the reviewer expressed: which ROW
# it is for, whose it is, and when it was written. Everything else on a ballot is
# a value the reviewer entered, which is what makes "did this save store anything
# a reviewer expressed?" answerable from the write itself — see
# `_writes_a_reviewer_value`, which subtracts these.
#
# `row_id`, not `document_id`: a ballot is about a row now, and stamping the old
# field name would leave the record claiming to be about a document it is not.
BALLOT_STAMP_FIELDS = ('row_id', 'reviewer', 'updated_at')

# The axes a reviewer scores are the board's scoring setup (its scope's: the deployment's or a workspace's)
# (`shared/prioritization_axes.py`, `pk=PRIORITIZATION, sk=CONFIG`, or a workspace's `WS#{ws}#PRIORITIZATION`), read per
# request. DEFAULT_SCORE_AXES — the four built-ins — is only the default for
# helpers called without a setup; every route passes the stored one.
DEFAULT_SCORE_AXES = axes_mod.BUILTIN_AXIS_IDS

# Sliders are 0-5. Out-of-range numbers are clamped rather than refused: the
# value is bounded either way and a clamp keeps a save from failing wholesale
# over one axis.
MIN_AXIS_VALUE = 0
MAX_AXIS_VALUE = 5
# The lowest value a save WRITES: the sliders' first position. Below it is the
# unscored 0, which a save treats as "leave unchanged" (see `_sets_axis`).
UNSCORED_FLOOR = 1

# A note is free text a reviewer types beside the sliders. Bounded because it is
# stored verbatim and read back on every page load.
#
# REFUSED rather than truncated when a save exceeds it (see
# `_validated_ballot_entry`). Truncating discarded the tail of a durable decision
# record while answering 200 — and a justification runs long exactly when it is
# doing the most work, with the conclusion at the end. Unlike an out-of-range axis
# there is no "bounded either way" defence: the discarded characters are content,
# not a number pushed to the nearest legal value. It is the same argument that
# refuses a non-string `notes` rather than coercing it to '', on the same field.
#
# Mirrored in the frontend as `MAX_NOTE_LENGTH`, which bounds the textarea, so the
# shipped page cannot compose a body this route refuses. The pair is pinned by
# `test_prioritization_note_bound_lockstep.py` — a bound enforced on one side only
# turns a refusal the page can no longer explain into a save that appears to do
# nothing.
MAX_BALLOT_NOTE_LEN = 2000

# How many ROWS one save may carry. Each one costs one ballot write. A save that
# scores something also pays the legacy migration, but that is bounded per
# INVOCATION rather than per row: one read of the `SCORES` item decides whether
# there is anything to retire at all (`_LegacyScores`), and only a deployment that
# actually holds pre-ballot entries then pays a row read plus a conditional delete
# per held document. An unbounded body would still turn a single invocation into
# hundreds of sequential ballot writes, with a Lambda timeout part way through
# leaving the save half-persisted behind a bare 500. The page scores a team-sized
# backlog, so a body larger than this is a client defect, and a 400 naming the
# bound is a better answer than a partially-applied save.
MAX_BALLOTS_PER_SAVE = 100

# How many query pages the read will follow. The module comment above documents
# the scale ceiling (rows x reviewers in one partition); this is what makes
# crossing it an observable, diagnosable event rather than a slowly-worsening GET
# that eventually times out on the page's primary read. Generous enough that the
# documented team-sized deployment can never reach it.
MAX_PRIORITIZATION_PAGES = 20

# How many ballots one row may hold and still be deletable together with them.
#
# DynamoDB caps a transaction at 100 items, and the delete spends items on the row
# record and, for a default row, one `ConditionCheck` on a sibling — so this is that
# ceiling minus the two the transaction reserves for itself. Not a product bound: a
# row is one project's set of documents, and a reviewer count that reaches this is a
# deployment far past the team-sized shape the partition itself is scaled for.
#
# Crossing it REFUSES rather than deleting in batches, which is the whole argument
# for the transaction: several writes would leave the ballots that did not fit in the
# first one orphaned between them, and an orphaned ballot is precisely what this path
# exists to make impossible.
MAX_ROW_BALLOTS_PER_DELETE = 98

# How many rows one project may hold.
#
# THE ONLY BOUND ON A ROUTE THAT ADDS ONE ROW PER CALL. `POST .../rows/compose` is
# open to any signed-in reviewer and deliberately produces a new row every time it is
# asked, so without this the partition the page reads WHOLE grows without limit under
# ordinary authorized requests — and `_read_prioritization_partition` raises past
# MAX_PRIORITIZATION_PAGES rather than truncating, which would take the prioritization
# page down FOR EVERYBODY rather than only for whoever composed the rows. That
# asymmetry is the reason the bound is here rather than left to API Gateway's throttle.
#
# Generous next to the product: a row is one combination of a project's documents, the
# page renders one line per row, and a backlog nobody can read on one screen is past
# the point where another row helps. Small enough that even every project holding this
# many leaves the whole-partition read inside its page budget.
#
# Crossing it REFUSES with a 409 naming the bound — the shape MAX_ROW_BALLOTS_PER_DELETE
# uses — rather than evicting an existing row: a row carries ballots, and deleting one
# to make room for another is a destructive act, which is admin-gated for that reason.
#
# The DEFAULT row is exempt. `POST .../rows` must keep answering for a project whose
# rows were all composed, because it is idempotent on a derived key and the page has
# no other way to get the row a project is entitled to.
MAX_ROWS_PER_PROJECT = 50

# How many document pages a row COMPOSITION will follow.
#
# This bounds a project's total STORED BYTES, not its document count. DynamoDB's 1MB
# page limit applies to the data read BEFORE a `ProjectionExpression` is applied, so
# the projection below cuts what crosses the wire and does nothing to the page count
# — and documents keep their body inline, so a handful of long ones page further
# than their number suggests.
#
# Generous on purpose, because of what happens when it binds: the refusal is a 409,
# which the page reads as settled and does not retry, so the project gets no row at
# all. A tight bound would spend that outcome on projects the product legitimately
# produces. A generous one costs nothing in the normal case of a single page, and
# further pages are paid only by a project already outside the shape the wizard
# creates.
#
# Its own constant rather than sharing the one above, because the two bound
# different things: that one a partition growing as rows x reviewers, this one one
# project's stored bytes. They happen to hold the same number today; a change to
# either should be reasoned about on its own terms rather than kept in step.
MAX_PROJECT_DOCUMENT_PAGES = 20


def _caller_reviewer_subject() -> str:
    """The authenticated Cognito subject of the caller, or raise (403).

    Thin wrapper over `shared.api.get_caller_subject` so both routes read the
    identity the same way. That helper fails CLOSED, which is the point: a
    placeholder such as 'unknown' would merge every reviewer without a readable
    subject into one bucket — precisely the defect per-reviewer ballots exist to
    remove — and would do so silently, writing a ballot that claims to be someone.

    Also CHECKS the no-'#' assumption rather than trusting it. The three silent
    corruptions a '#' in the subject causes are enumerated in the module comment
    above, beside the key format they are about, and not repeated here. Unreachable
    through the Cognito authorizer today (a `sub` is a v4 UUID); checked anyway
    because the assumption is load-bearing, document ids are already held to it, and
    it stops being free the moment the 'anon:' kind the key is namespaced for
    arrives — an anonymous identifier is whatever its implementer chooses.

    The message names the rule and never echoes the subject, which identifies a
    person and must not be logged (`get_caller_subject`'s own contract).

    BOTH ROUTES REFUSE, THE READ DELIBERATELY INCLUDED. Sharing this funnel means
    GET answers 403 too, which is a decision and not a side effect. The read
    writes nothing, so it is not refused to prevent corruption; it is refused
    because there is no honest answer. `scores` is a specific caller's own ballots
    and this caller has none that any read can address, so serving `{}` alongside a
    populated `aggregates` would show them an unscored backlog — the exact "the
    read failed and nobody has scored" ambiguity `api_get_prioritization_scores`
    now raises to remove — and the page would then look ordinary and usable while
    every save from it answers 403. A reviewer would re-enter scores into a form
    that cannot keep them. Degrading the read would turn one clear failure at the
    top of the page into a working-looking page that silently cannot record
    anything, and the realistic trigger (a deployment whose identity source is not
    Cognito) is exactly when an operator needs the loud version.

    Only '#' is checked, and ':' deliberately is NOT. The two characters are not
    alike: '#' is PARSED — `_parse_ballot_sk` splits on it, so a '#' inside the
    subject moves where the document id is taken to end — while ':' is only ever
    COMPOSED here, by `_reviewer_segment`, and nothing splits on it. `user:a:b`
    compares whole against the caller's segment and round-trips intact. Should a
    future 'anon:' kind ever need to read the kind back, it must split on the FIRST
    colon (`partition(':')`, which the writer controls), never the last: that keeps
    the kind unambiguous whatever the subject contains, so no guard is owed. Adding
    one would not be free — identity providers do mint subjects containing colons,
    and refusing them would lock out a whole deployment to protect an invariant
    that holds without the refusal.
    """
    subject = get_caller_subject(app.current_event.raw_event)
    if subject.startswith(project_access.DELEGATED_SUBJECT_PREFIX):
        subject = _delegated_reviewer()
    if '#' in subject:
        raise AuthorizationError(
            "Caller identity must not contain '#', the ballot sort-key delimiter"
        )
    return subject


def _delegated_reviewer() -> str:
    """An MCP token scores AS its minter (docs/mcp.md): the ballot is the minter's own, never a second one.

    A credential's own ``mcp:<token>`` subject would count as one more reviewer, so a person could vote
    once in the app and again per token. The minter comes from the stored token row (the
    ``voc:acting_subject`` claim, which only the MCP Lambda's IAM invoke sets beside an ``mcp:`` subject);
    a token minted before ``created_by`` existed acts for nobody and is refused (403).
    """
    caller = project_access.caller_from_claims(project_access.claims_from_event(app.current_event.raw_event), [])
    if not caller.subject:
        raise AuthorizationError('This credential does not act for a person, so it cannot score')
    return caller.subject


def _reviewer_segment(subject: str) -> str:
    """The kind-namespaced reviewer half of a ballot sort key."""
    return f'{REVIEWER_KIND_USER}:{subject}'


def _ballot_sk(row_id: str, subject: str) -> str:
    return f'{BALLOT_SK_PREFIX}{row_id}#{_reviewer_segment(subject)}'


def _row_record(
    row_id: str, project_id: str, document_ids: list[str], prototype_id: str, *, is_default: bool,
) -> dict:
    """A new row record as stored: created and updated now, and WITHOUT a `ttl` —
    the aggregates table expires anything carrying one, and a row is as durable as
    the ballots keyed to it."""
    now = now_iso()
    return {
        'pk': _board_pk(),
        'sk': _row_sk(row_id),
        'row_id': row_id,
        'project_id': project_id,
        'document_ids': document_ids,
        'prototype_id': prototype_id,
        'is_default': is_default,
        'created_at': now,
        'updated_at': now,
    }


def _row_sk(row_id: str) -> str:
    return f'{ROW_SK_PREFIX}{row_id}'


def _default_row_id(project_id: str) -> str:
    """The id of a project's default row.

    Derived, never minted: see DEFAULT_ROW_ID_PREFIX. The project id is already
    known to contain no '#' by the time this is called
    (`shared.row_ids.validated_row_id`), so the composed id is a legal first half of a
    ballot sort key.
    """
    return f'{DEFAULT_ROW_ID_PREFIX}{project_id}{DEFAULT_ROW_ID_SUFFIX}'


def _parse_ballot_sk(sk: str) -> tuple[str, str] | None:
    """Split a ballot sort key into (row_id, reviewer_segment).

    Returns None for anything that is not a ballot, so an unrelated item in the
    partition (a row record, the legacy SCORES map, or a future sibling) is
    skipped rather than misread as a ballot. The `rpartition` is safe because
    neither half contains '#' — an invariant the write path ENFORCES on both
    halves rather than assuming (see the module comment above). One parser for the
    partition's two readers (shared/prioritization_keys.py ``parse_ballot_sk``).
    """
    return parse_ballot_sk(sk)


def _validated_ballot_entry(entry: Any, axes: Iterable[dict] = axes_mod.DEFAULT_AXES) -> dict:
    """Check that a client-supplied score value can be a ballot.

    REFUSED rather than coerced, at every level the entry has. `_axis_value` and
    `validate_int` between them would turn `'nonsense'`, `null` or `[1, 2]` into a
    perfectly well-formed all-zero ballot, indistinguishable from a deliberate
    all-zero vote — which then inflates `reviewer_count` and drags every axis mean
    down in the aggregate this change introduces. Clamping a number is safe
    because the value is bounded either way; a value of the wrong TYPE means the
    caller expressed something other than what would be inferred, so the honest
    answer is a 400 (the distinction `validate_bool` in shared/api.py documents).

    The same argument applies to the FIELDS of an accepted entry, and refusing
    them here rather than at the write is what makes the up-front pass's promise
    ("nothing malformed can leave a multi-row save half-persisted") true:

    * An axis must be null (absent, left alone) or a number `shared.row_ids.is_clampable_number`
      will accept. An unparseable axis stored as a real 0 both invents a vote and
      DESTROYS the sender's own stored score, while answering 200.
    * `notes` must be null (absent, left alone) or a string. Coercing a non-string
      to `''` overwrote a note the reviewer had already saved — silent loss of a
      durable decision record on a success response.
    * `notes` must also be within MAX_BALLOT_NOTE_LEN. Truncating to the bound was
      the SAME silent loss on the SAME field: the reviewer was told their note
      saved and the tail was discarded, on a 200. The clamp/refuse line is drawn
      where it is because an out-of-range axis is bounded either way — 99 plainly
      means "as high as it goes" — while the characters past a note's bound are
      content, not a number pushed to the nearest legal value, and a justification
      runs long exactly when it is doing the most work. Refusing HERE rather than
      at the write is also what lets the note inherit the up-front pass's promise:
      an over-long note cannot leave a multi-row save half-persisted.

    None of the messages echoes the value: it is unbounded caller input a response
    body gains nothing by repeating (the reasoning `shared.row_ids.validated_row_id`
    and `validate_bool` both record). The note's message names the bound instead,
    which is the part a caller can act on.
    """
    if not isinstance(entry, dict):
        raise ValidationError(
            f'scores values must be objects, got {type(entry).__name__}'
        )
    if axes_mod.refused_ballot_keys(entry, axes, ('notes',)):
        # An archived metric, or an id-shaped key that is no metric: the setup
        # changed under an open page, or the client is wrong. Not echoed.
        raise ValidationError(
            'scores name a metric that is archived or does not exist; reload the '
            'page to get the current scoring setup'
        )
    for axis in axes_mod.active_axis_ids(axes):
        value = entry.get(axis)
        if value is None:
            continue
        if not is_clampable_number(value):
            raise ValidationError(
                f'{axis} must be a number between {MIN_AXIS_VALUE} and '
                f'{MAX_AXIS_VALUE}, or null to leave it unchanged'
            )
    notes = entry.get('notes')
    if notes is not None:
        if not isinstance(notes, str):
            raise ValidationError('notes must be a string, or null to leave it unchanged')
        if len(notes) > MAX_BALLOT_NOTE_LEN:
            raise ValidationError(
                f'notes must be at most {MAX_BALLOT_NOTE_LEN} characters'
            )
    return entry


def _readable_axis(entry: Any, axis: str) -> float | None:
    """The number an entry expressed for one axis, or None if it expressed none.

    THE one place that decides whether a stored value is a score, so that
    "what is this axis worth?" and "did anybody score this axis?" cannot answer
    from different rules. `_axis_value` and `_carries_axis` are both built on it,
    which is what keeps the read (`scores`) and the aggregate agreeing about the
    same stored value rather than agreeing by coincidence.

    None means NOTHING WAS EXPRESSED, which covers four cases: a non-dict entry, an
    absent or null axis, a value no number can be read out of (`'high'`, `''`,
    `[1, 2]`, `NaN`, `Infinity`), and a bool — `float(True)` is `1.0`, but a flag is not a
    slider position, the same reading `shared.row_ids.is_clampable_number` enforces on the way
    in. Everything the write path stores is an int, and DynamoDB hands numbers back
    as Decimal, both of which read cleanly.

    Unreadable is silence rather than zero on purpose. The write path refuses these
    values now, but the legacy map predates that check and was written by a handler
    with no type discipline; reading one as a 0 would put an invented lowest score
    in a field named for what a reviewer entered, and make it indistinguishable
    from the deliberate 0 that `_carries_axis` exists to keep distinguishable.

    So this and `shared.row_ids.is_clampable_number` answer the same question with different
    verdicts for the same input — `''` is refused on the way IN (400) and read as
    silence on the way OUT — and that asymmetry is the design, not a gap. Refusing is
    available on a write because there is a caller to tell; on a read the value is
    already stored, nobody is present to correct it, and the only choices are to
    invent a number or to say nothing. Making the read refuse instead would take a
    page down over one bad legacy entry.
    """
    if not isinstance(entry, dict):
        return None
    raw = entry.get(axis)
    if raw is None or isinstance(raw, bool):
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError, OverflowError):
        return None
    return value if math.isfinite(value) else None


def _axis_value(entry: Any, axis: str) -> float:
    """Read one axis out of a stored ballot or a legacy score map entry.

    Values come back from DynamoDB as Decimal and may be absent, so this
    normalises to float and reads anything the entry did not express as 0.0.

    0.0 here means ABSENT, and since #343 the frontend adopts that reading for
    ALL FOUR axes: `DEFAULT_SCORE` is 0 across the board, the slider renders a
    0 as "not scored" rather than borrowing a 3, and the team chips print a
    dash for a 0.0 mean. (Historically `time_to_market`'s frontend default was
    3 while its siblings were 0, so a stored ballot missing that one axis read
    back as a deliberate lowest-possible score — the divergence this paragraph
    used to document is the one #343 removed.)

    An axis is absent whenever the caller has never sent it (see `_readable_axis`
    for the exhaustive list), which happens three ways: a legacy entry predating
    the axis; any ballot whose first-ever save was partial, because the save only
    writes the axes it was given; and a legacy value no number can be read out of,
    which predates the validation that now refuses one. A reviewer who saves only
    `notes`, or only `impact`, therefore reads back `time_to_market: 0.0`, which
    the page now renders as unscored. Pinned by
    `test_a_notes_only_first_save_reads_back_a_zero_time_to_market`.

    Not corrected on the read: seeding an absent axis from the frontend's default
    would put a number nobody entered into a field named for what a reviewer
    scored, and the aggregate would then have no way to tell it from a vote. The
    aggregate instead asks `_carries_axis` and skips what was never scored, which
    is the same distinction made where it can be made honestly. For the same
    reason a legacy entry that expressed no score at all is not read through into
    `scores` (see `api_get_prioritization_scores`) rather than shown as four zeros.
    """
    value = _readable_axis(entry, axis)
    return value if value is not None else 0.0


def _carries_axis(entry: Any, axis: str) -> bool:
    """Whether an entry expressed a score for one axis at all.

    Distinct from `_axis_value(entry, axis) == 0`, which cannot tell a deliberate
    zero from silence — the distinction the aggregate depends on. Null counts as
    absent, matching the save path (which skips a null axis rather than clamping
    it) and the legacy map (whose entries predate axes that did not exist yet); so
    does a value that is not a readable number, because 0 is then invented rather
    than expressed (see `_readable_axis`).
    """
    return _readable_axis(entry, axis) is not None


def _is_a_vote(entry: Any, axis_ids: Iterable[str] = DEFAULT_SCORE_AXES) -> bool:
    """Whether an entry says anything about ANY (active) axis.

    A ballot carrying only `notes` (or nothing at all) is a legal PATCH — the verb
    means "change what I sent" and a reviewer may well comment without scoring —
    but it is not a vote, and counting it as one is how an aggregate lies: every
    axis it does not carry reads as 0.0 through `_axis_value`, so one notes-only
    reviewer beside one who scored 5 across the board reported a team mean of 2.5
    and a 5.0 spread, the maximum possible disagreement, manufactured out of
    somebody who expressed no numbers.
    """
    return any(_carries_axis(entry, axis) for axis in axis_ids)


def _is_fully_scored(entry: Any, axis_ids: Iterable[str] = DEFAULT_SCORE_AXES) -> bool:
    """Whether an entry expressed a value for EVERY axis that counts.

    `axis_ids` is the setup's weighted active axes (`axes_mod.weighted_axis_ids`):
    an axis weighted 0 cannot change a composite, so leaving it blank cannot make
    two ballots incomparable.

    The precondition for comparing one ballot's composite against another's.
    A ballot that scored fewer axes composites over fewer of them, so comparing
    it against a fully-scored one would measure how COMPLETELY each reviewer
    scored rather than how much they disagreed. Two reviewers who agreed exactly
    on the only axis they both scored reported a spread of 2.4 out of 5.0 before
    this existed.
    """
    return all(_carries_axis(entry, axis) for axis in axis_ids)


def _expresses_something(entry: Any, axis_ids: Iterable[str] = DEFAULT_SCORE_AXES) -> bool:
    """Whether an entry expressed anything a reader should show back.

    The read-through's question, and deliberately WIDER than `_is_a_vote`: a
    pre-ballot entry carrying only a note expressed no score, so it is not a vote
    and must not enter the aggregate, but the note is still something a reviewer
    wrote and dropping it would lose it from the page. So this is "any axis, or a
    note", where `_is_a_vote` is "any axis".

    Both are defined in terms of `_carries_axis`, which is what stops the two
    questions drifting: the same value that is silence to the aggregate is silence
    here, and an unreadable entry — non-dict, or a dict whose axes read as nothing
    — expresses nothing under either.

    The consequence of being wider, stated because it looks like the two halves
    disagreeing: `{'notes': 'x', 'impact': 'high'}` is read through for the note, so
    the caller sees `impact: 0.0` while `aggregates` omits the row. That 0.0 is
    `_axis_value` reporting an axis nobody expressed, which is the same thing the
    page already shows for a reviewer whose first save carried only a note — and
    seeding the frontend's default instead was rejected there for the reason that
    applies here too: it would write a number nobody entered into a field named for
    what a reviewer scored, and the aggregate would lose the distinction it depends
    on. Pinned by `test_a_legacy_entry_carrying_only_a_note_still_reads_through` and
    its unreadable-axis sibling.
    """
    if _is_a_vote(entry, axis_ids):
        return True
    notes = entry.get('notes') if isinstance(entry, dict) else None
    return isinstance(notes, str) and bool(notes.strip())


def _ballot_composite(entry: Any, axes: Iterable[dict]) -> float | None:
    """The weighted priority score of one ballot — THE formula
    (`axes_mod.composite`): `Σ w·v' / Σ w` over the active axes it scored, with a
    lower-is-better axis inverted. An unscored axis leaves both sums, so the
    composite is on the same 1-5 scale whatever the setup.

    `score_spread` still compares only fully-scored ballots (see
    `_aggregate_scores`): a partial ballot's composite is over fewer axes, and
    comparing it with a complete one would mix completeness with disagreement.
    """
    values = {axis: _readable_axis(entry, axis) for axis in axes_mod.active_axis_ids(axes)}
    return axes_mod.composite(values, axes)


def _score_payload(row_id: str, entry: Any, axis_ids: Iterable[str] = DEFAULT_SCORE_AXES) -> dict:
    """One entry of the `scores` map the page consumes, keyed by ROW.

    One number per ACTIVE axis of the setup (0.0 = not scored); an archived
    axis's stored value is kept on the record but not shown.

    `row_id` rather than `document_id`, because that is what the ballot is about.
    The field names the identity the map is keyed by, so a consumer that reads the
    row out of the entry rather than out of the key cannot end up addressing a
    document that the row merely contains.
    """
    notes = entry.get('notes') if isinstance(entry, dict) else None
    return {
        'row_id': row_id,
        **{axis: _axis_value(entry, axis) for axis in axis_ids},
        'notes': notes if isinstance(notes, str) else '',
    }


def _read_prioritization_partition() -> list[dict]:
    """Every item of the board: its partition (`pk = 'PRIORITIZATION'`: rows, setup, legacy scores) and, since
    8.00.00 (G164), its ballots' own (`PRIORITIZATION_BALLOTS`), each in ONE logical paginated query. A ballot written
    before 8.00.00 and not moved yet is still in the board's partition: read there and merged with its copy, the
    ballots' partition's fields over it (shared/prioritization_ballots.py ``board_ballots``), until the ballots'
    partition holds its done marker; then only the ballots' partition's ballots count.

    Paginated because DynamoDB caps a query page at 1MB: without following
    LastEvaluatedKey a large-enough backlog would silently return only the
    reviewers whose ballots happened to sort first. One logical query, but N
    round trips — which is why the page count is bounded.

    Bounded at MAX_PRIORITIZATION_PAGES and then RAISED, rather than followed
    forever: the module comment above documents a scale ceiling that nothing was
    enforcing, so crossing it showed up as a slow GET and eventually a Lambda
    timeout on the page's primary read. A refusal that names the ceiling is
    diagnosable; a timeout is not. Truncating instead would be worse still — a
    silently-short window is exactly how this codebase has been bitten before.
    """
    table = get_aggregates_table()
    if not table:
        raise ConfigurationError('Aggregates table not configured')
    board = _read_whole_partition(table, _board_pk())
    ballots = _read_whole_partition(table, _ballots_pk())
    moved = any(is_moved_marker(item) for item in ballots)
    return [item for item in board if not is_ballot(item)] + board_ballots(board, ballots, moved=moved)


def _read_whole_partition(table, pk: str) -> list[dict]:
    """Every item of one partition, paginated, bounded at MAX_PRIORITIZATION_PAGES and then RAISED (the reasons:
    ``_read_prioritization_partition``)."""
    items: list[dict] = []
    query_kwargs: dict[str, Any] = {
        'KeyConditionExpression': Key('pk').eq(pk),
    }
    for _ in range(MAX_PRIORITIZATION_PAGES):
        response = table.query(**query_kwargs)
        items.extend(response.get('Items', []))
        last_key = response.get('LastEvaluatedKey')
        if not last_key:
            return items
        query_kwargs['ExclusiveStartKey'] = last_key
    logger.error(
        'Prioritization ballots exceed %d query pages. Ballots grow as rows '
        'x reviewers in one partition; past this size the partition needs '
        're-keying, not a bigger page budget.',
        MAX_PRIORITIZATION_PAGES,
    )
    raise ServiceError('Too many prioritization ballots to read in one request')


def _superseded_rows(
    ballots_by_row: dict[str, list[dict]], axis_ids: Iterable[str] = DEFAULT_SCORE_AXES,
) -> set[str]:
    """Rows whose pre-ballot value a real ballot has replaced.

    THE one definition of "superseded", asked by both halves of the GET response —
    the read-through in `api_get_prioritization_scores` and the aggregate in
    `_aggregate_scores` — so that `scores` can never show a legacy value the same
    response's `aggregates` says nobody scored. Two inline tests that happened to
    line up would be the shape the round-6 read-through finding was about.

    Superseded means SOMEBODY VOTED, not merely that a ballot exists: the legacy
    value is a score, so only a score replaces it. A reviewer who saved a note
    without touching a slider has a ballot and has replaced nothing.

    It is also what makes the guarantee independent of `_drop_legacy_score`, which
    is best-effort by design: whether or not that removal landed, the read behaves
    the same way, so a failed migration is invisible instead of resurfacing a
    superseded value as a second reviewer (`_aggregate_scores`) or as the caller's
    own starting numbers (the read-through).
    """
    return {
        row_id for row_id, ballots in ballots_by_row.items()
        if any(_is_a_vote(ballot, axis_ids) for ballot in ballots)
    }


def _legacy_scores_by_row(
    legacy_scores: dict, rows_by_id: dict[str, dict],
    axis_ids: Iterable[str] = DEFAULT_SCORE_AXES,
) -> dict[str, Any]:
    """The pre-ballot score map, re-keyed from documents onto rows.

    The legacy item predates rows entirely: its keys are document ids. It is the
    one thing in the deployed partition that has to be carried across, and the
    carry is a READ-SIDE translation — the stored map is never rewritten in place,
    so a deployment that rolls back reads exactly what it wrote.

    A legacy value lands on the DEFAULT row of the project that owns its document,
    which is the row a reviewer opening the page will actually see. Only the
    default row: a phase-2 row for another combination may also contain that
    document, and attaching an unattributed pre-ballot value to every row holding
    the document would multiply one old score into several unattributed ballots.

    An entry whose document belongs to no row this response knows about is left
    out rather than invented onto some row. It is not lost — nothing deletes it,
    and it surfaces the moment the owning project's default row exists — and the
    alternative is a score appearing under a row that does not contain the
    document it was cast on.

    ONE entry per row, not a list, and that is the whole of this function's
    judgement about the old data.

    Two documents of one project can each carry a pre-ballot value, and it is
    tempting to read those as two opinions. They are not: the pre-ballot item was a
    SINGLE SHARED MAP that every reviewer wrote into, with no attribution anywhere
    in it — that lack of attribution is precisely why #333 replaced it. So two
    entries on a project's PRD and its PR/FAQ are most plausibly one person scoring
    one idea twice, which is the very duplication the row unit exists to collapse.

    Counting them separately made the aggregate say things nobody said. Measured on
    a project whose PRD read all-5s and whose PR/FAQ read all-1s, both on its
    default row: `reviewer_count: 2` and `score_spread: 4.0` — two reviewers at
    maximum disagreement about a row on which nobody ever disagreed, rendered in
    the two fields whose documented meanings are "reviewers who scored something"
    and "zero means agreement". Before rows, those were two separate rows, each
    reporting one reviewer and no spread.

    WHICH entry, in the document order fixed by sorting: the first that is a VOTE,
    falling back to the first that merely expresses something. Preferring a vote
    matters in both directions — a notes-only entry winning would take a real score
    out of the aggregate, and it also gives the read-through a better starting
    number than a note. The deployed partition holds exactly one legacy entry, so
    the multi-entry case is about being explainable rather than about a case in the
    field; the single-entry behaviour is unchanged either way.
    """
    row_of_document: dict[str, str] = {}
    for row_id, row in rows_by_id.items():
        if not _is_default_row(row):
            continue
        for document_id in _row_document_ids(row):
            row_of_document.setdefault(document_id, row_id)
    candidates: dict[str, list[Any]] = {}
    for document_id in sorted(legacy_scores or {}):
        row_id = row_of_document.get(document_id)
        if row_id is None:
            continue
        candidates.setdefault(row_id, []).append(legacy_scores[document_id])
    by_row: dict[str, Any] = {}
    for row_id, entries in candidates.items():
        chosen = next(
            (entry for entry in entries if _is_a_vote(entry, axis_ids)),
            next((entry for entry in entries if _expresses_something(entry, axis_ids)), None),
        )
        if chosen is not None:
            by_row[row_id] = chosen
    return by_row


def _aggregate_scores(
    ballots_by_row: dict[str, list[dict]], legacy_by_row: dict[str, Any],
    axes: Iterable[dict] | None = None,
) -> dict:
    """Per row: the mean of each ACTIVE axis of the setup (`axes`, default the four
    built-ins), how many reviewers scored it, the spread of the composite score
    and the team composite (`_row_aggregate`).

    A surviving legacy entry counts as exactly ONE unattributed ballot on the row
    it lands on (`_legacy_scores_by_row`), and only while NOTHING HAS SUPERSEDED
    IT: it is skipped as soon as any ballot for that row is a vote. THE READ is
    what prevents the double count, not the write.
    Resting it on the write was wrong, because `_drop_legacy_score` is deliberately
    best-effort — a throttle or a permissions gap leaves the legacy entry in place
    while the ballot is durably written and the reviewer is told 200 — so failing
    only the REMOVE made a single reviewer report `reviewer_count: 2` with a
    non-zero `score_spread`: her own superseded pre-ballot value read as a second
    reviewer disagreeing with her, in the two fields whose documented contracts are
    "reviewers who scored something" and "zero means agreement". And it was STICKY,
    since nothing retries the removal on a later read.

    Skipping is also strictly more accurate than counting, independently of any
    failure: ballots carry a `reviewer` and the legacy entry carries nobody, so the
    aggregate cannot tell "alice plus an unattributed value that is probably also
    alice" from "alice plus a second reviewer" — and once anyone has voted, the
    unattributed value is superseded by definition. `_is_a_vote` is the same
    predicate `_drop_legacy_score` is now gated on, so the write's trigger and the
    read's suppression cannot answer differently.

    Only entries that scored at least one axis count. A ballot carrying just
    `notes` is a legal save but not a vote, and counting it as one let a reviewer
    who moved no slider drag every mean toward zero and inflate `score_spread` to
    the maximum — reachable from the shipped page, whose notes textarea saves
    through the same path as the sliders. Each axis is likewise averaged over the
    reviewers who actually scored THAT axis, so a partially-scored ballot cannot
    depress the axes it says nothing about. An axis nobody scored reports 0.0,
    which is the same "no number here" the page already renders for an unscored
    row; `reviewer_count` is the count of reviewers who scored something, not
    of reviewers who scored every axis.

    `score_spread` compares only FULLY-scored ballots, and is 0.0 below two of
    them. It is the range of `_ballot_composite` over ballots that scored every
    weighted axis: a partially-scored ballot composites over fewer axes, so
    including it measured how completely each reviewer scored
    rather than how far apart they were. Two reviewers who agreed exactly on the
    one axis they both scored reported a spread of 2.4 out of a 5.0 range, and
    adding real disagreement barely moved it. So `reviewer_count` can exceed the number of ballots the spread
    compares: the means describe everyone who scored, the spread describes only
    those who can be compared like for like, and zero spread still means the
    comparable reviewers agreed.

    Response size: one entry per ROW that anybody has scored — reviewers are
    collapsed into a mean here rather than listed, so the response grows with rows
    alone, not rows x reviewers the way storage does. A row deleted since it was
    scored keeps an entry (its ballots live beside it and nothing removes them in
    this phase), so a consumer should intersect these keys with the rows it can
    resolve rather than treat the map as a row index.
    """
    aggregates: dict[str, dict] = {}
    legacy = legacy_by_row or {}
    setup = list(axes) if axes is not None else axes_mod.default_axes()
    active_ids = axes_mod.active_axis_ids(setup)
    superseded = _superseded_rows(ballots_by_row, active_ids)
    for row_id in set(ballots_by_row) | set(legacy):
        entries: list[Any] = list(ballots_by_row.get(row_id, []))
        # A legacy value counts only until a real ballot on this row supersedes it,
        # and counts as exactly ONE unattributed opinion — see
        # `_legacy_scores_by_row`, which now chooses among a row's pre-ballot values
        # rather than handing all of them over as separate reviewers.
        if row_id not in superseded and row_id in legacy:
            entries.append(legacy[row_id])
        votes = [entry for entry in entries if _is_a_vote(entry, active_ids)]
        if votes:
            aggregates[row_id] = _row_aggregate(votes, setup)
    return aggregates


def _axis_means(votes: list[Any], axis_ids: Iterable[str]) -> tuple[dict[str, float], dict[str, int]]:
    """Per active axis: the mean over the reviewers who scored THAT axis (0.0 when
    nobody did), and how many did."""
    means: dict[str, float] = {}
    counts: dict[str, int] = {}
    for axis in axis_ids:
        scored = [_axis_value(entry, axis) for entry in votes if _carries_axis(entry, axis)]
        means[axis] = round(sum(scored) / len(scored), 2) if scored else 0.0
        counts[axis] = len(scored)
    return means, counts


def _team_composite(votes: list[Any], axes: list[dict]) -> float | None:
    """The row's team composite: the setup's weighted formula over the TEAM's per-axis means.

    Every vote counts, partial ones included: each axis mean is over the
    reviewers who put that axis on the 1-5 scale (a stored 0 is "not scored" to
    the composite, as on one ballot), and an axis nobody scored leaves both sums.
    It used to be the mean of fully-scored ballots' composites whenever one
    existed, which silently dropped every partial ballot from the headline while
    `reviewer_count` still counted it — an owner who left one axis unscored and a
    room ballot that scored all four read "2 reviewers" over the room ballot's
    number alone. For fully-scored ballots the two formulas agree (the composite
    is linear in the axis values); `score_spread` still compares only those.
    None when no weighted axis was scored at all.
    """
    expressed = {axis: _on_scale_mean(votes, axis) for axis in axes_mod.active_axis_ids(axes)}
    composite = axes_mod.composite(expressed, axes)
    return round(composite, 2) if composite is not None else None


def _on_scale_mean(votes: list[Any], axis: str) -> float | None:
    """The unrounded mean of one axis over the votes that put it on the 1-5 scale."""
    values = [_axis_value(entry, axis) for entry in votes if _carries_axis(entry, axis)]
    on_scale = [value for value in values if value >= axes_mod.SCALE_MIN]
    return sum(on_scale) / len(on_scale) if on_scale else None


def _row_aggregate(votes: list[Any], axes: list[dict]) -> dict:
    """One row's aggregate: each active axis's mean (top-level, keyed by axis id),
    `axis_counts`, `reviewer_count`, `score_spread` and `composite`."""
    means, counts = _axis_means(votes, axes_mod.active_axis_ids(axes))
    # Only ballots that scored EVERY weighted axis are comparable: a partial
    # ballot composites over fewer axes, so including it would measure how
    # completely each reviewer scored instead of how much they disagreed.
    weighted = axes_mod.weighted_axis_ids(axes)
    comparable = [
        value for value in (_ballot_composite(entry, axes) for entry in votes
                            if _is_fully_scored(entry, weighted))
        if value is not None
    ]
    return {
        **means,
        'axis_counts': counts,
        'reviewer_count': len(votes),
        # Zero below two comparable ballots, which is the honest reading:
        # one ballot cannot disagree with itself, and there is no second
        # fully-scored opinion to disagree with it.
        'score_spread': (
            round(max(comparable) - min(comparable), 2) if len(comparable) > 1  # pragma: no mutate  one ballot's range is 0.0 either way
            else 0.0
        ),
        'composite': _team_composite(votes, axes),
    }


def _drop_legacy_score(table, document_id: str) -> None:
    """Remove one document's entry from the legacy shared map, if it is still there.

    Migrate-on-write, so no migration script and no window in which a legacy
    value and a real ballot are both counted. Conditional so that the common case
    (already migrated, or never present) is a no-op rather than a resurrection of
    an empty `scores` map.

    Attempted without the caller saying so, rather than on a client-supplied
    "please migrate" flag. It is not attempted BLINDLY, though: the caller
    (`_drop_legacy_scores_for_row`) asks `_LegacyScores` which document ids the map
    actually holds — one read of the `SCORES` item per invocation, shared by every
    row of the save — so in a deployment with no legacy entries, which is every
    deployment that never ran the pre-ballot version, no write is issued at all.
    Removing the entry is still done by CONDITION rather than by that read, because
    a concurrent save may have retired the same entry in between; the read decides
    what is worth attempting, the condition decides what happens.

    NOW CALLED PER DOCUMENT OF THE SAVED ROW, because the legacy map is keyed by
    document while a ballot is keyed by row. A row's ballot supersedes the
    pre-ballot value of every document that row holds — that is the same
    translation the read performs (`_legacy_scores_by_row`), so the write's removal
    and the read's suppression stay about the same values. Removing only some of
    them would leave a value the read has already stopped counting sitting in the
    map for a later, differently-composed row to pick up.

    ONLY CALLED FOR A SAVE THAT ACTUALLY SCORED SOMETHING (`_is_a_vote`). The
    justification below is "the reviewer who saved has just expressed the newer
    opinion", and that clause is what makes deleting a value nobody's name is on
    acceptable — so it has to be TRUE before this runs. Called for every validated
    key instead, it fired for entries that expressed nothing: `{}` (a legal no-op
    by design), `{'impact': null}` (silence, by round 3's reading), and an entry
    whose only key is a typo'd axis each permanently deleted the pre-ballot score
    for that document, for every reviewer, on a 200. That is this change's own
    defect class — one reviewer's write destroying a score another can see — and
    worse than the shared-map race it replaced, because the winning write expressed
    no opinion at all. A note is not enough either: `_expresses_something` is the
    read-through's wider question, and a reviewer who typed a comment without
    touching a slider has expressed no newer SCORE.

    Note what removal costs: once any reviewer VOTES on a row, the pre-ballot
    value of every document that row holds is gone, so a reviewer who has not
    saved stops seeing it read through and it stops counting in the aggregate.
    That is the deliberate trade — a value nobody's name is on is worth less than
    the guarantee that it can never be double-counted against the ballot that
    replaced it, and the reviewer who voted has just expressed the newer opinion.

    The aggregate asks the SAME predicate on the read side (`_aggregate_scores`
    counts the legacy value only while no ballot for that row is a vote), so
    the write's trigger and the read's suppression cannot disagree — and the read
    is what makes the no-double-count guarantee hold even when this best-effort
    write does not land.

    BEST EFFORT: no failure here is allowed to surface. The caller's ballot is
    already durably written by the time this runs, so raising would tell a
    reviewer their vote failed when it landed. Only the conditional failure (the
    already-migrated no-op) is expected; anything else is logged so a stuck
    migration is visible without being fatal.

    RETIREMENT: this path is PERMANENT unless someone deliberately makes "drained"
    observable first. The conditional fails identically whether the entry was just
    migrated or never existed, and removing the last member leaves an empty `scores`
    map rather than deleting the item, so "delete this once every deployment has
    drained" is a condition that can never be shown to have fired. What the
    per-invocation read above buys is that keeping it costs a deployment with nothing
    to migrate ONE `get_item` per save and no writes, rather than a write per
    document of every scored row forever. A future change that wants the path gone
    still has to add the marker it would key on (delete the item when the map
    empties, or stamp a migration timestamp on it) as its first step.
    """
    try:
        table.update_item(
            Key={'pk': _board_pk(), 'sk': LEGACY_SCORES_SK},
            UpdateExpression='REMOVE #scores.#document',
            ConditionExpression='attribute_exists(#scores.#document)',
            ExpressionAttributeNames={'#scores': 'scores', '#document': document_id},
        )
    except ClientError as e:
        if e.response.get('Error', {}).get('Code') != 'ConditionalCheckFailedException':
            logger.warning(f"Legacy prioritization score removal failed: {e}")
    except Exception:
        logger.exception("Legacy prioritization score removal failed")


class _LegacyScores:
    """Which documents the pre-ballot `SCORES` map still holds, read ONCE per save.

    THE POINT IS THE EMPTY CASE. Migrate-on-write has to be attempted without the
    client asking for it, and it is keyed by DOCUMENT while a ballot is keyed by ROW
    — so "retire what this ballot supersedes" is, per scored row, a read of the row
    and a conditional delete per document it holds. Done unconditionally that is up
    to MAX_BALLOTS_PER_SAVE x MAX_ROW_DOCUMENT_IDS sequential writes in one
    invocation, forever, in a deployment that has never held a single legacy entry —
    which is every deployment that never ran the pre-ballot version. One keyed read
    of the map tells us there is nothing to do, and `empty` then skips the row read
    as well as the writes.

    ONE INSTANCE PER SAVE, not per row and not module-level. Per row would re-read
    the map for each of up to 100 rows. Module-level (or `lru_cache`) would outlive
    the request on a warm Lambda and cache "there is something here" against a map
    another invocation has since drained — and, worse, cache emptiness against a
    table handle from a previous configuration. A save is the natural scope: the
    entries this save can supersede are the ones present when it started.

    BEST EFFORT, like everything on this path: the ballot is already durably
    written, so a failed read reports NOTHING to remove rather than raising. The
    read's own suppression (`_superseded_rows`) is what makes the no-double-count
    guarantee hold whether or not any of this lands.
    """

    def __init__(self, table) -> None:
        self._table = table
        self._document_ids = None

    def _held(self) -> set[str]:
        if self._document_ids is None:
            self._document_ids = _legacy_score_document_ids(self._table)
        return self._document_ids

    @property
    def empty(self) -> bool:
        """True when the map holds nothing this save could supersede.

        The one question worth asking before touching a row: false here and the
        whole migrate-on-write path — the row read included — is skipped.
        """
        return not self._held()

    def drop_for_row(self, row: Any) -> None:
        """Retire the pre-ballot value of every document the saved row holds.

        The translation the write side owes the read side: the legacy map is keyed
        by DOCUMENT and a ballot is keyed by ROW, so "this row's ballot supersedes
        that value" means the documents the row holds — the same mapping
        `_legacy_scores_by_row` performs on the read.

        Takes the ROW RECORD, not a row id: the save has already read every named
        row once to check it exists (`_fetched_ballot_rows`), and reading the same
        key a second time here answered a question the request already answered.
        The record is trusted defensively (`_row_document_ids` reads a malformed
        one as holding nothing), the same stance the page read takes.

        Attempts a delete only for a document the map was seen to hold, so a row of
        25 freshly-generated documents in a deployment holding one legacy entry
        issues at most one write rather than 25.

        The forgetting is local, and it forgets a FAILED attempt as readily as a
        successful one: an id leaves the remembered set once tried, whatever the
        delete then did. That keeps the bound this method promises — one attempt per
        id per save, so two scored rows sharing a document do not both try, and
        neither does a retry loop inside one invocation — and it costs nothing that
        matters, because the delete is best-effort either way. What guarantees the
        entry is not double-counted is the READ side's suppression
        (`_superseded_rows`), which holds whether or not any delete ever lands; the
        next save reads the map again and tries what is still there.
        """
        if self.empty:
            return
        held = self._held()
        for document_id in _row_document_ids(row):
            if document_id not in held:
                continue
            held.discard(document_id)
            _drop_legacy_score(self._table, document_id)


def _legacy_score_document_ids(table) -> set[str]:
    """The document ids the legacy `SCORES` map holds, or an empty set.

    Empty for the case that matters — no such item, which is every deployment that
    never ran the pre-ballot version — and also for a map that has been fully
    drained, an unreadable one, and a failed read. Every one of those means "nothing
    here to supersede", and this is a best-effort path on which a landed ballot must
    never be failed.
    """
    try:
        item = table.get_item(
            Key={'pk': _board_pk(), 'sk': LEGACY_SCORES_SK}
        ).get('Item')
    except Exception as e:  # noqa: BLE001 - a landed ballot must never be failed
        logger.warning(f"Legacy prioritization score read failed: {e}")
        return set()
    if not isinstance(item, dict):
        return set()
    scores = item.get('scores')
    if not isinstance(scores, dict):
        return set()
    return {key for key in scores if isinstance(key, str) and key}


# ============================================
# Rows — a project's set of documents, scored once
# ============================================


def _row_document_ids(row: Any) -> list[str]:
    """The document ids a stored row holds, defensively.

    A row is written by this module and read straight back, but it is read on
    every page load and the read must never take the page down over a malformed
    item: a row whose `document_ids` is not a list of strings reads as holding
    nothing rather than raising. That is the same "an unreadable stored value is
    silence" reading `_readable_axis` takes one field over — on a read there is
    nobody to tell, so the choice is between saying nothing and inventing
    something.

    Repeats collapse to the first appearance: `_validated_row_document_ids`
    refuses a duplicate on write, but a hand-written or pre-validation item can
    still hold one, and read twice it would make the row look like it crosses
    generations (two versions where there is one document) (#399).
    """
    if not isinstance(row, dict):
        return []
    stored = row.get('document_ids')
    if not isinstance(stored, list):
        return []
    return list(dict.fromkeys(value for value in stored if isinstance(value, str) and value))


def _fetched_ballot_rows(table, row_ids: list[str]) -> dict[str, dict]:
    """The row records for a save's named rows, keyed by row id — existing ones.

    One keyed read per row, before the first write; a named row absent from the
    result is one the save must refuse. The ids are validated shapes by the
    time they arrive here, so the key is always legal. The FETCHED items are
    returned rather than a mere existence verdict, because the legacy migration
    needs each scored row's `document_ids` and reading the same key twice in
    one save is a round trip that answers a question already answered.

    Sequential keyed reads rather than `batch_get_item`, deliberately: the page
    sends the rows a reader touched (single digits), the batch API lives on the
    client with unmarshalled-attribute plumbing this module otherwise never
    needs, and the loop stays inspectable by the same fakes the rest of the
    suite uses. The bound is MAX_BALLOTS_PER_SAVE either way.

    A FAILED read raises rather than answering "present" or "missing": either
    invented answer is worse than the truth. Calling it missing refuses a save
    the caller could legitimately make over a transient throttle; calling it
    present waves through exactly the orphan this check exists to refuse. The
    same reasoning the page read gives for raising on a failed partition read —
    "the read failed" and "nobody has scored anything" must stay
    distinguishable — applied to the write side.
    """
    fetched: dict[str, dict] = {}
    for row_id in row_ids:
        item = _consistent_row_read(
            table, row_id,
            'Failed to read a prioritization row before a save',
            'Failed to save prioritization scores',
        )
        if isinstance(item, dict):
            fetched[row_id] = item
    return fetched


def _consistent_row_read(table, row_id: str, log_message: str, failure_message: str):
    """One row record as stored (or None), read strongly consistently.

    Strongly consistent, because this read GATES a write and the case it exists to
    distinguish is "created moments ago": the row create answers the page, the page
    saves, and an eventually-consistent read can miss the row it just handed out —
    refusing a legitimate save with 404. Negligible cost for a keyed read on a save
    path. A failed read is the caller's own 500, worded for the caller's route.
    """
    try:
        return table.get_item(
            Key={'pk': _board_pk(), 'sk': _row_sk(row_id)},
            ConsistentRead=True,
        ).get('Item')
    except Exception as e:
        logger.exception(f'{log_message}: {e}')
        raise ServiceError(failure_message) from e


def _fetched_row(table, row_id: str) -> dict | None:
    """One row record, or None — the DELETE's read.

    Separate from `_fetched_ballot_rows` for one reason: that helper's failed-read
    message says a SAVE failed, and a delete that reported "Failed to save
    prioritization scores" would send an operator reading the wrong route's logs. The
    consistency argument is the same and stated on `_consistent_row_read`.
    """
    item = _consistent_row_read(
        table, row_id,
        'Failed to read a prioritization row before a delete',
        'Failed to delete the prioritization row',
    )
    return item if isinstance(item, dict) else None


def _is_default_row(row: Any) -> bool:
    """Is this the project's default row?

    Read off a stored FLAG rather than by re-deriving the id from the project id.
    The derivation is how the id is minted, and the flag is what the read asks, so
    a phase-2 row minted under a different scheme cannot accidentally answer yes
    because of how its id happens to be spelled.
    """
    return isinstance(row, dict) and row.get('is_default') is True


def _ballot_expressed_a_value(ballot: Any) -> bool:
    """Whether a STORED ballot carries anything a reviewer expressed.

    The stored-record mirror of `_writes_a_reviewer_value`, which asks the same
    question of a write about to happen. The save assigns an axis only when the
    entry carried a readable one and `notes` only when the caller sent a string, so
    presence on the record is exactly "was assigned" — a stamp-only save leaves a
    ballot holding nothing but BALLOT_STAMP_FIELDS, and that record must not freeze
    a row any more than the write that produced it did.

    `'notes' in ballot` rather than `_expresses_something`, deliberately: a
    reviewer who CLEARED their note (`{'notes': ''}`) wrote a real change and froze
    the row at save time, and this predicate exists to agree with that write. The
    read-through helper strips whitespace because its question is "is there
    anything to show", which is a different question from "did somebody decide".

    Anonymous ballots also store `voting_session` and sometimes `display_name`;
    neither is a value ABOUT the row's documents, and neither needs asking — an
    anonymous ballot always scores at least one axis, so the axes answer for it.

    The BUILT-IN axes only, whatever the scoring setup: this predicate exists for
    ballots written before ROW_FROZEN_AT_FIELD did, and those predate configurable
    metrics. Every ballot written since (custom metrics included) also writes the
    mark, which `_is_frozen_row` asks first.
    """
    if not isinstance(ballot, dict):
        return False
    return 'notes' in ballot or any(axis in ballot for axis in DEFAULT_SCORE_AXES)


def _is_frozen_row(row: Any, row_ballots: Iterable[Any] = ()) -> bool:
    """Has a ballot landed on this row, so its composition is settled?

    TWO halves, because the mark alone has an upgrade-path hole. The presence of
    ROW_FROZEN_AT_FIELD is the write-side authority — the SAME attribute the
    composition change's condition names, so the page and the save cannot disagree
    about a marked row. But the attribute did not always exist: ballots written by
    the code deployed before it carry real reviewer values on rows that hold NO
    mark, and nothing migrates one in until the next save against that row. So a
    caller that has the row's ballots in hand passes them, and any that stored a
    reviewer value freezes the row exactly as it would have at write time — a
    stamp-only record does not, agreeing with `_writes_a_reviewer_value`.
    """
    if not isinstance(row, dict):
        return False
    frozen_at = row.get(ROW_FROZEN_AT_FIELD)
    if isinstance(frozen_at, str) and bool(frozen_at):
        return True
    return any(_ballot_expressed_a_value(ballot) for ballot in row_ballots)


def _row_payload(row: dict, row_ballots: Iterable[Any] = ()) -> dict:
    """One entry of the `rows` map the page consumes.

    Explicitly projected rather than returned whole, the same reasoning
    `item_to_widget_config` records in the feedback-form handler: `pk`/`sk` are
    storage detail, and a field added to the record later must not reach the page
    without somebody deciding it should.

    `is_frozen` is ADDITIVE and every existing field keeps its name and meaning, so
    the shipped page keeps working unchanged. It is a boolean rather than the stored
    instant because what a consumer can act on is whether the composition may still
    change; the instant itself is storage detail nothing on the page renders, and
    publishing it would invite a client to compute the freeze itself and disagree
    with the condition that actually enforces it. `ballot_writes` is not published
    for the same reason and a stronger one — it counts writes, not reviewers, and a
    number that looks like a reviewer count but is not is worse than no number.

    `row_ballots` is the legacy half of `is_frozen` (see `_is_frozen_row`) and is
    passed only where the caller already holds the row's ballots — the page read,
    which reads the partition whole. The write-shaped callers pass nothing: a row
    both creates just wrote has no ballots, and a recompose that landed has just
    proven its row holds no value-bearing one. The default create's `created:
    false` branch also passes nothing, and THAT one is a decision rather than a
    fact: a row that pre-dates the freeze mark could hold unmarked ballots this
    payload would then miss — but the page only asks to create rows its own read
    did not return, and a legacy row is in every read, so reaching that branch
    with one takes a hand-made call. Paying a ballot query on the page's per-
    project load path to perfect an unreachable payload is the wrong trade; the
    write itself stays guarded either way.
    """
    return {
        'row_id': row.get('row_id', ''),
        'project_id': row.get('project_id', ''),
        'document_ids': _row_document_ids(row),
        'prototype_id': (
            row['prototype_id'] if isinstance(row.get('prototype_id'), str) else ''
        ),
        'is_default': _is_default_row(row),
        'created_at': row.get('created_at', ''),
        'is_frozen': _is_frozen_row(row, row_ballots),
        'lineage_ack': row_lineage_ack.published_ack(row),
    }


def _row_request_project() -> tuple[dict, str, list[dict]]:
    """The JSON body of a row route, its validated `project_id`, and that project's documents.

    404 when the project has no META record: a row cannot be composed for, or
    moved to, a project that does not exist.
    """
    body = json_object_body(app)
    project_id = validated_row_id(body.get('project_id'), field='project_id')
    return body, project_id, _row_project_documents(project_id)


def _row_project_documents(project_id: str) -> list[dict]:
    """The documents of a project a row may be composed from: EDIT checked first, 404 if absent."""
    # Before any document is read: a row exposes and scores the project's documents.
    _require_row_project_edit(project_id)

    documents = _project_documents(project_id)
    if not any(item.get('sk') == 'META' for item in documents):
        raise NotFoundError(f'Project {project_id} not found')
    return documents


def _project_documents(project_id: str) -> list[dict]:
    """The project's documents, from the projects table.

    One logical query on the project's own partition — the same read `get_project`
    performs, minus the signing and the personas. Not `get_project` itself: that
    signs every prototype URL through CloudFront, which is work a row composition
    has no use for.

    PROJECTED to the three fields a composition reads. Documents store their body
    inline (`content`), so without this every full PRD, PR/FAQ, research doc and
    product report crossed the wire to pick two ids — and the page asks for one
    composition per project on mount.

    PAGINATED, and bounded then RAISED rather than truncated, which is the part that
    matters most here. DynamoDB caps a query page at 1MB; with bodies inline a
    project with a few revisions plus a product report reaches that without being
    unusual. A short read does not merely hide a document:

      * `sk` sorts ascending and `DOC#` precedes `META`, so a project carrying
        enough generic documents pushes its own `META` item onto a later page and
        the existence check answers 404 FOR A PROJECT THAT EXISTS. Only `DOC#`
        does this: `PRD#`, `PRFAQ#`, `PROTOTYPE#`, `RESEARCH#` and the rest all
        sort AFTER `META` (`ME` < `PR`), so revising a PRD alone cannot reach this
        shape — it reaches the next one;
      * truncation later composes a row from a superseded PRD, or refuses with "no
        PRD or PR/FAQ to score" for a project that has one.

    And a composition BECOMES FROZEN at the first ballot. The create is idempotent on
    the row id, so it never rewrites a row it finds; a recompose route exists, but the
    database refuses it once anybody has balloted (ROW_FROZEN_AT_FIELD), and a row
    composed from a short read is not marked as suspect in any way that would prompt
    somebody to correct it before that happens. So the repair window is real but
    closes on its own, unannounced — and after it closes every ballot on the row
    describes documents nobody chose. That asymmetry is why this refuses instead of
    returning what it has — the same reading `_read_prioritization_partition` takes one
    screen up, where "a silently-short window is exactly how this codebase has been
    bitten before".
    """
    table = get_projects_table()
    if not table:
        raise ConfigurationError('Projects table not configured')
    # The board's own scope (3h-S3c): a workspace's row is composed from that workspace's project only.
    workspace = _request_scope().workspace
    query_kwargs: dict[str, Any] = {
        'KeyConditionExpression': Key('pk').eq(project_pk(project_id, workspace=workspace)),
        # `sk` identifies the type, `document_id` and `created_at` are what the
        # composition selects on. None is a DynamoDB reserved word.
        'ProjectionExpression': 'sk, document_id, created_at',
    }
    items: list[dict] = []
    for _ in range(MAX_PROJECT_DOCUMENT_PAGES):
        response = table.query(**query_kwargs)
        items.extend(
            item for item in response.get('Items', []) if isinstance(item, dict)
        )
        last_key = response.get('LastEvaluatedKey')
        if not last_key:
            return items
        query_kwargs['ExclusiveStartKey'] = last_key
    logger.error(
        'Project %s has more document pages than the %d this composition reads. '
        'A row composed from a short read is frozen and cannot be recomposed, so '
        'this refuses rather than composing from part of the project.',
        project_id,
        MAX_PROJECT_DOCUMENT_PAGES,
    )
    # 409, not 500, and the difference is behavioural rather than cosmetic. This is a
    # settled fact about the project's stored state — it will answer the same on every
    # attempt until documents are removed — so a status that invites a retry invites
    # one that can never succeed. The page releases a non-4xx for another try and
    # treats a 4xx as settled (`isPermanentRefusal`), and it re-asks on every project
    # refetch, so a 500 here would be a permanent loop against an unchanging answer:
    # exactly the per-refetch loop that predicate exists to prevent, on the one status
    # class it cannot classify as settled.
    raise ConflictError(
        'This project holds more documents than a prioritization row can be composed '
        'from in one read'
    )


# Which sort-key prefixes hold a SCORABLE document, and which holds a prototype.
#
# The scorable set is the backend's half of the frontend's `SCORABLE_TYPE_META`,
# which is "the single source of truth for which document types are scorable" on
# the page. The two are pinned against each other by
# `test_prioritization_scorable_types_lockstep.py`: a type scorable on one side
# only means either a row composed without a document the page shows sliders for,
# or a page refusing to show a document the row was scored on.
SCORABLE_SK_PREFIXES = ('PRD#', 'PRFAQ#')


def _scorable_documents(documents: list[dict]) -> Iterable[tuple[str, str, dict]]:
    """`(sk prefix, document_id, item)` for each document a row may be scored on.

    The type is read off the sort-key prefix — how storage spells it
    (`SCORABLE_SK_PREFIXES`) — so this cannot disagree with what counts as scorable;
    an item without a non-empty string `document_id` is not one.
    """
    for item in documents:
        # A missing `sk` reads 'None', which no prefix matches.
        sk = str(item.get('sk'))
        prefix = next((p for p in SCORABLE_SK_PREFIXES if sk.startswith(p)), None)
        if prefix is None:
            continue
        document_id = item.get('document_id')
        if isinstance(document_id, str) and document_id:
            yield prefix, document_id, item


def _default_row_composition(documents: list[dict]) -> tuple[list[str], str]:
    """The concrete ids a project's default row is first composed of.

    THE LATEST OF EACH SCORABLE TYPE — one PRD and one PR/FAQ at most — plus the
    project's latest prototype as a separate field. The prototype is context a
    reviewer looks at rather than a document the row is scored on, which is why it
    is not in `document_ids`.

    "Latest of each type" describes THIS FUNCTION and nothing else. What it
    returns is a list of ids, and the row stores those ids; a row never holds a
    selector, so generating a new PRD later changes no existing row. That is what
    keeps a ballot describing the documents it was cast about.

    LATEST PER TYPE, NOT EVERY REVISION. Every scorable document of the project
    would put each iteration of a PRD on the row: a project that revised its PRD
    four times would get a row whose collapsed header shows seven type badges and
    whose copy says "7 documents, one ballot" about one idea described twice. A
    superseded draft is not a separate thing to score — it is the same thing,
    earlier — and the defect this change exists to fix is precisely one idea being
    presented as several. Choosing a different set (an older revision, both of two
    PRDs) is phase 2's `document_ids`-on-the-request, and the storage already holds
    an arbitrary list so nothing here has to move for it.

    Still bounded at MAX_ROW_DOCUMENT_IDS. Unreachable while the rule is
    latest-per-type and there are two types, and kept anyway: a row is one item read
    on every page load, the bound is the storage contract the frontend's schema
    mirrors, and it must hold whatever a later composition rule decides.
    """
    # Newest per type, by sort-key prefix — which is how the type is spelled in
    # storage (`SCORABLE_SK_PREFIXES`), so this cannot disagree with what counts as
    # scorable. `created_at` compares lexicographically because it is an ISO-8601
    # instant; a document with none sorts oldest, which is the right way for an
    # unreadable timestamp to lose to a readable one.
    newest_by_type: dict[str, dict] = {}
    for prefix, _document_id, item in _scorable_documents(documents):
        incumbent = newest_by_type.get(prefix)
        if incumbent is None or str(item.get('created_at', '')) > str(incumbent.get('created_at', '')):
            newest_by_type[prefix] = item

    # Ordered by SCORABLE_SK_PREFIXES rather than by recency, so the badges on a
    # collapsed row read in a stable order across projects instead of flipping with
    # which document happened to be generated last.
    document_ids: list[str] = []
    for prefix in SCORABLE_SK_PREFIXES:
        item = newest_by_type.get(prefix)
        if item is None:
            continue
        document_id = item['document_id']
        if document_id not in document_ids:
            document_ids.append(document_id)
    document_ids = document_ids[:MAX_ROW_DOCUMENT_IDS]
    return document_ids, _latest_prototype_id(documents)


def _latest_prototype_id(documents: list[dict]) -> str:
    """The project's newest prototype id, or ''.

    Its own function because BOTH row-creating routes carry it and only one of them
    composes `document_ids`: the compose route takes the caller's document set and
    this prototype, so calling `_default_row_composition` for the prototype alone
    would have it deriving "latest of each type" for a set it then discards — a
    derivation sitting inside the one route whose whole contract is not to derive.
    """
    prototypes = [
        item for item in documents
        if str(item.get('sk')).startswith(PROTOTYPE_SK_PREFIX)
    ]
    prototypes.sort(key=lambda item: str(item.get('created_at', '')), reverse=True)
    for item in prototypes:
        candidate = item.get('document_id')
        if isinstance(candidate, str) and candidate:
            return candidate
    return ''


def _minted_row_id() -> str:
    """A new NON-default row's id.

    Always minted here, never taken from the request, for the reason
    `shared.row_ids.validated_row_id` records: the id becomes the first segment of every
    ballot sort key on the row, so a caller-chosen id would put that key's shape
    under a caller's control. Hex, so it cannot carry the '#' the key is split on,
    and prefixed like the derived default ids so every row id in the partition reads
    alike.
    """
    return f'{DEFAULT_ROW_ID_PREFIX}{secrets.token_hex(ROW_ID_BYTES)}'


def _scorable_document_ids(documents: list[dict]) -> dict[str, str]:
    """Every SCORABLE document of the project, as document_id -> sort-key prefix.

    The candidate set a caller may compose a row from. Built from the project's own
    partition and keyed by the sort-key prefix, so "this project owns it" and "this
    type is scorable" are one lookup rather than two checks that could disagree —
    `pk` is the project and `sk` carries the type, which is the same reasoning
    `_validated_source_id` records for the generation routes' trust boundary.

    A prototype is deliberately absent: it is context a reviewer looks at rather
    than a document a row is scored on (see `_default_row_composition`), so offering
    one as a row member would put an unscorable id in `document_ids`.
    """
    owned: dict[str, str] = {}
    for prefix, document_id, _item in _scorable_documents(documents):
        owned.setdefault(document_id, prefix)
    return owned


def _validated_row_document_ids(raw: Any, documents: list[dict]) -> list[str]:
    """The concrete document ids a caller asked a row to hold, or a refusal.

    STORED VERBATIM by the caller's choosing — this is what makes a row mean the
    same set forever. Nothing here re-derives "latest of each type": that rule
    composes a DEFAULT row once (`_default_row_composition`) and has no business
    reinterpreting a set somebody picked.

    Every refusal happens BEFORE anything is written, and each names the rule it
    failed rather than echoing the id, which is unbounded caller input a response
    body gains nothing by repeating (the reasoning `shared.row_ids.validated_row_id` and
    `validate_bool` both record). Five rules, and the reason each one is a refusal
    rather than a repair:

    * NOT A LIST OF STRINGS — there is no set to store, and coercing one would
      invent a composition nobody chose.
    * EMPTY — a row with nothing to score is not a row. The same refusal the default
      row's create already makes for a project with no scorable document, in the
      same words the page already has an answer for.
    * AN ID THIS PROJECT DOES NOT OWN — the trust boundary. A row is a PROJECT'S set
      of documents, and a ballot's aggregate is read per project, so an id from
      elsewhere would put another project's document inside this project's team
      score. Checked against the project's own partition rather than against a
      caller-supplied project field.
    * AN ID THAT IS NOT SCORABLE — a prototype or a research report has no sliders
      on the page, so a row holding one would show a member nobody can score and
      the row's own copy would miscount what it holds.
    * A DUPLICATE — the same document twice says nothing new about the row, and it
      spends the bound twice; refused rather than de-duplicated for the reason the
      duplicate-key refusal in the save path records, that the request states
      something contradictory and there is nothing to prefer.

    Ownership and type share one message on purpose, and it is the one exception to
    "name the rule that failed": distinguishing them would tell a caller whether a
    document id exists in a project they may not have named, which is the same
    reason `_validated_source_id` answers one 404 for both.
    """
    if not isinstance(raw, list):
        raise ValidationError('document_ids must be a list of document id strings')
    if not raw:
        raise ValidationError(
            'document_ids must name at least one document, so the row has '
            'something to score'
        )
    if len(raw) > MAX_ROW_DOCUMENT_IDS:
        raise ValidationError(
            f'document_ids must name at most {MAX_ROW_DOCUMENT_IDS} documents'
        )
    owned = _scorable_document_ids(documents)
    document_ids: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not entry.strip():
            raise ValidationError('document_ids must be non-empty document id strings')
        document_id = entry.strip()
        if document_id not in owned:
            raise NotFoundError(
                'document_ids name a document this project does not hold, or one '
                'that is not a PRD or a PR/FAQ'
            )
        if document_id in document_ids:
            raise ValidationError('document_ids must name distinct documents')
        document_ids.append(document_id)
    return document_ids


@app.post("/projects/prioritization/rows/compose")
@tracer.capture_method
def api_compose_prioritization_row():
    """Create a row for another combination of one project's documents.

    A ROW IS WHAT THE CALLER NAMED. The request carries the project and the concrete
    document ids, and those ids are stored verbatim — nothing here re-derives them,
    so the row means the same set forever and generating a newer PR/FAQ later leaves
    it composed exactly as it was. That is the same guarantee the default row has
    (`_default_row_composition`), stated for a set somebody picked.

    Open to any signed-in reviewer, per the decision recorded on #339: the identity
    of whoever composed a row is not the protection — the freeze is, and deletion is
    the one action that is admin-gated.

    Never a DEFAULT row. `is_default` is stamped false and the id is minted
    (`_minted_row_id`) rather than derived, so `POST .../rows` keeps its idempotence
    on a key nothing here can occupy: two calls to this route deliberately produce
    two rows, because "score another combination" is a request to add one.

    A minted id makes the conditional put a formality rather than an idempotence —
    it is kept anyway, because a put with no condition is an upsert, and the one
    thing worse than a failed create is a create that silently replaced a row whose
    ballots already exist.

    BOUNDED AT MAX_ROWS_PER_PROJECT, because this is the one route that adds a row
    per call and it is open to any signed-in reviewer. The partition the page reads
    WHOLE would otherwise grow without limit under ordinary authorized requests, and
    the read raises past its page budget rather than truncating — so enough composed
    rows takes the prioritization page down for everybody, not only for whoever
    composed them.

    EXACT SINCE 8.00.00 (G232): the project's row count is a row of its own
    (shared/prioritization_row_counts.py), and the row's put and the count's increment are
    one transaction whose count half holds only below the bound. Two reviewers composing
    against a project one row under it no longer both pass: the second is the same 409.
    The count is read once first, for that 409 without a write; a project with no count yet
    (prioritised before 8.00.00) has it computed once by the old walk of the board's rows.
    """
    body, project_id, documents = _row_request_project()
    document_ids = _validated_row_document_ids(body.get('document_ids'), documents)
    prototype_id = _latest_prototype_id(documents)

    table = get_aggregates_table()
    if not table:
        raise ConfigurationError('Aggregates table not configured')

    # The project's row count (8.00.00, G232; shared/prioritization_row_counts.py): a row of its own, moved in the
    # same transaction as the row, so the bound is exact and no compose walks the board's whole `ROW#` keyspace.
    # A project counted before 8.00.00 has none yet: the old walk computes it once.
    count = _project_row_count(table, project_id)
    if count >= MAX_ROWS_PER_PROJECT:
        raise ConflictError(_ROW_BOUND_MESSAGE)

    # The project's latest prototype, as context, exactly as the default row
    # carries it. Not composable per row: a prototype is not scored, so a
    # separate selector for it would be a second dimension of choice over
    # something no ballot is about.
    item = _row_record(_minted_row_id(), project_id, document_ids, prototype_id, is_default=False)
    try:
        _transact_row_create(table, item, increment_entry(table, _board_pk(), project_id,
                                                          bound=MAX_ROWS_PER_PROJECT))
    except ClientError as e:
        # The count's condition (its index 1): the bound was reached by a compose since the read.
        codes = cancellation_codes(e)
        if len(codes) > _ROW_COUNT_INDEX and codes[_ROW_COUNT_INDEX] == CONDITION_FAILED:
            raise ConflictError(_ROW_BOUND_MESSAGE) from e
        logger.exception(f'Failed to compose a prioritization row for {project_id}: {e}')
        raise ServiceError('Failed to create the prioritization row') from e
    except Exception as e:
        logger.exception(f'Failed to compose a prioritization row for {project_id}: {e}')
        raise ServiceError('Failed to create the prioritization row') from e

    return {'success': True, 'created': True, 'row': _row_payload(item)}


@app.patch("/projects/prioritization/rows/<row_id>")
@tracer.capture_method
def api_recompose_prioritization_row(row_id: str):
    """Change which documents an UN-BALLOTED row holds.

    THE DATABASE REFUSES A FROZEN ROW, not this function. The write is one
    conditional `update_item` whose condition asserts the row exists and carries no
    ROW_FROZEN_AT_FIELD, and the ballot save writes that attribute in the same
    transaction as the ballot itself — so a composition change racing the first
    ballot LOSES TO IT rather than being sorted out afterwards. Reading a ballot
    count first and then writing INSTEAD OF the condition would land the change in
    the gap between the two calls, leaving a row whose documents nobody who
    balloted on it ever saw; that is the race #339 records as the reason the
    condition has to be the rule and disabled controls only a courtesy.

    ONE READ STANDS IN FRONT OF THE CONDITION ANYWAY, for the ballots the condition
    cannot see: rows balloted before ROW_FROZEN_AT_FIELD existed carry no mark, so
    the condition alone recomposes exactly the rows that already hold real votes —
    the ones hardest to reconstruct, because they were cast against a composition
    this write would replace. `_row_holds_a_value_bearing_ballot` closes that
    half, and read-then-write is sound FOR IT because a stored reviewer value
    cannot un-exist; the condition stays on the write because only the database
    can settle the race against a first ballot landing NOW. Two mechanisms, two
    failure modes, each covered by the one that can cover it.

    A refusal answers 409 and writes nothing. 409 rather than 403, because the row's
    state is what refuses — the caller was permitted, and what they asked for
    conflicts with a fact about the world that a reload will show them.

    A DEFAULT ROW MAY BE RECOMPOSED, and the condition deliberately says nothing about
    `is_default`. "Latest of each type" is how a default row is FIRST COMPOSED, not a
    property it keeps: `_default_row_composition` is a starting point for a project
    nobody has set up, and narrowing it before anyone votes is the ordinary case this
    route exists for — a project holding four PRDs gets all four in one row, and the
    reviewer who wants to score two of them is editing the row they were handed, not
    replacing it. Refusing here would force compose-then-delete for that, which needs
    an admin (the delete is admin-gated) and leaves the project's derived key holding
    the row nobody wanted.

    The consequence is that after a recompose, `POST .../rows` answers `created: false`
    with a composition that is no longer what `_default_row_composition` would derive.
    That is the honest reading rather than a gap: the create's contract is "this
    project's row, whatever it now holds", and a create that re-derived would silently
    discard a choice somebody made. `is_default` continues to mean what it has always
    meant — the row a project got without a setup step, which is what makes it the one
    that cannot be deleted while it is the project's only row.

    `project_id` is asserted in the same condition rather than trusted from the
    row's stored value, so a recompose can only ever hold documents of the project
    the caller validated the ids against. Without it, naming another project's row
    id would install this project's documents on it.

    Open to any signed-in reviewer, for the same reason the create is.
    """
    path_row_id = validated_row_id(row_id)
    body, project_id, documents = _row_request_project()
    document_ids = _validated_row_document_ids(body.get('document_ids'), documents)

    table = get_aggregates_table()
    if not table:
        raise ConfigurationError('Aggregates table not configured')

    caller = _request_caller()
    if not _board_admin(caller):
        # The row's STORED project is gated too, so naming a private project's row
        # id answers 404 rather than a 409 confirming it exists. When it matches the
        # body's project it was gated above; a missing row falls to the condition.
        stored = _fetched_row(table, path_row_id)
        stored_project = stored.get('project_id') if stored else None
        if isinstance(stored_project, str) and stored_project != project_id:
            _project_access_for(stored_project, caller, project_access.LEVEL_EDIT, _request_scope())

    # The LEGACY half of the freeze — see the docstring. A row balloted before the
    # mark existed satisfies the write's condition, so it has to be refused here,
    # with the same 409 the condition produces: which mechanism refused is plumbing,
    # and the caller's remedy (reload, see the current rows) is identical.
    if _row_holds_a_value_bearing_ballot(table, path_row_id):
        raise ConflictError(
            'This row cannot be recomposed: a ballot has already frozen its '
            'composition'
        )

    now = now_iso()
    try:
        response = table.update_item(
            Key={'pk': _board_pk(), 'sk': _row_sk(path_row_id)},
            UpdateExpression=(
                'SET #document_ids = :document_ids, #updated_at = :updated_at'
            ),
            # THE FREEZE. All three conjuncts matter: `attribute_exists` because
            # `update_item` is an upsert and would otherwise create a bare row
            # record for an id that never existed; the frozen mark because that is
            # what the first ballot writes; the project because the ids were
            # validated against THAT project's documents and no other.
            ConditionExpression=(
                f'attribute_exists(sk) AND attribute_not_exists({ROW_FROZEN_AT_FIELD}) '
                'AND #project_id = :project_id'
            ),
            ExpressionAttributeNames={
                '#document_ids': 'document_ids',
                '#updated_at': 'updated_at',
                '#project_id': 'project_id',
            },
            ExpressionAttributeValues={
                ':document_ids': document_ids,
                ':updated_at': now,
                ':project_id': project_id,
            },
            ReturnValues='ALL_NEW',
        )
    except ClientError as e:
        if e.response.get('Error', {}).get('Code') != 'ConditionalCheckFailedException':
            logger.exception(f'Failed to recompose prioritization row: {e}')
            raise ServiceError('Failed to change the row composition') from e
        # ONE answer for all three ways the condition fails, and it is a 409 rather
        # than three statuses. Telling them apart would need a read the condition
        # exists to avoid, and the read could disagree with the write it is
        # explaining; what a caller can act on is the same in every case — reload
        # and see the current rows.
        raise ConflictError(
            'This row cannot be recomposed: it does not exist, it belongs to '
            'another project, or a ballot has already frozen its composition'
        ) from e
    except Exception as e:
        logger.exception(f'Failed to recompose prioritization row: {e}')
        raise ServiceError('Failed to change the row composition') from e

    stored = response.get('Attributes')
    if not isinstance(stored, dict):
        # `ALL_NEW` on a landed update always carries the item; answering the
        # composed request instead would claim a stored state nothing read.
        raise ServiceError('Failed to read the recomposed row back')
    return {'success': True, 'row': _row_payload(stored)}


def _row_holds_a_value_bearing_ballot(table, row_id: str) -> bool:
    """Does any stored ballot on this row carry a reviewer value?

    THE LEGACY HALF OF THE FREEZE, asked only by the recompose. The condition on
    the write (`attribute_not_exists(ROW_FROZEN_AT_FIELD)`) is the enforcement for
    every ballot written since that attribute existed — but ballots written by the
    code deployed BEFORE it carry no mark, and nothing migrates one in until the
    next save against that row. Asking the mark alone therefore recomposes exactly
    the rows that already hold real votes, which is the outcome the condition
    exists to rule out. This read closes that half; the condition keeps settling
    the race against a CONCURRENT first ballot, which a read can never do.

    Read-then-write is SOUND for this half where it is unsound for the race: a
    ballot that expressed a value cannot un-express it (a correction only assigns,
    never removes, and deleting ballots deletes their row with them), so "held one
    at the read" cannot go stale in the direction that matters.

    A VALUE-BEARING ballot, not any ballot record. A stamp-only save (`{}`, an
    all-null entry) writes a ballot record and deliberately does NOT freeze —
    `_ballot_transact_items` stamps the mark only when `_writes_a_reviewer_value`
    — and this read must not be stricter than the write it stands in for, or a
    page that PATCHes an empty entry on load would freeze every row it touched.

    A LEGACY `SCORES`-MAP VALUE DOES NOT FREEZE EITHER, and that is a decision,
    not a further gap of the same kind. A ballot's claim is "I scored THIS SET of
    documents", which is what a recompose would falsify; a pre-ballot value's
    claim is "somebody once scored THIS DOCUMENT", unattributed — and the
    read-through honours that claim through any recomposition, because
    `_legacy_scores_by_row` surfaces a value only on a row that still HOLDS its
    document. Drop the document and the value stops appearing; it is never left
    describing a set its author never saw, because it never described a set at
    all. Freezing on it would also freeze every default row of every pre-ballot
    deployment permanently — refusing this route's primary use (narrowing a
    default composition before anyone votes) for exactly the deployments
    upgrading, on values the module elsewhere treats as superseded by any real
    ballot. Pinned by
    `test_a_row_holding_only_a_legacy_scores_value_is_not_frozen`.

    Strongly consistent and projected to the value fields, for the same reasons
    `_row_ballot_keys` states: this read GATES a write, and a ballot's note
    is content this question has no use for beyond its presence. Short-circuits on
    the first value found; past the page budget it RAISES like every bounded read
    here, because "could not enumerate the ballots" must not be read as "there are
    none" by a route about to recompose the row.
    """
    # (8.00.00, G164) A row's ballots are in the ballots' own partition, and in the board's while the move is not done:
    # a value in either copy is a value of the ballot as read (shared/prioritization_ballots.py ``merged_ballot``).
    return any(_partition_holds_a_value(table, pk, row_id) for pk in _ballot_partitions(table))


def _partition_holds_a_value(table, pk: str, row_id: str) -> bool:
    """Whether a ballot of the row in partition ``pk`` carries a reviewer value (``_row_holds_a_value_bearing_ballot``
    states why, and why past the page budget it RAISES)."""
    query_kwargs: dict[str, Any] = {
        'KeyConditionExpression': _row_ballots_condition(pk, row_id),
        # Aliased wholesale rather than checked one by one against the reserved-word
        # list: the axes are the built-ins (`_ballot_expressed_a_value` explains why
        # only those), and an id must never collide with a word DynamoDB reserves.
        # ONE join over all the aliases, so no shape can produce a stray comma.
        'ProjectionExpression': ', '.join(
            [f'#axis_{i}' for i in range(len(DEFAULT_SCORE_AXES))] + ['#notes']
        ),
        'ExpressionAttributeNames': {
            **{f'#axis_{i}': axis for i, axis in enumerate(DEFAULT_SCORE_AXES)},
            '#notes': 'notes',
        },
        'ConsistentRead': True,
    }
    for _ in range(MAX_PRIORITIZATION_PAGES):
        response = table.query(**query_kwargs)
        if any(
            _ballot_expressed_a_value(item) for item in response.get('Items', [])
        ):
            return True
        last_key = response.get('LastEvaluatedKey')
        if not last_key:
            return False
        query_kwargs['ExclusiveStartKey'] = last_key
    logger.error(
        "A prioritization row's ballots exceed %d query pages, so the recompose "
        'cannot tell whether one of them holds a reviewer value. Proceeding would '
        'recompose a row that may hold real votes.',
        MAX_PRIORITIZATION_PAGES,
    )
    # Its own words, not `_row_ballot_keys`' — that helper's docstring states
    # the rule this follows: the messages differ because the remedies would. Its
    # 500 is about a delete that cannot enumerate; this one is about a composition
    # change refused on unreadable history.
    raise ServiceError(
        'Too many ballots on this row to tell whether its composition is frozen'
    )


#: The compose's refusal once the project holds its bound.
_ROW_BOUND_MESSAGE = (f'This project already holds the {MAX_ROWS_PER_PROJECT} prioritization '
                      'rows one project may have; delete a row before composing another')
#: Where the count's write sits in a row create's transaction (the row's put first).
_ROW_COUNT_INDEX = 1


def _project_row_count(table, project_id: str) -> int:
    """The project's stored row count, computed once by the walk of the board's rows when it has none (8.00.00)."""
    return ensure_row_count(table, _board_pk(), project_id, lambda: len(_project_row_sort_keys(table, project_id)))


def _transact_row_create(table, item: dict, count_entry: dict) -> None:
    """The row's create-only put and its project's count increment, in one transaction (through the resource's
    client, which takes the resource's native values, as `_transact_delete_row` explains)."""
    table.meta.client.transact_write_items(TransactItems=[
        {'Put': {'TableName': table.name, 'Item': item, 'ConditionExpression': 'attribute_not_exists(sk)'}},
        count_entry,
    ])


def _project_row_sort_keys(table, project_id: str, *, limit: int | None = None) -> list[str]:
    """The sort key of every ROW of one project, in ascending key order.

    SINCE 8.00.00 (G232) ONLY A MISSING ROW COUNT IS COMPUTED WITH IT, once per project
    (`_project_row_count`, shared/prioritization_row_counts.py): the compose's bound and the
    delete's fence read the count row, so the keyspace walk below no longer gates every
    compose and delete, and the page-budget paragraph at the end is the cost of that one
    computation.

    A bounded, strongly-consistent query over the row keys only
    (`begins_with(sk, 'ROW#')`), so the ballots — which outnumber the rows — are not
    read to answer a question about rows. Strongly consistent because it GATES both
    of its callers' writes, and the case that matters is "composed moments ago".

    PROJECTED to `sk` and `project_id`, which is everything either caller reads.
    Without it every row of every project crossed the wire with its `document_ids`
    inline to answer a question about one project's row COUNT — the same cost
    `_row_ballot_keys` projects away one screen down.

    Filtered on the stored `project_id` field rather than by parsing the row id: a
    minted id says nothing about its project, which is exactly why the record carries
    the field (see DEFAULT_ROW_ID_PREFIX). That filter is applied HERE rather than as
    a DynamoDB `FilterExpression` because a filter is applied after the page is read
    and so changes nothing about what is paid for, while making the page's item count
    unpredictable — the pagination this loop performs is easier to reason about when
    every page it sees is a full one.

    `limit` STOPS EARLY once that many of the project's rows have been seen, which is
    what keeps the delete's sibling lookup from reading a whole keyspace to find one
    row. Ascending key order is preserved, so "the lowest-keyed sibling" is still
    deterministic: the first qualifying key of the first page is the lowest one there
    is.

    WHERE THE PAGE BUDGET ACTUALLY BINDS, in the style of the 98/20 arithmetic on
    `_row_ballot_keys` — reachable there was ruled out; here it is NOT. The 1MB
    page is spent on items as STORED, before the projection: a row record is its
    keys, flags and timestamps (~0.3KB) plus up to MAX_ROW_DOCUMENT_IDS document
    ids, so call it 0.5KB typically and ~4KB adversarially. That is ~2,000 rows per
    page typically (40,000 across 20 pages ≈ 800 projects at the 50-row cap) but
    only ~250 adversarial rows per page — 5,000 across the budget, ≈ 100 maxed-out
    projects. A deployment CAN reach that, and because the walk is over the WHOLE
    `ROW#` keyspace, crossing it raises for every project at once, on BOTH callers:
    the compose's count and the delete's sibling lookup share this read, so the two
    remedies for an over-large keyspace — stop adding rows, remove some — go down
    together, and only an operator deleting items directly can shrink it. That
    simultaneous lock-out is the concrete case for the `project_id` GSI follow-up
    the compose call site names: a GSI turns both callers into bounded queries on
    one project's rows and retires this walk entirely.
    """
    query_kwargs: dict[str, Any] = {
        'KeyConditionExpression': (
            Key('pk').eq(_board_pk()) & Key('sk').begins_with(ROW_SK_PREFIX)
        ),
        # `project_id` is not a DynamoDB reserved word; `sk` is the key itself.
        'ProjectionExpression': 'sk, project_id',
        'ConsistentRead': True,
    }
    sort_keys: list[str] = []
    for _ in range(MAX_PRIORITIZATION_PAGES):
        response = table.query(**query_kwargs)
        for item in response.get('Items', []):
            if not isinstance(item, dict) or item.get('project_id') != project_id:
                continue
            sort_key = str(item.get('sk', ''))
            if sort_key:
                sort_keys.append(sort_key)
            if limit is not None and len(sort_keys) >= limit:
                return sort_keys
        last_key = response.get('LastEvaluatedKey')
        if not last_key:
            return sort_keys
        query_kwargs['ExclusiveStartKey'] = last_key
    logger.error(
        'Prioritization rows exceed %d query pages while counting one '
        "project's rows.",
        MAX_PRIORITIZATION_PAGES,
    )
    raise ServiceError('Too many prioritization rows to read in one request')


#: The delete's refusal of a default row that is its project's only row.
_ONLY_ROW_MESSAGE = "A project's default row cannot be deleted while it is the project's only row"


def _row_count_decrement(table, row: dict, *, is_default: bool) -> dict | None:
    """The project's count decrement for the delete's transaction, or None when there is none to make.

    A row whose project cannot be read has no count: None, which only ever makes the delete of a DEFAULT row stricter
    (it refuses), and a non-default row is deleted as before. A default row of a project counted at one row or none is
    None too (the 409 without a write); otherwise the decrement holds only while more than one row is left, so a
    concurrent delete of the last sibling cancels this one (the 409 after the transaction). A non-default row's
    decrement has no lower bound: a count an out-of-band writer left low (a hand-made row) never blocks a delete.
    """
    project_id = row.get('project_id')
    if not isinstance(project_id, str) or not project_id:
        return None
    if not is_default:
        # (8.00.00 review) A non-default row's delete reads the stored count only: with none stored (a project
        # prioritised before 8.00.00) there is nothing to move, and the next compose computes it from the rows left.
        # Never the board's walk here, which fails on a board too large to walk: deleting rows is its remedy.
        stored = read_row_count(table, _board_pk(), project_id)
        return None if stored is None else decrement_entry(table, _board_pk(), project_id, keep=None)
    if _project_row_count(table, project_id) < 2:
        return None
    return decrement_entry(table, _board_pk(), project_id, keep=1)


def _row_ballot_keys(table, row_id: str) -> list[dict[str, str]]:
    """The key of every ballot keyed to one row, in each partition its ballots are in (8.00.00, G164: the ballots' own,
    and the board's while the scope's move is not done, ``_ballot_partitions``; a ballot in both is two keys, both
    deleted).

    `begins_with(sk, 'BALLOT#{row_id}#')` — the trailing '#' is what keeps the prefix
    from also matching a row id this one is a prefix of, which minted ids make
    possible in principle and a hand-created one makes possible in practice.
    Strongly consistent, because a ballot missed here is a ballot the delete leaves
    behind.

    PROJECTED to the key. Nothing about a ballot's contents decides whether it is
    deleted — it is deleted because the row it describes is going — and the ballots
    of a heavily-reviewed row carry notes this would otherwise pull across the wire.

    Bounded at MAX_ROW_BALLOTS_PER_DELETE and then REFUSED rather than truncated: a
    short read here would delete the row and leave the ballots that did not fit,
    which is exactly the orphan the whole path exists to prevent.

    THE PAGE-EXHAUSTION BRANCH IS UNREACHABLE TODAY, and kept as a guard rather than
    dropped. A page of key-only projected items holds far more than the 98/20 ≈ 5
    ballots that would be needed to spend the page budget before the ballot bound, so
    the ballot bound always binds first. It is retained because the two limits are
    independent — MAX_ROW_BALLOTS_PER_DELETE follows DynamoDB's transaction cap and
    MAX_PRIORITIZATION_PAGES the read this module performs everywhere — so raising
    either without the other makes it live, and a loop with no terminating case is
    not something to leave behind on the strength of an arithmetic coincidence.
    Stated here rather than left to a reader, because a distinct, carefully-worded
    message reads as a live path.

    The two messages differ because the remedies would: one is a row too heavily
    balloted for one transaction, the other a partition that has outgrown the read. A
    single message covering both would name the wrong cause for whichever case it was
    not written about.
    """
    keys: list[dict[str, str]] = []
    for pk in _ballot_partitions(table):
        _append_row_ballot_keys(table, pk, row_id, keys)
    return keys


def _append_row_ballot_keys(table, pk: str, row_id: str, keys: list[dict[str, str]]) -> None:
    """Append the key of every ballot of the row in partition ``pk`` to ``keys``, the bound counted over every
    partition's (``_row_ballot_keys`` states both refusals)."""
    query_kwargs: dict[str, Any] = {
        'KeyConditionExpression': _row_ballots_condition(pk, row_id),
        'ProjectionExpression': 'sk',
        'ConsistentRead': True,
    }
    for _ in range(MAX_PRIORITIZATION_PAGES):
        response = table.query(**query_kwargs)
        keys.extend(
            {'pk': pk, 'sk': str(item['sk'])} for item in response.get('Items', [])
            if isinstance(item, dict) and item.get('sk')
        )
        if len(keys) > MAX_ROW_BALLOTS_PER_DELETE:
            logger.error(
                'A prioritization row holds more than the %d ballots one atomic '
                'delete can remove. Deleting it in several writes would leave '
                'orphaned ballots between them, which is the fault this path exists '
                'to prevent.',
                MAX_ROW_BALLOTS_PER_DELETE,
            )
            raise ConflictError(
                f'This row holds more than the {MAX_ROW_BALLOTS_PER_DELETE} ballots '
                'that can be removed together with it in one atomic write'
            )
        last_key = response.get('LastEvaluatedKey')
        if not last_key:
            return
        query_kwargs['ExclusiveStartKey'] = last_key
    logger.error(
        "A prioritization row's ballots exceed %d query pages, so the delete cannot "
        'enumerate them all. Deleting the row on a short read would orphan the '
        'ballots it did not see.',
        MAX_PRIORITIZATION_PAGES,
    )
    raise ServiceError('Too many ballots on this row to read in one request')


def _transact_delete_row(
    table, row: dict, row_id: str, ballot_keys: list[dict[str, str]], count_entry: dict | None
) -> None:
    """Remove the row record and every listed ballot in ONE transaction.

    The row's delete carries the fence: it must still exist, and its
    ROW_BALLOT_WRITES_FIELD must read exactly what it read when the row was fetched
    — which the ballot transaction increments, so a ballot landing at any point
    after that fetch cancels this write rather than being orphaned by it. The
    snapshot is taken BEFORE the ballots are enumerated, so a ballot arriving during
    the enumeration also cancels the delete even though the enumeration saw it: the
    fence is deliberately conservative, because a spurious 409 costs a retry and a
    missed one costs an orphaned ballot. A row that had never taken a ballot fences
    on the attribute being ABSENT, which is the same assertion for the same reason.

    The fence value is passed through UNCONVERTED. It was read at the resource layer
    (a `Decimal`) and goes back as `:seen_writes` through `table.meta.client` — the
    RESOURCE'S client, which carries the resource's type serializer, so the `Decimal`
    becomes `{'N': '1'}` and the comparison holds. This is the one place in the module
    where a value read at the resource layer is fed back through a client-layer call,
    which is why it is written down: issuing this transaction on a bare
    `boto3.client('dynamodb')` instead would reject every native value in it outright.
    `test_projects_prioritization_row_lifecycle_moto.py` executes this against a real
    implementation for exactly that reason — the suite's fake accepts whatever `dict`
    it is handed, so it cannot tell a legal request from an illegal one.

    `count_entry`, when present, is the project's row count decrement
    (`_row_count_decrement`, 8.00.00): for a default row it holds only while another row
    is counted, which is what makes "the default row is not deleted while it is the
    project's only row" survive two admins acting at once (it replaced a check of one
    sibling row, found by walking the board's whole `ROW#` keyspace).

    A transaction cancelled BY A CONDITION is a 409 naming the state that moved, and
    nothing is written — a transaction either applies whole or not at all, which is
    the property this path is built on. A cancellation for any other reason
    (contention, throttling) is a 500, because "reload the page and try again" is
    advice about a state that did not actually change; see
    `shared.aws.cancelled_by_condition`.
    """
    items: list[dict] = [] if count_entry is None else [count_entry]
    seen_writes = row.get(ROW_BALLOT_WRITES_FIELD)
    row_delete: dict[str, Any] = {
        'TableName': table.name,
        'Key': {'pk': _board_pk(), 'sk': _row_sk(row_id)},
        'ExpressionAttributeNames': {'#ballot_writes': ROW_BALLOT_WRITES_FIELD},
    }
    if seen_writes is None:
        row_delete['ConditionExpression'] = (
            'attribute_exists(sk) AND attribute_not_exists(#ballot_writes)'
        )
    else:
        row_delete['ConditionExpression'] = (
            'attribute_exists(sk) AND #ballot_writes = :seen_writes'
        )
        row_delete['ExpressionAttributeValues'] = {':seen_writes': seen_writes}
    items.append({'Delete': row_delete})
    items.extend(
        {'Delete': {
            'TableName': table.name,
            'Key': dict(key),
        }}
        for key in ballot_keys
    )

    try:
        table.meta.client.transact_write_items(TransactItems=items)
    except ClientError as e:
        if (
            e.response.get('Error', {}).get('Code') != 'TransactionCanceledException'
            # Any condition in this transaction: the row's fence and the sibling's
            # existence are both states the caller reloads to see, so which one it
            # was does not change the answer. What DOES change it is a cancellation
            # that no condition caused — that is contention, and it is a 500 the page
            # will retry rather than a 409 it will not.
            or not cancelled_by_condition(e)
        ):
            logger.exception(f'Failed to delete a prioritization row: {e}')
            raise ServiceError('Failed to delete the prioritization row') from e
        logger.warning(
            'A prioritization row delete was cancelled; the row changed between '
            'reading its ballots and removing them, or its last sibling row was '
            'deleted concurrently. Nothing was written.'
        )
        raise ConflictError(
            'This row changed while it was being deleted; reload the page and '
            'try again'
        ) from e
    except Exception as e:
        logger.exception(f'Failed to delete a prioritization row: {e}')
        raise ServiceError('Failed to delete the prioritization row') from e


@app.put("/projects/prioritization/rows/<row_id>/lineage-ack")
@tracer.capture_method
def api_set_prioritization_row_lineage_ack(row_id: str):
    """Mark, or unmark, a row's `Crosses generations` label as intentional (#399).

    Body `{project_id, acknowledged, document_ids}`. `document_ids` is the set the
    reviewer was looking at; marking requires it to equal the row's stored set, so an
    acknowledgement can only ever describe the documents somebody actually saw. The
    record and why it lapses on its own when the row is recomposed:
    `shared/row_lineage_ack.py`.

    NOT FENCED BY THE FREEZE. The mark changes no document and no ballot, only which
    words the row shows, so a balloted row may be marked like any other. Edit access on
    the row's project, the same gate a recompose has: the mark is shared team state
    every reviewer of the row sees.

    The row is read first so that a row of ANOTHER project, or one that does not
    exist, answers one 404 without saying which; the write then repeats the
    project and (for a mark) the document set in its condition, so a recompose racing
    this request makes it a 409 rather than an acknowledgement of a set nobody saw.
    """
    path_row_id = validated_row_id(row_id)
    body, project_id, _documents = _row_request_project()
    acknowledged, document_ids = row_lineage_ack.validated_ack_request(body, MAX_ROW_DOCUMENT_IDS)

    table = get_aggregates_table()
    if not table:
        raise ConfigurationError('Aggregates table not configured')

    stored = _consistent_row_read(
        table, path_row_id,
        'Failed to read a prioritization row before a lineage acknowledgement',
        'Failed to update the row',
    )
    if not isinstance(stored, dict) or stored.get('project_id') != project_id:
        raise NotFoundError('Prioritization row not found')
    if not acknowledged and row_lineage_ack.LINEAGE_ACK_FIELD not in stored:
        # Nothing to withdraw: answer the row as it is rather than bump `updated_at`.
        return {'success': True, 'row': _row_payload(stored)}

    names = {'#ack': row_lineage_ack.LINEAGE_ACK_FIELD, '#project_id': 'project_id',
             '#updated_at': 'updated_at'}
    values: dict[str, Any] = {':project_id': project_id, ':updated_at': now_iso()}
    condition = 'attribute_exists(sk) AND #project_id = :project_id'
    if acknowledged:
        stored_ids = stored.get('document_ids')
        if not isinstance(stored_ids, list) or not row_lineage_ack.same_document_set(
                _row_document_ids(stored), document_ids):
            raise ConflictError(
                "This row's documents changed since the page was loaded; reload the "
                'page and try again'
            )
        update = 'SET #ack = :ack, #updated_at = :updated_at'
        values[':ack'] = row_lineage_ack.ack_record(
            document_ids, _request_caller().subject, values[':updated_at'])
        # The STORED list, verbatim: the condition asks "is the row still exactly what
        # was compared above", and the stored value is the one DynamoDB holds.
        values[':stored_ids'] = stored_ids
        names['#document_ids'] = 'document_ids'
        condition += ' AND #document_ids = :stored_ids'
    else:
        update = 'REMOVE #ack SET #updated_at = :updated_at'

    try:
        response = table.update_item(
            Key={'pk': _board_pk(), 'sk': _row_sk(path_row_id)},
            UpdateExpression=update,
            ConditionExpression=condition,
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
            ReturnValues='ALL_NEW',
        )
    except ClientError as e:
        if not is_conditional_check_failure(e):
            logger.exception(f'Failed to update a row lineage acknowledgement: {e}')
            raise ServiceError('Failed to update the row') from e
        raise ConflictError(
            'This row changed while it was being updated; reload the page and try again'
        ) from e
    except Exception as e:
        logger.exception(f'Failed to update a row lineage acknowledgement: {e}')
        raise ServiceError('Failed to update the row') from e

    attributes = response.get('Attributes')
    if not isinstance(attributes, dict):
        raise ServiceError('Failed to read the updated row back')
    return {'success': True, 'row': _row_payload(attributes)}


@app.delete("/projects/prioritization/rows/<row_id>")
@tracer.capture_method
def api_delete_prioritization_row(row_id: str):
    """Delete one row TOGETHER WITH ITS BALLOTS. Admin only.

    ONE ATOMIC WRITE, so no ballot outlives the row it describes. A row and its
    ballots share a partition precisely so this is possible: the ballots are read
    with `begins_with(sk, 'BALLOT#{row_id}#')`, and the row record plus every ballot
    found go into a single `transact_write_items`. Deleting the row first and its
    ballots afterwards would leave, on any failure between the two, exactly the
    orphaned ballots the page read counts and warns about — the warning whose rising
    count is the signal that this path is NOT working (#342).

    FENCED on the row not having changed since the ballots were enumerated.
    ROW_BALLOT_WRITES_FIELD is what the ballot transaction increments, so a ballot
    landing between the read and the delete moves it and the transaction is
    cancelled rather than committing a delete that would leave that ballot behind.
    The caller is answered 409 and retries against the current state. A transaction
    cannot both enumerate and delete, so the fence is what closes the gap the
    enumeration opens.

    `ballots_deleted` IS THE EVIDENCE the deletion was complete. It is the only
    thing the caller has: the row is gone, so nothing can be re-read to check, and a
    bare `{'success': True}` would be identical whether the ballots went with the
    row or were left orphaned in the partition.

    ADMIN ONLY, through the shared `require_admin` — the one destructive action on a
    row, per the decision recorded on #339, and the reason a frozen row is never
    edited but may be deleted. A non-admin caller is refused BEFORE anything is
    read, so a 403 costs no round trip and, more importantly, cannot be a 403 that
    deleted something first.

    THE DEFAULT ROW IS NOT DELETABLE WHILE IT IS THE PROJECT'S ONLY ROW. The page
    invites a PRD or a PR/FAQ for a project with no scorable document, so a project
    whose only row was deleted would show that invitation beside documents it still
    holds — and the create route is idempotent on a derived key, which makes the
    resulting state one nothing in the product can repair by asking again.
    """
    _require_board_admin()
    path_row_id = validated_row_id(row_id)

    table = get_aggregates_table()
    if not table:
        raise ConfigurationError('Aggregates table not configured')

    row = _fetched_row(table, path_row_id)
    if row is None:
        raise NotFoundError('That prioritization row does not exist')
    # The route is admin-only and admins hold every project; kept so relaxing `require_admin` cannot silently open
    # private projects' rows. A deleted project's row is still the admin's to delete (for_cleanup, 7.198.00).
    row_project = row.get('project_id')
    if isinstance(row_project, str) and row_project:
        _require_row_project_edit(row_project, for_cleanup=True)

    # Only a DEFAULT row needs a sibling, and only a default row pays the query that
    # looks for one: a row somebody composed is never the reason a project has a row
    # at all, so deleting it can never leave the page inviting a PRD for a project
    # that has one.
    is_default = _is_default_row(row)
    # The project's row count (8.00.00, G232) moves with the delete, and fences it: a default row goes only while
    # another row is left, so two admins deleting the last two rows at once cannot both commit.
    count_entry = _row_count_decrement(table, row, is_default=is_default)
    if is_default and count_entry is None:
        raise ConflictError(_ONLY_ROW_MESSAGE)

    ballot_keys = _row_ballot_keys(table, path_row_id)
    _transact_delete_row(table, row, path_row_id, ballot_keys, count_entry)
    # A ballot found in both partitions while it moves (8.00.00, G164) is one ballot: counted once.
    ballots_deleted = len({key['sk'] for key in ballot_keys})
    # Its open room vote ends with it (best effort, `shared.voting_session_close`), on this row's own board: a
    # workspace's row id never closes the deployment's vote of the same id, nor the other way round.
    close_row_sessions(table, [path_row_id], workspace=_request_scope().workspace)
    # THE ONLY TRACE A COMPLETED DELETE LEAVES. `ballots_deleted` is evidence only in
    # the caller's own response body, and every ballot removed here is a durable
    # decision record — so an operator asked "where did the team's score go?" has
    # nothing to read without this, and the page read's discard-warning count cannot
    # tell a legitimate delete from the orphaning it is watching for. The cancelled
    # case already logs; leaving the successful one silent made the delete that
    # actually removed data the one with no record of it.
    #
    # No caller identity and no ballot content, per the module's standing rule: the
    # row id and the counts are what an investigation needs, and a reviewer's subject
    # is not.
    logger.info(
        'Deleted prioritization row %s (default: %s) with %d ballot(s)',
        path_row_id, is_default, ballots_deleted,
    )
    return {
        'success': True,
        'row_id': path_row_id,
        'ballots_deleted': ballots_deleted,
    }


@app.post("/projects/prioritization/rows")
@tracer.capture_method
def api_create_prioritization_row():
    """Ensure the default row of one project exists, and return it.

    IDEMPOTENT, which is the whole contract: asking twice yields the SAME row
    rather than a second one. The row id is derived from the project id
    (`_default_row_id`) and the write is conditional on the key not already
    existing, so two callers racing on a project that has never been prioritised
    end with one row — the loser's condition fails and it reads back the row the
    winner wrote. A minted id plus a read-then-write would lose that race silently
    and give one project two default rows, each with its own ballots.

    Composed from the project's own documents, and REFUSED for a project with no
    scorable document: a row with nothing to score is not a row, and the page
    already has words inviting a PRD or a PR/FAQ for that project. So "a project
    with no scorable documents has no row" is enforced here rather than left to
    whoever calls.

    Authenticated exactly like every other prioritization route — it is under the
    same `/projects` proxy — and deliberately open to any signed-in reviewer, per
    the decision recorded on the issue: the freeze phase 2 adds is the protection,
    not the identity of whoever created the row.

    TWO BODY SHAPES. `{project_id}` answers `{success, created, row}` (or the
    item's error status) exactly as it always has. `{project_ids: [...]}` (at most
    MAX_ROW_ENSURE_BATCH) ensures every project in one request and answers
    `{success, rows: [{project_id, created, row}], errors: [{project_id, status,
    error}]}`, each item through the same path and the same access check as the
    single shape (`shared/prioritization_row_batch.py`). Naming both is refused.
    """
    body = json_object_body(app)
    if 'project_ids' not in body:
        project_id = validated_row_id(body.get('project_id'), field='project_id')
        return _ensure_default_row(project_id)
    if 'project_id' in body:
        raise ValidationError('Send either project_id or project_ids, not both')
    return ensure_rows_batch(batch_project_ids(body.get('project_ids')), _ensure_default_row)


def _ensure_default_row(project_id: str) -> dict:
    """Ensure one project's default row; the single-row answer, or an ApiError."""
    documents = _row_project_documents(project_id)
    document_ids, prototype_id = _default_row_composition(documents)
    if not document_ids:
        raise ValidationError(
            'This project has no PRD or PR/FAQ to score, so it has no prioritization row'
        )

    table = get_aggregates_table()
    if not table:
        raise ConfigurationError('Aggregates table not configured')

    row_id = _default_row_id(project_id)
    # CONCRETE ids, never the selector that chose them. See `_default_row_composition`.
    item = _row_record(row_id, project_id, document_ids, prototype_id, is_default=True)
    try:
        # The project's row count moves with the row (8.00.00, G232): counted first (once, for a project with none).
        _project_row_count(table, project_id)
        # THE idempotence: the row's put is create-only. Not a read-then-write: two simultaneous
        # callers both read "no row" and both write, and one project ends up with two rows
        # holding two disjoint sets of ballots. The count's half has no bound: a default row is
        # never refused for the compose's limit.
        _transact_row_create(table, item, increment_entry(table, _board_pk(), project_id, bound=None))
    except ClientError as e:
        codes = cancellation_codes(e)
        if not codes or codes[0] != CONDITION_FAILED:
            logger.exception(f'Failed to create prioritization row for {project_id}: {e}')
            raise ServiceError('Failed to create the prioritization row') from e
        # Already there — which is a success for a route whose contract is "this
        # row exists". Read it back rather than answering the item just composed:
        # the stored row is the one the ballots are keyed to, and its composition
        # is whatever it was created with, not what "latest of each type" would
        # pick today.
        existing = table.get_item(
            Key={'pk': _board_pk(), 'sk': _row_sk(row_id)}
        ).get('Item')
        if not isinstance(existing, dict):
            # The condition said the item exists and the read says it does not,
            # which only a deletion between the two calls explains. Reported rather
            # than papered over with the composed item, which would claim a
            # composition nothing stored.
            raise ServiceError('Failed to read the prioritization row back') from e
        return {'success': True, 'created': False, 'row': _row_payload(existing)}
    except Exception as e:
        logger.exception(f'Failed to create prioritization row for {project_id}: {e}')
        raise ServiceError('Failed to create the prioritization row') from e

    return {'success': True, 'created': True, 'row': _row_payload(item)}


def _split_prioritization_partition(
    items: list[dict],
) -> tuple[dict, dict[str, dict], list[tuple[str, str, dict]]]:
    """(legacy SCORES map, rows by id, every ``(row_id, reviewer, ballot)``) of one partition read."""
    legacy_scores: dict = {}
    rows_by_id: dict[str, dict] = {}
    all_ballots: list[tuple[str, str, dict]] = []

    for item in items:
        sk = item.get('sk') or ''  # pragma: no mutate  any stand-in for a missing key is unparsable alike
        if sk == LEGACY_SCORES_SK:
            stored = item.get('scores')
            legacy_scores = stored if isinstance(stored, dict) else {}
            continue
        if sk.startswith(ROW_SK_PREFIX):
            # Verification fixture rows are written into this partition on purpose,
            # so the fixture exercises the real read paths — which means this walk
            # picks them up like any other row. Skip them here for the same reason
            # `list_projects` does: a verification run must not appear in anyone's
            # prioritization. The fixture's own probe reads by exact key, not here.
            if is_verification_fixture(item):
                continue
            row_id = sk[len(ROW_SK_PREFIX):]
            if row_id:
                rows_by_id[row_id] = item
            continue
        parsed = _parse_ballot_sk(sk)
        if not parsed:
            continue
        row_id, reviewer = parsed
        all_ballots.append((row_id, reviewer, item))
    return legacy_scores, rows_by_id, all_ballots


@app.get("/projects/prioritization")
@tracer.capture_method
def api_get_prioritization_scores():
    """Return the rows, the caller's own ballots on them, and the team aggregate.

    Three maps, ALL KEYED BY ROW ID, out of ONE query on the partition:

      * `rows` — what each row is: its project and the concrete document ids it
        holds. Returned with the scores rather than behind a route of its own, so
        the page learns what every row contains without a second round trip per
        row.
      * `scores` — the CALLER'S own ballot per row (or a legacy pre-ballot value on
        a row whose documents carry one and where the caller has none yet).
      * `aggregates` — what every reviewer together said, per row.

    A stored ballot naming a row that no longer resolves is IGNORED rather than
    allowed to break the page: it contributes to nothing and appears in nothing.
    That is the read behaving like the rest of this module does about unreadable
    stored values — there is nobody to tell, so the choice is between silence and
    inventing a row — and it is what makes a deleted row (phase 2) a non-event for
    a reader here.

    A failed read RAISES. Returning an empty map made "the read failed" and
    "nobody has scored anything" indistinguishable, so a transient DynamoDB error
    looked like an unscored backlog — and a save from that state would then
    persist zeros over real ballots.
    """
    subject = _caller_reviewer_subject()
    try:
        items = _read_prioritization_partition()
    except ApiError:
        raise
    except Exception as e:
        logger.exception(f"Failed to read prioritization ballots: {e}")
        raise ServiceError('Failed to read prioritization scores') from e

    caller_segment = _reviewer_segment(subject)
    legacy_scores, rows_by_id, all_ballots = _split_prioritization_partition(items)
    # The scoring setup lives in the same partition (`sk=CONFIG`), so the one
    # query already holds it; no stored setup = the four built-ins, version 0.
    setup = axes_mod.config_from_partition(items)
    active_ids = axes_mod.active_axis_ids(setup['axes'])

    # A ballot whose row does not resolve is dropped here, once, so that neither
    # the caller's own map nor the aggregate can name a row the response does not
    # describe. Filtering in only one of the two places is how `scores` came to
    # disagree with `aggregates` about the legacy value, one field over.
    #
    # COUNTED AND LOGGED, not dropped in silence. A discarded ballot is somebody's
    # opinion disappearing, and until this read the discard left no trace at all:
    # no log, no count, a 200, and a row reading as never scored. That is the same
    # class of fault this function refuses one screen up, where crossing the page
    # bound RAISES rather than truncating because "a silently-short window is
    # exactly how this codebase has been bitten before" — so it should not be
    # silent here either.
    #
    # A warning rather than a raise, because a stale ballot must never take the
    # page down, and aggregated rather than per-item so one poisoned partition
    # cannot flood the log. Two shapes reach it: the one-time cost of this change
    # (ballots keyed by a DOCUMENT id, written by the deployment before rows
    # existed — abandoned deliberately, no migration), and any future ballot whose
    # row has gone. Phase 2 introduces row deletion, which is when the second
    # becomes ordinary and needs the delete-row-with-its-ballots path rather than
    # this line; the count is what will show whether that is working.
    # Rows of projects the caller cannot VIEW are withheld whole — the row, its
    # ballots, its aggregate and any legacy value that would land on it. Hidden
    # BEFORE the ballot walk, so their ballots are skipped rather than counted as
    # orphans by the warning below.
    hidden_rows = _rows_hidden_from_caller(rows_by_id)
    for row_id in hidden_rows:
        rows_by_id.pop(row_id, None)

    ballots_by_row: dict[str, list[dict]] = {}
    caller_ballots: dict[str, dict] = {}
    unresolved_rows: set[str] = set()
    unresolved_ballots = 0
    for row_id, reviewer, item in all_ballots:
        if row_id in hidden_rows:
            continue
        if row_id not in rows_by_id:
            unresolved_rows.add(row_id)
            unresolved_ballots += 1
            continue
        ballots_by_row.setdefault(row_id, []).append(item)
        if reviewer == caller_segment:
            caller_ballots[row_id] = item

    if unresolved_ballots:
        # EVERY read, not once per environment, and the message has to say so: nothing in the app
        # deletes an orphaned ballot, so a partition holding one logs this on every page load until an
        # operator removes it (scripts/projects/remove_orphan_ballots.py, its delete recorded first;
        # docs/prioritization.md "Orphaned ballots"). A line that implied "once" would leave
        # an on-call reader hunting for a recurrence that is the normal state.
        #
        # The row ids are not logged: one of them is a document id from the old key
        # shape, and this module's rule is not to echo stored identifiers. The counts
        # are what make the loss detectable, and naming the remedy is what keeps a
        # permanent warning from being permanent noise.
        logger.warning(
            'Discarded %d prioritization ballot(s) across %d row id(s) that no row '
            'record describes; repeats on every read until those items are removed. '
            'A stable count is the expected one-off from ballots written before rows '
            'existed. A RISING count means ballots are being written against rows '
            'that do not exist, which is a defect rather than history.',
            unresolved_ballots,
            len(unresolved_rows),
        )

    scores = {
        row_id: _score_payload(row_id, ballot, active_ids)
        for row_id, ballot in caller_ballots.items()
    }
    # Read-through: a row the caller has not scored, but one of whose documents
    # carries a pre-ballot value, still shows that value rather than looking
    # unscored. `_legacy_scores_by_row` is what decides which row a document-keyed
    # legacy value lands on — the default row of the project owning the document.
    #
    # Only entries that EXPRESSED SOMETHING are read through. A value the write
    # path would refuse is not read through as if a reviewer had entered it: every
    # axis of an unreadable entry reads 0.0 out of `_axis_value`, so passing one to
    # `_score_payload` showed the caller an invented lowest score on all four axes
    # for a row `_aggregate_scores` correctly omits — the two halves
    # disagreeing about the same value.
    #
    # `_expresses_something` rather than `isinstance(entry, dict)`, because a type
    # filter closes only the non-dict shape: `{'impact': 'high'}` IS a dict and
    # would still read through as a full zero row. Built from the same
    # `_carries_axis` predicate the aggregate asks, so the two cannot drift and any
    # later unreadable shape is closed at both ends at once.
    #
    # The legacy map predates this route's validation and was written by a handler
    # with no type discipline, so neither shape is ruled out by construction, and
    # nothing migrates one away until the first save against that row.
    #
    # A SUPERSEDED value is not read through either, even to a caller who has no
    # ballot of their own: once somebody has voted, the unattributed value has been
    # replaced, and `_aggregate_scores` already stops counting it. Showing it here
    # would put a number in `scores` that the same response's `aggregates` says
    # nobody scored — and it would do so only when the best-effort
    # `_drop_legacy_score` happened to fail, so the page's starting numbers would
    # depend on whether a write nobody was told about landed.
    legacy_by_row = _legacy_scores_by_row(legacy_scores, rows_by_id, active_ids)
    superseded = _superseded_rows(ballots_by_row, active_ids)
    for row_id, entry in legacy_by_row.items():
        if row_id in scores or row_id in superseded:
            continue
        # ONE pre-ballot value per row, already chosen by `_legacy_scores_by_row`
        # (a vote in preference to a note, in a fixed document order). Choosing
        # there rather than here is what keeps `scores` and `aggregates` describing
        # the SAME opinion: they used to disagree by construction — this loop took
        # the first entry that expressed anything while the aggregate counted every
        # entry as its own reviewer.
        scores[row_id] = _score_payload(row_id, entry, active_ids)

    return {
        # The ballots ride along so `is_frozen` covers rows balloted before the
        # freeze mark existed (see `_is_frozen_row`) — this read already holds the
        # partition whole, so the legacy half costs nothing here.
        'rows': {
            row_id: _row_payload(row, ballots_by_row.get(row_id, ()))
            for row_id, row in rows_by_id.items()
        },
        'scores': scores,
        'aggregates': _aggregate_scores(ballots_by_row, legacy_by_row, setup['axes']),
        # Ordered as configured, archived ones included (`archived: true`), so the
        # page can label every metric a stored score names.
        'axes': axes_mod.wire_axes(setup['axes']),
        'config_version': setup['config_version'],
        # Whether this caller administers the board (``is_board_admin``, the setup save's and the row delete's gate).
        'board_admin': is_board_admin(),
    }


def _sets_axis(entry: dict, axis: str) -> bool:
    """Whether a SAVE writes this axis: it carries a value of at least the lowest
    slider position (1).

    0 is the API's own "unscored" value (`_axis_value`), and no slider can produce
    it — they run 1 … 5. So a 0 (or anything below 1) in a save is a client
    echoing an axis the reviewer never touched, and writing it destroyed a stored
    score: a one-slider save from a page sending the whole ballot left the other
    three axes reading "Not scored" (wave-4 live finding). It is treated like an
    absent or null axis — left unchanged. The read side keeps `_carries_axis`.
    """
    value = _readable_axis(entry, axis)
    return value is not None and value >= UNSCORED_FLOOR


def _assigns_an_axis(update_kwargs: dict) -> bool:
    """Whether a ballot write stores at least one score (not only a note/stamp)."""
    assigned = set(update_kwargs['ExpressionAttributeNames'].values())
    return bool(assigned - set(BALLOT_STAMP_FIELDS) - {'notes'})


def _ballot_update_kwargs(row_id: str, subject: str, entry: dict, now: str,
                          axis_ids: Iterable[str] = DEFAULT_SCORE_AXES) -> dict:
    """The single `update_item` that persists one row's ballot for one reviewer.

    Only the axes the caller ACTUALLY SENT are assigned. Writing all four
    unconditionally with `validate_int(default=0)` meant a body carrying just
    `{'impact': 5}` silently rewrote the reviewer's other three axes to zero —
    the same "a write destroys scores someone entered" defect this change exists
    to remove, merely relocated from between reviewers to inside one reviewer's
    own ballot. The verb is PATCH, so an omitted axis means "leave it alone".
    `notes` follows the same rule for the same reason.

    "Sent" means CARRIES A VALUE, not merely present as a key: an explicit
    `null` is treated as absent. Membership alone (`axis not in entry`) counted a
    null as sent and clamped it to 0 through `validate_int`, so `{'impact': null}`
    destroyed a reviewer's stored 4 — the same partial-write loss this method
    exists to prevent, surviving for one encoding of "no value". Since the intent
    here is "leave an unspecified axis alone", a serialiser that writes untouched
    fields as `null` is expressing exactly that intent and must be read that way
    (`validate_bool` in shared/api.py records the same null-is-absent reading).
    `notes` follows suit, so a null note preserves the stored text instead of
    blanking it.

    Present axes still go through `validate_int`, so an out-of-range slider is
    clamped to 0-5 rather than failing a whole multi-row save over one axis.
    Nothing here has to fall back, though: `_validated_ballot_entry` has already
    refused any axis that is not a clampable number, and any `notes` that is not a
    string or that exceeds MAX_BALLOT_NOTE_LEN — so `validate_int`'s `default` is
    unreachable and the note is written VERBATIM. It is not truncated here: a
    silently shortened note is a durable decision record losing its tail on a 200,
    which is the same loss refusing a non-string prevents. That ordering is
    deliberate — a value refused up front cannot half-persist a multi-row
    save, and neither an invented 0 nor a shortened note can overwrite what a
    reviewer stored.

    The three BALLOT_STAMP_FIELDS are always assigned; everything else is
    conditional. `_writes_a_reviewer_value` reads that distinction back off the
    kwargs this returns, which is what keeps `updated_count` counting ballots that
    stored something rather than keys received.
    """
    assignments = [f'#{field} = :{field}' for field in BALLOT_STAMP_FIELDS]
    names = {f'#{field}': field for field in BALLOT_STAMP_FIELDS}
    values: dict[str, Any] = {
        ':row_id': row_id,
        ':reviewer': _reviewer_segment(subject),
        ':updated_at': now,
    }

    for axis in axis_ids:
        if not _sets_axis(entry, axis):
            continue
        assignments.append(f'#{axis} = :{axis}')
        names[f'#{axis}'] = axis
        values[f':{axis}'] = validate_int(
            entry.get(axis),
            default=MIN_AXIS_VALUE,
            min_val=MIN_AXIS_VALUE,
            max_val=MAX_AXIS_VALUE,
        )

    notes = entry.get('notes')
    if notes is not None:
        # A non-string, and anything past MAX_BALLOT_NOTE_LEN, was refused up
        # front — so this is a string within the bound and is written as sent.
        # Never coerced and never shortened: writing `''` for a value that
        # expressed no note, or dropping the tail of one that ran long, both
        # destroyed text the reviewer had saved and reported success for the loss.
        assignments.append('#notes = :notes')
        names['#notes'] = 'notes'
        values[':notes'] = notes

    return {
        # (8.00.00, G164) The ballots' own partition, never the board's: a ballot written before stays readable there
        # until it is moved, and the read lays this one's fields over it (shared/prioritization_ballots.py).
        'Key': {'pk': _ballots_pk(), 'sk': _ballot_sk(row_id, subject)},
        'UpdateExpression': 'SET ' + ', '.join(assignments),
        'ExpressionAttributeNames': names,
        'ExpressionAttributeValues': values,
    }


def _writes_a_reviewer_value(update_kwargs: dict) -> bool:
    """Whether one ballot save stores anything the reviewer actually entered.

    Read off the WRITE rather than re-derived from the entry, deliberately.
    `updated_count` is a claim about what was written, so asking the update itself
    what it assigns cannot drift from what `_ballot_update_kwargs` decided to
    assign — where a second predicate over the entry would have to keep two
    readings of "carries a value" in step by hand, which is the drift
    `_readable_axis` was introduced to end elsewhere in this module.

    Everything past BALLOT_STAMP_FIELDS is a reviewer's own value: the four axes
    and the note. So an entry that changed nothing — `{}`, an all-null entry, or
    one whose only keys are unrecognised — stamps the ballot and answers 200, but
    does not count as a ballot written. Note this reads CHANGED, not SCORED: a
    reviewer deliberately clearing their note (`{'notes': ''}`) wrote a real
    change, and is counted, while `_is_a_vote` would call it silence. The two
    questions are different and each is asked where it belongs — this one of the
    counter, `_is_a_vote` of the legacy migration and the aggregate.
    """
    assigned = set(update_kwargs['ExpressionAttributeNames'].values())
    return bool(assigned - set(BALLOT_STAMP_FIELDS))


def _ballot_transact_items(table, update_kwargs: dict, row_id: str, now: str) -> list[dict]:
    """One reviewer's ballot and its row's freeze mark, as ONE transaction.

    TWO WRITES THAT MUST NOT BE SEPARABLE, for two reasons that arrive from opposite
    directions:

    * THE ROW MUST STILL EXIST (#342, and the criterion that issue keeps open). The
      route already reads every named row before the first write, but a keyed read
      followed by a write is complete only while nothing can delete a row. Deletion
      now exists, so the read and the write race: the row's `attribute_exists(sk)`
      moves onto the WRITE, in the same transaction as the ballot, and a delete
      landing between the two cancels the ballot instead of orphaning it.
    * THE BALLOT MUST FREEZE THE COMPOSITION. ROW_FROZEN_AT_FIELD is what a
      composition change asserts the absence of, so it has to be written at the
      instant the ballot lands — not afterwards, where a recompose could slip in
      between and leave a row whose documents nobody balloting on it ever saw.

    FREEZING FOLLOWS `_writes_a_reviewer_value`, NOT `_is_a_vote`. A ballot carrying
    only a note freezes exactly as a scored one does: the note is a durable decision
    record about the set of documents the row held when it was written, and
    recomposing the row afterwards would leave that record describing documents its
    author never saw. The module already distinguishes the two questions — "expressed
    a score" gates the legacy migration and the aggregate, "changed something" counts
    a ballot written — and this is the second reading. #339 records it as a
    deliberately stricter predicate than the vote-supersession helper, and says not
    to reuse that helper here.

    A stamp-only save — `{}`, an all-null entry — writes no reviewer value and so
    freezes nothing. It still takes this path, though, and that is not an oversight:
    the row's `attribute_exists(sk)` still has to hold, because such a save does
    write a ballot record and an orphan is an orphan whether or not a reviewer
    expressed anything in it.

    `ADD` on ROW_BALLOT_WRITES_FIELD rather than `if_not_exists(...) + 1`, so two
    concurrent ballots each move it and neither reads it first. It is what the delete
    fences on.
    """
    row_update: dict[str, Any] = {
        'TableName': table.name,
        'Key': {'pk': _board_pk(), 'sk': _row_sk(row_id)},
        # `attribute_exists(sk)` is on the ROW's write rather than the ballot's,
        # because `update_item` is an upsert: without it this would CREATE a bare row
        # record for a row somebody deleted, resurrecting a deleted proposal as a
        # side effect of scoring it — the outcome #342 rules out by name.
        'ConditionExpression': 'attribute_exists(sk)',
        'ExpressionAttributeNames': {'#ballot_writes': ROW_BALLOT_WRITES_FIELD},
        'ExpressionAttributeValues': {':one': 1},
    }
    freezes = _writes_a_reviewer_value(update_kwargs)
    if freezes:
        row_update['ExpressionAttributeNames']['#frozen_at'] = ROW_FROZEN_AT_FIELD
        row_update['ExpressionAttributeValues'][':now'] = now
    row_update['UpdateExpression'] = (
        ('SET #frozen_at = if_not_exists(#frozen_at, :now) ' if freezes else '')
        + 'ADD #ballot_writes :one'
    )
    # SPREAD rather than rebuilt field by field, and checked rather than trusted. A
    # `TransactItems[].Update` accepts a narrower set of keys than `update_item` does,
    # so a resource-only one (`ReturnValues`, `ReturnConsumedCapacity`) reaching here
    # is rejected by DynamoDB for the whole transaction — a ballot save failing on
    # something the ballot itself is not about. Rebuilding the item here instead would
    # SILENTLY DROP such a key, which is worse: it would discard part of what
    # `_ballot_update_kwargs` decided to write while answering 200. So the mismatch is
    # REFUSED, which turns a future addition there into a failure that names the
    # cause. (`test_projects_prioritization_row_lifecycle_moto.py` executes the shape
    # against a real implementation; the suite's fake accepts any `dict`.)
    #
    # RAISED RATHER THAN `assert`ed, though the reasoning above is why it is checked
    # at all. A bare `assert` is stripped under `python -O` (the PYTHONOPTIMIZE environment variable), which
    # would leave the malformed key reaching DynamoDB — the exact outcome this exists
    # to name — and an `AssertionError` in a request path is an unhandled 500 with a
    # bare message, bypassing the logging every other failure in this module routes
    # through. These were the only two bare asserts in the production Lambda tree.
    unsupported = set(update_kwargs) - TRANSACT_UPDATE_KEYS
    if unsupported:
        # The offending key is NAMED HERE AND ONLY HERE. A ServiceError's message
        # goes to the client verbatim (`_EXCEPTION_ANSWERS` in shared/api.py), and a reviewer
        # saving scores has no use for an internal function's kwargs — the log is
        # where the person who can act on the name will read it.
        logger.error(
            '_ballot_update_kwargs returned %s, which a transaction Update does not '
            'accept. The ballot was not written: DynamoDB would reject the whole '
            'transaction for a key the ballot itself is not about.',
            sorted(unsupported),
        )
        raise ServiceError('Failed to save prioritization scores')
    # The row's write is the ONE this transaction carries a condition on, and the save
    # reads the cancellation reason at BALLOT_TRANSACT_ROW_INDEX to tell a vanished row
    # from contention — so that constant is only meaningful while the row's write sits
    # at that position, carrying that condition.
    #
    # Pinned by a TEST rather than by a runtime check
    # (`test_the_row_index_the_reason_is_read_at_is_where_the_condition_actually_is`
    # builds this list and asserts both). It is a self-check over a literal built three
    # lines up and cannot fail from any input, so a runtime copy adds nothing the suite
    # does not already give — and would inherit the same `-O` caveat as the check above.
    return [
        {'Update': {'TableName': table.name, **update_kwargs}},
        {'Update': row_update},
    ]


#: The retired whole-map save's answer, the same in every place (the two-workspace suite expects exactly it).
RETIRED_SCORES_PUT: Final = "PUT /projects/prioritization is no longer supported; PATCH the caller's own scores instead"


@app.put("/projects/prioritization")
@tracer.capture_method
def api_put_prioritization_scores():
    """Refuse the retired whole-map overwrite.

    The route it replaces took the caller's map and made it EVERY reviewer's
    scores. Under per-reviewer ballots there is no honest thing for that to mean,
    so it is gone — but this stub has to stay, because deleting the route outright
    does not make the path unreachable. Powertools sorts routes into static and
    dynamic buckets at registration time and `_resolve` walks static before
    dynamic regardless of registration order, so with no literal route here
    `PUT /projects/prioritization` falls through to `PUT /projects/<project_id>`
    and reaches `update_project('prioritization', body)` — whose `update_item` is
    an upsert. That answers 200 while discarding the scores and leaving a phantom
    `PROJECT#prioritization` item behind, which is strictly worse than a refusal:
    it reports success for data it silently dropped.

    Answers 405 rather than 400, with the `Allow` header a 405 is required to carry.
    The distinction is not pedantry here: 400 says "your request was malformed",
    which sends a client looking at its body, while the body was fine and the VERB is
    what no longer exists. 405 plus `Allow` says exactly that, and names the verbs
    that do work — which is the whole of what a caller stranded on the retired route
    needs. Returned as a `Response` rather than raised, because the shared
    error classes map to fixed statuses and inventing a shared `MethodNotAllowedError`
    for one stub would put a class in `shared/api.py` with a single caller. The body
    keeps the `{'success': False, 'error': ...}` shape every other error answers with.
    """
    return Response(
        status_code=405,
        content_type=content_types.APPLICATION_JSON,
        # OPTIONS is listed because it really is served on this path — twice over:
        # API Gateway answers preflight from `defaultCorsPreflightOptions`, and the
        # resolver answers it too when CORS is configured. A header that claims to
        # enumerate what works has to include it.
        headers={'Allow': 'GET, PATCH, OPTIONS'},
        body=json.dumps({'success': False, 'error': RETIRED_SCORES_PUT}),
    )


def _validated_ballot_body(changed_scores: dict,
                           axes: Iterable[dict] = axes_mod.DEFAULT_AXES) -> list[tuple[str, Any]]:
    """Every ``(row_id, entry)`` of a ballot save, validated BEFORE the first write,
    so nothing malformed can leave a multi-row save half-persisted.

    Two keys differing only in surrounding whitespace address the SAME ballot
    once stripped, so writing both silently let one entry overwrite the other —
    with the winner decided by object order rather than by anything the caller
    said — and still reported `updated_count` as if two rows had been saved.
    Refused rather than de-duplicated, for the same reason `_validated_ballot_entry`
    refuses a non-dict: the request states two different scores for one row
    and there is no way to know which was meant. Refusing also keeps
    `updated_count` and MAX_BALLOTS_PER_SAVE counted in the unit they claim —
    ballots written, not keys received.
    """
    validated = [
        (validated_row_id(row_id, field='scores keys',
                          missing_message='scores keys must be non-empty row id strings'),
         _validated_ballot_entry(entry, axes))
        for row_id, entry in changed_scores.items()
    ]
    seen: set[str] = set()
    for row_id, _ in validated:
        if row_id in seen:
            raise ValidationError(
                'scores keys must be distinct row ids; two keys differing '
                'only in surrounding whitespace address the same ballot'
            )
        seen.add(row_id)
    return validated


def _write_ballot_transaction(table, update_kwargs: dict, row_id: str, now: str) -> None:
    """Write one row's ballot as ONE TRANSACTION, not one `update_item`.

    The ballot, the row's continued existence and the freeze mark land together
    or not at all. See `_ballot_transact_items` for why each of the three has to
    be in the same write as the others.
    """
    try:
        table.meta.client.transact_write_items(
            TransactItems=_ballot_transact_items(table, update_kwargs, row_id, now)
        )
    except ClientError as e:
        if (
            e.response.get('Error', {}).get('Code')
            != 'TransactionCanceledException'
            # ONLY a failed condition on the ROW's half means the row went
            # away. A cancellation for any other reason — above all
            # `TransactionConflict`, which two reviewers scoring one row at
            # the same moment reach because both `ADD` to the same record —
            # is re-raised into the save's 500, so the page releases it for a
            # retry. Answering 404 there told a reviewer whose save merely
            # lost a race to reload a row that is still there, and dropped
            # their ballot on advice that could never work.
            or not cancelled_by_condition(e, BALLOT_TRANSACT_ROW_INDEX)
        ):
            raise
        # The row's own condition failed, and the only thing it asserts is
        # that the row exists — so the row went away between the up-front pass
        # and this write, the delete-racing-a-ballot case (#342). 404, the
        # same answer the up-front pass gives, because it is the same fact
        # about the world; and nothing of this row's ballot was written,
        # because a transaction applies whole or not at all.
        raise NotFoundError(
            'scores name a row that does not exist; reload the page to get '
            'the current rows'
        ) from e


@app.patch("/projects/prioritization")
@tracer.capture_method
def api_patch_prioritization_scores():
    """Persist the caller's own ballot for each ROW in the request.

    Body shape is `{'scores': {row_id: {...}}}`; every entry is written as the
    CALLER'S ballot on that row.

    Each row is one TRANSACTION carrying two writes: the ballot, on the caller's own
    key — never a read-modify-write of a shared map, so concurrent reviewers cannot
    overwrite each other — and its row's mark (see `_ballot_transact_items`). Only the
    fields an entry carries are written, so a partial entry leaves the reviewer's
    other axes untouched. No `ttl` attribute is ever written: the aggregates table
    expires anything carrying one, and a ballot is a durable decision record.

    PARTIAL FAILURE, and why RETRYING IS SAFE. This is NOT all-or-nothing. Nothing
    malformed can half-apply — every key and every value is refused before the
    first write, and each row's two writes land together or not at all — but the rows
    are written sequentially, so a throttle or a timeout on row 3 of 10 leaves the
    first two durably persisted and answers a bare 500 that does not say so.
    Retrying the identical body is nonetheless safe, and it is worth being exact about
    WHICH of the two writes converges, because they do not converge in the same sense:

    * THE BALLOT CONVERGES. It is an upsert on a deterministic key derived from the
      row id and the caller's own subject, so a replay overwrites the reviewer's own
      record with the same values rather than adding a second one. This is the part
      that matters, and it is what makes "re-send the whole body" the right advice.
    * ROW_FROZEN_AT_FIELD CONVERGES TOO, because it is written with `if_not_exists`:
      a replay cannot move the instant a first ballot recorded.
    * ROW_BALLOT_WRITES_FIELD DOES NOT, and is not meant to. It is an `ADD`, so it
      counts WRITE ATTEMPTS THAT COMMITTED rather than reviewers, and a replay
      advances it — which is exactly what the delete's fence needs, since a fence
      that did not move under a replay would let a delete that enumerated before it
      commit over it. Nothing reads this number as a count of anything: it is
      published nowhere (`_row_payload`), and `reviewer_count` is derived from the
      ballot records themselves. The only consequence of the extra increment is that
      a delete racing the replay is cancelled with a 409 its caller retries — the
      conservative direction `_transact_delete_row` already argues for, where a
      spurious 409 costs a retry and a missed one costs an orphan.

    So a client that sees a 500 should re-send the whole body, not try to work out
    what landed: no ballot is lost, none is double-counted, and no freeze instant
    moves. A change that started publishing ROW_BALLOT_WRITES_FIELD, or deriving a
    reviewer count from it, would be relying on an idempotence it does not have.

    `updated_count` is returned only on success, where it is the number of BALLOTS
    WRITTEN — saves that stored a value the reviewer entered — which is at most the
    number of rows in the body and is fewer when an entry changed nothing.
    Counting keys received instead reported `updated_count: 3` for a body of three
    empty objects that stored no score, contradicting the very unit the
    duplicate-key refusal above is justified on ("ballots written, not keys
    received"). The count is read off the write itself (`_writes_a_reviewer_value`)
    rather than re-derived from the request, so it cannot drift from what was
    assigned.

    MAX_BALLOTS_PER_SAVE stays in the OTHER unit deliberately: it bounds keys
    received, because the cost it exists to bound is round trips, and an entry that
    expresses nothing still costs its `update_item`. So 100 empty entries do consume
    the whole budget — that is the budget doing its job, not the counter's unit
    leaking. One number describes work done for the caller, the other describes work
    done by the Lambda.

    On failure the count of rows written goes to the log and NOT to the
    response — deliberately, because a partial
    count invites exactly the reasoning the idempotence makes unnecessary (working
    out which rows to re-send) while being unreliable for it: the failing
    write may or may not have landed server-side, and the legacy migration for an
    already-counted row may still be outstanding. One number the client can
    act on ("retry the body") is better than a number it would have to interpret.
    """
    subject = _caller_reviewer_subject()
    body = json_object_body(app)
    changed_scores = body.get('scores') or {}
    if not isinstance(changed_scores, dict):
        raise ValidationError('scores must be an object keyed by row id')
    if not changed_scores:
        return {'success': True, 'message': 'No changes to save'}
    if len(changed_scores) > MAX_BALLOTS_PER_SAVE:
        raise ValidationError(
            f'scores may carry at most {MAX_BALLOTS_PER_SAVE} rows per save'
        )

    table = get_aggregates_table()
    if not table:
        raise ConfigurationError('Aggregates table not configured')
    # The setup decides which keys a save may score; a ballot validated against a
    # guessed one could store an archived metric, so a failed read is a 500.
    try:
        setup_axes = axes_mod.read_config(table, consistent=True, workspace=_request_scope().workspace)['axes']
    except Exception as e:
        logger.exception(f'Failed to read the prioritization scoring setup: {e}')
        raise ServiceError('Failed to save prioritization scores') from e

    validated = _validated_ballot_body(changed_scores, setup_axes)
    active_ids = axes_mod.active_axis_ids(setup_axes)

    # EVERY named row must exist BEFORE the first write, joining the up-front
    # pass above: a body naming one vanished row among five persists NOTHING,
    # which keeps the promise that only a mid-save infrastructure failure can
    # half-persist. Checked here rather than left to the read's discard (#342):
    # the discard protects the READER, but the WRITER was answered 200
    # `updated_count: 1` for a vote that then appeared nowhere — silent loss
    # reported as success. A keyed read per row is the price, and it is paid
    # only by a save (the page issues one per click, not per render); the
    # fetched records are then what the legacy migration reads, so the same key
    # is never read twice in one save.
    #
    # NO LONGER THE WHOLE STORY, and the difference is the point. This read used to
    # be the only existence check, which was honest only while nothing could delete a
    # row; deletion now exists, so the SAME assertion also rides on the write, inside
    # the transaction `_ballot_transact_items` builds. A delete landing between this
    # read and that write cancels the ballot rather than orphaning it.
    #
    # The read is kept for two things the condition cannot do: it refuses a body
    # naming one vanished row among five BEFORE the first write, so such a body
    # persists nothing rather than persisting the rows before the phantom; and it
    # returns the row records the legacy migration reads, so the same key is never
    # read twice in one save.
    rows_by_id = _fetched_ballot_rows(table, [row_id for row_id, _ in validated])
    # Scoring a row also needs VIEW on its project, refused with the SAME 404 as a
    # missing row (no existence leak) and before the first write, so a body naming
    # one private row persists nothing.
    if (
        any(row_id not in rows_by_id for row_id, _ in validated)
        or _rows_hidden_from_caller(rows_by_id)
    ):
        raise NotFoundError(
            'scores name a row that does not exist; reload the page to get '
            'the current rows'
        )

    now = now_iso()

    # Counted so a failure part way through a multi-row save is diagnosable.
    # Validation cannot half-persist a save, but a throttle or a timeout on
    # row 3 of 10 can, and a bare 500 says nothing about how far it got.
    # TWO counters, because the two questions are asked in different units and
    # only one of them is the caller's. `rows_written` is round trips issued,
    # which is what a partial-failure log has to report — how far the loop got.
    # `ballots` is saves that stored something the reviewer entered, which is what
    # `updated_count` claims to be.
    rows_written = 0
    ballots = 0
    # Read ONCE for the whole save, and lazily: a save that scores nothing never
    # touches it. See `_LegacyScores` for why the scope is the save.
    legacy = _LegacyScores(table)
    try:
        for row_id, entry in validated:
            update_kwargs = _ballot_update_kwargs(row_id, subject, entry, now, active_ids)
            _write_ballot_transaction(table, update_kwargs, row_id, now)
            rows_written += 1
            if _writes_a_reviewer_value(update_kwargs):
                ballots += 1
            # Same save: the pre-ballot value of every document this row holds goes
            # away — but ONLY when this ballot actually scored something, because
            # that value is a score and nothing else supersedes it. An entry that
            # expressed no axis would otherwise delete a value it did not replace.
            # The row record was already fetched by the existence pass above.
            if _assigns_an_axis(update_kwargs):
                legacy.drop_for_row(rows_by_id[row_id])
    except ApiError:
        raise
    except Exception as e:
        logger.exception(
            f"Failed to save prioritization ballot after {rows_written} of "
            f"{len(validated)} rows: {e}"
        )
        raise ServiceError('Failed to save prioritization scores') from e
    return {'success': True, 'updated_count': ballots}


# ============================================
# Prioritization scoring setup (docs/prioritization.md)
# ============================================


def _required_aggregates_table():
    return configured_table(get_aggregates_table(), 'Aggregates')


def _config_payload(config: dict) -> dict:
    return {
        'axes': axes_mod.wire_axes(config['axes']),
        'config_version': config['config_version'],
        'updated_at': config['updated_at'],
        'updated_by': config['updated_by'],
    }


def _setup_editor_subject() -> str | None:
    """Who saved the setup, as an erasure matches them: the subject a ballot of theirs is keyed by, or None when the
    caller has none a ballot could carry (the setup still saves, as one an erasure only lists for review)."""
    try:
        return _caller_reviewer_subject()
    except AuthorizationError:
        return None


def _setup_editor_label(event: dict) -> str:
    """Who saved the setup, as every signed-in reader may see it: the caller's
    name or username — never the email, which this API shows only to managers."""
    label = first_claim(event, ('name', 'cognito:username', 'username'))
    return label[:128] if label else 'An administrator'


@app.get("/projects/prioritization/config")
@tracer.capture_method
def api_get_prioritization_config():
    """The workspace's scoring setup (any signed-in user): `{axes, config_version,
    updated_at, updated_by}`; the four built-ins at version 0 when none is stored."""
    try:
        config = axes_mod.read_config(_required_aggregates_table(), workspace=_request_scope().workspace)
    except ApiError:
        raise
    except Exception as e:
        logger.exception(f'Failed to read the prioritization scoring setup: {e}')
        raise ServiceError('Failed to read the scoring setup') from e
    return _config_payload(config)


@app.put("/projects/prioritization/config")
@tracer.capture_method
def api_put_prioritization_config():
    """Replace the scoring setup. ADMIN ONLY.

    Body `{axes: AxisInput[], base_version}`. Validation (`axes_mod.validated_axes_update`)
    answers 400 with a message an admin can act on; a `base_version` that is no
    longer the stored one answers 409 (someone else saved first) — the conditional
    write is the authority, so two admins saving at once cannot both win. Stored
    ballots are never rewritten: an archived metric keeps its values, and a new
    one starts unscored. Bumps the cache config version so memoised reads refresh.
    """
    event = app.current_event.raw_event
    _require_board_admin()
    body = json_object_body(app)
    base_version = axes_mod.validated_base_version(body.get('base_version'))
    table = _required_aggregates_table()
    workspace = _request_scope().workspace
    try:
        current = axes_mod.read_config(table, consistent=True, workspace=workspace)
    except Exception as e:
        logger.exception(f'Failed to read the prioritization scoring setup: {e}')
        raise ServiceError('Failed to save the scoring setup') from e
    axes = axes_mod.validated_axes_update(body.get('axes'), current['axes'])
    if base_version != current['config_version']:
        raise ConflictError('Someone else changed the scoring setup; reload it and try again')
    try:
        saved = axes_mod.write_config(
            table, axes, base_version, workspace=workspace,
            now=now_iso(), updated_by=_setup_editor_label(event), updated_by_sub=_setup_editor_subject(),
        )
    except ApiError:
        raise
    except Exception as e:
        logger.exception(f'Failed to save the prioritization scoring setup: {e}')
        raise ServiceError('Failed to save the scoring setup') from e
    bump_config_version(table, workspace)  # the board's own scope's counter (3h-S3c)
    logger.info('Saved the prioritization scoring setup',
                extra={'config_version': saved['config_version'],
                       'active_axes': len(axes_mod.active_axis_ids(saved['axes']))})
    return {'success': True, **_config_payload(saved)}


# ============================================
# Product Context Routes
# ============================================

@app.get("/projects/<project_id>/product-context")
@tracer.capture_method
def api_get_product_context(project_id: str):
    return pc_get_context(project_id, workspace=_request_scope().workspace)


@app.put("/projects/<project_id>/product-context")
@tracer.capture_method
def api_update_product_context(project_id: str):
    # Who writes, and for an agent, a plan step or an MCP client whether its person's way of working lets the AI
    # write the product description (shared/product_proposal_routes.py writer_of, tenet 3).
    workspace = _request_scope().workspace
    return pc_update_context(project_id, json_body_value(app), workspace=workspace,
                             actor=product_proposal_routes.writer_of(app.current_event.raw_event, project_id,
                                                                     workspace=workspace))


@app.get("/projects/<project_id>/product-docs")
@tracer.capture_method
def api_list_product_docs(project_id: str):
    return pc_list_docs(project_id, workspace=_request_scope().workspace)


@app.post("/projects/<project_id>/product-docs/upload-url")
@tracer.capture_method
def api_create_product_doc_upload_url(project_id: str):
    return pc_create_upload_url(project_id, json_object_body(app), actor=_delete_actor(),
                                workspace=_request_scope().workspace)


@app.delete("/projects/<project_id>/product-docs/<doc_id>")
@tracer.capture_method
def api_delete_product_doc(project_id: str, doc_id: str):
    return pc_delete_doc(project_id, doc_id, actor=_delete_actor(), workspace=_request_scope().workspace)


def _started_feedback_assist(
    project_id: str, job_type: str, validate: Callable[[dict], None] | None = None,
) -> Response:
    """An assist that reads feedback: the body and the caller's category scope go into its config.

    ``validate`` answers the body's synchronous 400s before any job exists.
    """
    body = json_object_body(app)
    if validate is not None:
        validate(body)
    # The wizard's feedback selection, checked as a project's saved filters are (7.619.00): the work reads it.
    projects.validated_project_filters(body.get('filters'))
    return _started_assist(project_id, job_type, {
        'project_id': project_id, 'body_json': json.dumps(body),
        category_access.SCOPE_CONFIG_KEY: _caller_category_scope(),
    })


@app.post("/projects/<project_id>/prfaq-autofill")
@tracer.capture_method
def api_autofill_prfaq_questions(project_id: str):
    """202 + an assist job drafting the 5 Working-Backwards answers (`result`: ``{answers}``).

    Body: ``{title?, feature_idea?, answers?: [≤5 texts], filters?, response_language?}``;
    typed text is kept as the author's intent (shared/draft_intent.py, caps → 400).
    """
    _require_ai_writing(project_id, 'prfaq', _request_scope().workspace)
    return _started_feedback_assist(project_id, ASSIST_PRFAQ_AUTOFILL, draft_intent.validate_autofill_body)


@app.post("/projects/<project_id>/research/suggest-questions")
@tracer.capture_method
def api_suggest_research_questions(project_id: str):
    """202 + an assist job suggesting up to 3 research questions (`result`: ``{suggestions}``)."""
    return _started_feedback_assist(project_id, ASSIST_RESEARCH_QUESTIONS)


@app.post("/projects/<project_id>/documents/suggest-brief")
@tracer.capture_method
def api_suggest_document_brief(project_id: str):
    """202 + an assist job drafting a PRD/PR-FAQ brief (`result`: ``{title, feature_idea}``).

    Body: ``{doc_type?, title?, feature_idea?, filters?, response_language?}``; typed text is
    rewritten and expanded, never replaced (shared/draft_intent.py, caps → 400).
    """
    # The worker drafts a PRD unless asked for a PR/FAQ (projects.suggest_document_brief).
    _require_ai_writing(project_id, 'prfaq' if json_object_body(app).get('doc_type') == 'prfaq' else 'prd',
                        _request_scope().workspace)
    return _started_feedback_assist(project_id, ASSIST_DOCUMENT_BRIEF, draft_intent.validate_brief_body)


def _validated_source_id(project_id: str, sk_prefix: str, raw: Any, field: str, *,
                         workspace: WorkspaceScope | None) -> str | None:
    """
    Check that a client-supplied source document id names a document of the
    expected type in THIS project, and return it. Absent, null or blank means
    "not aimed, use the newest of this type" and is valid.

    This is a trust boundary, not a convenience check: the generator reads the
    named document's text straight into a Bedrock prompt, so an unvalidated id
    would pull another project's document into this project's generation.
    Ownership and type need no separate test — `pk` is the project and `sk` is
    `{TYPE}#{id}`, so an id from elsewhere, or a PR/FAQ id offered as a PRD,
    cannot resolve.

    Rejecting here as well as in the generator is deliberate: the generator's
    raise is what makes a build fail loudly instead of silently substituting the
    newest document, while this check is what keeps an unresolvable id from
    creating a job that bills a multi-minute Bedrock call in order to fail.
    """
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise ValidationError(f'{field} must be a document id string')
    document_id = raw.strip()
    if not document_id:
        return None
    if len(document_id) > MAX_KEY_SEGMENT_ID_LEN:
        raise ValidationError(f'{field} is not a valid document id')
    # In the request's own project (3h-S7's build): an id of another workspace's project of the same id resolves
    # nothing here, as an id of another project never did.
    item = get_projects_table().get_item(
        Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'{sk_prefix}{document_id}'},
    ).get('Item')
    if not item:
        raise NotFoundError(f'{field}: no such document in this project')
    return document_id


# One request must not become an unbounded number of keyed reads. `_validated_source_id`
# needs no such bound — it checks one id — but a list does, and without it a 200-entry
# array is 200 round trips paid for by a single unauthenticated-cost request.
# Ten is well above any real selection (the whole point of the picker is choosing a
# few reports) and far below a list worth paginating.
MAX_SELECTED_RESEARCH_IDS = 10


def _validated_research_ids(project_id: str, raw: Any, field: str, *,
                            workspace: WorkspaceScope | None) -> list[str]:
    """
    Check that every client-supplied research id names a research report in THIS
    project, and return them in the order they were sent. Absent or empty means
    "read no research" and is valid.

    Reached only when `use_research` is on. A list sent with the switch off is
    ignored without a read and never stored — see the call site for why that is
    the honest reading rather than a rejection.

    Each id goes through `_validated_source_id` under the `RESEARCH#` prefix, so
    ownership, type and the length bound are all decided exactly as they are for
    `source_prd_id` — an id from another project, or a PRD id offered as research,
    does not resolve. Same trust boundary, same reason: the named document's text
    goes straight into a Bedrock prompt.

    Scoped to `RESEARCH#` on purpose rather than folded into a general document
    selection. The prototype build already reads a PRD and a PR/FAQ, and the shared
    reference-document path keeps only the first three of a selection — so research,
    which sorts last, is exactly what a general picker would drop. A research-only
    field cannot be capped out because nothing of another type is in its candidate
    set.

    The arity bound is checked BEFORE the first read, so an over-long list costs
    one 400 rather than N reads and then a 400. Duplicates are collapsed: a
    repeated id would otherwise be read twice and injected into the prompt twice.
    """
    return _validated_source_ids(project_id, raw, field, 'RESEARCH#', MAX_SELECTED_RESEARCH_IDS, workspace=workspace)


def _validated_source_ids(project_id: str, raw: Any, field: str, prefix: str, cap: int, *,
                          workspace: WorkspaceScope | None) -> list[str]:
    """``raw`` as at most ``cap`` distinct ids of this project's ``prefix`` documents, in the order
    sent ([] when absent); the arity bound is checked before the first read."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValidationError(f'{field} must be a list of document ids')
    if len(raw) > cap:
        raise ValidationError(f'{field} names more than {cap} documents')
    document_ids: list[str] = []
    for entry in raw:
        document_id = _validated_source_id(project_id, prefix, entry, field, workspace=workspace)
        if document_id and document_id not in document_ids:
            document_ids.append(document_id)
    return document_ids


# MAX_SELECTED_PRODUCT_DOC_IDS is imported from product_context, not declared here.
# It reads much smaller than MAX_SELECTED_RESEARCH_IDS above and the reason is not
# budget — the full argument lives with the constant, beside the character budget
# that is derived from it.


def _validated_product_doc_ids(project_id: str, raw: Any, field: str, *,
                               workspace: WorkspaceScope | None) -> list[str]:
    """
    Check that every client-supplied product-doc id names an uploaded visual in
    THIS project, and return them in the order they were sent. Absent, null or
    empty means "no visuals selected" and is valid.

    There is no companion `use_visuals` switch, which is the one way this differs
    from `selected_research_ids`. A non-empty list IS the request: a flag beside a
    list admits a "flag on, empty list" state that means nothing, and a "flag off,
    ids present" state that has to be resolved by a documented convention nobody
    reading the request body can see. So this list is always validated when it is
    sent, and every id in it is a claim the caller made.

    Each id goes through `_validated_source_id` under the `PRODUCT_DOC#` prefix,
    so ownership, type and the per-entry length bound are decided exactly as they
    are for `source_prd_id` — an id from another project, or a PRD id offered as a
    visual, does not resolve. That keyed read IS the check: there is no separate
    ownership test to forget, because `pk` is the project and `sk` carries the
    type. Same trust boundary as the rest, and the same reason: the named doc's
    extracted description goes straight into a Bedrock prompt.

    The arity bound is checked BEFORE the first read, so a 500-entry list costs
    one 400 rather than 500 keyed reads and then a 400. Duplicates are collapsed
    after: the same mockup named twice would otherwise be read twice and its
    palette repeated in the prompt.
    """
    return _validated_source_ids(
        project_id, raw, field, PRODUCT_DOC_SK_PREFIX, MAX_SELECTED_PRODUCT_DOC_IDS, workspace=workspace,
    )


# ---- Prototype pins (docs/feedback-forms.md) -----------------------------------
#
# Testers' pins live in the aggregates table under the prototype document's pin
# form (shared/prototype_pins.py), and arrive through the PUBLIC feedback-form
# submit route. Reading and moderating them is a project matter, so it is here,
# behind the projects proxy's Cognito authorizer and the per-project gate — and
# EDIT is required even to read: a pin may quote what a tester typed, which is
# reviewer material, not something every project viewer should browse. The
# agent reaches these routes as its own principal (capped at editor).

_PIN_DOCUMENT_ID_RE = re.compile(r'^[A-Za-z0-9_\-]{1,128}\Z')


def _pin_prototype_row(project_id: str, document_id: str, *, whole: bool = False) -> dict:
    """EDIT on the project and the prototype's row in the request's scope (only its key and what names its pin form
    unless ``whole``) — else 4xx."""
    scope = _request_scope()
    _project_access_for(project_id, _request_caller(), project_access.LEVEL_EDIT, scope)
    if not _PIN_DOCUMENT_ID_RE.fullmatch(document_id):
        raise ValidationError('Invalid document id')
    table = get_projects_table()
    if not table:
        raise ConfigurationError('Projects table not configured')
    item = table.get_item(
        Key={'pk': project_pk(project_id, workspace=scope.workspace), 'sk': f'PROTOTYPE#{document_id}'},
        **({} if whole else {'ProjectionExpression': 'pk, document_id, #form',
                             'ExpressionAttributeNames': {'#form': prototype_pins.PIN_FORM_FIELD}}),
    ).get('Item')
    if not item:
        raise NotFoundError('Prototype not found')
    return item


def _pin_form_for(project_id: str, document_id: str) -> str:
    """EDIT on the project, the prototype exists, and its pin form id (the one its row names, else the deployment's
    of the document id the path names, the row's own key) — else 4xx."""
    return prototype_pins.form_id_of({'document_id': document_id, **_pin_prototype_row(project_id, document_id)})


def _pin_actor() -> tuple[str, str]:
    """(stable actor id, display name) for the calling user or agent. The name is the username, else "Team member",
    never the address (7.48.00: the rule a member's thread author follows since 7.43.00, so a pin reply holds no
    address an erasure would have to reach; replies written before keep theirs, docs/multi-workspace.md 3g-pin)."""
    caller = _request_caller()
    if caller.agent_id:
        return f'agent:{caller.agent_id}', 'Autonomous agent'
    return caller.subject, caller.username or TEAM_MEMBER_NAME


def _checked_pin_id(pin_id: str) -> str:
    if not prototype_pins.is_pin_id(pin_id):
        raise ValidationError('Invalid pin id')
    return pin_id


def _pin_status_change(form_id: str, pin_id: str, status: str, only_from: tuple[str, ...],
                       extra: dict | None = None) -> dict:
    actor, _ = _pin_actor()
    try:
        return prototype_pins.set_status(_required_aggregates_table(), form_id, _checked_pin_id(pin_id), status,
                                         actor=actor, only_from=only_from, extra=extra,
                                         workspace=_request_scope().workspace)
    except ClientError as e:
        if is_conditional_check_failure(e):
            raise ConflictError('The pin does not exist or cannot move to that state') from e
        raise


@app.get("/projects/<project_id>/prototypes/<document_id>/pins")
@tracer.capture_method
def list_prototype_pins(project_id: str, document_id: str):
    """The prototype's pins (``?status=open|addressed|resolved``), oldest first, a page of at most
    ``MAX_PINS_LISTED`` after ``?cursor=`` (the ``next_cursor`` of the page before); ``truncated`` and ``next_cursor``
    say when more follow (G233)."""
    form_id = _pin_form_for(project_id, document_id)
    query = app.current_event.query_string_parameters or {}
    status = query.get('status') or None
    if status is not None and status not in prototype_pins.STATUSES:
        raise ValidationError('status must be open, addressed or resolved')
    cursor = query.get('cursor') or None
    if cursor is not None and not prototype_pins.is_pin_id(cursor):
        raise ValidationError('cursor is not valid')
    pins, following = prototype_pins.list_pins_page(_required_aggregates_table(), form_id, status,
                                                    workspace=_request_scope().workspace, after=cursor)
    return {'form_id': form_id, 'document_id': document_id, 'count': len(pins), 'pins': pins,
            'truncated': following is not None, 'next_cursor': following}


@app.get("/projects/<project_id>/prototypes/<document_id>/feedback")
@tracer.capture_method
def list_prototype_feedback(project_id: str, document_id: str):
    """The series' pins grouped and deduplicated (``?status=``, ``?version=``), with ``partial``.

    EDIT (``_ROUTE_OVERRIDES`` and here), as reading pins is: an item may quote what a tester typed.
    """
    # The whole row: its type, title and version name its series (the HTML itself is in S3).
    row = _pin_prototype_row(project_id, document_id, whole=True)
    query = app.current_event.query_string_parameters or {}
    status = prototype_feedback.checked_status(query.get('status'))
    version = prototype_feedback.checked_version(query.get('version'))
    return prototype_feedback.read_feedback(get_projects_table(), _required_aggregates_table(), project_id, row,
                                            status=status, version=version, workspace=_request_scope().workspace)


@app.post("/projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/replies")
@tracer.capture_method
def reply_to_prototype_pin(project_id: str, document_id: str, pin_id: str):
    form_id = _pin_form_for(project_id, document_id)
    text = prototype_pins.validate_reply(json_object_body(app))
    actor, name = _pin_actor()
    reply = {'by': actor, 'name': name[:120], 'text': text, 'at': now_iso()}
    try:
        pin = prototype_pins.append_reply(_required_aggregates_table(), form_id, _checked_pin_id(pin_id), reply,
                                          workspace=_request_scope().workspace)
    except ClientError as e:
        if is_conditional_check_failure(e):
            raise ConflictError('The pin does not exist or its thread is full') from e
        raise
    return {'success': True, 'pin': pin}


@app.post("/projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/resolve")
@tracer.capture_method
def resolve_prototype_pin(project_id: str, document_id: str, pin_id: str):
    form_id = _pin_form_for(project_id, document_id)
    pin = _pin_status_change(form_id, pin_id, prototype_pins.STATUS_RESOLVED,
                             (prototype_pins.STATUS_OPEN, prototype_pins.STATUS_ADDRESSED))
    return {'success': True, 'pin': pin}


@app.post("/projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/reopen")
@tracer.capture_method
def reopen_prototype_pin(project_id: str, document_id: str, pin_id: str):
    form_id = _pin_form_for(project_id, document_id)
    pin = _pin_status_change(form_id, pin_id, prototype_pins.STATUS_OPEN,
                             (prototype_pins.STATUS_ADDRESSED, prototype_pins.STATUS_RESOLVED),
                             extra={'addressed_by': None})
    return {'success': True, 'pin': pin}


def _batch_status_change(project_id: str, document_id: str, status: str, only_from: tuple[str, ...],
                         extra: dict | None = None) -> dict:
    """Move each listed pin that is in ``only_from``; the rest are reported, not failed."""
    form_id = _pin_form_for(project_id, document_id)
    pin_ids = prototype_pins.batch_pin_ids(json_object_body(app))
    changed, skipped = [], []
    for pin_id in pin_ids:
        try:
            _pin_status_change(form_id, pin_id, status, only_from, extra)
            changed.append(pin_id)
        except ConflictError:
            skipped.append(pin_id)
    return {'success': True, 'changed': changed, 'skipped': skipped}


@app.post("/projects/<project_id>/prototypes/<document_id>/pins/addressed")
@tracer.capture_method
def mark_prototype_pins_addressed(project_id: str, document_id: str):
    """A revision was built for these OPEN pins: ``{pin_ids, revision_document_id}``.

    Addressed is not resolved — a later persona / reviewer pass resolves them
    (``POST …/pins/resolve``), or a human does.
    """
    body = json_object_body(app)
    revision = body.get('revision_document_id')
    if not isinstance(revision, str) or not _PIN_DOCUMENT_ID_RE.fullmatch(revision):
        raise ValidationError('revision_document_id is required')
    return _batch_status_change(project_id, document_id, prototype_pins.STATUS_ADDRESSED,
                                (prototype_pins.STATUS_OPEN,), extra={'addressed_by': revision})


@app.post("/projects/<project_id>/prototypes/<document_id>/pins/resolve")
@tracer.capture_method
def resolve_addressed_prototype_pins(project_id: str, document_id: str):
    """Resolve ADDRESSED pins after the revision that addressed them passed review."""
    return _batch_status_change(project_id, document_id, prototype_pins.STATUS_RESOLVED,
                                (prototype_pins.STATUS_ADDRESSED,))


# ---- Prototype drafts (docs/prototype-builder.md, part 2) ----------------------
#
# A draft is a finished `draft_prototype` job plus its own object; Apply makes it
# the next version, Discard records its delete, then deletes its object and its job row
# (shared/prototype_draft_discard.py): its own DELETE below (a draft job of
# this series only, what the MCP tool calls), or the job DELETE the page uses
# (`DELETE /projects/{id}/jobs/{job_id}`). The gate requires EDIT for all four draft
# routes: the two POSTs and the DELETE by default, the GET by its `_ROUTE_OVERRIDES`
# entry (the summary is model text about an unapplied change, for editors). Every
# check is in shared/prototype_drafts.py; the job row, never the request, names the
# draft's object. The outline after them is a GET at VIEW.

def _draft_job(project_id: str, document_id: str, draft_id: str) -> tuple[dict, dict, dict]:
    """``(job row, its draft detail, the draft's base)``, the base a version of ``document_id``'s series; or a 404.
    Read in the request's scope (3h-S7's drafts): its prototype, its job row and its series."""
    workspace = _request_scope().workspace
    document = projects.prototype_document(project_id, document_id, workspace=workspace)
    job = _project_job_row(project_id, draft_id, workspace=workspace)
    draft = prototype_drafts.usable_draft(job, now_epoch=int(time.time()))
    if job is None or draft is None:
        raise NotFoundError(prototype_drafts.DRAFT_NOT_FOUND)
    base = prototype_drafts.drafted_base(get_projects_table(), project_id, document, draft, workspace=workspace)
    return job, dict(draft), base


@app.post("/projects/<project_id>/prototypes/<document_id>/drafts")
@tracer.capture_method
def api_start_prototype_draft(project_id: str, document_id: str):
    """``{instruction | pin_ids, response_language?}``: a draft of the series' newest version, as a job.

    Exactly one of ``instruction`` (an editor's words) and ``pin_ids`` (1 to 50 pins of this series:
    Incorporate, Part 3; flagged pins withheld, the instruction the server's). The base is the head of
    ``document_id``'s series when the request arrives, whichever version it names. Its HTML must be
    readable (Back to vN's rule): an early JSON spec is a 400, a lost object a 404, both before any job.
    The job's result is ``{draft_id}``.
    """
    body = json_object_body(app)
    request = prototype_drafts.validated_request(body)
    workspace = _request_scope().workspace  # 3h-S7's drafts part 2: the series, its pins and its HTML in the scope
    document = projects.prototype_document(project_id, document_id, workspace=workspace)
    config = prototype_drafts.draft_config(projects.prototype_store(workspace=workspace), project_id, document, request,
                                           body.get('response_language'))
    # The starter's category scope, as every generator job records it: the company memories
    # the draft's grounding reads are those the editor may see.
    config[category_access.SCOPE_CONFIG_KEY] = _caller_category_scope()
    return _started_generator_job(project_id, prototype_drafts.DRAFT_JOB_TYPE, config, 'Prototype draft started.')


@app.get("/projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>")
@tracer.capture_method
def api_get_prototype_draft(project_id: str, document_id: str, draft_id: str):
    """``{draft_id, base_document_id, base_version, instruction, summary, preview_url, completed_at}``."""
    job, draft, _ = _draft_job(project_id, document_id, draft_id)
    preview_url = prototype_draft_signed_url(project_id, str(job['job_id']), workspace=_request_scope().workspace)
    return prototype_drafts.draft_view(job, draft, preview_url)


@app.post("/projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>/apply")
@tracer.capture_method
def api_apply_prototype_draft(project_id: str, document_id: str, draft_id: str):
    """The draft as the next version: 201 ``{success, document}`` when this call wrote it, 200 on a replay.

    409 when the series moved past the draft's base (ask again on the newest version). A feedback
    draft's answer adds ``incorporation: {marked, replied, not_written}``: after the version, on every
    call (a replay finishes the set), its Done pins marked addressed and its Not done reasons posted.
    """
    workspace = _request_scope().workspace  # 3h-S7's drafts: the version, its pin form and the pins in the scope
    _require_autonomous_edit_allowed(project_id, document_id, workspace)
    job, draft, base = _draft_job(project_id, document_id, draft_id)
    store = projects.prototype_store(workspace=workspace)
    actor = actor_from_event(app.current_event.raw_event)
    item, created = prototype_drafts.apply_draft(store, project_id, job, draft, base, now=now_iso(), actor=actor)
    answer: dict[str, Any] = {'success': True,
                              'document': projects.signed_prototype_document(item, project_id, workspace=store.workspace)}
    incorporation = prototype_drafts.incorporation_of(store, job, draft, item, actor=actor, now=now_iso())
    if incorporation is not None:
        answer['incorporation'] = incorporation
    if not created:
        return answer
    return Response(status_code=201, content_type=content_types.APPLICATION_JSON,
                    body=json.dumps(answer, default=decimal_default))


@app.delete("/projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>")
@tracer.capture_method
def api_discard_prototype_draft(project_id: str, document_id: str, draft_id: str):
    """Discard: the draft's delete recorded, its object's every version and its job row deleted, as the job
    DELETE does (shared/prototype_draft_discard.py); ``{success: true}``.

    Only a draft job of this prototype's series, in any state (a draft still being made can
    be discarded too): any other job is a 404, so this route deletes nothing but drafts. The
    SPA's job DELETE stays; this is the one the MCP tool calls.
    """
    workspace = _request_scope().workspace  # 3h-S7's drafts: the prototype, the job row and the series in the scope
    document = projects.prototype_document(project_id, document_id, workspace=workspace)
    job = _project_job_row(project_id, draft_id, workspace=workspace)
    base_id = prototype_drafts.drafted_base_id(job)
    if job is None or base_id is None:
        raise NotFoundError(prototype_drafts.DRAFT_NOT_FOUND)
    prototype_drafts.drafted_base(get_projects_table(), project_id, document, {'base_document_id': base_id},
                                  workspace=workspace)
    _discard_draft_objects(project_id, draft_id, workspace)
    return _delete_job_row(project_id, draft_id, workspace=workspace)


@app.get("/projects/<project_id>/prototypes/<document_id>/outline")
@tracer.capture_method
def api_prototype_outline(project_id: str, document_id: str):
    """``{document_id, version, title, screens: [{route, headings, text}], truncated}`` of that version.

    VIEW (the default for a GET): only what anyone who can open the prototype sees, never pins
    (shared/prototype_outline.py). An early JSON spec is a 400, a version whose object is gone a 404. Read in the
    request's scope (its row and its object).
    """
    document, outline = _prototype_version_outline(project_id, document_id, _request_scope().workspace)
    version = document.get('version')
    return {'document_id': document_id, 'version': int(version) if version is not None else None, **outline}


def _prototype_version_outline(project_id: str, document_id: str,
                               workspace: WorkspaceScope | None) -> tuple[dict, dict]:
    """A prototype version's row and the outline of its HTML, both read in ``workspace``."""
    document = projects.prototype_document(project_id, document_id, workspace=workspace)
    store = projects.prototype_store(workspace=workspace)
    outline = prototype_outline.outline_of(
        version_html(store.s3, store.bucket, project_id, document, workspace=store.workspace))
    return document, outline


# ---- The walkthrough (docs/prototype-builder.md, Part 1) ---------------------------
#
# The steps live only in the version's HTML (shared/prototype_walkthrough.py): the GET reads
# them (VIEW), the PUT saves them as a new version (EDIT), the draft is an assist job that
# writes nothing (EDIT: it spends a model call).

ASSIST_WALKTHROUGH_DRAFT = 'assist_walkthrough_draft'


@app.get("/projects/<project_id>/prototypes/<document_id>/walkthrough")
@tracer.capture_method
def api_get_prototype_walkthrough(project_id: str, document_id: str):
    """``{steps}`` of that version in the request's scope: its block, re-validated (``[]`` for none, or one that
    fails)."""
    workspace = _request_scope().workspace
    document = projects.prototype_document(project_id, document_id, workspace=workspace)
    store = projects.prototype_store(workspace=workspace)
    html = version_html(store.s3, store.bucket, project_id, document, workspace=store.workspace)
    return {'steps': prototype_walkthrough.extract_steps(html)}


@app.put("/projects/<project_id>/prototypes/<document_id>/walkthrough")
@tracer.capture_method
def api_put_prototype_walkthrough(project_id: str, document_id: str):
    """``{steps, edit_id?}`` → 201 ``{success, document}``: a new version with these steps (``[]``: none).

    ``edit_kind: edit``; 409 when the series moved past ``document_id``'s version; the same ``edit_id``
    answers the version it made (200). A step that fails validation is a 400 naming it and the field. The new
    version, its object and its pin form are the request's scope's.
    """
    body = json_object_body(app)
    steps = prototype_walkthrough.validate_steps(body.get('steps'))
    workspace = _request_scope().workspace
    document = projects.prototype_document(project_id, document_id, workspace=workspace)
    item, created = save_walkthrough(projects.prototype_store(workspace=workspace), project_id, document, steps,
                                     body.get('edit_id'), now=now_iso(),
                                     actor=actor_from_event(app.current_event.raw_event))
    answer = {'success': True, 'document': projects.signed_prototype_document(item, project_id, workspace=workspace)}
    if not created:
        return answer
    return Response(status_code=201, content_type=content_types.APPLICATION_JSON,
                    body=json.dumps(answer, default=decimal_default))


@app.post("/projects/<project_id>/prototypes/<document_id>/walkthrough/draft")
@tracer.capture_method
def api_draft_prototype_walkthrough(project_id: str, document_id: str):
    """``{response_language?}``: 202 + an assist job whose ``result`` is ``{steps}``; nothing is written (the
    editor saves, or not). The steps are written in ``response_language``, else in the prototype's language."""
    body = json_object_body(app)
    workspace = _request_scope().workspace  # 3h-S7: the version and its HTML in the request's scope, as its job's
    document = projects.prototype_document(project_id, document_id, workspace=workspace)
    store = projects.prototype_store(workspace=workspace)
    # Refused now (400 early spec, 404 lost object) rather than minutes later in the job.
    version_html(store.s3, store.bucket, project_id, document, workspace=store.workspace)
    return _started_assist(project_id, ASSIST_WALKTHROUGH_DRAFT,
                           {'project_id': project_id, 'document_id': document_id,
                            'response_language': body.get('response_language')})


def _walkthrough_sources(project_id: str, document: dict, *, workspace: WorkspaceScope | None) -> list[tuple[str, str]]:
    """The PRD and PR/FAQ the prototype was built from (``source_prd_id`` / ``source_prfaq_id``), as text, read in
    ``workspace``'s project."""
    table = get_projects_table()
    sources: list[tuple[str, str]] = []
    for label, prefix, key in (('PRD', 'PRD#', 'source_prd_id'), ('PR/FAQ', 'PRFAQ#', 'source_prfaq_id')):
        source_id = document.get(key)
        if not isinstance(source_id, str) or not source_id:
            continue
        source_key = {'pk': project_pk(project_id, workspace=workspace), 'sk': f'{prefix}{source_id}'}
        row = table.get_item(Key=source_key).get('Item') or {}
        content = row.get('content')
        if isinstance(content, str) and content:
            sources.append((label, content))
    return sources


def _walkthrough_draft_work(config: dict, workspace: WorkspaceScope | None) -> dict:
    """The walkthrough's draft in its job's workspace (3h-S7): the version, its HTML and its sources there."""
    project_id = config['project_id']
    document, outline = _prototype_version_outline(project_id, config['document_id'], workspace)
    return prototype_walkthrough_draft.draft_steps(outline=outline,
                                                   sources=_walkthrough_sources(project_id, document,
                                                                                workspace=workspace),
                                                   language=config.get('response_language'))


@app.post("/projects/<project_id>/build-prototype")
@tracer.capture_method
def api_build_prototype(project_id: str):
    """
    Kick off a build-prototype job. The document-generator lambda reads the PRD
    and/or PR-FAQ this request names — or the newest of each type when it names
    none — and asks Bedrock to produce a self-contained HTML React prototype,
    saved as a ProjectDocument of type 'prototype'. The frontend polls job
    status, then displays the HTML in an iframe via srcdoc (sandboxed, no
    parent-page access).
    """
    body = json_object_body(app)
    raw_title = body.get('title')
    # No title: the generator names the build after the PRD (else PR/FAQ) it reads,
    # "<title> prototype" — it resolves "the newest of each type" itself, so only it
    # knows which document that is. A given title is validated here as before.
    title = None if raw_title is None or raw_title == '' else split_versioned_title(raw_title)[0]

    # Read once: it is both a stored field and the switch deciding whether the id
    # list is looked at at all — see `selected_research_ids` below.
    use_research = bool(body.get('use_research'))
    # The request's scope (3h-S7's build): every id below is checked in its own project, and the job runs there.
    workspace = _request_scope().workspace
    doc_config = {
        'doc_type': 'build_prototype',
        'title': title,
        # Who asked (D4): the built version records it as `created_by` (and a revision as `edited_by`), since the job
        # row that also names them expires (shared/actor_stamp.py).
        REQUESTED_BY_CONFIG: _delete_actor(),
        'response_language': body.get('response_language'),
        # Optional brand targeting (e.g. "UNNI" / a domain). Blank → neutral defaults.
        'brand': body.get('brand'),
        # Optional feedback-driven regeneration: revise an existing prototype
        # centered on this feedback while still honoring the PRD/PR-FAQ.
        'feedback': body.get('feedback'),
        # The prototype being revised is a client-supplied id like the two below,
        # and it is checked the same way — whenever it is supplied, whether or not
        # `feedback` came with it. Unchecked, an id naming no prototype produced a
        # document labelled a revision (it carries `revised_from_id`) that the
        # model built without ever seeing the prototype it supposedly revises,
        # after a billed multi-minute Bedrock call.
        'base_prototype_id': _validated_source_id(
            project_id, 'PROTOTYPE#', body.get('base_prototype_id'), 'base_prototype_id', workspace=workspace,
        ),
        # Optional aiming: build from THESE documents instead of the newest of
        # each type. Validated before the job exists, so a bad id costs a 4xx
        # rather than a billable build that fails minutes later.
        'source_prd_id': _validated_source_id(
            project_id, 'PRD#', body.get('source_prd_id'), 'source_prd_id', workspace=workspace,
        ),
        'source_prfaq_id': _validated_source_id(
            project_id, 'PRFAQ#', body.get('source_prfaq_id'), 'source_prfaq_id', workspace=workspace,
        ),
        # Optional extra grounding, chosen per build rather than remembered per
        # project (the same answer #320 took for the source ids). All three absent
        # means the prompt this endpoint has always produced: the generator adds a
        # section only for what is asked for, so False/[] changes nothing.
        'use_product_context': bool(body.get('use_product_context')),
        'use_research': use_research,
        # The company design system (Knowledge → Design system). ON unless the body
        # says false: before the build dialog offered the choice the generator always
        # read it, so a caller that does not know the field (agents, the assistant,
        # MCP) keeps that behaviour. Anything other than a boolean is a 400.
        'use_design_system': validate_bool(body.get('use_design_system'), True, 'use_design_system'),
        # Ids sent with the switch OFF are ignored, not rejected — a deliberate
        # choice, and the opposite of `base_prototype_id`, which is checked whether
        # or not `feedback` came with it. The difference is what the field can
        # still reach: an unchecked `base_prototype_id` reaches `doc_config` and
        # produces a document labelled a revision, whereas `use_research` is the
        # only thing the generator reads before it opens this list, so a list sent
        # beside a false flag names nothing any build will look at. There is no
        # claim to check, and a 4xx over a field the build ignores would fail a
        # request for a reason the user cannot see. Ignoring it also drops the N
        # keyed reads that validating it unconditionally spent on a result nothing
        # used.
        #
        # DROPPED rather than passed through, which is the half that has to be
        # deliberate: every id in the stored config resolved under this project's
        # `RESEARCH#` prefix, so a replay of the job cannot reach an unvalidated
        # id if the switch is ever read differently.
        'selected_research_ids': _validated_research_ids(
            project_id, body.get('selected_research_ids'), 'selected_research_ids', workspace=workspace,
        ) if use_research else [],
        # Visual grounding: uploaded mockups/screenshots whose extracted design
        # description the generator injects. No `use_visuals` switch beside it, on
        # purpose — unlike the research pair above, a non-empty list is itself the
        # request, so there is no state where a flag and a list can disagree. The
        # consequence is that these ids are validated whenever they are sent
        # (there is no "off" for the check to skip), which is the `base_prototype_id`
        # rule rather than the `selected_research_ids` one.
        'selected_product_doc_ids': _validated_product_doc_ids(
            project_id, body.get('selected_product_doc_ids'), 'selected_product_doc_ids', workspace=workspace,
        ),
    }
    # The no-source build used to fail only inside the job, after this 202: it is
    # refused here now (409), before any job row (tenet 2, shared/methodology.py).
    assessment = methodology.for_prototype_request(_methodology_items(project_id, workspace=workspace))
    if methodology.is_blocked(assessment):
        _require_project_exists(project_id, workspace)
        raise ConflictError('No PRD or PR/FAQ found for this project. Generate at least one first.')
    doc_config['methodology'] = assessment
    return {**_started_generator_job(project_id, 'build_prototype', doc_config, 'Prototype build started.'),
            'methodology': assessment}


@app.post("/projects/<project_id>/product-report")
@tracer.capture_method
def api_generate_product_report(project_id: str):
    """
    Start an async product-report generation job. The actual Bedrock call (which
    can take 30+ seconds for Korean output) runs in the document-generator job
    lambda; this endpoint returns immediately with a job_id so API Gateway's
    29-second timeout can't trip the request.
    """
    body = json_object_body(app)
    doc_config = {
        'doc_type': 'product_report',
        'title': body.get('title') or 'Product description report',
        'response_language': body.get('response_language'),
    }
    return _started_generator_job(
        project_id, 'generate_product_report', doc_config, 'Product report generation started.',
    )


def _started_generator_job(project_id: str, job_type: str, doc_config: dict, message: str, *,
                           precheck: Callable[[], None] | None = None) -> dict:
    """Record a pending job and hand it to the document-generator Lambda; the route's 202-style answer.
    ``precheck`` (the product extract's, shared/product_proposal_routes.py) runs after the project's existence check
    and before the job row (``_started_job``)."""
    job_id = _started_job(project_id, job_type, 'doc_config', doc_config, status='pending', precheck=precheck)
    invoke_lambda_async(DOCUMENT_GENERATOR_FUNCTION, _job_event({
        'project_id': project_id,
        'job_id': job_id,
        'doc_config': doc_config,
    }))
    return {'success': True, 'job_id': job_id, 'status': 'pending', 'message': message}


# ============================================
# Assist jobs (shared/assist_jobs.py)
# ============================================
#
# Five routes used to wait for a model on the request path. Each now answers its
# cheap refusals (400/403/404) synchronously, stores the work's input as the job
# `config` and answers 202 (`_started_assist`); the projects assist worker — this
# same code, deployed as a 15-minute twin — reaches `lambda_handler`, which hands
# the event to `assist_jobs.run(event, ASSIST_WORK)`. A work's result is exactly
# the body its route used to return; the client polls GET /projects/{id}/jobs/{job_id}.
#
# Kept here rather than in a sibling module: the API bundle ships only the
# handler, projects.py and product_context.py (test_api_bundle_imports.py).
#
# The request body is stored as JSON TEXT (`body_json`), so it reaches the work
# exactly as the route parsed it: no float → Decimal → int round trip through
# DynamoDB. A work never reads `app.current_event`.

ASSIST_PRFAQ_AUTOFILL = 'assist_prfaq_autofill'
ASSIST_DOCUMENT_BRIEF = 'assist_document_brief'
ASSIST_RESEARCH_QUESTIONS = 'assist_research_questions'
ASSIST_PERSONA_AVATAR = 'assist_persona_avatar'


def _assist_body(config: dict) -> dict:
    body = json.loads(config.get('body_json') or '{}')
    return body if isinstance(body, dict) else {}


def _starter_scope(config: dict) -> dict | None:
    """The category scope its starter's request stored in an assist's config."""
    return config.get(category_access.SCOPE_CONFIG_KEY)


# The three feedback assists' works: each reads under its starter's scope, in its job's own workspace (3h-S8: the
# project, its feedback, labels and product context are that workspace's; None the deployment's). Each names its
# ``projects`` function at call time, so a test that patches ``projects.<name>`` still takes effect.

def _autofill_work(config: dict, workspace: WorkspaceScope | None) -> dict:
    return projects.autofill_prfaq_questions(config['project_id'], _assist_body(config),
                                             category_scope=_starter_scope(config), workspace=workspace)


def _brief_work(config: dict, workspace: WorkspaceScope | None) -> dict:
    return projects.suggest_document_brief(config['project_id'], _assist_body(config),
                                           category_scope=_starter_scope(config), workspace=workspace)


def _research_questions_work(config: dict, workspace: WorkspaceScope | None) -> dict:
    return projects.suggest_research_questions(config['project_id'], _assist_body(config),
                                               category_scope=_starter_scope(config), workspace=workspace)


def _avatar_assist_work(config: dict, workspace: WorkspaceScope | None) -> dict:
    """A persona's avatar regenerate, in its job's own workspace (3h-S6; None the deployment's)."""
    return projects.regenerate_persona_avatar(config['project_id'], config['persona_id'], workspace=workspace)


# ---- Persona review of a PR/FAQ / PRD (shared/document_review.py, docs/document-review.md) ----
#
# Reviews, never writes: allowed in every way of working with AI (no _require_ai_writing).
# EDIT on the project (the gate's default for a POST): it spends up to six model calls.
# The project's own personas review; a project without any is reviewed by the company personas of its
# own scope (document_review.reviewers; the request's scope, the deployment's while RESOLVE is off).

ASSIST_PERSONA_REVIEW = 'assist_persona_review'


@app.post("/projects/<project_id>/documents/<document_id>/persona-review")
@tracer.capture_method
def start_persona_review(project_id: str, document_id: str):
    """202 + an assist job: ``{persona_ids?: [≤6]}``; ``result`` = ``{personas, filed, persona_source, …}``; 400
    ``no_personas`` when neither the project nor its company library has a persona."""
    persona_ids = document_review.validate_persona_ids(json_object_body(app))
    table = get_projects_table()
    if not table:
        raise ConfigurationError('Projects table not configured')
    workspace = _request_scope().workspace
    document_series.series_of(project_id, document_series.find_document(table, project_id, document_id,
                                                                        workspace=workspace))
    document_review.require_reviewers(document_review.reviewers(table, project_id, persona_ids, workspace=workspace))
    return _started_assist(project_id, ASSIST_PERSONA_REVIEW, {
        'project_id': project_id, 'document_id': document_id, 'body_json': json.dumps({'persona_ids': persona_ids}),
    })


def _assist_document(config: dict, *, workspace: WorkspaceScope | None) -> tuple[Any, str, dict, dict]:
    """A document assist job's projects table, project id, document and its series, from the job config, read in the
    job's ``workspace`` (3h-S8, part 3)."""
    table = get_projects_table()
    project_id = config['project_id']
    document = document_series.find_document(table, project_id, config['document_id'], workspace=workspace)
    return table, project_id, document, document_series.series_of(project_id, document)


def _persona_review_work(config: dict, workspace: WorkspaceScope | None) -> dict:
    """The persona review in its job's workspace: the project's own personas there (else that workspace's company
    library) review the document, and their comments are filed in its series' partition there."""
    table, project_id, document, series = _assist_document(config, workspace=workspace)
    chosen = document_review.reviewers(table, project_id, _assist_body(config).get('persona_ids'), workspace=workspace)
    return document_review.run_review(
        table, project_id=project_id, series_id=series['series_id'], document=document,
        document_type=series['document_type'], personas=chosen.personas, source=chosen.source, workspace=workspace)


# ---- Revise a PR/FAQ / PRD from its comments (shared/document_revision.py, docs/document-review.md) ----
#
# EDIT on the project (a POST's default), like the persona review. The outcome follows the caller's way
# of working (recommendations / proposal / applied), decided here from the request's claims and stored
# in the job config: the worker never sees the request.

ASSIST_REVISE_FROM_COMMENTS = document_revision.ASSIST_JOB_TYPE


def _revise_outcome(project_id: str, doc_type: str) -> str:
    """What the pass may do for this caller: the one AI-writing gate decides whether the AI may write
    (a refusal recommends only); then the caller's mode, as the gate read it, decides. A mode that
    could not be read fails the start, as it fails every other AI-writing route."""
    try:
        caller_mode = _require_ai_writing(project_id, doc_type, _request_scope().workspace)
    except ai_writing.ModeUnreadableError:
        raise
    except AuthorizationError:
        return document_revision.OUTCOME_RECOMMENDATIONS
    return document_revision.writing_outcome(caller_mode)


@app.post("/projects/<project_id>/documents/<document_id>/revise-from-comments")
@tracer.capture_method
def start_revise_from_comments(project_id: str, document_id: str):
    """202 + an assist job: ``{thread_ids?: [≤50]}``; ``result`` = ``{outcome, recommendations, changes, …}``."""
    wanted = document_revision.validate_body(json_object_body(app))
    table = get_projects_table()
    if not table:
        raise ConfigurationError('Projects table not configured')
    workspace = _request_scope().workspace
    document = document_series.find_document(table, project_id, document_id, workspace=workspace)
    series = document_series.series_of(project_id, document)
    threads = document_revision.select_threads(
        document_comments.list_threads(table, project_id, series['series_id'], workspace=workspace), document, wanted)
    document_revision.require_revisable(document, threads)
    return _started_assist(project_id, ASSIST_REVISE_FROM_COMMENTS, {
        'project_id': project_id, 'document_id': document_id,
        document_revision.SERIES_CONFIG_KEY: series['series_id'],
        'body_json': json.dumps({'thread_ids': [t['comment_id'] for t in threads]}),
        'outcome': _revise_outcome(project_id, series['document_type']),
        'revise_id': document_revision.new_revise_id(),
        'actor': actor_from_event(app.current_event.raw_event),
        category_access.SCOPE_CONFIG_KEY: _caller_category_scope(),
    })


def _revise_work(config: dict, workspace: WorkspaceScope | None) -> dict:
    """The pass in its job's workspace: the document, its threads and its evidence there, and an applied version and
    the threads' addressed marks written there."""
    table, project_id, document, series = _assist_document(config, workspace=workspace)
    evidence = document_revision.read_evidence(
        projects.feedback_table, document, config.get(category_access.SCOPE_CONFIG_KEY), workspace=workspace)
    return document_revision.run_revision(
        table, project_id=project_id, series_id=series['series_id'], document=document,
        document_type=series['document_type'], wanted=_assist_body(config).get('thread_ids'),
        outcome=str(config.get('outcome')), revise_id=str(config['revise_id']),
        actor=dict(config.get('actor') or {}), evidence=evidence, workspace=workspace,
        requester_mode=config.get(artifact_ai_mode.FIELD))


ASSIST_WORK = {
    # The three feedback assists run in their job's workspace too (3h-S8): every store they read takes it.
    ASSIST_PRFAQ_AUTOFILL: assist_jobs.Work(
        _autofill_work, 'Could not draft the answers. Please try again.', per_workspace=True, in_scope=True),
    ASSIST_DOCUMENT_BRIEF: assist_jobs.Work(
        _brief_work, 'Could not suggest a brief. Please try again.', per_workspace=True, in_scope=True),
    ASSIST_RESEARCH_QUESTIONS: assist_jobs.Work(
        _research_questions_work, 'Could not suggest research questions. Please try again.',
        per_workspace=True, in_scope=True),
    # The message the route already answered when the model call failed; in its job's workspace (3h-S6).
    ASSIST_PERSONA_AVATAR: assist_jobs.Work(_avatar_assist_work, 'Avatar generation failed',
                                            per_workspace=True, in_scope=True),
    # A document's two assists run in their job's workspace too (3h-S8, part 3).
    ASSIST_PERSONA_REVIEW: assist_jobs.Work(_persona_review_work, 'The persona review failed. Please try again.',
                                            per_workspace=True, in_scope=True),
    ASSIST_REVISE_FROM_COMMENTS: assist_jobs.Work(
        _revise_work, 'Revising from comments failed. Please try again.', per_workspace=True, in_scope=True),
    # A prototype's walkthrough draft in its job's workspace (3h-S7).
    ASSIST_WALKTHROUGH_DRAFT: assist_jobs.Work(
        _walkthrough_draft_work, 'Could not draft the walkthrough. Please try again.', per_workspace=True,
        in_scope=True),
    # The Validate step's criteria, plan, synthetic run and report (shared/project_validation_routes.py, 7.68.00).
    **project_validation_routes.ASSIST_WORK,
    # A voice session's transcript as a persona_interview document (shared/voice_session_routes.py, 7.69.00), or a
    # product interview's as a source, in its job's workspace (3h-S3c, the voice).
    voice_session_routes.ASSIST_VOICE_FINALIZE: assist_jobs.Work(
        voice_session_routes.finalize_work, voice_session_routes.FINALIZE_FAILED, per_workspace=True, in_scope=True),
}

# Document comments and review links (shared/document_review_routes.py, docs/document-review.md). Included
# after every route above; the project-access middleware applies to its routes as to the handler's own.
app.include_router(document_review_routes.app)

# The company persona library (shared/company_personas_routes.py) and copying personas into / out of
# a project (shared/persona_copy_routes.py), docs/project-workspace.md → Company personas. The library
# runs these same persona functions on its reserved container, in the request's scope (3h-S3c part 4: a workspace's
# own library, its avatar regenerate included, 3h-S6).
company_personas_routes.configure(company_personas_routes.PersonaOps(
    start_generation=_start_persona_generation, start_import=_start_persona_import,
    start_avatar=_start_avatar_assist, job_list=_job_list, job_status=_job_status,
    update_persona=lambda project_id, persona_id, body: update_persona(project_id, persona_id, body,
                                                                       workspace=_request_scope().workspace),
    delete_persona=_delete_persona_as_caller,
    add_note=lambda project_id, persona_id, body: add_persona_note(project_id, persona_id, body,
                                                                   workspace=_request_scope().workspace),
    require_persona=lambda project_id, persona_id: require_persona(project_id, persona_id,
                                                                   workspace=_request_scope().workspace),
    sign_avatars=lambda personas: projects.with_signed_avatars(personas, workspace=_request_scope().workspace),
))
app.include_router(company_personas_routes.app)
app.include_router(persona_copy_routes.app)
# The personas' evidence pack, freshness and refresh (shared/persona_grounding_routes.py, 7.64.00 focus groups).
app.include_router(persona_grounding_routes.app)
# A document's lineage: its cited sentences traced to the lake (shared/document_lineage_routes.py, 8.00.00).
app.include_router(document_lineage_routes.app)
# The Validate step: criteria, plan, synthetic run, the testers' card and the report (7.68.00).
app.include_router(project_validation_routes.app)
# Talk to the personas by voice (shared/voice_session_routes.py, 7.69.00; on by default in the voice Regions).
app.include_router(voice_session_routes.app)
# The Documents Library (shared/library_routes.py, docs/documents-library.md): its own scope's roles, not a project's.
app.include_router(library_routes.app)
# The Product tab's sources, its extract and the proposals it makes (shared/product_source_routes.py and
# shared/product_proposal_routes.py, 7.104.00); an extract is a document-generator job, started like the report's.
product_proposal_routes.configure(_started_generator_job)
app.include_router(product_source_routes.app)
app.include_router(product_proposal_routes.app)


# ============================================
# Lambda Handler
# ============================================

def _bounded_chat_context_response(event: dict, result: dict) -> dict:
    path = event.get('path')
    if not isinstance(path, str):
        path = event.get('rawPath')
    status_code = result.get('statusCode')
    if (
        not isinstance(path, str)
        or not path.endswith(_CHAT_CONTEXT_PATH_SUFFIX)
        or not isinstance(status_code, int)
        or status_code < 200
        or status_code >= 300
    ):
        return result

    response_bytes = len(
        json.dumps(result, separators=(',', ':'), default=str).encode('utf-8')
    )
    if response_bytes <= MAX_CHAT_CONTEXT_LAMBDA_RESPONSE_BYTES:
        return result

    raw_headers = result.get('headers')
    headers = dict(raw_headers) if isinstance(raw_headers, dict) else {}
    headers['Content-Type'] = 'application/json'
    return {
        'statusCode': 413,
        'headers': headers,
        'isBase64Encoded': False,
        'body': json.dumps({
            'message': (
                'Selected project context is too large. '
                'Select fewer or smaller documents.'
            ),
        }),
    }


def _load_url_signing() -> None:
    """Import the CloudFront URL signer (and `cryptography` under it) that list and detail responses use."""
    importlib.import_module('shared.cloudfront_signing')


# Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
warm_at_init(get_dynamodb_resource, _load_url_signing)


@api_handler
def lambda_handler(event: dict, context: Any) -> dict:
    """Main Lambda handler for projects API (and, in the assist twin, its assist worker)."""
    if assist_jobs.is_assist_event(event):
        return assist_jobs.run(event, ASSIST_WORK)
    if library_worker.is_extract_event(event):
        return library_worker.run(event)
    if product_source_worker.is_extract_event(event):
        return product_source_worker.run(event)
    if project_object_retry.is_retry_event(event):
        # (8.00.00, G100) a deleted project's objects S3 refused to delete, swept again on the twin.
        return project_object_retry.run(
            event, lambda project_id, persona_ids, workspace: projects.sweep_project_objects(
                project_id, persona_ids, workspace=workspace), get_projects_table())
    try:
        # Never log the raw event or the resolved result here (issue #245).
        # The event carries the caller's Authorization header (Cognito bearer
        # token) and request body; the result carries user-generated content
        # (project text, verbatims, persona data).  Powertools'
        # @logger.inject_lambda_context already attaches request-id, function
        # name and cold-start, so only the status code is added below.
        # Status code alone is not sensitive, so this stays at INFO to keep the
        # per-invocation completion signal that LOG_LEVEL=INFO would drop at
        # DEBUG — it is the absence of the body, not the log level, that
        # protects the data.
        result = app.resolve(event, context)
        result = _bounded_chat_context_response(event, result)
        logger.info("Returning response", extra={"status_code": result.get("statusCode")})

    except Exception as e:
        logger.exception(f"Lambda handler error: {e}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type,Authorization,X-Requested-With,X-Amz-Date,X-Api-Key,X-Amz-Security-Token,X-Workspace-Id',
                'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS'
            },
            'body': json.dumps({'error': 'Internal server error', 'message': 'An unexpected error occurred.'})
        }
    finally:
        # Powertools clears its per-request context only after a SUCCESSFUL
        # resolve. Clearing here too means a request that raised can never hand
        # its caller (see project_access_middleware) to the next invocation.
        app.clear_context()
    return result
