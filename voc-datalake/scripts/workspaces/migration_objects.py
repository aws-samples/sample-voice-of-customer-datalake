"""3h-M2g2, the object copy's engine (docs/multi-workspace.md, "What moves: the S3 prefixes"): the raw data bucket's
``raw/`` and ``silver/`` objects copied into ``default``'s ``ws/{d}/raw/`` and ``ws/{d}/silver/``, each at the same key
below default's prefix (shared/retention.py ``migration_copy_key``, the key the erasure's reach of 7.386.00 deletes),
page by page, resumable, checked by digest. migrate_copy.py's ``objects`` step calls it; this module holds the
decisions, the S3 client injected.

- **Only current versions** (``ListObjectsV2``): a noncurrent version or a delete marker stays with the old keys (M1
  counts them per prefix; the cleanup's report lists them). The S3 import originals (``raw/s3_import/``) stay there
  too, counted (``LEFT_BEHIND``: no erasure could delete their copy).
- **A GET, then a PUT with ``If-None-Match: *``**, never a CopyObject: the bucket's policy refuses a CopyObject into
  ``raw/`` and every put there without that condition (``DenyRawWritesWithoutIfNoneMatch``), and ``ws/{ws}/raw/`` and
  ``ws/{ws}/silver/`` are under the same rule. An object over ``SINGLE_PUT_MAX`` goes as a multipart upload, in
  ``PART_SIZE`` parts read in turn (never the whole object in memory; larger parts past ``MAX_PARTS``), completed
  with the same condition; an upload that does not complete is aborted (a run killed outright leaves its open upload
  to the bucket's rule that aborts incomplete uploads, 7 days on, lib/stacks/core-buckets.ts
  ``ABORT_MULTIPART_DAYS``: its parts are no object, and no listing or reader sees them). The caller's hold is renewed right before each write (the put, each part, the
  completion; the step renews it once more before its checkpoint), so a write never starts on a lost hold; what that
  cannot cover is one request that stalls past the lock's hour (the lock's stale rule, as for every holder).
  The GET names the ETag the listing gave (``IfMatch``): an object replaced or removed since stops the step
  (``ObjectChanged``), never a copy of something the page did not list. A HEAD of the copy's key comes first: a copy
  already there is compared, never uploaded again.
- **As it was** (addition 3): its content type, cache control, encoding, disposition and language, its user metadata
  (``connector``, ``connector-version`` and the rest), its tags, and its encryption (the same customer-managed key:
  ``SSEKMSKeyId``, and the bucket key setting); a ``processed/`` copy also carries its source's date,
  ``voc-source-uploaded`` (``source_stamp``, 7.477.00), compared and read back with the rest, and the tag
  ``ARCHIVED_TAG`` (8.00.00, the bucket's Glacier rule; left out of every compare). In the raw bucket the copy wakes
  no ingestion and no extraction: its
  one notification target is the product-doc extractor, on ``projects/`` and on ``ws/`` by upload suffix, and its
  handler takes only ``ws/{ws}/projects/{id}/product_docs/raw/…`` (a full match), so a copied ``.txt`` or ``.md`` under
  ``ws/{d}/raw/`` or ``ws/{d}/silver/`` invokes it and is dropped there. In the S3 import bucket (7.436.00's
  ``processed/``) each copied ``.csv``/``.json``/``.jsonl`` fires the ingestor, which never imports a ``processed/``
  file a trigger names (only a reprocess does, 7.522.00), so a copy's event imports nothing whenever it is handled,
  M3's delta's after default opened included; before that, a workspace that is not active is refused too.
- **Checked by digest**: a SHA-256 of the bytes as read (never S3's composite checksum of a multipart object, which
  is not one) and of the headers above with the tags (``headers_digest``). A new copy is sent with its SHA-256
  (``ChecksumSHA256``, each part's on a multipart upload), so S3 refuses bytes that are not the ones read, and its
  size, headers and tags are read back and compared; reading its bytes back is M3's verify. A key already taken
  (the HEAD, or S3's 412) has its copy read whole and compared, bytes and headers: equal is ``already``; anything
  else stops the step (``ObjectDiffers``), and the object there is never overwritten (the bucket's policy forbids
  it too). Each object's keyed digest (HMAC under the
  migration's data key, migration_copy.py ``keyed_digest``) over its key, bytes digest and headers digest goes into the
  page's digest records, as the rows' do; nothing is printed or logged.
- **The walk** (``next_cursor``): ``raw/`` then ``silver/``, ``PAGE_KEYS`` keys a page, the page ending once it has
  read ``PAGE_BYTES`` (its last object may carry it over), the cursor the last key done (``StartAfter``), kept in the
  step's checkpoint (migration_copy.py
  ``checkpoint_row``: secret, it holds keys).
- **Another bucket's walk** (3g3-c, E2: the engineering workspace bucket's ``ws/default/…`` into ``ws/{d}/…``): the
  same engine, the caller naming its prefixes (``next_cursor``, ``cursor_family``), each copy's key (``copy_object``'s
  ``target``) and, for an object whose readers follow the keys it names, its rewritten bytes (``rewrite``: read
  whole, at most ``SINGLE_PUT_MAX``, and the rewritten bytes hashed, put, compared and read back). The defaults are
  the raw data bucket's.
"""
from __future__ import annotations

