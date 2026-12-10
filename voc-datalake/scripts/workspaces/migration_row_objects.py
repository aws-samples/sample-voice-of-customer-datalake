"""3h-M2, the voc-projects wave, P2 (docs/multi-workspace.md, "What moves" and its S3 table): the objects a project's
rows name, copied under default's ``ws/{d}/`` prefix before the rows that name them, and those rows rewritten to name
the copies. The step is scripts/workspaces/migrate_copy.py's ``projects`` (and ``company-personas``, the company
persona library's: the same avatar rules, its rows a fixed container's); this module holds the rules, and each object
is copied by M2g2's engine (migration_objects.py ``copy_object``, given the move's own target), the S3 client
injected.

- **Which objects** (``moves_of``), all in the raw data bucket:
  - a persona's ``avatar_url``, an ``s3://{raw}/avatars/…`` URI (shared/avatar.py);
  - a product document's ``s3_raw_key`` and ``s3_extracted_key``, bare keys under its own project's
    ``projects/{id}/product_docs/`` (shared/product_sources.py);
  - an S3-backed prototype's page, ``prototypes/{project}/{document_id}.html`` (shared/prototypes.py
    ``prototype_s3_key``: built from the row's ids, none stored), for a ``document_type`` ``prototype`` row of a
    project's own partition (``has_page``: the oldest keep their HTML inline in ``content`` and have none; a series'
    bookkeeping rows in its versions partition carry the same type and are none). A draft's page is not one: only
    voc-jobs' job rows name drafts, and those expire, never copied.
  A reference the copy cannot follow refuses (``object_elsewhere``): another bucket, another project's folder, a key
  that is not plain (the readers' rule, ``_plain``), a prototype's id not shaped like one.
- **The rows rewritten** (``rewritten``): the same keys under ``ws/{d}/`` (a legacy flat avatar into its persona's
  folder, ``avatar_target``, where a workspace's deletes list it), and every prototype row (an inline one too) without
  ``prototype_etag``, ``prototype_version_id`` and ``prototype_url`` (the deployment's object's ETag, version and an
  old unsigned URL: the API signs its own on each read, shared/prototype_versions.py, and the copy has its own;
  ``dropped_attributes``). The generator reads only whether a URL is there, to take a revision's base from its page:
  a page-backed row whose only sign of that was the URL gets ``prototype_format: 'html'`` instead.
  Deterministic, so a rerun's copy compares equal. Only each object's current version is copied, the design's rule:
  its noncurrent versions stay with the deployment's keys, for the cleanup's report.
- **The copy** (``copy_row_object``): the object at the move's source as it is now (a HEAD: its size and ETag), then
  M2g2's engine (the GET of that version, a PUT or a multipart upload with ``If-None-Match: *`` and each part's
  SHA-256, its headers, user metadata, tags and encryption kept, the copy's size, headers and tags read back) to the
  move's own target (``target``). A copy already there is compared: equal is ``already``; otherwise it is the
  migration's own copy of a source changed since (nothing else writes under a ``migrating`` default's prefix; a
  prototype's page is republished at its key), counted ``changed`` and left for M3's delta, never overwritten
  (``changed_ok``). A source gone from the deployment is counted ``missing`` (or ``removed``, an earlier copy at its
  key), by a keyed digest of its copy's key. Each copy's digest is keyed with the migration's data key over the
  engine's record of it (``object_record``: its key and its bytes' and headers' digests), as the ``objects`` step's.
- **The extractor:** a copied product-document upload under ``ws/`` fires it, and it writes nothing while default is
  ``migrating`` (product_doc_extractor ``_require_admitted``); M1 refuses while any document is pending or extracting.
- **The erasure** (TENETS.md D5): the deployment's erasure by email walks every workspace the platform lists, default
  too while it is ``migrating`` (jobs/retention/workspaces.py), through its registry and its own keys: a product
  document's text at its copy (shared/project_keys.py ``product_docs_prefix`` in default's scope) is reached as the
  deployment's is. No erasure reads an avatar or a prototype's page, in either scope. The gap, named in TENETS.md D5's
  row: a copy no row of default's names yet (a page stopped between its objects and its rows) is not listed by that
  walk until the rerun writes its row.
"""
from __future__ import annotations

