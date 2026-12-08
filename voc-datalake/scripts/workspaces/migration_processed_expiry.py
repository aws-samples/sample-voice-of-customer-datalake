"""Option C part 2's logic (the owner, 12-08 ~14:25; docs/multi-workspace.md, the import-processed paragraph): default's
copies of the import bucket's archived files (``ws/{d}/processed/``) expire on their source's own date, not the copy's.
Each copy carries that date since 7.477.00 (``migration_objects.SOURCE_UPLOADED``); the bucket's rule deletes an object
90 days after it was created (lib/stacks/ingestion-stack.ts ``IMPORT_STAGED_EXPIRATION_DAYS``), at the next day's
midnight UTC as S3 rounds an expiration, so a copy is due at its source's own expiry.

This module judges and deletes; expire_processed.py is the runner (the opening checks, the lock per page, the records'
store, the report). Judged by a HEAD of each listed copy (a listing names no metadata): ``due`` (its source's date plus
the rule's days is past), ``waiting`` (not yet, with its date), ``unstamped`` (no date: a copy made before 7.477.00, or
default's own file written after the cut-over, which ages under the bucket's own rule) or ``malformed`` (a stamp that
is no date with its offset); the last two are counted and skipped, never deleted here, never stopped on.

A due copy is deleted as the bucket's rule deletes: a delete marker over its current version, so every version stays
noncurrent and the rule's 7 days (``IMPORT_NONCURRENT_VERSION_DAYS``) keep it recoverable, and no older version comes
back. Only while the version read is still the current one (a second HEAD right before the delete; one written since
is left, ``changed``), and after it the newest version must be the one read: an upload that landed in between has its
marker taken off again (``changed``, nothing hidden). Its record is written ``pending`` before the delete and
``deleted`` (or ``changed``) after it; a delete that raises leaves it pending, since it may have gone through, and the
runner settles it (D4)."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import migration_objects as objects  # this folder: the copy's stamp and listing

#: The bucket's rule (lib/stacks/ingestion-stack.ts ``IMPORT_STAGED_EXPIRATION_DAYS``), which the copies' clock keeps.
EXPIRY_DAYS: Final = 90
#: The family the copies are (``migration_objects.PROCESSED_PREFIXES``), naming a refusal.
PROCESSED: Final = next(iter(objects.PROCESSED_PREFIXES))
DUE: Final = 'due'
WAITING: Final = 'waiting'
UNSTAMPED: Final = 'unstamped'
MALFORMED: Final = 'malformed'
VERDICTS: Final = (DUE, WAITING, UNSTAMPED, MALFORMED)
#: A copy whose HEAD names no version (an unversioned bucket): a delete there would be for good, so never made.
COPY_UNVERSIONED: Final = 'copy_unversioned'
#: A key outside default's processed copies handed to the delete: never deleted.
OUTSIDE_THE_COPIES: Final = 'outside_the_copies'
#: The record's states: written before the delete; ``deleted`` once the marker is known to cover the version read;
#: ``changed`` when an upload landed since the read (the marker taken off again, nothing hidden); ``not_current`` for a
#: record a stop left pending, settled by a completed walk (the version read is no longer current: deleted, or
#: replaced since; the record names no key to tell which).
PENDING: Final = 'pending'
DELETED: Final = 'deleted'
NOT_CURRENT: Final = 'not_current'
#: The delete's outcomes: done, or the copy's current version is no longer the one read (left as it is).
CHANGED: Final = 'changed'


def due_at(stamp: str) -> datetime:
    """When a copy stamped ``stamp`` expires: its source's date plus ``EXPIRY_DAYS``, at the next day's midnight UTC as
    S3 rounds an expiration. ValueError for a stamp that is not a date with its offset."""
    uploaded = datetime.fromisoformat(stamp)
    if uploaded.tzinfo is None:
        raise ValueError('a stamp names its offset')
    at = (uploaded + timedelta(days=EXPIRY_DAYS)).astimezone(UTC)
    return at.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)


@dataclass(frozen=True)
class Judged:
    """One listed copy as its HEAD read it: its key, the version read, the verdict and, when stamped, its source's
    date (``stamp``) and when it falls due."""

    key: str
    version_id: str
    verdict: str
    due: datetime | None = None
    stamp: str | None = None


def judge(key: str, head: Mapping[str, Any], now: datetime) -> Judged:
    """A copy's verdict from its HEAD (``VERDICTS``)."""
    version = str(head.get('VersionId') or '')
    stamp = dict(head.get('Metadata') or {}).get(objects.SOURCE_UPLOADED)
    if not stamp:
        return Judged(key, version, UNSTAMPED)
    try:
        due = due_at(str(stamp))
    except ValueError:
        return Judged(key, version, MALFORMED)
    return Judged(key, version, DUE if due <= now else WAITING, due, str(stamp))