import base64
import contextlib
import hashlib
import json
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any, Final
from urllib.parse import urlencode

from shared.ws_repo import has_plain_segments

#: The prefixes the step copies, in the walk's order, each the name of its "family" in the checkpoint and the report.
COPY_PREFIXES: Final[Mapping[str, str]] = {'raw': 'raw/', 'silver': 'silver/'}
#: The keys one listing page reads (ListObjectsV2's own maximum), one page a hold of the migration lock.
PAGE_KEYS: Final = 1000
#: The bytes after which a page ends (its next page starting after the last object it read; that object may carry it
#: over), so an erasure that waits for the lock waits about one such page: a gibibyte and one object more at most.
PAGE_BYTES: Final = 1024 * 1024 * 1024
#: Keys the copy leaves with the deployment's keys, counted, never copied: the S3 import originals (one file holding
#: many people's rows). The worker may never delete under a workspace's ``ws/{ws}/raw/s3_import/``
#: (``DenyWorkspaceImportOriginalDeletes``; shared/retention.py ``copy_kept_by_iam``), so a copy there would outlive a
#: whole-source erasure of ``s3_import`` that deletes the deployment's own. Where they go is the owner's decision
#: (narrow that Deny for default's copy, or keep them at the old keys until the cleanup).
LEFT_BEHIND: Final = ('raw/s3_import/',)
#: An object up to this size is read whole and put once; a larger one goes as a multipart upload.
SINGLE_PUT_MAX: Final = 64 * 1024 * 1024
#: A multipart part (S3's minimum is 5 MiB): an object past ``MAX_PARTS`` of them gets larger parts (``part_size``).
PART_SIZE: Final = 16 * 1024 * 1024
#: The response headers a copy keeps, as GetObject names them; PutObject and CreateMultipartUpload take the same.
KEPT_HEADERS: Final = ('ContentType', 'CacheControl', 'ContentEncoding', 'ContentDisposition', 'ContentLanguage')
#: The encryption a copy keeps: the same server-side encryption, under the same key.
KEPT_ENCRYPTION: Final = ('ServerSideEncryption', 'SSEKMSKeyId', 'BucketKeyEnabled')


class ObjectDiffers(Exception):
    """The key a copy writes holds another object (other bytes, headers or tags): the step stops, named by prefix,
    the object there never overwritten. ``reason``: a fixed code when the difference is known (``copy_unstamped``: a
    copy made before 7.477.00, its source's bytes and headers without the stamp)."""

    def __init__(self, family: str, reason: str | None = None) -> None:
        super().__init__(f'an object under {family}/ differs from the copy already at its key in default: stopped')
        self.family = family
        self.reason = reason


class ObjectChanged(Exception):
    """The object the page listed was replaced or removed before its GET (its ETag no longer matches, or it is gone):
    the step stops, the page redone on the next run."""

    def __init__(self, family: str) -> None:
        super().__init__(f'an object under {family}/ changed after it was listed: stopped')
        self.family = family


class ObjectRefused(ValueError):
    """A listed key the copy cannot place below default's prefix (a ``//``, ``.`` or ``..`` segment), or an object a
    caller's rewrite cannot copy as its readers need it (``reason``, a fixed code: an object too large to rewrite,
    the engineering rules' ``unknown_json_form``): the step stops, named by prefix, never a copy at another key or in
    another form."""

    def __init__(self, family: str, reason: str | None = None) -> None:
        super().__init__(f'an object under {family}/ has a key the copy cannot place: stopped' if reason is None
                         else f'an object under {family}/ cannot be copied ({reason}): stopped')
        self.family = family
        self.reason = reason


#: A rewritten object past ``SINGLE_PUT_MAX``: a rewrite reads the object whole, so a larger one is never rewritten.
TOO_LARGE_TO_REWRITE: Final = 'object_too_large_to_rewrite'


def left_behind(key: str) -> bool:
    """Whether ``key`` is one the copy leaves with the deployment's keys (``LEFT_BEHIND``)."""
    return key.startswith(LEFT_BEHIND)


def copy_key(ws: str, key: str) -> str:
    """The copy's key in default: ``ws/{d}/`` and the key as it is (shared/retention.py ``migration_copy_key``, the
    key an erasure deletes; a folder marker's trailing ``/`` kept). ValueError for a key under neither prefix, or
    with a ``//``, ``.`` or ``..`` segment."""
    return _under_default(ws, key, tuple(COPY_PREFIXES.values()))


def _under_default(ws: str, key: str, prefixes: tuple[str, ...]) -> str:
    if not key.startswith(prefixes):
        raise ValueError(f'only {", ".join(prefixes)} objects are copied by this step')
    if any(part in ('.', '..') for part in key.split('/')) or '//' in key:
        raise ValueError('an object key with a //, . or .. segment is never copied')
    return f'ws/{ws}/{key}'


