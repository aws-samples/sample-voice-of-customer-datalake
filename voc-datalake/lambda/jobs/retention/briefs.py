"""voc-retention: an erasure reaches the morning brief's copies of each review it deletes (8.00.00; TENETS.md D5 and
D8; docs/briefing.md "Erasure").

A brief row quotes reviews (a trending topic's ``facts.quotes``) and cites them (every card's ``feedback_ids``), and
the model's words around them may repeat, reword or translate a quote; brief rows carry no ``ttl``. Each row is indexed
by the reviews it cites (shared/briefing_citations.py), so for every review it deletes, the item deleter
(copies.py ``ItemDeleter.delete``) calls ``reach`` AFTER the item's tombstone and BEFORE the item goes (a crash in
between meets the item again in the next generation and reaches its briefs again; every step is idempotent):

1. it marks the review erased in its scope's index (``put_erased``, a one-hour ``ttl``), so a build that read the review
   earlier and writes after this step's Query takes it out of its own row (shared/brief_redaction.py ``settle``);
2. it Queries the index for the review, strongly consistent, in the review's own scope only: the deployment's
   partition ``BRIEFCITE#{feedback_id}``, or the workspace's ``WS#{ws}#BRIEFCITE`` rows of that review through the
   workspace layer (shared/ws_repo.py), which refuses any other key. No Scan, no other brief is read;
3. each brief row an index row names (a brief row of that scope only) is redacted (shared/brief_redaction.py
   ``redact``: the review's quote and id out, every word the model wrote cleared back to the code's titles, the row and
   the citing cards marked ``erased_evidence``), conditional on its cards as read (read again at most three times, then
   ``BriefKeptChanging``), and counted (``briefs_redacted``) once written. A brief row is never deleted;
4. the review's index rows are deleted.

The rows written before 8.00.00 have no index until the ``brief_citations`` phase has indexed them
(brief_backfill.py), which every run of the deployment's scope takes first.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from jobs.retention.runs import erased_mark
from shared import briefing_citations as citations
from shared.brief_redaction import MARK_FIELD, BriefKeptChanging, redact_row
from shared.retention import BRIEFS_COUNTER
from shared.ws_repo import WorkspaceScope

__all__ = ['BRIEFS_COUNTER', 'MARK_FIELD', 'BriefKeptChanging', 'reach']


def reach(aggregates_table: Any, run: dict[str, Any], feedback_id: str, scope: WorkspaceScope | None,
          now: datetime | None = None) -> int:
    """Take the review ``feedback_id`` (deleted in ``scope``) out of every brief row of that scope that cites it (the
    module docstring); the rows written, counted on the run."""
    at = now or datetime.now(UTC)
    # The index mark names the run as every lineage mark does (runs.py ``erased_mark``: its job, else its run).
    citations.put_erased(aggregates_table, feedback_id,
                         {'job_id': str(run.get('job_id') or run['run_id']), 'mode': str(run['mode'])}, at,
                         workspace=scope)

    def mark(previous: object, removed: int) -> dict[str, Any]:
        return erased_mark({MARK_FIELD: previous}, removed, run)

    rows = citations.citations(aggregates_table, feedback_id, workspace=scope)
    written = sum(redact_row(aggregates_table, {'pk': row[citations.BRIEF_PK], 'sk': row[citations.BRIEF_SK]},
                             {feedback_id}, mark, workspace=scope) for row in rows)
    citations.drop_all(aggregates_table, rows, workspace=scope)
    if written:
        run[BRIEFS_COUNTER] = int(run.get(BRIEFS_COUNTER) or 0) + written
    return written
