"""
Projects API endpoints for VoC Analytics.
Handles projects, personas, PRDs, PR/FAQs with multi-step LLM orchestration.
"""
import functools
import hashlib
import json
import os
import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextvars import copy_context
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from dataclasses import replace as dataclass_replace
from datetime import UTC, datetime
from typing import Any, Final

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from shared import (
    artifact_ai_mode,
    category_access,
    document_series,
    document_share,
    draft_intent,
    methodology,
    persona_feedback_preview,
    persona_grounding,
    persona_history,
    persona_overlap,
    persona_replace,
    persona_save,
    project_access,
    project_object_retry,
)
from shared.actor_stamp import REQUESTED_BY_CONFIG, stamped_actor
from shared.ai_writing import CUSTOM_DOC_TYPE
from shared.api import (
    FEEDBACK_REQUEST_DAYS,
    MAX_PERSONAS_PER_GENERATION,
    RESEARCH_FEEDBACK_DAYS,
    validate_days,
    validate_string_list,
)
from shared.avatar import (
    avatar_key_from_uri,
    delete_superseded_avatars,
    get_avatar_cdn_url,
    persona_avatar_keys,
    read_avatar_owner,
)
from shared.avatar import (
    generate_persona_avatar as _generate_persona_avatar,
)
from shared.avatar_failure import AvatarGenerationFailed
from shared.aws import CONDITION_FAILED, cancellation_codes, get_s3_client
from shared.aws import get_cognito_idp_client as _get_cognito_client
from shared.batch_get import batch_get_all
from shared.comment_series_delete import (
    delete_deployment_series,
    delete_workspace_series,
    deployment_series_ids,
    workspace_series_ids,
)
from shared.company_personas import is_company_container
from shared.converse import ConverseResult, answering_model, converse_detailed
from shared.decision_records import DECISION_DOCUMENT_TYPE
from shared.delete_audit import delete_target, record_before_delete, record_delete_once, scoped_record_id
from shared.deleted_sources import DOCUMENT_SORT_KEY_PREFIXES, DeletedSource, mark_citing_documents
from shared.document_feedback import document_feedback_filters
from shared.document_history import (
    content_edit_id,
    delete_document_revisions,
    edit_document,
    list_document_versions,
    restore_document_version,
    saves_nothing,
)
from shared.document_revision import ProposalSave, verify_saved_proposal
from shared.document_save_checks import SAVE_EVIDENCE_SECONDS, SavedText, Saver, checked_save
from shared.document_sections import row_section
from shared.document_versions import (
    VERSIONED_DOCUMENT_TYPES,
    get_versioned_document_by_allocation,
    managed_document_type,
    normalize_document_versions,
    normalized_base_title,
    persist_legacy_document_versions,
    persist_versioned_document,
    preserve_versioned_document_allocation,
    split_versioned_title,
    versioned_document_id,
)
from shared.dynamo_paging import iter_query
from shared.exceptions import (
    ApiError,
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    NotFoundError,
    ServiceError,
    ValidationError,
)
from shared.feature_request_context import (
    DATA_SOURCE_KEY,
    config_context,
    input_feature_request_fields,
    with_feature_requests,
)
from shared.feedback import (
    feedback_char_budget,
    feedback_context_exists,
    feedback_item_limit,
    format_feedback_for_llm,
    get_feedback_statistics,
    truncate_feedback_context,
    validate_date_basis,
)
from shared.feedback import (
    get_feedback_context as _get_feedback_context,
)
from shared.feedback_sampling import input_feedback_fields, input_feedback_ids
from shared.focus_group_documents import FOCUS_GROUP_TYPE, citable_ids, cited_only, focus_group_fields
from shared.grounding import Grounding
from shared.human_documents import HUMAN_DOC_TYPES, create_human_document
from shared.ids import timestamped_id, write_with_fresh_id
from shared.indexes import PROJECTS_BY_TYPE_INDEX

# Shared module imports
from shared.logging import logger, metrics, tracer
from shared.model_config import surface_context_window_tokens
from shared.participants_lists import delete_project_links
from shared.persona_context import personas_prompt_context
from shared.persona_delete import delete_persona_objects, mark_persona_threads
from shared.persona_evidence import EVIDENCE_FEEDBACK_IDS_FIELD, resolve_evidence_ids
from shared.persona_gender import persona_gender
from shared.persona_knowledge import PERSONA_KNOWLEDGE_STEP, persona_knowledge_fields, with_persona_knowledge
from shared.project_access import Caller
from shared.project_delete_record import (
    UNKNOWN_DELETE_TIME,
    finish_time,
    project_record_id,
    record_missing_project_delete,
    record_missing_workspace_project_delete,
)
from shared.project_keys import (
    REFERENCE_DOCUMENT_PREFIXES,
    document_keys,
    document_listing,
    persona_keys,
    project_id_of,
    project_pk,
    project_registry_key,
    project_type_pk,
    version_partition_key,
)
from shared.project_request_scope import (
    is_workspace_member,
    workspace_members,
    workspace_role,
)
from shared.project_rows import project_row
from shared.project_validation import RUN_TYPE as VALIDATION_RUN_TYPE
from shared.project_writes import (
    NEW_ROW_CONDITION,
    PROJECT_DELETED_STATUS,
    PROJECT_DELETION_ATTRIBUTE,
    PROJECT_WRITABLE_ATTRIBUTE_NAMES,
    PROJECT_WRITABLE_ATTRIBUTE_VALUES,
    PROJECT_WRITABLE_CONDITION,
    create_counted_project_child,
    create_workspace_project,
    is_project_tombstone,
    is_verification_fixture,
    project_meta_key,
    projects_table_name,
    put_project_item_and_increment,
    register_deployment_project,
)
from shared.prompt_labels import LABEL_INSTRUCTION
from shared.prompt_labels_store import load_prompt_labels
from shared.prompt_safety import neutralise_tags
from shared.prompts import (
    PERSONA_GENERATION_PROMPTS,
    PERSONA_SYNTHESIS_STEP,
    build_chain_steps,
    count_persona_sample_records,
    get_persona_generation_steps,
)
from shared.prototype_pins import PIN_FORM_FIELD, PIN_SUBMIT_API_BASE_ENV, pin_form_view
from shared.prototype_versions import PrototypeStore, page_with_own_form, restore_prototype_version, version_html
from shared.prototypes import prototype_s3_key, prototype_signed_url
from shared.row_ids import LONG_OPAQUE_ID_RE
from shared.s3_versions import delete_every_version, delete_every_version_of_keys
from shared.scoped_keys import scoped_object_key
from shared.subcategory_scope import subcategory_selection
from shared.tables import (
    configured_table,
    get_aggregates_table,
    get_feedback_table,
    get_jobs_table,
    get_participants_table,
    get_projects_table,
    get_workspaces_table,
)
from shared.time_budget import WalkBudget
from shared.timestamps import now_iso
from shared.voice_sessions import release_workspace_session, session_keys_of_pointers, validated_voice_id
from shared.workspace import EDITING_ROLES
from shared.ws_repo import OUTSIDE_ENTRY_INDEX, WorkspaceScope

# The instructions "Copy to Kiro" on a document pastes ahead of that document.
# ONE definition only: the frontend reads it from the get_project response's
# kiro_default_export_prompt field, so do not duplicate this text elsewhere.
#
# Since 3.00.00 it is the ONLY prompt: a project's stored kiro_export_prompt (set
# through the removed Export / MCP tab, no longer editable) is never read, and is
# not returned by get_project. The stored attribute is left in place, unused.
#
# Refers to the material by PRESENCE, never by file path: the clipboard payload is
# this text plus one document's markdown, with no files around it.
KIRO_DEFAULT_EXPORT_PROMPT = """\
Build against the project material provided here rather than from assumptions.

- The personas described here are the audience. Check each decision against their goals and frustrations, and say which persona a change serves.
- PRDs carry scope and acceptance criteria. Treat them as the contract for what "done" means, and flag anything you cannot satisfy rather than narrowing it silently.
- PR/FAQs carry customer-facing language. Reuse their wording in UI copy so the product says what was promised.
- Research documents carry the evidence. Cite them when a tradeoff is contested.
- If a requirement is missing, ask rather than inventing one. If two documents disagree, surface the conflict instead of picking one.\
"""

# ---------------------------------------------------------------------------
# Persona-generation input budget (issue #231)
#
# Scope note: this block governs the PERSONA path only — the one live surface
# reached from here (lambda/jobs/persona_generator/handler.py imports
# generate_personas). The PRD and PR/FAQ surfaces named in #231 are bounded in
# lambda/jobs/document_generator/handler.py (`_feedback_context`), which derives
# its budget from the same shared helpers (shared/feedback.py) for the
# 'documents' model surface; so does research (lambda/research/
# research_step_handler.py `research_feedback_budget`). Neither is governed by this block.
#
# Both numbers persona_context_budget() returns — the character budget and
# the item-fetch limit — are DERIVED from one measurement rather than chosen
# independently, because independently chosen caps drift: the previous pairing
# of a 500-item limit with a 200 000-char cap meant any corpus over ~245 items
# truncated on the default path, discarding more than half of what DynamoDB had
# just been paid to read, while reporting nothing. shared/feedback.py owns the
# derivation (feedback_char_budget / feedback_item_limit) so the persona,
# prompt-builder, and any future path cannot disagree about the numbers.
#
# What bounds them:
#   - Bedrock input token budget. Derived from the context window of the model
#     actually resolved for the 'documents' surface at runtime, not a literal:
#     shared/model_config.py lets an admin repoint a surface at a
#     smaller-window model, and a literal tuned for 200 K tokens would overflow
#     it as a hard ValidationException — strictly worse than the soft
#     truncation it replaced. feedback_char_budget() reserves overhead for
#     prompts, chaining, and output, then fills half of what remains.
#   - DynamoDB read cost, which is AMPLIFIED well past the item limit:
#     shared/feedback.py derives fetch_ceiling = limit * 3 and applies it as a
#     PER-PARTITION page cap. With post-filters active (sources/sentiments set,
#     or date_basis='review') the early break is disabled and every date
#     partition pages to that cap, so a 30-day window can read up to
#     limit * 3 * 30 items. Budget from that number, not from the item limit.
#   - Latency: prefill scales roughly linearly in input tokens. The persona job
#     runs on a 15-minute Lambda, so it has room — but the read amplification
#     above lands in the same wall clock.
#
# Both are env-overridable so an operator hitting cost or latency trouble can
# tune a deployment without a code change and a redeploy. Neither variable is
# declared in api-stack.ts: unset, the Lambda gets the derived default, and a
# CDK entry restating that default would be one more place for the number to
# drift. Tuning one therefore means setting it on the deployed function (or
# adding it to the stack at that point) — it is not a knob that already exists
# in the template.
ENV_MAX_PERSONA_CONTEXT_CHARS = 'MAX_PERSONA_CONTEXT_CHARS'
ENV_FEEDBACK_LIMIT_PERSONA = 'FEEDBACK_LIMIT_PERSONA'


def _env_positive_int(name: str) -> int | None:
    """A positive int from the environment, or ``None`` when unusable.

    Parsed defensively, and never at import time, because both failure modes are
    severe. A non-numeric value passed to a bare ``int()`` at module scope raises
    during import and takes down every route in the projects Lambda, not just
    persona generation. And a non-positive value would be worse than ignored:
    ``truncate_feedback_context`` reads ``<= 0`` as "no limit", so an operator
    setting ``0`` to *lower* the budget would get an unbounded prompt — the
    opposite of the request, and an immediate Bedrock ValidationException.

    Both cases log and fall back to the derived default.
    """
    raw = os.environ.get(name)
    if not raw:
        return None
    try:
        value = int(raw)
    except ValueError:
        logger.warning(
            f"Ignoring non-numeric {name}={raw!r}; using the derived default"
        )
        return None
    if value <= 0:
        logger.warning(
            f"Ignoring non-positive {name}={value}; using the derived default "
            f"(a non-positive character budget would mean 'no limit')"
        )
        return None
    return value


def persona_context_budget() -> tuple[int, int]:
    """``(char_budget, item_limit)`` for one persona generation.

    Resolved together, at call time, from the SAME context window. Deriving the
    fetch limit at import from the 200 K default while trimming at runtime to
    whatever model the 'documents' surface resolves to is exactly how the two
    drift: repoint that surface at a narrower model and the fetch stays sized
    for 200 K while the budget shrinks, so truncation is once again the default
    path — the blindness #231 is about, reintroduced by the fix for it.

    Env overrides are honoured independently, so an operator can pin either the
    budget or the fetch limit and leave the other derived.
    """
    budget = _env_positive_int(ENV_MAX_PERSONA_CONTEXT_CHARS) or feedback_char_budget(
        window_tokens=surface_context_window_tokens('documents')
    )
    limit = _env_positive_int(ENV_FEEDBACK_LIMIT_PERSONA) or feedback_item_limit(budget)
    return budget, limit


# Quick single-call helpers. These ARE live (imported by projects_handler.py):
# each runs as one assist job (shared/assist_jobs.py), sized when they still ran
# behind API Gateway's 29 s timeout, and kept so. Unchanged: #231 is about corpus loss in
# generated artifacts, and trading interactive latency for a bigger sample in a
# suggestion box is a different tradeoff that deserves its own measurement.
FEEDBACK_LIMIT_AUTOFILL: int = 20   # sized for the old 29 s request
FEEDBACK_LIMIT_BRIEF: int = 40      # sized for the old 29 s request
FEEDBACK_LIMIT_RESEARCH_SUGGEST: int = 40  # sized for the old 29 s request
# ---------------------------------------------------------------------------

# Ceiling on parallel avatar generations inside one persona generation. Derived from the
# shared persona ceiling rather than repeating the number, so today every persona in a
# batch gets its own worker and raising that ceiling cannot silently halve the fan-out
# benefit while every test still passes — which is what a matching comment allowed.
AVATAR_MAX_CONCURRENCY = MAX_PERSONAS_PER_GENERATION
# Stamped into every persona's llm_metadata so a stored persona stays attributable to the
# prompt chain that produced it. Bumped 2.0.0 -> 2.1.0 with the removal of the third
# ('validation') chain step: 2.0.0 personas came from a three-step chain, and leaving the
# version alone would make two different chains claim one version. Minor, not major — the
# persona object's own shape is unchanged, only the chain that fills it. 2.2.0 adds the
# varied-names instruction and the project's names-to-avoid block (#240). 2.3.0 splits
# synthesis into a plan call plus one call per persona (#235); the persona shape is unchanged.
# Must equal persona-generation.json's "version"; a lockstep test pins the pair, since this
# is a literal in the house style of processor/handler.py's PROMPT_VERSION rather than a
# value read back out of the file.
PERSONA_PROMPT_VERSION = '2.4.0'

# The AI surface (shared/model_config.py) persona generation's chain runs on. The
# provenance stamp (`llm_metadata.model`) does NOT re-resolve it: it is the model the
# synthesis step itself reported (ConverseResult.model_id), so a picker change during a
# run cannot mislabel the personas (#273).
PERSONA_SURFACE = 'documents'

# The generation filters' key for the `{sub, kind}` that started the job (shared/delete_audit.py
# actor_from_event), so a replace run records who replaced the personas it deletes.
REQUESTED_BY_FILTER = REQUESTED_BY_CONFIG


def generate_persona_avatar(
    persona_data: dict, s3_bucket: str | None = None, project_id: str | None = None, *,
    workspace: WorkspaceScope | None,
) -> dict:
    """Generate a persona avatar via shared.avatar (the patch point jobs and tests use).

    Args:
        persona_data: Dict with persona info (name, tagline, identity, persona_id)
        s3_bucket: Optional S3 bucket override
        project_id: The owning project, stamped on the S3 object so a project
            delete can tell its own avatars from a neighbour's (the key space is
            flat and persona ids are not globally unique)
        workspace: The persona's project's scope (required). The deployment's (None) is generated and stored under
            ``avatars/`` as before; a workspace's under its own ``ws/{ws}/avatars/`` (shared/avatar.py
            ``avatar_prefix``), served signed by the ``/ws/{one id}/avatars/*`` behaviour (3h-S6).

    Returns:
        dict with 'avatar_url' and 'avatar_prompt'
    """
    return _generate_persona_avatar(persona_data, s3_bucket, project_id, workspace=workspace)


def get_feedback_context(filters: dict, limit: int, *, workspace: WorkspaceScope | None) -> list[dict]:
    """An even sample of the feedback ``filters`` match in ``workspace``, across the whole window, for LLM context."""
    return _get_feedback_context(feedback_table, filters, limit, workspace=workspace)


def feedback_exists(filters: dict, *, workspace: WorkspaceScope | None) -> bool:
    """Does any feedback match ``filters`` in ``workspace``? Stops at the first match (the routes' pre-checks)."""
    return feedback_context_exists(feedback_table, filters, workspace=workspace)


def _assist_prompt_inputs(project_id: str, filters: object, limit: int, category_scope: dict | None, *,
                          workspace: WorkspaceScope | None) -> tuple[str, str, str, int]:
    """A single-call assist's sampled feedback as prompt text, its statistics, the product context and how many
    reviews were sampled, all read in ``workspace`` (the document brief's and the research questions'; 3h-S8)."""
    feedback_items = get_scoped_feedback_context(filters, limit, category_scope, workspace=workspace)
    labels = load_prompt_labels(workspace=workspace)
    feedback_context = format_feedback_for_llm(feedback_items, labels)
    feedback_stats = get_feedback_statistics(feedback_items, labels) if feedback_items else "(no feedback yet)"
    product_context = _product_context_or_placeholder(project_id, workspace=workspace)
    return feedback_context, feedback_stats, product_context, len(feedback_items)


def get_scoped_feedback_context(
    filters: object, limit: int, category_scope: dict | None, *, workspace: WorkspaceScope | None,
) -> list[dict]:
    """Feedback for a single-call assist, read under its starter's category scope, in ``workspace`` (3h-S8).

    ``filters`` may come from the request body, so a client-supplied scope key is
    discarded and replaced by ``category_scope`` (the caller's scope as
    ``category_access.scope_to_config`` stores it; None reads unrestricted), and
    ``date_basis`` is validated here — the one boundary every single-call
    feedback read (the PR-FAQ autofill, document brief and research questions
    assists, the research fallback) crosses — so ``'REVIEW'`` windows by review date rather
    than silently falling back to import date (#258).
    """
    scoped = {
        key: value for key, value in (filters if isinstance(filters, dict) else {}).items()
        if key != category_access.SCOPE_CONFIG_KEY
    }
    scoped['date_basis'] = validate_date_basis(scoped.get('date_basis'))
    if category_scope is not None:
        scoped[category_access.SCOPE_CONFIG_KEY] = category_scope
    return get_feedback_context(scoped, limit=limit, workspace=workspace)


projects_table = get_projects_table()
feedback_table = get_feedback_table()


#: What a wizard's live count is for: the persona wizard also says how many of the matches
#: the generation reads (its sample limit); research sizes its own read, so it gets none.
FEEDBACK_PREVIEW_PURPOSES = ('personas', 'research')


def preview_feedback(project_id: str, filters: dict, mode: object, purpose: object, *,
                     workspace: WorkspaceScope | None) -> dict:
    """``POST /projects/{id}/feedback-preview``: how many reviews the wizard's filters match.

    ``filters`` is built like the generation route's (the caller's category scope
    included), so the count is the generation's own read (shared/persona_feedback_preview.py), of ``workspace``'s
    feedback (the request's scope, 3h-S8 part 5; the deployment's for None).
    """
    if not isinstance(mode, str) or mode not in persona_feedback_preview.PREVIEW_MODES:
        raise ValidationError(f"mode must be one of: {', '.join(persona_feedback_preview.PREVIEW_MODES)}")
    if purpose not in FEEDBACK_PREVIEW_PURPOSES:
        raise ValidationError(f"purpose must be one of: {', '.join(FEEDBACK_PREVIEW_PURPOSES)}")
    answer = persona_feedback_preview.preview_feedback(feedback_table, project_id, filters, mode, workspace=workspace)
    sample_limit = persona_context_budget()[1] if purpose == 'personas' else None
    return {**answer, 'sample_limit': sample_limit}


def fix_persona_name(name: str) -> str:
    """Fix persona names that may be missing spaces between words.

    LLMs sometimes generate names like "VeronicaChen" instead of "Veronica Chen".
    This function adds spaces between lowercase and uppercase letter transitions.
    """
    return re.sub(r'([a-z])([A-Z])', r'\1 \2', name)


@tracer.capture_method
def list_projects(caller: Caller, *, workspace: WorkspaceScope | None,
                  membership: project_access.WorkspaceMembership | None) -> dict:
    """List the projects ``caller`` can view in ``workspace`` (the deployment's when None), with accurate counts.

    Filtering happens before the per-project count query, so a private project
    the caller cannot see costs nothing beyond its index row. A workspace's list
    reads only its own index partition (``WS#{ws}#TYPE#PROJECT``) and decides
    each project from ``membership`` (since 7.103.00, 3h-S3a).
    """
    project_access.require_membership(caller, workspace=workspace, membership=membership)
    if not projects_table:
        return {'projects': []}

    projects = []
    for item in _iter_project_index_rows(workspace):
        if is_project_tombstone(item):
            continue
        # Verification fixtures are indexed like real projects on purpose, so the
        # fixture exercises the real read paths. Hide them from the LIST only —
        # excluding them from the by-id reads below would defeat that purpose.
        if is_verification_fixture(item):
            continue
        if not project_access.resolve_access(item, caller, workspace=workspace, membership=membership).can_view:
            continue
        project_id = item.get('project_id')
        persona_count, document_count = _count_project_children(project_id, workspace)

        projects.append(_without_emails_unless_manager({
            'project_id': project_id,
            'name': item.get('name'),
            'description': item.get('description'),
            'purpose': item.get('purpose', ''),
            'status': item.get('status', 'active'),
            'created_at': item.get('created_at'),
            'updated_at': item.get('updated_at'),
            'persona_count': persona_count,
            'document_count': document_count,
            **({'created_by_agent': item['created_by_agent']}
               if isinstance(item.get('created_by_agent'), str) else {}),
            **project_access.sharing_summary(item, caller, workspace=workspace, membership=membership),
        }, item, caller, workspace=workspace, membership=membership))

    return {'projects': projects}


def _paginated_items(query: dict) -> Iterator[dict]:
    """Yield every item of a projects-table query (``shared.dynamo_paging.iter_query``).

    The ONE place the projects module pages a query.
    """
    return iter_query(projects_table, query)


def _iter_project_index_rows(workspace: WorkspaceScope | None) -> Iterator[dict]:
    """Every project META row of the scope on the by-type index, newest first, all pages."""
    return _paginated_items({
        'IndexName': PROJECTS_BY_TYPE_INDEX,
        'KeyConditionExpression': Key('gsi1pk').eq(project_type_pk(workspace=workspace)),
        'ScanIndexForward': False,
    })


def _count_project_children(project_id: object, workspace: WorkspaceScope | None) -> tuple[int, int]:
    """(persona_count, document_count) over the project's whole partition (in its scope)."""
    persona_count = 0
    document_count = 0
    for child in _paginated_items({
        'KeyConditionExpression': Key('pk').eq(project_pk(str(project_id), workspace=workspace)),
        'ProjectionExpression': 'sk',
    }):
        sk = child.get('sk')
        if not isinstance(sk, str):
            continue
        if sk.startswith('PERSONA#'):
            persona_count += 1
        elif sk.startswith(_DOCUMENT_SORT_KEY_PREFIXES):
            document_count += 1
    return persona_count, document_count


#: The create's refusal in a workspace of a caller its gate would not admit there: an agent of another workspace's run,
#: or of the deployment's (an agent acts only in its own run's workspace, project_access.py ``workspace_admits``; D8).
AGENT_CREATE_REFUSED = 'An agent can create a project only in the workspace it runs in'
#: The create's refusal of a workspace's viewer (docs/multi-workspace.md, "Roles": a viewer reads, an editor writes).
CREATE_NEEDS_AN_EDITOR = 'Creating a project needs the editor or admin role in this workspace'


@tracer.capture_method
def create_project(body: dict, caller: Caller, *, workspace: WorkspaceScope | None,
                   membership: project_access.WorkspaceMembership | None) -> dict:
    """Create a new project owned by ``caller`` (private unless asked otherwise).

    An autonomous-agent principal creates it for the run's handoff target
    (``project_access.agent_project_owner_sub``) with its invited editors, and
    the project records which agent created it.

    ``workspace`` (plumbing since 7.26.00: no route passes one): None writes the
    deployment's ``META`` with the one conditional put it always made; a
    workspace writes the id's deployment-wide claim, the ``META`` and the
    registry row in one scoped transaction
    (shared/project_writes.py ``create_workspace_project``). Either way a
    refused id (a same-second collision, or a claim already held) is retried
    once with a fresh one. ``membership`` (since 7.101.00) is the caller's of
    that workspace (None for the deployment), checked before anything is
    written: the answer's sharing fields are decided in the project's scope.
    In a workspace a caller the gate would not admit there (an agent of another
    workspace's run or of the deployment's, or no role) is refused before
    anything is written, and so is a viewer, who reads only (since 7.103.00,
    3h-S3a; both 403). An agent running in the workspace (8.00.00: the seeded
    Autonomous Product agent runs in every workspace) creates there as its
    owner's membership, capped at editor; its project goes to a handoff target
    who writes there, else to the agent's own owner
    (``_agent_owner_in_scope``), and only the workspace's members become its
    editors.
    """
    project_access.require_membership(caller, workspace=workspace, membership=membership)
    if membership is not None and not project_access.workspace_admits(caller, membership):
        raise AuthorizationError(AGENT_CREATE_REFUSED)
    if membership is not None and not project_access.membership_edits(membership):
        raise AuthorizationError(CREATE_NEEDS_AN_EDITOR)
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    if caller.agent_id:
        sharing = _agent_created_sharing(caller, workspace=workspace)
    elif caller.delegated or not caller.subject:
        # An MCP credential acts for its minter but never owns anything.
        raise AuthorizationError('Only a signed-in user can create a project')
    else:
        sharing = {**project_access.owner_attributes(caller), 'members': {}}
    visibility = _validated_visibility(
        body.get('visibility', project_access.DEFAULT_NEW_PROJECT_VISIBILITY)
    )
    purpose = _validated_purpose(body.get('purpose', ''))
    saved_filters = validated_project_filters(body.get('filters'))

    now_dt = datetime.now(UTC)
    now = now_dt.isoformat()

    def put_project(project_id: str) -> dict:
        item = {
            'pk': project_pk(project_id, workspace=workspace),
            'sk': 'META',
            'gsi1pk': project_type_pk(workspace=workspace),
            'gsi1sk': now,
            'project_id': project_id,
            'name': body.get('name', 'New Project'),
            'description': body.get('description', ''),
            'purpose': purpose,
            'status': 'active',
            'created_at': now,
            'updated_at': now,
            'persona_count': 0,
            'document_count': 0,
            'filters': saved_filters,
            **sharing,
            'visibility': visibility,
        }
        if workspace is not None:
            create_workspace_project(projects_table, item, workspace=workspace)
            return item
        register_deployment_project(projects_table, project_id, now)
        projects_table.put_item(
            Item=item,
            ConditionExpression=NEW_ROW_CONDITION,
        )
        return item

    # Two creates in the same second used to mint the same `proj_<stamp>` and
    # the second one 500'd on this condition (shared/ids.py). In a workspace a
    # claim already held cancels the one transaction at the claim's index, and
    # is retried the same way; nothing was written.
    put_index = None if workspace is None else OUTSIDE_ENTRY_INDEX
    item = write_with_fresh_id('proj', put_project, put_index=put_index, now=now_dt)
    return {'success': True, 'project': _with_sharing_fields(item, caller, workspace=workspace, membership=membership)}