import json
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*, as migration_copy.py puts it

import migration_copy as copier
import migration_objects as engine  # this folder too: M2g2's object copy
from botocore.exceptions import ClientError

from shared import s3_versions
from shared.avatar import AVATAR_OWNER_METADATA_KEY
from shared.product_sources import product_doc_extracted_key, product_doc_raw_key, product_doc_source_key
from shared.project_keys import PRODUCT_DOC_SK_PREFIX, PROJECT_PREFIX
from shared.project_keys import PROTOTYPE_SK_PREFIX as PROTOTYPE_ROW_PREFIX
from shared.prototype_pins import PIN_FORM_FIELD, form_id_of
from shared.prototypes import prototype_s3_key
from shared.row_ids import LONG_OPAQUE_ID_RE
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import has_plain_segments

FAMILY: Final = 'projects'
PROTOTYPE_SK_PREFIX: Final = PROTOTYPE_ROW_PREFIX
PROTOTYPE_TYPE: Final = 'prototype'
AVATAR_ATTRIBUTE: Final = 'avatar_url'
#: A persona's row in its project's partition (``PERSONA#{id}``).
PERSONA_SK_PREFIX: Final = 'PERSONA#'
AVATAR_PREFIX: Final = 'avatars/'
#: A product document's two keys (bare), each under its own project's ``projects/{id}/product_docs/``.
DOCUMENT_KEY_ATTRIBUTES: Final = ('s3_raw_key', 's3_extracted_key')
#: A prototype row's attributes about the deployment's object, never the copy's (the API signs its own URL on each
#: read; only the generator reads whether a URL is there, which ``rewritten`` keeps as the format).
PROTOTYPE_URL: Final = 'prototype_url'
PROTOTYPE_OBJECT_ATTRIBUTES: Final = ('prototype_etag', 'prototype_version_id', PROTOTYPE_URL)
PROTOTYPE_FORMAT: Final = 'prototype_format'
HTML_FORMAT: Final = 'html'
S3_URI_PREFIX: Final = 's3://'
OBJECT_ELSEWHERE: Final = 'object_elsewhere'
#: The characters no plain key holds (shared/avatar.py ``_NOT_IN_A_KEY``).
NOT_IN_A_KEY: Final = frozenset('%\\?')
COPIED: Final = engine.COPIED
ALREADY: Final = engine.ALREADY
#: The migration's own earlier copy of a source changed since (a page redone after a stop): left for M3's delta.
CHANGED: Final = engine.CHANGED
#: M3's delta pass: that copy put again over itself (``copy_row_object``'s ``recopy``).
RECOPIED: Final = engine.RECOPIED
MISSING: Final = 'missing'
#: A source gone from the deployment whose earlier copy the migration made is still at its key: left for M3's delta.
REMOVED: Final = 'removed'


class Refused(copier.ItemRefused):
    """An object the projects step will not copy: the engine's ItemRefused for the family, with its ``reason``."""

    def __init__(self, reason: str) -> None:
        super().__init__(FAMILY, reason)


@dataclass(frozen=True)
class Move:
    """One object: its key in the deployment, its copy's under default's prefix, and the family whose rows name it
    (what a stop of its copy reports: ``projects``, P4's ``library``)."""

    source: str
    target: str
    family: str = FAMILY
    #: Whether the copy's delete first refuses while a version of ``source`` stands (``source_still_there``):
    #: an object whose row's delete removes it first (the library's). A persona's avatars go after its row, best
    #: effort, and its copies are known by their owner stamp instead (``persona_avatar_copies``), so not theirs.
    check_source: bool = True


def _ws_key(ws: str, key: str) -> str:
    return f'ws/{ws}/{key}'


def _project_of_pk(pk: object) -> str | None:
    """The project a source partition is (``PROJECT#{id}``), else None (its versions, threads, registries)."""
    text = str(pk)
    rest = text[len(PROJECT_PREFIX):] if text.startswith(PROJECT_PREFIX) else ''
    return rest if rest and '#' not in rest else None


