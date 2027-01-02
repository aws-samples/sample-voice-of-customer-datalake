"""
Document Merger Job Lambda Handler

Merges multiple documents into a single document using LLM.
"""

import os
from collections.abc import Mapping, Sequence
from typing import Any, Final

from boto3.dynamodb.conditions import Key

from shared import artifact_ai_mode, category_access, methodology
from shared.api import validate_days
from shared.aws import get_dynamodb_resource
from shared.citation_lineage import Lineage, lineage_of, stored_lineage
from shared.converse import converse
from shared.derivation import (
    DERIVATION_FIELD,
    ROLE_MERGE_INPUT,
    build_derivation,
    derivation_source,
)
from shared.document_feedback import DOCUMENT_FEEDBACK_DAYS, validated_feedback_lists
from shared.document_quotes import QuoteCounts, checked_merge, marker_language, review_evidence, with_quote_counts
from shared.document_versions import (
    MERGE_OUTPUT_TYPES,
    MERGE_VERSIONED_DOCUMENT_TYPES,
    get_versioned_document_by_allocation,
    persist_versioned_document,
)
from shared.dynamo_paging import iter_query
from shared.feature_request_context import (
    config_context,
    input_feature_request_fields,
    sources_used_feature_requests,
)
from shared.feedback import query_feedback_by_date
from shared.feedback_sampling import input_feedback_fields, input_feedback_ids
from shared.invocation_cost import instrumented_handler
from shared.jobs import JobContext, every_work, job_handler
from shared.logging import logger
from shared.persona_context import personas_prompt_context
from shared.project_keys import REFERENCE_DOCUMENT_PREFIXES, document_listing, project_pk
from shared.project_writes import create_counted_project_child
from shared.prompt_budget import clipped_text, document_shares, note_room, surface_prompt_budget
from shared.prompts import get_response_language_instruction
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

# Prototype HTML is created only by the prototype generator. Unchecked merger
# values, including ``prototype``, stay on the custom DOC# path.

# Environment
PROJECTS_TABLE = os.environ.get('PROJECTS_TABLE', '')
FEEDBACK_TABLE = os.environ.get('FEEDBACK_TABLE', '')

# Reviews a merge prompt quotes (the first of a newest-first fetch of 100).
MERGE_FEEDBACK_REVIEWS = 20
#: The characters of a review's text the merge prompt holds.
MERGE_REVIEW_CHARS: Final = 250
SYSTEM_PROMPTS = {
    'prd': "You are a senior product manager creating a revised PRD. Merge and revise the provided source documents according to the user's instructions.",
    'prfaq': "You are creating a revised Amazon-style PR-FAQ. Merge and revise the provided source documents. Include PRESS RELEASE, CUSTOMER FAQ (10 questions), and INTERNAL FAQ (10 questions).",
    'custom': "You are a skilled document editor. Merge and revise the provided source documents according to the user's instructions.",
}


def _text(item: Mapping[str, Any], key: str, default: str = '') -> str:
    """``item[key]`` when it is a string, else ``default`` (DynamoDB rows are untyped)."""
    value = item.get(key)
    return value if isinstance(value, str) else default


def _validated_output_type(merge_config: dict) -> str:
    output_type = merge_config.get('output_type', 'custom')
    if not isinstance(output_type, str) or output_type not in MERGE_OUTPUT_TYPES:
        raise ValueError(
            f'output_type must be one of: {", ".join(MERGE_OUTPUT_TYPES)} '
            f'(got {type(output_type).__name__})'
        )
    return output_type


#: Room for the merge prompt's other parts (instructions, title, personas, the feedback block's 30 reviews of 250
#: characters, board requests) beside its documents.
MERGE_OTHER_PARTS_CHARS: Final = 40_000