#: 7.436.00, the ``memory-imports`` step: the raw data bucket's import pages (shared/memory_store.py
#: ``import_object_key``: ``memory-imports/{id}.json``, a workspace's under ``ws/{ws}/``), one family.
MEMORY_IMPORTS_PREFIXES: Final[Mapping[str, str]] = {'memory-imports': 'memory-imports/'}
#: 7.436.00, the ``import-processed`` step: the S3 import bucket's archived files (``processed/<source>/<file>``, put
#: there by hand: api/s3_import_handler.py; a workspace's under ``ws/{ws}/``, its ``_bucket_key``), one family. Every
#: other top-level folder is a source's waiting files, kept where they are (M1's ``import_files_waiting``).
PROCESSED_PREFIXES: Final[Mapping[str, str]] = {'processed': 'processed/'}


def memory_import_key(ws: str, key: str) -> str:
    """An import page's copy in default: ``ws/{d}/memory-imports/{id}.json``, the key default's reader builds from the
    import's id; ValueError for any other key, or one with a ``//``, ``.`` or ``..`` segment."""
    return _under_default(ws, key, tuple(MEMORY_IMPORTS_PREFIXES.values()))


#: Option C (the owner, 12-08 ~14:25): the user metadata each ``processed/`` copy carries, its source's date (the GET's
#: ``LastModified``, ISO 8601 in UTC: the date the source's own 90-day expiration counts from, whoever archived it
#: there), so the cleanup deletes the copy on the source's own date, not the copy's.
SOURCE_UPLOADED: Final = 'voc-source-uploaded'
#: A ``processed`` source whose GET names no date: refused, never copied unstamped.
SOURCE_UNDATED: Final = 'source_undated'
#: A copy there that is its source's bytes and headers without the stamp (made before 7.477.00): stopped by this name,
#: kept, for option C's part 2 to stamp or for the operator, never taken for another object.
COPY_UNSTAMPED: Final = 'copy_unstamped'
#: The families whose copies carry it: only the import bucket's archived files, which the bucket's 90-day rule expires.
STAMPED_FAMILIES: Final = frozenset(PROCESSED_PREFIXES)
#: G223: the tag (value ``true``) each of those copies is put with, which the import bucket's lifecycle rule moves to
#: GLACIER on the root ``processed/``'s day (lib/stacks/ingestion-stack.ts ``IMPORT_ARCHIVED_TAG``: a prefix rule cannot
#: name ``ws/{ws}/processed/``). It is the bucket's own marker, not the source's: left out of every tag set read
#: (``_tags``), so the digests, the compare with a copy there and M3's read-back see the source's tags alone, and a copy
#: made before 8.00.00 without it is still ``already``.
ARCHIVED_TAG: Final = 'voc-import-archived'


def source_stamp(family: str, source: Mapping[str, Any]) -> dict[str, str]:
    """The metadata a copy of ``family`` adds to its source's (``STAMPED_FAMILIES``: its source's upload date, from the
    GET ``source``); nothing for any other family. ObjectRefused when a stamped family's source names no date."""
    if family not in STAMPED_FAMILIES:
        return {}
    uploaded = source.get('LastModified')
    if not isinstance(uploaded, datetime):
        raise ObjectRefused(family, SOURCE_UNDATED)
    return {SOURCE_UPLOADED: uploaded.astimezone(UTC).isoformat()}


def processed_key(ws: str, key: str) -> str:
    """An archived import file's copy in default: ``ws/{d}/processed/<source>/<file>``, where default's import list and
    reprocess read it; ValueError for any other key, or one with a ``//``, ``.`` or ``..`` segment."""
    return _under_default(ws, key, tuple(PROCESSED_PREFIXES.values()))


#: The storage classes whose objects a GET is refused until they are restored (S3's ``InvalidObjectState``): the
#: import bucket's rule moves ``processed/`` to GLACIER after 30 days (lib/stacks/ingestion-stack.ts).
ARCHIVED_CLASSES: Final = frozenset({'GLACIER', 'DEEP_ARCHIVE'})
#: A step's stop when a listed object is archived: named by prefix, before its page writes anything, for the operator
#: to restore the objects (or decide to leave them) first; never copied at another key or in part.
OBJECT_ARCHIVED: Final = 'object_archived'


@dataclass(frozen=True)
class Listed:
    """One object of a listing page: its key, its size, its ETag (the version the copy reads) and its storage class
    (``''`` when the listing gave none: S3 names STANDARD)."""

    key: str
    size: int
    etag: str
    storage: str = ''
    #: An archive-class object whose restore has finished (its GET answers until the restore expires).
    restored: bool = False


#: HEAD's answers for an object no longer there (the import bucket's 90-day expiry runs in the background).
_GONE: Final = frozenset({'404', 'NoSuchKey', 'NotFound'})


