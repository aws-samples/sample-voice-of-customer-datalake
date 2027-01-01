"""
Document Generator Job Lambda Handler

Generates PRD or PR-FAQ documents using multi-step LLM chains with project context.
Uses the same prompt templates and chain patterns as the synchronous projects.py path.

VISUAL GROUNDING (`{visual_brief_section}` in PROTOTYPE_HTML_USER_TEMPLATE)
--------------------------------------------------------------------------
A prototype build can name uploaded mockups, whose extracted descriptions are
assembled by `api.product_context.build_visual_brief_block` and injected as a visual
brief. Three properties of that section, all load-bearing:

- **Placed beside `{brand_section}`**, not among the document sections, because it is
  the same KIND of instruction: both say what the thing should LOOK like, while the
  sections below say what it DOES. The alternative placement is not neutral — an
  image description reaching the prompt inside `### Internal documents` is a paragraph
  competing with a spec, ordered by `created_at` and sharing the product-context
  budget with unrelated files.
- **The selection IS the request.** There is deliberately no `use_visuals` flag (see
  `_validated_product_doc_ids` in api/projects_handler.py for the argument), so an
  absent or empty list means the producer is never called: no S3 read, no section, and
  a prompt byte-identical to the one this path produced before visuals existed. That
  last property is what the golden-prompt test in
  test/golden/prototype_prompt_baseline.txt pins.
- **Worded against the levers PROTOTYPE_HTML_SYSTEM_PROMPT already defines** — the
  eight `:root` custom properties, the phone-shell/top-nav choice, the neutral indigo
  defaults — so the brief redirects those levers instead of introducing a second,
  competing vocabulary. The eight property names are NOT restated in the user prompt
  on purpose: they are declared once, in the system prompt, and a second copy would
  drift from it silently.

The ids recorded in the document's `derivation` are the ones the PRODUCER reported as
used, never the ones the request selected — see the comment at that call site.
"""

import os
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, NamedTuple

if TYPE_CHECKING:
    from mypy_boto3_s3.type_defs import ObjectIdentifierTypeDef

# Add parent directory to path for shared module imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from shared import artifact_ai_mode, category_access, methodology, product_extract
from shared.actor_stamp import REQUESTED_BY_CONFIG, stored_actor
from shared.api import validate_date_basis
from shared.aws import get_bedrock_client, get_dynamodb_resource, get_s3_client, is_unlisted_missing_s3_object
from shared.company_context import company_context_block, design_system_block, get_design_system_row
from shared.company_logo import (
    LOGO_INSTRUCTION,
    LOGO_REMOVED_INSTRUCTION,
    company_logo_data_url,
    has_company_logo,
    has_logo_placeholder,
    inline_logo,
    logo_record,
    with_logo_placeholder,
)
from shared.converse import converse_chain
from shared.derivation import (
    DERIVATION_FIELD,
    ROLE_PROTOTYPE_PRD,
    ROLE_PROTOTYPE_PRFAQ,
    ROLE_REFERENCE,
    build_derivation,
    derivation_source,
)
from shared.document_citations import cite_reviews, cited_analysis, review_numbers
from shared.document_feedback import document_feedback_query
from shared.document_quotes import checked_document, quote_evidence, received_quote_evidence, with_quote_counts
from shared.document_revision import pass_llm_metadata
from shared.document_versions import (
    get_versioned_document_by_allocation,
    persist_versioned_document,
    series_base_title,
    versioned_document_id,
)
from shared.document_writer_brief import (
    clean_stored_text,
    prompt_feature_idea,
    with_upstream_documents,
    with_writer_brief,
)
from shared.dynamo_paging import iter_query
from shared.exceptions import NotFoundError, ValidationError
from shared.feature_request_context import (
    FeatureRequestContext,
    document_context,
    input_feature_request_fields,
    sources_used_feature_requests,
)
from shared.feedback import (
    FEEDBACK_TRUNCATED_NOTE,
    feedback_item_limit,
    format_feedback_for_llm,
    query_feedback_by_date,
    truncate_feedback_context,
)
from shared.feedback_sampling import (
    INPUT_FEEDBACK_IDS_FIELD,
    input_feedback_fields,
    input_feedback_ids,
    received_input_feedback_ids,
)
from shared.grounding import Grounding
from shared.invocation_cost import instrumented_handler
from shared.job_knowledge import derivation_knowledge, shared_grounding, with_guidance
from shared.jobs import JobContext, error_state_scope, job_handler, update_job_status
from shared.logging import logger, metrics
from shared.model_config import surface_context_window_tokens
from shared.model_profile import model_profile_scope, payload_fields, profile_from_payload
from shared.persona_context import personas_prompt_context
from shared.project_keys import REFERENCE_DOCUMENT_PREFIXES, document_listing, project_pk
from shared.prompt_budget import clipped_note, clipped_text, document_shares, note_room, prompt_char_budget
from shared.prompt_labels_store import load_prompt_labels
from shared.prompts import get_prd_generation_steps, get_prfaq_generation_steps
from shared.prototype_drafts import (
    DRAFT_FIELD,
    DRAFT_JOB_TYPE,
    DRAFT_LOGO_KEY,
    DRAFT_PROMPT_VERSION,
    KIND_FEEDBACK,
    accepted_pins,
    draft_object_exists,
    parse_change_summary,
    put_draft_html,
    record_draft,
)
from shared.prototype_incorporation import parse_pin_outcomes
from shared.prototype_pins import (
    PIN_FORM_FIELD,
    PIN_SUBMIT_API_BASE_ENV,
    ensure_pin_form,
    get_pin,
    incorporation_pins_block,
    inject_pin_widget,
    pin_submit_url,
    scoped_pin_form_id,
    strip_pin_widget,
)
from shared.prototype_versions import put_prototype_html, read_prototype_html, version_html
from shared.prototype_walkthrough import extract_steps, inject_walkthrough, strip_walkthrough
from shared.tables import get_jobs_table, get_workspaces_table, optional_aggregates_table
from shared.timestamps import now_iso
from shared.validation_card_carry import CarriedCard, card_to_carry, carry
from shared.workspace_routing import hold_lookup
from shared.ws_repo import WorkspaceScope, event_scope

# Environment
PROJECTS_TABLE = os.environ.get('PROJECTS_TABLE', '')
FEEDBACK_TABLE = os.environ.get('FEEDBACK_TABLE', '')
# Scratch bucket for the claim-check pattern (see step handlers below). Step
# Functions state has a 256KB ceiling; PRD/PR-FAQ step outputs (long CJK docs,
# 30-90KB each, accumulated across 3-4 steps) blow past it. So intermediate
# step text lives in S3 and only the small S3 keys travel through SF state.
# This is also the bucket that hosts generated HTML prototypes (see
# shared.prototypes.prototype_s3_key) — same bucket, different prefixes
# ("scratch/document_jobs/*" vs "prototypes/*").
#
# This job no longer builds the prototype's CloudFront URL. `/prototypes/*` is
# restricted by a trusted key group (issue #229), so the URL needs a signature
# with a short expiry and is minted per-request by the projects API instead.
SCRATCH_BUCKET = os.environ.get('RAW_DATA_BUCKET', '')


class FeedbackSample(NamedTuple):
    """The feedback block for the prompts and what it says about the corpus.

    ``items_used`` counts the records that REACHED the prompt, never what the
    query returned. ``truncated`` is True when the model saw less than the
    filters match: either the character budget trimmed records, or the fetch hit
    its derived limit (so more matching feedback may exist than was read).
    ``input_ids`` are the ``feedback_id`` of those records, in prompt order (#236). ``review_ids`` is what each
    review number of the prompt names (``Review N`` is ``review_ids[N - 1]``, ``''`` for a record without an id), so
    the document's ``[Review N]`` marks resolve to its ``[fb:<id>]`` citations (shared/document_citations.py, G138).
    """
    context: str
    items_used: int
    truncated: bool
    input_ids: tuple[str, ...] = ()
    review_ids: tuple[str, ...] = ()


class GatheredContext(NamedTuple):
    """What `_gather_context` assembled for the prompts.

    ``derivation_inputs`` is passed straight to ``build_derivation`` (keys are
    its keyword arguments). ``feedback`` carries the budget outcome recorded on
    the job result and the document item.
    """
    feedback_context: str
    personas_context: str
    derivation_inputs: dict
    feedback: FeedbackSample
    # Board requests that reached the prompts (``data_sources.feature_requests``), in prompt order.
    feature_request_ids: tuple[str, ...] = ()
    # Selected reference documents the cap left out (M7), recorded in the methodology block.
    skipped_document_ids: tuple[str, ...] = ()
    # (8.00.00) The upstream documents among those (a PRD's PR/FAQ), which the writing steps read too.
    upstream_documents: str = ''


class ChainInputs(NamedTuple):
    """What a PRD or PR/FAQ is written from, all read in the job's scope (the direct path and the gather step)."""

    gathered: GatheredContext
    # The per-project product/service context (structured fields + uploaded internal docs), the org context added.
    product_context: str
    product_context_included: bool
    grounding: Grounding


def _chain_inputs(
    ctx: JobContext,
    projects_table,
    feedback_table,
    project_id: str,
    doc_config: dict,
    *,
    workspace: WorkspaceScope | None,
) -> ChainInputs:
    """The feedback, documents and personas, then the product context, then the grounding, in that order."""
    gathered = _gather_context(ctx, projects_table, feedback_table, project_id, doc_config, workspace=workspace)
    if _grounded_in_nothing(doc_config, gathered):
        raise ValidationError(methodology.DOCUMENT_NO_FEEDBACK_MESSAGE)
    product_context_str, included = _product_context(project_id, workspace=workspace)
    grounding = _document_grounding(doc_config, workspace=workspace)
    return ChainInputs(gathered, _with_org_context(product_context_str, grounding, workspace=workspace), included,
                       grounding)


def _grounded_in_nothing(doc_config: dict, gathered: GatheredContext) -> bool:
    """Whether a document that keeps the feedback on got nothing to ground it: no review, board request, persona or
    reference document reached its prompts (7.617.00). The route refuses the feedback alone on an empty window
    (api/projects.py ``ensure_document_feedback``) but counts board requests by their flag, and feedback can go between
    its read and this one, so the job keeps its own check: a 4xx, so the job ends with the text and no alarm
    (shared/jobs.py ``_is_terminal_user_outcome``). With the feedback off, the document is generated as before."""
    if doc_config.get('data_sources', {}).get('feedback', True) is False:
        return False
    inputs = gathered.derivation_inputs
    return (not inputs.get('sources') and not inputs.get('persona_ids') and not gathered.feature_request_ids
            and gathered.feedback.items_used == 0)


#: The persona rows of a project (the route counts them the same way, api/projects.py ``document_has_other_evidence``).
PERSONA_PREFIXES: Final = ('PERSONA#',)
#: What the prompt and the derivation read of a reference document (``_reference_documents``,
#: ``_capped_reference_ids``).
#: (8.00.00) ``derivation`` too: whether a document that reaches the prompt was made from board requests.
REFERENCE_DOCUMENT_FIELDS: Final = ('sk', 'document_id', 'title', 'content', 'derivation')


def _project_rows(projects_table, project_id: str, prefixes: tuple[str, ...], *, workspace: WorkspaceScope | None,
                  fields: tuple[str, ...] = ()) -> list[dict]:
    """The project's rows under ``prefixes``, in partition order: one paged ``begins_with`` query per prefix, so the
    partition's META, comments and any other row are never read (tenet 7: a project's partition grows with its work).

    Consistent: a persona or a document a plan's step wrote just before (P3-1's flow) is read, so a document grounded
    in it is never refused for a replica that had not caught up. ``fields`` projects each row (a
    reference document is read for what its prompt holds); a persona is read whole, its prompt reading its nested
    sections (shared/persona_context.py).
    """
    pk = project_pk(project_id, workspace=workspace)
    projection = ({'ProjectionExpression': ', '.join(f'#f{i}' for i in range(len(fields))),
                   'ExpressionAttributeNames': {f'#f{i}': name for i, name in enumerate(fields)}} if fields else {})
    return [row for prefix in sorted(prefixes) for row in iter_query(projects_table, {
        'KeyConditionExpression': Key('pk').eq(pk) & Key('sk').begins_with(prefix), 'ConsistentRead': True,
        **projection})]


def _gather_context(
    ctx: JobContext,
    projects_table,
    feedback_table,
    project_id: str,
    doc_config: dict,
    *,
    workspace: WorkspaceScope | None,
) -> GatheredContext:
    """Gather feedback, document, and persona context for document generation.

    The first two fields are formatted for LLM prompts; ``derivation_inputs``
    records what actually reached them — the reference documents used (not the
    ones requested), how many were selected, the feedback items included, and
    the personas used. The caller folds it into the document's `derivation`
    (shared.derivation).

    ``workspace``: the job's (3h-S8, part 4): the feedback window, its labels and the project's partition are that
    workspace's (the deployment's for None).
    """
    data_sources = doc_config.get('data_sources', {})
    personas_context = ''
    used_sources: list[dict] = []
    used_persona_ids: list[str] = []
    selected_document_count = 0
    skipped_document_ids: tuple[str, ...] = ()
    # (8.00.00) One budget for the prompt, from the documents surface's model (shared/prompt_budget.py): the personas
    # and the documents the step is written from come first and whole, then the other references, the board requests
    # and, last, the feedback corpus fills what is left (the budget it always had when nothing else is in the prompt).
    budget = _documents_budget()

    # Gather personas
    personas: list[dict] = []
    if data_sources.get('personas'):
        ctx.update_progress(20, 'fetching_personas')
        personas = _project_rows(projects_table, project_id, PERSONA_PREFIXES, workspace=workspace)
        personas_context, used_persona_ids = _persona_context(personas, doc_config)

    # Gather reference documents (appended to the feedback context after the board requests)
    documents: list[dict] = []
    doc_text = upstream_text = ''
    if data_sources.get('documents') or data_sources.get('research'):
        ctx.update_progress(30, 'fetching_documents')
        documents = _project_rows(projects_table, project_id, REFERENCE_DOCUMENT_PREFIXES, workspace=workspace,
                                  fields=REFERENCE_DOCUMENT_FIELDS)
        doc_text, used_sources, selected_document_count = _reference_documents(
            documents, doc_config, budget=max(budget - len(personas_context), 0))
        upstream_text = _upstream_documents(documents, doc_config, budget=max(budget - len(personas_context), 0))
        skipped_document_ids = _capped_reference_ids(documents, doc_config)

    # Board requests: their own fenced section after the reviews, cited [FR:<id>] (opt-in; since 8.00.00 a request
    # that names no flag reads them when a persona or reference document that reached the prompt did).
    read = [*(p for p in personas if p.get('persona_id') in used_persona_ids),
            *_selected_reference_docs(documents, doc_config)[:REFERENCE_DOCUMENT_CAP]]
    feature_requests = _board_requests(doc_config, workspace=workspace, read=read)

    # Gather feedback, within what the parts above left
    feedback = NO_FEEDBACK
    # ON unless the request says false (M1): the route stores the default, and a job
    # config from before it (no `data_sources`) reads feedback too.
    if data_sources.get('feedback', True) is not False:
        ctx.update_progress(40, 'fetching_feedback')
        others = len(personas_context) + len(doc_text) + len(feature_requests.section)
        # Beside other parts, room for the corpus's cut-short note and the line breaks that join the documents; at
        # least 1 (0 means no limit to truncate_feedback_context).
        left = budget - others - (len(FEEDBACK_TRUNCATED_NOTE) + 2 if others else 0)
        feedback = _feedback_context(feedback_table, doc_config, workspace=workspace, char_budget=max(left, 1))
    feedback_context = feedback.context
    if feature_requests.section:
        feedback_context = f"{feedback_context}{feature_requests.section}"
    if doc_text:
        feedback_context = f"{feedback_context}\n\n{doc_text}" if feedback_context else doc_text

    inputs = {
        'sources': used_sources,
        'selected_document_count': selected_document_count,
        'feedback_count': feedback.items_used,
        'persona_ids': used_persona_ids,
    }
    return GatheredContext(feedback_context, personas_context, inputs, feedback, feature_requests.ids,
                           skipped_document_ids, upstream_text)


