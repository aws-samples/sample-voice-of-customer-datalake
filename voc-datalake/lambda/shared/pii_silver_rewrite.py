"""The request a passing ``pii_check`` recheck hands voc-retention (8.00.00, the owner's decision of 2026-12-27;
TENETS.md D1, D5, tenet 6).

A live record whose name and address check Comprehend owed it is kept with the patterns' redaction and marked
``pii_check: pending`` (shared/pii_check.py), and since 8.00.00 it records when: ``pii_pending_since``. While it stays
marked, every other in-place change (a category or dimensions edit, a reprocess, a Data Explorer edit, a source
update) keeps the item as it was under Silver first (shared/silver_provenance.py), so those versions hold the
patterns' redaction alone, and each its own texts (an older summary, an earlier text). When the recheck passes and
redacts more, it asks voc-retention, the one role allowed to change ``silver/``, to check the versions kept in the
window too, each strictly on its own text (the recheck's strict path, never the recheck's texts): one message of
``MODE`` (``rewrite_event``) on the rewrite queue, ``voc-pii-silver-rewrite`` (``send_rewrite``; since the 8.00.00
review's cdk-iam-06: the processor sends to that queue alone and may not invoke voc-retention, which takes nothing
but this mode from it, lambda/jobs/retention/rewrite_queue.py), naming

- the item: its ``source_platform`` and ``feedback_id`` (the Silver folder's names, shared/silver_provenance.py
  ``silver_item_prefix``) and the workspace it is in (``workspace_id``, from the processor's verified scope; none
  deployment-wide);
- the window: from ``since`` (the item's ``pii_pending_since``; None for an item marked without one, every version
  then counts from the folder's first) to ``until`` (when the recheck asked);
- the fields the recheck changed (kept on the record), and its stamp's ``updated_at`` (``stamp_at``), which names the
  recheck's own version: voc-retention takes the stamp from that version (its ``redacted``), so the request carries no
  text.

The request is idempotent: the same request again rewrites nothing more (lambda/jobs/retention/silver_redaction.py).
It is sent after the recheck's own version is kept and before its update, so a send that fails fails the try with
nothing changed (SQS retries it); an update refused after the send leaves versions redacted to a strict reading of
their own texts. voc-retention's own retries of a try re-invoke itself with the same payload (``tries`` + 1).
"""
from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from shared.pii_check import PII_PENDING_SINCE_FIELD, id_text
from shared.timestamps import iso_text
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

__all__ = ['MAX_TRIES', 'MODE', 'SilverRewrite', 'parse_rewrite', 'rewrite_event',
           'rewrite_request', 'send_rewrite']

#: voc-retention's mode for the request.
MODE: Final = 'pii_silver_rewrite'
_REQUEST: Final = 'rewrite'
#: The fields a recheck may change (shared/pii_recheck.py: the customer's texts, the enrichment's, the metadata).
REWRITABLE_FIELDS: Final = frozenset({
    'original_text', 'title', 'direct_customer_quote', 'normalized_text', 'problem_summary',
    'problem_root_cause_hypothesis', 'persona_name', 'metadata',
})
#: The tries voc-retention makes of one request (the first and its retries, jobs/retention/silver_redaction.py).
MAX_TRIES: Final = 6


@dataclass(frozen=True)
class SilverRewrite:
    """One request: the item's Silver folder names, the window, the changed fields, the recheck's stamp time and the
    try (0 for the processor's own send)."""

    source_platform: str
    feedback_id: str
    since: str | None
    until: str
    fields: tuple[str, ...]
    stamp_at: str
    tries: int = 0


def rewrite_request(item: Mapping[str, Any], changed: Mapping[str, Any], stamp: Mapping[str, Any],
                    until: str) -> SilverRewrite | None:
    """The request of a recheck that changed ``changed`` on ``item`` (as read) under ``stamp``; None when it changed
    nothing (its Silver versions stay as they were kept)."""
    if not changed:
        return None
    since = item.get(PII_PENDING_SINCE_FIELD)
    return SilverRewrite(str(item.get('source_platform') or 'unknown'), str(item['feedback_id']),
                         since if isinstance(since, str) and since else None, until,
                         tuple(sorted(changed)), str(stamp['updated_at']))


def rewrite_event(rewrite: SilverRewrite, scope: WorkspaceScope | None) -> dict[str, Any]:
    """The payload of ``rewrite``, queued or re-invoked (names, times and field names only: no text)."""
    event: dict[str, Any] = {'mode': MODE, _REQUEST: {
        'source_platform': rewrite.source_platform, 'feedback_id': rewrite.feedback_id, 'since': rewrite.since,
        'until': rewrite.until, 'fields': list(rewrite.fields), 'stamp_at': rewrite.stamp_at, 'tries': rewrite.tries,
    }}
    if scope is not None:
        event[WORKSPACE_FIELD] = scope.ws
    return event


def send_rewrite(sqs: Any, queue_url: str, rewrite: SilverRewrite, scope: WorkspaceScope | None) -> None:
    """Queue ``rewrite`` on the rewrite queue (its payload ``rewrite_event``); a failed send raises: the caller's try
    fails before its update, and SQS retries it."""
    sqs.send_message(QueueUrl=queue_url, MessageBody=json.dumps(rewrite_event(rewrite, scope)))


def _fields(value: object) -> tuple[str, ...] | None:
    if not isinstance(value, Sequence) or isinstance(value, str) or not value:
        return None
    names = tuple(value)
    if not all(isinstance(name, str) and name in REWRITABLE_FIELDS for name in names):
        return None
    return tuple(sorted(set(names)))


def parse_rewrite(event: Mapping[str, Any]) -> tuple[SilverRewrite, WorkspaceScope | None]:
    """The request and the workspace an event names; ``ValueError`` for any other shape (only the processor's queued
    message and the worker's own retry carry one)."""
    raw = event.get(_REQUEST)
    if not isinstance(raw, Mapping):
        raise ValueError('a Silver rewrite carries no request')
    source, feedback_id = id_text(raw.get('source_platform')), id_text(raw.get('feedback_id'))
    until, stamp_at, fields = iso_text(raw.get('until')), iso_text(raw.get('stamp_at')), _fields(raw.get('fields'))
    since, tries = raw.get('since'), raw.get('tries', 0)
    if source is None or feedback_id is None or until is None or stamp_at is None or fields is None:
        raise ValueError('a Silver rewrite needs the item, the window end, the fields and the stamp')
    if since is not None and iso_text(since) is None:
        raise ValueError('a Silver rewrite window start is not a time')
    if isinstance(tries, bool) or not isinstance(tries, int) or not 0 <= tries < MAX_TRIES:
        raise ValueError('a Silver rewrite try is out of range')
    scope = scope_from_message(event) if WORKSPACE_FIELD in event else None
    return SilverRewrite(source, feedback_id, since, until, fields, stamp_at, tries), scope
