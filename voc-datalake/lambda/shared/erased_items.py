"""Whether the processor may write an item an erasure removed (7.604.00, the owner's (d) (2), 12-15 18:21: "refuse
messages queued before the erasure; after it, refuse only for a person's or item's erasure request, not a
whole-source erase or retention").

Before it enriches an item and again before its put, the processor reads the item's tombstone
(``AUDIT#tombstone#{source_platform}`` / ``{feedback_id}``, a workspace item's ``{ws}#{feedback_id}``:
``tombstone_key``, the one jobs/retention/copies.py writes), one strongly consistent GetItem each. With none, the item
goes through as before. With one:

- a message queued before the tombstone's ``deleted_at`` is refused, whatever removed the item: an SQS redelivery or a
  DLQ redrive can never bring it back. The queued time is the body's ``ingested_at``, or the earlier of it and SQS's
  ``SentTimestamp`` (``queued_at``); a message with no parseable ``ingested_at``, or a tombstone with no time, is
  refused (every producer of an item's message sets it: the plugins' ingestors and a form's submission themselves,
  the rest through shared/queued_stamp.py);
- a message queued after it is refused only when a person's or an item's erasure request removed it (``KIND_REQUEST``);
  after a whole-source erase (``KIND_SOURCE``: a same-dataset re-import is the app's own workflow) or a retention
  window (``KIND_RETENTION``) it goes through.

Which kind removed it is the tombstone's ``kind`` (``tombstone_kind``, every tombstone voc-retention writes since
7.604.00). An older one has none: its job row says (``JOB#erasure`` / ``{job_id}``, then the item's workspace's
``WS#{ws}#JOB#erasure``: its ``field``, ``source`` for a whole-source erase), a GetItem or two more; a window's
(``mode`` ``retention``, no job) is ``KIND_RETENTION``; any other with no kind it can tell (an erasure's whose job
row cannot be read, a workspace's hard delete's before 7.604.00) is refused after it as before it (fails closed),
never read as a whole-source erase. A refusal writes nothing.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final

from shared.migration_freeze import aware_time
from shared.retention import ERASURE_JOB_PK, SOURCE_FIELD, item_source
from shared.ws_repo import TOMBSTONE_PARTITION_PREFIX, erasure_job_pk, named_scope

__all__ = ['KIND_REQUEST', 'MODE_RETENTION', 'item_source', 'judgement', 'queued_at', 'tombstone_kind']

KIND_REQUEST: Final = 'request'
KIND_SOURCE: Final = 'source'
KIND_RETENTION: Final = 'retention'
KINDS: Final = frozenset({KIND_REQUEST, KIND_SOURCE, KIND_RETENTION})
#: What the processor reads of a tombstone and of an erasure's job row.
TOMBSTONE_ATTRIBUTES: Final = ('pk', 'sk', 'mode', 'kind', 'deleted_at', 'job_id', 'workspace_id')
JOB_ATTRIBUTES: Final = ('pk', 'sk', 'field')
#: A tombstone's ``mode`` of a retention window's removal (jobs/retention/runs.py takes it from here).
MODE_RETENTION: Final = 'retention'


def tombstone_kind(mode: object, field: object) -> str:
    """Which removal a tombstone records: a retention window's, a whole-source erase's (the job's ``field`` the
    source), else a person's or an item's erasure request."""
    if mode == MODE_RETENTION:
        return KIND_RETENTION
    return KIND_SOURCE if field == SOURCE_FIELD else KIND_REQUEST


def queued_at(ingested_at: object, sent_timestamp: object) -> datetime | None:
    """When a message was queued: the body's ``ingested_at`` (an ISO time with its offset, or one in UTC marked ``Z``),
    or the earlier of it and SQS's ``SentTimestamp`` (epoch milliseconds); None without a parseable ``ingested_at``
    (voc-lead's 18:58: SQS's time alone is a DLQ redrive's, never the first send's, so it counts only beside it)."""
    parsed = aware_time(ingested_at.replace('Z', '+00:00')) if isinstance(ingested_at, str) else None
    if parsed is None:
        return None
    sent = str(sent_timestamp) if isinstance(sent_timestamp, (str, int)) else ''
    if not (sent.isascii() and sent.isdigit()):
        return parsed
    try:
        return min(parsed, datetime.fromtimestamp(int(sent) / 1000, UTC))
    except (OverflowError, OSError, ValueError):   # a time SQS never sends: the body's alone
        return parsed


@dataclass(frozen=True)
class Refusal:
    """Why an item is not written: the tombstone's kind (``None`` when it cannot be told) and time."""

    kind: str | None
    deleted_at: str | None


@dataclass(frozen=True)
class Judgement:
    """The rule's answer: whether the item has a tombstone, and the refusal when it may not be written (a tombstone
    and no refusal: removed, and written again by this message, a re-import the rule lets through)."""

    tombstone: bool
    refused: Refusal | None


Read = Callable[[Mapping[str, str], tuple[str, ...]], Mapping[str, Any] | None]


def tombstone_key(source: str, feedback_id: str, ws: str | None) -> dict[str, str]:
    """An item's tombstone's key, the one voc-retention writes (LOCKSTEP jobs/retention/copies.py ``tombstone_key``,
    whose prefix constant its tests import; test_erased_items.py pins the two equal)."""
    return {'pk': f'{TOMBSTONE_PARTITION_PREFIX}{source}',
            'sk': feedback_id if ws is None else f'{ws}#{feedback_id}'}


def _kind(tombstone: Mapping[str, Any], read: Read) -> str | None:
    """The tombstone's kind: its own, else its job row's, else a window's; None when an erasure's job is not read."""
    kind = tombstone.get('kind')
    if kind in KINDS:
        return str(kind)
    job_id = tombstone.get('job_id')
    if not isinstance(job_id, str) or not job_id:
        return KIND_RETENTION if tombstone.get('mode') == MODE_RETENTION else None
    try:
        scope = named_scope(tombstone)
    except ValueError:   # a workspace_id that names no workspace: the deployment's partition only (7.610.00)
        scope = None
    # the deployment's job partition, then the item's workspace's (ws_repo ``erasure_job_pk``: where
    # shared/erasure_jobs.py writes the job; no erasure_jobs import on the processor's path)
    partitions = [ERASURE_JOB_PK, *([erasure_job_pk(scope)] if scope is not None else [])]
    for partition in partitions:
        job = read({'pk': partition, 'sk': job_id}, JOB_ATTRIBUTES)
        if job is not None:
            return tombstone_kind(tombstone.get('mode'), job.get('field'))
    return None


def judgement(read: Read, source: str, feedback_id: str, ws: str | None, queued: datetime | None) -> Judgement:
    """Whether the item has a tombstone and why it must not be written (the module docstring). ``read``: one strongly
    consistent GetItem of voc-aggregates (a key, the attributes); a failed read raises (the record is retried, never
    written)."""
    tombstone = read(tombstone_key(source, feedback_id, ws), TOMBSTONE_ATTRIBUTES)
    if tombstone is None:
        return Judgement(tombstone=False, refused=None)
    stamp = tombstone.get('deleted_at')
    deleted, at = aware_time(stamp), (str(stamp) if stamp else None)
    if queued is None or deleted is None or queued < deleted:
        # queued before the removal (or a time unknown): refused whatever removed it, its job never read
        own = tombstone.get('kind')
        return Judgement(tombstone=True, refused=Refusal(str(own) if own in KINDS else None, at))
    kind = _kind(tombstone, read)
    return Judgement(tombstone=True, refused=Refusal(kind, at) if kind in (None, KIND_REQUEST) else None)

