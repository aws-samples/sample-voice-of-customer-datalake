"""voc-retention: a whole-source erasure's uploads no item points at (8.01.00, G92; TENETS.md D5;
docs/source-policies.md#delete-all-data-from-a-source).

A whole-source erasure deletes the CSV / JSON upload each of the source's items points at (copies.py, the items
phase) and then everything under ``raw/{source}/`` (handler.py ``_sweep_raw``). An upload no item points at was left
under ``csv_upload/`` or ``json_upload/``: a file whose rows were all refused, whose link batches expired, a paste or
upload confirmed twice, an item stored before its file was linked, and a workspace's upload of before 7.109.00 (a
workspace whose own profile allowed personal data, on a source with a deployment window).

This phase (``orphan_uploads``, after ``raw``) walks the scope's upload folders (the deployment's ``raw/csv_upload/``
and ``raw/json_upload/``, a workspace's own job its ``ws/{ws}/raw/…``) a listing page at a time, reads each current
file's head, and deletes every version of each file whose S3 metadata names the erased source (``source_id``: every
CSV upload's, and a JSON upload's since 8.01.00; api/manual_import_handler.py), with its copy in the migrating default
(``delete_whole_upload_copy``). A JSON upload whose head names no source (one of before 8.01.00) cannot be told to be
this source's: it is listed in ``files_needing_review``, never deleted. Another source's file is left as it is, and so
is a CSV upload whose head names none (no release kept one so: only a file put there by hand).

One step reads one listing page (up to 1,000 versions) and heads each current key in it; the cursor is the folder's
index and the listing's last key (``KeyMarker``), so a hand-over resumes after it (a deleted file is not listed again).
IAM: the raw bucket's ListBucketVersions and deletes the worker holds already, and GetObject of the upload folders
(the head; lib/stacks/retention-whole-files.ts).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from jobs.retention.runs import MODE_ERASE, job_scope, note_review_file
from shared import retention
from shared.raw_versions import raw_root
from shared.ws_repo import WorkspaceScope

__all__ = ['PHASE', 'UPLOAD_FOLDERS', 'OrphanUploads', 'applies']

PHASE: Final = 'orphan_uploads'
#: The CSV / JSON upload folders below a scope's raw root (shared/retention.py ``_WHOLE_UPLOAD_PREFIXES``).
UPLOAD_FOLDERS: Final = ('csv_upload/', 'json_upload/')
#: The folder whose files named no source before 8.01.00 (a CSV upload's head names its source in every release that
#: kept one: api/manual_import_handler.py ``_archive_csv_file``).
JSON_FOLDER: Final = UPLOAD_FOLDERS[1]
#: The S3 metadata key a writer names the upload's source in.
SOURCE_META: Final = 'source_id'
_PAGE: Final = 1000


def applies(run: Mapping[str, Any]) -> bool:
    """A whole-source erasure, the deployment's or a workspace's own."""
    return run.get('mode') == MODE_ERASE and run.get('field') == retention.SOURCE_FIELD and bool(run.get('source'))


class OrphanUploads:
    """One whole-source run's walk of its scope's upload folders (the module docstring), one page a step."""

    def __init__(self, run: dict[str, Any], s3: Any, bucket: str, copy: WorkspaceScope | None) -> None:
        self._run, self._s3, self._bucket = run, s3, bucket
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
        """One current upload: deleted (every version, and its copy) when its head names the erased source; listed
        when it names none; left when it names another."""
        named = _named_source(self._s3, self._bucket, key)
        if named is None:
            if f'/{JSON_FOLDER}' in f'/{key}':
                note_review_file(self._run, key)   # a JSON upload of before 8.01.00: maybe this source's
            return
        if named != self._source:
            return
        self._run['deleted_objects'] += retention.delete_whole_upload(self._s3, self._bucket, key, self._scope)
        if self._copy is not None:
            self._run['deleted_objects'] += retention.delete_whole_upload_copy(self._s3, self._bucket, key,
                                                                               self._copy)


def _named_source(s3: Any, bucket: str, key: str) -> str | None:
    """The source an upload's head names, None when it names none ('' as none) or the object is gone meanwhile."""
    head = retention.object_head(s3, bucket, key)
    named = (head or {}).get('Metadata', {}).get(SOURCE_META)
    return named if isinstance(named, str) and named else None