def _documents_context(selected_docs: Sequence[Mapping[str, Any]], budget: int) -> tuple[str, list]:
    """The source-documents prompt block and the derivation sources it used.

    Built from THIS loop, so the sources list the documents that actually reached
    the model. selected_doc_ids can name a document that no longer exists — it is
    filtered out by the caller, and only selected_document_count still counts it.

    The documents are what the merge is written from: whole within ``budget`` (8.00.00: each was cut at 8,000
    characters), shared fairly when they pass it together, a cut one followed by its note (shared/prompt_budget.py).
    """
    doc_context = "## SOURCE DOCUMENTS TO MERGE\n\n"
    used_sources = []
    labels = [f"Document {i}" for i in range(1, len(selected_docs) + 1)]
    room = sum(len(f"### {label}: {_text(doc, 'title', 'Untitled')} ({_text(doc, 'document_type', 'unknown')})\n\n"
                   "\n\n---\n\n") + note_room(label) for label, doc in zip(labels, selected_docs, strict=True))
    shares = document_shares([len(_text(doc, 'content')) for doc in selected_docs], budget - room)
    for i, (doc, share) in enumerate(zip(selected_docs, shares, strict=True), 1):
        doc_type = _text(doc, 'document_type', 'unknown').upper()
        text = clipped_text(f'Document {i}', _text(doc, 'content'), share)
        doc_context += f"### Document {i}: {_text(doc, 'title', 'Untitled')} ({doc_type})\n\n{text}\n\n---\n\n"
        document_id = doc.get('document_id')
        source = derivation_source(document_id if isinstance(document_id, str) else None, ROLE_MERGE_INPUT)
        if source:
            used_sources.append(source)
    return doc_context, used_sources


def _personas_context(
    all_items: Sequence[Mapping[str, Any]], selected_persona_ids: list,
) -> tuple[str | None, list[str]]:
    """The personas prompt block (None when empty) and the persona ids it used."""
    selected_personas = [
        i for i in all_items
        if _text(i, 'sk').startswith('PERSONA#') and i.get('persona_id') in selected_persona_ids
    ]
    if not selected_personas:
        return None, []
    # Was reading phantom `goals`/`frustrations`, so every merged document
    # carried persona headings with empty values. Field paths live in
    # shared/persona_context.py.
    persona_text = personas_prompt_context(
        selected_personas, header="## USER PERSONAS FOR CONTEXT"
    )
    used_persona_ids = [pid for p in selected_personas if (pid := _text(p, 'persona_id'))]
    return persona_text or None, used_persona_ids


def _feedback_context(feedback_table: Any, merge_config: dict, *,
                      workspace: WorkspaceScope | None) -> tuple[str | None, list[dict]]:
    """The customer-feedback prompt block (None when no feedback) and the reviews in it, in prompt order, from
    ``workspace``'s feedback window (the deployment's for None). Its lists are checked as the merge route checks them
    (7.620.00), so a config stored before that is too; its window is read through ``validate_days`` with the
    documents' default, as a document's generation reads it (7.621.00: the route refuses what this clamps)."""
    lists = validated_feedback_lists(merge_config)
    feedback_items = query_feedback_by_date(
        feedback_table,
        days=validate_days(merge_config.get('days'), default=DOCUMENT_FEEDBACK_DAYS),
        sources=lists.get('feedback_sources') or None,
        categories=lists.get('feedback_categories') or None,
        limit=100,
        # The starter's scope, captured at job start (projects_handler).
        category_scope=category_access.scope_from_config(
            merge_config.get(category_access.SCOPE_CONFIG_KEY)),
        workspace=workspace,
    )
    if not feedback_items:
        return None, []
    reviews = feedback_items[:MERGE_FEEDBACK_REVIEWS]
    feedback_text = "## ADDITIONAL CUSTOMER FEEDBACK\n\n"
    for i, item in enumerate(reviews, 1):
        feedback_text += f"**Review {i}** ({item.get('source_platform', 'unknown')}, {item.get('sentiment_label', 'unknown')}): {_review_text(item)}\n\n"
    return feedback_text, reviews