def _plain(key: str) -> bool:
    """Whether ``key`` names only what it reads, the rule of the readers it will meet (shared/avatar.py
    ``is_plain_key``: shared/ws_repo.py ``has_plain_segments`` and none of ``%``, ``\\``, ``?``)."""
    return has_plain_segments(key) and not NOT_IN_A_KEY.intersection(key)


def is_prototype(item: Mapping[str, Any], pk: object | None = None) -> bool:
    """Whether a row is a prototype document of a project's, as the app reads one (api/projects.py ``_is_prototype``,
    shared/document_versions.py ``managed_document_type``): ``document_type`` ``prototype``, or a legacy row's
    ``PROTOTYPE#`` sort key (legacy rows carry no type), in its ``PROJECT#{id}`` partition. A prototype series'
    bookkeeping rows in its versions partition (its counter, allocations, legacy assignments) carry the same type and
    are none. ``pk``: the source partition when ``item`` is a copy (its own ``pk`` is default's)."""
    partition = item.get('pk') if pk is None else pk
    typed = item.get('document_type') == PROTOTYPE_TYPE or str(item.get('sk', '')).startswith(PROTOTYPE_SK_PREFIX)
    return typed and _project_of_pk(partition) is not None


def dropped_attributes(item: Mapping[str, Any], pk: object | None = None) -> tuple[str, ...]:
    """The attributes the copy drops from a row (every prototype row's ``PROTOTYPE_OBJECT_ATTRIBUTES``, inline ones'
    too: they name the deployment's object; ``rewritten`` keeps the generator's one read of the URL as the format),
    the one list ``rewritten`` drops and migration_projects.py ``check_objects`` lets pass."""
    return PROTOTYPE_OBJECT_ATTRIBUTES if is_prototype(item, pk) else ()


def has_page(item: Mapping[str, Any], pk: object | None = None) -> bool:
    """Whether a prototype row has a page object: an S3-backed one, with its ``document_id``; the oldest kept their
    HTML inline in ``content`` and have none (api/projects.py ``_with_signed_prototype_url``: ``content`` is the
    discriminator)."""
    return is_prototype(item, pk) and bool(item.get('document_id')) and not item.get('content')


def avatar_target(key: str) -> str:
    """Where an avatar's copy goes under ``avatars/`` (default's prefix added by the caller): its own path, but a
    legacy flat ``avatars/{persona}.{ext}`` goes into the persona's folder (``avatars/{persona}/{persona}.{ext}``),
    where a workspace's persona and project deletes list a persona's avatars (shared/avatar.py ``avatar_object_keys``
    reads no flat key in a workspace)."""
    rest = key[len(AVATAR_PREFIX):]
    if '/' in rest:
        return key
    persona = rest.rsplit('.', 1)[0]
    return f'{AVATAR_PREFIX}{persona}/{rest}'


def _own_avatar_target(item: Mapping[str, Any], key: str) -> str:
    """``avatar_target`` of a persona row's avatar, Refused (``object_elsewhere``) unless the row is a persona
    (``PERSONA#{id}``) and the copy lands in that persona's own folder (``avatars/{id}/``): a legacy flat key of
    another persona's, or a key in another persona's folder, would be a copy that persona's delete removes, or two
    personas' copies at one key. Every writer puts a persona's avatar in its own folder (shared/avatar.py
    ``avatar_object_key``, shared/persona_copy.py)."""
    sk = str(item.get('sk', ''))
    persona = sk.removeprefix(PERSONA_SK_PREFIX)
    target = avatar_target(key)
    if persona == sk or not LONG_OPAQUE_ID_RE.fullmatch(persona) or not target.startswith(
            f'{AVATAR_PREFIX}{persona}/'):
        raise Refused(OBJECT_ELSEWHERE)
    return target  # plain: the key was (``_avatar_key``), and a flat one's folder is the persona's id


