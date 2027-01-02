"""A PR/FAQ or PRD written by a person, started from a blank template (docs/ways-of-working.md).

``POST /projects/{id}/documents`` with ``document_type: 'prfaq' | 'prd'`` files the
document as version 1 (or the next version) of its series, exactly like a
generated one, so editing, versions, compare, review and export all work the same.
It is marked ``origin: 'human'`` with the creator's ``created_by_sub``; nothing
here calls a model. Allowed in every way of working: the person writes.

``content`` is optional: without it (an API or MCP caller) the document starts from the English ``TEMPLATES``. The
SPA sends the outline in the reader's language (frontend/src/pages/ProjectDetail/blankTemplates.ts, since 8.00.00),
whose English build is pinned equal to ``TEMPLATES`` (both sides: blankTemplates.test.ts and
shared/test/test_human_documents.py). ``create_id`` is the
caller's idempotency key for one click, so a retried request is one document.

``cited_feedback_ids`` (8.00.00, optional, at most ``MAX_CITED_FEEDBACK_IDS``) are the reviews the writer cites: the
ones the caller may see in the request's scope (``visible``, as a saved focus group's) are stored as the document's
``input_feedback_ids``, its lineage, which an erasure reaches as a generated document's, and counted as its
methodology ``evidence``; an id the caller may not see, or that is not there, is dropped, never stored. A
``[fb:<id>]`` citation in the text joins that list the same way, and one of a review the caller may not see is
removed from the text (8.00.00, Q4; shared/document_save_checks.py), so an erasure reaches every review it cites. An
autonomous caller's text (``evidence``, the route's) has its quotations checked against those reviews too.
"""
from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence
from typing import Any, Final

from shared import methodology
from shared.ai_writing import GATED_DOC_TYPES
from shared.document_quotes import with_quote_counts
from shared.document_save_checks import Saver, checked_save, recheck_cited
from shared.document_versions import persist_versioned_document
from shared.exceptions import ValidationError
from shared.feedback_sampling import INPUT_FEEDBACK_IDS_FIELD, input_feedback_fields
from shared.project_keys import document_listing
from shared.request_body import validated_text
from shared.row_ids import OPAQUE_ID_RE
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

HUMAN_DOC_TYPES: Final = GATED_DOC_TYPES
ORIGIN_HUMAN: Final = 'human'
MAX_TITLE_CHARS: Final = 200
MAX_CONTENT_CHARS: Final = 200_000
CITED_FIELD: Final = 'cited_feedback_ids'
MAX_CITED_FEEDBACK_IDS: Final = 200
MAX_FEEDBACK_ID_CHARS: Final = 128

TEMPLATES: Final = {
    'prfaq': (
        '# Press release\n\n'
        '## Headline\n\n_One sentence a customer would understand._\n\n'
        '## Subheading\n\n_Who the customer is and the benefit they get._\n\n'
        '## Summary\n\n_The product and the benefit, in a paragraph._\n\n'
        '## Problem\n\n_The problem, in the customer\'s words, with evidence._\n\n'
        '## Solution\n\n_How the product solves it._\n\n'
        '## Quote from us\n\n_Why we built it._\n\n'
        '## How to get started\n\n_What the customer does first._\n\n'
        '## Customer quote\n\n_What a customer would say after using it._\n\n'
        '# FAQ\n\n## External FAQ\n\n**Q:** \n\n**A:** \n\n'
        '## Internal FAQ\n\n**Q:** \n\n**A:** \n'
    ),
    'prd': (
        '# Overview\n\n_What we are building and why now._\n\n'
        '# Problem and evidence\n\n_The customer problem, with the feedback behind it._\n\n'
        '# Goals and non-goals\n\n- Goal: \n- Non-goal: \n\n'
        '# Users and personas\n\n_Who it is for._\n\n'
        '# Requirements\n\n| # | Requirement | Priority |\n|---|---|---|\n| 1 | | |\n\n'
        '# Success metrics\n\n- \n\n'
        '# Risks and open questions\n\n- \n'
    ),
}


