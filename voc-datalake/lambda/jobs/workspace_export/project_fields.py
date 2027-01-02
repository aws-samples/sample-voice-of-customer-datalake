"""Every attribute of a project's own rows (its ``META``, product context, documents, product documents' records and
personas), classified for the workspace export (7.39.00, projects.py ``projects_documents`` and ``personas``): each
top-level attribute is ``EXPORTED`` or ``EXCLUDED``, and the export writes the ``EXPORTED`` ones only; nested maps
are exported after a secret-name check (``scrubbed``: any key at any depth whose name looks like a secret's, a token,
secret, hash, digest, signature, password, credential and the like, is left out and counted in the manifest's
``projects.secret_named_fields_refused``), and a ``META``'s ``members`` entries are narrowed to ``MEMBER_FIELDS``.
The same check runs over every project entity's rows (projects.py), the jobs' results, errors and configs among them.
It reads key names only, never values: a secret stored under an ordinary name (a token pasted into a document's text,
a credential in a persona's quote) is exported as it was stored; the manifest's ``project_fields`` note says so.

The lists hold every attribute the project-row writers store, as scripts/audit/py_stored_attrs.py reads them
(``test/test_project_fields.py`` fails on one in neither list, and on one in both; a dict key that audit's allowlist
says is not a DynamoDB attribute is not one), and every top-level field of
``schemas/persona.schema.json``. So a new attribute, a credential among them, is classified before it ships: never
exported by default, and never dropped without a decision. The static view sees dict literals and update
expressions, not an attribute set through a variable (``item['x'] = value``) or spread from a model's answer: such an
attribute is caught at run time instead, left out and named in the manifest (``projects.unclassified_fields``), never
exported. Where a writer builds a row in a helper the static view does not read as a write (a row handed on by name, a
field set through a spread, a constant or item assignment), a test of that writer runs it and holds the fields of the
rows it builds to these lists (7.619.00, after a test export counted seven fields as ``unclassified:*``; the tests
found four more: ``duplicated_from``, ``feature_requests_skipped``, ``input_feature_request_ids``,
``created_by_agent``):
test/test_project_fields.py ``RUN_TIME_TESTED_WRITERS`` names each such writer with its tests.

``EXCLUDED``, each with its reason:

* ``token_hash``, ``secret_hash``: credential-shaped (the project bundle's rule, scripts/project_bundle/exporter.py);
* ``prototype_url``: a signed URL the projects API mints on every read and never trusts when stored (the prototypes
  are among the objects);
* ``prototype_etag``, ``prototype_version_id`` (7.619.00): the S3 identity of a prototype version's object in this
  deployment's bucket (shared/prototype_versions.py ``put_prototype_html``), which nothing reads; the export carries
  the object itself, and a copy (api/projects.py ``_DUPLICATE_DROPPED_FIELDS``) and a new version
  (``_PROTOTYPE_ROW_FIELDS``) never inherit the source's (each gets its own object's);
* ``kiro_export_prompt``: a stored prompt no release reads since 3.00.00 (the projects API drops it on read);
* ``gsi1pk``, ``gsi1sk``: index keys, derived from the row's own fields;
* ``migration_owner``, ``migration_expires_at``: a legacy series migration's lease, meaningless outside its run;
  ``last``, ``base``, ``owner``, ``expires``: the version counter's update-expression placeholders (``#last``,
  ``#base``, ``#owner``, ``#expires`` in shared/document_versions.py), which the static view reads as names; no row
  stores them (the counter's ``last_version`` and ``base_title`` are exported, its lease is not);
* ``deleting``, ``deletion_started_at``: a project delete's fence (a live project never holds it);
* a voice session's own row, its project's pointer to it, its scratch evidence and its counters (7.69.00,
  shared/voice_sessions.py): ``session_id``, ``starter_sub``, ``connect_by``, ``consent_at``, ``language``,
  ``model_id``, ``voice_gender``, ``session_seconds``, ``monthly_seconds``, ``session_cost_cap_microusd``,
  ``monthly_cost_cap_microusd`` (the cost caps, 7.71.00 review round 1), ``minutes_left``, ``usage_key``,
  ``evidence_key``, ``evidence_prefix`` (the session's scratch place, the owner's "Fix it first" of 12-13),
  ``evidence_url`` (8.00.00, G27: the relay's presigned GET of the session's evidence, a credential that dies with the
  activate window),
  ``persona``, ``seconds``, ``streams``, ``transcript_parts``, ``end_reason``, ``ended_at``,
  ``finalize_job_id``, ``finalized_at``, ``transcript_document_id``, ``source_doc_id`` (7.104.00: a product
  interview's saved source, exported as that source), ``over_source_cap`` (7.104.00: that source was saved past the
  project's cap of sources), ``workspace_id`` (7.295.00: the workspace a session's row names), ``live``,
  ``sessions``: a session's state and meter, not the
  project's content (its transcript is a ``persona_interview`` document or a product source, exported as one). The scratch
  evidence object's own ``evidence`` (an S3 field, never a project row's attribute) shares its name with the
  ``evidence`` count of a hand-written validation plan's methodology block (7.68.00), so it is ``EXPORTED`` there;
* the product extract's lock (7.104.00, shared/product_proposals.py ``PRODUCT_EXTRACT``): ``lock_id``,
  ``started_at``, ``started_epoch``, ``started_by``, ``released_at``, a running extract's state (the export does not
  read its row either); and the words of the extract's JSON schema (shared/product_extract.py ``proposal_schema``:
  ``type``, ``properties``, ``required``, ``items``), which the static view reads as names and no row stores;
* a product source's read in flight (7.104.00, shared/product_source_routes.py): ``extract_token`` (the claim a read
  holds) and ``claimed_at`` (its time), meaningless outside that read;
* ``rev`` (8.00.00): the product sources' version placeholder (``#rev`` in shared/product_sources.py, for
  ``product_sources_rev``, excluded below), which the static view reads as a name; no row stores it;
* ``s3_key``, ``tokens`` (8.00.00): what the product document extractor (lambda/product_doc_extractor/handler.py)
  stores beside a project's rows that is no project row's: its log context's object key, which the static view reads
  as stored, and the workspace's daily token count on its voc-aggregates row (shared/workspace_token_cap.py);
* a deleted project's tombstone record of the objects S3 refused (8.00.00, G100, shared/project_object_retry.py):
  ``objects_left`` (counts by kind: ``prototypes``, ``product_docs``, ``avatars``, which the static view reads as
  names), ``objects_left_at``, ``objects_retried_at``, ``objects_cleared_at``, and its placeholders ``left`` and
  ``at``; the export reads no deleted project's rows;
* ``check`` (8.00.00, G121): the placeholder (``#check``) of a voice session row's owed name-and-address check
  (shared/voice_transcripts.py), which the static view reads as a name; no project row stores it;
* ``edit_id`` (8.00.00): a document save's idempotency key in the request body the save is handed (api/projects.py
  ``update_document``), which the static view reads as stored; the row keeps it only inside ``allocation_id``;
* the verification fixtures' plumbing (``verification_*``, ``fixture_id``, ``baseline_row``, ``capability``,
  ``operation``, ``row_ids``, ``schema``, ``scorable_prd``, ``slot``, ``tested_sha``: lambda/api/
  verification_fixture_provider.py, the deployment's own test fixtures, never in a workspace).
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from itertools import pairwise
from typing import Any, Final

__all__ = ['EXCLUDED', 'EXPORTED', 'REFUSED', 'classified', 'nested_scrubbed']

EXCLUDED: Final = frozenset({
    'token_hash', 'secret_hash', 'prototype_url', 'kiro_export_prompt', 'gsi1pk', 'gsi1sk', 'migration_owner',
    'migration_expires_at', 'deleting', 'deletion_started_at', 'verification_fixture_id', 'verification_job_id',
    'verification_slot', 'verification_tested_sha', 'fixture_id', 'baseline_row', 'capability', 'operation', 'row_ids',
    'schema', 'scorable_prd', 'slot', 'tested_sha', 'last', 'base', 'owner', 'expires',
    # A voice session's row, pointer, scratch evidence and counters (7.69.00, shared/voice_sessions.py).
    'session_id', 'starter_sub', 'connect_by', 'consent_at', 'language', 'model_id', 'voice_gender', 'session_seconds',
    'monthly_seconds', 'minutes_left', 'usage_key', 'evidence_key', 'evidence_prefix', 'evidence_url', 'persona',
    'seconds', 'streams',
    'transcript_parts',
    'end_reason', 'ended_at', 'finalize_job_id', 'finalized_at', 'transcript_document_id', 'live', 'sessions',
    'session_cost_cap_microusd', 'monthly_cost_cap_microusd', 'source_doc_id', 'over_source_cap',
    # A prototype version's object identity in this deployment's bucket (7.619.00, shared/prototype_versions.py).
    'prototype_etag', 'prototype_version_id',
    # The workspace a session's own row names (7.295.00): the export's own workspace, never the project's content.
    'workspace_id',
    # The product extract's lock and its JSON schema's words (7.104.00, shared/product_proposals.py, product_extract.py).
    'lock_id', 'started_at', 'started_epoch', 'started_by', 'released_at', 'type', 'properties', 'required', 'items',
    # A product source's read in flight (7.104.00, shared/product_source_routes.py).
    'extract_token', 'claimed_at',
    # The version of a project's set of product sources on its META (8.00.00, shared/product_sources.py).
    'product_sources_rev',
    # Its update-expression placeholder, and the extractor's log context key and token count (8.00.00, no project row).
    'rev', 's3_key', 'tokens',
    # (8.00.00, G100) A deleted project's tombstone: what S3 refused of its objects, by kind (counts only), and when it
    # was recorded, retried or cleared (shared/project_object_retry.py); the export reads no deleted project's rows.
    # ``left`` and ``at`` are that module's update-expression placeholders, the kinds the delete's count map's keys.
    'objects_left', 'objects_left_at', 'objects_retried_at', 'objects_cleared_at', 'left', 'at',
    'prototypes', 'product_docs', 'avatars',
    # (8.00.00, G121) A voice session row's owed name-and-address check: its placeholder (``#check``, the
    # shared/pii_check.py ``PII_CHECK_FIELD`` of the session's own row, no project row).
    'check',
    # (8.00.00, REVIEW-3) A document save's idempotency key in the body the save is handed (api/projects.py
    # ``update_document``; shared/document_history.py ``validated_edit_id``): part of the stored ``allocation_id``,
    # never an attribute of its own.
    'edit_id',
})

EXPORTED: Final = frozenset({
    # The row's key, and what every row carries.
    'pk', 'sk', 'project_id', 'created_at', 'updated_at', 'status', 'kind', 'name', 'title', 'description',
    # A project's META: who owns it and who works on it (emails included: the workspace's own collaboration data).
    'owner_email', 'owner_sub', 'owner_username', 'members', 'role', 'user', 'username', 'email',
    # 7.619.00: the agent that created a project (api/projects.py ``_agent_created_sharing``,
    # shared/project_access.py ``CREATED_BY_AGENT_ATTRIBUTE``): its provenance, as created_by_sub is a document's.
    'created_by_agent',
    'visibility', 'purpose', 'project', 'project_name', 'document_count', 'persona_count', 'personas', 'documents',
    'filters', 'categories', 'sentiments', 'sources', 'tags', 'days', 'date_basis', 'brand', 'methodology', 'code',
    'step', 'message', 'reason', 'prfaq', 'feedback', 'feedback_id', 'note_id', 'added_at', 'added_by', 'author',
    'deleted', 'deleted_at', 'count', 'deleted_sources', 'erased_evidence',
    # A document: its content, its version and series, and how it was made.
    'document_id', 'document_type', 'document_ids', 'document_pk', 'document_sk', 'doc_type', 'content', 'text',
    'summary', 'section', 'version', 'base_title', 'normalized_base_title', 'last_version',
    'allocation_id', 'version_allocation_id', 'revision', 'saved_at', 'replaced_at', 'source_document_sk',
    'edit_kind', 'edited_by', 'edited_from_id', 'restored_from_id', 'restored_from_version', 'revise_id',
    'revise_job_id', 'revised_from_draft_id', 'revised_from_id', 'revision_feedback', 'origin', 'created_by_sub',
    'derivation', 'decision', 'seeded_prfaq_at', 'seeded_prfaq_job_id', 'source_documents', 'source_prd_id',
    'source_prfaq_id', 'base_document_id', 'base_prototype_id', 'base_version', 'prototype_id', 'prototype_format',
    'format', 'llm_metadata', 'model', 'prompt_version', 'feedback_items_used', 'context_truncated',
    'merge_instructions', 'instruction', 'custom_instructions', 'response_language', 'mode', 'job_id', 'max_attempts',
    'max_tokens', 'thinking_budget', 'system_prompt', 'step_name', 'metadata', 'research_notes', 'outcome',
    'outcomes', 'question', 'is_default',
    # 7.619.00: a generated document's brief and a PRD's problem analysis and solution design (the document
    # generator's ``_document_item_fields``), a workspace prototype version's pin form, which the export carries
    # under that id (shared/prototype_pins.py ``PIN_FORM_FIELD``, projects.py's prototype pins), and a copied
    # document's source, its project and document ids (api/projects.py ``duplicate_document``, as a persona's
    # ``copied_from``).
    'feature_idea', 'analysis', 'pin_form_id', 'duplicated_from',
    # 8.00.00: the way of working an AI-made artifact was asked in (shared/artifact_ai_mode.py), how it was made.
    'ai_mode',
    # 7.619.00: a research report the synchronous fallback wrote (7.619.00 until 8.00.00, which removed it) says the
    # feature requests it was asked for were not read: its own provenance, still on the reports it saved.
    'feature_requests_skipped',
    'frozen_at', 'input_type', 'media_type', 'body_json', 'ack', 'actor', 'ballot_writes', 'row_id', 'thread_ids',
    'use_design_system', 'use_product_context', 'use_research', 'use_web_search', 'web_query_cap', 'generate_avatars',
    'keep_existing_personas', 'selected_document_ids', 'selected_persona_ids', 'selected_product_doc_ids',
    'selected_research_ids', 'persona_ids', 'included', 'ignored', 'withheld', 'image', 'bytes', 'source',
    # A product document's record and the product context.
    'doc_id', 'filename', 'content_type', 'size_bytes', 's3_raw_key', 's3_extracted_key', 'extracted_chars', 'error',
    'context',
    # A persona (schemas/persona.schema.json and its writers).
    'persona_id', 'tagline', 'avatar_url', 'avatar_prompt', 'confidence', 'feedback_count', 'identity',
    'goals_motivations', 'pain_points', 'behaviors', 'context_environment', 'quotes', 'scenario', 'source_breakdown',
    'source_feedback_ids', 'input_feedback_ids', 'imported_from', 'copied_from', 'protected',
    # 7.627.00: the gender the generator stated with a persona's name (api/projects.py ``_build_persona_items``,
    # shared/catalogue_personas.py), which its avatar and its default voice follow: the persona's own content.
    'gender',
    # 7.619.00: the reviews a generated persona cites, as the model wrote them and resolved to their ids
    # (shared/persona_evidence.py).
    'supporting_evidence', 'evidence_feedback_ids',
    # 7.619.00: the board requests a generated persona's prompt held, as ids (api/projects.py ``generate_personas``,
    # shared/feature_request_context.py ``input_feature_request_fields``), as input_feedback_ids holds its reviews.
    'input_feature_request_ids',
    # A persona's evidence refreshes (7.64.00, shared/persona_grounding.py): who refreshed, when, why, the review ids.
    'evidence_updates', 'evidence_refreshed_at', 'feedback_ids', 'sub',
    # A saved focus group (7.64.00, shared/focus_group_documents.py): synthetic, never evidence.
    'synthetic',
    # The Validate step (7.68.00): the META's block (shared/project_validation.py: who last wrote it, when and why) and
    # its documents' plan, synthetic run and report (shared/validation_documents.py).
    'validation', 'updated_by', 'plan', 'run', 'report', 'criteria', 'tasks', 'guide', 'verdicts', 'ces', 'evidence',
    'responses', 'missing_count', 'prd_document_id', 'prototype_document_id', 'plan_document_id', 'run_document_id',
    'report_document_id', 'synthetic_run_id', 'form_id', 'form_language', 'form_open', 'form_revision',
    'card_in_prototype', 'results',
    # (8.00.00 review) the criteria job's config: whether it may replace saved criteria (project_validation_routes.py).
    'replace',
    # A persona's voice and the voice session a persona_interview came from (7.69.00, shared/voice_transcripts.py).
    'voice_id', 'voice_session',
    # A product proposal (7.104.00, shared/product_proposals.py): what an extract proposed for each field, from which
    # sources and quotes, with which model and effort, and which fields were accepted; and who wrote each field of the
    # product context (field_meta).
    'proposal_id', 'fields', 'questions', 'skipped_sources', 'created_by', 'citations', 'note', 'value', 'source_ids',
    'effort', 'requested_id', 'structured', 'usage', 'input_tokens', 'output_tokens', 'field_meta',
    # A product source (7.104.00, shared/product_sources.py and product_source_worker.py): its kind, who added it, a
    # link's address, final address and read time, how its text was read (method, pages, cut, the injection note),
    # a file's declared digest, and an interview's mode.
    'source_kind', 'url', 'final_url', 'fetched_at', 'method', 'truncated', 'injection_flag', 'extracted_at',
    'failed_at', 'sha256', 'pages', 'interview_mode',
})

#: A project ``META``'s ``members`` entry (api/projects.py: who was added, with which role, by whom and when); an
#: entry's other keys are left out (a nested allowlist, the one map whose shape is fixed and cheap to name).
MEMBER_FIELDS: Final = ('role', 'username', 'name', 'email', 'added_by', 'added_at')
#: The words of a name that looks like a secret's (a name's words: split at ``_``, ``-``, ``.``, spaces and camelCase,
#: lower-cased). ``token`` alone: ``tokens`` (a model's usage counts, ``input_tokens``) is not a secret.
SECRET_WORDS: Final = frozenset({
    'token', 'secret', 'secrets', 'hash', 'hashes', 'digest', 'signature', 'sig', 'password', 'passwd', 'passphrase',
    'credential', 'credentials', 'apikey', 'privatekey', 'cookie', 'bearer', 'authorization', 'otp',
})
#: Two words that together name a secret (``api_key``, ``private_key``, ``access_key``, ``session_id``).
SECRET_PAIRS: Final = frozenset({('api', 'key'), ('private', 'key'), ('access', 'key'), ('secret', 'key'),
                                 ('session', 'id'), ('refresh', 'token'), ('client', 'secret')})
_WORDS: Final = re.compile(r'[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])')
#: What the nested check counts, for the manifest (``projects.secret_named_fields_refused``).
REFUSED: Final = 'secret_named_fields_refused'
#: The deepest map the nested check walks (a stored row's maps are a few levels deep at most); one deeper is left
#: out whole and counted.
MAX_DEPTH: Final = 32


def is_secret_name(name: object) -> bool:
    """Whether a key's name looks like a secret's (``SECRET_WORDS``, ``SECRET_PAIRS``)."""
    words = [word.lower() for word in _WORDS.findall(str(name))]
    return bool(SECRET_WORDS.intersection(words)) or any(pair in SECRET_PAIRS for pair in pairwise(words))


def scrubbed(value: Any, depth: int = 0) -> tuple[Any, int]:
    """``value`` with every nested key whose name looks like a secret's left out, at any depth (maps in maps and in
    lists), and how many were. A map nested deeper than ``MAX_DEPTH`` is left out whole and counted once."""
    if depth > MAX_DEPTH:
        return None, 1
    if isinstance(value, Mapping):
        kept: dict[str, Any] = {}
        refused = 0
        for name, inner in value.items():
            if is_secret_name(name):
                refused += 1
                continue
            kept[name], below = scrubbed(inner, depth + 1)
            refused += below
        return kept, refused
    if isinstance(value, list | tuple):
        shown = [scrubbed(inner, depth + 1) for inner in value]
        return [inner for inner, _ in shown], sum(count for _, count in shown)
    return value, 0


def classified(item: Mapping[str, Any]) -> tuple[dict[str, Any], int]:
    """A project row or persona through its classification: its ``EXPORTED`` top-level attributes; ``members``
    entries narrowed to ``MEMBER_FIELDS``; then every nested map after the secret-name check (``scrubbed``). Returns
    the row and how many nested keys the check refused."""
    row = {name: item[name] for name in sorted(EXPORTED.intersection(item))}
    if isinstance(row.get('members'), Mapping):
        row['members'] = {sub: _member(entry) for sub, entry in row['members'].items()}
    elif isinstance(row.get('members'), list):
        row['members'] = [_member(entry) for entry in row['members']]
    return nested_scrubbed(row)


def _member(entry: object) -> object:
    return {name: entry[name] for name in MEMBER_FIELDS if name in entry} if isinstance(entry, Mapping) else entry


def nested_scrubbed(row: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """``row`` with its top-level names kept (each classified, or its entity's allowlist's) and every nested map
    after the secret-name check (``scrubbed``); and how many nested keys the check refused."""
    refused = 0
    for name, value in row.items():
        row[name], count = scrubbed(value, 1)
        refused += count
    return row, refused