def _restored(s3: Any, bucket: str, key: str) -> bool | None:
    """Whether an archived object's restore has finished: its HEAD's ``Restore`` header names
    ``ongoing-request="false"`` (S3's form; absent: never restored, ``"true"``: still restoring); None when the
    object is gone since the listing (expired), so the page leaves it out as if never listed."""
    try:
        head = s3.head_object(Bucket=bucket, Key=key)
    except Exception as error:
        if _error_code(error) in _GONE:
            return None
        raise
    return 'ongoing-request="false"' in str(head.get('Restore', ''))


class ObjectArchived(ObjectRefused):
    """Archived objects the step cannot read (``OBJECT_ARCHIVED``), counted (``count``: the dry run's over the whole
    listing, ``--apply``'s over its page), never named by key."""

    def __init__(self, family: str, count: int) -> None:
        super().__init__(family, OBJECT_ARCHIVED)
        self.count = count


def archived(listed: Listed) -> bool:
    """Whether the listed object is in an archive class and not restored, its GET refused (``ARCHIVED_CLASSES``)."""
    return listed.storage in ARCHIVED_CLASSES and not listed.restored


def listing_page(s3: Any, bucket: str, prefix: str, after: str | None,
                 limit: int = PAGE_KEYS) -> tuple[list[Listed], str | None]:
    """One ListObjectsV2 page of ``prefix``'s current objects after the key ``after``, and the last key listed when
    more follow (None at the prefix's end)."""
    request: dict[str, Any] = {'Bucket': bucket, 'Prefix': prefix, 'MaxKeys': limit}
    if after:
        request['StartAfter'] = after
    response = s3.list_objects_v2(**request)
    found = [Listed(str(entry['Key']), int(entry.get('Size', 0)), str(entry.get('ETag', '')),
                    str(entry.get('StorageClass', '')))
             for entry in response.get('Contents', [])]
    # An archived object stays in its class once restored (readable while the restore lasts): its HEAD says so. Only
    # an archive-class object is asked, so a listing of any other bucket reads nothing more.
    last = found[-1].key if found else None  # the listing's own last key, whatever the HEADs then leave out
    kept: list[Listed] = []
    for entry in found:
        if entry.storage not in ARCHIVED_CLASSES:
            kept.append(entry)
        elif (restored := _restored(s3, bucket, entry.key)) is not None:
            kept.append(replace(entry, restored=restored))
    more = bool(response.get('IsTruncated')) and last is not None
    return kept, last if more else None


def next_cursor(family: str, last: str | None,
                prefixes: Mapping[str, str] = COPY_PREFIXES) -> dict[str, str] | None:
    """The walk's cursor after a page of ``family``: within it (``last``, the page's last key), else the next
    prefix's start (of ``prefixes``, in their order: the raw data bucket's by default), else None (the walk ended)."""
    if last is not None:
        return {'family': family, 'after': last}
    names = list(prefixes)
    following = names.index(family) + 1
    return {'family': names[following]} if following < len(names) else None


def cursor_family(cursor: Mapping[str, Any] | None,
                  prefixes: Mapping[str, str] = COPY_PREFIXES) -> tuple[str, str | None]:
    """The family and the last key copied a cursor names (None: the walk's start). ValueError for a cursor that
    names none of ``prefixes`` (a checkpoint the step did not write)."""
    if not cursor:
        return next(iter(prefixes)), None
    family = cursor.get('family')
    if family not in prefixes:
        raise ValueError("the object copy's checkpoint names no copied prefix")
    after = cursor.get('after')
    return str(family), str(after) if after else None


def _headers(response: Mapping[str, Any]) -> dict[str, Any]:
    """The headers a copy keeps, as an object's GetObject (or HeadObject) answers them, without empty ones."""
    kept = {name: response[name] for name in (*KEPT_HEADERS, *KEPT_ENCRYPTION) if response.get(name) not in (None, '')}
    return {**kept, 'Metadata': dict(response.get('Metadata') or {})}


def headers_digest(headers: Mapping[str, Any], tags: Mapping[str, str]) -> str:
    """SHA-256 of the kept headers and the tags, canonical JSON (sorted keys): equal on both sides of a copy."""
    text = json.dumps({'headers': headers, 'tags': dict(sorted(tags.items()))}, sort_keys=True, separators=(',', ':'),
                      default=str)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _tags(s3: Any, bucket: str, key: str) -> dict[str, str]:
    """``key``'s tags, without the lifecycle marker ``ARCHIVED_TAG``."""
    tag_set = s3.get_object_tagging(Bucket=bucket, Key=key).get('TagSet', [])
    return {str(tag['Key']): str(tag['Value']) for tag in tag_set if str(tag['Key']) != ARCHIVED_TAG}


def _put_arguments(headers: Mapping[str, Any], tags: Mapping[str, str], family: str) -> dict[str, Any]:
    """PutObject's (and CreateMultipartUpload's) arguments for a copy of ``family`` with ``headers`` and ``tags``, and,
    for a stamped family's copy, the lifecycle marker ``ARCHIVED_TAG``."""
    put = {**tags, **({ARCHIVED_TAG: 'true'} if family in STAMPED_FAMILIES else {})}
    return {**headers, **({'Tagging': urlencode(sorted(put.items()))} if put else {})}