def _own_document_key(item: Mapping[str, Any], project: str, name: str, key: str) -> bool:
    """Whether a product document's stored key is exactly one of the keys its readers build from its ids
    (shared/product_sources.py): ``s3_raw_key`` its raw or source key with an extension of its own, ``s3_extracted_key``
    its extracted key, on its own ``PRODUCT_DOC#{doc}`` row. Any other names an object the readers never ask for."""
    sk = str(item.get('sk', ''))
    document = sk.removeprefix(PRODUCT_DOC_SK_PREFIX)
    if sk == document or not LONG_OPAQUE_ID_RE.fullmatch(document) or not _plain(key):
        return False
    if name == 's3_extracted_key':
        return key == product_doc_extracted_key(project, document, workspace=None)  # deployment: the source's key
    stem, _, ext = key.rpartition('.')
    if not ext or not ext.isalnum() or not stem:
        return False
    return key in (product_doc_raw_key(project, document, ext, workspace=None),  # deployment: the source's keys
                   product_doc_source_key(project, document, ext, workspace=None))  # deployment: the source's keys


def _avatar_key(uri: object, bucket: str) -> str | None:
    """The key of an avatar URI in the raw bucket; None for no avatar, or for one that names no object of the
    bucket's (a URL someone typed: the readers answer any non-``s3://`` value as none, so it is copied as it is);
    Refused (``object_elsewhere``) for any other value (another bucket, another prefix, a key that is not plain)."""
    if uri is None or uri == '' or (isinstance(uri, str) and not uri.startswith(S3_URI_PREFIX)):
        return None
    prefix = f'{S3_URI_PREFIX}{bucket}/{AVATAR_PREFIX}'
    if not isinstance(uri, str) or not uri.startswith(prefix) or len(uri) == len(prefix):
        raise Refused(OBJECT_ELSEWHERE)
    key = uri[len(f'{S3_URI_PREFIX}{bucket}/'):]
    if not _plain(key):
        raise Refused(OBJECT_ELSEWHERE)
    return key


def moves_of(item: Mapping[str, Any], ws: str, bucket: str) -> list[Move]:
    """The objects a source row of the family names, each with its copy's key (none for most rows). Refused
    (``object_elsewhere``) for a reference the copy cannot follow: another bucket, another project's folder, a key
    that is not plain, a prototype's id not shaped like one."""
    project = _project_of_pk(item.get('pk'))
    moves: list[Move] = []
    avatar = item.get(AVATAR_ATTRIBUTE)
    if avatar not in (None, ''):
        if project is None:
            raise Refused(OBJECT_ELSEWHERE)
        key = _avatar_key(avatar, bucket)
        if key is not None:
            moves.append(Move(key, _ws_key(ws, _own_avatar_target(item, key))))
    for name in DOCUMENT_KEY_ATTRIBUTES:
        key = item.get(name)
        if key in (None, ''):
            continue
        if project is None or not isinstance(key, str) or not _own_document_key(item, project, name, key):
            raise Refused(OBJECT_ELSEWHERE)
        moves.append(Move(key, _ws_key(ws, key)))
    if project is not None and has_page(item):
        document = item['document_id']
        if not isinstance(document, str) or not LONG_OPAQUE_ID_RE.fullmatch(document):
            raise Refused(OBJECT_ELSEWHERE)
        key = prototype_s3_key(project, document, workspace=None)  # deployment: the source's page
        moves.append(Move(key, _ws_key(ws, key)))
    return moves