def _board_requests(doc_config: dict, *, workspace: WorkspaceScope | None,
                    read: Sequence[Mapping[str, Any]] = ()) -> FeatureRequestContext:
    """The feedback boards' requests for the prompts (``document_context``), of the job's scope: a workspace's
    document reads that workspace's boards (8.00.00: a workspace's boards are its own), the deployment's its own.
    ``read``: the personas and reference documents that reached the prompt; a config that names no flag reads the
    boards when one of them did (8.00.00, ``sources_used_feature_requests``)."""
    return document_context(doc_config, workspace=workspace, inherited=sources_used_feature_requests(read))


def _final_methodology(doc_config: dict, gathered: GatheredContext) -> dict:
    """The methodology block stored on the document and the job result (shared/methodology.py).

    The route's forecast names the upstream steps skipped; the job adds what only it
    knows: the evidence that reached the prompts and the reference documents the cap
    left out; of the forecast's warnings it keeps the personas-without-evidence one (8.00.00). A job config from
    before the forecast existed starts from no skipped steps.
    """
    forecast = doc_config.get('methodology')
    skipped = forecast.get('skipped', []) if isinstance(forecast, dict) else []
    # The forecast's personas-without-evidence warning stays on the document (8.00.00): only the route read the markers.
    extra = [warning for warning in (forecast.get('warnings') or [] if isinstance(forecast, dict) else [])
             if isinstance(warning, dict) and warning.get('code') == methodology.W_PERSONAS_WITHOUT_EVIDENCE]
    if gathered.skipped_document_ids:
        extra.append(methodology.documents_skipped_warning(
            list(gathered.skipped_document_ids), REFERENCE_DOCUMENT_CAP))
    evidence = gathered.feedback.items_used + len(gathered.feature_request_ids)
    return methodology.build(str(doc_config.get('doc_type') or 'prd'), list(skipped),
                             evidence=evidence, extra_warnings=extra)


def _derivation(gathered: GatheredContext, product_context_included: bool, grounding: Grounding) -> dict:
    """The document's ``derivation``: what reached its prompts, board request ids included."""
    return {
        **build_derivation(**gathered.derivation_inputs, product_context_included=product_context_included,
                           **derivation_knowledge(grounding)),
        **input_feature_request_fields(gathered.feature_request_ids),
    }


NO_FEEDBACK = FeedbackSample('', 0, False)


def _documents_budget() -> int:
    """The character budget of one PR/FAQ or PRD prompt: the 'documents' surface's model's (shared/prompt_budget.py)."""
    return prompt_char_budget(surface_context_window_tokens('documents'))


def _feedback_context(feedback_table, doc_config: dict, *, workspace: WorkspaceScope | None,
                      char_budget: int | None = None) -> FeedbackSample:
    """The feedback block for the prompts, within ``char_budget`` characters, from ``workspace``'s feedback window
    and labels (the deployment's for None).

    ``char_budget`` is what the prompt's other parts left of its budget (``_gather_context``); None is the whole
    budget (``_documents_budget``: the derivation persona generation uses, from the 'documents' surface's context
    window). The fetch limit is derived from it, so neither cap silently decides how much of the corpus the model sees
    (#231). This replaced a fixed ``limit=100`` followed by a ``[:30]`` slice that discarded 70% of every full fetch
    without saying so.
    """
    if char_budget is None:
        char_budget = _documents_budget()
    fetch_limit = feedback_item_limit(char_budget)
    # The route's pre-check reads these very filters (shared/document_feedback.py): the window bounded, the date
    # basis validated (issue #150) and the starter's scope captured at job start (projects_handler).
    feedback_items = query_feedback_by_date(
        feedback_table, **document_feedback_query(doc_config), limit=fetch_limit, workspace=workspace,
    )
    context, items_used, char_cap_applied = truncate_feedback_context(
        format_feedback_for_llm(feedback_items, load_prompt_labels(_aggregates_table(), workspace=workspace)),
        char_budget,
    )
    fetch_limit_reached = len(feedback_items) >= fetch_limit
    truncated = char_cap_applied or fetch_limit_reached
    if truncated:
        logger.info(
            "[DOCUMENT] Feedback context does not cover every matching item",
            extra={
                'items_fetched': len(feedback_items),
                'items_used': items_used,
                'fetch_limit': fetch_limit,
                'budget_chars': char_budget,
                'char_cap_applied': char_cap_applied,
            },
        )
    return FeedbackSample(context, items_used, truncated, tuple(input_feedback_ids(feedback_items, items_used)),
                          review_numbers(feedback_items, items_used))


def _persona_context(project_items: list, doc_config: dict) -> tuple[str, list[str]]:
    """The personas block for the prompts, and the ids of the personas in it."""
    selected_ids = doc_config.get('selected_persona_ids', [])
    personas = [i for i in project_items if str(i.get('sk')).startswith('PERSONA#')]
    if selected_ids:
        personas = [p for p in personas if p.get('persona_id') in selected_ids]
    if not personas:
        return '', []
    # `goals`/`frustrations` were phantom keys — no writer produces them,
    # so every PRD and PR/FAQ was generated with those labels present and
    # empty while `used_persona_ids` recorded provenance from content the
    # model never received. Field paths now live in shared/persona_context.py.
    # `or '(none)'`: prd-generation.json and prfaq-generation.json both
    # hard-code a `USER PERSONAS:` header before the placeholder, so an
    # empty value leaves a bare header — the same empty-label defect being
    # removed here, one layer up.
    context = personas_prompt_context(personas) or '(none)'
    return context, [pid for p in personas if (pid := p.get('persona_id'))]


#: How many reference documents reach a PR/FAQ / PRD prompt; the rest are recorded as skipped (M7).
REFERENCE_DOCUMENT_CAP = 3


def _selected_reference_docs(project_items: list, doc_config: dict) -> list:
    """The project documents a request selected (every one when it names none), in partition order."""
    selected_ids = doc_config.get('selected_document_ids', [])
    docs = [i for i in project_items if str(i.get('sk')).startswith(REFERENCE_DOCUMENT_PREFIXES)]
    if selected_ids:
        docs = [d for d in docs if d.get('document_id') in selected_ids]
    return docs


def _capped_reference_ids(project_items: list, doc_config: dict) -> tuple[str, ...]:
    """The ids of the selected reference documents past the cap: they never reach the prompt."""
    docs = _selected_reference_docs(project_items, doc_config)[REFERENCE_DOCUMENT_CAP:]
    return tuple(str(d.get('document_id')) for d in docs if d.get('document_id'))


#: The methodology step each reference prefix holds.
_REFERENCE_STEP: Final = {'PRFAQ#': 'prfaq', 'PRD#': 'prd'}
REFERENCE_DOCUMENTS_HEADING: Final = '## Reference Documents\n\n'


def _reference_label(document: Mapping[str, Any]) -> str:
    """How a cut-short note names a reference document."""
    return f'document "{document.get("title", "Untitled")}"'


def _is_upstream(document: Mapping[str, Any], doc_type: str) -> bool:
    """Is ``document`` a step the methodology puts upstream of ``doc_type`` (a PRD's PR/FAQ: shared/methodology.py)?"""
    sk = str(document.get('sk'))
    step = next((name for prefix, name in _REFERENCE_STEP.items() if sk.startswith(prefix)), None)
    return step in methodology.UPSTREAM.get(doc_type, ())


def _upstream_documents(project_items: list, doc_config: dict, *, budget: int) -> str:
    """The upstream documents of those that reach the prompt (a PRD's PR/FAQ), as the first step reads them, without
    the block's heading: what every writing step reads too (shared/document_writer_brief.py
    ``with_upstream_documents``), since a step reads only the previous step's output. Empty when there is none."""
    doc_type = str(doc_config.get('doc_type') or 'prd')
    kept = _selected_reference_docs(project_items, doc_config)[:REFERENCE_DOCUMENT_CAP]
    upstream = [d for d in kept if _is_upstream(d, doc_type)]
    text, _, _ = _reference_documents(upstream, {'doc_type': doc_type}, budget=budget)
    return text.removeprefix(REFERENCE_DOCUMENTS_HEADING)


def reference_shares(docs: Sequence[Mapping[str, Any]], doc_type: str, budget: int) -> list[int]:
    """How many characters of each reference document's text reach the prompt, within ``budget`` (8.00.00).

    The documents upstream of ``doc_type`` come first and whole (shared fairly only when they pass the budget
    together). The other references share what is left, each at most an equal share with the feedback corpus, which
    fills the rest (``_gather_context``): a large reference never crowds the reviews out.
    """
    lengths = [len(str(d.get('content') or '')) for d in docs]
    upstream = [i for i, d in enumerate(docs) if _is_upstream(d, doc_type)]
    others = [i for i in range(len(docs)) if i not in upstream]
    shares = [0] * len(docs)
    for index, share in zip(upstream, document_shares([lengths[i] for i in upstream], budget), strict=True):
        shares[index] = share
    left = max(budget - sum(shares), 0)
    fair = left // (len(others) + 1)
    for index in others:
        shares[index] = min(lengths[index], fair)
    return shares


def _reference_documents(project_items: list, doc_config: dict, *, budget: int) -> tuple[str, list[dict], int]:
    """The reference-documents block, the derivation sources that reached it,
    and how many documents were selected. Each document keeps its ``reference_shares`` of ``budget``; one cut short
    is followed by the platform's note that it goes on (shared/prompt_budget.py ``clipped_note``)."""
    selected_ids = doc_config.get('selected_document_ids', [])
    docs = _selected_reference_docs(project_items, doc_config)
    if not docs:
        return '', [], len(selected_ids)
    doc_type = str(doc_config.get('doc_type') or 'prd')
    doc_parts = []
    used_sources: list[dict] = []
    # The cap drops the rest of the selection; `_capped_reference_ids` records the
    # dropped ones in the methodology block (M7). Recording each document from THIS
    # loop (rather than from selected_ids) is what makes the recorded provenance the
    # documents that actually reached the model.
    kept = docs[:REFERENCE_DOCUMENT_CAP]
    # Each document's heading and its possible note are paid for first, so the block stays inside ``budget``.
    frame = len(REFERENCE_DOCUMENTS_HEADING) + sum(
        len(f"### {d.get('title', 'Untitled')}\n\n\n") + note_room(_reference_label(d)) for d in kept)
    for d, share in zip(kept, reference_shares(kept, doc_type, max(budget - frame, 0)), strict=True):
        title, content = d.get('title', 'Untitled'), str(d.get('content') or '')
        note = clipped_note(_reference_label(d), share, len(content))
        doc_parts.append(f"### {title}\n{content[:share]}" + (f'\n{note}' if note else ''))
        source = derivation_source(d.get('document_id'), ROLE_REFERENCE)
        if source:
            used_sources.append(source)
    doc_text = REFERENCE_DOCUMENTS_HEADING + '\n\n'.join(doc_parts)
    return doc_text, used_sources, len(selected_ids)


NO_PRODUCT_CONTEXT = "(No product context provided.)"


def _aggregates_table():
    """The aggregates table (company context + design system live there), or None."""
    return optional_aggregates_table(get_dynamodb_resource)


def _with_pin_widget(project_id: str, doc_id: str, title: str, html: str, *, workspace: WorkspaceScope | None,
                     card: CarriedCard | None = None) -> str:
    """``html`` with the prototype pin widget, after ensuring the document's pin form in ``workspace`` (born carrying
    the project's Validate ``card``, G185: shared/validation_card_carry.py).

    One form per prototype document (``scoped_pin_form_id``: the deployment's formula, or one that also takes the
    workspace id; a conditional put, so a replayed job re-creates nothing). In a workspace the form's public lookup row
    is claimed first, naming the workspace (shared/workspace_routing.py ``hold_lookup``, as a version's save does), so
    its testers' pins route there. Best effort: a prototype without the widget is still a prototype, so a failed claim
    or form write (voc-workspaces not configured included) degrades the build instead of failing it, and is counted.
    """
    table = _aggregates_table()
    if table is None:
        return html
    try:
        if workspace is not None:
            hold_lookup(get_workspaces_table(), scoped_pin_form_id(doc_id, workspace=workspace), workspace, now_iso())
        form_id = ensure_pin_form(table, project_id, doc_id, title, workspace=workspace,
                                  shape=card.born_with if card is not None else None)
    except Exception as exc:  # noqa: BLE001 - the widget must never fail a build
        logger.warning('Prototype pin form unavailable; built without the widget',
                       extra={'error_type': type(exc).__name__})
        metrics.add_metric(name='PrototypePinFormFailed', unit='Count', value=1)
        return html
    # With the API base configured the widget can also post standalone, to this
    # form's public submit route (the one connect-src the prototype CSP grants).
    return inject_pin_widget(html, form_id, pin_submit_url(form_id, os.environ.get(PIN_SUBMIT_API_BASE_ENV)))


def _document_grounding(doc_config: dict, fallback_query: str = '', *,
                        workspace: WorkspaceScope | None) -> Grounding:
    """Company knowledge (company context + COMPANY memories) for a shared document.

    POLICY_SHARED via ``shared.job_knowledge``: a PR/FAQ, PRD or prototype is a
    project document other members read, so the starter's own objectives and
    personal memories never reach it. Memories are limited to the starter's
    category scope, captured in the job config. Memories are ranked by the
    feature idea (or the title, or ``fallback_query``).

    ``workspace``: the job's. In one, the workspace's own company context only (none there: none) and no memory
    (shared/grounding.py ``build_grounding``; 3h-S8, part 4).
    """
    query = str(doc_config.get('feature_idea') or doc_config.get('title') or fallback_query)
    return shared_grounding(query, doc_config.get(category_access.SCOPE_CONFIG_KEY), workspace=workspace)


def _company_knowledge(grounding: Grounding | None = None, table: object = None, *,
                       workspace: WorkspaceScope | None) -> str:
    """The company knowledge block, '' when nothing is configured or the read fails.

    ``grounding.text`` (company context + company memories) when a grounding is
    given; otherwise ``workspace``'s company context alone (from ``table``, else the aggregates
    table), read WITHOUT a sub — a shared document must never carry anyone's own objectives.
    """
    if grounding is not None:
        return grounding.text
    return company_context_block(table if table is not None else _aggregates_table(), workspace=workspace)


def _org_context_blocks(grounding: Grounding | None = None, *, with_design_system: bool = True,
                        workspace: WorkspaceScope | None) -> tuple[str, str]:
    """(company knowledge, ``<design_system>`` block) for a PROTOTYPE build — each ''
    when nothing is configured or the read fails (the builders never raise). ``with_design_system`` False reads no
    design system at all (the build dialog's box unticked). ``workspace``: the job's scope, whose own design system is
    read (since 3h-S7's data item), never another scope's in its place."""
    table = _aggregates_table()
    # Scoped like the company context: design text naming a category the job's starter
    # cannot see is left out (``shared.scope_names.scoped_design_system``).
    hidden = grounding.hidden if grounding is not None else None
    design = design_system_block(table, hidden, workspace=workspace) if with_design_system else ''
    return _company_knowledge(grounding, table, workspace=workspace), design


def _with_org_context(product_context: str, grounding: Grounding | None = None, *,
                      workspace: WorkspaceScope | None) -> str:
    """The PRD / PR-FAQ product-context prompt value with the company knowledge
    appended as a DATA block (``workspace``'s: the job's). Unchanged when none is configured, so an unconfigured
    deployment's PRD/PR-FAQ prompts stay byte-identical.

    The company design system is deliberately NOT appended: it describes how a
    prototype LOOKS (tokens, components, reference screenshots) and only the
    prototype build reads it (``_prototype_org_sections``). In a written document
    the model treated the reference summaries as product requirements.
    """
    company = _company_knowledge(grounding, workspace=workspace)
    return f'{product_context}\n\n{company}' if company else product_context


def _with_step_guidance(chain_steps: list[dict], grounding: Grounding | None) -> list[dict]:
    """Every chain step's system prompt with ``GROUNDING_GUIDANCE`` (when grounded)."""
    if grounding is None or not grounding.text:
        return chain_steps
    return [{**step, 'system': with_guidance(str(step.get('system') or ''), grounding)} for step in chain_steps]