def _chunks(body: Any, size: int) -> Iterator[bytes]:
    """``body`` read ``size`` bytes at a time, to its end."""
    while chunk := body.read(size):
        yield chunk


@dataclass(frozen=True)
class Copied:
    """One object's copy: ``copied`` (written now) or ``already`` (an equal copy was there), and its digests."""

    outcome: str
    sha256: str
    headers_sha256: str


COPIED: Final = 'copied'
ALREADY: Final = 'already'
#: A copy already there that differs, taken as the migration's own earlier copy of a source changed since: only for a
#: caller that asks (``changed_ok``: a project's row objects, P2, whose prototype pages are republished at their keys),
#: left as it is for M3's delta, never overwritten.
CHANGED: Final = 'changed'
#: M3's delta pass: the migration's own differing copy put again over itself (``copy_object``'s ``recopy``).
RECOPIED: Final = 'recopied'


def _error_code(error: Exception) -> str | None:
    response = getattr(error, 'response', None) or {}
    code = response.get('Error', {}).get('Code')
    return str(code) if code is not None else None


def _is_precondition_failed(error: Exception) -> bool:
    return _error_code(error) in ('PreconditionFailed', '412')


def _no_renewal() -> None:
    """No hold to renew (a caller outside a step)."""


def _listed_version(s3: Any, bucket: str, family: str, listed: Listed) -> Mapping[str, Any]:
    """The GetObject of the version ``listed`` names (``IfMatch``); ObjectChanged when it was replaced or removed,
    ObjectArchived (one object, never its key) when S3 refuses it as archived (``InvalidObjectState``: a restore that
    expired between the listing's HEAD and this GET), so the step stops by name, for the operator to restore it."""
    try:
        return s3.get_object(Bucket=bucket, Key=listed.key, IfMatch=listed.etag)
    except Exception as error:
        if _error_code(error) in ('PreconditionFailed', '412', 'NoSuchKey', '404'):
            raise ObjectChanged(family) from error
        if _error_code(error) == 'InvalidObjectState':
            raise ObjectArchived(family, 1) from error
        raise


def read_listed(s3: Any, bucket: str, family: str, listed: Listed) -> bytes:
    """The bytes of the version ``listed`` names, read whole (a caller's rewrite checks them before its page writes
    anything): ObjectRefused (``TOO_LARGE_TO_REWRITE``) past ``SINGLE_PUT_MAX``, ObjectChanged when it is gone."""
    if listed.size > SINGLE_PUT_MAX:
        raise ObjectRefused(family, TOO_LARGE_TO_REWRITE)
    body = _listed_version(s3, bucket, family, listed)['Body']
    try:
        return bytes(body.read())
    finally:
        body.close()


def _kept_headers(family: str, source: Mapping[str, Any]) -> dict[str, Any]:
    """The headers a copy of ``family`` holds: its source's (``_headers``) plus exactly the family's stamp
    (``source_stamp``), what is put, digested, compared with a copy there and read back, so a copy without the stamp
    (or with another date) is never the migration's."""
    headers = _headers(source)
    return {**headers, 'Metadata': {**headers['Metadata'], **source_stamp(family, source)}}