# What an agent maintains about a project so later runs can match issues to it.
MAX_PROJECT_PURPOSE_CHARS = 2000


def _validated_name(value: object) -> str:
    """A project name on update: a string that is not blank once trimmed.

    The Projects list's Edit dialog is the first UI that renames a project, so a
    blank or non-string name is refused here rather than stored as an untitled card.
    """
    if not isinstance(value, str) or not value.strip():
        raise ValidationError('Project name must be a non-empty string')
    return value.strip()


def _validated_description(value: object) -> str:
    if not isinstance(value, str):
        raise ValidationError('Project description must be a string')
    return value


def _validated_purpose(value: object) -> str:
    if not isinstance(value, str):
        raise ValidationError('purpose must be a string')
    purpose = value.strip()
    if len(purpose) > MAX_PROJECT_PURPOSE_CHARS:
        raise ValidationError(f'purpose must be at most {MAX_PROJECT_PURPOSE_CHARS} characters')
    return purpose


def _agent_owner_in_scope(caller: Caller, owner_sub: str, workspace: WorkspaceScope | None) -> str:
    """Who owns an agent's new project in ``workspace``: the handoff target ``owner_sub`` when it is the agent's own
    owner or, in a workspace, holds an editing role there (as an owner transfer requires, ``OWNER_NEEDS_AN_EDITOR``),
    else the agent's own owner, whose membership writes there (``create_project`` checked it): a category owner who is
    not the workspace's member would own a project the gate gives them nothing on. The deployment's: ``owner_sub``."""
    if workspace is None or owner_sub == caller.subject or workspace_role(workspace, owner_sub) in EDITING_ROLES:
        return owner_sub
    logger.warning("Handing an agent's new project to its own owner: the handoff target does not write in this workspace")
    return caller.subject


def _agent_created_sharing(caller: Caller, *, workspace: WorkspaceScope | None) -> dict:
    """Owner identity, editor members and provenance for an agent-created project in ``workspace`` (None for the
    deployment's).

    Every identity is resolved through Cognito (enabled users only), never
    taken from a claim's display fields. An unresolvable editor is skipped —
    one departed category owner must not fail the run — but an unresolvable
    OWNER refuses the create, since ownership must land on a real user. In a
    workspace the owner is ``_agent_owner_in_scope``'s, and an editor who is not
    the workspace's member is skipped too (its members only, as a member add).
    """
    try:
        owner_sub = project_access.agent_project_owner_sub(caller)
    except ValueError as exc:
        raise AuthorizationError('This agent has no owner to create a project for') from exc
    owner_sub = _agent_owner_in_scope(caller, owner_sub, workspace)
    try:
        owner = _new_owner_identity(owner_sub)
    except NotFoundError as exc:
        raise ValidationError('The project owner is not an active user') from exc
    now = now_iso()
    added_by = f'{project_access.AGENT_SUBJECT_PREFIX}{caller.agent_id}'
    members: dict[str, dict] = {}
    in_scope = (set(caller.agent_editor_subs) if workspace is None or not caller.agent_editor_subs
                else workspace_members(workspace, caller.agent_editor_subs))
    for sub in caller.agent_editor_subs:
        if sub == owner_sub:
            continue
        if sub not in in_scope:
            logger.warning("Skipping an editor of an agent-created project who is not this workspace's member")
            continue
        try:
            editor = _resolve_user(sub)
        except NotFoundError:
            logger.warning('Skipping an inactive editor for an agent-created project')
            continue
        members[sub] = {
            'role': project_access.ROLE_EDITOR, 'username': editor['username'],
            'email': editor['email'], 'added_by': added_by, 'added_at': now,
        }
    return {
        'owner_sub': owner_sub,
        'owner_username': owner['username'],
        'owner_email': owner['email'],
        'members': members,
        project_access.CREATED_BY_AGENT_ATTRIBUTE: caller.agent_id,
    }


def _validated_visibility(value: object) -> str:
    try:
        return project_access.validate_visibility(value)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


def _with_sharing_fields(meta: dict, caller: Caller, *, workspace: WorkspaceScope | None,
                         membership: project_access.WorkspaceMembership | None) -> dict:
    """A response copy of META with the computed sharing fields attached, decided in the project's scope.

    The stored ``members`` map is replaced by the client-facing list. These
    fields are COMPUTED, never written back (update_project is allowlisted).
    """
    return _without_emails_unless_manager({
        **meta,
        **project_access.sharing_summary(meta, caller, workspace=workspace, membership=membership),
        'members': project_access.public_members(meta),
    }, meta, caller, workspace=workspace, membership=membership)


def _without_email(entry: object) -> object:
    """``entry`` minus its ``email`` key when it is a dict (anything else as-is)."""
    if not isinstance(entry, dict):
        return entry
    return {key: value for key, value in entry.items() if key != 'email'}


def _without_emails_unless_manager(payload: dict, meta: dict, caller: Caller, *, workspace: WorkspaceScope | None,
                                   membership: project_access.WorkspaceMembership | None) -> dict:
    """`payload` with every owner/member email removed unless `caller` can manage (in the project's scope).

    An email is a contact detail, needed only by whoever manages membership (the
    owner and admins); a viewer or editor gets the same owner and member entries
    without it. Covers the raw `owner_email` a META copy carries, the computed
    `owner`, and each entry of a `members` list.
    """
    # Decided by the caller's OWN access (``member_allows``): showing an email is not an access, so a member platform
    # admin sees them where their own role manages, and no elevation is audited for a list or a page.
    access = project_access.resolve_access(meta, caller, workspace=workspace, membership=membership)
    if access.member_allows(project_access.LEVEL_MANAGE):
        return payload
    redacted = {key: value for key, value in payload.items() if key != 'owner_email'}
    if 'owner' in redacted:
        redacted['owner'] = _without_email(redacted['owner'])
    if isinstance(redacted.get('members'), list):
        redacted['members'] = [_without_email(entry) for entry in redacted['members']]
    return redacted


def _without_stored_emails(meta: dict) -> dict:
    """A copy of stored META with every contact email removed.

    The caller-less (internal) read of a project: with no caller there is nobody
    who may manage it, so — as for a viewer — no owner or member email is
    returned. Covers ``owner_email`` and each entry of the stored ``members`` map.
    """
    redacted = {key: value for key, value in meta.items() if key != 'owner_email'}
    members = redacted.get('members')
    if isinstance(members, dict):
        redacted['members'] = {sub: _without_email(entry) for sub, entry in members.items()}
    return redacted


def _with_signed_prototype_url(item: dict, project_id: str, workspace: WorkspaceScope | None) -> dict:
    """Attach a freshly signed `prototype_url` to a prototype document.

    Only HTML prototypes have one; PRDs, PR-FAQs and legacy JSON-spec
    prototypes are returned untouched.

    Any persisted `prototype_url` is OVERWRITTEN, never trusted. Prototypes
    generated before issue #229 stored an unsigned absolute URL, which now 403s
    against the restricted `/prototypes/*` behavior — passing it through would
    render a broken iframe. The key is derivable from the ids, so the stored
    string is not needed at all.

    Only S3-BACKED prototypes get a URL. The oldest ones stored their HTML
    inline in `content` and have no S3 object at all, so a URL for them would
    resolve to nothing; worse, the frontend prefers `prototype_url` over
    `content`, so inventing one would swap a working inline render for a broken
    iframe. Presence of `content` is the discriminator (S3-only storage stopped
    writing it), NOT `prototype_format`, which is 'html' in both cases.

    A workspace's prototype is signed on its own ``/ws/{ws}/prototypes/`` path
    (``prototype_signed_url``, 3h-S7: the distribution serves it since 7.356.00).
    """
    if item.get('document_type') != 'prototype':
        return item
    doc_id = item.get('document_id')
    if not doc_id:
        return item
    if item.get('content'):
        # Legacy inline prototype: leave it for the frontend's `srcDoc` path.
        item.pop('prototype_url', None)
        return item
    signed = prototype_signed_url(project_id, doc_id, workspace=workspace)
    if signed:
        item['prototype_url'] = signed
    else:
        # Drop rather than leave a stale unsigned URL: the frontend treats a
        # missing prototype_url as "fall back to legacy inline content".
        item.pop('prototype_url', None)
    return item


def _query_partition_items(partition_key: str) -> list[dict]:
    """Read one complete projects-table partition, following every page."""
    return list(_paginated_items({
        'KeyConditionExpression': Key('pk').eq(partition_key),
        'ConsistentRead': True,
    }))


def _find_document(project_id: str, document_id: str, workspace: WorkspaceScope | None) -> dict | None:
    """Find one document (in the project's scope) using projected pages and stop at the first match."""
    query = {
        'KeyConditionExpression': Key('pk').eq(project_pk(project_id, workspace=workspace)),
        'ConsistentRead': True,
        'ProjectionExpression': (
            'pk, sk, document_id, #type, #title, base_title, #version'
        ),
        'ExpressionAttributeNames': {
            '#type': 'document_type',
            '#title': 'title',
            '#version': 'version',
        },
    }
    return next(
        (item for item in _paginated_items(query) if item.get('document_id') == document_id),
        None,
    )


def _iter_partition_keys(partition_key: str) -> Iterator[dict[str, str]]:
    """Yield only primary keys from a complete partition query."""
    query = {
        'KeyConditionExpression': Key('pk').eq(partition_key),
        'ConsistentRead': True,
        'ProjectionExpression': 'pk, sk',
    }
    for item in _paginated_items(query):
        if isinstance(item.get('pk'), str) and isinstance(item.get('sk'), str):
            yield {'pk': item['pk'], 'sk': item['sk']}


MAX_CHAT_CONTEXT_SELECTED_DOCUMENTS = 20
MAX_CHAT_CONTEXT_ID_LENGTH = 128
DOCUMENT_DELETE_ATTEMPTS = 4
PROJECT_DELETE_FENCE_ATTEMPTS = 4
def _product_context_or_placeholder(project_id: str, *, workspace: WorkspaceScope | None) -> str:
    """The project's product-context block in ``workspace`` for a prompt, or the placeholder when it cannot be built."""
    try:
        from product_context import build_product_context_block
        return build_product_context_block(project_id, workspace=workspace)
    except Exception:
        # Best effort: the prompt degrades to the placeholder, logged with its traceback.
        logger.exception("Failed to build product context")
        return "(No product context provided.)"


def _without_code_fence(text: str) -> str:
    """``text`` minus its ``` fence lines when it opens with a fence (else unchanged)."""
    if not text.startswith('```'):
        return text
    return '\n'.join(ln for ln in text.splitlines() if not ln.strip().startswith('```')).strip()


def _fenced_json(raw: str | None, failure_message: str) -> dict:
    """Parse a model's JSON object answer, tolerating ``` fences.

    `{}` (logged) when it is not JSON or not a JSON object — every caller reads
    named keys, so an array or scalar reply is as unusable as unparseable text
    (it used to reach `.get` and fail the request).
    """
    # Only the length is logged (BE-9): a model answer can quote reviews or personal data.
    text = _without_code_fence((raw or '').strip())
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        logger.warning(f"{failure_message} (not JSON, {len(text)} chars)")
        return {}
    if not isinstance(parsed, dict):
        logger.warning(f"{failure_message} (not a JSON object: {type(parsed).__name__})")
        return {}
    return parsed


def _refuse_a_missing_persona(error: Exception) -> None:
    """A persona write whose row condition (``attribute_exists``) failed: the persona is not the project's, so the
    read's 404 (``_stored_persona``), never the 500 of a failed write. Any other error is left to the caller."""
    if isinstance(error, ClientError) and _is_conditional_failure(error):
        raise NotFoundError('Persona not found') from error


def _stored_persona(project_id: str, persona_id: str, workspace: WorkspaceScope | None) -> dict:
    """The persona record (in the project's scope), or a 404."""
    response = projects_table.get_item(
        Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'PERSONA#{persona_id}'}
    )
    item = response.get('Item')
    if not item:
        raise NotFoundError('Persona not found')
    return item


_DOCUMENT_SORT_KEY_PREFIXES = DOCUMENT_SORT_KEY_PREFIXES


def _require_document(document: dict | None) -> dict:
    """The found document, or 404 when it was not found."""
    if document is None:
        raise NotFoundError('Document not found')
    return document


def _stored_document_sort_key(document: dict | None) -> str:
    """The sort key of a found document, or 404 when it was not found / 500 when the key is malformed."""
    sk = _require_document(document).get('sk')
    if (
        not isinstance(sk, str)
        or not sk.startswith(_DOCUMENT_SORT_KEY_PREFIXES)
    ):
        raise ServiceError('Stored document has an invalid sort key')
    return sk
_CHAT_CONTEXT_PROJECT_FIELDS = ('sk', 'name')
_CHAT_CONTEXT_PERSONA_FIELDS = (
    'sk',
    'persona_id',
    'name',
    'tagline',
    'quotes',
    'goals_motivations',
    'pain_points',
    'avatar_url',
)
_CHAT_CONTEXT_DOCUMENT_FIELDS = (
    'sk',
    'document_id',
    'document_type',
    'title',
    'base_title',
    'version',
)


#: The feedback-selection lists a request or a project's saved filters carry.
SELECTION_FIELDS: Final = ('sources', 'categories', 'sentiments')


def feedback_filters_from_body(body: dict) -> dict:
    """The feedback-selection filters a research / persona request carries.

    ``sources``/``categories``/``sentiments`` default to "all" (empty lists) and
    ``days`` is validated with ``FEEDBACK_REQUEST_DAYS`` (30) as its default. Routes add their own extra fields.
    """
    return {
        # Each a list of strings within the caps, absent or null all, else a 400 (validate_string_list, 7.619.00).
        **{field: validate_string_list(body.get(field), field) for field in SELECTION_FIELDS},
        # (8.00.00) The subcategories its categories are narrowed to (an agent's scope), else a 400; only when it
        # names some, so a request that names none keeps the shape it had.
        **subcategory_selection(body),
        'days': validate_days(body.get('days'), default=FEEDBACK_REQUEST_DAYS),
    }


def validated_project_filters(value: object) -> dict:
    """A project's saved filters as they may be stored: an object (absent or null ``{}``) whose selection lists,
    those it names, are checked by ``validate_string_list`` (7.619.00); its other keys are kept as sent.

    Read by ``saved_project_filters`` when a run reads a project's saved filters, so what is saved is what a run may
    read.
    """
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValidationError('filters must be an object')
    return {**value, **{field: validate_string_list(value[field], field) for field in SELECTION_FIELDS
                        if field in value}}


def saved_project_filters(value: object) -> dict:
    """A project's saved filters as a run reads them, checked as a save checks them (7.619.00: a project saved before
    that may hold any value); a refusal says it is the project's saved filters, which the request never sent."""
    try:
        return validated_project_filters(value)
    except ValidationError as refusal:
        raise ValidationError(f"This project's saved filters: {refusal.message}") from refusal


def _assist_filters(body: dict | None, project: dict) -> dict:
    """A feedback assist's selection: the project's saved filters (``saved_project_filters``) when the wizard sends
    none (absent, null or ``{}``), else the wizard's, checked (at the route, and here again for a job queued before
    7.619.00): a falsy value that is no object (``[]``, ``''``, ``0``) is refused, never read as none (7.620.00)."""
    wizards = (body or {}).get('filters')
    if wizards is None or wizards == {}:
        return saved_project_filters(project.get('filters', {}))
    return validated_project_filters(wizards)


#: Filter fields whose values are small scalars a log line may carry as-is.
_LOGGABLE_FILTER_SCALARS = ('days', 'date_basis', 'persona_count', 'generate_avatars')
#: Filter fields whose values are lists; a log line carries only their length.
_LOGGABLE_FILTER_LISTS = ('sources', 'categories', 'sentiments')
#: Longest scalar a log line carries; anything longer is not a setting.
_LOGGABLE_SCALAR_MAX_CHARS = 20


def filters_log_summary(filters: object) -> dict:
    """A bounded, content-free view of a feedback-selection filter for logs.

    A filter dict can carry user-written text (``custom_instructions``, a
    research question, a brief), and log groups outlive the data's own
    retention, so a log line gets only the known scalar settings, the length of
    each selection list, and how many other fields were present — never their
    values.
    """
    if not isinstance(filters, dict):
        return {}
    summary: dict = {
        key: filters[key] for key in _LOGGABLE_FILTER_SCALARS
        if isinstance(filters.get(key), (int, float, str)) and len(str(filters[key])) <= _LOGGABLE_SCALAR_MAX_CHARS
    }
    for key in _LOGGABLE_FILTER_LISTS:
        value = filters.get(key)
        if isinstance(value, list):
            summary[f'{key}_count'] = len(value)
    known = {*_LOGGABLE_FILTER_SCALARS, *_LOGGABLE_FILTER_LISTS}
    summary['other_field_count'] = sum(1 for key in filters if key not in known)
    return summary