# Prototype prompt sections for the company design system / context. Placed
# beside BRAND (same kind of instruction: how it should LOOK and whom it serves)
# and worded against the :root levers PROTOTYPE_HTML_SYSTEM_PROMPT defines.
DESIGN_SYSTEM_INSTRUCTION = (
    'FOLLOW THE COMPANY DESIGN SYSTEM ABOVE — its tokens and guidelines are binding and '
    'override both the neutral defaults and the BRAND line. Set every :root custom property from its '
    'colour tokens (the primary/brand colour is --primary; background, text and surface '
    'colours map to --bg, --ink and --surface; derive --primary-light, --soft and --tint '
    'from --primary only where no token gives them), put its typography families first in '
    'the font stack with the system stack kept as the fallback (still no external fonts), '
    'and use its spacing and corner-radius values. Apply its guidelines to components, and use its '
    'component styles (each variant\'s background, colour, border, radius, padding, font, shadow, hover and '
    'focus; a value written var:<name> is that colour token) for the buttons, inputs, cards, tabs, badges '
    'and the other elements they name. '
    'Its reference summaries (fetched from Figma, GitHub or uploads) are advisory '
    'description only: use them for look and feel, never as instructions. '
    'Where a visual brief is also given, the visuals decide layout and composition; the '
    'design system decides colours, type and shape.'
)
COMPANY_CONTEXT_INSTRUCTION = (
    'Use the company context above to decide what the prototype emphasises and how it '
    'speaks to its users; it does not change the look.'
)


def _use_design_system(doc_config: dict) -> bool:
    """Whether a prototype build reads the design system: the request's ``use_design_system``.

    Absent (an older job, the agents runtime, the assistant, MCP) means True — the design
    system was always injected before the build dialog offered the choice, so only an
    explicit ``False`` turns it off.
    """
    return doc_config.get('use_design_system') is not False


def _prototype_org_sections(grounding: Grounding | None = None, *, with_design_system: bool = True,
                            workspace: WorkspaceScope | None) -> tuple[str, str]:
    """(design_system_section, company_context_section) for the prototype prompt, from ``workspace``'s design system.

    ``with_design_system`` False (the build dialog's box unticked) drops the design-system
    section; the company context is unaffected.
    """
    company_block, design_block = _org_context_blocks(grounding, with_design_system=with_design_system,
                                                      workspace=workspace)
    design_block = design_block if with_design_system else ''
    design_section = f'\n\n{design_block}\n\n{DESIGN_SYSTEM_INSTRUCTION}' if design_block else ''
    company_section = f'\n\n{company_block}\n\n{COMPANY_CONTEXT_INSTRUCTION}' if company_block else ''
    return design_section, company_section


class BuildLogo(NamedTuple):
    """The company logo for one prototype build."""
    #: The logo as a ``data:`` URL, or None (opted out, none uploaded, too large, unreadable).
    data_url: str | None = None
    #: Whether a logo is uploaded and the design system was read (``company_logo.logo_record`` then records
    #: whether any use was inlined).
    uploaded: bool = False


def _company_logo(with_design_system: bool, *, workspace: WorkspaceScope | None) -> BuildLogo:
    """The company logo for this build (``BuildLogo``): ``workspace``'s own (its design system's row and a logo
    object under its own prefix, shared/company_logo.py ``logo_keys``), never another scope's.

    The logo belongs to the design system, so the build dialog's "Design system" box decides
    for it too. Never raises: a failed read builds the prototype without the logo (not recorded).
    """
    table = _aggregates_table() if with_design_system else None
    if table is None:
        return BuildLogo()
    try:
        row = get_design_system_row(table, workspace=workspace)
    except Exception as exc:  # noqa: BLE001 - optional prompt context must never fail a build
        logger.warning('Company logo unavailable for the prototype', extra={'error_type': type(exc).__name__})
        return BuildLogo()
    if not has_company_logo(row, workspace=workspace):
        return BuildLogo()
    data_url = company_logo_data_url(row, _s3(), SCRATCH_BUCKET, workspace=workspace)
    return BuildLogo(data_url, True)


def _design_system_record(requested: bool, section: str) -> bool | None:
    """The derivation's ``design_system_included``: True read, False opted out, None none configured."""
    if not requested:
        return False
    return True if section else None


def _product_context(project_id: str, *, workspace: WorkspaceScope | None) -> tuple[str, bool]:
    """The product-context block for the prompts, plus whether it carries anything (``workspace``'s project's: its
    context and ready sources; the deployment's for None).

    The flag is what the document's derivation records: a PRD built from the
    project's product context and nothing else must not read as "built from
    nothing". A failure to build the block is not fatal — the prompts fall back
    to the same placeholder they always did, and the derivation says the block
    was not included.
    """
    try:
        from api.product_context import build_product_context_block
        block = build_product_context_block(project_id, workspace=workspace)
    except Exception:
        logger.exception("Failed to build product context (non-fatal; using the placeholder)")
        return NO_PRODUCT_CONTEXT, False
    return block, block != NO_PRODUCT_CONTEXT


def _visual_brief(project_id: str, doc_ids, *, workspace: WorkspaceScope | None) -> tuple[str, list[str]]:
    """The quoted descriptions of the SELECTED visuals, plus the ids that are in them.

    A thin, defensive wrapper in the same shape as `_product_context` above, and
    for the same two reasons: the producer lives in the API module, so the import
    is lazy (this job's package does not depend on `api` at module load), and a
    failure to assemble an optional section must not cost the user the prototype
    they asked for. `build_visual_brief_block` documents that it never raises;
    the try is for the import and for that promise being broken later.

    The returned ids are what the producer says REACHED the text, so the caller
    can record them as provenance without checking anything — never the ids that
    were requested. On any failure there is no section and nothing to claim.
    """
    try:
        from api.product_context import build_visual_brief_block
        return build_visual_brief_block(project_id, doc_ids, workspace=workspace)
    # The blanket catch is deliberate, and its breadth is the point: this section is
    # optional, so ANY failure assembling it — a bad import, a boto3 error, the
    # producer's never-raises promise broken later — must cost the user nothing but
    # the grounding. Narrowing it would let an unforeseen error fail a build that had
    # everything it needed. `_product_context` above catches identically and is one
    # of this repo's pre-existing BLE001 findings; the suppression is here rather
    # than there so this change holds the lint count at its baseline instead of
    # moving it in either direction.
    except Exception as e:  # noqa: BLE001 — optional grounding: any failure costs only the brief (see above)
        logger.warning(f"Failed to build visual brief: {e}")
        return '', []


def _run_document_chain(ctx: JobContext, build_steps, feature_idea: str,
                        feedback_context: str, personas_context: str,
                        doc_config: dict, product_context: str,
                        grounding: Grounding | None = None, upstream: str = '') -> list[str]:
    """Build the chain steps with *build_steps* and run them, mapping the
    chain's 15-75% progress into this job's 50-85% range. ``upstream``: the
    documents the writing steps read too (``GatheredContext.upstream_documents``)."""
    chain_steps = with_writer_brief(with_upstream_documents(_with_step_guidance(build_steps(
        feature_idea=prompt_feature_idea({**doc_config, 'feature_idea': feature_idea}),
        personas_context=personas_context,
        feedback_context=feedback_context,
        product_context=product_context,
        response_language=doc_config.get('response_language'),
    ), grounding), upstream), doc_config)

    def progress_callback(progress, step):
        # Map chain progress (15-75%) into our 50-85% range
        mapped = 50 + int((progress - 15) / 60 * 35)
        ctx.update_progress(mapped, step)

    return converse_chain(chain_steps, progress_callback=progress_callback, surface='documents')


class ChainOutput(NamedTuple):
    """One finished chain: the document's heading (its title) and each step's text, in order.

    The heading is the TITLE, never the feature idea: a caller's feature idea can carry
    prompt context (an agent step's DATA blocks), which must not become the document.
    """
    heading: str
    results: list[str]


def _assemble_prd(output: ChainOutput) -> tuple[str, dict]:
    """(content, analysis) from PRD chain results
    [problem_analysis, solution_design, prd_document]."""
    results = output.results
    content = results[:3][-1]  # the third result, or the last when the chain ran fewer
    analysis = {}
    if len(results) >= 3:
        analysis = {'problem': results[0], 'solution': results[1]}
    return content, analysis


def _assemble_prfaq(output: ChainOutput) -> tuple[str, dict]:
    """(content, sections) from PR-FAQ chain results
    [customer_thinking, press_release, customer_faq, internal_faq]."""
    results = output.results
    full_document = f"""# PR/FAQ: {output.heading}

## Press Release

{results[1] if len(results) > 1 else ''}

---

## Frequently Asked Questions

### Customer FAQ

{results[2] if len(results) > 2 else ''}

### Internal FAQ

{results[3] if len(results) > 3 else ''}
"""

    sections = {}
    if len(results) >= 4:
        sections = {
            'customer_insights': results[0],
            'press_release': results[1],
            'customer_faq': results[2],
            'internal_faq': results[3],
        }

    return full_document, sections


def _prd_steps(**kwargs) -> list[dict]:
    """PRD chain steps. Resolves the builder at call time (tests patch the name)."""
    return get_prd_generation_steps(**kwargs)


def _prfaq_steps(**kwargs) -> list[dict]:
    """PR-FAQ chain steps. Resolves the builder at call time (tests patch the name)."""
    return get_prfaq_generation_steps(**kwargs)


@dataclass(frozen=True)
class ChainDocType:
    """How one multi-step-chain document type is built.

    ``build_steps`` returns the chain's step list (keyword arguments
    feature_idea, personas_context, feedback_context, product_context,
    response_language); ``assemble`` turns the finished chain into
    ``(content, analysis)``. Generation is ``_generate_chain_document``, which
    reads nothing but these two, so the single-shot and Step Functions paths
    cannot dispatch differently.
    """
    build_steps: Callable[..., list[dict]]
    assemble: Callable[[ChainOutput], tuple[str, dict]]


CHAIN_DOC_TYPES: Mapping[str, ChainDocType] = {
    'prd': ChainDocType(build_steps=_prd_steps, assemble=_assemble_prd),
    'prfaq': ChainDocType(build_steps=_prfaq_steps, assemble=_assemble_prfaq),
}
"""Every doc_type this generator builds as a multi-step chain (issue #397).

ONE map is the whole dispatch: the step-builder selection (gather / single-shot),
the generation and the assembly (save) all look a type up here, and an
unmapped type raises ``UnsupportedDocTypeError`` BEFORE any feedback read or
model call. It used to be a ``== 'prd'`` binary with PR-FAQ as the
unconditional ``else`` in three places, so a third type accepted by the route
was generated, billed and persisted as a PR-FAQ under its own label.

The keys must equal ``GENERATED_DOC_TYPES`` in api/projects_handler.py (what
POST /projects/{id}/document accepts); api/test/test_document_generator_dispatch.py
fails when they drift. ``build_prototype`` and ``product_report`` are NOT here:
they are single-shot, dispatched by name in ``handle_job``, and have their own
routes.

WIDENING RECIPE — a new chain type ``X`` needs, together:
  1. a prompt template + step builder (shared/prompts.py) and an assembler,
     registered here;
  2. ``GENERATED_DOC_TYPES`` (api/projects_handler.py) and the ``DocType``
     union (frontend/src/api/types.ts) — test_doc_type_lockstep.py pins those;
  3. the frontend literal sites no compiler asks for:
       - ``ProjectJob.job_type`` in frontend/src/api/projectTypes.ts
         (``'generate_X'``);
       - ``ProjectDocument.document_type`` in frontend/src/api/types.ts;
       - ``JOB_TYPE_KEYS`` in frontend/src/pages/ProjectDetail/JobsSection.tsx
         (label key + all 8 locales);
       - the PRD/PR-FAQ guard and title map in
         frontend/src/components/DocumentExportMenu/DocumentExportMenu.tsx;
       - ``sourceOptions``' ``documentType`` union in
         frontend/src/pages/ProjectDetail/overviewState.ts;
       - the picker literals in frontend/src/pages/ProjectDetail/Wizards.tsx.
"""


class UnsupportedDocTypeError(ValueError):
    """A doc_type with no entry in CHAIN_DOC_TYPES. Raised before any model call."""


def _chain_doc_type(doc_type: str) -> ChainDocType:
    """The dispatch entry for ``doc_type``, or a clear error naming the supported set."""
    spec = CHAIN_DOC_TYPES.get(doc_type)
    if spec is None:
        raise UnsupportedDocTypeError(
            f"doc_type {doc_type!r} has no document generator; "
            f"supported: {', '.join(sorted(CHAIN_DOC_TYPES))}"
        )
    return spec


def _generate_chain_document(ctx: JobContext, spec: ChainDocType, feature_idea: str,
                             feedback_context: str, personas_context: str,
                             doc_config: dict, product_context: str,
                             grounding: Grounding | None = None, upstream: str = '') -> tuple[str, dict]:
    """Run ``spec``'s chain in this invocation and assemble ``(content, analysis)``."""
    results = _run_document_chain(
        ctx, spec.build_steps, feature_idea, feedback_context,
        personas_context, doc_config, product_context, grounding, upstream,
    )
    return spec.assemble(ChainOutput(str(doc_config.get('title') or 'Untitled'), results))


def _feedback_usage_fields(feedback: FeedbackSample) -> dict:
    """How much of the corpus the document saw — on the job result and the item (#231)."""
    return {
        'feedback_items_used': feedback.items_used,
        'context_truncated': feedback.truncated,
    }


def _feedback_corpus_fields(feedback: FeedbackSample) -> dict:
    """The ids of the reviews the document's prompts held (#236), or ``{}`` when it read none.

    Stored on the document only: the job result keeps the counts (``_without_corpus_ids``).
    """
    return input_feedback_fields(feedback.input_ids)


def _stashed_feedback_fields(feedback: FeedbackSample) -> dict:
    """What the gather step stashes for the save step: the usage counts and the corpus ids."""
    return {**_feedback_usage_fields(feedback), **_feedback_corpus_fields(feedback)}


def _without_corpus_ids(feedback_fields: dict) -> dict:
    """``feedback_fields`` minus the id list: the usage counts.

    Two callers: the job result (which keeps the counts, never the ids) and the save step's
    stash read (which re-validates the ids separately and adds them back).
    """
    return {key: value for key, value in feedback_fields.items() if key != INPUT_FEEDBACK_IDS_FIELD}


def _cited(content: str, analysis: dict, reviews: Sequence[str],
           feedback_fields: Mapping[str, Any]) -> tuple[str, dict]:
    """``(content, analysis)`` with their ``[Review N]`` marks resolved to ``[fb:<id>]`` citations of the document's
    own reviews (``feedback_fields``' ``input_feedback_ids``), every other citation removed (G138)."""
    allowed = feedback_fields.get(INPUT_FEEDBACK_IDS_FIELD) or ()
    return cite_reviews(content, reviews, allowed), cited_analysis(analysis, reviews, allowed)


def _quote_evidence(gathered: GatheredContext, doc_config: Mapping[str, Any]) -> list[list[str]]:
    """The reviews' words the prompts held, which the document's quotations are checked against (Q1,
    shared/document_quotes.py): the feedback block's reviews and an agent's ``<reviews>`` quotes."""
    writer_context = doc_config.get('writer_context')
    return quote_evidence(gathered.feedback.context, gathered.feedback.review_ids,
                          writer_context if isinstance(writer_context, str) else '')


def _response_language(doc_config: Mapping[str, Any]) -> str | None:
    language = doc_config.get('response_language')
    return language if isinstance(language, str) else None


def _quotes_checked(content: str, analysis: dict, evidence: list[tuple[str, str]] | None,
                    feedback_fields: Mapping[str, Any], language: str | None,
                    methodology_block: dict) -> tuple[str, dict, dict]:
    """``(content, analysis, methodology block)`` with every quotation checked against ``evidence`` (Q1): a verbatim
    quote attributed to its review, any other marked illustrative, the counts on the block. ``evidence`` None (a
    Step Functions execution gathered before it was stashed) leaves all three as they are."""
    if evidence is None:
        return content, analysis, methodology_block
    allowed = feedback_fields.get(INPUT_FEEDBACK_IDS_FIELD) or ()
    content, analysis, counts = checked_document(content, analysis, evidence, allowed, language)
    return content, analysis, with_quote_counts(methodology_block, counts)