def copy_object(s3: Any, bucket: str, ws: str, family: str, listed: Listed,
                renew: Callable[[], None] = _no_renewal, *, target: str | None = None,
                placed: Callable[[str, str], str] | None = None, changed_ok: bool = False,
                rewrite: Callable[[bytes], bytes] | None = None, recopy: bool = False) -> Copied:
    """Copy one listed object into default (the module docstring): the GET of the version listed; a HEAD of its key
    in default, where a copy already there is compared (never uploaded again); else a conditional PUT carrying the
    bytes' SHA-256 (S3 refuses bytes that do not match it), or past ``SINGLE_PUT_MAX`` a conditional multipart upload,
    each part with its SHA-256, ``renew`` called before each write (it raises when the caller's hold is lost, and the
    upload is aborted); a 412 (a copy put between the HEAD and the put) compared too; then the new copy's headers and
    tags read back and compared.

    ``target``: the copy's own key instead of ``copy_key``'s, checked by ``placed`` (ValueError: ObjectRefused); by
    default ``row_target``, which holds it under default's row prefixes (a project's row object, P2); a caller whose
    own rule placed it already names its check (the engineering objects, E2: ``placed_by_caller``, the key below
    default's prefix in the same bucket). ``changed_ok``: a copy there that differs is ``changed`` (``CHANGED``),
    never ObjectDiffers. ``rewrite``: the bytes the copy holds instead of the source's (the engineering objects'
    re-keyed JSON): the object is read whole (past ``SINGLE_PUT_MAX`` it is refused, ``TOO_LARGE_TO_REWRITE``),
    rewritten, and the rewritten bytes are what is hashed, put, compared with a copy already there and read back
    (their size).

    ``recopy``, M3's delta pass only (docs/multi-workspace.md, the cut-over's step 2): a copy there that differs (the
    migration's own copy of a source changed since: nothing else writes a ``migrating`` default) is put again over
    itself with ``If-Match`` on the ETag of the copy compared, the source read again at the version listed, and read
    back (``RECOPIED``); a copy changed between the compare and the put fails the condition and stops
    (ObjectDiffers), never overwritten blind, as does one put there between the HEAD and a new copy's put. Asked
    only for a row's object (migration_row_objects.py): ``raw/``, ``silver/`` and the engineering objects never change
    in place."""
    try:
        target = copy_key(ws, listed.key) if target is None else (placed or row_target)(ws, target)
    except ValueError as error:
        raise ObjectRefused(family) from error
    if rewrite is not None and listed.size > SINGLE_PUT_MAX:
        raise ObjectRefused(family, TOO_LARGE_TO_REWRITE)
    source = _listed_version(s3, bucket, family, listed)
    try:
        headers, tags = _kept_headers(family, source), _tags(s3, bucket, listed.key)
    except BaseException:
        source['Body'].close()  # a refusal (``source_undated``) or a fault before the body is read: no open GET
        raise
    header_sha = headers_digest(headers, tags)
    body, size = source['Body'], int(source.get('ContentLength', listed.size))
    etag: str | None = None  # the differing copy's, when it is put again (``recopy``)
    digest = _Hashed()
    try:
        data: bytes | None = None
        if rewrite is not None:  # its size checked against the listing's above; IfMatch reads that same version
            data = rewrite(_whole(body.read(), size, family))
            size = len(data)
        if object_exists(s3, bucket, target):
            source_sha = hashlib.sha256(data).hexdigest() if data is not None else _read_digest(body).hexdigest()
            unstamped = headers_digest(_headers(source), tags) if family in STAMPED_FAMILIES else None
            found, etag = _compare_there(s3, bucket, target, family, source_sha, header_sha,
                                         changed_ok=changed_ok or recopy, unstamped_sha=unstamped)
            if not (recopy and found.outcome == CHANGED):
                return found
        else:
            try:
                _write(s3, (bucket, target, family), body, size, data, (headers, tags), renew, digest,
                       {'IfNoneMatch': '*'})
            except Exception as error:
                # A 412 answers the single put or the completion, each after the whole body was read and hashed: only
                # then is the copy there compared (any other 412, or one before the whole body, is raised as it is).
                if not _is_precondition_failed(error) or digest.length != size:
                    raise
                # A copy put between the HEAD and this put: in M3's delta never taken for the source (``recopy``).
                return _compared(s3, bucket, target, family, digest.hexdigest(), header_sha,
                                 changed_ok=changed_ok and not recopy)
    finally:
        body.close()
    if etag is not None:
        return _recopied(s3, (bucket, target, family), listed, data, size, (headers, tags, header_sha), renew, etag)
    _read_back(s3, bucket, target, family, header_sha, size)
    return Copied(COPIED, digest.hexdigest(), header_sha)


def _write(s3: Any, where: tuple[str, str, str], body: Any, size: int, data: bytes | None,
           kept: tuple[Mapping[str, Any], Mapping[str, str]], renew: Callable[[], None], digest: Any,
           condition: Mapping[str, str]) -> None:
    """The copy's bytes written at ``where`` (bucket, key, family) under ``condition`` (``If-None-Match: *`` for a new
    copy, ``If-Match`` on the copy's ETag for one put again), with the source's ``kept`` headers and tags: one PUT
    carrying the bytes' SHA-256 (a rewritten body whatever it grew to, else up to ``SINGLE_PUT_MAX``), or a multipart
    upload; ``renew`` called before each write and ``digest`` fed as they go."""
    bucket, target, family = where
    arguments = _put_arguments(*kept, family)
    if data is not None or size <= SINGLE_PUT_MAX:
        if data is None:
            data = _whole(body.read(), size, family)
        digest.update(data)
        renew()  # the hold still the caller's, right before the write
        s3.put_object(Bucket=bucket, Key=target, Body=data, ChecksumAlgorithm='SHA256',
                      ChecksumSHA256=_b64_sha256(data), **condition, **arguments)
    else:
        _multipart(s3, bucket, target, _chunks(body, part_size(size)), digest, arguments, renew, condition)


def _recopied(s3: Any, where: tuple[str, str, str], listed: Listed, data: bytes | None, size: int,
              source: tuple[Mapping[str, Any], Mapping[str, str], str], renew: Callable[[], None],
              etag: str) -> Copied:
    """The source put again over the migration's own differing copy (``copy_object``'s ``recopy``): its bytes
    (``data``, a rewritten body, or read again at the version listed), only if the copy is still the one compared
    (``If-Match: etag``; a 412 is ObjectDiffers), then read back."""
    bucket, target, family = where
    headers, tags, header_sha = source
    again = None if data is not None else _listed_version(s3, bucket, family, listed)['Body']
    digest = _Hashed()
    try:
        _write(s3, where, again, size, data, (headers, tags), renew, digest, {'IfMatch': etag})
    except Exception as error:
        if _is_precondition_failed(error):
            raise ObjectDiffers(family) from error
        raise
    finally:
        if again is not None:
            again.close()
    _read_back(s3, bucket, target, family, header_sha, size)
    return Copied(RECOPIED, digest.hexdigest(), header_sha)


