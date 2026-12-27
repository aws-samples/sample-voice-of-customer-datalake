"""voc-retention: a whole-file original rewritten without the erased person's records (8.00.00, G91; TENETS.md D5,
the owner's decision of the K wave; docs/source-policies.md#whole-files).

Before 8.00.00 an erasure that deleted an item of a whole file (a CSV / JSON upload, a paste's file, a form import's
original, an S3 import's original) kept the file and listed it in ``files_needing_review`` for an admin to edit by
hand. Now an erasure by a value (``email``, ``author``, ``source_id``, ``csv_row_id``) rewrites the file: a new
version holding every record but those of the erased value (shared/whole_file_rows.py), every old version deleted,
the change recorded (a tombstone, ``AUDIT#tombstone#<source>`` / ``rewrite#<run id>#<key digest>`` with the key, the
records left out and its state, no content; the run's ``files_rewritten``). A file the run cannot rewrite stays
listed as before: a kind it does not read (an XLSX), one too large to read in one invocation (``MAX_REWRITE_BYTES``),
text it cannot judge, one where no record holds the value (the item's row named it by a derived id: its content is
still there for an admin to remove), a retention window's run (there is no value: a window keeps no whole file for
its source anyway, shared/source_policy.py ``archive_mode``), and one IAM keeps from the worker (a workspace's S3
import originals and their migration copies, lib/stacks/retention-worker.ts ``DenyWorkspaceImportOriginalDeletes``).

The raw lake is write-once (a put sends ``If-None-Match``, which the bucket policy requires), so the rewrite goes, in
order, each step safe to repeat after a crash or a hand-over (the run's own tombstone says where it is):

1. the tombstone, state ``rewriting``, and the new bytes at a work key beside the file (``{key}.erasure-{run id}``,
   ``If-None-Match``: a repeat finds it written);
2. every version of the file deleted;
3. the work copy put at the file's key (``If-None-Match``: none is left), with the file's content type and metadata;
4. every version of the work key deleted, and the tombstone's state ``rewritten``.

A repeat that finds the tombstone ``rewritten`` does nothing; one that finds it ``rewriting`` reads the work copy if
the file is gone (step 3 on), else starts again from step 1 (the same bytes: the same file, the same value).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import copies, workspaces
from jobs.retention.runs import MODE_ERASE
from shared import retention
from shared.digests import sha256_hex
from shared.raw_versions import raw_root
from shared.timestamps import now_iso
from shared.whole_file_rows import REWRITABLE_EXTENSIONS, without_rows
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

__all__ = ['FILES_REWRITTEN_COUNTER', 'MAX_REWRITE_BYTES', 'FileRewriter', 'work_key']

FILES_REWRITTEN_COUNTER: Final = retention.FILES_REWRITTEN_COUNTER
#: The largest file a run rewrites (read whole into the worker's memory, 512 MB): the uploads' own bounds are below it
#: (a CSV / JSON upload's request body, an S3 import's 50 MB).
MAX_REWRITE_BYTES: Final = 64 * 1024 * 1024
#: The erasure fields whose value a record can hold (a whole-source erasure deletes the file instead).
REWRITE_FIELDS: Final = ('email', 'author', 'source_id', 'csv_row_id')
TOMBSTONE_STORE: Final = 'raw_file'
REWRITING: Final = 'rewriting'
REWRITTEN: Final = 'rewritten'
#: The new version's S3 metadata naming the run that rewrote it (beside the file's own).
REWRITE_RUN_META: Final = 'erasure-rewrite-run'
_ALREADY_THERE: Final = ('PreconditionFailed', '412')
_CONCURRENT: Final = ('ConditionalRequestConflict', '409')


def work_key(key: str, run_id: str) -> str:
    """Where the new bytes wait between the old versions' delete and the new version's put (step 1)."""
    return f'{key}.erasure-{run_id}'


class FileRewriter:
    """One run's rewrites of the whole files it reaches (the module docstring), counting into ``run``."""

    def __init__(self, run: dict[str, Any], s3: Any, bucket: str, aggregates: Any, value: str) -> None:
        self._run, self._s3, self._bucket, self._aggregates = run, s3, bucket, aggregates
        self._value = value
        #: The keys this invocation already settled (rewritten, or found not rewritable): asked once each.
        self._settled: dict[str, bool] = {}

    def rewrite(self, key: str, source: str) -> bool:
        """Whether the file at ``key`` (of ``source``'s items) is rewritten without the erased records, now or by an
        earlier invocation of this run; False for a file the caller keeps listing for review."""
        if key not in self._settled:
            self._settled[key] = self._rewrite(key, source)
        return self._settled[key]

    def _rewrite(self, key: str, source: str) -> bool:
        run = self._run
        if self._aggregates is None or run.get('mode') != MODE_ERASE or run.get('field') not in REWRITE_FIELDS \
                or not self._value.strip():
            return False
        rooted, scope = _root_scope(key)
        if not rooted or not self._bucket or not key.endswith(REWRITABLE_EXTENSIONS):
            return False
        if scope is not None and retention.copy_kept_by_iam(key, scope):
            return False   # a workspace's S3 import original: IAM keeps it (the module docstring)
        record_key = copies.tombstone_key(source, _record_id(run, key), scope)
        state = self._aggregates.get_item(Key=record_key, ConsistentRead=True).get('Item') or {}
        if state.get('state') == REWRITTEN:
            return True
        new = self._new_bytes(key, state)
        if new is None:
            return False
        body, removed, head = new
        self._record(source, key, scope, REWRITING, removed)
        working = work_key(key, run['run_id'])
        _put_once(self._s3, self._bucket, working, body, head)
        retention.delete_key_versions(self._s3, self._bucket, key)
        _put_once(self._s3, self._bucket, key, body, head)
        retention.delete_key_versions(self._s3, self._bucket, working)
        self._record(source, key, scope, REWRITTEN, removed)
        workspaces.count(run, FILES_REWRITTEN_COUNTER)
        return True

    def _new_bytes(self, key: str, state: Mapping[str, Any]) -> tuple[bytes, int, dict[str, Any]] | None:
        """The rewritten bytes, the records left out and the head the new version takes (the file's type and
        metadata, with the run's id): from the file while it is there, else (a repeat past step 2) from the work copy;
        None when there is nothing the run may rewrite."""
        head = _head(self._s3, self._bucket, key)
        if head is None:
            working = work_key(key, self._run['run_id'])
            kept = _head(self._s3, self._bucket, working) if state.get('state') == REWRITING else None
            if kept is None:
                return None
            return _read(self._s3, self._bucket, working), int(state.get('rows_removed') or 0), kept
        if int(head.get('ContentLength') or 0) > MAX_REWRITE_BYTES:
            return None
        extension = '.' + key.rpartition('.')[2].lower()
        rewritten = without_rows(_read(self._s3, self._bucket, key), extension, self._value,
                                 str(self._run.get('field')))
        if rewritten is None or rewritten[1] == 0:
            return None
        head['Metadata'] = {**head['Metadata'], REWRITE_RUN_META: str(self._run['run_id'])}
        return rewritten[0], rewritten[1], head

    def _record(self, source: str, key: str, scope: WorkspaceScope | None, state: str, removed: int) -> None:
        """The rewrite's tombstone: the run, the legal basis, the key, the count, its state; never content."""
        record = copies.tombstone_record(self._run, source, _record_id(self._run, key), TOMBSTONE_STORE, now_iso(),
                                         scope, action='rewrite')
        self._aggregates.put_item(Item={**record, 'key': key, 'rows_removed': removed, 'state': state})