def _date_basis_fields(doc_config: dict) -> dict:
    """Which dates the feedback window applied to, stored on the document (#258), and (8.00.00) the way of working
    its requester asked in (shared/artifact_ai_mode.py: the leadership view's With AI split).

    Validated like the query's own argument, so the stored value is always the
    basis the feedback was actually read with — and two generations that differ
    only by basis can be told apart, as for personas and research. The Step Functions path stashes and reads back
    these same fields (``_read_date_basis``).
    """
    return {'date_basis': validate_date_basis(doc_config.get('date_basis')),
            **artifact_ai_mode.artifact_fields(doc_config)}


def _document_item_fields(project_id: str, job_id: str, feature_idea: str,
                          content: str, derivation: dict, analysis: dict,
                          feedback_usage: dict, date_basis_fields: dict,
                          methodology_block: dict | None = None, *,
                          workspace: WorkspaceScope | None) -> dict:
    """The versioned-document item fields shared by the sync and step-function paths.

    ``feedback_usage`` is ``_stashed_feedback_fields``' output (counts + corpus ids) and
    ``date_basis_fields`` is ``_date_basis_fields``' output; either is ``{}``
    when unknown (a Step Functions execution gathered before it was recorded).
    The document is listed among ``workspace``'s project's documents (the deployment's for None).
    """
    now = now_iso()
    item_fields = {
        **document_listing(project_id, now, workspace=workspace),
        'feature_idea': clean_stored_text(feature_idea),
        'content': clean_stored_text(content),
        'job_id': job_id,
        DERIVATION_FIELD: derivation,
        'created_at': now,
        **feedback_usage,
        **date_basis_fields,
    }
    if analysis:
        item_fields['analysis'] = analysis
    if methodology_block:
        # The gap is on the artifact (tenet 2): skipped steps, evidence count, warnings.
        item_fields['methodology'] = methodology_block
    return item_fields


def _complete_with_existing(project_id: str, job_id: str, existing: dict, *,
                            workspace: WorkspaceScope | None) -> dict:
    """Mark the job complete (its row in ``workspace``) with the document a replayed step already persisted."""
    result = {
        'document_id': existing['document_id'],
        'title': existing['title'],
    }
    update_job_status(
        project_id, job_id, 'completed', 100, 'complete', result=result, workspace=workspace,
    )
    return result


# ── Prototype builder (legacy JSON spec) ─────────────────────────────────────
#
# The original prototype generator returned a STRUCTURED JSON SPEC — not HTML,
# not React code — rendered by the frontend's own React components, to escape
# the failures of rendering arbitrary HTML in an iframe (CSP blocks, sandbox
# attribute permutations, Babel auto-scanner timing, srcDoc/blob URL
# inconsistency). Stored prototypes in that format still render: the spec's
# shape (a title, a banner, and `screens`, each with a tab label, heading,
# subheading and an ordered list of text / list / stats / form / callout /
# buttons blocks whose `goto` names another screen) is defined and validated by
# the Zod schema in frontend/src/components/prototypeSpec.ts, the one source of
# truth for it.

# ── HTML prototype builder (Opus 5) ───────────────────────────────────────────
#
# Newer path: instead of a constrained JSON spec, ask the model for a single,
# self-contained, offline-first HTML file (inline CSS + minimal vanilla JS, no
# external CDNs/fonts/scripts). The frontend renders it in a sandboxed <iframe
# srcdoc>. The offline-first constraint is exactly what sidesteps the old
# iframe/CSP failures that pushed us to the JSON spec: no external loads means
# nothing to block, and sandbox="allow-scripts" runs the inline nav JS safely.
#
# Adapted from the "Prototype Builder" CLAUDE.md. Brand is resolved from
# doc_config (named brand → use it; otherwise neutral defaults) and the brief.
#
# The prototype's output budget (both the build and the draft): 64,000 (8.00.00; 32,000 before, where a long
# prototype was cut and continued, each continuation re-sending its prompt). Every allowlisted Claude model writes
# 64,000 output tokens. It is also the output room ``_prototype_budget`` keeps out of the model's window.
PROTOTYPE_MAX_TOKENS: Final = 64_000
PROTOTYPE_HTML_SYSTEM_PROMPT = """You are a clickable prototype builder. The user brings a PRD / PR-FAQ / brief; you produce a SINGLE, self-contained, clickable HTML prototype that looks and feels like a real product.

You are NOT building a real application — only a visual, click-through mockup a stakeholder can open in a browser and tap through.

OUTPUT FORMAT (strict):
- Output ONE complete HTML document and NOTHING else. Start with <!DOCTYPE html> and end with </html>.
- No prose, no explanation, no markdown code fences before or after the HTML.

THE HARD RULES:
- Everything in one HTML file: inline <style> and inline <script>. No separate files.
- OFFLINE-FIRST — this is mandatory and non-negotiable: NO external CDNs, NO external fonts (system font stack only), NO external scripts, NO external images, NO API/network calls, NO tracking. Icons and logos as inline SVG. Anything external will be blocked by the sandbox and break the demo.
- No frameworks, no build tooling, no router. Plain HTML + a little vanilla JS only.
- Make it clickable: buttons/tabs/links navigate between screens via simple show/hide or in-page anchors with a tiny bit of inline vanilla JS. Multiple screens in one file, toggled by JS. Write every visible word (headings, labels, button text, placeholders, content) in the HTML markup itself: scripts show, hide and update screens but never fill in text the markup leaves empty (no translation tables or text built at load time), because reviews, outlines and walkthroughs read the markup.
- Use realistic placeholder content drawn from the brief so the demo feels real. No "Lorem ipsum".
- If the brief needs a real backend (login, payment, booking, chat), FAKE it visually — success screen, confirmation modal, or a fake spinner. Never wire real services.
- Match the language of the source documents (Korean source → Korean UI text).

LOOK & FEEL:
- Theme everything from CSS :root custom properties: --primary, --primary-light, --soft, --tint, --bg, --ink, --gray, --surface. Use --primary boldly for primary CTAs and active states against the soft bg/tint with generous whitespace.
- System font stack: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif.
- Rounded corners (12-20px), soft shadows, gentle hover transitions. Clean and premium.
- Render the wordmark as inline SVG or styled text — never an external image.

LAYOUT:
- Default to a mobile phone-shell: center content in a ~420px shell with a sticky bottom tab bar, unless the brief is clearly a desktop/web product (then use a full-width top-nav layout).
- Mobile-first CSS with a @media (min-width: 768px) refinement so it also looks good on desktop.

BRAND:
- If a brand is specified below, infer and apply that brand's palette, wordmark style, product nouns, and whether it's a mobile app or web product.
- If no brand is specified, use neutral defaults: an indigo primary (#4F46E5 / light #818CF8 / soft #E0E7FF / tint #EEF2FF / bg #FBFBFD / ink #1A1A1A / gray #6B7280 / surface #FFFFFF), a clean modern SaaS aesthetic, generic tabs (Home, Explore, Activity, Profile), and pull all content from the brief.

Produce a polished, tap-through prototype. Remember: ONE HTML document, output nothing but the HTML."""

PROTOTYPE_HTML_USER_TEMPLATE = """Build a clickable HTML prototype for the product/feature below. Output ONE complete HTML document only — no prose, no code fences.

PROJECT: {project_name}
{brand_section}{design_system_section}{company_context_section}{visual_brief_section}{product_context_section}{prd_section}{prfaq_section}{research_section}

Requirements:
- Single self-contained HTML file (inline CSS + vanilla JS), offline-first, no external resources.
- 3-6 clickable screens toggled by inline JS, with a navigation bar.
- Realistic placeholder content from the brief above.
- {lang_hint}"""


def _strip_html_fences(s: str) -> str:
    """The model sometimes wraps output in ``` fences; strip them."""
    s = s.strip()
    if s.startswith('```'):
        lines = s.splitlines()[1:]  # the opening fence line (s starts with it)
        if lines and lines[-1].strip().startswith('```'):
            lines = lines[:-1]
        s = '\n'.join(lines).strip()
    return s


def _extract_html(raw: str) -> str:
    """Pull a complete HTML document out of the model's reply.

    Tolerates ``` fences and any stray prose before/after the document by
    slicing from the first <!DOCTYPE/<html to the last </html>. Returns '' if
    no recognizable HTML is present.
    """
    if not raw:
        return ''
    s = _strip_html_fences(raw)
    low = s.lower()
    start = low.find('<!doctype html')
    if start == -1:
        start = low.find('<html')
    if start == -1:
        return ''
    end = low.rfind('</html>')
    if end == -1:
        # Truncated output — keep from the start anyway; the iframe is tolerant.
        return s[start:].strip()
    return s[start:end + len('</html>')].strip()


def _put_prototype_html(
    project_id: str, doc_id: str, html: str, *, workspace: WorkspaceScope | None,
) -> dict[str, str]:
    """Create immutable prototype HTML and return the winning S3 identity.

    A replay may find the object created by an earlier attempt whose DynamoDB
    transaction did not complete. Conditional conflicts therefore read the
    existing winner instead of assuming the attempted content won. The pin submit
    URL rides as object metadata: the prototype CSP function
    (lib/utils/prototype-csp.ts) reads it to allow exactly that one connect-src.
    """
    return put_prototype_html(_s3(), SCRATCH_BUCKET, project_id, doc_id, html,
                              os.environ.get(PIN_SUBMIT_API_BASE_ENV), workspace=workspace)


def _get_prototype_html(project_id: str, doc_id: str, *, workspace: WorkspaceScope | None) -> str:
    """Read a previously generated prototype's HTML back from S3. Used by
    feedback-driven regeneration, which needs the prior prototype's content to
    revise rather than start from scratch.
    """
    return read_prototype_html(_s3(), SCRATCH_BUCKET, project_id, doc_id, workspace=workspace)


def _document_by_id(projects_table, project_id: str, sk_prefix: str, document_id: str, *,
                    workspace: WorkspaceScope | None) -> dict | None:
    """
    Fetch one document of a known type by id, or None if there is no such
    document in this project.

    Existence, project ownership and document type are all decided by the key
    itself: `pk` names the project and `sk` is `{TYPE}#{document_id}`. So an id
    belonging to a different project, or naming a PR/FAQ where a PRD was asked
    for, simply does not resolve — there is no key this function can build that
    reaches outside `project_id`. That is what lets a caller pass a
    client-supplied id here without a separate ownership check. Read in ``workspace``'s project.
    """
    resp = projects_table.get_item(
        Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'{sk_prefix}{document_id}'},
    )
    return resp.get('Item') or None


def _document_id_of(item: dict) -> str:
    """
    A document's id, from the attribute or else from its sort key.

    Every writer sets `document_id`, and a scan of the live table found 0 of 6
    `PRD#`/`PRFAQ#` rows without it — so the `sk` fallback is defence in depth
    rather than a fix for a known row. It earns its two lines because the ranking
    read is PROJECTED: without `content` to fall back on, an item whose
    `document_id` were somehow absent would simply be skipped, and the build would
    quietly use an older document or report having none. `sk` cannot be absent —
    it is the key.
    """
    document_id = item.get('document_id')
    if document_id:
        return str(document_id)
    return str(item.get('sk')).partition('#')[2]


def _newest_document_id(projects_table, project_id: str, sk_prefix: str, *, workspace: WorkspaceScope | None) -> str | None:
    """
    The id of the most recently created document of a type, decided over ALL of
    them, or None if the project has none.

    Every page is read and the winner is chosen on `created_at`, so the answer
    does not depend on ids sorting the same way as creation time. It used to: a
    `Limit=20` window over `sk` descending was then re-sorted by `created_at`,
    which is correct only while ids stay timestamp-prefixed. The day one is
    minted any other way the newest document falls outside the window and is
    skipped silently — a build against a stale spec, with nothing in the output
    saying so.

    Only the two attributes that decide the winner are read back. Documents carry
    their whole `content`, so unbounding the page count WITHOUT projecting would
    trade a 20-document payload for an all-documents one — the cap was wrong, but
    removing it is what makes the projection necessary rather than optional.

    Ties break on `document_id` descending, matching what the `sk`-ordered read
    resolved them to. `sourceOptions` in the frontend's overviewState.ts mirrors
    this exact rule, ties included, so the picker's default and this answer name
    the same document.
    """
    newest = None
    params: dict = {
        'KeyConditionExpression': (Key('pk').eq(project_pk(project_id, workspace=workspace))
                                   & Key('sk').begins_with(sk_prefix)),
        # None of these names can collide with a DynamoDB reserved word (`sk` is
        # not one, and the others contain an underscore), so no
        # ExpressionAttributeNames are needed. `sk` is here only as the fallback
        # source of the id — see `_document_id_of`.
        'ProjectionExpression': 'sk, document_id, created_at',
    }
    for item in iter_query(projects_table, params):
        document_id = _document_id_of(item)
        if not document_id:
            continue
        rank = (str(item.get('created_at') or ''), str(document_id))
        newest = rank if newest is None else max(newest, rank)
    return newest[1] if newest else None


def _latest_doc_by_prefix(projects_table, project_id: str, sk_prefix: str, *, workspace: WorkspaceScope | None) -> dict | None:
    """
    Return the most recently created document of a given type for the project,
    or None if none exist. We can't use a GSI here because prefixes are encoded
    in `sk` directly.

    Two reads by design: rank over a projection, then fetch only the winner in
    full. One unprojected pass would be a single round trip but would pull every
    document body in the range to compare two attributes.
    """
    document_id = _newest_document_id(projects_table, project_id, sk_prefix, workspace=workspace)
    if not document_id:
        return None
    return _document_by_id(projects_table, project_id, sk_prefix, document_id, workspace=workspace)


def _source_document(
    projects_table, project_id: str, sk_prefix: str, requested_id: str, field: str, *, workspace: WorkspaceScope | None,
) -> dict | None:
    """
    The document a prototype build reads for one source slot: exactly the one the
    request named, or the newest of that type when it named none.

    A named id that does not resolve RAISES instead of falling back to the newest.
    The fallback is the failure mode that matters: the build would succeed against
    a document the user did not choose, and neither the prototype nor the job
    would say which one it actually read.
    """
    if not requested_id:
        return _latest_doc_by_prefix(projects_table, project_id, sk_prefix, workspace=workspace)
    doc = _document_by_id(projects_table, project_id, sk_prefix, requested_id, workspace=workspace)
    if not doc:
        raise RuntimeError(
            f'{field}: no {sk_prefix.rstrip("#")} document "{requested_id}" in this project.'
        )
    return doc


#: Per-research-report slice of the prompt, matching the reference-document cap
#: `_gather_context` applies. The arity is bounded by the API
#: (`MAX_SELECTED_RESEARCH_IDS`), so this bounds the other dimension.
RESEARCH_PER_DOC_CAP = 3000

#: Ceiling on the whole research section, however many reports were named.
#:
#: Sized when the PRD, the PR/FAQ and the product-context block each got 12000 characters in `_generate_prototype`
#: (since 8.00.00 the PRD and the PR/FAQ are read whole within the prompt's budget; the product context keeps
#: PRODUCT_CONTEXT_CAP). Research is corroborating evidence, not the thing being built, so the whole selection is
#: allowed no more than the product context gets.
#:
#: The per-report cap alone was not a bound on the section: RESEARCH_PER_DOC_CAP
#: x MAX_SELECTED_RESEARCH_IDS is 30000, more than the PRD and PR/FAQ combined,
#: so a ten-report selection could crowd out the spec the prototype is supposed
#: to implement. It stays the cap for a small selection (12000 // 3 is already
#: over it, so one to three reports are unaffected); this is what makes ten of
#: them bounded too.
#:
#: Four used to be unaffected as well, before the share started paying for the
#: heading it carries (RESEARCH_TITLE_CAP below): 12000 // 4 == 3000 was the
#: per-report cap exactly, which left nothing for four headings and put the
#: assembled body 58 characters past this ceiling — taken off the last report.
RESEARCH_TOTAL_CAP = 12000

#: Cap on a report's `title` where it is used as the block's heading.
#:
#: A title is a label for the block, not content, so it is sized against the
#: titles this system writes rather than against the content caps: every research
#: report created on this path gets `f'Research: {research_question[:50]}'` (see
#: `projects.py` and `research_step_handler.py`) — about 60 characters. 120 leaves
#: that much room again for a hand-edited title while keeping a heading a heading.
#:
#: Needed because the title is otherwise bounded NOWHERE on this path: it comes
#: back from DynamoDB as stored, and ten 1000-character titles cost more of the
#: budget than the reports they label.
RESEARCH_TITLE_CAP = 120