def rewritten(item: dict[str, Any]) -> dict[str, Any]:
    """A copied row (the keys' rewrite done) naming default's copies of its objects: an avatar URI and a product
    document's keys under ``ws/{d}/``, a prototype row without the deployment object's attributes. Every other row as
    it is."""
    ws = str(item['pk']).split('#', 2)[1]
    source_pk = item[copier.MIGRATED_FROM]['pk']
    changed = dict(item)
    avatar = item.get(AVATAR_ATTRIBUTE)
    if isinstance(avatar, str) and avatar.startswith(S3_URI_PREFIX):
        bucket, _, key = avatar[len(S3_URI_PREFIX):].partition('/')
        changed[AVATAR_ATTRIBUTE] = f'{S3_URI_PREFIX}{bucket}/{_ws_key(ws, avatar_target(key))}'
    for name in DOCUMENT_KEY_ATTRIBUTES:
        key = item.get(name)
        if isinstance(key, str) and key:
            changed[name] = _ws_key(ws, key)
    for name in dropped_attributes(item, source_pk):
        changed.pop(name, None)
    if is_prototype(item, source_pk) and str(item.get('sk', '')).startswith(PROTOTYPE_SK_PREFIX) \
            and item.get('document_id'):
        # A version made before 3h-S7's store names no pin form (the deployment reads it by its formula); in default a
        # version without one is refused its testers' card (project_validation_routes.py ``save_validation_form``).
        # The forms step copies the form under the formula's id: the copy names it. ``form_id_of`` gives a version
        # already naming a valid form that form, unchanged, and every other one the formula's.
        changed[PIN_FORM_FIELD] = form_id_of(item)
    if has_page(item, source_pk) and item.get(PROTOTYPE_URL) and item.get(PROTOTYPE_FORMAT) != HTML_FORMAT:
        # The generator reads a revision's base from its page on the format or the URL (document_generator/handler.py
        # ``_prior_prototype_html``), else from ``content``: the URL dropped, the format keeps that decision (the
        # page is HTML, always ``….html``; a JSON spec was only ever inline).
        changed[PROTOTYPE_FORMAT] = HTML_FORMAT
    return changed


def missing_digest(data_key: bytes, move: Move, kind: str = MISSING) -> str:
    """A missing object's keyed digest: HMAC-SHA-256 under the migration's data key of the key it was copied to, so
    M3's verify can tell an object the deployment no longer held from a copy lost since, without the key stored; a
    ``removed`` one's of its own kind (``{"removed": key}``), so the verify tells it, an earlier copy left at its key,
    from one never copied."""
    return copier.keyed_digest(data_key, json.dumps({kind: move.target}, separators=(',', ':')))


def copy_row_object(s3: Any, bucket: str, ws: str, move: Move, data_key: bytes,
                    renew: Callable[[], None], *, recopy: bool = False) -> tuple[str, str]:
    """Copy one row's object (the module docstring): ``copied``, ``already``, ``changed`` (the migration's own earlier
    copy of a source changed since, left for M3's delta), or the source gone (``missing``; ``removed`` when an earlier
    copy is at its key), with its keyed digest (a missing one's: ``missing_digest``). The engine's own stops pass
    through: ObjectChanged (the source replaced between its HEAD and its GET: rerun), ObjectRefused (a target outside
    default's prefix), ObjectDiffers (a new copy read back unlike its source, or with ``recopy`` a copy changed since
    it was compared). ``recopy``, M3's delta pass: a changed copy is put again over itself (``recopied``, the engine's
    ``If-Match`` on the copy compared) instead of left ``changed``; a row object is never under ``raw/``."""
    listed = engine.listed_object(s3, bucket, move.source)
    if listed is None:
        there = engine.object_exists(s3, bucket, move.target)
        outcome = REMOVED if there else MISSING
        return outcome, missing_digest(data_key, move, outcome)
    copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target, changed_ok=True,
                                recopy=recopy)
    return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))


#: A row object's copy's delete in M3's delta (7.524.00), recorded by the caller: ``pending`` before the delete,
#: ``deleted`` once no version of the copy is left. ``absent``: no version at the key (its source missing when M2 ran,
#: or an earlier run's delete done), nothing deleted.
COPY_PENDING: Final = 'pending'
COPY_DELETED: Final = 'deleted'
COPY_ABSENT: Final = 'absent'
#: A target that is not exactly its source's key under default's prefix (``ws/{ws}/{source}``, plain segments, a
#: workspace's id): never deleted, as the delete cannot be undone.
OUTSIDE_DEFAULT: Final = 'outside_default'
#: A version of the copy's source still stands: the copy is never deleted (its row gone is no proof the object is).
SOURCE_STILL_THERE: Final = 'source_still_there'
#: S3 refused a version of the copy (a missing permission): the record stays ``pending``, the operator acts.
COPY_DELETE_REFUSED: Final = 'copy_delete_refused'