def copies_prefix(ws: str) -> str:
    """Where default's processed copies sit: ``ws/{d}/processed/`` (``migration_objects.processed_key``'s prefix)."""
    return f'ws/{ws}/{objects.PROCESSED_PREFIXES[PROCESSED]}'


def judged_page(s3: Any, bucket: str, ws: str, after: str | None, now: datetime,
                limit: int = objects.PAGE_KEYS) -> tuple[list[Judged], str | None]:
    """One listing page of default's processed copies after the key ``after``, each judged by its HEAD (a copy gone
    since the listing left out), and the last key listed when more follow. (An archived copy unrestored would be left
    out by the listing; the bucket's archive rule covers ``processed/`` only, never ``ws/``.)"""
    listed, last = objects.listing_page(s3, bucket, copies_prefix(ws), after, limit)
    judged: list[Judged] = []
    for entry in listed:
        head = _head(s3, bucket, entry.key)
        if head is not None:
            judged.append(judge(entry.key, head, now))
    return judged, last


def _head(s3: Any, bucket: str, key: str) -> Mapping[str, Any] | None:
    """The key's HEAD, None when it is gone (a 404); any other error raised."""
    try:
        return s3.head_object(Bucket=bucket, Key=key)
    except Exception as error:
        if str(((getattr(error, 'response', None) or {}).get('Error') or {}).get('Code')) in _GONE:
            return None
        raise


#: HEAD's answers for an object no longer there.
_GONE: Final = frozenset({'404', 'NoSuchKey', 'NotFound'})


def expire(s3: Any, bucket: str, ws: str, copy: Judged, record: Callable[[Judged, str], None]) -> str:
    """Delete a due copy of default's as the bucket's rule does (the module docstring): ``DELETED``, or ``CHANGED``
    when its current version is no longer the one read: before the delete (nothing written) or found after it (an
    upload landed in between: the marker taken off again, recorded ``changed``). ValueError for a copy that is not due;
    ObjectRefused ``copy_unversioned`` (no version) or ``outside_the_copies`` (a key outside ``copies_prefix``),
    nothing deleted. ``record``: the caller's contentless row, ``pending`` before and its outcome after; a delete that
    raises leaves it pending, since it may have gone through (D4)."""
    if copy.verdict != DUE:
        raise ValueError('only a due copy is ever deleted')
    if not copy.key.startswith(copies_prefix(ws)):
        raise objects.ObjectRefused(PROCESSED, OUTSIDE_THE_COPIES)
    if not copy.version_id or copy.version_id == 'null':
        raise objects.ObjectRefused(PROCESSED, COPY_UNVERSIONED)
    current = _head(s3, bucket, copy.key)
    if current is None or str(current.get('VersionId') or '') != copy.version_id:
        return CHANGED
    record(copy, PENDING)  # left pending if the delete raises: it may have gone through (the runner settles it)
    marker = str(s3.delete_object(Bucket=bucket, Key=copy.key).get('VersionId') or '')
    if _newest_version(s3, bucket, copy.key) != copy.version_id:  # an upload landed since the read: undone
        s3.delete_object(Bucket=bucket, Key=copy.key, VersionId=marker)  # the marker alone, so the upload stands
        record(copy, CHANGED)
        return CHANGED
    record(copy, DELETED)
    return DELETED


def _newest_version(s3: Any, bucket: str, key: str) -> str | None:
    """The newest version of ``key`` (S3 lists a key's versions newest first): after the delete, the version read when
    nothing was uploaded since, so the marker covered it and hid nothing else."""
    for entry in s3.list_object_versions(Bucket=bucket, Prefix=key).get('Versions', []):
        if entry['Key'] == key:
            return str(entry['VersionId'])
    return None


def counted(judged: Sequence[Judged]) -> dict[str, Any]:
    """A page's counts by verdict and the earliest waiting date (when one waits), never a key."""
    waiting = [copy.due for copy in judged if copy.verdict == WAITING and copy.due is not None]
    return {**{verdict: sum(copy.verdict == verdict for copy in judged) for verdict in VERDICTS},
            **({'next_due': min(waiting).isoformat()} if waiting else {})}