class _Hashed:
    """A SHA-256 of the bytes read so far, and how many there were."""

    def __init__(self) -> None:
        self._sha, self.length = hashlib.sha256(), 0

    def update(self, data: bytes) -> None:
        self._sha.update(data)
        self.length += len(data)

    def hexdigest(self) -> str:
        return self._sha.hexdigest()


def _b64_sha256(data: bytes) -> str:
    """The SHA-256 of ``data`` as S3's ``ChecksumSHA256`` header takes it (base64)."""
    return base64.b64encode(hashlib.sha256(data).digest()).decode('ascii')


def _whole(data: bytes, size: int, family: str) -> bytes:
    """``data``, a single put's whole read of its object of ``size`` bytes; ObjectChanged for a read that ended early
    (never a part put: the version listed, a rerun reads it again)."""
    if len(data) != size:
        raise ObjectChanged(family)
    return data


def object_exists(s3: Any, bucket: str, key: str) -> bool:
    """Whether a current object is at ``key`` (HeadObject; a 404 is none, any other error raised)."""
    try:
        s3.head_object(Bucket=bucket, Key=key)
    except Exception as error:
        if _error_code(error) in ('404', 'NoSuchKey', 'NotFound'):
            return False
        raise
    return True


def copy_matches(s3: Any, bucket: str, family: str, key: str, target: str) -> None:
    """Check that the copy already at ``target`` is the deployment's object at ``key`` as the copy's read-back checks a
    new one: its size, kept headers and tags (ObjectDiffers when not; ObjectChanged when the deployment's object is
    gone). Its bytes are M3's verify to read back, as for a new copy."""
    try:
        source = s3.head_object(Bucket=bucket, Key=key)
    except Exception as error:
        if _error_code(error) in ('404', 'NoSuchKey', 'NotFound'):
            raise ObjectChanged(family) from error
        raise
    header_sha = headers_digest(_kept_headers(family, source), _tags(s3, bucket, key))
    _read_back(s3, bucket, target, family, header_sha, int(source.get('ContentLength', -1)))


def listed_object(s3: Any, bucket: str, key: str) -> Listed | None:
    """The current object at ``key`` as a listing names it (its size and ETag, the version a copy then reads), or
    None when none is there (HeadObject; a 404 is none, any other error raised)."""
    try:
        head = s3.head_object(Bucket=bucket, Key=key)
    except Exception as error:
        if _error_code(error) in ('404', 'NoSuchKey', 'NotFound'):
            return None
        raise
    return Listed(key, int(head.get('ContentLength', 0)), str(head.get('ETag', '')))


def _read_back(s3: Any, bucket: str, target: str, family: str, header_sha: str, size: int) -> None:
    """The new copy's size, kept headers and tags as S3 now holds them, compared with the source's (ObjectDiffers
    when they are not equal: the step stops)."""
    there = s3.head_object(Bucket=bucket, Key=target)
    if int(there.get('ContentLength', -1)) != size or headers_digest(_headers(there), _tags(s3, bucket, target)) != (
            header_sha):
        raise ObjectDiffers(family)


#: S3's most parts in one multipart upload.
MAX_PARTS: Final = 10_000
_MIB: Final = 1024 * 1024