def _record_id(run: Mapping[str, Any], key: str) -> str:
    return f"rewrite#{run['run_id']}#{sha256_hex(key)[:32]}"


def _root_scope(key: str) -> tuple[bool, WorkspaceScope | None]:
    """``(under a raw root, its scope)``: the deployment's ``raw/`` (None), a workspace's ``ws/{ws}/raw/``, or
    ``(False, None)`` for any other key."""
    if key.startswith(raw_root(None)):
        return True, None
    parts = key.split('/')
    if len(parts) > 3 and parts[0] == 'ws' and is_workspace_id(parts[1]):
        scope = scope_from_message({WORKSPACE_FIELD: parts[1]})
        if key.startswith(raw_root(scope)):
            return True, scope
    return False, None


def _head(s3: Any, bucket: str, key: str) -> dict[str, Any] | None:
    """The current object's type, metadata and size, None when no object is there."""
    head = retention.object_head(s3, bucket, key)
    if head is None:
        return None
    return {'ContentType': head.get('ContentType') or 'application/octet-stream',
            'Metadata': dict(head.get('Metadata') or {}), 'ContentLength': head.get('ContentLength')}


def _read(s3: Any, bucket: str, key: str) -> bytes:
    return s3.get_object(Bucket=bucket, Key=key)['Body'].read()


def _put_once(s3: Any, bucket: str, key: str, body: bytes, head: Mapping[str, Any]) -> None:
    """Put ``body`` at ``key`` only where no object is (``If-None-Match``, the raw lake's write-once rule); an object
    already there (a repeat's) is left as it is. A concurrent write is tried once more."""
    for attempt in range(2):
        try:
            s3.put_object(Bucket=bucket, Key=key, Body=body, IfNoneMatch='*', ContentType=head['ContentType'],
                          Metadata=head['Metadata'])
        except ClientError as error:
            code = str(error.response.get('Error', {}).get('Code'))
            if code in _ALREADY_THERE:
                return
            if code in _CONCURRENT and attempt == 0:
                continue
            raise
        return
