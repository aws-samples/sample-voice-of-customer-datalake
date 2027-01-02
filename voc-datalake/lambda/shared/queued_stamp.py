"""The time a message for the processing queue was queued, in its body (7.604.00, the owner's (d) (2)).

The processor's erased-item rule (shared/erased_items.py) refuses a message queued before its item's erasure. SQS's
own SentTimestamp is a redelivery's first send but a DLQ redrive's new one, so the body carries the queued time too:
``ingested_at``, which the plugins' ingestors and a form's submission already set. Every other producer of the queue
(a manual import, the data explorer's save, the email intake, a form's import) stamps it here when it sends, over any
time the message carries: each is the message's first send, and a time from an uploaded file or a saved raw copy is
not when it was queued (one older than a removal would refuse a re-import the rule lets through). A ``csv_links``
batch is no item and carries none (its schema forbids it).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared.timestamps import now_iso

INGESTED_AT: Final = 'ingested_at'


def stamped(message: Mapping[str, Any], now: str | None = None) -> dict[str, Any]:
    """``message`` with its ``ingested_at`` now (UTC, ISO with its offset), over any it carries."""
    return {**message, INGESTED_AT: now or now_iso()}