def part_size(size: int) -> int:
    """The part size for an object of ``size`` bytes: ``PART_SIZE``, or more (whole MiB) when it would take more
    than ``MAX_PARTS`` parts."""
    needed = -(-size // MAX_PARTS)
    return max(PART_SIZE, -(-needed // _MIB) * _MIB)


def _read_digest(body: Any) -> Any:
    digest = hashlib.sha256()
    for chunk in _chunks(body, PART_SIZE):
        digest.update(chunk)
    return digest


def _multipart(s3: Any, bucket: str, key: str, chunks: Iterator[bytes], digest: Any, arguments: Mapping[str, Any],
               renew: Callable[[], None], condition: Mapping[str, str] | None = None) -> None:
    """A multipart upload of ``chunks`` (each hashed into ``digest`` as it goes, each part sent with its own SHA-256,
    ``renew`` called before each part and before the completion), completed under ``condition`` (``If-None-Match: *``
    by default; ``If-Match`` on the copy for one put again); aborted when
    anything fails, the
    completion's 412 and a lost hold included, and the first error raised (an abort that fails too is left to the
    bucket's rule that aborts incomplete uploads)."""
    upload = s3.create_multipart_upload(Bucket=bucket, Key=key, ChecksumAlgorithm='SHA256', **arguments)['UploadId']
    try:
        parts = []
        for number, chunk in enumerate(chunks, start=1):
            digest.update(chunk)
            checksum = _b64_sha256(chunk)
            renew()
            answer = s3.upload_part(Bucket=bucket, Key=key, UploadId=upload, PartNumber=number, Body=chunk,
                                    ChecksumAlgorithm='SHA256', ChecksumSHA256=checksum)
            parts.append({'ETag': answer['ETag'], 'PartNumber': number, 'ChecksumSHA256': checksum})
        renew()  # right before the completion, the write that makes the copy
        s3.complete_multipart_upload(Bucket=bucket, Key=key, UploadId=upload, MultipartUpload={'Parts': parts},
                                     **(condition or {'IfNoneMatch': '*'}))
    except BaseException:
        with contextlib.suppress(Exception):
            s3.abort_multipart_upload(Bucket=bucket, Key=key, UploadId=upload)
        raise


def _compared(s3: Any, bucket: str, target: str, family: str, source_sha: str, header_sha: str, *,
              changed_ok: bool = False) -> Copied:
    """The copy already at ``target`` read whole and compared with the source (its bytes' and headers' digests):
    ``already`` when equal, else ObjectDiffers; or, with ``changed_ok``, ``changed`` with the digests of the copy
    default holds (as a row's ``changed`` is digested: M3's verify reads default back, its delta the source)."""
    return _compare_there(s3, bucket, target, family, source_sha, header_sha, changed_ok=changed_ok)[0]


def _compare_there(s3: Any, bucket: str, target: str, family: str, source_sha: str, header_sha: str, *,
                   changed_ok: bool = False, unstamped_sha: str | None = None) -> tuple[Copied, str]:
    """``_compared``, and the ETag of the copy it read (what a put again over it names in ``If-Match``). A stamped
    family's copy that is its source's bytes and ``unstamped_sha`` headers (the source's without the stamp) differs as
    ``copy_unstamped``."""
    there = s3.get_object(Bucket=bucket, Key=target)
    try:
        there_sha = _read_digest(there['Body']).hexdigest()
    finally:
        there['Body'].close()
    etag = str(there.get('ETag', ''))
    there_headers = headers_digest(_headers(there), _tags(s3, bucket, target))
    if there_sha != source_sha or there_headers != header_sha:
        if not changed_ok:
            unstamped = there_sha == source_sha and unstamped_sha is not None and there_headers == unstamped_sha
            raise ObjectDiffers(family, COPY_UNSTAMPED if unstamped else None)
        return Copied(CHANGED, there_sha, there_headers), etag
    return Copied(ALREADY, there_sha, header_sha), etag


#: The prefixes a row object's copy may sit under, below default's own (P2's avatars, product documents and
#: prototype pages; P4's library items' files): never ``raw/`` or ``silver/`` (the prefix walk's, ``raw/s3_import/``
#: among them, where no delete reaches) nor any other.
ROW_PREFIXES: Final = ('avatars/', 'projects/', 'prototypes/', 'library/')


def row_target(ws: str, key: str) -> str:
    """A row object's copy key as its caller gives it (P2: default's prefix and the deployment's key), held under
    default's prefix and one of ``ROW_PREFIXES``, every segment a name (shared/ws_repo.py ``has_plain_segments``: none
    empty, ``.`` or ``..``); ValueError otherwise, so no caller writes another workspace's keys, outside default's
    row prefixes, or at a key that names another place than it reads."""
    prefix = f'ws/{ws}/'
    rest = key[len(prefix):] if key.startswith(prefix) else ''
    if not rest.startswith(ROW_PREFIXES) or not has_plain_segments(rest):
        raise ValueError("a row object's copy is under default's own row prefixes, its segments plain")
    return key


def placed_by_caller(_ws: str, key: str) -> str:
    """A copy key the caller's own rule placed and checked before (E2: migrate_copy.py ``_engineering_target``,
    migration_engineering_objects.py ``moved_key``), taken as it is."""
    return key


@dataclass(frozen=True)
class ReadBack:
    """One copy read whole as M3's verify reads it back (``read_back_copy``): its bytes' SHA-256 (as read, streamed
    ``PART_SIZE`` at a time, never whole in memory), its headers' and tags' digest (``headers_digest`` of ``_headers``:
    the copy's read-back rule) and its user metadata (a processed copy's stamp)."""

    sha256: str
    headers_sha256: str
    metadata: Mapping[str, str]


def read_back_copy(s3: Any, bucket: str, key: str) -> ReadBack | None:
    """The copy at ``key`` read back whole (a GET of its current version, then its tags), None when it is gone (a 404
    of either read: one gone between the two is gone too); any other error raised."""
    gone = ('404', 'NoSuchKey', 'NotFound')
    try:
        there = s3.get_object(Bucket=bucket, Key=key)
    except Exception as error:
        if _error_code(error) in gone:
            return None
        raise
    digest = _Hashed()
    try:
        for chunk in _chunks(there['Body'], PART_SIZE):
            digest.update(chunk)
    finally:
        there['Body'].close()
    headers = _headers(there)
    try:
        tags = _tags(s3, bucket, key)
    except Exception as error:
        if _error_code(error) in gone:
            return None
        raise
    return ReadBack(digest.hexdigest(), headers_digest(headers, tags), dict(headers['Metadata']))


def object_record(key: str, copied: Copied) -> str:
    """The canonical text an object's keyed digest is taken over: its key and its two digests (no content)."""
    return json.dumps({'key': key, 'sha256': copied.sha256, 'headers': copied.headers_sha256}, sort_keys=True,
                      separators=(',', ':'))
