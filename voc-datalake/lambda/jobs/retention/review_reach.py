"""voc-retention: an erasure reaches the assistant conversations and memories that cite each review it deletes
(8.00.00, W7b item 6; TENETS.md D5 and D8; docs/source-policies.md "Erasure", docs/memory.md "Erasure").

Whoever's they are: the erased person's own conversations and personal memories go whole with an erasure by email
(person_own_data.py); this reach is everyone's, and never deletes one. For every review it deletes, the item deleter
(copies.py ``ItemDeleter.delete``) calls ``reach`` AFTER the item's tombstone and BEFORE the item goes, with the item
as it is stored (a crash in between meets the item again in the next generation and reaches its copies again; every
step is idempotent):

1. it marks the review erased in its scope's two citation indexes (shared/review_citations.py ``put_erased``), with
   the hashed runs of its words (shared/review_quotes.py ``quote_grams``; never the words), so a conversation or memory
   indexed after this step takes the review out itself;
2. it Queries each index for the review, strongly consistent, in the review's own scope only (the deployment's
   ``CONVCITE`` / ``MEMCITE``, or the workspace's ``WS#{ws}#…`` through the workspace layer): no Scan, no other
   conversation or memory is read. A deployment erasure reaches every workspace's copies, each under its own
   workspace's index, as it deletes that workspace's items; a workspace's own erasure reaches its own alone;
3. each conversation and memory a row names is redacted (shared/review_copies.py), marked ``erased_evidence`` and
   counted (``conversations_redacted``, ``memories_redacted``) once written; never deleted;
4. the review's index rows are unlinked (put again naming no artifact; its marks stay).

The conversations and memories written before 8.00.00 are indexed by the ``review_citations`` phase
(review_backfill.py), which every run of the deployment's scope takes.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from jobs.retention.runs import erased_mark
from shared import review_citations as citations
from shared.retention import (
    CONVERSATIONS_REDACTED_COUNTER,
    MEMORIES_REDACTED_COUNTER,
    STORE_CONVERSATIONS,
    STORE_MEMORY,
)
from shared.review_copies import REDACTORS
from shared.review_quotes import QuoteGrams, quote_grams, review_texts
from shared.ws_repo import WorkspaceScope

#: Each family's table in the run's tables (handler.py ``_tables``) and the counter its redactions add to.
STORES: Final = {citations.CONVERSATIONS.part: (STORE_CONVERSATIONS, CONVERSATIONS_REDACTED_COUNTER),
                 citations.MEMORIES.part: (STORE_MEMORY, MEMORIES_REDACTED_COUNTER)}


def reach(tables: Mapping[str, Any], run: dict[str, Any], item: Mapping[str, Any], feedback_id: str,
          scope: WorkspaceScope | None) -> int:
    """Take the review ``feedback_id`` (``item``, deleted in ``scope``) out of every conversation and memory of that
    scope that cites it (the module docstring); the artifacts written, counted on the run. Nothing without the
    tables (a build without them reaches nothing)."""
    present = [family for family in citations.FAMILIES if STORES[family.part][0] in tables]
    if not present:
        return 0
    aggregates = tables['aggregates']
    grams = quote_grams(feedback_id, review_texts(item))
    named = {'job_id': str(run.get('job_id') or run.get('run_id') or ''), 'mode': str(run.get('mode') or '')}
    citations.put_erased(aggregates, feedback_id, named, grams, scope=scope)
    review = QuoteGrams.of(feedback_id, grams)

    def mark(previous: object, removed: int) -> dict[str, Any]:
        return erased_mark({citations.MARK_FIELD: previous}, removed, run)

    written = 0
    for family in present:
        name, counter = STORES[family.part]
        rows = citations.citations(aggregates, family, feedback_id, scope=scope)
        done = sum(REDACTORS[family.part](tables[name], citations.artifact_of(row), review, mark, scope=scope)
                   for row in rows)
        citations.unlink(aggregates, rows, scope=scope)
        if done:
            run[counter] = int(run.get(counter) or 0) + done
        written += done
    return written