def _review_text(item: Mapping[str, Any]) -> str:
    """A review's words as the merge prompt holds them (the quotation check's evidence is the same text)."""
    return _text(item, 'original_text')[:MERGE_REVIEW_CHARS]


def _sources_lineage(selected_docs: Sequence[Mapping[str, Any]]) -> list[str]:
    """The reviews the merged documents list as their own lineage (``input_feedback_ids``), each once: the ones a
    citation the merge carries from them may name (8.00.00, Q4)."""
    return list(dict.fromkeys(one for doc in selected_docs
                              for one in stored_lineage(doc)))


def _quotes_checked(content: str, selected_docs: Sequence[Mapping[str, Any]], reviews: Sequence[Mapping[str, Any]],
                    merge_config: Mapping[str, Any], carried_ids: Sequence[str]) -> tuple[str, QuoteCounts]:
    """A merged PR/FAQ's or PRD's text with its quotations checked (8.00.00, Q3; shared/document_quotes.py
    ``checked_merge``): the evidence the reviews the prompt held, the citable ids the document's lineage (the reviews
    its prompt held, then ``carried_ids``, those the merged documents list: ``_sources_lineage``), the marks in the requested language,
    else in the merged documents' marks' language."""
    sources = [_text(doc, 'content') for doc in selected_docs]
    evidence = review_evidence((_text(item, 'feedback_id'), _review_text(item)) for item in reviews)
    language = _requested_language(merge_config) or marker_language('\n\n'.join(sources))
    allowed = [*input_feedback_ids(reviews), *carried_ids]
    return checked_merge(sources, content, evidence, allowed, language)


def _merged_lineage(content: str, reviews: Sequence[Mapping[str, Any]], carried_ids: Sequence[str]) -> Lineage:
    """The merged text kept to its lineage (8.00.00, Q4; shared/citation_lineage.py): the reviews its prompt held,
    then each review a merged document lists (``carried_ids``) that the text still cites (the sentence it carried rests on it, so an
    erasure of that review must reach the merge too); a citation of any other review, which no merged document and
    no prompt held, is removed."""
    return lineage_of(content, input_feedback_ids(reviews), known=carried_ids)


def _requested_language(merge_config: Mapping[str, Any]) -> str | None:
    """The ``response_language`` the merge was asked in (the SPA sends the reader's), None when none."""
    requested = merge_config.get('response_language')
    return requested if isinstance(requested, str) and requested else None


def _system_prompt(output_type: str, merge_config: Mapping[str, Any]) -> str:
    """The merge's system prompt, asking for the document in its ``response_language`` the way the generator's prompts
    do (8.00.00, Q4; shared/prompts.py ``get_response_language_instruction``: nothing added for English or none)."""
    instruction = get_response_language_instruction(_requested_language(merge_config))
    return f'{SYSTEM_PROMPTS[output_type]} {instruction}' if instruction else SYSTEM_PROMPTS[output_type]


def _methodology(document_type: str, all_items: Sequence[Mapping[str, Any]], selected_docs: Sequence[Mapping[str, Any]],
                 used_persona_ids: Sequence[str], reviews: Sequence[Mapping[str, Any]],
                 counts: QuoteCounts) -> dict[str, Any]:
    """A merged PR/FAQ's or PRD's methodology block (8.00.00, Q3; shared/methodology.py ``assess``): the upstream
    steps it read (the feedback when reviews reached its prompt, the personas it read, a PR/FAQ it merged), the
    reviews it read as its evidence, and its quotations' counts."""
    used = {'feedback': bool(reviews), 'personas': bool(used_persona_ids),
            'prfaq': any(_text(doc, 'sk').startswith('PRFAQ#') for doc in selected_docs)}
    block = methodology.assess(document_type, all_items, used=used, evidence=len(reviews),
                               read_persona_ids=set(used_persona_ids) or None)
    return with_quote_counts(block, counts)