def delete_row_copy(s3: Any, bucket: str, ws: str, move: Move, record: Callable[[str], None]) -> str:
    """Delete default's copy of one row object for good: every version and delete marker of the one key
    ``move.target``, exactly ``ws/{ws}/{move.source}`` (the source's own key under default's prefix, never the
    source), through shared/s3_versions.py ``delete_every_version``, as the deployment's own delete removes an item's
    objects (wave C's decision 2, lib/stacks/core-buckets.ts). The raw bucket has no noncurrent-version expiry, so a
    marker alone would keep the bytes until default itself is deleted. Needs ``s3:ListBucketVersions`` and
    ``s3:DeleteObjectVersion`` on the copy's key.

    ``record(state)`` is the caller's contentless record: ``pending`` before the delete (a stop there leaves it: the
    delete may have gone through), ``deleted`` once no version of the key is left. Before any write, ObjectRefused:
    ``outside_default`` (not that exact key, a source with other than plain segments, or a ``ws`` no workspace's id)
    or, for a move that checks it (``check_source``), ``source_still_there`` (a version of the source stands: its
    row gone is no proof the object is; only read, never deleted). After the delete, ObjectRefused
    ``copy_delete_refused`` when S3 refused a version (a missing permission: rerunning will not help), ObjectChanged
    when a version is still there with nothing refused (written meanwhile: under M3's freeze no writer but the
    migration's own); either way the record stays ``pending`` and the next run deletes what is left."""
    target = move.target
    if not is_workspace_id(ws) or not _plain(move.source) or target != _ws_key(ws, move.source):
        raise engine.ObjectRefused(move.family, OUTSIDE_DEFAULT)
    if move.check_source and _any_version(s3, bucket, move.source):
        raise engine.ObjectRefused(move.family, SOURCE_STILL_THERE)
    if not _any_version(s3, bucket, target):
        return COPY_ABSENT
    record(COPY_PENDING)
    if s3_versions.delete_every_version(s3, bucket, target, exact=True):
        raise engine.ObjectRefused(move.family, COPY_DELETE_REFUSED)
    if _any_version(s3, bucket, target):
        raise engine.ObjectChanged(move.family)
    record(COPY_DELETED)
    return COPY_DELETED


#: The most avatar copies one persona's folder may hold for its delete (regenerations each add one): past it the
#: delete refuses (``too_many_avatars``) rather than walk an unbounded folder.
MAX_AVATAR_COPIES: Final = 100
#: A key in a persona's folder that holds only delete markers: no bytes, so no owner to read; its delete takes
#: the markers alone.
MARKERS_ONLY: Final = '#markers_only'
#: The owner stamp of a copy could not be read: refused (a 403: the role lacks ``s3:GetObjectVersion`` on
#: ``ws/{d}/*``, which a HEAD of one version needs).
AVATAR_OWNER_REFUSED: Final = 'avatar_owner_refused'
TOO_MANY_AVATARS: Final = 'too_many_avatars'


def persona_folder(ws: str, persona: str) -> str:
    """Default's folder of one persona's avatar copies (``ws/{ws}/avatars/{persona}/``)."""
    return _ws_key(ws, f'{AVATAR_PREFIX}{persona}/')


def checked_persona(copy: Mapping[str, Any], family: str) -> str:
    """The persona id of a copied persona row (``PERSONA#{id}``, an id of the copy's own shape: no ``/`` or ``.``);
    ObjectRefused (``object_elsewhere``) for any other row."""
    sk = str(copy.get('sk', ''))
    persona = sk.removeprefix(PERSONA_SK_PREFIX)
    if persona == sk or not LONG_OPAQUE_ID_RE.fullmatch(persona):
        raise engine.ObjectRefused(family, OBJECT_ELSEWHERE)
    return persona


def copied_avatar_key(copy: Mapping[str, Any], ws: str, bucket: str, family: str) -> str | None:
    """The key the avatar of a copied persona row names (its ``avatar_url`` as the copy step rewrote it), checked to be
    in that persona's own folder under default's prefix with plain segments; None for no avatar or one that names no
    object (a typed URL, as ``_avatar_key``). ObjectRefused (``object_elsewhere``) for a row that is not a persona's or
    an avatar anywhere else: the copy step never writes one, so neither the row nor what it names is the migration's
    to delete."""
    uri = copy.get(AVATAR_ATTRIBUTE)
    if uri is None or uri == '' or (isinstance(uri, str) and not uri.startswith(S3_URI_PREFIX)):
        return None
    folder = f'{S3_URI_PREFIX}{bucket}/{persona_folder(ws, checked_persona(copy, family))}'
    if not isinstance(uri, str) or not uri.startswith(folder):  # the folder itself: its empty segment, below
        raise engine.ObjectRefused(family, OBJECT_ELSEWHERE)
    key = uri.removeprefix(f'{S3_URI_PREFIX}{bucket}/')
    if not _plain(key):
        raise engine.ObjectRefused(family, OBJECT_ELSEWHERE)
    return key


