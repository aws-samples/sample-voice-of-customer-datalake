"""What a save of a document's text is checked for before it is stored (8.00.00, Q4; TENETS.md D4, D5, tenet 3;
docs/project-workspace.md → Lineage).

Every save (``PUT /projects/{id}/documents/{document_id}``, a restore, a hand-written PR/FAQ or PRD, a custom
document) keeps its citations to its lineage (shared/citation_lineage.py ``lineage_of``): a citation the earlier
version already held joins the list with no read, one the writer adds joins it only when they may see that review
(``Saver.visible``), any other is removed. So an erasure of any review the text cites reaches the document.

An AUTONOMOUS writer's PR/FAQ, PRD or (8.00.00, Q5) custom document (an MCP client's ``documents_update`` or
``documents_create``, a plan step, an agent's ``custom_llm`` node: shared/ai_writing.py ``writing_kind``) is model text
too, so its quotations are checked as a generated document's are (shared/document_quotes.py
``checked_revision``): the evidence is the document's own reviews (its lineage after the check above), re-read by id
with the writer's own category and source access in the request's scope (``Saver.evidence``: at most
``MAX_SAVE_EVIDENCE_REVIEWS``, inside ``SAVE_EVIDENCE_SECONDS``), never wider. A quotation the earlier version held
keeps its mark or citation; a new one found word for word in one of those reviews gets its citation, any other is
marked illustrative. A review left unread (past the cap or the time) is simply no evidence, so a quotation of it is
marked illustrative: the check never attributes what it did not read. The counts go on the new version's methodology
block (a custom document has none, so its counts are not stored). A person's save is never marked and carries no
counts (Q3: shared/document_quotes.py ``without_quote_counts``). (REVIEW-3, stream R3D) After that read, the reviews the
writer added are read again (``recheck_cited``): one erased meanwhile refuses the save (409 ``review_erased``).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from shared.ai_writing import CUSTOM_DOC_TYPE, GATED_DOC_TYPES
from shared.citation_lineage import cited_ids, lineage_of, stored_lineage
from shared.document_quotes import QuoteCounts, checked_revision, marker_language, review_evidence
from shared.document_versions import managed_document_type
from shared.exceptions import ConflictError

__all__ = ['SAVE_EVIDENCE_SECONDS', 'SavedText', 'Saver', 'checked_save', 'recheck_cited']

#: The reviews an autonomous save's quotations are checked against (one keyed Query each, cached per request).
MAX_SAVE_EVIDENCE_REVIEWS: Final = 200
#: The time the evidence read may take inside the route's 29 s (the lineage's own reads come first).
SAVE_EVIDENCE_SECONDS: Final = 10.0
#: The 409's code when a review the writer added was erased during the save's checks (``recheck_cited``).
REVIEW_ERASED: Final = 'review_erased'


@dataclass(frozen=True)
class Saver:
    """Who saves, as the checks read it. ``visible``: the review ids of a list the writer may see (None: nobody is
    read, so no citation is added). ``evidence``: the stored reviews of a list the writer may see, read within the
    budget, set only for an autonomous writer (None: a person, whose text is never marked). ``reread``: ``visible`` read
    afresh, for the check after that read."""

    visible: Callable[[Sequence[str]], list[str]] | None = None
    evidence: Callable[[Sequence[str]], list[dict]] | None = None
    #: (REVIEW-3, stream R3D) ``visible`` read again, never from the request's cache (``recheck_cited``): set with
    #: ``evidence`` (None: not read again).
    reread: Callable[[Sequence[str]], list[str]] | None = None


@dataclass(frozen=True)
class SavedText:
    """A checked save: the text to store, the lineage to store (None: unchanged), the quotations' counts (None:
    not checked)."""

    content: str
    lineage: list[str] | None
    counts: QuoteCounts | None


def checked_save(document: Mapping[str, Any], content: str, saver: Saver | None, *,
                 earlier: Mapping[str, Any] | None = None) -> SavedText:
    """``content`` saved over ``document`` (the module docstring; a new document is its ``document_type`` alone).
    ``earlier``: the version a restore brings back, whose lineage and citations are known; the earlier text is
    ``document``'s otherwise."""
    saver = saver or Saver()
    previous = str((earlier or document).get('content') or '')
    known = [*cited_ids(previous), *(stored_lineage(earlier) if earlier is not None else [])]
    lineage = lineage_of(content, stored_lineage(document), known=known, visible=saver.visible)
    if saver.evidence is None or not _quotations_judged(document):
        return SavedText(lineage.content, lineage.ids if lineage.added else None, None)
    # A document that lists no review has no evidence: nothing is read (not even the writer's access).
    reviews = saver.evidence(lineage.ids[:MAX_SAVE_EVIDENCE_REVIEWS]) if lineage.ids else []
    evidence = review_evidence((str(row.get('feedback_id') or ''), _words(row)) for row in reviews)
    language = marker_language(previous) or marker_language(lineage.content)
    checked, counts = checked_revision(previous, lineage.content, evidence, lineage.ids, language)
    recheck_cited([one for one in lineage.added if one not in set(known)], saver.reread)
    return SavedText(checked, lineage.ids if lineage.added else None, counts)


def recheck_cited(admitted: Sequence[str], reread: Callable[[Sequence[str]], list[str]] | None) -> None:
    """(REVIEW-3 documents-01, stream R3D; TENETS.md D1, D5) The reviews the writer added, read again once the
    evidence read (up to ``SAVE_EVIDENCE_SECONDS``) is over: one an erasure deleted meanwhile is a 409 (``review_erased``),
    so the save never lists an erased review the erasure's lineage pass may already have walked past (a save again
    leaves its citation out, as any review the writer cannot see). The window left is the time between this read and
    the save's transaction (docs/source-policies.md). ``known`` ids, which no read admitted, are not read."""
    if not admitted or reread is None:
        return
    kept = set(reread(admitted))
    if any(one not in kept for one in admitted):
        raise ConflictError('A review the text cites was erased while the save was checked: save again',
                            code=REVIEW_ERASED)


def _quotations_judged(document: Mapping[str, Any]) -> bool:
    """Whether an autonomous writer's text of ``document`` has its quotations checked: a PR/FAQ, a PRD or (8.00.00,
    Q5) a custom document (``document_type`` ``custom``, or a ``DOC#`` row naming no type, the oldest custom
    documents' shape, as the AI-writing gate reads it: api/projects.py ``stored_document_type``)."""
    if managed_document_type(dict(document)) in GATED_DOC_TYPES:
        return True
    stored = document.get('document_type')
    return stored == CUSTOM_DOC_TYPE or (stored is None and str(document.get('sk', '')).startswith('DOC#'))


def _words(row: Mapping[str, Any]) -> str:
    """A review's words as stored (the source policy already applied at ingestion, so a redacted part is no
    evidence)."""
    text = row.get('original_text') or row.get('text')
    return text if isinstance(text, str) else ''
