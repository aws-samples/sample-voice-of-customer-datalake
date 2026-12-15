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
marker taken off again (``changed``, nothing hidden). Its record is written ``pending`` before the delete, ``marked``
with the marker's version as soon as the delete answers, and ``deleted`` (or ``changed``) after the check; a stop in
between leaves it open (``pending`` or ``marked``), since the delete may have gone through, and the runner settles it
by the key's versions (``settled``: confirmed, its own marker taken off, or left open when that cannot be told; D4)."""
from __future__ import annotations

from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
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
#: The record's states: written before the delete; ``marked`` once the delete answered, naming the marker's version;
#: ``deleted`` once the marker is known to cover the version read; ``changed`` when an upload landed since the read
#: (the marker taken off again, nothing hidden); ``not_current`` for an open record a completed walk settled with
#: nothing of the key's hidden by a marker (the version read gone or no longer current).
PENDING: Final = 'pending'
MARKED: Final = 'marked'
#: The states a stop can leave a record in: settled by a completed walk (``settled``).
OPEN: Final = (PENDING, MARKED)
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
    date (``stamp``) and when it falls due; once deleted, the delete marker's version (``marker``)."""

    key: str
    version_id: str
    verdict: str
    due: datetime | None = None
    stamp: str | None = None
    marker: str | None = None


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
        head = head_or_none(s3, bucket, entry.key)
        if head is not None:
            judged.append(judge(entry.key, head, now))
    return judged, last