def _title(body: dict) -> str:
    title = body.get('title')
    if not isinstance(title, str) or not title.strip():
        raise ValidationError('title is required')
    return validated_text(title, 'title', MAX_TITLE_CHARS)


def _content(body: dict, doc_type: str) -> str:
    content = body.get('content')
    if content is None or content == '':
        return TEMPLATES[doc_type]
    if not isinstance(content, str):
        raise ValidationError('content must be a string')
    if len(content) > MAX_CONTENT_CHARS:
        raise ValidationError(f'content must be at most {MAX_CONTENT_CHARS} characters')
    return content


def cited_ids(body: dict) -> list[str]:
    """``cited_feedback_ids``: absent is none; else a list of at most ``MAX_CITED_FEEDBACK_IDS`` review ids (400)."""
    value = body.get(CITED_FIELD)
    if value is None:
        return []
    if (not isinstance(value, list) or len(value) > MAX_CITED_FEEDBACK_IDS
            or not all(isinstance(one, str) and one and one == one.strip() and len(one) <= MAX_FEEDBACK_ID_CHARS
                       for one in value)):
        raise ValidationError(f'{CITED_FIELD} must be a list of at most {MAX_CITED_FEEDBACK_IDS} review ids of 1 to '
                              f'{MAX_FEEDBACK_ID_CHARS} characters')
    return list(dict.fromkeys(value))


def _create_id(body: dict) -> str:
    raw = body.get('create_id')
    if raw is None:
        return uuid.uuid4().hex
    if not isinstance(raw, str) or not OPAQUE_ID_RE.fullmatch(raw):
        raise ValidationError('create_id must be 1-64 letters, digits, "-" or "_"')
    return raw


def create_human_document(table: Any, project_id: str, doc_type: str, body: dict, *, creator_sub: str,
                          workspace: WorkspaceScope | None,
                          visible: Callable[[Sequence[str]], list[str]] | None = None,
                          evidence: Callable[[Sequence[str]], list[dict]] | None = None,
                          reread: Callable[[Sequence[str]], list[str]] | None = None) -> dict:
    """File a hand-written PR/FAQ / PRD as the next version of its series; answers the item. ``workspace``: the
    project's scope (the document, its listing and its version rows are that scope's). ``visible`` keeps the cited
    review ids the caller may see there (none is kept without it); ``evidence`` (an autonomous caller's only) reads
    those reviews for its quotation check, and ``reread`` (with it) reads the cited ones again after that: one erased
    meanwhile refuses the create (shared/document_save_checks.py ``recheck_cited``, REVIEW-3, stream R3D)."""
    if doc_type not in HUMAN_DOC_TYPES:
        raise ValidationError('document_type must be prfaq or prd')
    title = _title(body)
    content = _content(body, doc_type)
    named = cited_ids(body)
    cited = visible(named) if named and visible is not None else []
    saved = checked_save({'document_type': doc_type, INPUT_FEEDBACK_IDS_FIELD: cited}, content,
                         Saver(visible=visible, evidence=evidence))
    recheck_cited(cited, reread)
    content, cited = saved.content, saved.lineage if saved.lineage is not None else cited
    now = now_iso()
    fields = {
        **document_listing(project_id, now, workspace=workspace),
        'content': content,
        'origin': ORIGIN_HUMAN,
        # The reviews it cites, or that it cites none, said on the artifact (tenet 2, M4; 8.00.00).
        'methodology': with_quote_counts(methodology.human_document(doc_type, len(cited)), saved.counts),
        **input_feedback_fields(cited),
        'created_at': now,
        'updated_at': now,
        **({'created_by_sub': creator_sub} if creator_sub else {}),
    }
    return persist_versioned_document(table, project_id, doc_type, title, f'human:{_create_id(body)}', fields,
                                      workspace=workspace)