def persona_avatar_copies(s3: Any, bucket: str, ws: str, persona: str, family: str) -> list[tuple[str, str | None]]:
    """Every key in default's folder of ``persona``'s avatar copies (``persona_folder``) with any version or marker,
    each with its owner stamp: shared/avatar.py ``AVATAR_OWNER_METADATA_KEY`` of its newest version (a HEAD of that
    version, so a key whose latest entry is a marker is still judged by the bytes it keeps; its older versions are the
    same key's earlier bytes, deleted with it as the deployment's sweep does), None when that version has no stamp,
    ``MARKERS_ONLY`` for a key with markers alone. The deployment's persona delete sweeps its persona's whole folder,
    so this is what its copy's delete reaches: every image ever copied there (a regenerated persona's earlier ones too,
    which no row names any more). ObjectRefused: ``object_elsewhere`` for a key in the folder that is not plain,
    ``too_many_avatars`` past ``MAX_AVATAR_COPIES`` (before any owner is read), ``avatar_owner_refused`` when a HEAD is
    refused; any other S3 error goes up as it is (a rerun)."""
    folder = persona_folder(ws, persona)
    newest: dict[str, tuple[Any, str | None]] = {}
    for page in s3.get_paginator('list_object_versions').paginate(Bucket=bucket, Prefix=folder):
        for entry, is_marker in (*((v, False) for v in page.get('Versions') or []),
                                 *((m, True) for m in page.get('DeleteMarkers') or [])):
            key = entry.get('Key')
            if not isinstance(key, str) or not key.startswith(folder) or len(key) == len(folder):
                continue
            if not _plain(key):
                raise engine.ObjectRefused(family, OBJECT_ELSEWHERE)
            seen = newest.setdefault(key, (None, None))
            if not is_marker and (seen[0] is None or entry.get('LastModified') > seen[0]):
                newest[key] = (entry.get('LastModified'), str(entry.get('VersionId')))
        if len(newest) > MAX_AVATAR_COPIES:
            raise engine.ObjectRefused(family, TOO_MANY_AVATARS)
    return [(key, MARKERS_ONLY if version is None else _owner(s3, bucket, key, version, family))
            for key, (_at, version) in sorted(newest.items())]


def _owner(s3: Any, bucket: str, key: str, version: str, family: str) -> str | None:
    """The owner stamp of one version of ``key`` (None: it has none); ObjectRefused (``avatar_owner_refused``) for a
    refused HEAD; any other error goes up."""
    try:
        head = s3.head_object(Bucket=bucket, Key=key, VersionId=version)
    except ClientError as error:
        status = error.response.get('ResponseMetadata', {}).get('HTTPStatusCode')
        if status == 403 or error.response.get('Error', {}).get('Code') in ('AccessDenied', '403'):
            raise engine.ObjectRefused(family, AVATAR_OWNER_REFUSED) from error
        raise
    owner = (head.get('Metadata') or {}).get(AVATAR_OWNER_METADATA_KEY)
    return owner if isinstance(owner, str) and owner else None


def _any_version(s3: Any, bucket: str, key: str) -> bool:
    """Whether any version or delete marker of the one key ``key`` stands, by the delete's own rule (a listing by
    prefix also returns longer keys, skipped; an entry with no version id is none the delete could take)."""
    for page in s3.get_paginator('list_object_versions').paginate(Bucket=bucket, Prefix=key):
        for entry in (*(page.get('Versions') or []), *(page.get('DeleteMarkers') or [])):
            if entry.get('Key') == key and entry.get('VersionId'):
                return True
    return False
