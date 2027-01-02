"""voc-retention: a whole-source erasure's uploads no item points at (8.00.00, G92; TENETS.md D5;
docs/source-policies.md#delete-all-data-from-a-source).

A whole-source erasure deletes the CSV / JSON upload each of the source's items points at (copies.py, the items
phase) and then everything under ``raw/{source}/`` (handler.py ``_sweep_raw``). An upload no item points at was left
under ``csv_upload/`` or ``json_upload/``: a file whose rows were all refused, whose link batches expired, a paste or
upload confirmed twice, an item stored before its file was linked, and a workspace's upload of before 7.109.00 (a
workspace whose own profile allowed personal data, on a source with a deployment window).

This phase (``orphan_uploads``, after ``raw``) walks the scope's upload folders (the deployment's ``raw/csv_upload/``
and ``raw/json_upload/``, a workspace's own job its ``ws/{ws}/raw/…``) a listing page at a time, reads each current
file's head, and deletes every version of each file whose S3 metadata names the erased source (``source_id``: every
CSV upload's, and a JSON upload's since 8.00.00; api/manual_import_handler.py), with its copy in the migrating default
(``delete_whole_upload_copy``). A JSON upload whose head names no source (one of before 8.00.00) is judged by the
source the operator's one-off sweep recorded for it (scripts/retention/attribute_json_uploads.py: its import run's
``source_id``, else the one source of the items pointing at it), one GetItem of ``UPLOAD_SOURCE`` / ``<its key>`` in
voc-aggregates (``recorded_source``); one with no record is listed in ``files_needing_review``, never deleted. Another
source's file is left as it is, and so is a CSV upload whose head names none (no release kept one so: only a file put
there by hand).

The record's partition is the deployment's, keyed by the file's whole key (``ws/{ws}/raw/json_upload/…`` for a
workspace's): a job reads only the record of a key it is judging in its own folders, and the record holds that key and a
source id, never a row's content. A record outlives the file it names (the worker deletes no aggregates row of it): a
key is never written twice (write-once uploads named by their job id), so a stale record is never read for another file.

One step reads one listing page (up to 1,000 versions) and heads each current key in it; the cursor is the folder's
index and the listing's last key (``KeyMarker``), so a hand-over resumes after it (a deleted file is not listed again).
IAM: the raw bucket's ListBucketVersions and deletes the worker holds already, GetObject of the upload folders
(the head; lib/stacks/retention-whole-files.ts), and voc-aggregates GetItem (held already: table-wide).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from jobs.retention.runs import MODE_ERASE, job_scope, note_review_file
from shared import retention
from shared.raw_versions import raw_root
from shared.ws_repo import WorkspaceScope

__all__ = ['LEDGER_PK', 'PHASE', 'OrphanUploads', 'applies', 'ledger_row', 'named_source', 'recorded_source']

PHASE: Final = 'orphan_uploads'
#: The CSV / JSON upload folders below a scope's raw root (shared/retention.py ``_WHOLE_UPLOAD_PREFIXES``).
UPLOAD_FOLDERS: Final = ('csv_upload/', 'json_upload/')
#: The folder whose files named no source before 8.00.00 (a CSV upload's head names its source in every release that
#: kept one: api/manual_import_handler.py ``_archive_csv_file``).
JSON_FOLDER: Final = UPLOAD_FOLDERS[1]
#: The S3 metadata key a writer names the upload's source in.
SOURCE_META: Final = 'source_id'
#: (G92) The partition of voc-aggregates the legacy sweep records a JSON upload's source in, one row a file (sk: its key).
LEDGER_PK: Final = 'UPLOAD_SOURCE'
#: How the sweep told a file's source: its import run's row, or the one source of the items pointing at it.
LEDGER_BASES: Final = frozenset({'import_run', 'items'})
_PAGE: Final = 1000


def applies(run: Mapping[str, Any]) -> bool:
    """A whole-source erasure, the deployment's or a workspace's own."""
    return run.get('mode') == MODE_ERASE and run.get('field') == retention.SOURCE_FIELD and bool(run.get('source'))


class OrphanUploads:
    """One whole-source run's walk of its scope's upload folders (the module docstring), one page a step."""

    def __init__(self, run: dict[str, Any], s3: Any, bucket: str, copy: WorkspaceScope | None,
                 aggregates: Any = None) -> None:
        self._run, self._s3, self._bucket, self._aggregates = run, s3, bucket, aggregates
        self._scope = job_scope(run)
        # The migrating default whose copy of each deployment upload goes with it (none for a workspace's own job).
        self._copy = copy if self._scope is None else None
        self._source = str(run.get('source') or '')

    def step(self, cursor: Mapping[str, Any] | None) -> dict[str, Any] | None:
        """One listing page from ``cursor`` (None: the first folder's start); the next cursor, None once done."""
        if not self._bucket or not self._source:
            return None
        folders = [raw_root(self._scope) + folder for folder in UPLOAD_FOLDERS]
        index = int((cursor or {}).get('folder') or 0)
        if index >= len(folders):
            return None
        marker = str((cursor or {}).get('after') or '')
        request: dict[str, Any] = {'Bucket': self._bucket, 'Prefix': folders[index], 'MaxKeys': _PAGE}
        if marker:
            request['KeyMarker'] = marker
        page = self._s3.list_object_versions(**request)
        current = sorted({entry['Key'] for entry in page.get('Versions', []) if entry.get('IsLatest')})
        for key in current:
            self._judge(key)
        if page.get('IsTruncated'):
            return {'folder': index, 'after': str(page.get('NextKeyMarker') or (current[-1] if current else marker))}
        return {'folder': index + 1, 'after': ''}

    def _judge(self, key: str) -> None:
        """One current upload: deleted (every version, and its copy) when its head, or for a JSON upload whose head
        names none its sweep's record, names the erased source; listed when neither names one; left otherwise."""
        named = named_source(self._s3, self._bucket, key)
        if named is None and f'/{JSON_FOLDER}' in f'/{key}':
            named = recorded_source(self._aggregates, key)
            if named is None:
                note_review_file(self._run, key)   # a JSON upload of before 8.00.00 the sweep did not attribute
                return
        if named != self._source:
            return
        self._run['deleted_objects'] += retention.delete_whole_upload(self._s3, self._bucket, key, self._scope)
        if self._copy is not None:
            self._run['deleted_objects'] += retention.delete_whole_upload_copy(self._s3, self._bucket, key,
                                                                               self._copy)


def recorded_source(aggregates: Any, key: str) -> str | None:
    """The source the legacy sweep recorded for the upload at ``key`` (``LEDGER_PK`` / ``key``), None without one
    (or without the table: a caller that passes none)."""
    if aggregates is None:
        return None
    item = aggregates.get_item(Key={'pk': LEDGER_PK, 'sk': key}, ConsistentRead=True).get('Item') or {}
    named = item.get('source_id')
    return named if isinstance(named, str) and named else None


def ledger_row(key: str, source_id: str, basis: str, recorded_at: str) -> dict[str, str]:
    """The sweep's record that the upload at ``key`` is ``source_id``'s, told by ``basis`` (``LEDGER_BASES``)."""
    if basis not in LEDGER_BASES or not source_id or not key:
        raise ValueError(f'not a ledger row: {basis!r}')
    return {'pk': LEDGER_PK, 'sk': key, 'source_id': source_id, 'basis': basis, 'recorded_at': recorded_at}


def named_source(s3: Any, bucket: str, key: str) -> str | None:
    """The source an upload's head names, None when it names none ('' as none) or the object is gone meanwhile."""
    head = retention.object_head(s3, bucket, key)
    named = (head or {}).get('Metadata', {}).get(SOURCE_META)
    return named if isinstance(named, str) and named else None