def _save_merged_document(
    projects_table: Any, project_id: str, document_type: str, title: str, job_id: str,
    item_fields: dict, *, workspace: WorkspaceScope | None,
) -> Mapping[str, Any]:
    """Save the merged document in ``workspace``'s project (a PRD / PR-FAQ versioned, anything else a counted
    ``DOC#``); the deployment's for None."""
    if document_type in MERGE_VERSIONED_DOCUMENT_TYPES:
        return persist_versioned_document(
            projects_table,
            project_id,
            document_type,
            title,
            job_id,
            item_fields, workspace=workspace,
        )
    def build(doc_id: str) -> dict:
        return {
            **item_fields,
            'pk': project_pk(project_id, workspace=workspace),
            'sk': f'DOC#{doc_id}',
            'document_id': doc_id,
            'document_type': document_type,
            'title': title,
        }

    return create_counted_project_child(projects_table, project_id, 'doc', build, workspace=workspace)


# All of the merge's work is per workspace (3h-S8, part 5): its documents, personas, feedback and save are the job's.
@job_handler(error_message='Document merge failed', per_workspace=every_work)
def handle_job(ctx: JobContext, project_id: str, job_id: str, merge_config: dict) -> dict:
    """Handle async document merge job.

    Args:
        ctx: Job context for progress updates (``ctx.workspace``: the job's scope, None the deployment's; every read
            and write below is that scope's)
        project_id: Project ID
        job_id: Job ID
        merge_config: Merge configuration (output_type, title, instructions, selected_document_ids, etc.)

    Returns:
        Result dict with document_id and title
    """
    workspace = ctx.workspace
    dynamodb = get_dynamodb_resource()
    projects_table = dynamodb.Table(PROJECTS_TABLE)
    feedback_table = dynamodb.Table(FEEDBACK_TABLE)

    output_type = _validated_output_type(merge_config)
    title = merge_config.get('title', 'Merged Document')
    document_type = (
        output_type if output_type in MERGE_VERSIONED_DOCUMENT_TYPES else 'custom'
    )
    if document_type in MERGE_VERSIONED_DOCUMENT_TYPES:
        existing = get_versioned_document_by_allocation(
            projects_table, project_id, document_type, job_id, workspace=workspace,
        )
        if existing is not None:
            return {
                'document_id': existing['document_id'],
                'title': existing['title'],
            }

    ctx.update_progress(10, 'gathering_documents')

    instructions = merge_config.get('instructions', '')
    selected_doc_ids = merge_config.get('selected_document_ids', [])
    selected_persona_ids = merge_config.get('selected_persona_ids', [])

    # Every page of the project's partition (8.00.00 review: one Query stops at 1 MB, and a project of a few dozen
    # document versions passes it, so selected sources past the first page were dropped silently).
    all_items = list(iter_query(projects_table, {
        'KeyConditionExpression': Key('pk').eq(project_pk(project_id, workspace=workspace))}))

    selected_docs = [
        i for i in all_items
        if _text(i, 'sk').startswith(REFERENCE_DOCUMENT_PREFIXES) and i.get('document_id') in selected_doc_ids
    ]
    if len(selected_docs) < 2:
        raise ValueError("At least 2 documents are required for merging")

    ctx.update_progress(20, 'preparing_context')
    max_tokens = 16000 if output_type == 'prfaq' else 12000
    doc_context, used_sources = _documents_context(
        selected_docs, surface_prompt_budget('documents', output_tokens=max_tokens) - MERGE_OTHER_PARTS_CHARS)
    context_parts = [doc_context]
    used_persona_ids: list[str] = []

    if selected_persona_ids:
        ctx.update_progress(30, 'fetching_personas')
        persona_text, used_persona_ids = _personas_context(all_items, selected_persona_ids)
        if persona_text:
            context_parts.append(persona_text)

    # One pair, so "no feedback asked for" is the same (None, []) the helper
    # answers when the window holds no feedback.
    feedback_text, used_reviews = None, []
    if merge_config.get('use_feedback', False):
        ctx.update_progress(40, 'fetching_feedback')
        feedback_text, used_reviews = _feedback_context(feedback_table, merge_config, workspace=workspace)
    if feedback_text:
        context_parts.append(feedback_text)
    # Board requests (8.00.00): as the merge names them, else read when a document or persona it merges was made from
    # them; their own fenced section, cited [FR:<id>], of the job's own scope (shared/feature_request_context.py).
    used_personas = [i for i in all_items
                     if _text(i, 'sk').startswith('PERSONA#') and i.get('persona_id') in used_persona_ids]
    merged_from = [*selected_docs, *used_personas]
    feature_requests = config_context(merge_config, workspace=workspace,
                                      inherited=sources_used_feature_requests(merged_from))
    if feature_requests.section:
        context_parts.append(feature_requests.section.strip('\n'))

    ctx.update_progress(50, 'generating_merged_document')
    context = '\n\n'.join(context_parts)
    system_prompt = _system_prompt(output_type, merge_config)
    user_prompt = f"## MERGE INSTRUCTIONS\n{instructions}\n\n## OUTPUT DOCUMENT TITLE\n{title}\n\n{context}\n\nCreate a new {output_type.upper() if output_type != 'custom' else 'document'} incorporating all relevant feedback."

    ctx.update_progress(60, 'calling_ai')
    # max_tokens (above): higher limits support CJK languages (Korean, Japanese, Chinese),
    # which use 2-3x more tokens than English for equivalent content.
    content = converse(prompt=user_prompt, system_prompt=system_prompt, max_tokens=max_tokens, surface='documents',
                       step_name='document_merge')

    ctx.update_progress(90, 'saving_document')
    methodology_field: dict[str, Any] = {}
    carried_ids = _sources_lineage(selected_docs)
    if document_type in MERGE_VERSIONED_DOCUMENT_TYPES:
        content, counts = _quotes_checked(content, selected_docs, used_reviews, merge_config, carried_ids)
        methodology_field = {'methodology': _methodology(document_type, all_items, selected_docs, used_persona_ids,
                                               used_reviews, counts)}
    # Every merge's citations stay in its lineage, a custom merge's too (8.00.00, Q4).
    lineage = _merged_lineage(content, used_reviews, carried_ids)
    content = lineage.content
    now = now_iso()
    item_fields = {
        **document_listing(project_id, now, workspace=workspace),
        'content': content,
        'job_id': job_id,
        # Unchanged: the requested ids, in the merger's own long-standing shape.
        'source_documents': selected_doc_ids,
        'merge_instructions': instructions,
        # The same relation in the one shape every document type uses — and
        # unlike source_documents above, the documents that were actually merged.
        DERIVATION_FIELD: build_derivation(
            sources=used_sources,
            selected_document_count=len(selected_doc_ids),
            feedback_count=len(used_reviews),
            persona_ids=used_persona_ids,
        ) | input_feature_request_fields(feature_requests.ids),
        'created_at': now,
        # The reviews the merge prompt held (#236), then those of the merged documents its text still cites (8.00.00,
        # Q4: so an erasure of one reaches the merge); ids only, no review text. ``derivation.feedback_count`` and the
        # methodology's ``evidence`` stay the prompt's reviews.
        **input_feedback_fields(lineage.ids),
        # The way of working its requester asked in (8.00.00, the leadership view's With AI split).
        **artifact_ai_mode.artifact_fields(merge_config),
        # A PR/FAQ's or PRD's methodology, its quotations counted (8.00.00, Q3).
        **methodology_field,
    }
    item = _save_merged_document(projects_table, project_id, document_type, title, job_id, item_fields,
                                 workspace=workspace)
    return {'document_id': item['document_id'], 'title': item['title']}


@instrumented_handler
def lambda_handler(event: dict, context) -> dict:
    """Lambda entry point."""
    logger.info(f"Document merger invoked with event keys: {list(event.keys())}")
    return handle_job(event, context)