def head_or_none(s3: Any, bucket: str, key: str) -> Mapping[str, Any] | None:
    """The key's HEAD, None when it is gone (a 404); any other error raised. M3's delta-gone object half reads a
    processed copy's so too (migrate_copy.py ``Store.bucket_head``)."""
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
    nothing deleted. ``record``: the caller's contentless row, ``pending`` before, ``marked`` (the copy naming its
    marker) as soon as the delete answered, and its outcome after; a stop in between leaves it open, since the delete
    may have gone through (D4; the runner settles it: ``settled``)."""
    if copy.verdict != DUE:
        raise ValueError('only a due copy is ever deleted')
    if not copy.key.startswith(copies_prefix(ws)):
        raise objects.ObjectRefused(PROCESSED, OUTSIDE_THE_COPIES)
    if not copy.version_id or copy.version_id == 'null':
        raise objects.ObjectRefused(PROCESSED, COPY_UNVERSIONED)
    current = head_or_none(s3, bucket, copy.key)
    if current is None or str(current.get('VersionId') or '') != copy.version_id:
        return CHANGED
    record(copy, PENDING)  # left pending if the delete raises: it may have gone through (the runner settles it)
    marked = replace(copy, marker=str(s3.delete_object(Bucket=bucket, Key=copy.key).get('VersionId') or ''))
    record(marked, MARKED)  # the marker named before the check, so a stop after it can still take it off
    if _newest_version(s3, bucket, copy.key) != copy.version_id:  # an upload landed since the read: undone
        remove_marker(s3, bucket, ws, copy.key, str(marked.marker))  # the marker alone, so the upload stands
        record(marked, CHANGED)
        return CHANGED
    record(marked, DELETED)
    return DELETED


def remove_marker(s3: Any, bucket: str, ws: str, key: str, marker: str) -> None:
    """Take the delete marker ``marker`` off ``key`` (by its version: the marker alone, never a version of data; one
    of default's copies only, else ObjectRefused ``outside_the_copies``)."""
    if not key.startswith(copies_prefix(ws)):
        raise objects.ObjectRefused(PROCESSED, OUTSIDE_THE_COPIES)
    if not marker or marker == 'null':
        raise objects.ObjectRefused(PROCESSED, COPY_UNVERSIONED)
    s3.delete_object(Bucket=bucket, Key=key, VersionId=marker)


#: An open record left open by the settle: a marker it does not name over a version written since the read, or the
#: version read gone from under a marker over an older one; what it hides cannot be told, so it is never guessed.
UNRESOLVED: Final = 'unresolved'
#: An open record left open because the version read is still current: its delete never took, nothing is hidden.
STILL_CURRENT: Final = 'still_current'
#: The bucket's noncurrent rule (lib/stacks/ingestion-stack.ts ``IMPORT_NONCURRENT_VERSION_DAYS``): an upload left
#: under a marker is a noncurrent version, gone this many days after it became one.
NONCURRENT_DAYS: Final = 7


@dataclass(frozen=True)
class History:
    """One copy's key as its versions read now: the latest entry (``latest``, a version or a delete marker, and which:
    ``latest_is_marker``), its versions of data newest first (``versions``) and its delete markers (``markers``)."""

    key: str
    latest: str | None = None
    latest_is_marker: bool = False
    versions: tuple[str, ...] = ()
    markers: frozenset[str] = frozenset()


def _version_pages(s3: Any, bucket: str, prefix: str, limit: int, max_pages: int) -> Iterator[Mapping[str, Any]]:
    """The listing pages of every version and delete marker under ``prefix``, ``limit`` entries a page, at most
    ``max_pages`` of them (``MorePages`` past that)."""
    request: dict[str, Any] = {'Bucket': bucket, 'Prefix': prefix, 'MaxKeys': limit}
    for _ in range(max_pages):
        page = s3.list_object_versions(**request)
        yield page
        if not page.get('IsTruncated'):
            return
        request.update(KeyMarker=page['NextKeyMarker'], VersionIdMarker=page['NextVersionIdMarker'])
    raise MorePages


class MorePages(Exception):
    """A versions listing past its page cap: the settle waits for a run with more pages."""


def key_names(s3: Any, bucket: str, ws: str, digest_of: Callable[[str], str], wanted: Collection[str], *,
              max_pages: int, limit: int = objects.PAGE_KEYS) -> dict[str, str]:
    """The keys of default's copies whose keyed digest (``digest_of``) is in ``wanted``, by digest, from every page of
    the copies' versions and delete markers (a key whose latest entry is a marker is listed there, never by the walk).
    A read, made before the settle's hold; read only when a record is open, so only after a stop."""
    found: dict[str, str] = {}
    seen: set[str] = set()
    for page in _version_pages(s3, bucket, copies_prefix(ws), limit, max_pages):
        for entry in (*page.get('Versions', []), *page.get('DeleteMarkers', [])):
            key = str(entry['Key'])
            if key not in seen:
                seen.add(key)
                digest = digest_of(key)
                if digest in wanted:
                    found[digest] = key
    return found


def history(s3: Any, bucket: str, ws: str, key: str, *, max_pages: int,
            limit: int = objects.PAGE_KEYS) -> History | None:
    """``key``'s history read now (S3 lists a key's versions newest first and marks its latest entry, version or marker,
    ``IsLatest``), read under the settle's hold; None when the key has no entry left. One of default's copies only."""
    if not key.startswith(copies_prefix(ws)):
        raise objects.ObjectRefused(PROCESSED, OUTSIDE_THE_COPIES)
    latest, latest_is_marker, versions, markers = None, False, [], set()
    for page in _version_pages(s3, bucket, key, limit, max_pages):
        past = False
        for entries, is_marker in ((page.get('Versions', []), False), (page.get('DeleteMarkers', []), True)):
            for entry in entries:
                if entry['Key'] != key:  # a longer key the prefix matches: listed after the key's own entries
                    past = True
                    continue
                (markers.add if is_marker else versions.append)(str(entry['VersionId']))
                if entry.get('IsLatest'):
                    latest, latest_is_marker = str(entry['VersionId']), is_marker
        if past:  # every entry of the key is listed: the longer keys' never read further
            break
    if latest is None and not versions and not markers:
        return None
    return History(key, latest, latest_is_marker, tuple(versions), frozenset(markers))


def settled(version_read: str, marker: str | None, found: History | None) -> tuple[str, bool]:
    """An open record's state by its key's history, and whether its own marker is to be taken off:

    - ``deleted``: a marker is latest over the version read, the newest of the key's data, or the record's own marker
      is there with no data left under it (the version read aged out under it): the delete is confirmed;
    - ``changed``: a version written since the read is above it, and the record's own marker is latest over it (taken
      off: the upload it hid stands again), no longer there (taken off before, by a stop's run or this command), or
      under another marker that is latest (taking it off would bring nothing back);
    - ``not_current``: nothing of the key's is hidden (the key gone, only others' markers left, or a version other than
      the one read current);
    - ``still_current`` (left open): the version read is current: nothing of the key's is hidden, and a walk's delete
      of that version rewrites the same record;
    - ``unresolved`` (left open, never guessed): a marker the record does not name is latest over a version written
      since (a stop before the record named its marker, or another's delete), or the version read is gone from under
      a marker over other versions (whether they are older or later the history cannot tell, and an older version is
      never brought back).
    """
    if found is None:
        return NOT_CURRENT, False
    if not found.versions:
        return (DELETED, False) if marker and marker in found.markers else (NOT_CURRENT, False)
    later = version_read in found.versions and found.versions.index(version_read) > 0
    own_gone = bool(marker) and marker not in found.markers
    if not found.latest_is_marker:
        if found.latest == version_read:
            return STILL_CURRENT, False
        return (CHANGED, False) if later and own_gone else (NOT_CURRENT, False)
    if found.versions[0] == version_read:
        return DELETED, False
    if later and marker:
        return (CHANGED, True) if marker == found.latest else (CHANGED, False)
    return UNRESOLVED, False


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