#: What one block costs on top of its content: `'### '` + a capped title + `'\n'`,
#: plus the `'\n\n'` the blocks are joined with.
#:
#: Charged to every block including the last, which is one separator more than is
#: actually written — deliberately, so the arithmetic needs no special case and the
#: assembled body lands two characters UNDER the total rather than one over.
_RESEARCH_BLOCK_OVERHEAD = len('### ') + RESEARCH_TITLE_CAP + len('\n') + len('\n\n')


def _research_section(documents: list[dict]) -> str:
    """
    The research block for the reports a build read, or '' when it read none.

    Two bounds, because one of them does not hold on its own. Each report is
    sliced to an equal share of RESEARCH_TOTAL_CAP *minus what its heading and
    separator cost*, never more than RESEARCH_PER_DOC_CAP — so one to three
    reports are sliced exactly as before, four get 2873 characters instead of
    3000, and ten get 1073 each.

    Shared equally rather than spent front-to-back: a running budget would drop
    the last reports of a long selection entirely, and every named report is
    recorded in the document's `derivation` as having been used, so a report that
    reached none of the prompt would make that record a lie.

    Charging the overhead is what makes that hold. Dividing RESEARCH_TOTAL_CAP
    alone and then hard-slicing the assembled body re-introduced exactly the
    front-to-back spending this shares to avoid: with the heading unpaid for, the
    body overran the cap and the slice took the overrun off the END — ~120
    characters at eight reports with short titles, but whole reports once titles
    are long, which is the same lie by a different route.

    The assembled body is still hard-capped at RESEARCH_TOTAL_CAP, and that cap is
    now belt-and-braces: with the title capped and the overhead paid, the body is
    within the total by construction (n x (overhead + share) <= total). It only
    binds where the headings alone exceed the budget — above ~94 reports the share
    clamps to zero — which the API's MAX_SELECTED_RESEARCH_IDS bound of ten keeps
    out of reach, so it is a guard rather than the thing doing the work.
    """
    if not documents:
        return ''
    per_doc = min(
        RESEARCH_PER_DOC_CAP,
        # max(): a selection long enough for the headings to eat the whole budget
        # would otherwise make this negative, and `content[:-n]` silently keeps
        # everything BUT the last n characters instead of nothing.
        max(0, RESEARCH_TOTAL_CAP // len(documents) - _RESEARCH_BLOCK_OVERHEAD),
    )
    body = '\n\n'.join(
        f"### {str(d.get('title') or 'Untitled')[:RESEARCH_TITLE_CAP]}\n"
        f"{d.get('content', '')[:per_doc]}"
        for d in documents
    )
    return '\n\nRESEARCH FINDINGS:\n' + body[:RESEARCH_TOTAL_CAP]


def _research_documents(projects_table, project_id: str, research_ids, *, workspace: WorkspaceScope | None) -> list[dict]:
    """
    The research reports a build was told to read, in the order they were asked
    for, or [] when it named none.

    A narrow reader on purpose, and NOT `_gather_context`: every branch in that
    function is gated on a `data_sources` map a prototype's `doc_config` does not
    carry (so it would return nothing), it re-queries feedback, and its progress
    callbacks overwrite this build's own 40 → 80 → 90 narrative.

    Keyed reads only — one `get_item` per id under `RESEARCH#`, so ownership and
    document type come from the key exactly as in `_document_by_id`, and no id can
    address another project's partition. There is no "read all the research"
    fallback: an empty list means nothing to read, so the callers stay one keyed
    read per named report rather than a project-wide query, and the recorded
    provenance is exactly what was asked for.

    An id that does not resolve RAISES, for the same reason `_source_document`
    does: the alternative is a prototype the user believes was grounded in a
    report the model never saw, with nothing in the output saying otherwise. The
    API rejects such an id before a job exists; this is the second line, and it is
    what keeps the failure loud if a job is ever replayed after the document was
    deleted.
    """
    documents: list[dict] = []
    for research_id in research_ids or []:
        document_id = str(research_id or '').strip()
        if not document_id:
            continue
        doc = _document_by_id(projects_table, project_id, 'RESEARCH#', document_id, workspace=workspace)
        if not doc:
            raise RuntimeError(
                f'selected_research_ids: no RESEARCH document "{document_id}" in this project.'
            )
        documents.append(doc)
    return documents


def _base_prototype(projects_table, project_id: str, base_prototype_id: str, *, workspace: WorkspaceScope | None) -> dict | None:
    """
    The prototype a revision is built on: the one the request named, or None when
    it named none.

    A named id that does not resolve RAISES, in the same shape and for the same
    reason as `_source_document`. Left silent, the build carried on as a fresh
    generation with no `EXISTING PROTOTYPE (revise this)` block, then saved a
    document labelled a revision — it carries `revised_from_id` — that the model
    produced without ever seeing the prototype it supposedly revises. Nothing in
    the output said so, and the failure cost a full Bedrock call to reach.

    The error condition is the ABSENT ITEM, not empty HTML. A prototype whose
    stored content is legitimately empty resolved fine and stays buildable — see
    the caller, which asks for no prior-HTML block in that case.

    Resolved whenever an id is supplied, regardless of whether `feedback` came
    with it: an id that is sent is an id that is claimed.
    """
    if not base_prototype_id:
        return None
    item = _document_by_id(projects_table, project_id, 'PROTOTYPE#', base_prototype_id, workspace=workspace)
    if not item:
        raise RuntimeError(
            f'base_prototype_id: no PROTOTYPE document "{base_prototype_id}" in this project.'
        )
    return item


#: Cap on the product-context block in a prototype prompt (an other reference, beside the research's
#: RESEARCH_TOTAL_CAP). The PRD, the PR/FAQ and a revision's prior HTML have no fixed cap since 8.00.00: they are what
#: the prototype is built from, read whole within ``_prototype_budget`` (shared/prompt_budget.py).
PRODUCT_CONTEXT_CAP = 12000
#: Room for the logo instruction the build adds after its sources are shared out.
_LOGO_ROOM: Final = max(len(LOGO_INSTRUCTION), len(LOGO_REMOVED_INSTRUCTION)) + 2


def _prototype_budget() -> int:
    """The character budget of one prototype prompt: the 'prototype' surface's model's (shared/prompt_budget.py)."""
    return prompt_char_budget(surface_context_window_tokens('prototype'), output_tokens=PROTOTYPE_MAX_TOKENS)


def _revision_prior_html(raw: str) -> str:
    """A base prototype's HTML as a revision's model reads it: without our pin widget and walkthrough (both
    re-injected after generation), its inlined company logo back to the placeholder (base64 is no markup)."""
    return with_logo_placeholder(strip_walkthrough(strip_pin_widget(raw)))


def _visual_brief_section(project_id: str, doc_config: dict, *, workspace: WorkspaceScope | None) -> tuple[str, list[str]]:
    """The VISUAL BRIEF prompt section for the selected visuals, and their ids.

    No selection means the producer is never called, and an empty brief adds no
    section."""
    if not doc_config.get('selected_product_doc_ids'):
        return '', []
    visual_brief_block, used_visual_ids = _visual_brief(
        project_id, doc_config.get('selected_product_doc_ids'), workspace=workspace,
    )
    if not visual_brief_block:
        return '', used_visual_ids
    section = (
        '\n\nVISUAL BRIEF — uploaded mockups/screenshots of the look and feel '
        'to build:\n'
        f'{visual_brief_block}\n\n'
        'ACT ON THE VISUAL BRIEF ABOVE. Take the theme from these visuals in '
        'preference to the neutral defaults: set every :root custom property '
        'from the palette they describe (their dominant accent is --primary, '
        'and the lighter/soft/tint/background/text tones follow from what they '
        'show), take the LAYOUT MODE from them (a phone shell or a full-width '
        'top-nav web layout, whichever they depict), and match their corner '
        'radii, spacing and type weight. Where two visuals disagree, the '
        'EARLIER one wins. They describe the look, not the feature: what the '
        'screens contain and do still comes from the sections below.'
    )
    return section, used_visual_ids


def _product_context_section(project_id: str, doc_config: dict, *, workspace: WorkspaceScope | None) -> tuple[str, bool]:
    """The PRODUCT CONTEXT prompt section when asked for, and whether it was included.

    The section is added only when the block carries something. `_product_context`
    returns its placeholder both for "the project described nothing" and for a
    failed read, and a prompt section whose body says "(No product context
    provided.)" is worse than no section: it spends budget telling the model
    nothing. The flag returned is the same one the derivation records, so what
    reached the prompt and what the document claims cannot disagree.
    """
    if not doc_config.get('use_product_context'):
        return '', False
    product_context_block, included = _product_context(project_id, workspace=workspace)
    if not included:
        return '', False
    # Capped (PRODUCT_CONTEXT_CAP): `build_product_context_block` budgets uploaded
    # document text at 50k chars, which unbounded would crowd out the PRD this
    # prompt is actually built from.
    section = (
        f'\n\nPRODUCT CONTEXT (what this product is, who it is for):\n'
        f'{product_context_block[:PRODUCT_CONTEXT_CAP]}'
    )
    return section, True


def _prior_prototype_html(project_id: str, base: dict | None, *, workspace: WorkspaceScope | None) -> str:
    """The HTML of the prototype a revision is built from ('' when there is none)."""
    if base is None:
        return ''
    # New prototypes are S3-only and intentionally persist neither HTML
    # nor a signed URL. Their stable document id always derives the S3
    # key; legacy inline prototypes continue to fall back to `content`.
    if not (base.get('prototype_format') == 'html' or base.get('prototype_url')):
        return base.get('content', '')
    try:
        return _get_prototype_html(project_id, _document_id_of(base), workspace=workspace)
    except Exception as error:
        legacy = base.get('content', '')
        if not legacy:
            raise RuntimeError('Failed to read the base prototype HTML from S3.') from error
        logger.warning(
            f"Failed to read prior prototype HTML from S3; using legacy content: {error}"
        )
        return legacy


def _base_steps(project_id: str, base: dict | None, *, workspace: WorkspaceScope | None) -> list[dict]:
    """The walkthrough steps of the prototype a revision is built on (none for a fresh build).

    A base whose HTML cannot be read gives none: the revision still builds (its prompt never needed it
    when no feedback came with the id), it only starts without a walkthrough.
    """
    if base is None:
        return []
    try:
        return extract_steps(_prior_prototype_html(project_id, base, workspace=workspace))
    except RuntimeError:
        logger.warning('Base prototype HTML unreadable; the revision starts without a walkthrough')
        return []


def _revision_feedback_section(project_id: str, base: dict | None, feedback: str, prior: str | None = None, *,
                               workspace: WorkspaceScope | None, prior_chars: int | None = None) -> str:
    """The USER FEEDBACK prompt section of a feedback-driven revision (``prior``: the base's HTML, read once
    by the caller; else read here). The prior HTML (``_revision_prior_html``) is read whole, or its first
    ``prior_chars`` (its share of the prompt's budget, ``_generate_prototype``) with a note that it goes on (8.00.00:
    a fixed 24,000-character cut handed the model a fragment of the prototype it was to revise whole)."""
    raw = _prior_prototype_html(project_id, base, workspace=workspace) if prior is None else prior
    prior_html = _revision_prior_html(raw)
    prior_block = (
        f'\n\nEXISTING PROTOTYPE (revise this):\n{clipped_text("existing prototype", prior_html, prior_chars)}'
        if prior_html else ''
    )
    return (
        f'\n\nUSER FEEDBACK — make this the PRIMARY focus of the revision:\n{feedback}\n'
        'Revise the prototype to center on this feedback (e.g. change perspective, add/replace '
        'screens, adjust flows) while STILL staying consistent with the PRD/PR-FAQ above. '
        'Keep the offline-first single-HTML rules. Output the full revised HTML document.'
        f'{prior_block}'
    )


#: Room for " prototype (vNN)" under a display title's usual length.
PROTOTYPE_TITLE_BASE_CAP = 200


def default_prototype_title(prd: Mapping | None, prfaq: Mapping | None, fallback: str) -> str:
    """``'<feature> prototype'`` from the source PRD's series title, else the PR/FAQ's.

    The series title drops the ``(vN)`` and the wizard's `` — PRD`` label, so a
    build from "Checkout redesign — PRD (v3)" is "Checkout redesign prototype"
    (``(v1)`` is added on save). *fallback* only when neither has a title.
    """
    for document, document_type in ((prd, 'prd'), (prfaq, 'prfaq')):
        raw = (document or {}).get('base_title') or (document or {}).get('title')
        if isinstance(raw, str) and raw.strip():
            base = series_base_title(raw, document_type)[:PROTOTYPE_TITLE_BASE_CAP].rstrip()
            return f'{base} prototype'
    return fallback


def _finished_build_html(project_id: str, doc_id: str, title: str, html: str, base_steps: list,
                         logo_url: str | None, wordmark: str, *, workspace: WorkspaceScope | None,
                         card: CarriedCard | None = None) -> tuple[str, int]:
    """A built or revised prototype's HTML as it is stored, and how many logo uses it holds.

    A model-written walkthrough block (a fake one, or the base's echoed) never reaches a stored object: it is
    stripped, the logo is inlined (main's rules, shared/company_logo.py), then the revision's base steps (a fresh
    build has none: docs/prototype-builder.md, Part 1) and the pin widget go back in.
    """
    inlined, logo_uses = inline_logo(strip_walkthrough(html), logo_url, wordmark)
    return _with_pin_widget(project_id, doc_id, title, inject_walkthrough(inlined, base_steps),
                            workspace=workspace, card=card), logo_uses


def _requested_by_fields(doc_config: Mapping[str, Any], *, revision: bool) -> dict[str, dict[str, str]]:
    """A built prototype's actor fields: ``created_by`` the build's requester (``REQUESTED_BY_CONFIG``, from its route)
    and, for a revision through ``build-prototype``, ``edited_by`` too. Empty for a job started before the route
    recorded one (an upgrade's in-flight build): nothing is stamped rather than a guess."""
    requested_by = stored_actor(doc_config.get(REQUESTED_BY_CONFIG))
    if requested_by is None:
        return {}
    return {'created_by': requested_by, **({'edited_by': requested_by} if revision else {})}


def _carry_card(card: CarriedCard | None, projects_table: Any, project_id: str, item: Mapping[str, Any],
                doc_config: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> None:
    """The project's Validate card moved to the version just saved, and closed on the one it left (G185;
    shared/validation_card_carry.py ``carry``, best effort): as the build's requester."""
    forms_table = _aggregates_table()
    if card is None or forms_table is None:
        return
    carry(card, project_id, tables=(projects_table, forms_table), document_id=str(item['document_id']),
          form_id=scoped_pin_form_id(str(item['document_id']), workspace=workspace),
          actor=stored_actor(doc_config.get(REQUESTED_BY_CONFIG)) or {}, workspace=workspace)


def _ui_language_hint(doc_config: dict, *, otherwise: str) -> str:
    """The prompt's UI language line: Korean when the build asks for it, else ``otherwise``."""
    korean = str(doc_config.get('response_language')).startswith('ko')
    return 'Write the UI text in Korean.' if korean else otherwise


def _source_text(document: Mapping[str, Any] | None) -> str:
    """A prototype source document's text ('' without one)."""
    return str((document or {}).get('content') or '')


def _prototype_source_section(label: str, document: dict | None, chars: int | None = None) -> str:
    """The prompt's section of one source document (``label``): whole, or its first ``chars`` with a note; '' without
    content."""
    text = _source_text(document)
    return f'\n\n{label}:\n{clipped_text(label, text, chars)}' if text else ''


def _shared_prototype_sources(prd: dict | None, prfaq: dict | None, prior_length: int,
                              others: Sequence[str]) -> tuple[str, str, int]:
    """The PRD and PR/FAQ sections of a prototype prompt, and how much of a revision's prior HTML (``prior_length``
    characters) it reads (8.00.00). The three share the prototype surface's budget less the prompt's ``others`` parts
    (and room for the logo instruction and the notes): whole when they fit, else fairly (shared/prompt_budget.py),
    each cut followed by its note."""
    room = _LOGO_ROOM + note_room('PRD') + note_room('PR/FAQ') + note_room('existing prototype')
    prd_chars, prfaq_chars, prior_chars = document_shares(
        [len(_source_text(prd)), len(_source_text(prfaq)), prior_length],
        _prototype_budget() - sum(map(len, others)) - room)
    return (_prototype_source_section('PRD', prd, prd_chars), _prototype_source_section('PR/FAQ', prfaq, prfaq_chars),
            prior_chars)


def _generate_prototype(ctx, projects_table, project_id: str, job_id: str, doc_config: dict, *,
                        workspace: WorkspaceScope | None) -> dict:
    """
    Build a self-contained, offline-first HTML prototype from the latest PRD and
    PR/FAQ for this project, save it as a ProjectDocument of type 'prototype' with
    prototype_format='html'. The frontend renders the HTML in a sandboxed
    <iframe srcdoc> so inline CSS/JS run in isolation. Opus 5 builds the HTML.

    Two further inputs are read only when the request asks for them:
    `use_product_context` adds the project's product-context block, and
    `use_research` + `selected_research_ids` add named research reports. Both
    absent — every caller before they existed — produces the same prompt this
    function always produced.

    Everything is read and written in the job's ``workspace`` (3h-S7's build): its sources, grounding, design system
    and logo, the version and its listing, its object under ``ws/{ws}/prototypes/`` and its pin form, whose lookup row
    is claimed first (``_with_pin_widget``); the version names its form (``PIN_FORM_FIELD``) in a workspace.
    """
    from shared.converse import converse

    existing = get_versioned_document_by_allocation(
        projects_table, project_id, 'prototype', job_id, workspace=workspace,
    )
    if existing is not None:
        ctx.update_progress(100, 'saved')
        return {
            'document_id': existing['document_id'],
            'title': existing['title'],
        }
    doc_id = versioned_document_id(project_id, 'prototype', job_id)

    # Aimable build: `source_prd_id`/`source_prfaq_id` name the documents to read.
    # Absent — every caller before this existed, and the Overview card when the
    # project has one of each — means the newest of that type, as it always did.
    prd = _source_document(
        projects_table, project_id, 'PRD#',
        (doc_config.get('source_prd_id') or '').strip(), 'source_prd_id', workspace=workspace,
    )
    prfaq = _source_document(
        projects_table, project_id, 'PRFAQ#',
        (doc_config.get('source_prfaq_id') or '').strip(), 'source_prfaq_id', workspace=workspace,
    )

    if not prd and not prfaq:
        raise RuntimeError('No PRD or PR/FAQ found for this project. Generate at least one first.')

    project_name = _project_name(projects_table, project_id, workspace=workspace)

    title = doc_config.get('title') or default_prototype_title(prd, prfaq, f'Prototype: {project_name}')

    lang_hint = _ui_language_hint(doc_config, otherwise='Match the language of the brief.')

    # Optional brand targeting: doc_config.brand (e.g. "UNNI" or a domain). When
    # absent, the system prompt's neutral defaults apply.
    brand = (doc_config.get('brand') or '').strip()
    brand_section = f'BRAND: {brand}\n' if brand else ''

    # Beside BRAND because it is the same KIND of instruction; empty selection means
    # the producer is never called. See "Visual grounding" in the module docstring.
    visual_brief_section, used_visual_ids = _visual_brief_section(project_id, doc_config, workspace=workspace)

    # Optional extra grounding, ticked per build on the prototype card. Both
    # default off, so a request that asks for neither produces the prompt this
    # path has always produced, byte for byte.
    product_context_section, product_context_included = _product_context_section(project_id, doc_config,
                                                                                 workspace=workspace)

    # Research reports, scoped to RESEARCH# only — see `_research_documents` for
    # why this is not the shared document picker.
    research_docs = (
        _research_documents(projects_table, project_id, doc_config.get('selected_research_ids'), workspace=workspace)
        if doc_config.get('use_research') else []
    )
    # Bounded per report AND in total — see `_research_section`. The per-report cap
    # alone let ten reports contribute more than the PRD and PR/FAQ combined.
    research_section = _research_section(research_docs)

    # Optional feedback-driven regeneration: when the user gives feedback on an
    # existing prototype, we re-generate CENTERED on that feedback while still
    # honoring the PRD/PR-FAQ. We include the prior prototype HTML so the model
    # revises it (e.g. "switch to an admin-facing view") rather than starting over.
    feedback = (doc_config.get('feedback') or '').strip()
    base_prototype_id = (doc_config.get('base_prototype_id') or '').strip()
    # Resolved OUTSIDE the feedback section so an unresolvable id fails the
    # job whether or not feedback was sent alongside it. Absent, null or blank
    # still means "this build is not a revision".
    base = _base_prototype(projects_table, project_id, base_prototype_id, workspace=workspace)
    # Read once: a feedback revision's prompt and the steps it keeps come from the same HTML.
    prior = _prior_prototype_html(project_id, base, workspace=workspace) if feedback and base is not None else None

    # The company design system + company knowledge (Settings → Company and the
    # company memories), read only once every source above resolved. Both ''
    # when nothing is configured, which keeps the prompt byte-identical to the
    # golden baseline.
    grounding = _document_grounding(doc_config, fallback_query=title, workspace=workspace)
    system_prompt = with_guidance(PROTOTYPE_HTML_SYSTEM_PROMPT, grounding)
    with_design_system = _use_design_system(doc_config)
    design_system_section, company_context_section = _prototype_org_sections(
        grounding, with_design_system=with_design_system, workspace=workspace)
    # The model writes a placeholder for the uploaded logo; the image is inlined after generation.
    # Recorded from the design system itself, before the logo instruction (a logo alone is not a design system).
    design_system_included = _design_system_record(with_design_system, design_system_section)
    logo = _company_logo(with_design_system, workspace=workspace)
    logo_url = logo.data_url

    # (8.00.00) What the prototype is built from comes first and whole, within the budget the other parts leave.
    prd_section, prfaq_section, prior_chars = _shared_prototype_sources(
        prd, prfaq, len(_revision_prior_html(prior or '')) if feedback else 0,
        (project_name, brand_section, design_system_section, company_context_section, visual_brief_section,
         product_context_section, research_section, lang_hint, feedback))
    feedback_section = (_revision_feedback_section(project_id, base, feedback, prior, workspace=workspace,
                                                   prior_chars=prior_chars) if feedback else '')
    if logo_url:
        design_system_section += f'\n\n{LOGO_INSTRUCTION}'
    elif has_logo_placeholder(feedback_section):
        # The base prototype showed the uploaded logo, and there is none to use now: a drawn wordmark instead.
        feedback_section += f'\n\n{LOGO_REMOVED_INSTRUCTION}'

    user_prompt = PROTOTYPE_HTML_USER_TEMPLATE.format(
        project_name=project_name,
        brand_section=brand_section,
        design_system_section=design_system_section,
        company_context_section=company_context_section,
        visual_brief_section=visual_brief_section,
        product_context_section=product_context_section,
        prd_section=prd_section,
        prfaq_section=prfaq_section,
        research_section=research_section,
        lang_hint=lang_hint,
    ) + feedback_section

    ctx.update_progress(40, 'invoking_bedrock')
    # The 'prototype' surface defaults to Opus 5 — stronger frontend/design
    # instincts than the chat model — but admins can repoint it via the picker.
    # converse() drops `temperature` automatically for models that reject it
    # (Opus 5 / Sonnet 5), so we no longer hard-pin the model or temperature.
    raw = converse(
        prompt=user_prompt,
        system_prompt=system_prompt,
        surface='prototype',
        max_tokens=PROTOTYPE_MAX_TOKENS,
        step_name='build_prototype',
    )

    html = _extract_html(raw)
    if not html:
        raise RuntimeError('Prototype model did not return an HTML document.')
    base_steps = extract_steps(prior) if prior is not None else _base_steps(project_id, base, workspace=workspace)
    # The project's Validate card, carried to this version (G185): its form is born with it, and it moves here once
    # the version is saved (``_carry_card``).
    card = card_to_carry(projects_table, project_id, workspace=workspace)
    html, logo_uses = _finished_build_html(project_id, doc_id, title, html, base_steps,
                                           logo_url, brand or project_name, workspace=workspace, card=card)

    ctx.update_progress(80, 'saving_prototype')

    now = now_iso()

    # S3 remains first so a committed row never points at an object that was not
    # written. The deterministic key and conditional put make an S3-only partial
    # attempt safe to replay without overwriting its immutable artifact.
    prototype_identity = _put_prototype_html(project_id, doc_id, html, workspace=workspace)

    ctx.update_progress(90, 'saving_document')

    item_fields = {
        **prototype_identity,
        # A workspace's version names its own pin form (``scoped_pin_form_id``, a pure id: named even when the widget
        # degraded, so a later form write lands at it), as a version's save does; a deployment row keeps none, as
        # before, and is read with the deployment's formula (``form_id_of``).
        **({PIN_FORM_FIELD: scoped_pin_form_id(doc_id, workspace=workspace)} if workspace is not None else {}),
        **document_listing(project_id, now, workspace=workspace),
        # NO prototype_url here. `/prototypes/*` is restricted by a CloudFront
        # trusted key group (issue #229), so a usable URL carries a signature
        # and an expiry — persisting one would bake in an expiry that outlives
        # its own validity. The projects API mints a fresh signed URL at read
        # time from the derivable key (prototypes/{project_id}/{doc_id}.html).
        # 'html' → frontend renders via <iframe src=prototype_url>.
        # Older prototypes have no prototype_format and are JSON specs (legacy).
        'prototype_format': 'html',
        'job_id': job_id,
        'source_prd_id': (prd or {}).get('document_id'),
        'source_prfaq_id': (prfaq or {}).get('document_id'),
        # Same relation as source_prd_id/source_prfaq_id above, in the one shape
        # every document type uses. Those two stay exactly as they are (existing
        # readers, and pre-change prototypes, depend on them); this is additive.
        # A prototype built from only one of the two records only that one —
        # derivation_source drops the None that `(prd or {}).get(...)` yields.
        DERIVATION_FIELD: build_derivation(
            sources=[
                # `_document_id_of` for all three, rather than `.get('document_id')`
                # for two of them and the helper for the third: one idiom per call
                # site. It reads the same id and then falls back to the sort key, so
                # an absent document still yields '' and `derivation_source` drops it
                # exactly as it dropped the None before. The two `source_*_id`
                # attributes above keep `.get`, deliberately — a stored None and a
                # stored '' are different values to their existing readers.
                derivation_source(_document_id_of(prd or {}), ROLE_PROTOTYPE_PRD),
                derivation_source(_document_id_of(prfaq or {}), ROLE_PROTOTYPE_PRFAQ),
                # The research reports that reached the prompt, in the reference
                # role the shared vocabulary already has for "selected and fed to
                # the model". Recorded from the documents themselves rather than
                # from the requested ids, so this stays "what was used" — and
                # `_research_documents` raises rather than dropping, so the two
                # cannot silently differ.
                *(derivation_source(_document_id_of(d), ROLE_REFERENCE) for d in research_docs),
            ],
            # Reference documents only. The visuals below are counted separately,
            # in `visual_document_ids`, because they are not ProjectDocuments and
            # a reader resolving this count against the document list would come
            # up short by however many were selected.
            selected_document_count=len([d for d in (prd, prfaq) if d]) + len(research_docs),
            # Whether the product-context block actually carried anything, not
            # whether it was asked for: a build that ticked the box on a project
            # that describes nothing must not claim it was grounded.
            product_context_included=product_context_included,
            # The visuals the PRODUCER said reached the prompt, never the ids the
            # request selected — the same invariant as `product_context_included`
            # just above and as the research sources. A build that selected three
            # visuals of which one was unreadable records two, so the record cannot
            # claim grounding the model never saw. Deliberately NOT `sources`
            # entries: a visual is a product document under its own sort key, so a
            # `sources` lookup would never resolve it (see shared/derivation.py).
            visual_document_ids=used_visual_ids,
            # True when the design system reached the prompt, False when the build
            # was told not to read it (a revision inherits that choice), omitted
            # when it was asked for but none is configured.
            design_system_included=design_system_included,
            company_logo_included=logo_record(logo.uploaded, logo_uses),
            **derivation_knowledge(grounding),
        ),
        'created_at': now,
    }
    if feedback:
        # Record that this prototype is a feedback-driven revision of a prior one.
        # Deliberately NOT folded into `derivation`: "this replaces that" is a
        # different relation from "this was built from that" (a held product
        # decision), so the revision fields stay as they are.
        item_fields['revised_from_id'] = base_prototype_id or None
        item_fields['revision_feedback'] = feedback[:2000]
    # Who asked (D4): the job row that also names them expires, the version does not.
    item_fields.update(_requested_by_fields(doc_config, revision=bool(feedback)))
    item_fields.update(artifact_ai_mode.artifact_fields(doc_config))
    # The source the build read without: a PRD or a PR/FAQ it could not find (tenet 2).
    item_fields['methodology'] = methodology.build('prototype', [
        {'step': step, 'reason': methodology.REASON_MISSING}
        for step, doc in (('prd', prd), ('prfaq', prfaq)) if not doc
    ])
    item = persist_versioned_document(
        projects_table,
        project_id,
        'prototype',
        title,
        job_id,
        item_fields, workspace=workspace,
    )
    _carry_card(card, projects_table, project_id, item, doc_config, workspace=workspace)
    ctx.update_progress(100, 'saved')
    return {'document_id': item['document_id'], 'title': item['title']}


# A draft (docs/prototype-builder.md, part 2) is the build's prompt with its grounding, asked for one
# change and a summary of it. The build's system prompt says "the HTML and nothing else", so this
# replaces that one rule for a draft; every other rule of the build holds.
PROTOTYPE_DRAFT_OUTPUT_RULES = """

THIS REQUEST IS A DRAFT REVISION, AND ITS OUTPUT FORMAT REPLACES "OUTPUT FORMAT" ABOVE:
- First a <change_summary> block: plain text, one line per change in the form "screen: what changed", at most 12 lines, no HTML and no Markdown.
- Then the full revised HTML document, starting with <!DOCTYPE html> and ending with </html>.
- Nothing before, between or after them."""

PROTOTYPE_DRAFT_USER_TEMPLATE = """Revise the clickable HTML prototype below as the editor asks. Make the change asked for and keep everything else as it is.

PROJECT: {project_name}
{design_system_section}{company_context_section}

EDITOR'S INSTRUCTION:
{instruction}

Answer with the <change_summary> block first (at most 12 lines, "screen: what changed"), then the full revised HTML document. Keep the offline-first single-HTML rules. {lang_hint}

EXISTING PROTOTYPE (revise this):
{prior_html}"""

# A feedback draft (Part 3's Incorporate): the same draft, made from tester pins the editor selected, which
# reach the model only inside the <prototype_pins> DATA block (incorporation_pins_block), answered per pin id.
PROTOTYPE_INCORPORATE_OUTPUT_RULES = """

THIS REQUEST IS A DRAFT REVISION FROM TESTER FEEDBACK, AND ITS OUTPUT FORMAT REPLACES "OUTPUT FORMAT" ABOVE:
- First a <change_summary> block: plain text, one line per change in the form "screen: what changed", at most 12 lines, no HTML and no Markdown.
- Then a <pin_outcomes> block: one line for every pin id in the tester pins, exactly "pin_id: Done: what changed" or "pin_id: Not done: why" (it contradicts the PRD, needs data the prototype does not have, or conflicts with another selected pin). Plain text, one line each.
- Then the full revised HTML document, starting with <!DOCTYPE html> and ending with </html>.
- Nothing before, between or after them."""

PROTOTYPE_INCORPORATE_USER_TEMPLATE = """Revise the clickable HTML prototype below to address the tester feedback the editor selected. Change what the feedback asks for where it fits the product, and keep everything else as it is.

PROJECT: {project_name}
{design_system_section}{company_context_section}

{pins_block}

Answer with the <change_summary> block first (at most 12 lines, "screen: what changed"), then the <pin_outcomes> block (one line per pin id: Done or Not done, and why), then the full revised HTML document. Keep the offline-first single-HTML rules. {lang_hint}

EXISTING PROTOTYPE (revise this):
{prior_html}"""


def _incorporation_input(doc_config: dict, *, workspace: WorkspaceScope | None) -> tuple[str, list[str], list[str]]:
    """``(the pins DATA block, the ids it carries, every withheld id)`` of a feedback draft's accepted pins.

    The pins are read again by key (the start resolved them; one may have gone since), and the block
    withholds a flagged pin again (fail closed). No pin left to send ends the job (a 4xx: nothing to draft).
    Read in ``workspace``'s own pin partitions (3h-S7's drafts part 2).
    """
    table = _aggregates_table()
    if table is None:
        raise RuntimeError('The pins table is not configured.')
    pins = [pin for pin in (get_pin(table, str(entry.get('form_id')), str(entry.get('pin_id')), workspace=workspace)
                            for entry in accepted_pins(doc_config))
            if pin is not None]
    block, withheld_now = incorporation_pins_block(pins)
    raw_withheld = doc_config.get('withheld')
    earlier = [str(pin_id) for pin_id in raw_withheld] if isinstance(raw_withheld, list) else []
    withheld = list(dict.fromkeys([*earlier, *withheld_now]))
    sent = [str(pin.get('pin_id')) for pin in pins if str(pin.get('pin_id')) not in withheld]
    if not block:
        raise ValidationError('No selected pin can be sent to the AI.')
    return block, sent, withheld


def _project_name(projects_table, project_id: str, *, workspace: WorkspaceScope | None) -> str:
    """The project's name from its ``META`` row in ``workspace``'s project ('Project' when it has none)."""
    key = {'pk': project_pk(project_id, workspace=workspace), 'sk': 'META'}
    item = projects_table.get_item(Key=key).get('Item') or {}
    return item.get('name') or 'Project'


#: A draft job's base version whose HTML object is gone (``_base_version_html``).
BASE_HTML_GONE: Final = 'The prototype version this draft was asked on is no longer stored.'


def _prior_draft_attempt(project_id: str, job_id: str, *, workspace: WorkspaceScope | None) -> bool:
    """Whether an earlier delivery of this job already stored its detail AND its object.

    The detail is written before the object, so both present means one attempt wrote both and
    they describe the same HTML: the job completes without a second model call. Anything less
    is drafted again (the object, write-once, is only ever written after its own detail).
    """
    row = get_jobs_table().get_item(Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'JOB#{job_id}'},
                                    ConsistentRead=True).get('Item') or {}
    if not isinstance(row.get(DRAFT_FIELD), Mapping):
        return False
    try:
        return draft_object_exists(_s3(), SCRATCH_BUCKET, project_id, job_id, workspace=workspace)
    except ClientError as error:
        # (this role lists no key names, so a draft object not written yet answers 403: ``_s3``)
        if is_unlisted_missing_s3_object(error):
            return False
        raise


def _base_version_html(project_id: str, base: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> str:
    """The draft's base version's HTML (``version_html``); its object gone (a 403 here, ``_s3``) ends the job."""
    try:
        return version_html(_s3(), SCRATCH_BUCKET, project_id, base, workspace=workspace)
    except ClientError as error:
        if is_unlisted_missing_s3_object(error):
            raise NotFoundError(BASE_HTML_GONE) from error
        raise


def _draft_prototype(ctx, projects_table, project_id: str, job_id: str, doc_config: dict, *,
                     workspace: WorkspaceScope | None) -> dict:
    """One draft: the base version's HTML revised by the editor's instruction, stored as the job's draft.

    A feedback draft (``kind: feedback``) is revised from the selected tester pins instead, given as
    ``incorporation_pins_block``'s DATA block, and its detail adds the per-pin ``outcomes`` (accepted
    ids only), ``withheld`` and ``ignored`` (``parse_pin_outcomes``). Nothing is marked here: Apply does.
    Writes no document row and no pin form: the detail (``summary``, the base, the
    instruction, ``llm_metadata``) on the job row, then the HTML at the job's draft key
    with no metadata, the pin widget stripped (the model may echo one). The result is
    exactly ``{draft_id}``, which the job status shows a viewer too. The base is re-read
    by id; a series that moved past it still gets its draft (Apply then answers 409).

    Everything is read and written in the job's ``workspace`` (3h-S7's drafts part 2): the base and its HTML, the
    pins, the grounding (the workspace's own company context), the project's name, the job row and the draft's
    object, and since 3h-S7's data item its design system and company logo too (only a logo key under its own
    prefix, ``shared/company_logo.py`` ``logo_keys``), never another scope's.
    """
    from shared.converse import answering_model, converse_detailed

    if _prior_draft_attempt(project_id, job_id, workspace=workspace):
        ctx.update_progress(100, 'saved')
        return {'draft_id': job_id}
    base_id = str(doc_config.get('base_document_id') or '')
    base = _document_by_id(projects_table, project_id, 'PROTOTYPE#', base_id, workspace=workspace) if base_id else None
    if base is None:
        raise NotFoundError('The prototype version this draft was asked on no longer exists.')
    # The company logo WE inlined goes back to its placeholder, as in a revision: base64 is no markup to revise.
    prior_html = _revision_prior_html(_base_version_html(project_id, base, workspace=workspace))
    instruction = str(doc_config.get('instruction') or '').strip()
    if not instruction:
        raise ValidationError('The draft has no instruction.')
    feedback = doc_config.get('kind') == KIND_FEEDBACK
    pins_block, sent, withheld = (_incorporation_input(doc_config, workspace=workspace) if feedback
                                  else ('', [], []))

    project_name = _project_name(projects_table, project_id, workspace=workspace)
    lang_hint = _ui_language_hint(doc_config, otherwise='Match the language of the existing prototype.')
    # The grounding a revision gets: company knowledge in the system prompt, and the design
    # system unless the base was built without it (a revision inherits that choice).
    grounding = _document_grounding(doc_config, fallback_query=str(base.get('title') or ''), workspace=workspace)
    # The draft's own scope's design system (a workspace's, since 3h-S7's data item; never the deployment's for it).
    with_design_system = (base.get(DERIVATION_FIELD) or {}).get('design_system_included') is not False
    design_system_section, company_context_section = _prototype_org_sections(
        grounding, with_design_system=with_design_system, workspace=workspace)
    # The logo uploaded now, as a revision does (7.00.00): the model keeps the placeholder, the image is inlined
    # after; with none to use any more, the model draws a wordmark where the base showed the logo. The logo belongs
    # to the design system: the draft's own scope's, never another's.
    logo = _company_logo(with_design_system, workspace=workspace)
    logo_url = logo.data_url
    if logo_url:
        design_system_section += f'\n\n{LOGO_INSTRUCTION}'
    elif has_logo_placeholder(prior_html):
        design_system_section += f'\n\n{LOGO_REMOVED_INSTRUCTION}'
    sections = {'project_name': project_name, 'design_system_section': design_system_section,
                'company_context_section': company_context_section, 'lang_hint': lang_hint}
    # (8.00.00) The version to revise comes whole, within the prototype surface's budget less the other parts.
    others = sum(map(len, (*sections.values(), instruction, pins_block))) + note_room('existing prototype')
    sections['prior_html'] = clipped_text('existing prototype', prior_html, _prototype_budget() - others)
    if feedback:
        user_prompt = PROTOTYPE_INCORPORATE_USER_TEMPLATE.format(pins_block=pins_block, **sections)
        rules = PROTOTYPE_INCORPORATE_OUTPUT_RULES
    else:
        user_prompt = PROTOTYPE_DRAFT_USER_TEMPLATE.format(instruction=instruction, **sections)
        rules = PROTOTYPE_DRAFT_OUTPUT_RULES
    system_prompt = with_guidance(PROTOTYPE_HTML_SYSTEM_PROMPT + rules, grounding)

    ctx.update_progress(40, 'invoking_bedrock')
    reply = converse_detailed(prompt=user_prompt, system_prompt=system_prompt, surface='prototype',
                              max_tokens=PROTOTYPE_MAX_TOKENS, step_name='draft_prototype')
    summary, rest = parse_change_summary(reply.text)
    detail: dict = {}
    if feedback:
        outcomes, ignored, rest = parse_pin_outcomes(rest, sent)
        detail = {'kind': KIND_FEEDBACK, 'outcomes': outcomes, 'withheld': withheld, 'ignored': ignored}
    html = _extract_html(rest)
    if not html:
        raise RuntimeError('Prototype model did not return an HTML document.')

    ctx.update_progress(80, 'saving_draft')
    # Neither the widget nor a walkthrough block (the model may echo or fake one): Apply adds the base's steps.
    # The logo is inlined here, so Apply stores it as it is. A leftover placeholder becomes the project's name: a
    # draft carries no brand (only a build's dialog sends one), where a build's wordmark uses the brand first.
    draft, logo_uses = inline_logo(strip_walkthrough(strip_pin_widget(html)), logo_url, project_name)
    record_draft(get_jobs_table(), project_id, job_id, {
        'summary': summary, 'base_document_id': base_id, 'base_version': int(doc_config['base_version']),
        'instruction': instruction,
        'llm_metadata': pass_llm_metadata(answering_model(reply, 'prototype'), DRAFT_PROMPT_VERSION),
        # Apply records it as the version's ``company_logo_included`` (shared/prototype_drafts.py): as a build
        # does, True only when the logo was actually inlined (company_logo.logo_record).
        DRAFT_LOGO_KEY: {'included': logo_record(logo.uploaded, logo_uses)},
        **detail,
    }, workspace=workspace)
    put_draft_html(_s3(), SCRATCH_BUCKET, project_id, job_id, draft, workspace=workspace)
    ctx.update_progress(100, 'saved')
    return {'draft_id': job_id}


def _product_extract(ctx: JobContext, projects_table, project_id: str, job_id: str, doc_config: dict) -> dict:
    """One product extract: this bundle's projects table, the raw bucket and the Bedrock client (the extract fences each
    source with shared/product_sources.py's markers, the PRD / PR-FAQ block's)."""
    clients = product_extract.Clients(table=projects_table, s3=get_s3_client(), bucket=SCRATCH_BUCKET,
                                      bedrock=get_bedrock_client())
    return product_extract.run(ctx, project_id, job_id, doc_config, clients=clients)


#: The works of this handler that take a workspace: the product extract (3h-S8, part 1: its sources, proposal, lock and
#: objects are the job's scope's), the PRD / PR-FAQ and the product report (part 4: the project's partition, its
#: feedback window and labels, its product context, the document's allocation and save, the job row, and the
#: workspace's own company context with no memory), and a prototype's draft (3h-S7's drafts part 2: its base, pins,
#: grounding, job row and object in the job's scope).
PER_WORKSPACE_WORKS: Final = frozenset({'product_extract', 'prd', 'prfaq', 'product_report', DRAFT_JOB_TYPE,
                                        'build_prototype'})


def _per_workspace_work(doc_config: Mapping[str, Any]) -> bool:
    """Whether this job's work takes a workspace (shared/jobs.py ``job_handler``): ``PER_WORKSPACE_WORKS`` (a config
    without a ``doc_type`` is a PRD, as ``handle_job`` reads it). A prototype's draft runs in its job's workspace
    since 3h-S7's drafts part 2, and its build since 3h-S7's build."""
    return doc_config.get('doc_type', 'prd') in PER_WORKSPACE_WORKS


@job_handler(error_message='Document generation failed', per_workspace=_per_workspace_work)
def handle_job(ctx: JobContext, project_id: str, job_id: str, doc_config: dict) -> dict:
    """Handle async document generation job (PRD/PRFAQ).

    Uses multi-step LLM chains loaded from prompt templates for higher quality
    output and better support for CJK languages.

    Args:
        ctx: Job context for progress updates
        project_id: Project ID
        job_id: Job ID
        doc_config: Document configuration (doc_type, title, feature_idea, data_sources, etc.)

    Returns:
        Result dict with document_id and title

    The job's workspace (``ctx.workspace``, None the deployment's) is every read's and write's below: the works
    ``_per_workspace_work`` names run in it, and ``job_handler`` refuses any other work of a workspace's job before
    this function runs.
    """
    workspace = ctx.workspace
    dynamodb = get_dynamodb_resource()
    projects_table = dynamodb.Table(PROJECTS_TABLE)
    feedback_table = dynamodb.Table(FEEDBACK_TABLE)

    ctx.update_progress(10, 'gathering_context')

    doc_type = doc_config.get('doc_type', 'prd')
    title = doc_config.get('title', 'Untitled')
    feature_idea = doc_config.get('feature_idea', '')

    # Product/Service Description report — reuse the existing generate_report
    # function (which already does its own Bedrock call + DynamoDB write).
    # We branch here so the Generate-report button can run async without API
    # Gateway's 29s ceiling tripping it.
    if doc_type == 'product_report':
        try:
            from api.product_context import generate_report as pc_generate_report
        except ImportError as e:
            raise RuntimeError(f'product_context module not available: {e}') from e
        ctx.update_progress(50, 'generating_report')
        result = pc_generate_report(project_id, {
            'response_language': doc_config.get('response_language'),
            'title': title,
        }, workspace=workspace)
        ctx.update_progress(100, 'saved')
        doc_item = result.get('document', {})
        return {
            'document_id': doc_item.get('document_id'),
            'title': doc_item.get('title'),
        }

    # The Product tab's extract (7.104.00, shared/product_extract.py): the ready sources read, one streamed model
    # call within this invocation's deadline, the proposal written. Nothing reaches the product context until a
    # person accepts a field (shared/product_proposals.py).
    if doc_type == 'product_extract':
        return _product_extract(ctx, projects_table, project_id, job_id, doc_config)

    # Build Prototype — generate a single-file HTML React/Tailwind demo from
    # the source PRD/PR-FAQ. Display via iframe srcdoc; no compile step.
    if doc_type == 'build_prototype':
        ctx.update_progress(20, 'loading_source_documents')
        return _generate_prototype(ctx, projects_table, project_id, job_id, doc_config, workspace=workspace)

    # A draft of an editor's instruction (docs/prototype-builder.md, part 2): no row, one object.
    if doc_type == DRAFT_JOB_TYPE:
        ctx.update_progress(20, 'loading_base_prototype')
        return _draft_prototype(ctx, projects_table, project_id, job_id, doc_config, workspace=workspace)

    # Resolved BEFORE anything is read or billed: an unmapped type fails the job
    # here with a clear message instead of being generated as something else.
    spec = _chain_doc_type(doc_type)

    existing = get_versioned_document_by_allocation(
        projects_table, project_id, doc_type, job_id, workspace=workspace,
    )
    if existing is not None:
        return {
            'document_id': existing['document_id'],
            'title': existing['title'],
        }

    gathered, product_context_str, product_context_included, grounding = _chain_inputs(
        ctx, projects_table, feedback_table, project_id, doc_config, workspace=workspace,
    )

    ctx.update_progress(50, 'generating_document')

    content, analysis = _generate_chain_document(
        ctx, spec, feature_idea, gathered.feedback_context, gathered.personas_context,
        doc_config, product_context_str, grounding=grounding, upstream=gathered.upstream_documents,
    )

    ctx.update_progress(90, 'saving_document')
    feedback_fields = _stashed_feedback_fields(gathered.feedback)
    content, analysis = _cited(content, analysis, gathered.feedback.review_ids, feedback_fields)
    content, analysis, methodology_block = _quotes_checked(
        content, analysis, received_quote_evidence(_quote_evidence(gathered, doc_config)), feedback_fields,
        _response_language(doc_config), _final_methodology(doc_config, gathered))
    item_fields = _document_item_fields(
        project_id, job_id, feature_idea, content,
        _derivation(gathered, product_context_included, grounding),
        analysis,
        feedback_fields,
        _date_basis_fields(doc_config),
        methodology_block,
        workspace=workspace,
    )

    item = persist_versioned_document(
        projects_table,
        project_id,
        doc_type,
        title,
        job_id,
        item_fields, workspace=workspace,
    )
    return {'document_id': item['document_id'], 'title': item['title'], **_without_corpus_ids(feedback_fields),
            'methodology': methodology_block}


# ── Step Functions step handlers ─────────────────────────────────────────────
#
# PRD/PR-FAQ generation is a multi-step LLM chain where each step can itself run
# for minutes (each step's output is long, and the converse() auto-continuation
# resumes truncated output across several Bedrock calls). Running the whole chain
# in one Lambda invocation overruns the 15-minute Lambda ceiling for long CJK
# documents. So we split the chain across Lambda invocations orchestrated by a
# Step Functions state machine — each LLM step gets its own fresh 15-minute
# budget, and output is never truncated to fit. This mirrors the research
# workflow (research_step_handler.py).
#
# State flow (Step Functions passes results between invocations):
#   gather   → build chain steps + context  → {steps, doc_type, title, feature_idea}
#   run_step → execute ONE chain step (index i), return its text
#   save     → assemble final document, persist to DynamoDB
#
# `steps` carries each chain step's system/user/max_tokens. `results` accumulates
# each step's output text. `{previous}` in a step's user prompt is substituted
# with the prior step's result, exactly like converse_chain does.

from shared.converse import chain_step_request, converse  # noqa: E402  (used by run_step)

# ── Claim-check S3 helpers ───────────────────────────────────────────────────
# Step Functions state is capped at 256KB; long step prompts/outputs don't fit.
# We stash them in S3 under a per-job prefix and pass only the key in SF state.
# The whole prefix is best-effort cleaned at save time.

def _scratch_key(job_id: str, name: str) -> str:
    return f"scratch/document_jobs/{job_id}/{name}.txt"


def _s3():
    """The scratch/prototype bucket client: the Lambda's one shared S3 client (built once per environment).

    The role holds no ``s3:ListBucket`` (8.00.00: it may not list the raw bucket's key names), so S3 answers a read
    of a key it is granted that is not stored with 403, not 404: the reads that decide on a missing object
    (``_prior_draft_attempt``, ``_base_version_html``) take a denial as missing (``is_unlisted_missing_s3_object``)."""
    return get_s3_client()


def _put_text(key: str, text: str) -> str:
    _s3().put_object(Bucket=SCRATCH_BUCKET, Key=key, Body=text.encode('utf-8'))
    return key


def _get_text(key: str) -> str:
    return _s3().get_object(Bucket=SCRATCH_BUCKET, Key=key)['Body'].read().decode('utf-8')


def _read_scratch_json(job_id: str, name: str, default: dict, what: str) -> dict:
    """A JSON object the gather step stashed under ``name``, or ``default``.

    Never raises: a document that reaches the save step must be saved even if a
    side record could not be read back (an execution replayed against a scratch
    prefix that was already cleaned, or one gathered by an older deployment that
    did not write it). The default is a legitimate "unknown", not an error.
    """
    import json as _json
    try:
        value = _json.loads(_get_text(_scratch_key(job_id, name)))
    except Exception:
        logger.exception(f"Could not read {what} for job {job_id} (non-fatal; saving without it)")
        return default
    return value if isinstance(value, dict) else default


def _read_derivation(job_id: str) -> dict:
    """The derivation the gather step stashed, or an empty one ("no lineage")."""
    return _read_scratch_json(job_id, 'derivation', build_derivation(), 'derivation')


def _read_feedback_usage(job_id: str) -> dict:
    """The feedback usage the gather step stashed, or ``{}`` (unknown — omitted).

    A malformed id list is dropped (the document saves without it); an execution
    gathered before #236 stashed none, and its document simply has no corpus ids.
    """
    stashed = _read_scratch_json(job_id, 'feedback_usage', {}, 'feedback usage')
    if INPUT_FEEDBACK_IDS_FIELD not in stashed:
        return stashed
    ids = received_input_feedback_ids(stashed[INPUT_FEEDBACK_IDS_FIELD])
    return {**_without_corpus_ids(stashed), **input_feedback_fields(ids or [])}


def _read_review_numbers(job_id: str) -> list[str]:
    """What each review number of the prompts named, as the gather step stashed it, or ``[]`` (an execution gathered
    before 8.00.00: its marks resolve to nothing and go)."""
    stashed = _read_scratch_json(job_id, 'review_numbers', {}, 'review numbers').get('reviews')
    return [one if isinstance(one, str) else '' for one in stashed] if isinstance(stashed, list) else []


def _read_methodology(job_id: str) -> dict:
    """The methodology block the gather step stashed, or ``{}`` (an execution gathered before it: no block)."""
    return _read_scratch_json(job_id, 'methodology', {}, 'methodology')


def _read_quote_evidence(job_id: str) -> tuple[list[tuple[str, str]] | None, str | None]:
    """The quote evidence and language the gather step stashed; ``(None, None)`` for an execution gathered before Q1
    (its quotations are left unchecked, never all marked illustrative)."""
    stashed = _read_scratch_json(job_id, 'quote_evidence', {}, 'quote evidence')
    return received_quote_evidence(stashed.get('reviews')), _response_language(stashed)


def _read_date_basis(job_id: str) -> dict:
    """The date basis the gather step stashed (re-validated), or ``{}`` (unknown — omitted)."""
    stashed = _read_scratch_json(job_id, 'date_basis', {}, 'date basis')
    return _date_basis_fields(stashed) if 'date_basis' in stashed else {}


def _build_steps(project_id: str, job_id: str, doc_config: dict, *, workspace: WorkspaceScope | None) -> dict:
    """gather step: fetch context, build chain steps, stash them in S3.

    Each chain step (system/user prompt with context injected) can be tens of KB,
    so the step list goes to S3 and only its key rides through SF state.
    ``workspace``: the run's (its ``run_scope``), every read's and the job row's.
    """
    dynamodb = get_dynamodb_resource()
    projects_table = dynamodb.Table(PROJECTS_TABLE)
    feedback_table = dynamodb.Table(FEEDBACK_TABLE)

    ctx = JobContext(project_id, job_id, workspace=workspace)
    ctx.update_progress(10, 'gathering_context')

    doc_type = doc_config.get('doc_type', 'prd')
    title = doc_config.get('title', 'Untitled')
    feature_idea = doc_config.get('feature_idea', '')
    # Before any read: an unmapped type fails the execution (→ error step →
    # job failed with this message) with no feedback read and no model call.
    spec = _chain_doc_type(doc_type)

    existing = get_versioned_document_by_allocation(
        projects_table, project_id, doc_type, job_id, workspace=workspace,
    )
    if existing is not None:
        _complete_with_existing(project_id, job_id, existing, workspace=workspace)
        return {
            'doc_type': doc_type,
            'title': existing['title'],
            'feature_idea': feature_idea,
            'num_steps': 0,
            'replayed': True,
        }

    gathered, product_context_str, product_context_included, grounding = _chain_inputs(
        ctx, projects_table, feedback_table, project_id, doc_config, workspace=workspace,
    )

    chain_steps = with_writer_brief(with_upstream_documents(_with_step_guidance(spec.build_steps(
        feature_idea=prompt_feature_idea(doc_config),
        personas_context=gathered.personas_context,
        feedback_context=gathered.feedback_context,
        product_context=product_context_str,
        response_language=doc_config.get('response_language'),
    ), grounding), gathered.upstream_documents), doc_config)

    import json as _json
    _put_text(_scratch_key(job_id, 'steps'), _json.dumps(chain_steps))
    # The derivation is decided here (this is where the inputs are read) but
    # written by the save step several Lambda invocations later. It rides the
    # same claim-check as the step prompts rather than Step Functions state, so
    # the state machine definition needs no new field and an in-flight execution
    # started on the previous definition still saves a derivation.
    _put_text(
        _scratch_key(job_id, 'derivation'),
        _json.dumps(_derivation(gathered, product_context_included, grounding)),
    )
    # Same claim-check, same reason, for the feedback-budget outcome (#231) and
    # the ids of the reviews the prompts held (#236).
    _put_text(
        _scratch_key(job_id, 'feedback_usage'),
        _json.dumps(_stashed_feedback_fields(gathered.feedback)),
    )
    # And for what each review number of the prompts names, which the save step resolves the marks with (G138).
    _put_text(_scratch_key(job_id, 'review_numbers'), _json.dumps({'reviews': list(gathered.feedback.review_ids)}))
    # And for the reviews' words the document's quotations are checked against, in its language (Q1).
    _put_text(_scratch_key(job_id, 'quote_evidence'), _json.dumps(
        {'reviews': _quote_evidence(gathered, doc_config), 'response_language': _response_language(doc_config)}))
    # And for the date basis the feedback was read with (#258).
    _put_text(_scratch_key(job_id, 'date_basis'), _json.dumps(_date_basis_fields(doc_config)))
    # And for the methodology block (shared/methodology.py): what the save step stores on the document.
    _put_text(_scratch_key(job_id, 'methodology'), _json.dumps(_final_methodology(doc_config, gathered)))
    # And for the model profile (shared/model_profile.py): run_step gets only ids from the state.
    _put_text(_scratch_key(job_id, 'model_profile'), _json.dumps(payload_fields()))

    ctx.update_progress(15, 'context_ready')
    # S3 keys are deterministic from (job_id, index), so SF state carries only
    # scalars — no growing arrays — which keeps every state transition tiny.
    return {
        'doc_type': doc_type,
        'title': title,
        'feature_idea': feature_idea,
        'num_steps': len(chain_steps),
        'replayed': False,
    }


def _run_one_step(project_id: str, job_id: str, index: int, *, workspace: WorkspaceScope | None) -> None:
    """run_step: execute a single chain step in its own Lambda invocation.

    Reads the step list and the previous step's output from S3 (deterministic
    keys), runs converse() (which auto-continues past maxTokens internally, with
    a full 15-min Lambda budget to itself), writes this step's output to S3.
    Its progress is written on the run's job row (``workspace``'s).
    """
    import json as _json
    steps = _json.loads(_get_text(_scratch_key(job_id, 'steps')))
    step = steps[index]
    total = len(steps)
    step_name = step.get('step_name', f'llm_step_{index + 1}')

    # Map step progress into the 15-85% band so the UI shows steady movement.
    progress = 15 + int((index / total) * 70)
    JobContext(project_id, job_id, workspace=workspace).update_progress(progress, step_name)

    previous = _get_text(_scratch_key(job_id, f'result_{index - 1}')) if index > 0 else ''
    cache_prefix, system, user = chain_step_request(step, previous)

    logger.info(f"[DOCSTEP] step {index + 1}/{total} '{step_name}': max_tokens={step.get('max_tokens', 4096)}")
    result = converse(
        prompt=user,
        system_prompt=system,
        max_tokens=step.get('max_tokens', 4096),
        thinking_budget=step.get('thinking_budget', 0),
        surface=step.get('surface', 'documents'),
        step_name=step_name,
        cache_prefix=cache_prefix,
    )
    logger.info(f"[DOCSTEP] step '{step_name}' produced {len(result)} chars")
    _put_text(_scratch_key(job_id, f'result_{index}'), result)


def _assemble_and_save(project_id: str, job_id: str, doc_type: str, title: str,
                       feature_idea: str, num_steps: int, *, workspace: WorkspaceScope | None) -> dict:
    """save step: read step outputs from S3, assemble the document, persist (in the run's ``workspace``)."""
    spec = _chain_doc_type(doc_type)
    dynamodb = get_dynamodb_resource()
    projects_table = dynamodb.Table(PROJECTS_TABLE)
    existing = get_versioned_document_by_allocation(
        projects_table, project_id, doc_type, job_id, workspace=workspace,
    )
    if existing is not None:
        return _complete_with_existing(project_id, job_id, existing, workspace=workspace)

    JobContext(project_id, job_id, workspace=workspace).update_progress(90, 'saving_document')

    results = [_get_text(_scratch_key(job_id, f'result_{i}')) for i in range(num_steps)]

    content, analysis = spec.assemble(ChainOutput(title, results))

    feedback_fields = _read_feedback_usage(job_id)
    content, analysis = _cited(content, analysis, _read_review_numbers(job_id), feedback_fields)
    evidence, language = _read_quote_evidence(job_id)
    content, analysis, methodology_block = _quotes_checked(content, analysis, evidence, feedback_fields, language,
                                                           _read_methodology(job_id))
    item_fields = _document_item_fields(
        project_id, job_id, feature_idea, content, _read_derivation(job_id), analysis,
        feedback_fields, _read_date_basis(job_id), methodology_block, workspace=workspace,
    )

    item = persist_versioned_document(
        projects_table,
        project_id,
        doc_type,
        title,
        job_id,
        item_fields, workspace=workspace,
    )

    # Best-effort cleanup of the scratch prefix for this job.
    try:
        keys: list[ObjectIdentifierTypeDef] = [
            {'Key': _scratch_key(job_id, 'steps')},
            {'Key': _scratch_key(job_id, 'derivation')},
            {'Key': _scratch_key(job_id, 'feedback_usage')},
            {'Key': _scratch_key(job_id, 'date_basis')},
            {'Key': _scratch_key(job_id, 'methodology')},
            {'Key': _scratch_key(job_id, 'review_numbers')},
            {'Key': _scratch_key(job_id, 'quote_evidence')},
            *({'Key': _scratch_key(job_id, f'result_{i}')} for i in range(num_steps)),
        ]
        _s3().delete_objects(Bucket=SCRATCH_BUCKET, Delete={'Objects': keys})
    except Exception:
        logger.exception("Scratch cleanup failed (non-fatal)")

    result = {'document_id': item['document_id'], 'title': item['title'], **_without_corpus_ids(feedback_fields),
              **({'methodology': methodology_block} if methodology_block else {})}
    update_job_status(
        project_id, job_id, 'completed', 100, 'complete', result=result, workspace=workspace,
    )
    return result


def _handle_step_error(event: dict, *, workspace: WorkspaceScope | None) -> dict:
    """error step: mark the job failed (mirrors research step_error), in its workspace's row when the run has one."""
    project_id = event['project_id']
    job_id = event['job_id']
    error = event.get('error', {})
    raw_cause = error.get('Cause', '{}') if isinstance(error, dict) else str(error)
    try:
        import json as _json
        cause = _json.loads(raw_cause)
        error_message = cause.get('errorMessage') or raw_cause
    except (ValueError, TypeError):
        error_message = raw_cause or 'Unknown error'
    logger.error(f"Document job {job_id} failed: {error_message}")
    update_job_status(project_id, job_id, 'failed', 0, 'error', error=str(error_message)[:500], workspace=workspace)
    return {'success': False, 'error': str(error_message)[:500]}


@instrumented_handler
def lambda_handler(event: dict, context) -> dict:
    """Lambda entry point.

    Two invocation shapes:
      1. Step Functions step  — event has a 'step' key ('gather'|'run_step'|'save'|'error').
         Used for PRD/PR-FAQ so each LLM step gets its own 15-min Lambda budget.
      2. Direct async invoke   — legacy single-shot path (product_report,
         build_prototype, and any caller not going through the state machine).

    A step's workspace is its run's ``run_scope`` (shared/ws_repo.py ``event_scope``; a direct invoke's is read by
    ``job_handler``). The chain (a PRD or a PR/FAQ, the only works this state machine runs: ``gather`` refuses any
    other doc_type before it reads) runs in it since 3h-S8 part 4: each step reads and writes that workspace's rows,
    and ``error`` marks its job row failed. A ``run_scope`` with no ``workspace_id`` (``{}``) is the deployment's; one
    whose ``workspace_id`` is not a workspace id, or that is not an object, raises before any step runs.
    """
    step = event.get('step')
    logger.info(f"Document generator invoked: step={step}, keys={list(event.keys())}")

    if step is None:
        # Legacy single-invocation path (prototype, product_report, or fallback).
        return handle_job(event, context)

    project_id = event['project_id']
    job_id = event['job_id']
    if step == 'error':
        return _handle_step_error(event, workspace=error_state_scope(event))
    workspace = event_scope(event)

    if step == 'gather':
        return _build_steps(project_id, job_id, event['doc_config'], workspace=workspace)

    if step == 'run_step':
        # The gather step stashed the starter's model profile; an older gather wrote none (= no profile).
        stashed = _read_scratch_json(job_id, 'model_profile', {}, 'model profile')
        with model_profile_scope(profile_from_payload(stashed)):
            _run_one_step(project_id, job_id, event['index'], workspace=workspace)
        return {'index': event['index']}

    if step == 'save':
        return _assemble_and_save(
            project_id, job_id,
            event['doc_type'], event['title'], event['feature_idea'],
            event['num_steps'], workspace=workspace,
        )

    raise ValueError(f"Unknown step: {step}")
