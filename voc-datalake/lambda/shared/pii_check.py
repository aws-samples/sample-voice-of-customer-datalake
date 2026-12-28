"""A record whose name and address check is still owed (8.00.00, G121; TENETS.md D5, tenet 1).

Names and postal addresses are found by Amazon Comprehend (shared/pii_redaction.py). Every upload refuses a row
Comprehend could not read (strict, shared/ingest_archive.py). A live record cannot be sent again by its author (a form
submission, a plugin's or a webhook's item, a Data Explorer edit), so it is kept with the patterns' redaction and
marked ``pii_check: pending`` (``PII_CHECK_FIELD``), never left silently pattern-only:

- the source policy marks the queue message (shared/source_policy.py ``quiet_policy``) and counts
  ``PiiCheckPending``; the processor runs the check again before it enriches the message, and stores the item marked
  only when the check still fails;
- a stored item marked pending gets one ``pii_recheck`` message on the processing queue (``recheck_message``), sent
  ``RECHECK_DELAY_SECONDS`` later. It carries no key and no text: the processor derives the key from the workspace the
  message names, the source and the id, as it keys every item (processor/handler.py ``_pii_recheck``,
  shared/pii_recheck.py);
- the recheck applies the stricter result through the in-place update path: the item as it was kept under Silver
  first (shared/silver_provenance.py), then one conditional update with the change stamp (``updated_by`` system,
  ``change_reason`` ``pii_check``) that removes the mark (``PiiCheckPassed``);
- (8.00.00, the owner's decision of 2026-12-27) the item records when it was first marked, ``pii_pending_since``
  (``PII_PENDING_SINCE_FIELD``: set with the mark where the mark is set, never moved while it stands, removed with
  it). A recheck that redacts more asks voc-retention to redact the Silver versions other changes kept since then
  (shared/pii_silver_rewrite.py);
- a check that fails again sends the next message (``attempt`` + 1), up to ``MAX_RECHECK_ATTEMPTS`` (7 days of
  15-minute tries); after that the item keeps its mark (it stays visible on the item and in the Data Explorer), and
  ``PiiCheckExpired`` is counted and logged.

No fixed cost: one SQS message and one processor invocation per try, only while Comprehend fails.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from shared.logging import metrics
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope

__all__ = [
    'MAX_RECHECK_ATTEMPTS',
    'PII_CHECK_FIELD',
    'PII_CHECK_PENDING',
    'PII_PENDING_SINCE_FIELD',
    'PII_RECHECK',
    'RECHECK_DELAY_SECONDS',
    'Recheck',
    'count_pending',
    'is_pending',
    'item_source',
    'parse_recheck',
    'recheck_message',
]

#: The attribute (on a queue message and on a stored item) that says the name and address check is owed.
PII_CHECK_FIELD: Final = 'pii_check'
PII_CHECK_PENDING: Final = 'pending'
#: (8.00.00) When the item was first marked (ISO 8601 UTC): the start of the window whose Silver versions a passing
#: recheck has redacted too (shared/pii_silver_rewrite.py).
PII_PENDING_SINCE_FIELD: Final = 'pii_pending_since'
#: The processing queue's message kind that runs a stored item's owed check.
PII_RECHECK: Final = 'pii_recheck'
#: SQS's longest per-message delay: one try every 15 minutes while Comprehend fails.
RECHECK_DELAY_SECONDS: Final = 900
#: 7 days of 15-minute tries; then the item keeps its mark and ``PiiCheckExpired`` is counted.
MAX_RECHECK_ATTEMPTS: Final = 7 * 24 * 4
PENDING_METRIC: Final = 'PiiCheckPending'
_MAX_ID_CHARS: Final = 512


@dataclass(frozen=True)
class Recheck:
    """One owed check: the item's partition source (its ``source_platform`` since 8.00.00; a check queued before names
    the brand it was keyed under, which the processor follows to the item's live key), its id, the try."""

    source: str
    feedback_id: str
    attempt: int = 0


def is_pending(record: Mapping[str, Any] | None) -> bool:
    """Whether ``record`` (a queue message or a stored item) is marked ``pii_check: pending``."""
    return isinstance(record, Mapping) and record.get(PII_CHECK_FIELD) == PII_CHECK_PENDING


def count_pending() -> None:
    """One more record kept with the patterns' redaction alone, its check owed (``PiiCheckPending``)."""
    metrics.add_metric(name=PENDING_METRIC, unit='Count', value=1)


def item_source(item: Mapping[str, Any]) -> str:
    """The source a stored item is keyed under (8.00.00, G22/G23: its ``source_platform``, never its brand;
    shared/feedback_partitions.py ``item_key``)."""
    return str(item.get('source_platform') or '')


def recheck_message(recheck: Recheck, scope: WorkspaceScope | None) -> dict[str, Any]:
    """The ``pii_recheck`` message of ``recheck``: the item's source and id, the try, and the verified workspace it
    is in (none deployment-wide). A caller acting for a request sends it through shared/workspace_routing.py
    ``workspace_payload`` instead (``scope`` None here)."""
    body: dict[str, Any] = {PII_RECHECK: {'source': recheck.source, 'feedback_id': recheck.feedback_id,
                                          'attempt': recheck.attempt}}
    if scope is not None:
        body[WORKSPACE_FIELD] = scope.ws
    return body


def id_text(value: object) -> str | None:
    """An id as a request carries it: a non-blank string of at most ``_MAX_ID_CHARS``; None for anything else."""
    return value if isinstance(value, str) and value.strip() and len(value) <= _MAX_ID_CHARS else None


def parse_recheck(body: Mapping[str, Any]) -> Recheck:
    """The ``pii_recheck`` message's check; ``ValueError`` for a malformed one (the processor rejects it)."""
    raw = body.get(PII_RECHECK)
    if not isinstance(raw, Mapping):
        raise ValueError('pii_recheck must be an object')
    source, feedback_id, attempt = id_text(raw.get('source')), id_text(raw.get('feedback_id')), raw.get('attempt', 0)
    if source is None or feedback_id is None:
        raise ValueError('pii_recheck needs a source and a feedback_id')
    if isinstance(attempt, bool) or not isinstance(attempt, int) or not 0 <= attempt <= MAX_RECHECK_ATTEMPTS:
        raise ValueError('pii_recheck attempt is out of range')
    return Recheck(source, feedback_id, attempt)