@tracer.capture_method
def get_project(project_id: str, caller: Caller | None = None, *, workspace: WorkspaceScope | None,
                membership: project_access.WorkspaceMembership | None, include_personas: bool = True) -> dict:
    """Get a project with all its data, read in ``workspace`` (the deployment's when None) and decided there from
    ``membership`` (since 7.103.00, 3h-S3a; an internal read, without a caller, passes no membership).

    With ``caller`` (the HTTP route) the response carries the computed sharing
    fields and a caller without view gets the same 404 as a missing project.
    Internal callers (generation pipelines already behind the route gate) omit it
    and get META with every owner/member email removed — redaction is the
    default, so no route that forgets to pass a caller can leak a contact detail;
    emails reach only a ``can_manage`` caller.

    ``include_personas=False`` (the batch read) leaves ``personas`` out, and with
    them the avatar URL signing nobody on that page displays.
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')

    # Read the complete partition before assigning legacy versions. A partial
    # collection can give two same-title documents the same apparent position.
    items = _query_partition_items(project_pk(project_id, workspace=workspace))
    if not items:
        raise NotFoundError('Project not found')

    project = None  # pragma: no mutate  only ever read as a truth value; any falsy start behaves identically
    personas = []
    documents = []

    for item in items:
        sk = item.get('sk', '')  # pragma: no mutate  the default is only compared with 'META' and the document prefixes; any prefix-free default behaves identically
        if sk == 'META':
            project = item
        elif sk.startswith('PERSONA#'):
            personas.append(item)
        elif sk.startswith(_DOCUMENT_SORT_KEY_PREFIXES):
            documents.append(item)

    if not project or is_project_tombstone(project):
        raise NotFoundError('Project metadata not found')
    # Decide access BEFORE any URL signing: a refused caller must cost no
    # signing work and never have signed URLs minted on its behalf.
    if caller is None:
        project = _without_stored_emails(project)
    else:
        if not project_access.resolve_access(project, caller, workspace=workspace, membership=membership).can_view:
            raise NotFoundError('Project not found')
        project = _with_sharing_fields(project, caller, workspace=workspace, membership=membership)

    documents = [_with_signed_prototype_url(item, project_id, workspace) for item in documents]

    # Normalize copies for this response only. GET must remain read-only and
    # latency-bounded; durable legacy assignment happens on managed mutations.
    documents = normalize_document_versions(documents)
    # The list's section (docs/prototype-builder.md, part 4) and a prototype's pin form (the SPA's pin bridge forwards
    # to it only): computed on read, never stored; a legacy row with no document_type is in its sort key's section.
    documents = [{**document, 'section': row_section(document), **pin_form_view(document)} for document in documents]

    # "Copy to Kiro" reads the prompt from here, so the constant is not duplicated
    # in the frontend bundle. COMPUTED, never stored: keep it out of every update
    # expression. A stored per-project kiro_export_prompt (pre-3.00.00, no longer
    # editable) is unused and not returned.
    project.pop('kiro_export_prompt', None)
    project['kiro_default_export_prompt'] = KIRO_DEFAULT_EXPORT_PROMPT

    if not include_personas:
        return {'project': project, 'documents': documents}
    return {
        'project': project,
        'personas': with_signed_avatars(personas, workspace=workspace),
        'documents': documents,
        # The per-step upstream gaps the Overview cards render (tenet 2, shared/methodology.py).
        'methodology': methodology.overview(items),
    }


def with_signed_avatars(personas: list[dict], *, workspace: WorkspaceScope | None) -> list[dict]:
    """Each persona's S3 avatar URI swapped for a signed CloudFront CDN URL (in place), for a reader in ``workspace``
    (a workspace's own avatar signed for the ``/ws/{one id}/avatars/*`` behaviour, 3h-S6; any other key gives None)."""
    for persona in personas:
        if persona.get('avatar_url') and persona['avatar_url'].startswith('s3://'):
            persona['avatar_url'] = get_avatar_cdn_url(persona['avatar_url'], workspace=workspace)
    return personas


# The batch detail read (`GET /projects?ids=…`, the Prioritization board). Bounded so
# one request cannot fan out without limit: the ids are BatchGetItem'd (chunks of
# 100) and then one partition is read per VIEWABLE project.
MAX_PROJECT_DETAIL_BATCH = 200


def parse_project_detail_ids(raw: str) -> list[str]:
    """The distinct ids of ``?ids=a,b,c`` in request order, or a 400."""
    ids = list(dict.fromkeys(part.strip() for part in raw.split(',') if part.strip()))
    if not ids or len(ids) > MAX_PROJECT_DETAIL_BATCH:
        raise ValidationError(f'ids must list between 1 and {MAX_PROJECT_DETAIL_BATCH} project ids')
    if not all(LONG_OPAQUE_ID_RE.fullmatch(project_id) for project_id in ids):
        raise ValidationError('ids contains an invalid project id')
    return ids


def _viewable_ids(project_ids: list[str], caller: Caller, *, workspace: WorkspaceScope | None,
                  membership: project_access.WorkspaceMembership | None) -> set[str]:
    """Which ids name a live project of ``workspace`` ``caller`` may VIEW — decided on META alone,
    before any partition read or URL signing on the caller's behalf."""
    keys = [{'pk': project_pk(project_id, workspace=workspace), 'sk': 'META'} for project_id in project_ids]
    metas = batch_get_all(projects_table, keys, failure=ServiceError('Failed to read projects'))
    # The ids were checked (LONG_OPAQUE_ID_RE: no `#`), so each META read back names its project's id.
    return {
        project_id for meta in metas
        if (project_id := project_id_of(meta.get('pk'), workspace=workspace)) is not None
        and not is_project_tombstone(meta)
        and project_access.resolve_access(meta, caller, workspace=workspace, membership=membership).can_view
    }


def get_project_details(project_ids: list[str], caller: Caller, *, workspace: WorkspaceScope | None,
                        membership: project_access.WorkspaceMembership | None) -> dict:
    """``{'details': [{project, documents}, …]}`` for the ids ``caller`` can view (in ``workspace``).

    Same answer per project as ``GET /projects/{id}`` minus personas. An id that is
    missing, deleted or not viewable is simply absent — the reply never says which,
    so it leaks no existence.
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    # The company persona library's container is not a project (shared/company_personas.py).
    project_ids = [project_id for project_id in project_ids if not is_company_container(project_id)]
    project_access.require_membership(caller, workspace=workspace, membership=membership)
    viewable = (_viewable_ids(project_ids, caller, workspace=workspace, membership=membership) if project_ids
                else set())
    details = []
    for project_id in (pid for pid in project_ids if pid in viewable):
        try:
            details.append(get_project(project_id, caller, workspace=workspace, membership=membership,
                                       include_personas=False))
        except NotFoundError:
            continue  # deleted or unshared between the two reads
    return {'details': details}


def _validated_chat_context_document_ids(raw: object) -> list[str]:
    if not isinstance(raw, list):
        raise ValidationError('selected_document_ids must be an array')
    if len(raw) > MAX_CHAT_CONTEXT_SELECTED_DOCUMENTS:
        raise ValidationError(
            f'Select at most {MAX_CHAT_CONTEXT_SELECTED_DOCUMENTS} documents'
        )

    selected: list[str] = []
    seen: set[str] = set()
    for value in raw:
        if (
            not isinstance(value, str)
            or not value
            or value != value.strip()
            or len(value) > MAX_CHAT_CONTEXT_ID_LENGTH
        ):
            raise ValidationError(
                'Each selected document id must be a non-empty string of at most '
                f'{MAX_CHAT_CONTEXT_ID_LENGTH} characters'
            )
        if value not in seen:
            seen.add(value)
            selected.append(value)
    return selected


@tracer.capture_method
def _query_project_chat_items(project_id: str, workspace: WorkspaceScope | None) -> list[dict]:
    # `created_at` is load-bearing for normalize_document_versions; `status`
    # preserves compatibility with status-only historical tombstones.
    query = {
        'KeyConditionExpression': Key('pk').eq(project_pk(project_id, workspace=workspace)),
        'ConsistentRead': True,
        'ProjectionExpression': (
            'pk, sk, project_id, #name, #status, #deleting, persona_id, '
            'tagline, quotes, goals_motivations, pain_points, avatar_url, '
            'document_id, #type, #title, base_title, #version, created_at, '
            # Read for the access decision only; never copied into the summary.
            'owner_sub, owner_username, owner_email, #visibility, #members, '
            f'{project_access.CREATED_BY_AGENT_ATTRIBUTE}'
        ),
        'ExpressionAttributeNames': {
            '#name': 'name',
            '#status': 'status',
            '#deleting': PROJECT_DELETION_ATTRIBUTE,
            '#type': 'document_type',
            '#title': 'title',
            '#version': 'version',
            '#visibility': 'visibility',
            '#members': 'members',
        },
    }
    return list(iter_query(projects_table, query))


@tracer.capture_method
def get_project_chat_context(
    project_id: object, selected_document_ids: object, caller: Caller, *, workspace: WorkspaceScope | None,
    membership: project_access.WorkspaceMembership | None,
) -> dict:
    """Canonical project context bounded for synchronous Lambda transport, read in ``workspace`` (the
    deployment's when None) and decided there from ``membership``.

    The top-level ``access`` tells the streaming assistant what the person it
    is acting for may do, so it never offers an edit that would be refused.
    """
    project_access.require_membership(caller, workspace=workspace, membership=membership)
    if (
        not isinstance(project_id, str)
        or not project_id
        or project_id != project_id.strip()
        or len(project_id) > MAX_CHAT_CONTEXT_ID_LENGTH
    ):
        raise ValidationError(
            f'project_id must be 1-{MAX_CHAT_CONTEXT_ID_LENGTH} characters'
        )

    selected_ids = set(
        _validated_chat_context_document_ids(selected_document_ids)
    )
    items = _query_project_chat_items(project_id, workspace)
    project = next(
        (item for item in items if item.get('sk') == 'META'),
        None,
    )
    if project is None or is_project_tombstone(project):
        raise NotFoundError('Project not found')
    access = project_access.resolve_access(project, caller, workspace=workspace, membership=membership)
    if not access.can_view:
        raise NotFoundError('Project not found')
    personas = [
        item for item in items
        if isinstance(item.get('sk'), str)
        and item['sk'].startswith('PERSONA#')
    ]
    documents = normalize_document_versions([
        item for item in items
        if isinstance(item.get('sk'), str)
        and item['sk'].startswith(_DOCUMENT_SORT_KEY_PREFIXES)
    ])

    project_summary = {
        field: project[field]
        for field in _CHAT_CONTEXT_PROJECT_FIELDS
        if field in project
    }
    persona_summaries = [
        {
            field: persona[field]
            for field in _CHAT_CONTEXT_PERSONA_FIELDS
            if field in persona
        }
        for persona in personas
    ]
    if workspace is not None:
        # A workspace's avatars are signed here, for the request's own workspace (3h-S6): the assistant keeps such a
        # signature and never signs one itself (lambda/stream/src/context/avatar-url.ts). An `avatar_url` that is not
        # an `s3://` key (editable: a CDN URL typed in) is answered as None, never passed on for the stream to sign as
        # the deployment's. The deployment's stay the stored `s3://` keys, which the assistant signs as before.
        for persona in persona_summaries:
            if persona.get('avatar_url') and not str(persona['avatar_url']).startswith('s3://'):
                persona['avatar_url'] = None
        with_signed_avatars(persona_summaries, workspace=workspace)

    document_summaries = []
    for document in documents:
        summary = {
            field: document[field]
            for field in _CHAT_CONTEXT_DOCUMENT_FIELDS
            if field in document
        }
        document_id = document.get('document_id')
        document_sk = document.get('sk')
        is_prototype = (
            document.get('document_type') == 'prototype'
            or (
                isinstance(document_sk, str)
                and document_sk.startswith('PROTOTYPE#')
            )
        )
        if (
            not is_prototype
            and isinstance(document_id, str)
            and document_id in selected_ids
            and isinstance(document_sk, str)
        ):
            response = projects_table.get_item(
                Key={'pk': project_pk(project_id, workspace=workspace), 'sk': document_sk},
                ConsistentRead=True,
                ProjectionExpression='document_id, content',
            )
            selected = response.get('Item') if isinstance(response, dict) else None
            if (
                isinstance(selected, dict)
                and selected.get('document_id') == document_id
                and isinstance(selected.get('content'), str)
            ):
                summary['content'] = selected['content']
        document_summaries.append(summary)

    return {
        'project': project_summary,
        'personas': persona_summaries,
        'documents': document_summaries,
        'access': access.to_dict(),
    }


@tracer.capture_method
def update_project(project_id: str, body: dict, *, workspace: WorkspaceScope | None) -> dict:
    """Update a project (its ``META`` in ``workspace``, the deployment's when None)."""
    if not projects_table:
        raise ConfigurationError('Projects table not configured')

    status = body.get('status')
    if 'status' in body and (
        not isinstance(status, str) or status not in {'active', 'archived'}
    ):
        raise ValidationError('Project status must be active or archived')

    now = now_iso()

    update_expr = 'SET updated_at = :now'
    expr_values: dict[str, Any] = {
        **PROJECT_WRITABLE_ATTRIBUTE_VALUES,
        ':now': now,
    }
    expr_names = dict(PROJECT_WRITABLE_ATTRIBUTE_NAMES)

    if 'name' in body:
        update_expr += ', #name = :name'
        expr_values[':name'] = _validated_name(body['name'])
        expr_names['#name'] = 'name'
    if 'description' in body:
        update_expr += ', description = :desc'
        expr_values[':desc'] = _validated_description(body['description'])
    if 'purpose' in body:
        update_expr += ', purpose = :purpose'
        expr_values[':purpose'] = _validated_purpose(body['purpose'])
    if 'status' in body:
        update_expr += ', #status = :status'
        expr_values[':status'] = status
    if 'filters' in body:
        update_expr += ', filters = :filters'
        expr_values[':filters'] = validated_project_filters(body['filters'])

    update_params = {
        'Key': {'pk': project_pk(project_id, workspace=workspace), 'sk': 'META'},
        'UpdateExpression': update_expr,
        'ConditionExpression': PROJECT_WRITABLE_CONDITION,
        'ExpressionAttributeValues': expr_values,
        'ExpressionAttributeNames': expr_names,
    }

    projects_table.update_item(**update_params)

    return {'success': True}


def _conditional_write(write: Callable[[], object]) -> bool:
    """Run one conditional DynamoDB write: True when it landed, False when its
    condition failed; any other error propagates."""
    try:
        write()
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'ConditionalCheckFailedException':
            raise
        return False
    return True


@tracer.capture_method
def _start_project_deletion(
    project_id: str, meta_key: dict[str, str], now: str,
) -> dict[str, Any] | None:
    """Atomically install the deletion marker before any destructive sweep.

    Marks an existing META, or — when META vanished in between — creates the
    marker row; the pair is retried while the two conditions race each other.
    Answers None once the fence is down, or the finished ``META`` when another
    run finished the delete meanwhile: the mark refuses a ``deleted`` META
    (never set back to ``deleting``), and the caller takes the finished
    delete's path with it.
    """
    def mark_existing() -> object:
        return projects_table.update_item(
            Key=meta_key,
            UpdateExpression=(
                'SET #deleting = if_not_exists(#deleting, :now), '
                '#status = :deleting_status '
                'REMOVE gsi1pk, gsi1sk'
            ),
            ConditionExpression=('attribute_exists(pk) AND attribute_exists(sk) '
                                 'AND (attribute_not_exists(#status) OR #status <> :deleted_status)'),
            ExpressionAttributeNames={
                '#deleting': PROJECT_DELETION_ATTRIBUTE,
                '#status': 'status',
            },
            ExpressionAttributeValues={
                ':now': now,
                ':deleting_status': 'deleting',
                ':deleted_status': PROJECT_DELETED_STATUS,
            },
        )

    def create_marker() -> object:
        return projects_table.put_item(
            Item={
                **meta_key,
                'project_id': project_id,
                'status': 'deleting',
                PROJECT_DELETION_ATTRIBUTE: now,
            },
            ConditionExpression=NEW_ROW_CONDITION,
        )

    for _attempt in range(PROJECT_DELETE_FENCE_ATTEMPTS):
        if _conditional_write(mark_existing) or _conditional_write(create_marker):
            return None
        # Both refused: a META is there now. A finished one is answered; any other raced into existence: try again.
        meta = projects_table.get_item(Key=meta_key, ConsistentRead=True).get('Item') or {}
        if meta.get('status') == PROJECT_DELETED_STATUS:
            return meta
    raise ServiceError('Could not establish the project deletion fence. Please retry.')


def _delete_workspace_session_rows(project_id: str, keys: list[dict[str, str]], *, workspace: WorkspaceScope) -> None:
    """Each voice session row a workspace project's pointers name (``session_keys_of_pointers``: ``VOICE#{session}`` /
    ``SESSION``, deployment-wide keys; since 7.295.00 a workspace's row names the workspace that started it,
    ``workspace_id``), deleted only while it names this workspace and this project: one conditional DeleteItem each
    (since 3h-S4 part 2). A deployment's row (no ``workspace_id``) or another workspace's, or another project's, is
    never deleted, whatever a pointer says; a row already gone is skipped. Before the pointers, which go with the
    partition, so a delete stopped in between finds the rows again. The rule is shared/voice_sessions.py
    ``release_workspace_session``'s, the one the workspace's hard delete uses (7.325.00)."""
    for key in session_keys_of_pointers(keys):
        release_workspace_session(projects_table, key, project_id, workspace=workspace)


def _mark_registry_row_deleted(project_id: str, at: str, *, workspace: WorkspaceScope) -> bool:
    """A workspace project's row in its workspace's registry (``WS#{ws}#PROJECT_IDS`` / ``{id}``), marked deleted
    (``deleted_at``: ``at``, the delete's start as its META keeps it, so a retry writes the same time, and
    ``if_not_exists`` keeps a mark already there) right after the fence and before any sweep (since 3h-S4 part 2).
    The readers that skip a deleted project then skip it, a stopped delete's too: the workspace export
    (shared/project_walk.py ``registry_page``'s ``live``, its ``_is_live``) and the adoption roll-up. The retention
    worker's lineage walk (``registry_step``) and the workspace's hard delete still walk it, on purpose: they must
    reach a deleted project's rows. The row is kept, as the id's claim is (the workspace's own delete removes both).
    A registry that lacks the row is no error, and none is made (``attribute_exists``): False then, True when the
    row is there (marked now, or already)."""
    return _conditional_write(lambda: projects_table.update_item(
        Key=project_registry_key(project_id, workspace=workspace),
        UpdateExpression='SET deleted_at = if_not_exists(deleted_at, :now)',
        ConditionExpression='attribute_exists(pk)',
        ExpressionAttributeValues={':now': at},
    ))


def prototype_project_prefix(project_id: str, *, workspace: WorkspaceScope | None) -> str:
    """Every prototype object one project owns, and nothing another owns (under `ws/{ws}/` in a workspace).

    The trailing slash is load-bearing: `prototypes/proj_1` alone also matches
    `prototypes/proj_10/...`. Pinned to `prototype_s3_key` by a lockstep test.
    """
    return scoped_object_key(workspace, f'prototypes/{project_id}/')


def product_docs_project_prefix(project_id: str, *, workspace: WorkspaceScope | None) -> str:
    """Every product-doc object (raw upload and extracted text) one project owns (under `ws/{ws}/` in a workspace).

    Trailing slash for the same reason as `prototype_project_prefix`. Pinned to
    product_context / product_doc_extractor's key builders by a lockstep test.
    """
    return scoped_object_key(workspace, f'projects/{project_id}/product_docs/')


@tracer.capture_method
def _delete_project_job_rows(project_id: str, *, workspace: WorkspaceScope | None) -> None:
    """Remove every job row this project owns, page by page.

    Jobs live in their OWN table, so the partition sweep never reached them: a
    deleted project's rows sat there until their TTL, and a recreated project id
    showed a stranger's job history. Absent JOBS_TABLE is logged, not fatal — the
    rest of the lifecycle still has to run. ``workspace``'s rows (since 3h-S4 part 2): a workspace's project keeps
    its jobs under ``WS#{ws}#PROJECT#{id}`` in voc-jobs (shared/jobs.py, since 3h-S8), the deployment's under
    ``PROJECT#{id}``.
    """
    jobs_table = get_jobs_table()
    if jobs_table is None:
        logger.warning(
            'JOBS_TABLE is not configured; project job rows were not deleted',
            extra={'project_id': project_id},
        )
        return
    query: dict[str, Any] = {
        'KeyConditionExpression': Key('pk').eq(project_pk(project_id, workspace=workspace)),
        'ConsistentRead': True,
        'ProjectionExpression': 'pk, sk',
    }
    with jobs_table.batch_writer() as batch:
        for item in iter_query(jobs_table, query):
            pk, sk = item.get('pk'), item.get('sk')
            if isinstance(pk, str) and isinstance(sk, str):
                batch.delete_item(Key={'pk': pk, 'sk': sk})


@tracer.capture_method
def _delete_project_participant_links(participants: Any, project_id: str, *, workspace: WorkspaceScope | None) -> None:
    """The project's links to lists and people in voc-participants (since 7.558.00, TENETS.md D5): each linked
    list's or person's ``project_ids`` loses the project, then the link goes (shared/participants_lists.py
    ``delete_project_links``), the deployment's ``PROJECT#{id}`` partition or a workspace's
    ``WS#{ws}#PROJECT#{id}``. The lists and people stay. ``participants`` is the table ``delete_project`` required
    before its fence."""
    delete_project_links(participants, project_id, workspace=workspace)


def _report_failed_deletes(refused: int, project_id: str, what: str) -> None:
    """Log the S3 entries a delete refused; never raise.

    Partial failure is normal under throttling. The durable work has committed
    and the tombstone must still be finalized; a retried delete resumes from
    whatever is still there.
    """
    if refused:
        logger.warning(
            f'Some {what} could not be deleted; retry the delete',
            extra={'project_id': project_id, 'failed_object_count': refused},
        )


@tracer.capture_method
def _delete_objects_under_prefix(project_id: str, bucket: str, prefix: str) -> int:
    """Empty one S3 prefix a project owns: every version and delete marker (``shared.s3_versions``); how many S3
    refused.

    Lists the PREFIX rather than deriving keys from surviving rows, so an object
    whose row an earlier partial failure already removed is still found, and a
    retry resumes from what remains. Callers pass a prefix ending in `/`.
    """
    refused = delete_every_version(get_s3_client(), bucket, prefix)
    _report_failed_deletes(refused, project_id, f'objects under {prefix}')
    return refused


def _owned_avatar_keys(client: Any, bucket: str, project_id: str, persona_ids: list[str], *,
                       workspace: WorkspaceScope | None) -> list[str]:
    """The avatar keys of these personas whose stamped owner IS this project.

    The `avatars/` keys carry no project and persona ids are not globally unique,
    so an id alone does not say whose object it is. Both layouts are covered: the
    legacy flat `avatars/{id}.{ext}` and every image under `avatars/{id}/`. An
    object that cannot answer (absent, or written before the owner stamp) is left
    alone: the other reading of "cannot tell" is deleting a surviving project's
    avatar. One whose HEAD the bucket refused (403: the role may not read there, a
    grant missing; a workspace's ``ws/{ws}/avatars/`` is granted since 3h-S6) is left
    alone too, and counted and logged (since 3h-S4 part 2), so it is not kept in silence.
    """
    owned: list[str] = []
    foreign = refused = 0
    for persona_id in persona_ids:
        for key in persona_avatar_keys(client, bucket, persona_id, workspace=workspace):
            owner, head_refused = read_avatar_owner(client, bucket, key)
            if owner == project_id:
                owned.append(key)
            elif owner is not None:
                foreign += 1
            elif head_refused:
                refused += 1
    if foreign:
        logger.warning(
            'Some avatar objects are owned by another project and were kept',
            extra={'project_id': project_id, 'foreign_object_count': foreign},
        )
    if refused:
        logger.warning(
            'Some avatar objects could not be read (access denied) and were kept',
            extra={'project_id': project_id, 'refused_object_count': refused},
        )
    return owned


@tracer.capture_method
def _delete_project_avatar_objects(project_id: str, bucket: str, persona_ids: list[str], *,
                                   workspace: WorkspaceScope | None) -> int:
    """Remove the avatar objects of this project's personas — only those it owns, every version — under
    ``workspace``'s avatar prefix (the deployment's ``avatars/``, a workspace's ``ws/{ws}/avatars/``); how many S3
    refused."""
    if not persona_ids:
        return 0
    client = get_s3_client()
    owned = _owned_avatar_keys(client, bucket, project_id, persona_ids, workspace=workspace)
    if not owned:
        return 0
    refused = delete_every_version_of_keys(client, bucket, owned)
    _report_failed_deletes(refused, project_id, 'persona avatars')
    return refused


def _persona_id_from_sort_key(sk: str) -> str | None:
    """The persona id an exact `PERSONA#{id}` sort key names, else None.

    Exact shape rather than a bare prefix strip, so a future `PERSONA#{id}#...`
    sub-row cannot yield a bogus id that buys HEADs for keys that cannot exist.
    """
    persona_id = sk.removeprefix('PERSONA#')
    if persona_id == sk or not persona_id or '#' in persona_id:
        return None
    return persona_id


def sweep_project_objects(project_id: str, persona_ids: list[str], *,
                          workspace: WorkspaceScope | None) -> dict[str, int]:
    """Every S3 object the project owns: prototypes, product docs, its own avatars (under ``ws/{ws}/`` for a
    workspace's project, since 3h-S4 part 2; the deployment's prefixes otherwise); how many of each S3 refused
    (8.00.00, G100: the delete records them and retries on the twin, shared/project_object_retry.py, which calls this
    again).

    The raw-data bucket has no lifecycle expiration, so an object missed here is
    billed forever and stays reachable through any signed URL until it expires.
    Ported from PR #407 (perrozzi).
    """
    bucket = os.environ.get('RAW_DATA_BUCKET', '')
    if not bucket:
        logger.warning(
            'RAW_DATA_BUCKET is not configured; project objects were not deleted',
            extra={'project_id': project_id},
        )
        return {}
    return {
        'prototypes': _delete_objects_under_prefix(project_id, bucket,
                                                   prototype_project_prefix(project_id, workspace=workspace)),
        'product_docs': _delete_objects_under_prefix(project_id, bucket,
                                                     product_docs_project_prefix(project_id, workspace=workspace)),
        'avatars': _delete_project_avatar_objects(project_id, bucket, persona_ids, workspace=workspace),
    }


def _commented_series_ids(project_id: str, project_key: str) -> set[str]:
    """The series ids of the project's PR/FAQs and PRDs (its partition, projected to what names a series)."""
    query = {'KeyConditionExpression': Key('pk').eq(project_key), 'ConsistentRead': True,
             'ProjectionExpression': 'sk, document_type, base_title, title'}
    found = set()
    for item in _paginated_items(query):
        if managed_document_type(item) in document_series.COMMENTABLE_TYPES:
            found.add(document_series.series_of(project_id, item)['series_id'])
    return found


def _delete_project_review_links(project_id: str, project_key: str, actor: Mapping[str, str] | None, *,
                                  workspace: WorkspaceScope | None) -> None:
    """The deployment project's review data: every review link, deleted (shared/document_share.py
    ``delete_deployment_link``), each recorded BEFORE its delete as a ``review_link`` delete naming the project and the
    link (``record_delete_once``: one row per link however often the delete is retried, and a record that cannot be
    written stops the delete while the link can still be found); then, since 7.200.00 (TENETS.md D5), the comment
    threads of every series the project's documents name or the series registry lists for it, each series recorded
    once, its comment partition, then its registry row last (shared/comment_series_delete.py).

    A workspace's project (since 3h-S4 part 2) the same way in its workspace: the links its workspace's registry or its
    series' pointers name (``workspace_project_links``), each recorded first, its record naming the workspace, then
    deleted (``delete_workspace_link``: its routing row released first); then each series its documents name or its
    own partition lists (``workspace_series_ids``), recorded, its comment partition, its listing row last
    (``delete_workspace_series``), before the partition sweep that would take the list with it."""
    series_ids = _commented_series_ids(project_id, project_key)
    if workspace is not None:
        for link in document_share.workspace_project_links(projects_table, project_id, workspace=workspace,
                                                           series_ids=series_ids):
            record_delete_once(projects_table, kind='review_link', record_id=link.digest,
                               target=delete_target(workspace, **link.audit_target(project_id)), actor=actor)
            document_share.delete_workspace_link(projects_table, project_id, link, workspace=workspace)
        delete_workspace_series(projects_table, project_id,
                                series_ids | workspace_series_ids(projects_table, project_id, workspace=workspace),
                                workspace=workspace, actor=actor)
        return
    for link in document_share.deployment_project_links(projects_table, project_id, series_ids=series_ids):
        record_delete_once(projects_table, kind='review_link', record_id=link.digest,
                           target=link.audit_target(project_id), actor=actor)
        document_share.delete_deployment_link(projects_table, project_id, link)
    delete_deployment_series(projects_table, project_id,
                             series_ids | deployment_series_ids(projects_table, project_id), actor=actor)


#: The reason a finished delete's audit row says it was written late (7.199.00): its ``deleted_at`` is the delete's
#: own (the project's META), its ``recorded_at`` the retry's, and its ``actor`` the admin who retried, not the person
#: who deleted (unknown once the row was lost).
LATE_DELETE_RECORD_REASON = ('recorded on a retry: the delete finished without its record; the actor is the admin who '
                             'retried, not who deleted (unknown), and recorded_at is the retry')
#: The reason of a row a stopped delete gets when it is resumed without one (7.199.00): the actor is who resumed it,
#: who may not be who decided it (unknown once that run's row was not written).
RESUMED_DELETE_RECORD_REASON = ('recorded when a stopped delete was resumed without its record; the actor is who '
                                'resumed it, not necessarily who decided it (unknown)')


def _record_a_finished_delete(project_id: str, meta: Mapping[str, Any], actor: Mapping[str, str] | None, *,
                              workspace: WorkspaceScope | None) -> dict:
    """A retry of a delete that finished (``status: deleted``, ``meta``): the one missing audit row, and nothing else
    (``recorded`` True); nothing at all when the row is there (``recorded`` False), a concurrent retry's included (the
    row's key is deterministic, put only if absent), which the route answers with the project's 404. Reached by a
    deployment admin's retry of a finished delete (the gate refuses a deleted project to anyone else, and lets the
    project's own delete through to here), and since 7.201.00 by any run of the delete that another run finished
    between its read of META and its fence (``_start_project_deletion``): its row is the finishing run's, written at
    the decision, so that run writes nothing. The lookup and the late row are shared.project_delete_record's (the
    audit backfill writes the same row, scripts/projects/backfill_project_delete_audit.py).

    A workspace's (since 3h-S4 part 2): its row is the workspace's own (``project#{ws}#{id}``, its target naming the
    workspace), looked for by that key alone (``record_missing_workspace_project_delete``). The gate answers a
    workspace's deleted project with its 404 to every member, so only the race above reaches here in a workspace."""
    if workspace is None:
        recorded = record_missing_project_delete(projects_table, project_id, meta, actor=actor,
                                                 reason=LATE_DELETE_RECORD_REASON)
    else:
        recorded = record_missing_workspace_project_delete(projects_table, project_id, meta, workspace=workspace,
                                                           actor=actor, reason=LATE_DELETE_RECORD_REASON)
    if recorded:
        logger.info('Recorded a finished project delete that had no audit row', extra={'project_id': project_id})
    return {'success': True, 'recorded': recorded}


@tracer.capture_method
def delete_project(project_id: str, *, workspace: WorkspaceScope | None,
                   actor: Mapping[str, str] | None = None, source: object = None) -> dict:
    """Retain a tombstone while deleting every project-owned artifact of ``workspace``'s project (None: the
    deployment's).

    The project's S3 objects (prototypes, product docs, and the avatars it owns;
    every version) first, then the project partition, the version partition and
    the job rows in their own table. Its links to lists and people in
    voc-participants go after its review links (``_delete_project_participant_links``,
    since 7.558.00). The fence goes down first; every sweep then
    deletes only what it still finds, so a retry resumes after a partial failure.
    The tombstoned META is the project's own delete record; an ``AUDIT#delete``
    row (``shared.delete_audit``) also records who decided it: since 7.199.00
    one row (``project#{id}``), written right after the fence and before any
    sweep, so a delete that cannot write it deletes nothing and one that stops
    later keeps the first attempt's actor. The project's review links go next,
    each with its own audit row (``_delete_project_review_links``), then, since
    7.200.00, its comment threads, recorded per series with their registry row
    last (``shared.comment_series_delete``). A finished delete (``status: deleted``) is never reopened: its
    retry writes only a lost audit row (``_record_a_finished_delete``).

    In a workspace (since 3h-S4 part 2) every step acts on that workspace's keys and nothing of the deployment's: its
    ``META`` and fence, its review links and comment threads (``_delete_project_review_links``), its partition, its
    ``ws/{ws}/`` objects, its version partition and its job rows; each ``AUDIT#delete`` row names the workspace
    (``delete_target``), the project's keyed with it (``project_record_id``: ``project#{ws}#{id}``), in the
    deployment's audit partition as every workspace delete's row is. Its voice sessions' rows (``VOICE#{session}``,
    since 7.295.00 naming their workspace) go with its pointers, each only while it names this workspace and this
    project (``_delete_workspace_session_rows``): a deployment's or another workspace's row stays.
    The id's claim (``PROJECT_ID#{id}``) and the workspace's registry row
    (``WS#{ws}#PROJECT_IDS``) are kept with the tombstone, as the deployment's registry row is, the registry row
    marked ``deleted_at`` at the fence (``_mark_registry_row_deleted``): the id stays the workspace's, so no other
    project takes it, the export and the adoption roll-up skip the project from the mark on (the retention worker's
    lineage walk and the hard delete still walk it, on purpose), and the workspace's own delete still finds it and
    releases both (shared/project_keys.py ``project_partitions``).
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    # Required before the fence (7.558.00, fail-closed): a delete that cannot remove the project's links deletes
    # nothing, rather than finishing ``deleted`` (never reopened) with its links left behind.
    participants = configured_table(get_participants_table(), 'Participants')

    project_key = project_pk(project_id, workspace=workspace)
    meta_key = project_meta_key(project_id, workspace=workspace)
    # Read for ``resumed`` below (a delete begun before this run); whether the delete is finished is the fence's answer.
    meta = projects_table.get_item(Key=meta_key, ConsistentRead=True).get('Item') or {}
    now = now_iso()
    if finished := _start_project_deletion(project_id, meta_key, now):
        # A finished delete (7.199.00), found by the fence (7.201.00: one path, whether it was finished before this run
        # read META or another run finished it since): only its audit row, if that was lost; never reopened.
        return _record_a_finished_delete(project_id, finished, actor, workspace=workspace)
    marked = False
    if workspace is not None:
        # The registry's mark with the fence, before any sweep: from here the export skips the project. Its time is
        # the delete's start as META keeps it (the fence's ``if_not_exists``): a resumed delete's first run's, or,
        # when two first runs race, the run whose fence landed first, so META is read again after the fence.
        fenced = projects_table.get_item(Key=meta_key, ConsistentRead=True).get('Item') or {}
        marked = _mark_registry_row_deleted(project_id, fenced.get(PROJECT_DELETION_ATTRIBUTE) or now,
                                            workspace=workspace)
    # The audit row at the decision (7.199.00): after the fence, before any sweep, once only (``record_delete_once``,
    # a deterministic key). A delete that cannot write it stops with nothing deleted; one that stops later has its
    # row while META says ``deleting``, and its retry finishes it without a second row, the first actor kept.
    # A delete that had begun before this run (its fence's mark, as ``is_project_tombstone`` reads it) and has no row
    # yet (stopped before 7.199.00, or its row's write failed) gets it now: the actor is who resumed it, the time the
    # delete's own start with ``recorded_at`` now; a row already there is kept as it is. A second first delete racing
    # the first one may read its fence and be labelled so too: over-cautious, never false.
    resumed = PROJECT_DELETION_ATTRIBUTE in meta
    began = finish_time(meta, PROJECT_DELETION_ATTRIBUTE) if resumed else None
    try:
        record_delete_once(projects_table, kind='project',
                           record_id=project_record_id(project_id, workspace=workspace),
                           target=delete_target(workspace, project_id=project_id),
                           actor=actor, reason=RESUMED_DELETE_RECORD_REASON if resumed else None,
                           deleted_at=(now_iso(began) if began else UNKNOWN_DELETE_TIME) if resumed else None)
    except Exception:
        if marked and workspace is not None:
            # The mark is down: the project is hidden from the export and the adoption roll-up, and nothing is
            # deleted or recorded until a retry (which writes the row with the resumed reason). Said, so an
            # operator sees the state. (A project with no registry row is hidden from nothing: the error alone.)
            logger.exception('A workspace project delete marked its registry row but could not write its audit row: '
                             'the project is hidden until the delete is retried',
                             extra={'project_id': project_id, 'workspace_id': workspace.ws})
        raise
    # The review links before any other sweep: a link outliving its project would still take a reviewer's reply into
    # the deleted series. Each link's audit row first, then its rows; then the series' comment threads (7.200.00),
    # before the documents that name a series go with the partition below.
    _delete_project_review_links(project_id, project_key, actor, workspace=workspace)
    # Its links to lists and people in voc-participants (7.558.00): before ``deleted``, so a stopped delete's retry
    # reads them again.
    _delete_project_participant_links(participants, project_id, workspace=workspace)

    # Keep tombstoned META forever. Guarded writers either committed before the
    # fence (and are visible to these strongly consistent scans) or fail after
    # it; retries repeat every idempotent sweep. Avatar keys carry no project, so
    # their persona ids are read from the partition's keys (one read) before its rows go.
    keys = [key for key in _iter_partition_keys(project_key) if key != meta_key]
    persona_ids = [persona_id for key in keys if (persona_id := _persona_id_from_sort_key(key['sk'])) is not None]
    # The objects BEFORE the rows (7.48.00): a delete stopped in between leaves a product document's record without
    # its objects, which an erasure by email lists as not checked, never its extracted text without a record, which
    # no erasure would list. An object S3 refuses to delete is logged and the delete still finishes (``deleted``); the
    # erasure lists a deleted project's product documents folder as not checked, since objects may outlive it. Since
    # 8.00.00 (G100) what S3 refused is recorded on META and retried on the twin (shared/project_object_retry.py;
    # ``source``: the request's resolved membership, which names a workspace project's workspace in that event).
    refused = sweep_project_objects(project_id, persona_ids, workspace=workspace)
    project_object_retry.after_sweep(projects_table, project_id, persona_ids, refused, workspace=workspace,
                                     source=source)

    # A voice session's own row (VOICE#<session>, 7.69.00) goes with the project's pointer to it; its scratch files
    # expire by themselves within 2 days (shared/voice_sessions.py). A workspace's (7.295.00) goes only while it
    # names this workspace and this project, first, one conditional delete each: never a deployment's or another's.
    if workspace is None:
        sessions = session_keys_of_pointers(keys)
    else:
        _delete_workspace_session_rows(project_id, keys, workspace=workspace)
        sessions = []
    with projects_table.batch_writer() as batch:
        for key in [*keys, *sessions]:
            batch.delete_item(Key=key)

    with projects_table.batch_writer() as batch:
        for key in _iter_partition_keys(version_partition_key(project_id, workspace=workspace)):
            batch.delete_item(Key=key)

    _delete_project_job_rows(project_id, workspace=workspace)

    projects_table.update_item(
        Key=meta_key,
        UpdateExpression=(
            'SET #status = :deleted, deleted_at = if_not_exists(deleted_at, :now)'
        ),
        ConditionExpression='attribute_exists(#deleting)',
        ExpressionAttributeNames={
            '#deleting': PROJECT_DELETION_ATTRIBUTE,
            '#status': 'status',
        },
        ExpressionAttributeValues={
            ':deleted': 'deleted',
            ':now': now,
        },
    )
    return {'success': True}


def _is_oversized_input_error(exc: Exception) -> bool:
    """True when a Bedrock failure looks like "the prompt was too long".

    Bedrock signals this as a ValidationException whose message mentions the
    input length or the token limit. Matched on the message because there is no
    distinct error code for it, and kept deliberately narrow so an unrelated
    ValidationException still gets the generic message.
    """
    if not isinstance(exc, ClientError):
        return False
    error = exc.response.get('Error', {})
    if error.get('Code') != 'ValidationException':
        return False
    message = str(error.get('Message', '')).lower()  # pragma: no mutate  the default is only searched for the phrases below; any phrase-free default behaves identically
    return any(
        phrase in message
        for phrase in ('too long', 'too many tokens', 'input is too', 'context window',
                       'maximum context', 'exceeds the maximum')
    )


PersonaProgress = Callable[[int, str], None]


@dataclass(frozen=True)
class _PersonaCorpus:
    """The feedback one persona generation reads, and the caps that shaped it."""

    items: list[dict]
    context: str
    stats: str
    context_budget: int
    fetch_limit: int
    fetch_limit_reached: bool
    corpus_chars: int
    char_cap_applied: bool


def _persona_progress_reporter(progress_callback: Callable[[int, str], object] | None) -> PersonaProgress:
    """A progress hook that logs each update; a failing callback never breaks generation."""
    def update_progress(progress: int, step: str) -> None:
        """Update progress if callback provided."""
        logger.info(f"[PERSONA] Progress update: {progress}% - step: {step}")
        if progress_callback:
            try:
                progress_callback(progress, step)
                logger.info("[PERSONA] Progress callback succeeded")
            except Exception:
                logger.exception("[PERSONA] Progress callback failed")

    return update_progress


def _fetch_persona_feedback(filters: dict, fetch_limit: int, *, workspace: WorkspaceScope | None) -> list[dict]:
    """The feedback matching ``filters`` in ``workspace`` (at most ``fetch_limit``); 400 when there is none."""
    try:
        feedback_items = get_feedback_context(filters, limit=fetch_limit, workspace=workspace)
    except Exception:
        logger.exception("[PERSONA] Failed to fetch feedback")
        raise
    logger.info(f"[PERSONA] Fetched {len(feedback_items) if feedback_items else 0} feedback items")
    if not feedback_items:
        logger.warning("[PERSONA] No feedback data found for filters")
        raise ValidationError(PERSONA_NO_FEEDBACK_MESSAGE)
    return feedback_items


PERSONA_NO_FEEDBACK_MESSAGE = 'No feedback data found for the given filters'

def ensure_persona_feedback(filters: dict, *, workspace: WorkspaceScope | None) -> None:
    """Synchronous pre-check for ``POST /projects/{id}/personas/generate`` (F1).

    The SAME window, filters, category scope and workspace (the request's, 3h-S8 part 5) the persona job reads,
    stopping at the first match (``feedback_exists``: never the whole sampled pool), so
    the route answers 400 with the job's own message before a job row exists or
    the generator is invoked. The job keeps its check: feedback can vanish
    between the two reads, and a replayed invoke never passes here.
    """
    if not feedback_exists(filters, workspace=workspace):
        logger.warning("[PERSONA] No feedback data found for filters")
        raise ValidationError(PERSONA_NO_FEEDBACK_MESSAGE)


RESEARCH_NO_FEEDBACK_MESSAGE = (
    'No feedback data found matching the filters. Try adjusting your filter criteria.'
)


def ensure_research_feedback(research_config: dict, *, workspace: WorkspaceScope | None) -> None:
    """Synchronous pre-check for ``POST /projects/{id}/research`` (F1).

    Reads with exactly the filters the Step Functions research step builds from
    the same config (``research/research_step_handler.py``: sources, categories,
    sentiments, days, date_basis and the captured category scope), in ``workspace`` (the request's, which the run's
    steps read in, 3h-S8 part 5), stopping at the first match. That step fails the whole execution on an empty read,
    so the route answers 400 first with the message the synchronous fallback already uses.
    """
    filters = {
        'sources': research_config.get('sources', []),
        'categories': research_config.get('categories', []),
        'sentiments': research_config.get('sentiments', []),
        'days': research_config.get('days', RESEARCH_FEEDBACK_DAYS),
        'date_basis': validate_date_basis(research_config.get('date_basis')),
        category_access.SCOPE_CONFIG_KEY: research_config.get(category_access.SCOPE_CONFIG_KEY),
    }
    if not feedback_exists(filters, workspace=workspace):
        logger.warning("[RESEARCH] No feedback data found for filters")
        raise ValidationError(RESEARCH_NO_FEEDBACK_MESSAGE)


def _selected(items: Iterable[Mapping[str, Any]], prefixes: tuple[str, ...], id_key: str, selected: object) -> bool:
    """Whether ``items`` hold an artifact of ``prefixes`` the request reads: one of ``selected`` when it names any,
    else any (the generator's ``_persona_context`` and ``_selected_reference_docs``)."""
    chosen = {str(i) for i in selected} if isinstance(selected, list) else set()
    return any(str(item.get('sk', '')).startswith(prefixes) and (not chosen or str(item.get(id_key)) in chosen)
               for item in items)


def document_has_other_evidence(doc_config: Mapping[str, Any], project_items: Iterable[Mapping[str, Any]]) -> bool:
    """Whether a PR/FAQ or a PRD has evidence beside the feedback that its job will read: a persona the request reads
    (``personas`` on), a reference document it reads (``documents`` or ``research`` on), or the board requests it asks
    for (``feature_requests`` on: the scope's boards, which the projects API does not read, so asking counts here and
    the document job's own check refuses a document nothing grounds, jobs/document_generator/handler.py
    ``_grounded_in_nothing``).
    ``project_items`` are the project's artifact keys (``sk``, ``document_id``, ``persona_id``), as the methodology
    forecast reads them."""
    data_sources = doc_config.get('data_sources')
    sources = data_sources if isinstance(data_sources, Mapping) else {}
    items = list(project_items)
    personas = bool(sources.get('personas')) and _selected(
        items, ('PERSONA#',), 'persona_id', doc_config.get('selected_persona_ids'))
    documents = bool(sources.get('documents') or sources.get('research')) and _selected(
        items, REFERENCE_DOCUMENT_PREFIXES, 'document_id', doc_config.get('selected_document_ids'))
    return personas or documents or bool(sources.get(DATA_SOURCE_KEY))


def ensure_document_feedback(doc_config: Mapping[str, Any], project_items: Iterable[Mapping[str, Any]], *,
                             workspace: WorkspaceScope | None) -> None:
    """Synchronous pre-check for a PR/FAQ or a PRD with the feedback as its only evidence (7.616.00, P3-1's follow-up).

    The document job never refused an empty read: it wrote its document from no review at all, the brief-only document
    the owner's P3-1 ruling refuses. So when ``data_sources`` keeps the feedback on (its default) and the job would read
    nothing else (:func:`document_has_other_evidence`: a persona or a reference document present, not only asked for),
    the route reads with exactly the filters the job reads (both from shared/document_feedback.py
    ``document_feedback_filters``: ``feedback_sources``, ``feedback_categories``, ``days``, ``date_basis`` and the
    captured category scope), in
    ``workspace``, stopping at the first match (``feedback_exists``: never the whole sampled pool; a read it could not
    finish counts as a match, as for personas and research), and answers 400 with the import to make before a job row
    exists or the generator is invoked. A document with other evidence, or with the feedback off, is not read here.
    ``days`` is the window the route stored (``validate_days``, as research's; Pursue stores its integer
    ``PURSUE_FEEDBACK_DAYS``), and the job bounds it the same way, so the read and the job read one.
    """
    data_sources = doc_config.get('data_sources')
    sources = data_sources if isinstance(data_sources, Mapping) else {}
    if sources.get('feedback', True) is False or document_has_other_evidence(doc_config, project_items):
        return
    if not feedback_exists(document_feedback_filters(doc_config), workspace=workspace):
        logger.warning("[DOCUMENT] No feedback data found for filters")
        raise ValidationError(methodology.DOCUMENT_NO_FEEDBACK_MESSAGE)


def _format_persona_feedback(feedback_items: list[dict], *, workspace: WorkspaceScope | None) -> tuple[str, str]:
    """(LLM-formatted feedback context, statistics block) for the persona prompts, with ``workspace``'s category and
    source names."""
    try:
        labels = load_prompt_labels(workspace=workspace)
        feedback_context = format_feedback_for_llm(feedback_items, labels)
        feedback_stats = get_feedback_statistics(feedback_items, labels)
    except Exception:
        logger.exception("[PERSONA] Failed to format feedback")
        raise
    logger.info(f"[PERSONA] Formatted context: {len(feedback_context)} chars")
    logger.info(f"[PERSONA] Stats: {feedback_stats}")
    return feedback_context, feedback_stats


def _load_persona_corpus(filters: dict, update_progress: PersonaProgress, *,
                         workspace: WorkspaceScope | None) -> _PersonaCorpus:
    """Steps 1-2: fetch ``workspace``'s feedback, format it, and trim it to the model's budget."""
    logger.info("[PERSONA] Step 1/5: Fetching feedback data...")
    update_progress(5, 'fetching_feedback')

    # Resolve the character budget and the fetch limit TOGETHER, before the
    # fetch, so both follow the model actually resolved for this surface. Sizing
    # the fetch from the import-time default and then trimming to a narrower
    # runtime budget is how the two drift back apart.
    context_budget, fetch_limit = persona_context_budget()
    logger.info(
        f"[PERSONA] Context budget: {context_budget} chars, fetch limit: {fetch_limit} items"
    )

    feedback_items = _fetch_persona_feedback(filters, fetch_limit, workspace=workspace)

    logger.info("[PERSONA] Step 2/5: Formatting feedback data for LLM...")
    update_progress(10, 'formatting_data')
    feedback_context, feedback_stats = _format_persona_feedback(feedback_items, workspace=workspace)

    # The fetch limit is a cap in its own right, and the one that bounds a large
    # project: filters matching thousands of records yield exactly fetch_limit of
    # them, with the rest never read. That loss is invisible to the truncation
    # signal below (which compares what reached the model against what was
    # FETCHED), so report it separately rather than letting "N of N items" imply
    # N was the whole corpus.
    fetch_limit_reached = len(feedback_items) >= fetch_limit
    if fetch_limit_reached:
        logger.info(
            "[PERSONA] Fetch limit reached — more feedback may match the filters "
            "than one generation reads",
            extra={'fetch_limit': fetch_limit, 'items_fetched': len(feedback_items)},
        )

    # Trim on a record boundary so the model never receives half a review, and
    # so the survivors can be counted rather than estimated.
    corpus_chars = len(feedback_context)
    feedback_context, _, char_cap_applied = truncate_feedback_context(
        feedback_context, context_budget
    )
    if char_cap_applied:
        logger.warning(
            "[PERSONA] Corpus exceeded the input budget and was trimmed",
            extra={
                'max_chars': context_budget,
                'actual_chars': corpus_chars,
                'items_fetched': len(feedback_items),
            },
        )
    return _PersonaCorpus(
        items=feedback_items, context=feedback_context, stats=feedback_stats,
        context_budget=context_budget, fetch_limit=fetch_limit,
        fetch_limit_reached=fetch_limit_reached, corpus_chars=corpus_chars,
        char_cap_applied=char_cap_applied,
    )


def _build_persona_chain(
    corpus: _PersonaCorpus, filters: dict, persona_count: int, avoid_names: list[str],
    kept_section: str = '',
) -> list[dict]:
    """Step 3: the chain steps, built from the external prompt files.

    ``avoid_names`` (the project's current persona names) is appended to the
    synthesis step, so a regeneration does not hand back the same names (#240).
    ``kept_section`` (additive mode only, ``shared.persona_overlap``) describes the
    personas the project keeps, so the new ones are distinct archetypes (#353).
    """
    try:
        chain_steps = get_persona_generation_steps(
            persona_count=persona_count,
            feedback_stats=corpus.stats,
            feedback_context=corpus.context,
            custom_instructions=filters.get('custom_instructions', ''),
            response_language=filters.get('response_language'),
            sample_chars=corpus.context_budget,
        )
    except Exception:
        logger.exception("[PERSONA] Failed to build chain steps")
        raise
    logger.info(f"[PERSONA] Built {len(chain_steps)} chain steps")
    section = _avoid_names_section(avoid_names) + kept_section
    return [
        {**step, 'user': step.get('user', '') + section}
        if section and step.get('step_name') == PERSONA_SYNTHESIS_STEP else step
        for step in chain_steps
    ]


# Bounds on the names-to-avoid list (#240): the newest names only, each cut to a
# plausible name length, so a project regenerated many times cannot grow the
# synthesis prompt without limit.
MAX_AVOID_PERSONA_NAMES = 30
MAX_AVOID_NAME_CHARS = 60


def _existing_persona_names(project_id: str, *, workspace: WorkspaceScope | None) -> list[str]:
    """``workspace``'s project's current persona names, newest last, de-duplicated and bounded.

    Read BEFORE generation clears them (replace semantics), which is the only
    moment they exist. Best effort: a failed read just means no avoid list.
    """
    try:
        items = projects_table.query(
            KeyConditionExpression=Key('pk').eq(project_pk(project_id, workspace=workspace))
            & Key('sk').begins_with('PERSONA#'),
            ProjectionExpression='#name',
            ExpressionAttributeNames={'#name': 'name'},
        ).get('Items', [])
    except Exception:
        logger.exception("[PERSONA] Could not read existing persona names (continuing)")
        return []
    return _bounded_avoid_names(item.get('name') for item in items)


def _bounded_avoid_names(names: Iterable[object]) -> list[str]:
    """Persona names (oldest first) as the names-to-avoid list: one line each, de-duplicated, the newest only."""
    unique: dict[str, None] = {}
    for value in names:
        name = _one_line_name(value)
        if name:
            unique[name] = None  # pragma: no mutate  the dict is an ordered set; its values are never read
    return list(unique)[-MAX_AVOID_PERSONA_NAMES:]


def _is_additive(filters: dict) -> bool:
    """Add mode (#353): only a literal ``True`` keeps the project's personas (the route validates the bool)."""
    return filters.get('keep_existing_personas') is True


def _avoid_names(project_id: str, filters: dict, kept: persona_overlap.ExistingPersonas, *,
                 workspace: WorkspaceScope | None) -> list[str]:
    """The names-to-avoid list of ``workspace``'s project. Add mode takes it from the kept-personas read (one query,
    #353)."""
    if _is_additive(filters):
        return _bounded_avoid_names(kept.names)
    return _existing_persona_names(project_id, workspace=workspace)


def _one_line_name(value: object) -> str:
    """A stored persona name as one bounded line ('' for a non-string)."""
    if not isinstance(value, str):
        return ''
    return ' '.join(value.split())[:MAX_AVOID_NAME_CHARS]


def _avoid_names_section(names: list[str]) -> str:
    """The synthesis-prompt block listing names not to reuse ('' when none).

    Rendered as a JSON list with any DATA-block tag defanged: names are
    user-editable, so they are quoted data, never free prompt text.
    """
    if not names:
        return ''
    listed = neutralise_tags(json.dumps(names, ensure_ascii=False))
    return (
        '\n\n## NAMES ALREADY USED IN THIS PROJECT\n'
        'These personas exist from an earlier generation. Give every new persona a '
        'different full name, and do not reuse any of these first names or surnames:\n'
        f'{listed}\n'
    )


def _items_reaching_synthesis(chain_steps: list[dict], corpus: _PersonaCorpus) -> tuple[int, bool]:
    """(items the persona-writing step sees, whether that is fewer than were fetched).

    Counted off the built prompt. Every cap between DynamoDB and the model is
    baked into this number — the fetch limit, the budget, and the
    {feedback_sample} slot the synthesis step reads. Reporting the fetched count
    instead would claim a full corpus while a narrower downstream cap had quietly
    discarded most of it, which is the exact blindness #231 is about.
    """
    feedback_items_used = count_persona_sample_records(chain_steps)
    context_truncated = feedback_items_used < len(corpus.items)
    if context_truncated:
        logger.warning(
            "[PERSONA] Personas synthesised from fewer items than were fetched",
            extra={
                'items_fetched': len(corpus.items),
                'items_used': feedback_items_used,
                'corpus_chars': corpus.corpus_chars,
                'budget_chars': corpus.context_budget,
                'char_cap_applied': corpus.char_cap_applied,
            },
        )
    return feedback_items_used, context_truncated


PERSONA_PLAN_STEP = 'persona_plan'
# Parallel persona-writing calls in one generation. Each call carries the whole
# analysis plus the feedback sample, so four keeps a generation of up to eight
# personas inside the Bedrock tokens-per-minute quota a single deployment usually
# has, while still cutting the wall clock against one sequential call per persona.
PERSONA_WRITE_MAX_CONCURRENCY = 4
# One persona call is tried this many times (the first try and one retry) before
# that persona is dropped and counted; the plan call gets the same allowance.
PERSONA_CALL_ATTEMPTS = 2
# Progress band the persona-writing calls report into (monotonic: each finished
# persona moves it forward, between the plan step and saving).
PERSONA_WRITE_PROGRESS_START = 45
PERSONA_WRITE_PROGRESS_END = 78
# A plan field (archetype, segment, evidence) is model output that every persona
# call repeats; cut each one so a runaway plan cannot grow N prompts.
MAX_PLAN_FIELD_CHARS = 400
# A persona object must carry at least one of these sections; anything else
# (a refusal object, an error object) is treated as a failed parse.
_PERSONA_SECTION_KEYS = (
    'tagline', 'identity', 'goals_motivations', 'pain_points', 'behaviors',
    'context_environment', 'quotes', 'scenario',
)


def _chain_step(chain_steps: list[dict], step_name: str) -> dict:
    """The built step named ``step_name``, located BY NAME (never by position).

    The step list is built in shared/prompts.py; reading by name keeps this file
    correct if that list ever gains or reorders a step.
    """
    for step in chain_steps:
        if step.get('step_name') == step_name:
            return step
    built = [step.get('step_name') for step in chain_steps]
    raise ServiceError(f"persona chain has no '{step_name}' step (built: {built})")


def _run_persona_step(step: dict, user: str | None = None) -> ConverseResult:
    """One persona-chain call on the persona surface (``user`` overrides the step's prompt).

    The model resolves through the per-surface picker; converse_detailed drops
    ``temperature`` for the models that reject it.
    """
    return converse_detailed(
        prompt=step.get('user', '') if user is None else user,
        system_prompt=step.get('system', ''),
        max_tokens=step.get('max_tokens', 4096),
        thinking_budget=step.get('thinking_budget', 0),
        surface=PERSONA_SURFACE,
        step_name=step.get('step_name', 'persona_step'),
    )


@dataclass(frozen=True)
class _PlannedPersona:
    """One persona the plan step assigned: who it is, the gender it was planned with, and which evidence it covers."""

    name: str
    archetype: str
    segment: str
    evidence: str
    gender: str | None = None


def _plan_text(value: object) -> str:
    """A plan field as one bounded line ('' for a non-string)."""
    if not isinstance(value, str):
        return ''
    return ' '.join(value.split())[:MAX_PLAN_FIELD_CHARS]


def _plan_entries(text: str, persona_count: int) -> list[_PlannedPersona]:
    """The plan's valid entries: a non-empty name, unique (case-insensitive), at most ``persona_count``."""
    parsed = _parse_persona_tiers(text)
    if parsed is None:
        return []
    entries: list[_PlannedPersona] = []
    seen: set[str] = set()
    for raw in parsed.personas:
        name = _one_line_name(raw.get('name'))
        if not name or name.casefold() in seen:
            continue
        seen.add(name.casefold())
        entries.append(_PlannedPersona(
            name=name, archetype=_plan_text(raw.get('archetype')),
            segment=_plan_text(raw.get('segment')), evidence=_plan_text(raw.get('evidence')),
            gender=persona_gender(raw.get('gender')),
        ))
    return entries[:persona_count]


def _custom_section(filters: dict) -> str:
    """The user's extra instructions block, in the same form the chain templates use."""
    custom = filters.get('custom_instructions', '')
    return f"\n\n## ADDITIONAL INSTRUCTIONS:\n{custom}\n" if custom else ""


def _build_plan_step(
    analysis_text: str, filters: dict, persona_count: int, avoid_names: list[str],
    kept_section: str = '',
) -> dict:
    """The plan step from the prompt file, fed the analysis, the names to avoid and the kept personas."""
    step = build_chain_steps(PERSONA_GENERATION_PROMPTS, [PERSONA_PLAN_STEP], {
        'persona_count': persona_count,
        'previous': analysis_text,
        'custom_section': _custom_section(filters),
        'response_language': filters.get('response_language'),
    })[0]
    return {**step, 'user': step.get('user', '') + _avoid_names_section(avoid_names) + kept_section}


def _plan_personas(
    analysis_text: str, filters: dict, persona_count: int, avoid_names: list[str],
    kept_section: str = '',
) -> list[_PlannedPersona]:
    """One small call that names the N distinct personas; retried once when it does not parse.

    A call that raises on the last attempt propagates (the job then fails with
    its own message); a plan that never parses is a ServiceError.
    """
    plan_step = _build_plan_step(analysis_text, filters, persona_count, avoid_names, kept_section)
    for attempt in range(1, PERSONA_CALL_ATTEMPTS + 1):
        try:
            result = _run_persona_step(plan_step)
        except Exception:
            if attempt == PERSONA_CALL_ATTEMPTS:
                raise
            logger.exception(f"[PERSONA] Plan call failed (attempt {attempt}); retrying")
            continue
        planned = _plan_entries(result.text, persona_count)
        if planned:
            if len(planned) < persona_count:
                logger.warning(
                    f"[PERSONA] Plan named {len(planned)} of {persona_count} personas; writing those"
                )
            return planned
        logger.warning(f"[PERSONA] Plan output did not parse (attempt {attempt})")
    raise ServiceError('Failed to plan personas from LLM response')


def _assignment_section(entry: _PlannedPersona, planned: list[_PlannedPersona]) -> str:
    """The block telling one persona call which planned persona it writes, and who the others are.

    Plan values are model output grounded in user feedback, so they are quoted
    JSON with any DATA-block tag defanged, never free prompt text.
    """
    assigned = neutralise_tags(json.dumps({
        'name': entry.name, 'archetype': entry.archetype,
        'segment': entry.segment, 'evidence': entry.evidence,
        **({} if entry.gender is None else {'gender': entry.gender}),
    }, ensure_ascii=False))
    section = (
        '\n\n## YOUR PERSONA (from the plan)\n'
        'Write exactly this persona, under exactly this full name:\n'
        f'{assigned}\n'
    )
    others = [other.name for other in planned if other is not entry]
    if others:
        section += (
            '\n## THE OTHER PLANNED PERSONAS\n'
            'They are written separately. Keep this persona distinct from them: a different '
            'segment, different evidence and different quotes, and none of their names:\n'
            f'{neutralise_tags(json.dumps(others, ensure_ascii=False))}\n'
        )
    return section


def _persona_object(text: str) -> dict | None:
    """``text`` as ONE persona object (an object, or a one-persona array), else None."""
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None
    if isinstance(parsed, list):
        parsed = next((entry for entry in parsed if isinstance(entry, dict)), None)
    if not isinstance(parsed, dict) or not any(key in parsed for key in _PERSONA_SECTION_KEYS):
        return None
    return parsed


def _parse_single_persona(text: str) -> tuple[dict, str] | None:
    """(persona, tier) from one persona call: strict → fenced block → first balanced object."""
    strict = _persona_object(text.strip())
    if strict:
        return strict, 'strict'
    for block in _FENCED_BLOCK.findall(text):
        fenced = _persona_object(block.strip())
        if fenced:
            return fenced, 'fenced'
    start = text.find('{')
    if start < 0:
        return None
    # The string-aware bracket matcher works from any opening bracket: started on
    # '{' its depth returns to zero at that object's own closing brace.
    end = _scan_array(text, start).array_end
    balanced = _persona_object(text[start:end + 1]) if end is not None else None
    return (balanced, 'object') if balanced else None


@dataclass(frozen=True)
class _PersonaWrite:
    """The outcome of one planned persona's call(s).

    ``persona`` is None when every attempt failed; ``failure`` then says whether
    the last attempt raised (``'call'``, with ``error``) or did not parse
    (``'parse'``).
    """

    entry: _PlannedPersona
    persona: dict | None = None
    result: ConverseResult | None = None
    tier: str = ''
    failure: str = ''
    error: Exception | None = None


def _write_one_persona(
    synthesis_step: dict, analysis_text: str, entry: _PlannedPersona, planned: list[_PlannedPersona],
) -> _PersonaWrite:
    """Write one planned persona; retried once, never raises (runs on a worker thread).

    The stored name is the PLANNED name, so the set stays distinct even when a
    model drifts from its assignment; so is the planned gender, when the plan gave one. Metrics are not touched here: the caller
    counts outcomes on the main thread.
    """
    user = synthesis_step.get('user', '').replace('{previous}', analysis_text)
    user += _assignment_section(entry, planned)
    outcome = _PersonaWrite(entry, failure='call')
    for attempt in range(1, PERSONA_CALL_ATTEMPTS + 1):
        try:
            result = _run_persona_step(synthesis_step, user)
        except Exception as error:
            logger.exception(f"[PERSONA] Call for '{entry.name}' failed (attempt {attempt})")
            outcome = _PersonaWrite(entry, failure='call', error=error)
            continue
        parsed = _parse_single_persona(result.text)
        if parsed is not None:
            persona, tier = parsed
            planned_as = {'name': entry.name, **({} if entry.gender is None else {'gender': entry.gender})}
            return _PersonaWrite(entry, {**persona, **planned_as}, result, tier)
        logger.warning(f"[PERSONA] Output for '{entry.name}' did not parse (attempt {attempt})")
        outcome = _PersonaWrite(entry, failure='parse')
    return outcome


def _writing_progress(done: int, total: int) -> int:
    """Progress after ``done`` of ``total`` persona calls finished (monotonic in ``done``)."""
    span = PERSONA_WRITE_PROGRESS_END - PERSONA_WRITE_PROGRESS_START
    return PERSONA_WRITE_PROGRESS_START + span * done // max(total, 1)


def _write_personas(
    synthesis_step: dict, analysis_text: str, planned: list[_PlannedPersona],
    update_progress: PersonaProgress,
) -> list[_PersonaWrite]:
    """One call per planned persona, in parallel (bounded pool); outcomes in plan order.

    Progress is reported from this (main) thread as each call finishes, so it
    only moves forward. A worker that cannot be started counts as a failed call
    for that persona instead of discarding the rest.
    """
    logger.info(f"[PERSONA] Writing {len(planned)} persona(s), one call each...")
    outcomes: dict[int, _PersonaWrite] = {}
    with ThreadPoolExecutor(max_workers=min(len(planned), PERSONA_WRITE_MAX_CONCURRENCY)) as pool:
        futures = {}
        for index, entry in enumerate(planned):
            try:
                # in a copy of this thread's context: the call reads the job's workspace picks and is counted to it
                futures[pool.submit(copy_context().run, _write_one_persona, synthesis_step, analysis_text, entry,
                                    planned)] = index
            except RuntimeError as error:
                outcomes[index] = _PersonaWrite(entry, failure='call', error=error)
        for future in as_completed(futures):
            index = futures[future]
            try:
                outcomes[index] = future.result()
            except Exception as error:  # _write_one_persona catches its own; kept as a backstop
                logger.exception(f"[PERSONA] Worker for '{planned[index].name}' raised")
                outcomes[index] = _PersonaWrite(planned[index], failure='call', error=error)
            update_progress(_writing_progress(len(outcomes), len(planned)), 'writing_personas')
    return [outcomes[index] for index in range(len(planned))]


@dataclass(frozen=True)
class _PersonaBatch:
    """The personas that survived their calls, how each parsed, and how many were dropped."""

    personas: list[dict]
    tiers: list[str]
    dropped: int
    model_id: str


def _count_dropped_persona(outcome: _PersonaWrite) -> None:
    """Count one persona dropped after its retry (main thread only)."""
    if outcome.failure == 'parse':
        metrics.add_metric(name='PersonasDroppedAtParse', unit='Count', value=1)
    else:
        metrics.add_metric(name='PersonaCallFailed', unit='Count', value=1)
    logger.warning(
        f"[PERSONA] Dropped '{outcome.entry.name}' after {PERSONA_CALL_ATTEMPTS} attempts "
        f"({outcome.failure})"
    )


def _surviving_personas(outcomes: list[_PersonaWrite]) -> _PersonaBatch:
    """The batch to save; raises when no persona survived.

    With no survivor the last call error is re-raised, so an oversized-prompt
    ValidationException still reaches _persona_generation_failure and gets its
    own message; with only parse failures it is a ServiceError.
    """
    survivors = [outcome for outcome in outcomes if outcome.persona is not None]
    for outcome in outcomes:
        if outcome.persona is None:
            _count_dropped_persona(outcome)
    if not survivors:
        errors = [outcome.error for outcome in outcomes if outcome.error is not None]
        if errors:
            raise errors[-1]
        raise ServiceError('Failed to parse persona data from LLM response')
    return _PersonaBatch(
        personas=[outcome.persona for outcome in survivors if outcome.persona is not None],
        tiers=[outcome.tier for outcome in survivors],
        dropped=len(outcomes) - len(survivors),
        model_id=answering_model(survivors[0].result, PERSONA_SURFACE),
    )


@dataclass(frozen=True)
class _PersonaRun:
    """Everything the model calls of one generation produced."""

    analysis: ConverseResult
    planned: list[_PlannedPersona]
    batch: _PersonaBatch
    llm_time_ms: int


def _run_persona_calls(
    chain_steps: list[dict], filters: dict, persona_count: int, avoid_names: list[str],
    update_progress: PersonaProgress, kept_section: str = '',
) -> _PersonaRun:
    """Step 4: analysis → plan → one call per persona (in parallel). Progress only moves forward."""
    import time

    start = time.time()
    update_progress(20, 'analysing_feedback')
    analysis = _run_persona_step(_chain_step(chain_steps, PERSONA_KNOWLEDGE_STEP))
    update_progress(40, 'planning_personas')
    planned = _plan_personas(analysis.text, filters, persona_count, avoid_names, kept_section)
    update_progress(PERSONA_WRITE_PROGRESS_START, 'writing_personas')
    outcomes = _write_personas(
        _chain_step(chain_steps, PERSONA_SYNTHESIS_STEP), analysis.text, planned, update_progress,
    )
    batch = _surviving_personas(outcomes)
    return _PersonaRun(analysis, planned, batch, int((time.time() - start) * 1000))


@dataclass(frozen=True)
class _ParsedPersonas:
    """The objects recovered from a JSON-array answer (the persona plan), and how.

    ``tier`` names the parse that succeeded (strict, fenced, array, salvage);
    ``dropped`` counts top-level persona objects the salvage tier saw but could
    not decode (a trailing comma, an unterminated string, a truncated final
    object). Zero on every tier but salvage.
    """

    personas: list[dict]
    tier: str
    dropped: int = 0


_FENCED_BLOCK = re.compile(r'```(?:json)?\s*(.*?)```', re.DOTALL | re.IGNORECASE)
_ARRAY_OF_OBJECTS_START = re.compile(r'\[\s*\{')


def _persona_list(text: str) -> list[dict] | None:
    """``text`` as a JSON array of persona objects, or None if it is not one."""
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, list):
        return None
    personas = [entry for entry in parsed if isinstance(entry, dict)]
    return personas or None


@dataclass
class _TopLevelScan:
    """Where a JSON array's closing bracket and its top-level objects are.

    ``objects`` holds (start, end) per object directly inside the array; ``end``
    is None for an object the text ends inside (a truncated generation).
    """

    array_end: int | None = None
    objects: list[tuple[int, int | None]] = dataclass_field(default_factory=list)


def _scan_array(text: str, start: int) -> _TopLevelScan:
    """Bracket-match the array opening at ``text[start]``, string-aware.

    One pass that tracks string/escape state so a bracket inside a quote never
    counts, which is what a greedy regex cannot do.
    """
    scan = _TopLevelScan()
    depth = 0
    in_string = False  # pragma: no mutate  only ever read as a truth value; None behaves identically
    escaped = False  # pragma: no mutate  as above
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False  # pragma: no mutate  as above
            elif char == '\\':
                escaped = True
            elif char == '"':
                in_string = False  # pragma: no mutate  as above
            continue
        if char == '"':
            in_string = True
        elif char in '[{':
            depth += 1
            if char == '{' and depth == 2:
                scan.objects.append((index, None))
        elif char in ']}':
            depth -= 1
            if char == '}' and depth == 1 and scan.objects:
                scan.objects[-1] = (scan.objects[-1][0], index)
            if depth == 0:
                scan.array_end = index
                return scan
    return scan


def _salvage_objects(text: str, scan: _TopLevelScan) -> _ParsedPersonas | None:
    """Decode each top-level object on its own; keep the ones that parse."""
    personas: list[dict] = []
    for start, end in scan.objects:
        if end is None:
            continue
        try:
            candidate = json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            continue
        if isinstance(candidate, dict):
            personas.append(candidate)
    if not personas:
        return None
    return _ParsedPersonas(personas, 'salvage', dropped=len(scan.objects) - len(personas))


def _parse_persona_tiers(text: str) -> _ParsedPersonas | None:
    """Strict JSON → fenced block → first balanced array → per-object salvage (#235).

    Each tier is tried only when the previous one found nothing, so a clean
    response is never second-guessed and one malformed persona no longer
    discards the rest of a multi-minute, already-billed generation.
    """
    strict = _persona_list(text.strip())
    if strict:
        return _ParsedPersonas(strict, 'strict')
    for block in _FENCED_BLOCK.findall(text):
        fenced = _persona_list(block.strip())
        if fenced:
            return _ParsedPersonas(fenced, 'fenced')
    opening = _ARRAY_OF_OBJECTS_START.search(text)
    if opening is None:
        return None
    scan = _scan_array(text, opening.start())
    if scan.array_end is not None:
        balanced = _persona_list(text[opening.start():scan.array_end + 1])
        if balanced:
            return _ParsedPersonas(balanced, 'array')
    return _salvage_objects(text, scan)


def _persona_ids_of(keys: list[dict]) -> list[str]:
    """Persona ids named by `PERSONA#{id}` sort keys (other shapes skipped)."""
    ids = (_persona_id_from_sort_key(str(key.get('sk', ''))) for key in keys)
    return [persona_id for persona_id in ids if persona_id is not None]


def _sweep_removed_persona_avatars(project_id: str, persona_ids: list[str], *,
                                   workspace: WorkspaceScope | None) -> None:
    """Best effort: delete the avatar objects of personas whose rows were just removed.

    Without this a persona removed by regeneration leaves its
    avatar in the raw-data bucket for good: the project delete sweep finds avatar
    keys only through the PERSONA# rows that still exist, and the bucket has no
    lifecycle expiration. Only objects stamped with this project are touched
    (``_owned_avatar_keys``). A failure is logged, never raised: the row deletion
    it follows has already succeeded.
    """
    bucket = os.environ.get('RAW_DATA_BUCKET', '')
    if not bucket or not persona_ids:
        return
    try:
        _delete_project_avatar_objects(project_id, bucket, persona_ids, workspace=workspace)
    except Exception:
        logger.exception(
            '[PERSONA] Failed to delete the avatars of removed personas (continuing)',
            extra={'project_id': project_id, 'persona_count': len(persona_ids)},
        )


def _delete_persona_revisions(project_id: str, persona_ids: list[str], *, workspace: WorkspaceScope | None) -> None:
    """Best effort: delete the saved revisions of personas whose rows were just removed (8.00.00,
    shared/persona_history.py), as a document's delete removes its revisions. A failure is logged, never raised: the
    persona's delete has already succeeded, and the project's delete (or a workspace's hard delete) removes what is
    left of its version partition."""
    for persona_id in persona_ids:
        try:
            persona_history.delete_revisions(projects_table, project_id, persona_id, workspace=workspace)
        except Exception:
            logger.exception('[PERSONA] Failed to delete the revisions of a removed persona (continuing)',
                             extra={'project_id': project_id})


def _requested_by(filters: Mapping[str, Any]) -> dict[str, str] | None:
    """The ``{sub, kind}`` (and a plan step's ``plan_id``) that started a generation (``REQUESTED_BY_FILTER``); None
    for an older job."""
    actor = filters.get(REQUESTED_BY_FILTER)
    if not isinstance(actor, Mapping):
        return None
    sub, kind = actor.get('sub'), actor.get('kind')
    if not isinstance(sub, str) or not isinstance(kind, str):
        return None
    return stamped_actor(actor, fallback={'sub': sub, 'kind': kind})


def _clear_existing_personas(project_id: str, actor: Mapping[str, str] | None = None, *,
                             workspace: WorkspaceScope | None) -> None:
    """Replace semantics: delete ``workspace``'s project's existing personas before saving new ones.

    Re-running generation must not accumulate duplicates (e.g. "김지수" x2): each
    generation used to append a fresh set, and @all roundtable chat would have the
    same persona answer multiple times. Best effort: every page of personas is read
    and each is deleted on its own (``shared.persona_replace``), so one failed delete
    is logged and the rest still go. Only the personas actually deleted take their
    avatar objects with them. Protected personas are kept (``shared.persona_replace``).
    Each persona is recorded before its delete (``persona_replaced``, by the person who started the
    generation, the workspace's delete; 8.00.00, G115: one whose record cannot be written is kept, counted as
    failed) and the workspace's documents written from it say so.
    """
    def record(sort_key: str) -> None:
        _record_persona_deletes(project_id, _persona_ids_of([{'sk': sort_key}]), kind='persona_replaced', actor=actor,
                                workspace=workspace)

    try:
        cleared = persona_replace.clear_personas(projects_table, project_id, workspace=workspace, before_delete=record)
    except Exception:
        logger.exception("[PERSONA] Failed to read the existing personas to clear (continuing)")
        return
    if cleared.protected:
        logger.info(f"[PERSONA] Kept {len(cleared.protected)} protected persona(s)")
    if cleared.failed:
        logger.warning(
            f"[PERSONA] {len(cleared.failed)} persona(s) could not be deleted before regeneration; kept",
            extra={'project_id': project_id, 'failed': cleared.failed},
        )
    if cleared.deleted:
        logger.info(f"[PERSONA] Cleared {len(cleared.deleted)} existing persona(s) before regeneration")
        removed = _persona_ids_of([{'sk': sk} for sk in cleared.deleted])
        _sweep_removed_persona_avatars(project_id, removed, workspace=workspace)
        _delete_persona_revisions(project_id, removed, workspace=workspace)
        _after_personas_deleted(
            project_id,
            [DeletedSource('persona', pid, cleared.names.get(f'PERSONA#{pid}')) for pid in removed],
            workspace=workspace,
        )


def _source_breakdown(feedback_items: list[dict]) -> dict[str, int]:
    """How many of the feedback items came from each source platform."""
    breakdown: dict[str, int] = {}
    for item in feedback_items:
        src = item.get('source_platform', 'unknown')
        breakdown[src] = breakdown.get(src, 0) + 1
    return breakdown


def _build_persona_items(
    project_id: str, personas_data: list, feedback_items: list[dict], *,
    persona_count: int, source_breakdown: dict[str, int], llm_time: int, now_dt: datetime,
    model_id: str, date_basis: str, input_ids: list[str] | None = None, items_seen: int | None = None,
    workspace: WorkspaceScope | None,
) -> list[tuple[str, dict, dict]]:
    """``(persona_id, parsed persona, item to store)`` per persona, in parsed order, keyed in ``workspace``'s project.

    One tz-aware reading drives BOTH the stored timestamps and the id stamp, so a
    persona id can never disagree with its own created_at about which day it is.
    The id stamp previously came from a naive datetime.now() (container-local)
    while created_at was UTC — and the id names the S3 avatar key and sorts, so
    the skew was user-visible.

    One id stamp for the whole batch: the per-persona index already makes each id
    unique within it, and a random batch suffix (shared/ids.py) keeps two batches
    started in the same second apart. The avatar seed is derived from the id, so a
    stable id keeps the same persona reproducing the same image. No collision
    retry here: the avatar's S3 key is the id, minted before the write. Avatars are
    attached afterwards (concurrently) and the writes then follow this same order,
    so which avatar call finishes first cannot reorder the personas.
    """
    now = now_dt.isoformat()
    batch_id = timestamped_id('persona', now_dt)
    persona_items = []
    for i, persona in enumerate(personas_data):
        persona_id = f"{batch_id}_{i}"

        # Build the full persona item with all 8 sections
        item = {
            **persona_keys(project_id, persona_id, now, workspace=workspace),
            'persona_id': persona_id,
            'name': fix_persona_name(persona.get('name', f'Persona {i+1}')),
            # The gender the generator stated with the name (7.627.00): its avatar and its default voice follow it.
            **({} if (gender := persona_gender(persona.get('gender'))) is None else {'gender': gender}),
            'tagline': persona.get('tagline', ''),
            'confidence': persona.get('confidence', 'medium'),
            'feedback_count': persona.get('feedback_count', len(feedback_items) // persona_count),
            'identity': persona.get('identity', {}),
            'goals_motivations': persona.get('goals_motivations', {}),
            'pain_points': persona.get('pain_points', {}),
            'behaviors': persona.get('behaviors', {}),
            'context_environment': persona.get('context_environment', {}),
            'quotes': persona.get('quotes', []),
            'scenario': persona.get('scenario', {}),
            'research_notes': [],
            'supporting_evidence': persona.get('supporting_evidence', []),
            'source_breakdown': source_breakdown,
            # DISPLAY ONLY: the first 20 reviews fetched, kept for older readers. The
            # corpus is input_feedback_ids below; nothing should read this as provenance.
            'source_feedback_ids': [item.get('feedback_id', '') for item in feedback_items[:20]],
            # Every review the persona-writing step read, in prompt order (#236): the
            # corpus behind the persona, an even sample across the chosen window.
            'input_feedback_ids': list(input_ids or []),
            # The reviews its ``supporting_evidence`` cites ("Review #N", numbered in prompt
            # order), resolved while that order still exists (shared/persona_evidence.py).
            EVIDENCE_FEEDBACK_IDS_FIELD: resolve_evidence_ids(
                persona.get('supporting_evidence'), feedback_items,
                len(feedback_items) if items_seen is None else items_seen,
            ),
            # Which dates the corpus window applied to, so two generations of one
            # project that differ only by basis can be told apart (#258).
            'date_basis': date_basis,
            'avatar_url': None,
            'avatar_prompt': None,
            'created_at': now,
            'updated_at': now,
            'llm_metadata': {
                'model': model_id,
                'prompt_version': PERSONA_PROMPT_VERSION,
                'generation_time_ms': llm_time
            },
        }

        persona_items.append((persona_id, persona, item))
    return persona_items


def _avatar_for(project_id: str, persona_id: str, persona: dict, *, workspace: WorkspaceScope | None) -> dict:
    """One persona's avatar in ``workspace`` (stored under that scope's avatar prefix, 3h-S6)."""
    return generate_persona_avatar({'persona_id': persona_id, **persona}, project_id=project_id, workspace=workspace)


def _count_avatar_failure(persona_id: str, reason: str) -> None:
    """Record one persona ending up without an avatar.

    One place so the metric can't be emitted from some paths and not others —
    a partially-instrumented counter is worse than none, because it reads as
    a healthy number during a real outage. The persona is still saved; only
    its avatar is missing, which is why this warns rather than raising.

    These counters do reach CloudWatch: `generate_personas` has exactly one
    production caller, jobs/persona_generator/handler.py, whose lambda_handler
    carries @metrics.log_metrics and imports this same shared `metrics`
    singleton, so the store is flushed when that handler returns. The namespace
    comes from Metrics(namespace="VoC") in shared/logging.py, not from a
    per-function POWERTOOLS_METRICS_NAMESPACE. Called on the main thread only
    (the result loop), so no cross-thread store access.
    """
    metrics.add_metric(name='AvatarGenerationFailed', unit='Count', value=1)
    logger.warning(
        f"[PERSONA] No avatar for {persona_id} "
        f"(saving persona without one): {reason}"
    )


def _record_avatar(item: dict, avatar_result: dict) -> None:
    """Attach one avatar result to its persona item and count the outcome.

    Count the EFFECTIVE outcome, not just the exception. Most failures never
    raise: shared.avatar.generate_persona_avatar catches throttling,
    AccessDenied, ValidationException and the empty-images case itself and
    RETURNS avatar_url=None. A counter placed only in the except branch would
    therefore read zero during exactly the outage it exists to catch.
    """
    item['avatar_url'] = avatar_result.get('avatar_url')
    item['avatar_prompt'] = avatar_result.get('avatar_prompt')
    failure = avatar_result.get('failure')
    if not item['avatar_url'] and (failure or {}).get('reason') != 'disabled':
        # (7.627.00: a persona left without its avatar is marked here and in _attach_avatars' two failure branches,
        # 7.627.00 (2), so it says its avatar could not be made and offers Regenerate; avatars switched off is a
        # setting, not a failure)
        item['avatar_failed'] = True
    if item['avatar_url']:
        metrics.add_metric(name='AvatarGenerationSucceeded', unit='Count', value=1)
        logger.info(
            f"[PERSONA] Avatar generated for {item['persona_id']}: {item['avatar_url']}"
        )
    else:
        _count_avatar_failure(
            item['persona_id'], 'the generator returned no avatar URL'
        )


def _attach_avatars(
    project_id: str, persona_items: list[tuple[str, dict, dict]], update_progress: PersonaProgress, *,
    workspace: WorkspaceScope | None,
) -> None:
    """Generate every persona's avatar concurrently, attaching each to its item (in ``workspace``: its own
    ``ws/{ws}/avatars/``, 3h-S6).

    One unit of work per persona. Each call is ~5s of waiting on Bedrock (prompt
    writer + image model) and they don't touch each other, so a sequential loop
    just added 5s per persona — up to 50s at the 10-persona ceiling
    validate_persona_count allows. Failure stays isolated per persona: a persona
    whose avatar call raises is still saved, with avatar_url/avatar_prompt None.

    On tracing across the fan-out: `generate_persona_avatar` and its Bedrock legs
    are @tracer-decorated, and under a Lambda context aws-xray-sdk's
    put_subsegment re-resolves the segment per thread from _X_AMZN_TRACE_ID, so
    worker subsegments should attach to the invocation with the right trace and
    parent ids. A reviewer confirmed that empirically across three threads; it is
    not pinned by a test here, because a test would be asserting aws-xray-sdk's
    own context behaviour rather than anything this repo controls. If the avatar
    leg ever goes missing from X-Ray after an sdk upgrade, this is the reason to
    check first. Recorded because "subsegments on non-main threads are dropped"
    is true of some X-Ray setups and has been raised against this block
    repeatedly.
    """
    logger.info(f"[PERSONA] Generating {len(persona_items)} avatar(s) concurrently...")
    # One step for the whole batch, replacing the per-persona
    # 'generating_avatar_{i}' steps — they were sequential progress and the work
    # no longer is. No locale keys to add: the jobs panel renders the raw step
    # with `current_step.replaceAll('_', ' ')` (JobsSection.tsx) rather than
    # keying translations off it, so step names are not part of the i18n surface.
    update_progress(85, 'generating_avatars')

    with ThreadPoolExecutor(max_workers=min(len(persona_items), AVATAR_MAX_CONCURRENCY)) as pool:
        # Submitted in a guarded loop rather than a dict comprehension: a
        # comprehension puts pool.submit outside the per-future try, so a
        # RuntimeError("can't start new thread") would propagate and discard
        # EVERY persona — the same "billed work thrown away" shape this change
        # set out to remove, just relocated from the chain to the executor.
        futures = {}
        for persona_id, persona, item in persona_items:
            try:
                # in a copy of this thread's context, as the persona writes above
                futures[pool.submit(
                    copy_context().run,
                    lambda pid=persona_id, data=persona: _avatar_for(project_id, pid, data, workspace=workspace),
                )] = item
            except RuntimeError as e:
                item['avatar_failed'] = True
                _count_avatar_failure(item['persona_id'], f'could not start a worker: {e}')

        for future, item in futures.items():
            try:
                _record_avatar(item, future.result())
            except Exception as e:
                # Unexpected (the generator handles its known failures itself):
                # keep the traceback, and still save the persona without an avatar.
                logger.exception(f"[PERSONA] Avatar worker for {item['persona_id']} raised")
                item['avatar_failed'] = True
                _count_avatar_failure(item['persona_id'], str(e))


def _save_personas(project_id: str, persona_items: list[tuple[str, dict, dict]], now: str, *,
                   workspace: WorkspaceScope | None) -> list[dict]:
    """Write the personas in ``workspace``'s project and set its persona count; the saved items.

    Written in parsed order so the stored order and the response order match the
    LLM's order regardless of avatar completion order. A project deleted
    meanwhile takes nothing: the unsaved personas' avatars are deleted (no row
    points at them any more) and ``ProjectNotWritableError`` ends the job (404).
    """
    items = [item for _pid, _persona, item in persona_items]
    try:
        saved_personas = persona_save.save_persona_items(projects_table, project_id, items, workspace=workspace)
        persona_save.store_persona_count(projects_table, project_id, now, workspace=workspace)
    except persona_save.ProjectNotWritableError:
        _sweep_removed_persona_avatars(project_id, [str(item['persona_id']) for item in items if item.get('avatar_url')],
                                       workspace=workspace)
        raise
    return saved_personas


def _kept_personas(project_id: str, filters: dict, *,
                   workspace: WorkspaceScope | None) -> persona_overlap.ExistingPersonas:
    """The personas ``workspace``'s project keeps, described for the prompt: every one in additive mode (#353),
    the protected ones in replace mode (ported from #429 by @aws-bryan).

    A failed read is no description: the read is best effort like the names-to-avoid list,
    and the name post-check then has nothing to compare. The clear re-reads protection for
    itself, so a failed read here never deletes a protected persona.
    """
    try:
        return persona_overlap.read_existing_personas(
            projects_table, project_id, only_protected=not _is_additive(filters), workspace=workspace,
        )
    except Exception:
        logger.exception("[PERSONA] Could not read the kept personas (continuing)")
        return persona_overlap.NO_EXISTING_PERSONAS


def _personas_to_add(
    project_id: str, filters: dict, personas: list[dict], kept: persona_overlap.ExistingPersonas, *,
    workspace: WorkspaceScope | None,
) -> tuple[list[dict], int]:
    """``(the personas to save, name clashes dropped)``; replace mode clears ``workspace``'s project's unprotected set
    first.

    A new persona whose name repeats a kept one (every persona when adding, a protected one
    when replacing) is dropped. A repeat inside the new set cannot reach here in either mode:
    ``_plan_entries`` drops a repeated planned name and ``_write_one_persona`` pins each
    persona to its planned name.
    """
    if not _is_additive(filters):
        _clear_existing_personas(project_id, actor=_requested_by(filters), workspace=workspace)
    kept_personas, clashes = persona_overlap.drop_name_clashes(personas, kept.name_keys)
    if clashes:
        logger.warning(
            f"[PERSONA] Dropped {clashes} new persona(s) whose name repeats a kept one",
            extra={'project_id': project_id},
        )
    return kept_personas, clashes


@tracer.capture_method
def generate_personas(
    project_id: str, filters: dict, progress_callback: Callable[[int, str], object] | None = None,
    knowledge: Grounding | None = None, *, workspace: WorkspaceScope | None,
) -> dict:
    """Generate full UX research personas from feedback data using multi-step LLM chain.

    Creates comprehensive personas with 8 sections:
    1. Identity & Demographics
    2. Goals & Motivations
    3. Pain Points & Frustrations
    4. Behaviors & Habits
    5. Context & Environment
    6. Representative Quotes
    7. Scenario/User Story
    8. Research Notes (empty, for user to fill)

    ``knowledge`` (company context + product/customer company memories, from
    ``shared.persona_knowledge.persona_grounding``) is context for the analysis
    step only; None generates from the feedback alone.

    ``workspace``: the job's (None: the deployment's; 3h-S8 part 5). Every read and write is its: the feedback and the
    labels, the names to avoid and the kept personas, the replace (its avatar sweep and its delete records), the
    persona rows and the project's count. In a workspace the personas' avatars are its own (3h-S6) and the feedback
    boards' requests read are its own boards' (8.00.00: a workspace's boards are its own; ``config_context``).
    """
    import time

    logger.info("[PERSONA] ========== STARTING PERSONA GENERATION ==========")
    logger.info(f"[PERSONA] Project: {project_id}")
    logger.info("[PERSONA] Filters", extra={'filters': filters_log_summary(filters)})
    overall_start = time.time()
    update_progress = _persona_progress_reporter(progress_callback)

    if not projects_table:
        logger.error("[PERSONA] Projects table not configured")
        raise ConfigurationError('Projects table not configured')

    # Extract filter parameters
    persona_count = filters.get('persona_count', 3)
    generate_avatars = filters.get('generate_avatars', True)
    logger.info(f"[PERSONA] Config: persona_count={persona_count}, generate_avatars={generate_avatars}")

    corpus = _load_persona_corpus(filters, update_progress, workspace=workspace)
    feedback_items = corpus.items

    try:
        logger.info("[PERSONA] Step 3/5: Building LLM chain steps from prompts...")
        update_progress(15, 'building_prompts')
        kept = _kept_personas(project_id, filters, workspace=workspace)
        avoid_names = _avoid_names(project_id, filters, kept, workspace=workspace)
        chain_steps = with_persona_knowledge(
            _build_persona_chain(corpus, filters, persona_count, avoid_names, kept.section), knowledge,
        )
        # Board requests (opt-in, a separate source): the analysis and every persona call read them, the job's own
        # scope's boards (a workspace's are its own).
        feature_requests = config_context(filters, workspace=workspace)
        chain_steps = with_feature_requests(
            chain_steps, feature_requests, (PERSONA_KNOWLEDGE_STEP, PERSONA_SYNTHESIS_STEP),
        )
        feedback_items_used, context_truncated = _items_reaching_synthesis(chain_steps, corpus)

        logger.info("[PERSONA] Step 4/5: Analysis, plan, then one call per persona...")
        run = _run_persona_calls(
            chain_steps, filters, persona_count, avoid_names, update_progress, kept.section,
        )
        llm_time = run.llm_time_ms
        model_id = run.batch.model_id
        logger.info(
            f"[PERSONA] {len(run.batch.personas)} of {len(run.planned)} planned persona(s) "
            f"written in {llm_time}ms on {model_id}",
            extra={'parse_tiers': run.batch.tiers, 'personas_dropped': run.batch.dropped},
        )

        logger.info("[PERSONA] Step 5/5: Saving personas to database...")
        update_progress(80, 'saving_personas')
        # Additive mode (``keep_existing_personas``: autonomous agents always, people by
        # choice) never removes a persona someone may have edited (5.34.00 live: a run
        # replaced them); replace mode (the default) clears them so nothing accumulates.
        new_personas, name_clashes = _personas_to_add(project_id, filters, run.batch.personas, kept,
                                                      workspace=workspace)

        source_breakdown = _source_breakdown(feedback_items)

        # One tz-aware reading drives BOTH the stored timestamps and the id stamp
        # (see _build_persona_items).
        now_dt = datetime.now(UTC)
        now = now_dt.isoformat()
        persona_items = _build_persona_items(
            project_id, new_personas, feedback_items,
            persona_count=persona_count, source_breakdown=source_breakdown,
            llm_time=llm_time, now_dt=now_dt, model_id=model_id,
            date_basis=validate_date_basis(filters.get('date_basis')),
            input_ids=input_feedback_ids(feedback_items, feedback_items_used),
            items_seen=feedback_items_used, workspace=workspace,
        )
        for _pid, _persona, persona_item in persona_items:
            persona_item.update(persona_knowledge_fields(knowledge, feedback_items_used))
            persona_item.update(input_feature_request_fields(feature_requests.ids))
            # The way of working its requester asked in (8.00.00, the leadership view's With AI split).
            persona_item.update(artifact_ai_mode.artifact_fields(filters))

        if generate_avatars and persona_items:
            # The avatars are the billed tail: none for a project deleted during the model calls.
            persona_save.require_writable_project(projects_table, project_id, workspace=workspace)
            _attach_avatars(project_id, persona_items, update_progress, workspace=workspace)

        saved_personas = _save_personas(project_id, persona_items, now, workspace=workspace)
        overall_elapsed = time.time() - overall_start
        logger.info("[PERSONA] ========== PERSONA GENERATION COMPLETE ==========")
        logger.info(f"[PERSONA] Total time: {overall_elapsed:.2f}s, Personas created: {len(saved_personas)}")

    except persona_save.ProjectNotWritableError:
        raise  # a terminal 404 for the job, not a fault to retry
    except Exception as e:
        raise _persona_generation_failure(e, corpus, time.time() - overall_start) from e

    return {
        'success': True,
        'personas': saved_personas,
        # No 'validation' key: the chain's third step is gone (it was the
        # single largest cost in the job and nothing read its output — this
        # response shape's only consumer, the jobs panel, reads persona_id,
        # document_id and title).
        'analysis': {
            'research': run.analysis.text,
        },
        'metadata': {
            # Items FETCHED from DynamoDB. Kept because the frontend and
            # older job records already read it; prefer feedback_items_used
            # for "what the personas are actually based on".
            'feedback_count': len(feedback_items),
            # Items that reached the persona-writing step. Equals
            # feedback_count unless a cap dropped records, in which case
            # context_truncated is True and this is the smaller, true number.
            'feedback_items_used': feedback_items_used,
            'context_truncated': context_truncated,
            # The fetch itself hit its ceiling, so feedback_count is a floor
            # on the matched corpus rather than its size. Reported separately
            # because context_truncated cannot see this loss: it compares
            # what the model saw against what was READ, and everything the
            # limit excluded was never read.
            'fetch_limit_reached': corpus.fetch_limit_reached,
            'fetch_limit': corpus.fetch_limit,
            # How each surviving persona's own call parsed, and how many
            # planned personas were dropped after their retry (#235). Non-zero
            # means the run kept a partial set rather than failing outright.
            'parse_tiers': run.batch.tiers,
            'personas_planned': len(run.planned),
            'personas_dropped': run.batch.dropped,
            # Additive mode: new personas dropped because their name repeated a kept
            # persona's (#353, shared/persona_overlap.py); 0 in replace mode.
            'duplicate_names_dropped': name_clashes,
            # Board requests that reached the prompts (0 when not asked for; ids on each persona).
            'feature_requests_used': len(feature_requests.ids),
            'source_breakdown': source_breakdown,
            'generation_time_ms': llm_time
        }
    }


def _persona_generation_failure(error: Exception, corpus: _PersonaCorpus, elapsed: float) -> ServiceError:
    """The user-facing error for a failed generation (logged with its traceback)."""
    logger.exception(f"[PERSONA] FAILED after {elapsed:.2f}s: {type(error).__name__}: {error}")  # noqa: LOG004 — only called from an except handler, which supplies the traceback
    # Bedrock reports an oversized prompt as a ValidationException. Name the
    # knob in that case instead of the generic "try again", which sends an
    # operator into an identical retry: a context that does not fit will not
    # fit on the second attempt either.
    if _is_oversized_input_error(error):
        # The operator-facing half — which internal knob to turn — goes to
        # the log, where an operator is. The message returned to the API
        # reaches an end user in the browser, who can act on filters and the
        # model picker but cannot set a Lambda environment variable, and for
        # whom an env-var name is an internal detail leaking into the UI.
        logger.error(
            "[PERSONA] Corpus exceeded the resolved model's context window",
            extra={
                'budget_chars': corpus.context_budget,
                'fetch_limit': corpus.fetch_limit,
                'items_fetched': len(corpus.items),
                'tuning_env_vars': [
                    ENV_MAX_PERSONA_CONTEXT_CHARS,
                    ENV_FEEDBACK_LIMIT_PERSONA,
                ],
            },
        )
        return ServiceError(
            'The selected feedback was too large for the configured model. '
            'Narrow the filters — a shorter date range, or fewer sources — '
            'or choose a model with a larger context window in Settings.'
        )
    return ServiceError('Failed to generate personas. Please try again.')


@tracer.capture_method
def autofill_prfaq_questions(project_id: str, body: dict, *, category_scope: dict | None,
                             workspace: WorkspaceScope | None) -> dict:
    """
    Pre-populate the 5 Working-Backwards customer questions from existing project
    context (personas, feedback, uploaded product context), all of ``workspace``'s project (3h-S8). Run as an assist
    job (the wizard polls it).

    Returns: {"answers": [str, str, str, str, str]} — empty strings for any
    field the model can't reasonably draft.
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')

    from shared.converse import converse

    project_data = get_project(project_id, workspace=workspace, membership=None)
    personas = project_data.get('personas', [])
    # The wizard's selected feedback when it sends one, else the project's saved filters (checked, 7.619.00).
    filters = _assist_filters(body, project_data.get('project', {}))

    feedback_items = get_scoped_feedback_context(filters, FEEDBACK_LIMIT_AUTOFILL, category_scope, workspace=workspace)
    labels = load_prompt_labels(workspace=workspace)
    feedback_context = format_feedback_for_llm(feedback_items, labels)

    # `goals`, `frustrations` and singular `quote` are keys no writer produces, so
    # this block used to reach the model with every label present and every value
    # empty. Worse than omitting the persona: `Goals: ` with nothing after it reads
    # as an assertion that the persona has none. Field paths now live in
    # shared/persona_context.py.
    personas_context = personas_prompt_context(personas)

    # What the author typed (title, description, any of the five answers): the
    # intent the answers keep, fenced as DATA (shared/draft_intent.py).
    brief = draft_intent.brief_draft(body)
    typed = draft_intent.typed_answers(body)
    response_language = (body or {}).get('response_language')

    product_context = _product_context_or_placeholder(project_id, workspace=workspace)

    from shared.prompts import get_response_language_instruction
    language_instruction = get_response_language_instruction(response_language)

    system_prompt = (
        "You are a senior product manager drafting answers to Amazon's 5 "
        "Working-Backwards customer questions for a PR/FAQ. Use the provided "
        "personas, customer feedback, and product context — DO NOT invent "
        "details that aren't supported. If a question can't be answered from "
        "the available context, return an empty string for that question.\n\n"
        "Return STRICT JSON in this exact shape (no prose, no markdown fences):\n"
        '{"answers": ["...", "...", "...", "...", "..."]}\n'
        "Each answer should be 2-5 sentences, concrete, and grounded in the inputs.\n\n"
        + draft_intent.ANSWERS_INTENT_RULE + "\n\n"
        + LABEL_INSTRUCTION + "\n\n"
        + (language_instruction or "")
    ).strip()

    questions = '\n'.join(
        f"{number}. {question}" for number, question in enumerate(draft_intent.CUSTOMER_QUESTIONS, start=1)
    )
    user_prompt = (
        f"{draft_intent.answers_block(brief, typed)}\n\n"
        f"PRODUCT CONTEXT:\n{product_context}\n\n"
        f"PERSONAS:\n{personas_context or '(none)'}\n\n"
        f"CUSTOMER FEEDBACK SAMPLE:\n{feedback_context or '(none)'}\n\n"
        "Answer (in order) these 5 questions — improve the author's answers, draft the empty ones:\n"
        f"{questions}"
    )

    # 4096: strict-JSON output must fit ONE call (see the strict-JSON
    # doctrine in shared/converse.py).
    raw = converse(
        prompt=user_prompt,
        system_prompt=system_prompt,
        max_tokens=4096,
        temperature=0.3,
        surface='documents',
        step_name='prfaq_autofill',
    )

    parsed = _fenced_json(raw, 'Autofill JSON parse failed; returning best-effort.')
    answers = parsed.get('answers', [])

    if not isinstance(answers, list):
        answers = []
    cleaned = [(a if isinstance(a, str) else '').strip() for a in answers]
    while len(cleaned) < 5:  # pragma: no mutate  padding past five is cut by the [:5] below; only the lower bound is observable
        cleaned.append('')
    # An answer the author typed never comes back empty: the model left it blank, so keep theirs.
    return {'answers': [drafted or own for drafted, own in zip(cleaned[:5], typed, strict=True)]}


def _brief_length_rule(brief: draft_intent.BriefDraft) -> str:
    """The brief's length rule; with typed text, also the keep-the-author's-intent rule."""
    if not brief.has_text:
        return "Title <= 10 words. Description 2-4 sentences.\n\n"
    return (
        "Title <= 10 words. Description one or two paragraphs.\n\n"
        + draft_intent.BRIEF_INTENT_RULE + "\n\n"
    )


def _brief_author_section(brief: draft_intent.BriefDraft) -> str:
    """The typed title + description as a DATA block section ('' when both are empty)."""
    block = draft_intent.brief_block(brief)
    return f"{block}\n\n" if block else ''


@tracer.capture_method
def suggest_document_brief(project_id: str, body: dict, *, category_scope: dict | None,
                           workspace: WorkspaceScope | None) -> dict:
    """Draft a feature title + description for a PRD/PR-FAQ from ``workspace``'s project context (3h-S8).

    A single fast LLM call (within API Gateway's 29s budget). Looks at the
    project's product context and a sample of its customer feedback, then
    proposes a concise feature/product title and a 2-4 sentence description so
    the user doesn't have to write the PRD/PR-FAQ brief from scratch.
    Returns {"title": str, "feature_idea": str}.
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')

    from shared.converse import converse

    project_data = get_project(project_id, workspace=workspace, membership=None)
    filters = _assist_filters(body, project_data.get('project', {}))

    feedback_context, feedback_stats, product_context, sampled = _assist_prompt_inputs(
        project_id, filters, FEEDBACK_LIMIT_BRIEF, category_scope, workspace=workspace)

    doc_type = (body or {}).get('doc_type', 'prd')  # pragma: no mutate  only ever compared with 'prfaq'; any other default behaves the same
    doc_label = 'PR-FAQ' if doc_type == 'prfaq' else 'PRD'
    response_language = (body or {}).get('response_language')
    # What the author typed: kept as their intent, fenced as DATA (shared/draft_intent.py).
    brief = draft_intent.brief_draft(body)
    from shared.prompts import get_response_language_instruction
    language_instruction = get_response_language_instruction(response_language)

    system_prompt = (
        f"You are a senior product manager about to write a {doc_label}. Based on "
        "the product context and the most salient customer feedback, propose ONE "
        "concrete feature or product improvement worth documenting. The title "
        "should name the feature crisply; the description should explain what it "
        "is and the customer problem it solves, grounded in the feedback. Do not "
        "invent problems that aren't supported by the feedback.\n\n"
        "Return STRICT JSON in this exact shape (no prose, no markdown fences):\n"
        '{"title": "feature/product title", "feature_idea": "2-4 sentence description"}\n'
        + _brief_length_rule(brief)
        + LABEL_INSTRUCTION + "\n\n"
        + (language_instruction or "")
    ).strip()

    user_prompt = (
        _brief_author_section(brief)
        + f"PRODUCT CONTEXT:\n{product_context}\n\n"
        f"FEEDBACK STATISTICS:\n{feedback_stats}\n\n"
        f"CUSTOMER FEEDBACK SAMPLE ({sampled} reviews):\n{feedback_context or '(none)'}\n\n"
        + (f"Improve the author's {doc_label} brief above." if brief.has_text
           else f"Propose one feature worth writing a {doc_label} for.")
    )

    raw = converse(
        prompt=user_prompt,
        system_prompt=system_prompt,
        max_tokens=2048,  # strict JSON: fit ONE call (doctrine in shared/converse.py)
        temperature=0.4,
        surface='documents',
        step_name='document_brief_suggest',
    )

    parsed = _fenced_json(raw, 'Document-brief JSON parse failed;')

    title = (parsed.get('title') or '').strip()
    feature_idea = (parsed.get('feature_idea') or '').strip()
    return {'title': title, 'feature_idea': feature_idea}


@tracer.capture_method
def suggest_research_questions(project_id: str, body: dict, *, category_scope: dict | None,
                               workspace: WorkspaceScope | None) -> dict:
    """Suggest research questions tailored to ``workspace``'s project's feedback + context (3h-S8).

    A single fast LLM call (well within API Gateway's 29s budget) that looks at
    the project's product context and a sample of its actual customer feedback,
    then proposes 3 concrete, decision-oriented research questions. Used by the
    "AI suggest" button in the Research wizard so users don't start from a blank
    box. Returns {"suggestions": [{"title": str, "question": str}, ...]}.
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')

    from shared.converse import converse

    project_data = get_project(project_id, workspace=workspace, membership=None)
    project = project_data.get('project', {})
    filters = _assist_filters(body, project)

    # Sample real feedback so suggestions are grounded in what was actually said.
    feedback_context, feedback_stats, product_context, sampled = _assist_prompt_inputs(
        project_id, filters, FEEDBACK_LIMIT_RESEARCH_SUGGEST, category_scope, workspace=workspace)

    response_language = (body or {}).get('response_language')
    from shared.prompts import get_response_language_instruction
    language_instruction = get_response_language_instruction(response_language)

    system_prompt = (
        "You are a senior UX researcher helping a PM frame a research study on "
        "their product's customer feedback. Propose research questions that are "
        "specific, decision-oriented, and answerable from the customer feedback "
        "provided — favor questions about root causes, priorities, frequency/"
        "severity, and opportunities for new features. Avoid vague questions "
        "like 'what do customers think?'. Ground every suggestion in the actual "
        "feedback themes and product context provided; do not invent topics that "
        "aren't supported by the data.\n\n"
        "Return STRICT JSON in this exact shape (no prose, no markdown fences):\n"
        '{"suggestions": [{"title": "short report title", "question": "the research question"}, ...]}\n'
        "Provide exactly 3 suggestions. Titles <= 8 words. Questions 1-2 sentences.\n\n"
        + LABEL_INSTRUCTION + "\n\n"
        + (language_instruction or "")
    ).strip()

    user_prompt = (
        f"PRODUCT CONTEXT:\n{product_context}\n\n"
        f"FEEDBACK STATISTICS:\n{feedback_stats}\n\n"
        f"CUSTOMER FEEDBACK SAMPLE ({sampled} reviews):\n{feedback_context or '(none)'}\n\n"
        "Based on the above, propose 3 research questions worth running on this feedback."
    )

    raw = converse(
        prompt=user_prompt,
        system_prompt=system_prompt,
        max_tokens=2048,  # strict JSON: fit ONE call (doctrine in shared/converse.py)
        temperature=0.4,
        surface='documents',
        step_name='research_suggest',
    )

    parsed = _fenced_json(raw, 'Research-suggest JSON parse failed;')
    suggestions = parsed.get('suggestions', [])

    cleaned = []
    if isinstance(suggestions, list):
        for s in suggestions:
            if not isinstance(s, dict):
                continue
            q = (s.get('question') or '').strip()
            t = (s.get('title') or '').strip()
            if q:
                cleaned.append({'title': t, 'question': q})
    return {'suggestions': cleaned[:3]}


def _visible_feedback(category_scope: dict | None,
                      workspace: WorkspaceScope | None) -> Callable[[Sequence[str]], list[str]]:
    """The review ids of ``category_scope`` (the caller's; None: every review) that exist in ``workspace`` (None: the
    deployment's), for a focus group's save (8.00.00: a workspace's transcript cites its own reviews only)."""
    reader = _feedback_reader(category_scope)
    return lambda ids: persona_grounding.visible_ids(reader, ids, workspace=workspace)


def _feedback_reader(category_scope: dict | None) -> persona_grounding.Reader:
    """A by-id reader of the reviews ``category_scope`` admits (the caller's, as stored config; None: every review)."""
    return persona_grounding.Reader(
        projects_table=projects_table, feedback_table=feedback_table,
        scope=category_access.scope_from_config(category_scope) or category_access.UNRESTRICTED,
    )


def document_saver(scope_of: Callable[[], dict | None], *, workspace: WorkspaceScope | None,
                   autonomous: bool) -> Saver:
    """Who saves a document's text, as its checks read it (8.00.00, Q4; shared/document_save_checks.py): the review
    ids of the caller's category scope (``scope_of``, as stored config; None reads unrestricted) in ``workspace``
    (None: the deployment's), and for an ``autonomous`` caller those reviews as stored, read within the save's
    budget, for the quotation check, and the reviews it added read again after that (``reread``, a reader of its own:
    REVIEW-3, stream R3D). The scope is read only once a check needs it, and one reader serves the first two, so a
    review read for both is read once."""
    @functools.cache
    def reader() -> persona_grounding.Reader:
        return _feedback_reader(scope_of())

    def visible(ids: Sequence[str]) -> list[str]:
        return persona_grounding.visible_ids(reader(), ids, workspace=workspace)

    def evidence(ids: Sequence[str]) -> list[dict]:
        return persona_grounding.visible_reviews(reader(), ids, workspace=workspace,
                                                 budget=WalkBudget(seconds=SAVE_EVIDENCE_SECONDS))

    def reread(ids: Sequence[str]) -> list[str]:
        # (REVIEW-3, stream R3D) the same scope, a reader of its own: nothing from the request's cache
        return persona_grounding.visible_ids(dataclass_replace(reader(), rows={}), ids, workspace=workspace)

    if not autonomous:
        return Saver(visible=visible)
    return Saver(visible=visible, evidence=evidence, reread=reread)


@tracer.capture_method
def create_document(project_id: str, body: dict, *, creator_sub: str = '', category_scope: dict | None = None,
                    workspace: WorkspaceScope | None, saver: Saver | None = None) -> dict:
    """Create a custom document, or a hand-written PR/FAQ / PRD from a blank template.

    ``prfaq`` / ``prd`` join their series as a person's draft (shared/human_documents.py), with the reviews it cites
    that the caller may see (``cited_feedback_ids``, 8.00.00); the route gates an autonomous caller first
    (shared/ai_writing.py). A custom document may
    start blank (``content`` absent or ``''``: the page's "New" opens an empty canvas, written
    and saved there); it records its creator's ``created_by_sub`` like a hand-written one. A
    ``focus_group`` is a saved focus group's transcript (shared/focus_group_documents.py):
    always ``synthetic``, with its derivation of persona and document ids, and of the cited reviews
    the saver may see (``category_scope``, the caller's as stored config; None reads unrestricted).
    Written in ``workspace`` (the deployment's when None); a focus group's cited reviews are checked against that
    same scope's feedback (8.00.00), so a workspace's transcript never cites another place's review.

    ``saver`` (8.00.00, Q4; the route's ``document_saver``, None reads nobody): a hand-written PR/FAQ's, PRD's or
    custom document's citations are kept to the reviews it lists, and an autonomous caller's PR/FAQ or PRD has its
    quotations checked (shared/document_save_checks.py).
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    saver = saver or Saver()

    title = body.get('title', 'Untitled Document')
    content = body.get('content', '')
    document_type = body.get('document_type', 'custom')

    if document_type in HUMAN_DOC_TYPES:
        item = create_human_document(projects_table, project_id, document_type, body, creator_sub=creator_sub,
                                     workspace=workspace, visible=saver.visible, evidence=saver.evidence,
                                     reread=saver.reread)
        return {'success': True, 'document': item}
    if document_type not in ('custom', FOCUS_GROUP_TYPE):
        raise ValidationError(
            'Only custom, focus_group, prfaq and prd documents can be created directly. Every other '
            'managed or workflow document type must use its dedicated route.'
        )
    # A focus group's transcript (shared/focus_group_documents.py): synthetic, its derivation validated.
    fields = (focus_group_fields(body, _visible_feedback(category_scope, workspace)) if document_type == FOCUS_GROUP_TYPE
              else {'document_type': document_type, 'title': title, 'content': content})
    if not isinstance(fields['content'], str):
        raise ValidationError('content must be a string')
    if document_type != FOCUS_GROUP_TYPE:
        # A custom document's citations, kept to the reviews its writer may see, are its lineage (8.00.00, Q4).
        saved = checked_save({'document_type': document_type}, fields['content'], saver)
        fields = {**fields, 'content': saved.content, **input_feedback_fields(saved.lineage or [])}

    now_dt = datetime.now(UTC)
    now = now_dt.isoformat()

    def build(doc_id: str) -> dict:
        return {
            **document_keys(project_id, f'DOC#{doc_id}', now, workspace=workspace),
            'document_id': doc_id,
            **fields,
            'created_at': now,
            'updated_at': now,
            **({'created_by_sub': creator_sub} if creator_sub else {}),
        }

    item = create_counted_project_child(
        projects_table, project_id, 'doc', build, now=now_dt, workspace=workspace,
    )
    return {'success': True, 'document': item}


def _is_prototype(document: dict) -> bool:
    return document.get('document_type') == 'prototype' or str(document.get('sk', '')).startswith('PROTOTYPE#')


def _refuse_decision_edit(document: dict) -> None:
    """A decision's content is rendered from its fields: edit it through its own route. A synthetic validation run
    (7.68.00) is the personas' record of one run: never edited, so nothing it says can read as a tester's."""
    if document.get('document_type') == DECISION_DOCUMENT_TYPE:
        raise ValidationError(
            'Decision records are edited through PUT /projects/{id}/decisions/{document_id}.'
        )
    if document.get('document_type') == VALIDATION_RUN_TYPE:
        raise ValidationError('A synthetic validation run is not edited: run the personas again instead.')


@tracer.capture_method
def update_document(project_id: str, document_id: str, body: dict, *,
                    proposal: ProposalSave | None = None, workspace: WorkspaceScope | None,
                    saver: Saver | None = None) -> dict:
    """Save an edit as a NEW version; the previous content stays retrievable.

    A PRD / PR/FAQ edit is the next version of its series (a new document, like a
    regeneration); a research / custom edit keeps its id and saves what it replaces
    as a revision. See ``shared.document_history``. ``proposal``: the save names the
    "Revise from comments" pass whose proposal it holds (``revise_job_id``); it is recorded
    as a revise only when ``shared.document_revision.verify_saved_proposal`` says so (else
    400), with the pass's model and prompt version. Answers the
    saved document. Saved in ``workspace`` (the deployment's when None), a proposal's pass read there too (its job
    row, the route's ``_project_job_row`` in the request's scope; since 3h-S8 part 3).

    ``saver`` (8.00.00, Q4; the route's ``document_saver``; None reads nobody, so no citation is added): the saved
    text's citations are kept to its lineage, and an autonomous caller's PR/FAQ or PRD has its quotations checked and
    counted (shared/document_save_checks.py). A focus group's keep to its own reviews, as before.
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')

    document = _source_document_item(project_id, document_id, workspace)
    _refuse_decision_edit(document)
    document_type = managed_document_type(document)
    title: str | None = None
    if 'title' in body:
        if document_type is not None:
            stored_title = document.get('base_title') or document.get('title') or 'Untitled'
            if (
                normalized_base_title(body['title'], document_type)
                != normalized_base_title(stored_title, document_type)
            ):
                raise ValidationError(
                    'Managed PRD, PR/FAQ, and prototype titles cannot change '
                    'series. Use the dedicated workflow to create a new series.'
                )
        elif not isinstance(body['title'], str) or not body['title'].strip():
            raise ValidationError('title must be a non-empty string')
        else:
            title = body['title']
    if 'content' in body and _is_prototype(document):
        raise ValidationError(
            'Prototype content is stored in S3 and cannot be updated through '
            'generic document CRUD. Use the prototype revision workflow.'
        )
    saved = None
    if isinstance(body.get('content'), str):
        content, saved = _checked_text(document, body['content'], saver)
        # A retry with no edit_id is keyed on the text it sent, never on the checked text: a quote's judgement may
        # differ between two tries (the evidence read's time budget), which would make a retry a second version
        # (REVIEW-3 documents-01).
        edit_id = body['edit_id'] if body.get('edit_id') is not None else content_edit_id(body['content'])
        body = {**body, 'content': content, 'edit_id': edit_id}
    revise = None
    # An unchanged save is edit_document's no-op, whatever pass it names.
    if proposal is not None and not saves_nothing(document, body, title):
        content = body.get('content') if isinstance(body.get('content'), str) else document.get('content') or ''
        revise = verify_saved_proposal(proposal, project_id=project_id, document=document, content=str(content))
    return edit_document(projects_table, project_id, document, body, now=now_iso(), title=title, revise=revise,
                         workspace=workspace, lineage=saved.lineage if saved else None,
                         quote_counts=saved.counts if saved else None)


#: The longest text the quotation check reads for a preview: the assistant's ``update_document`` bound
#: (lambda/stream/src/assistant/tools/client/project.ts ``MAX_CONTENT_CHARS``, a test holds the two equal).
MAX_CHECKED_TEXT_CHARS: Final = 200_000


def _checked_text(document: Mapping[str, Any], content: str, saver: Saver | None) -> tuple[str, SavedText | None]:
    """``content`` as a save over ``document`` stores it: a saved focus group's cites only the reviews its lineage
    names (focus_group_documents); any other changed text is checked (shared/document_save_checks.py, with what
    ``saver`` checks); an unchanged text is stored as it is."""
    citable = citable_ids(dict(document))
    if citable is not None:
        return cited_only(content, citable), None
    if content == (document.get('content') or ''):
        return content, None
    saved = checked_save(document, content, saver)
    return saved.content, saved


@tracer.capture_method
def check_document_text(project_id: str, document_id: str, body: dict, *, workspace: WorkspaceScope | None,
                        saver: Saver) -> dict:
    """The text ``body['content']`` would be stored as over the document, checked as a model's text is (8.00.00,
    Q5; ``POST /projects/{id}/documents/{document_id}/quote-check``): the same checks as a save (``_checked_text``),
    with ``saver`` the route's autonomous one, so a PR/FAQ's, PRD's or custom document's quotations are judged
    against its own reviews as the caller may see them. Writes nothing. The assistant's ``update_document`` card
    shows this text, so the person approves exactly what their save then stores (its checks leave it as it is).
    Refuses what the save refuses (a decision, a validation run, a prototype)."""
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    content = body.get('content')
    if not isinstance(content, str) or not content or len(content) > MAX_CHECKED_TEXT_CHARS:
        raise ValidationError(f'content must be a non-empty string of at most {MAX_CHECKED_TEXT_CHARS} characters')
    document = _source_document_item(project_id, document_id, workspace)
    _refuse_decision_edit(document)
    if _is_prototype(document):
        raise ValidationError('Prototype content is not edited as text. Use the prototype revision workflow.')
    checked, saved = _checked_text(document, content, saver)
    counts = saved.counts if saved is not None else None
    return {'success': True, 'content': checked, 'quotes': counts.as_block() if counts is not None else None}


@tracer.capture_method
def check_new_document_text(project_id: str, body: dict, *, saver: Saver) -> dict:
    """The text ``body['content']`` a new custom document would be created with, checked as a model's text is
    (REVIEW-3 documents-01; ``POST /projects/{id}/documents/quote-check``): ``check_document_text``'s checks over no
    stored document (shared/document_save_checks.py ``checked_save`` of a new custom document, ``create_document``'s),
    its citations kept to the reviews the caller may see and its quotations judged against them (``saver`` the route's
    autonomous one). Writes nothing. The assistant's ``create_document`` card shows this text, so the person approves
    exactly what their create then stores (its checks leave it as it is). ``project_id``: the project the route's
    access middleware gated (edit, as the create), named in the answer so the card's reader knows whose check it
    holds."""
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    content = body.get('content')
    if not isinstance(content, str) or not content or len(content) > MAX_CHECKED_TEXT_CHARS:
        raise ValidationError(f'content must be a non-empty string of at most {MAX_CHECKED_TEXT_CHARS} characters')
    saved = checked_save({'document_type': CUSTOM_DOC_TYPE}, content, saver)
    return {'success': True, 'project_id': project_id, 'content': saved.content,
            'quotes': saved.counts.as_block() if saved.counts is not None else None}


@tracer.capture_method
def get_document_versions(project_id: str, document_id: str, *, workspace: WorkspaceScope | None) -> dict:
    """The document's versions (in ``workspace``), newest first (content included, for open / compare)."""
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    source = _source_document_item(project_id, document_id, workspace)
    return {'success': True, **list_document_versions(projects_table, project_id, source, workspace=workspace)}


def stored_document_type(project_id: str, document_id: str, *, workspace: WorkspaceScope | None) -> str | None:
    """The type the AI-writing gate reads of a stored document (404 when absent): its managed type (prd / prfaq /
    prototype), else ``custom`` for a custom document (8.00.00: an autonomous edit of one is gated too; a ``DOC#`` row
    that names no type is the oldest custom documents' shape, read as one so the gate fails closed), else None."""
    item = _source_document_item(project_id, document_id, workspace)
    managed = managed_document_type(item)
    if managed is not None:
        return managed
    stored = item.get('document_type')
    if stored == CUSTOM_DOC_TYPE or (stored is None and str(item.get('sk', '')).startswith('DOC#')):
        return CUSTOM_DOC_TYPE
    return None


def prototype_store(*, workspace: WorkspaceScope | None) -> PrototypeStore:
    """Where this Lambda's prototype versions and drafts live in ``workspace`` (the pin forms are in the aggregates
    table)."""
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    pins_table = get_aggregates_table()
    if not pins_table:
        raise ConfigurationError('Aggregates table not configured')
    # A workspace's pin forms claim their public lookup rows in voc-workspaces (the store refuses one without them).
    lookups = configured_table(get_workspaces_table(), 'Workspaces') if workspace is not None else None
    return PrototypeStore(table=projects_table, pins_table=pins_table, s3=get_s3_client(),
                          bucket=os.environ.get('RAW_DATA_BUCKET', ''),
                          api_base=os.environ.get(PIN_SUBMIT_API_BASE_ENV), workspace=workspace, lookups=lookups)


def prototype_document(project_id: str, document_id: str, *, workspace: WorkspaceScope | None) -> dict:
    """The ``PROTOTYPE#`` row ``document_id`` names in ``workspace``'s project; 404 for anything else (another
    scope's row of the same ids included)."""
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    return project_row(projects_table, project_id, f'PROTOTYPE#{document_id}', 'Prototype not found', workspace=workspace)


def signed_prototype_document(item: dict, project_id: str, *, workspace: WorkspaceScope | None) -> dict:
    """A prototype row as a route answers it: with the fresh signed URL the project read would mint (a workspace's on
    its own ``/ws/{ws}/prototypes/`` path, 3h-S7)."""
    return _with_signed_prototype_url(dict(item), project_id, workspace=workspace)


@tracer.capture_method
def restore_document(project_id: str, document_id: str, version_id: str, body: dict, *,
                     actor: Mapping[str, str], workspace: WorkspaceScope | None, saver: Saver | None = None) -> dict:
    """Restore = a new version with an earlier version's content (in ``workspace``, the deployment's when None).

    A prototype's is Back to vN (docs/prototype-builder.md): vN's HTML as a new version
    with its own pin form (shared/prototype_versions.py; the pin forms live in the
    aggregates table), recorded ``edited_by`` ``actor``, in ``workspace`` (its rows, its object under ``ws/{ws}/``
    and its own pin form, since 3h-S7's part 2c).

    ``saver`` (8.00.00, Q4): whose read keeps the restored text's citations to its lineage (None reads nobody).
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    document = _source_document_item(project_id, document_id, workspace)
    _refuse_decision_edit(document)
    if managed_document_type(document) == 'prototype':
        answer = restore_prototype_version(prototype_store(workspace=workspace), project_id, document, version_id,
                                           body, now=now_iso(), actor=actor)
        # The SPA shows the answered row at once: it needs the fresh signed URL the project read would mint.
        return {**answer, 'document': _with_signed_prototype_url(dict(answer['document']), project_id, workspace)}
    return restore_document_version(projects_table, project_id, document, version_id, body,
                                    now=now_iso(), workspace=workspace, visible=saver.visible if saver else None)


@tracer.capture_method
def delete_document(
    project_id: str, document_id: str, _attempt: int = 0, *, workspace: WorkspaceScope | None,
    actor: Mapping[str, str] | None = None,
) -> dict:
    """Delete one document of ``workspace``'s project (None: the deployment's) without discarding version-allocation
    history.

    An unmanaged document's saved revisions and a prototype's HTML (every version, ``workspace``'s object under
    ``ws/{ws}/`` since 3h-S7's part 2b) go with it; the delete is recorded before it runs (``_record_document_delete``:
    a record that cannot be written deletes nothing, the 503) and the documents that cited it say so
    (``_after_document_deleted``). A prototype's pin form stays, as the deployment's does (only the forms page
    deletes one).
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')

    project_key = project_pk(project_id, workspace=workspace)
    items = _query_partition_items(project_key)
    document = _require_document(next(
        (
            item for item in items
            if item.get('document_id') == document_id
        ),
        None,
    ))
    sk = _stored_document_sort_key(document)

    project_documents = [
        item for item in items
        if isinstance(item.get('sk'), str)
        and item['sk'].startswith(_DOCUMENT_SORT_KEY_PREFIXES)
    ]
    remaining_document_count = max(0, len(project_documents) - 1)
    project_meta = next(
        (
            item for item in items
            if item.get('sk') == 'META'
        ),
        {},
    )

    document_type = document.get('document_type')
    is_managed = (
        isinstance(document_type, str)
        and document_type in VERSIONED_DOCUMENT_TYPES
    ) or sk.startswith(('PRD#', 'PRFAQ#', 'PROTOTYPE#'))
    if is_managed:
        # Persist the complete snapshot before removing one managed row. This
        # keeps surviving legacy siblings on their assigned versions. Counters
        # and assignment rows intentionally remain as allocation history.
        persist_legacy_document_versions(
            projects_table, project_id, project_documents, workspace=workspace,
        )
        allocation_id = document.get('version_allocation_id')
        if isinstance(allocation_id, str) and allocation_id:
            preserve_versioned_document_allocation(
                projects_table, project_id, document, workspace=workspace,
            )

    # Recorded before the delete (8.00.00, G115): a record that cannot be written deletes nothing (the 503).
    _record_document_delete(project_id, document_id, revisions=not is_managed, actor=actor, workspace=workspace)
    try:
        table_name = projects_table_name(projects_table)
    except ValueError as error:
        raise ConfigurationError('Projects table name not configured') from error

    now = now_iso()
    count_condition = 'attribute_not_exists(document_count)'
    count_values = {
        **PROJECT_WRITABLE_ATTRIBUTE_VALUES,
        ':remaining': remaining_document_count,
        ':now': now,
    }
    if 'document_count' in project_meta:
        count_condition = 'document_count = :observed_count'
        count_values[':observed_count'] = project_meta['document_count']

    transaction = [
        {
            'Delete': {
                'TableName': table_name,
                'Key': {'pk': project_key, 'sk': sk},
                'ConditionExpression': (
                    'attribute_exists(pk) AND attribute_exists(sk) '
                    'AND document_id = :document_id'
                ),
                'ExpressionAttributeValues': {':document_id': document_id},
            },
        },
        {
            'Update': {
                'TableName': table_name,
                'Key': {'pk': project_key, 'sk': 'META'},
                'UpdateExpression': (
                    'SET document_count = :remaining, updated_at = :now'
                ),
                'ConditionExpression': (
                    f'{PROJECT_WRITABLE_CONDITION} AND {count_condition}'
                ),
                'ExpressionAttributeNames': dict(
                    PROJECT_WRITABLE_ATTRIBUTE_NAMES,
                ),
                'ExpressionAttributeValues': count_values,
            },
        },
    ]
    try:
        projects_table.meta.client.transact_write_items(
            TransactItems=transaction,
        )
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'TransactionCanceledException':
            raise
        current = projects_table.get_item(
            Key={'pk': project_key, 'sk': sk},
            ConsistentRead=True,
        ).get('Item')
        if not current or current.get('document_id') != document_id:
            raise NotFoundError('Document no longer exists') from error
        current_meta_response = projects_table.get_item(
            Key=project_meta_key(project_id, workspace=workspace),
            ConsistentRead=True,
        )
        current_meta = (
            current_meta_response.get('Item')
            if isinstance(current_meta_response, dict)
            else None
        )
        if (
            not is_project_tombstone(current_meta)
            and _attempt + 1 < DOCUMENT_DELETE_ATTEMPTS
        ):
            # The retry re-runs managed preparation intentionally: legacy
            # migration is assignment/lease-idempotent and allocation-history
            # preservation is conditional winner-checked. Both have focused
            # replay tests in shared/test/test_document_versions.py.
            return delete_document(project_id, document_id, _attempt + 1, workspace=workspace, actor=actor)
        raise ServiceError(
            'Document could not be deleted because the project is being deleted '
            'or its document count changed repeatedly.'
        ) from error

    if not is_managed:
        _delete_saved_revisions(project_id, document_id, workspace=workspace)
    _after_document_deleted(project_id, document_id, sk, workspace=workspace)
    return {'success': True}


def _delete_prototype_html(project_id: str, document_id: str, *, workspace: WorkspaceScope | None) -> None:
    """Best effort: every version of a deleted prototype's HTML object, ``workspace``'s (under ``ws/{ws}/``)."""
    bucket = os.environ.get('RAW_DATA_BUCKET', '')
    if not bucket:
        return
    try:
        refused = delete_every_version(get_s3_client(), bucket,
                                       prototype_s3_key(project_id, document_id, workspace=workspace), exact=True)
    except Exception:
        logger.exception('Could not delete the HTML of a deleted prototype',
                         extra={'project_id': project_id, 'document_id': document_id})
        return
    _report_failed_deletes(refused, project_id, 'prototype versions')


def _record_document_delete(project_id: str, document_id: str, *, revisions: bool, actor: Mapping[str, str] | None,
                            workspace: WorkspaceScope | None) -> None:
    """The ``AUDIT#delete`` rows of a document's delete (naming ``workspace``), and of its saved revisions' when they go
    with it, written BEFORE it, once each (``record_before_delete``: the delete's own retry writes no second row);
    ``DeleteNotRecorded`` (503) when one cannot be written, nothing deleted."""
    target = delete_target(workspace, project_id=project_id, document_id=document_id)
    record_id = scoped_record_id(workspace, project_id, document_id)
    record_before_delete(projects_table, kind='document', record_id=record_id, target=target, actor=actor)
    if revisions:
        record_before_delete(projects_table, kind='document_revisions', record_id=record_id, target=target,
                             actor=actor)


def _after_document_deleted(project_id: str, document_id: str, sort_key: str, *,
                            workspace: WorkspaceScope | None) -> None:
    """What follows a committed document delete (its records were written before it: ``_record_document_delete``):
    its prototype HTML (``workspace``'s object), the citing documents (``workspace``'s)."""
    if sort_key.startswith('PROTOTYPE#'):
        _delete_prototype_html(project_id, document_id, workspace=workspace)
    mark_citing_documents(projects_table, project_id, [DeletedSource('document', document_id)], deleted_at=now_iso(),
                          workspace=workspace)


def _delete_saved_revisions(project_id: str, document_id: str, *, workspace: WorkspaceScope | None) -> None:
    """Best effort: an unmanaged document's earlier versions go with it.

    The document is already gone, so a failure only leaves revision rows that the
    project delete sweeps with the version partition; it must not fail this call.
    """
    try:
        delete_document_revisions(projects_table, project_id, document_id, workspace=workspace)
    except Exception:
        logger.exception('Could not delete the saved revisions of a deleted document',
                         extra={'project_id': project_id, 'document_id': document_id})


# ============================================================================
# Document duplication (copy into another project — never move or delete)
# ============================================================================

# Identity, keys and storage pointers a copy must never inherit from its source.
_DUPLICATE_DROPPED_FIELDS = frozenset({
    'pk', 'sk', 'gsi1pk', 'gsi1sk', 'document_id', 'title', 'base_title', 'version',
    'version_allocation_id', 'prototype_etag', 'prototype_version_id', 'prototype_url',
    'created_at', 'updated_at', 'job_id',
    # A workspace version's own pin form id: never the source's. A prototype copy names its own (G234,
    # ``_copy_prototype_html``); a deployment copy's row names none and is read with the deployment's formula.
    PIN_FORM_FIELD,
})
_MANAGED_DUPLICATE_TYPES = {'PRD#': 'prd', 'PRFAQ#': 'prfaq', 'PROTOTYPE#': 'prototype'}


def _source_document_item(project_id: str, document_id: str, workspace: WorkspaceScope | None) -> dict:
    sk = _stored_document_sort_key(_find_document(project_id, document_id, workspace))
    item = projects_table.get_item(
        Key={'pk': project_pk(project_id, workspace=workspace), 'sk': sk}, ConsistentRead=True,
    ).get('Item')
    if not isinstance(item, dict) or item.get('document_id') != document_id:
        raise NotFoundError('Document not found')
    return item


def _copy_prototype_html(source: dict, source_project: str, target_project: str, target_doc: str, title: str, *,
                         workspace: WorkspaceScope | None) -> dict[str, str]:
    """The source prototype's HTML as the copy's own page, within ``workspace`` (both keys its own, under ``ws/{ws}/``
    in a workspace); the source is untouched. G234: never the source's bytes as they are, whose widget names the
    source's pin form: the copy gets its own form and widget and its own ``pin-submit-url`` (so its standalone page
    gets the prototype CSP's ``connect-src``), as a new version does (shared/prototype_versions.py
    ``page_with_own_form``). The row fields it answers: the object's identity and, in a workspace, the copy's form.

    The HTML is the source row's (``version_html``: its object, or the HTML the oldest rows keep inline; an early
    screen spec is a 400, an object gone a 404); any other failure to read it asks for a retry."""
    store = prototype_store(workspace=workspace)
    try:
        html = version_html(store.s3, store.bucket, source_project, source, workspace=workspace)
    except ClientError as error:
        logger.exception('Prototype copy failed')
        raise ServiceError('Could not copy the prototype. Please retry.') from error
    return page_with_own_form(store, target_project, target_doc, title, html, now=now_iso())


def _duplicate_summary(item: dict, target_project_id: str) -> dict:
    return {
        'project_id': target_project_id,
        'document_id': item.get('document_id'),
        'document_type': item.get('document_type'),
        'title': item.get('title'),
    }


@tracer.capture_method
def duplicate_document(project_id: str, document_id: str, target_project_id: str, *,
                       workspace: WorkspaceScope | None) -> dict:
    """Copy one document into ``target_project_id``, both projects of ``workspace`` (the deployment's when None).

    Access (edit on BOTH projects) is the route's job. The copy is idempotent:
    the target id derives from (source project, document, target), so a retry —
    or an agent re-running the same step — returns the existing copy instead of
    a second one. Managed types (PRD, PR/FAQ, prototype) join the target's
    version series for their title; the prototype HTML is copied to the
    target's own S3 key (``workspace``'s, under ``ws/{ws}/``, since 3h-S7's
    part 2c). The source document is never modified.
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    if target_project_id == project_id:
        raise ValidationError('target_project_id must name a different project')
    source = _source_document_item(project_id, document_id, workspace)
    sk = str(source['sk'])
    allocation_id = f'duplicate:{project_id}:{document_id}'
    now = now_iso()
    fields = {key: value for key, value in source.items() if key not in _DUPLICATE_DROPPED_FIELDS}
    fields.update({
        **document_listing(target_project_id, now, workspace=workspace),
        'created_at': now,
        'updated_at': now,
        'duplicated_from': {'project_id': project_id, 'document_id': document_id},
    })
    managed_type = next(
        (doc_type for prefix, doc_type in _MANAGED_DUPLICATE_TYPES.items() if sk.startswith(prefix)),
        None,
    )
    if managed_type is not None:
        title, _ = split_versioned_title(source.get('base_title') or source.get('title') or 'Untitled')
        if managed_type == 'prototype':
            existing = get_versioned_document_by_allocation(
                projects_table, target_project_id, 'prototype', allocation_id, workspace=workspace,
            )
            if existing is not None:
                return {'success': True, 'document': _duplicate_summary(existing, target_project_id)}
            target_doc = versioned_document_id(target_project_id, 'prototype', allocation_id)
            fields.update(_copy_prototype_html(source, project_id, target_project_id, target_doc, title,
                                               workspace=workspace))
        item = persist_versioned_document(
            projects_table, target_project_id, managed_type, title, allocation_id, fields, workspace=workspace,
        )
        return {'success': True, 'document': _duplicate_summary(item, target_project_id)}

    prefix = sk[: sk.index('#') + 1]
    digest = hashlib.sha256(f'{allocation_id}|{target_project_id}'.encode()).hexdigest()[:20]
    new_id = f'dup_{digest}'
    item = {
        **fields,
        'pk': project_pk(target_project_id, workspace=workspace),
        'sk': f'{prefix}{new_id}',
        'document_id': new_id,
        'title': source.get('title') or 'Untitled',
    }
    try:
        put_project_item_and_increment(projects_table, target_project_id, item, 'document_count',
                                       workspace=workspace)
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'TransactionCanceledException':
            raise
        existing = projects_table.get_item(
            Key={'pk': item['pk'], 'sk': item['sk']}, ConsistentRead=True,
        ).get('Item')
        if not existing:
            raise ServiceError('The target project is not accepting documents') from error
        item = existing
    return {'success': True, 'document': _duplicate_summary(item, target_project_id)}


#: Every field a persona edit may set (``update_persona``), in the order it sets them.
PERSONA_UPDATABLE_FIELDS: Final = (
    'name', 'tagline', 'confidence',
    'identity', 'goals_motivations', 'pain_points', 'behaviors',
    'context_environment', 'quotes', 'scenario', 'research_notes',
    'avatar_url', 'avatar_prompt', 'voice_id',
)


@tracer.capture_method
def update_persona(project_id: str, persona_id: str, body: dict, *, workspace: WorkspaceScope | None) -> dict:
    """Update a persona (of the project in ``workspace``) with support for all 8 sections.

    The persona it replaces is kept first, as its revision (TENETS.md D1, 8.00.00: shared/persona_history.py), in one
    transaction with the edit, conditioned on the revision read: a persona edited meanwhile is a 409, one the project
    does not hold the 404. An edit that changes no field writes nothing.
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')

    # Fix persona name if provided
    if body.get('name'):
        body['name'] = fix_persona_name(body['name'])
    # The voice it speaks with in a voice session (7.69.00): one of the model's voices, or null for its default.
    if 'voice_id' in body:
        body['voice_id'] = validated_voice_id(body['voice_id'])
    fields = {field: body[field] for field in PERSONA_UPDATABLE_FIELDS if field in body}

    stored = _stored_persona(project_id, persona_id, workspace)
    if all(field in stored and stored[field] == value for field, value in fields.items()):
        return {'success': True}
    try:
        persona_history.replace_persona(projects_table, project_id, persona_id, stored, fields, now=now_iso(),
                                        workspace=workspace)
    except ApiError:
        raise
    except Exception as e:
        logger.exception(f"Failed to update persona: {e}")
        raise ServiceError('Failed to update persona') from e
    return {'success': True}


@tracer.capture_method
def add_persona_note(project_id: str, persona_id: str, body: dict, *, workspace: WorkspaceScope | None) -> dict:
    """Add a research note to a persona (of the project in ``workspace``)."""
    if not projects_table:
        raise ConfigurationError('Projects table not configured')

    note_text = body.get('text', '')
    if not note_text:
        raise ValidationError('Note text is required')

    now_dt = datetime.now(UTC)
    now = now_dt.isoformat()
    note_id = timestamped_id('note', now_dt)

    new_note = {
        'note_id': note_id,
        'text': note_text,
        'author': body.get('author', 'anonymous'),
        'created_at': now,
        'updated_at': None,
        'tags': body.get('tags', [])
    }

    try:
        projects_table.update_item(
            Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'PERSONA#{persona_id}'},
            UpdateExpression='SET research_notes = list_append(if_not_exists(research_notes, :empty), :note), updated_at = :now',
            ConditionExpression='attribute_exists(pk) AND attribute_exists(sk)',
            ExpressionAttributeValues={
                ':note': [new_note],
                ':empty': [],
                ':now': now
            }
        )
    except Exception as e:
        _refuse_a_missing_persona(e)
        logger.exception(f"Failed to add persona note: {e}")
        raise ServiceError('Failed to add note') from e
    return {'success': True, 'note': new_note}


def set_persona_protection(project_id: str, persona_id: str, body: dict, *,
                           workspace: WorkspaceScope | None) -> dict:
    """``PUT /projects/{id}/personas/{pid}/protection``: a protected persona survives a replace run.

    ``protected`` must be a real boolean: ``"false"`` read as truthy would protect a persona the
    caller meant to release, and it would then survive every regeneration (ported from #429 by
    @aws-bryan). 404 for a persona the project does not have.
    """
    protected = body.get('protected')
    if not isinstance(protected, bool):
        raise ValidationError('protected must be true or false')
    persona_replace.set_protection(projects_table, project_id, persona_id, protected, now_iso(), workspace=workspace)
    return {'success': True, 'persona_id': persona_id, 'protected': protected}


def require_persona(project_id: str, persona_id: str, *, workspace: WorkspaceScope | None) -> None:
    """404 unless the persona exists (in ``workspace``): the regenerate route's check before its assist job starts."""
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    _stored_persona(project_id, persona_id, workspace)


@tracer.capture_method
def regenerate_persona_avatar(project_id: str, persona_id: str, *, workspace: WorkspaceScope | None) -> dict:
    """Regenerate the avatar for a persona (the assist worker's work; the route only checks and starts), in its job's
    ``workspace`` (3h-S6; None the deployment's): the persona read, the new image under that scope's avatar prefix,
    the row's update, the superseded images' sweep and the signed URL are all that scope's."""
    if not projects_table:
        raise ConfigurationError('Projects table not configured')

    item = _stored_persona(project_id, persona_id, workspace)

    # Generate new avatar, stamping the owner: a regeneration also re-stamps an
    # object written before ownership was recorded.
    avatar_result = generate_persona_avatar(item, project_id=project_id, workspace=workspace)

    if not avatar_result.get('avatar_url'):
        raise _avatar_job_error(avatar_result.get('failure'))

    # Update persona with new avatar (a new key per image, so the CDN cannot
    # serve the previous one), then sweep the images it no longer names.
    now = now_iso()
    projects_table.update_item(
        Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'PERSONA#{persona_id}'},
        # (an avatar made: the persona no longer says it could not be)
        UpdateExpression='SET avatar_url = :url, avatar_prompt = :prompt, updated_at = :now REMOVE avatar_failed',
        ConditionExpression='attribute_exists(pk) AND attribute_exists(sk)',
        ExpressionAttributeValues={
            ':url': avatar_result['avatar_url'],
            ':prompt': avatar_result['avatar_prompt'],
            ':now': now
        }
    )
    _sweep_superseded_avatar(project_id, persona_id, item.get('avatar_url'), avatar_result['avatar_url'],
                             workspace=workspace)

    # Signed for the browser, like every persona read: the stored `s3://` URI is
    # not loadable, and the SPA shows the new image straight from this answer.
    return {
        'success': True,
        'avatar_url': get_avatar_cdn_url(avatar_result['avatar_url'], workspace=workspace),
        'avatar_prompt': avatar_result['avatar_prompt']
    }


def _avatar_job_error(failure: object) -> ApiError:
    """What the regenerate-avatar job reports: the classified reason in plain words.

    ``AvatarGenerationFailed`` (424) makes the assist worker record this text as the
    job's ``error``, e.g. "Avatar generation failed: the image model ... is not enabled
    in us-west-2 for this account (AccessDeniedException)". An answer without a
    failure record keeps the bare message.
    """
    message = failure.get('message') if isinstance(failure, dict) else None
    if isinstance(message, str) and message:
        return AvatarGenerationFailed(f'Avatar generation failed: {message}')
    return ServiceError('Avatar generation failed')


def _sweep_superseded_avatar(project_id: str, persona_id: str, previous_url: object, current_url: str, *,
                             workspace: WorkspaceScope | None) -> None:
    """Best effort: remove the persona's earlier images now that ``current_url`` is saved, only keys under
    ``workspace``'s avatar prefix (``avatar_key_from_uri`` refuses any other)."""
    bucket = os.environ.get('RAW_DATA_BUCKET', '')
    keep = avatar_key_from_uri(current_url, bucket, workspace=workspace) if bucket else None
    if keep is None:
        return
    delete_superseded_avatars(
        get_s3_client(), bucket, persona_id, keep=keep, project_id=project_id,
        previous_key=avatar_key_from_uri(previous_url, bucket, workspace=workspace), workspace=workspace,
    )


#: Where the project-counter Update sits in delete_persona's transaction.
_PERSONA_DELETE_COUNTER_INDEX = 1


def _persona_delete_transaction(
    table_name: str, project_id: str, persona_id: str, now: str, *, floor: bool, workspace: WorkspaceScope | None,
) -> list[dict]:
    """Delete one persona and move the project's ``persona_count`` with it.

    The ordinary write decrements, guarded by ``persona_count >= :one`` so the
    counter can never go negative. ``floor`` is the write for a counter that has
    already drifted to zero or was never set (a legacy project): the persona
    still goes, and the counter is pinned at zero instead of decremented.
    """
    if floor:
        update_expression = 'SET persona_count = :zero, updated_at = :now'
        counter_condition = '(attribute_not_exists(persona_count) OR persona_count < :one)'
        counter_values = {':zero': 0, ':one': 1}
    else:
        update_expression = 'SET persona_count = persona_count - :one, updated_at = :now'
        counter_condition = 'persona_count >= :one'
        counter_values = {':one': 1}
    return [
        {
            'Delete': {
                'TableName': table_name,
                'Key': {
                    'pk': project_pk(project_id, workspace=workspace),
                    'sk': f'PERSONA#{persona_id}',
                },
                'ConditionExpression': (
                    'attribute_exists(pk) AND attribute_exists(sk)'
                ),
            },
        },
        {
            'Update': {
                'TableName': table_name,
                'Key': project_meta_key(project_id, workspace=workspace),
                'UpdateExpression': update_expression,
                'ConditionExpression': (
                    f'{PROJECT_WRITABLE_CONDITION} AND {counter_condition}'
                ),
                'ExpressionAttributeNames': dict(
                    PROJECT_WRITABLE_ATTRIBUTE_NAMES,
                ),
                'ExpressionAttributeValues': {
                    **PROJECT_WRITABLE_ATTRIBUTE_VALUES,
                    **counter_values,
                    ':now': now,
                },
            },
        },
    ]


def _only_the_counter_refused(error: Exception) -> bool:
    """True when a cancelled persona delete failed on the counter guard alone.

    The persona row's own entry was fine (``None`` in ``cancellation_codes``), so
    the persona exists and only the project update refused: a drifted counter, or
    a project that is being deleted. The floor write re-checks writability, so
    retrying it is safe in both cases. Anything else (another error, too few
    entries, any other code) answers False and is reported as is.
    """
    codes = cancellation_codes(error)
    return (codes[:1] == [None] and len(codes) > _PERSONA_DELETE_COUNTER_INDEX
            and codes[_PERSONA_DELETE_COUNTER_INDEX] == CONDITION_FAILED)


def _persona_name(project_id: str, persona_id: str, *, workspace: WorkspaceScope | None) -> str | None:
    """The persona's name (a fictional archetype), read before a delete; None when unreadable (the delete goes on, its
    transaction decides). A read that finds no persona is the persona's 404, so the delete writes nothing."""
    try:
        response = projects_table.get_item(
            Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'PERSONA#{persona_id}'},
            # sk too: every row has one, so a persona without a name still reads as there; strongly, so one written
            # a moment ago is never refused as missing (the 404 below stops the delete).
            ProjectionExpression='#name, sk', ExpressionAttributeNames={'#name': 'name'}, ConsistentRead=True,
        )
    except ClientError:
        return None
    if isinstance(response, dict) and not response.get('Item'):
        raise NotFoundError('Persona not found')
    item = response.get('Item') if isinstance(response, dict) else None
    name = item.get('name') if isinstance(item, dict) else None
    return name if isinstance(name, str) and name else None


def _record_persona_deletes(project_id: str, persona_ids: list[str], *, kind: str, actor: Mapping[str, str] | None,
                            workspace: WorkspaceScope | None) -> None:
    """Each persona's ``AUDIT#delete`` row (naming ``workspace``), written BEFORE its delete, once
    (``record_before_delete``, 8.00.00, G115); ``DeleteNotRecorded`` (503) when one cannot be written, and the caller
    deletes nothing more. The row records the decision to delete: a persona protected in the moment between it and
    the replace's conditional delete is kept beside it."""
    for persona_id in persona_ids:
        record_before_delete(projects_table, kind=kind, record_id=scoped_record_id(workspace, project_id, persona_id),
                             target=delete_target(workspace, project_id=project_id, persona_id=persona_id),
                             actor=actor)


def _after_personas_deleted(project_id: str, deleted: list[DeletedSource], *, workspace: WorkspaceScope | None) -> None:
    """Mark ``workspace``'s documents that cited a deleted persona (``shared.deleted_sources``); each delete was
    recorded before it ran (``_record_persona_deletes``, 8.00.00)."""
    if not deleted:
        return
    mark_citing_documents(projects_table, project_id, deleted, deleted_at=now_iso(), workspace=workspace)


@tracer.capture_method
def delete_persona(project_id: str, persona_id: str, *, workspace: WorkspaceScope | None,
                   actor: Mapping[str, str] | None = None) -> dict:
    """Delete a persona of ``workspace``'s project (None: the deployment's), keeping the project's ``persona_count``
    at zero or above.

    The delete is recorded first (``_record_persona_deletes``, 8.00.00: a record that cannot be written is the 503 and
    deletes nothing); then its avatar objects (every version, under the scope's avatar prefix) and saved revisions go
    BEFORE its row (shared/persona_delete.py ``delete_persona_objects``: one the bucket refused is the 500, the persona
    kept for the retry); then the row, and the documents that were written from it gain a ``deleted_sources`` entry
    and its review threads an ``author_deleted_at`` mark (``mark_persona_threads``). A persona the project does not
    hold is its 404 ("Persona not found", as the read answers), before any write.
    """
    if not projects_table:
        raise ConfigurationError('Projects table not configured')

    name = _persona_name(project_id, persona_id, workspace=workspace)
    kind = 'company_persona' if is_company_container(project_id) else 'persona'
    # Recorded before the delete (8.00.00, G115): a record that cannot be written deletes nothing (the 503).
    _record_persona_deletes(project_id, [persona_id], kind=kind, actor=actor, workspace=workspace)
    # Its objects next (8.00.00, G117): a refused one stops the delete here, the persona kept for the retry.
    delete_persona_objects(projects_table, project_id, persona_id, s3=get_s3_client, workspace=workspace)
    try:
        now = now_iso()
        table_name = projects_table_name(projects_table)
        transact = projects_table.meta.client.transact_write_items
        try:
            transact(TransactItems=_persona_delete_transaction(
                table_name, project_id, persona_id, now, floor=False, workspace=workspace,
            ))
        except ClientError as error:
            if not _only_the_counter_refused(error):
                raise
            logger.warning(
                "persona_count was already zero or unset; deleting the persona and flooring it",
                extra={'project_id': project_id},
            )
            transact(TransactItems=_persona_delete_transaction(
                table_name, project_id, persona_id, now, floor=True, workspace=workspace,
            ))

    except Exception as e:
        logger.exception(f"Failed to delete persona: {e}")
        raise ServiceError('Failed to delete persona') from e
    _after_personas_deleted(project_id, [DeletedSource('persona', persona_id, name)], workspace=workspace)
    mark_persona_threads(projects_table, project_id, persona_id, deleted_at=now_iso(), workspace=workspace)
    return {'success': True}


# ============================================
# Project sharing: visibility, members, ownership
# ============================================
#
# Authorization (who may call these) is decided by the route gate in
# projects_handler.py; these functions validate input and perform guarded
# writes. Every write carries PROJECT_WRITABLE_CONDITION so a tombstoned
# project can never be re-shared, and member writes address `members.#sub`
# through ExpressionAttributeNames because a Cognito sub is not a legal bare
# attribute-path token.

MAX_CANDIDATE_QUERY_LENGTH = 64
MIN_CANDIDATE_QUERY_LENGTH = 3
MAX_CANDIDATE_RESULTS = 20
#: A member search's directory pages: Cognito's largest ``ListUsers`` page, at most this many pages a prefix.
CANDIDATE_PAGE_SIZE = 60
MAX_CANDIDATE_PAGES = 3
MAX_USER_SUB_LENGTH = 128
# Characters that would let a value escape the quoted Cognito ListUsers filter.
_COGNITO_FILTER_FORBIDDEN = ('"', '\\')


def _user_pool_id() -> str:
    pool_id = os.environ.get('USER_POOL_ID', '').strip()
    if not pool_id:
        raise ConfigurationError('User pool not configured')
    return pool_id


def _error_code(error: ClientError) -> str:
    return str(error.response.get('Error', {}).get('Code') or '')


def _is_conditional_failure(error: ClientError) -> bool:
    return _error_code(error) == 'ConditionalCheckFailedException'


def _is_missing_member_failure(error: ClientError) -> bool:
    """A member-path write refused because the member (or the map) is absent.

    A nested path under a missing ``members`` map is a ValidationException
    rather than a condition failure, so both mean "not a member".
    """
    return _error_code(error) in ('ConditionalCheckFailedException', 'ValidationException')


def _member_limit_error() -> ValidationError:
    return ValidationError(
        f'A project can have at most {project_access.MAX_PROJECT_MEMBERS} members'
    )


@tracer.capture_method
def read_project_meta(project_id: str, *, workspace: WorkspaceScope | None) -> dict:
    """Strongly consistent META read (in ``workspace``); missing or tombstoned -> 404."""
    if not projects_table:
        raise ConfigurationError('Projects table not configured')
    response = projects_table.get_item(
        Key=project_meta_key(project_id, workspace=workspace), ConsistentRead=True,
    )
    meta = response.get('Item') if isinstance(response, dict) else None
    if not isinstance(meta, dict) or is_project_tombstone(meta):
        raise NotFoundError('Project not found')
    return meta


def _guarded_meta_update(
    project_id: str,
    update_expression: str,
    *,
    workspace: WorkspaceScope | None,
    condition: str = '',
    names: dict | None = None,
    values: dict | None = None,
    return_values: str = 'NONE',
) -> dict:
    """update_item on META (in ``workspace``) under PROJECT_WRITABLE_CONDITION (+ ``condition``).

    Lets ClientError (including ConditionalCheckFailedException) propagate so
    each caller can classify its own failure.
    """
    full_condition = PROJECT_WRITABLE_CONDITION
    if condition:
        full_condition = f'({full_condition}) AND ({condition})'
    params = {
        'Key': project_meta_key(project_id, workspace=workspace),
        'UpdateExpression': update_expression,
        'ConditionExpression': full_condition,
        'ExpressionAttributeNames': {**PROJECT_WRITABLE_ATTRIBUTE_NAMES, **(names or {})},
        'ExpressionAttributeValues': {**PROJECT_WRITABLE_ATTRIBUTE_VALUES, **(values or {})},
        'ReturnValues': return_values,
    }
    return projects_table.update_item(**params)


def _ensure_members_map(project_id: str, meta: dict, workspace: WorkspaceScope | None) -> None:
    """Legacy META has no ``members`` map, and `SET members.#sub` needs one."""
    if isinstance(meta.get('members'), dict):
        return
    try:
        _guarded_meta_update(
            project_id,
            'SET #members = :empty',
            workspace=workspace,
            condition='attribute_not_exists(#members)',
            names={'#members': 'members'},
            values={':empty': {}},
        )
    except ClientError as error:
        if not _is_conditional_failure(error):
            raise
        # Either a concurrent writer created the map (fine) or the project is
        # gone; the re-read distinguishes the two.
        read_project_meta(project_id, workspace=workspace)


# --------------------------------------------
# Visibility
# --------------------------------------------

@tracer.capture_method
def set_project_visibility(project_id: str, body: object, *, workspace: WorkspaceScope | None) -> dict:
    """``public`` (in a workspace: every member of the workspace) or ``private``, on the project in ``workspace``."""
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object')
    visibility = _validated_visibility(body.get('visibility'))
    try:
        _guarded_meta_update(
            project_id,
            'SET #visibility = :visibility, updated_at = :now',
            workspace=workspace,
            names={'#visibility': 'visibility'},
            values={':visibility': visibility, ':now': now_iso()},
        )
    except ClientError as error:
        if _is_conditional_failure(error):
            raise NotFoundError('Project not found') from error
        raise
    return {'success': True, 'visibility': visibility}


# --------------------------------------------
# Cognito user lookup
# --------------------------------------------

def _validated_filter_value(raw: object, field: str, max_length: int) -> str:
    if not isinstance(raw, str):
        raise ValidationError(f'{field} must be a string')
    value = raw.strip()
    if len(value) > max_length:
        raise ValidationError(f'{field} must be at most {max_length} characters')
    if any(char in value for char in _COGNITO_FILTER_FORBIDDEN):
        raise ValidationError(f'{field} contains unsupported characters')
    return value


def _validated_user_sub(raw: object) -> str:
    sub = _validated_filter_value(raw, 'sub', MAX_USER_SUB_LENGTH)
    if not sub or project_access.is_synthetic_subject(sub):
        raise ValidationError('sub must identify a user')
    return sub


def _public_user(user: dict) -> dict | None:
    """Only sub/username/email/name ever leave this module; None if unusable."""
    if user.get('Enabled') is False:
        return None
    attributes = {
        attr.get('Name'): attr.get('Value')
        for attr in user.get('Attributes', [])
        if isinstance(attr, dict)
    }
    sub = attributes.get('sub')
    if not isinstance(sub, str) or not sub:
        return None
    return {
        'sub': sub,
        'username': str(user.get('Username') or ''),
        'email': str(attributes.get('email') or ''),
        'name': str(attributes.get('name') or ''),
    }


def _list_users_page(filter_expression: str | None, limit: int, token: str | None = None) -> tuple[list[dict], str | None]:
    """One page of the directory (``ListUsers``): its usable users and the token of the next page (None: the last)."""
    params = {'UserPoolId': _user_pool_id(), 'Limit': limit}
    if filter_expression:
        params['Filter'] = filter_expression
    if token:
        params['PaginationToken'] = token
    try:
        response = _get_cognito_client().list_users(**params)
    except ClientError as error:
        logger.exception('Cognito ListUsers failed')
        raise ServiceError('Could not look up users') from error
    users = [_public_user(user) for user in response.get('Users', [])]
    following = response.get('PaginationToken')
    return [user for user in users if user], following if isinstance(following, str) and following else None


def _list_users(filter_expression: str | None, limit: int) -> list[dict]:
    return _list_users_page(filter_expression, limit)[0]


def _resolve_user(sub: str) -> dict:
    users = [user for user in _list_users(f'sub = "{sub}"', 1) if user['sub'] == sub]
    if not users:
        raise NotFoundError('User not found')
    return users[0]


#: Who a workspace's project can have as a member or an owner: that workspace's current members only (the gate would
#: give anyone else nothing there).
NOT_A_WORKSPACE_MEMBER = 'Only a member of this workspace can be added to its projects'


def _require_workspace_member(sub: str, workspace: WorkspaceScope | None) -> None:
    """400 unless ``sub`` is a current member of ``workspace`` (their ``MEMBER#`` row, read strongly consistent);
    nothing to check for the deployment's project."""
    if workspace is not None and not is_workspace_member(workspace, sub):
        raise ValidationError(NOT_A_WORKSPACE_MEMBER)


@dataclass
class _CandidateWalk:
    """What a member search found so far: the invitable users by sub, the subs already judged, and whether a walk
    stopped at its bound with pages left (``cut``)."""

    excluded: set[str]
    workspace: WorkspaceScope | None
    users: dict[str, dict] = dataclass_field(default_factory=dict)
    judged: set[str] = dataclass_field(default_factory=set)
    cut: bool = False

    @property
    def full(self) -> bool:
        """More invitable users kept than the search lists: no further page can change what it answers."""
        return len(self.users) > MAX_CANDIDATE_RESULTS

    @property
    def more(self) -> bool:
        """More people may match than are listed: the list is full, or a walk was cut with pages left."""
        return self.full or self.cut

    def take(self, page: list[dict]) -> None:
        """Keep the page's users not judged before, not excluded and (in a workspace) current members of it: the
        workspace's status read once and each new user's ``MEMBER#`` row once, strongly consistent."""
        seen = self.judged | self.excluded
        fresh = {user['sub']: user for user in page if user['sub'] not in seen}
        self.judged.update(fresh)
        if self.workspace is not None and fresh:
            members = workspace_members(self.workspace, fresh)
            fresh = {sub: user for sub, user in fresh.items() if sub in members}
        self.users.update(fresh)

    def walk(self, filter_expression: str) -> None:
        """The directory's pages for ``filter_expression``, at most ``MAX_CANDIDATE_PAGES``, until the list is
        ``full``; a walk the bound stops with pages left is ``cut``."""
        token: str | None = None
        for _ in range(MAX_CANDIDATE_PAGES):
            if self.full:
                return
            page, token = _list_users_page(filter_expression, CANDIDATE_PAGE_SIZE, token)
            self.take(page)
            if token is None:
                return
        self.cut = True


@tracer.capture_method
def search_member_candidates(project_id: str, query: object, *, workspace: WorkspaceScope | None) -> dict:
    """Enabled users matching ``query`` by username or email prefix: ``{users, more}``.

    Excludes the owner and existing members, so every row is invitable. For a
    workspace's project only that workspace's current members are listed, so
    every row can be added there too. The directory is paged for each prefix
    (username, then email), ``CANDIDATE_PAGE_SIZE`` users a page and at most
    ``MAX_CANDIDATE_PAGES`` pages a prefix, until more than
    ``MAX_CANDIDATE_RESULTS`` invitable users are found: at most
    ``2 x MAX_CANDIDATE_PAGES`` ListUsers calls and, in a workspace, one status
    read a page and one ``MEMBER#`` read a distinct user looked at. ``more`` is
    true when more people match than the ``MAX_CANDIDATE_RESULTS`` listed, or
    the bound stopped a walk with pages left (a longer search finds them).
    """
    prefix = _validated_filter_value(
        query if query is not None else '', 'q', MAX_CANDIDATE_QUERY_LENGTH,
    )
    # A minimum prefix, and no "list everyone" path: anyone can create a project
    # and so hold manage on one, which makes this route reachable by every
    # signed-in user. Without the floor, 1-character prefixes page through the
    # whole user directory, which is otherwise admin-only (UsersApi).
    if len(prefix) < MIN_CANDIDATE_QUERY_LENGTH:
        raise ValidationError(
            f'Type at least {MIN_CANDIDATE_QUERY_LENGTH} characters to search for people'
        )
    meta = read_project_meta(project_id, workspace=workspace)
    excluded = set(project_access.project_members(meta))
    owner = meta.get('owner_sub')
    if isinstance(owner, str):
        excluded.add(owner)

    walk = _CandidateWalk(excluded, workspace)
    walk.walk(f'username ^= "{prefix}"')
    walk.walk(f'email ^= "{prefix}"')
    ordered = sorted(walk.users.values(), key=lambda user: (user['username'].lower(), user['sub']))
    return {'users': ordered[:MAX_CANDIDATE_RESULTS], 'more': walk.more}


# --------------------------------------------
# Members
# --------------------------------------------

def _validated_role(value: object) -> str:
    try:
        return project_access.validate_member_role(value)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


def _public_member(sub: str, entry: dict) -> dict:
    rows = project_access.public_members({'members': {sub: entry}})
    return rows[0]


@tracer.capture_method
def get_project_members(project_id: str, caller: Caller, *, workspace: WorkspaceScope | None,
                        membership: project_access.WorkspaceMembership | None) -> dict:
    meta = read_project_meta(project_id, workspace=workspace)
    return _without_emails_unless_manager({
        'visibility': project_access.project_visibility(meta),
        'owner': project_access.public_owner(meta),
        'members': project_access.public_members(meta),
        'access': project_access.resolve_access(meta, caller, workspace=workspace, membership=membership).to_dict(),
    }, meta, caller, workspace=workspace, membership=membership)


def _member_add_refusal(meta: dict, sub: str) -> None:
    """Raise the specific error for why ``sub`` cannot be added to ``meta``."""
    if meta.get('owner_sub') == sub:
        raise ConflictError('User already owns this project')
    members = project_access.project_members(meta)
    if sub in members:
        raise ConflictError('User is already a member of this project')
    if len(members) >= project_access.MAX_PROJECT_MEMBERS:
        raise _member_limit_error()


@tracer.capture_method
def add_project_member(project_id: str, body: object, caller: Caller, *, workspace: WorkspaceScope | None) -> dict:
    """Add ``sub`` to the project in ``workspace``: in a workspace only a current member of it (400 otherwise)."""
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object')
    sub = _validated_user_sub(body.get('sub'))
    role = _validated_role(body.get('role'))

    meta = read_project_meta(project_id, workspace=workspace)
    _member_add_refusal(meta, sub)
    _require_workspace_member(sub, workspace)
    user = _resolve_user(sub)
    entry = {
        'role': role,
        'username': user['username'],
        'email': user['email'],
        'added_by': caller.subject,
        'added_at': now_iso(),
    }
    _ensure_members_map(project_id, meta, workspace)
    try:
        _guarded_meta_update(
            project_id,
            'SET #members.#sub = :entry, updated_at = :now',
            workspace=workspace,
            condition=(
                'attribute_not_exists(#members.#sub) AND size(#members) < :max '
                'AND (attribute_not_exists(owner_sub) OR owner_sub <> :sub)'
            ),
            names={'#members': 'members', '#sub': sub},
            values={
                ':entry': entry,
                ':now': entry['added_at'],
                ':max': project_access.MAX_PROJECT_MEMBERS,
                ':sub': sub,
            },
        )
    except ClientError as error:
        if not _is_conditional_failure(error):
            raise
        # Lost a race: report the reason the current state gives.
        _member_add_refusal(read_project_meta(project_id, workspace=workspace), sub)
        raise ConflictError('Project changed while adding the member; please retry') from error
    return {'success': True, 'member': _public_member(sub, entry)}


@tracer.capture_method
def update_project_member(project_id: str, member_sub: str, body: object, *,
                          workspace: WorkspaceScope | None) -> dict:
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object')
    role = _validated_role(body.get('role'))
    try:
        response = _guarded_meta_update(
            project_id,
            'SET #members.#sub.#role = :role, updated_at = :now',
            workspace=workspace,
            condition='attribute_exists(#members.#sub)',
            names={'#members': 'members', '#sub': member_sub, '#role': 'role'},
            values={':role': role, ':now': now_iso()},
            return_values='ALL_NEW',
        )
    except ClientError as error:
        if _is_missing_member_failure(error):
            read_project_meta(project_id, workspace=workspace)  # 404s a missing project first
            raise NotFoundError('Member not found') from error
        raise
    attributes = response.get('Attributes')
    entry = project_access.project_members(attributes or {}).get(member_sub)
    if entry is None:
        raise NotFoundError('Member not found')
    return {'success': True, 'member': _public_member(member_sub, entry)}


@tracer.capture_method
def remove_project_member(
    project_id: str,
    member_sub: str,
    caller: Caller,
    access: project_access.ProjectAccess,
    *,
    workspace: WorkspaceScope | None,
) -> dict:
    """Remove a member. Managers may remove anyone; a member may leave.

    The route gate only requires view here (see project_access); this function
    is where "manage, or yourself" is enforced. A delegated credential may not
    make its minter leave — that is a decision about a person, not a task.
    """
    leaving = (
        not caller.delegated and bool(caller.subject) and caller.subject == member_sub
    )
    if not leaving and not access.can_manage:
        raise AuthorizationError('You do not have permission to manage this project')
    try:
        _guarded_meta_update(
            project_id,
            'REMOVE #members.#sub SET updated_at = :now',
            workspace=workspace,
            condition='attribute_exists(#members.#sub)',
            names={'#members': 'members', '#sub': member_sub},
            values={':now': now_iso()},
        )
    except ClientError as error:
        if _is_missing_member_failure(error):
            read_project_meta(project_id, workspace=workspace)
            raise NotFoundError('Member not found') from error
        raise
    return {'success': True}


# --------------------------------------------
# Ownership transfer
# --------------------------------------------

OWNERSHIP_CHANGED_MESSAGE = 'Project ownership changed; reload and retry'
#: A workspace's project is owned by someone who writes there (docs/multi-workspace.md, "Roles").
OWNER_NEEDS_AN_EDITOR = 'The owner must be an editor or admin of this workspace'


def _new_owner_identity(sub: str) -> dict:
    """username/email for ``sub``, ALWAYS from Cognito.

    A stored member entry is not trusted: ownership must never land on a user
    who has since been disabled or deleted (``_resolve_user`` finds enabled
    users only and 404s otherwise).
    """
    user = _resolve_user(sub)
    return {'sub': sub, 'username': user['username'], 'email': user['email']}


def _owner_transfer_update(
    previous: dict | None, new_owner: dict, caller: Caller, now: str, *, is_admin: bool,
    readd_previous: bool = True,
) -> tuple[str, str, dict, dict]:
    """(update expression, condition, names, values) for one ownership transfer.

    Every condition is evaluated against the item as stored, so the transfer
    is a compare-and-swap on the owner it was decided against:
      * ``owner_sub = :prev_sub`` (or no owner, for a legacy project);
      * a non-admin caller must STILL be the owner (``owner_sub = :caller_sub``)
        — the route gate read is stale by now, and a just-demoted owner must
        not race a second transfer through;
      * re-adding the previous owner as a member must respect the member cap,
        unless the new owner's entry (removed in the same write) frees a slot.

    ``readd_previous`` False (a workspace's previous owner who is no longer
    its member): the previous owner is not re-added, so neither the entry nor
    the cap; the compare-and-swap on them stays.
    """
    set_clauses = [
        'owner_sub = :new_sub', 'owner_username = :new_username',
        'owner_email = :new_email', 'updated_at = :now',
    ]
    names = {'#members': 'members', '#new': new_owner['sub']}
    values = {
        ':new_sub': new_owner['sub'],
        ':new_username': new_owner['username'],
        ':new_email': new_owner['email'],
        ':now': now,
    }
    conditions = []
    if previous is not None and not readd_previous:
        values[':prev_sub'] = previous['sub']
        conditions.append('owner_sub = :prev_sub')
    elif previous is not None:
        set_clauses.append('#members.#prev = :prev_entry')
        names['#prev'] = previous['sub']
        values[':prev_entry'] = {
            'role': project_access.ROLE_EDITOR,
            'username': previous['username'],
            'email': previous['email'],
            'added_by': caller.subject,
            'added_at': now,
        }
        values[':prev_sub'] = previous['sub']
        values[':max'] = project_access.MAX_PROJECT_MEMBERS
        conditions.append('owner_sub = :prev_sub')
        conditions.append('(attribute_exists(#members.#new) OR size(#members) < :max)')
    else:
        conditions.append('attribute_not_exists(owner_sub)')
    if not is_admin:
        values[':caller_sub'] = caller.subject
        conditions.append('owner_sub = :caller_sub')
    update = f'SET {", ".join(set_clauses)} REMOVE #members.#new'
    return update, ' AND '.join(conditions), names, values


@tracer.capture_method
def transfer_project_owner(project_id: str, body: object, caller: Caller, *, workspace: WorkspaceScope | None,
                           membership: project_access.WorkspaceMembership | None) -> dict:
    """Make ``sub`` the owner; the previous owner (if any) becomes an editor. In a workspace the new owner must hold
    an editing role there (an editor or an admin: 400 otherwise), the previous owner is re-added only while still a
    member of it, and only the workspace's admin role stands in for the owner (``project_access.admin_bypass``)."""
    project_access.require_membership(caller, workspace=workspace, membership=membership)
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object')
    new_sub = _validated_user_sub(body.get('sub'))
    is_admin = project_access.admin_bypass(caller, membership)
    meta = read_project_meta(project_id, workspace=workspace)
    previous = project_access.public_owner(meta)
    if not is_admin and (previous is None or previous['sub'] != caller.subject):
        # The gate passed on an earlier read; ownership has moved since.
        raise ConflictError(OWNERSHIP_CHANGED_MESSAGE)
    if previous and previous['sub'] == new_sub:
        return {'success': True, 'owner': previous}

    readd_previous = previous is not None and (workspace is None or is_workspace_member(workspace, previous['sub']))
    members = project_access.project_members(meta)
    grows = readd_previous and new_sub not in members
    if grows and len(members) >= project_access.MAX_PROJECT_MEMBERS:
        raise _member_limit_error()
    if workspace is not None and workspace_role(workspace, new_sub) not in EDITING_ROLES:
        raise ValidationError(OWNER_NEEDS_AN_EDITOR)
    new_owner = _new_owner_identity(new_sub)
    update, condition, names, values = _owner_transfer_update(
        previous, new_owner, caller, now_iso(), is_admin=is_admin, readd_previous=readd_previous,
    )

    _ensure_members_map(project_id, meta, workspace)
    try:
        _guarded_meta_update(
            project_id, update, workspace=workspace, condition=condition, names=names, values=values,
        )
    except ClientError as error:
        if _is_conditional_failure(error):
            read_project_meta(project_id, workspace=workspace)
            raise ConflictError(OWNERSHIP_CHANGED_MESSAGE) from error
        raise
    return {'success': True, 'owner': new_owner}
