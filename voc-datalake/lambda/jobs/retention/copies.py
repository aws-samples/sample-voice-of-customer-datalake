"""voc-retention: the tombstone and the copies of each matched item (shared/retention.py says what).

For every item a run deletes, a tombstone is written FIRST, in one batch per
scanned page (``AUDIT#tombstone#{source}`` / ``{feedback_id}`` in
voc-aggregates, no content and no ``ttl``: TENETS.md D4, D5; a workspace's item
``{ws}#{feedback_id}`` with its ``workspace_id``, ``tombstone_key``). A crash or a
hand-over can therefore leave a tombstone whose item is still there (the next
generation deletes it, and re-writes the same key), never a delete without a
tombstone.

Then the item goes with its own raw archive (``retention.delete_item`` /
``retention.delete_radar_item``). The whole file an item came from (a CSV / JSON upload, a form import's original
or a paste, in either scope) is deleted only by a whole-source erasure (the deployment's CSV / JSON upload; a paste
file or a form import's original goes with that erasure's sweep of ``raw/{source}/``); any other run lists it for
review. An S3 import's
original file is linked from no row, so a run that deletes an S3 import's item lists the
originals folder of the item's scope for review instead (``shared/retention.py``).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Final

from jobs.retention import exports, workspaces
from jobs.retention.runs import (
    MODE_ERASE,
    note_erased_source,
    note_lineage_workspace,
    note_radar_workspace,
    note_review_file,
)
from shared import raw_file_links, retention
from shared.legal_basis import legal_basis_or_legacy
from shared.retention import (
    SOURCE_FIELD,
    STORE_FEEDBACK,
    STORE_RADAR,
    WORKSPACE_ITEM_COUNTER,
    WORKSPACE_RADAR_COUNTER,
    item_source,
)
from shared.retention import item_feedback_id as _feedback_id
from shared.timestamps import now_iso
from shared.ws_repo import TOMBSTONE_PARTITION_PREFIX, WorkspaceScope

#: The layer's spelling (shared/ws_repo.py, whose ``workspace_tombstone_key`` the hard delete writes with: the same
#: key for the same item, so one of the two tombstones is kept, never both).
TOMBSTONE_PK_PREFIX: Final = TOMBSTONE_PARTITION_PREFIX


def tombstone_key(source: str, feedback_id: str, scope: WorkspaceScope | None = None) -> dict[str, str]:
    """The key of one deleted item's tombstone in voc-aggregates.

    A workspace's item keeps the same partition (``AUDIT#tombstone#{source}``, which the audit-row guard's ``AUDIT#*``
    protects like every other tombstone, so a source's tombstones stay in one partition) and names its workspace in
    the sort key, ``{ws}#{feedback_id}``: two workspaces' copies of one source item, and the
    deployment's, share a ``feedback_id`` but never a tombstone.
    """
    return {'pk': f'{TOMBSTONE_PK_PREFIX}{source}', 'sk': feedback_id if scope is None else f'{scope.ws}#{feedback_id}'}


def legal_basis_for(run: Mapping[str, Any], source: str) -> str:
    """The legal basis a run deletes ``source``'s items under: the job's, or the source profile's."""
    if run['mode'] == MODE_ERASE:
        return legal_basis_or_legacy(run.get('legal_basis'))
    bases = run.get('legal_bases')
    return legal_basis_or_legacy(bases.get(source) if isinstance(bases, Mapping) else None)


def tombstone_record(run: Mapping[str, Any], source: str, item_id: str, store: str, now: str,
                     scope: WorkspaceScope | None = None) -> dict[str, Any]:
    """The fields every tombstone carries: its key, the run, the legal basis, the time, a workspace item's
    ``workspace_id``; never content."""
    return {
        **tombstone_key(source, item_id, scope), 'source': source, 'store': store,
        'mode': run['mode'], 'run_id': run['run_id'], 'legal_basis': legal_basis_for(run, source),
        'deleted_at': now, **({'job_id': run['job_id']} if run.get('job_id') else {}),
        **({'workspace_id': scope.ws} if scope is not None else {}),
    }


def _tombstone(run: Mapping[str, Any], item: Mapping[str, Any], store: str, now: str) -> dict[str, Any]:
    feedback_id = _feedback_id(item)
    scope = retention.item_scope(item)
    return {**tombstone_record(run, item_source(item), feedback_id, store, now, scope), 'feedback_id': feedback_id}


def write_tombstones(aggregates_table: Any, run: Mapping[str, Any], items: Sequence[Mapping[str, Any]],
                     store: str) -> None:
    """One tombstone per item, one PutItem each (a retried run re-writes the same keys).

    Not a batch: ``dynamodb:BatchWriteItem`` would also let this role DELETE audit rows (IAM cannot tell a batch
    put from a batch delete), so voc-retention holds PutItem only on voc-aggregates and the audit-row guard
    (lib/utils/audit-row-guard.ts) denies it every change or delete of an ``AUDIT#`` row.
    """
    if not items:
        return
    now = now_iso()
    for item in items:
        tombstone = _tombstone(run, item, store, now)
        # A workspace item's tombstone is written inside its workspace (7.84.00): a line about it is that workspace's;
        # a workspace's Radar review's too (7.336.00's R1 writes them).
        with workspaces.inside(retention.item_scope(item)):
            aggregates_table.put_item(Item=tombstone)


class ItemDeleter:
    """Deletes one matched item of a store and every copy this run may reach, counting into ``run``."""

    def __init__(self, run: dict[str, Any], s3: Any, bucket: str, tables: Mapping[str, Any]) -> None:
        self._run = run
        self._s3 = s3
        self._bucket = bucket
        self._tables = tables
        # Whole-file uploads already deleted in this invocation (a repeat would only list nothing).
        self._uploads_done: set[str] = set()
        # Folders already looked at in this invocation, listed once each: S3 import originals, and (follow-up d) the
        # upload folders of an item that was in more files than it records.
        self._originals_seen: set[str] = set()

    def delete(self, item: Mapping[str, Any], store: str) -> None:
        """The item's whole-file upload (see the module docstring), then the item with its own archive."""
        run = self._run
        scope = retention.item_scope(item)
        if scope is not None and run.get('mode') == MODE_ERASE:
            # Its exports hold a copy of the item: closed before any of it goes, cleared by the `exports` phase.
            exports.note_workspace(run, scope, self._tables['aggregates'])
        self._whole_upload(item)
        self._import_originals(item)
        if store == STORE_RADAR:
            _, objects = retention.delete_radar_item(self._tables[STORE_RADAR], self._s3, self._bucket, item)
            run['deleted_radar_items'] += 1
            if scope is not None:
                # Its workspace's own Radar version moves after the run's deletes (handler.py), not the deployment's.
                # Only its own workspace's projects may cite it (a deployment's cite the deployment's reviews: handler.py
                # ``_deleted_anything``), so the `workspace_lineage` phase looks its tombstone up there, as for an item.
                run[WORKSPACE_RADAR_COUNTER] = int(run.get(WORKSPACE_RADAR_COUNTER) or 0) + 1
                note_radar_workspace(run, scope.ws)
                note_lineage_workspace(run, scope.ws)
        else:
            _, objects = retention.delete_item(self._tables[STORE_FEEDBACK], self._s3, self._bucket, item)
            run['deleted_items'] += 1
            if scope is not None:
                run[WORKSPACE_ITEM_COUNTER] = int(run.get(WORKSPACE_ITEM_COUNTER) or 0) + 1
                # Its workspace's projects may cite it: the `workspace_lineage` phase looks its tombstone up there.
                note_lineage_workspace(run, scope.ws)
        run['deleted_objects'] += objects
        # A workspace item's source too: the deployment's lineage pass looks up `{feedback_id}` tombstone keys, which
        # a workspace tombstone (`{ws}#{feedback_id}`) never is; the workspace's pass looks up its own.
        note_erased_source(run, item_source(item))

    def _import_originals(self, item: Mapping[str, Any]) -> None:
        """List the S3 import originals folder of the item's scope for review (no row says which file it came
        from, shared/retention.py), when the folder holds any file."""
        prefix = retention.import_originals_prefix(item)
        if prefix is not None:
            self._listed_folder(prefix)

    def _listed_folder(self, prefix: str) -> None:
        """``prefix`` listed for review once per invocation, when it holds any file (keys only)."""
        if prefix in self._originals_seen or not self._bucket:
            return
        self._originals_seen.add(prefix)
        if retention.holds_files(self._s3, self._bucket, prefix):
            note_review_file(self._run, prefix)

    def _whole_upload(self, item: Mapping[str, Any]) -> None:
        """The whole file the item came from, in either scope (``retention.whole_upload_key``), and (follow-up d)
        each file it was also in (``raw_file_links.linked_keys``: a re-upload's, a corrected row's earlier file):
        kept and listed for review, except that the whole-source erasure of the item's source deletes the
        deployment's CSV / JSON upload and leaves a file under ``raw/{source}/`` (a paste's, a form import's
        original) to its own sweep of that folder (``handler._sweep_raw``); a file no sweep reaches is listed."""
        # Every key through the one rule (7.181.00): a stored link outside the item's own scope is never deleted by it
        # either, since the only run that deletes (the deployment's whole-source erasure) deletes only the
        # deployment's own CSV / JSON uploads (``retention.is_deletable_upload``) and lists every other key, except
        # one under the erased source's own folder, which its sweep deletes and so is not listed as kept.
        first = retention.whole_upload_key(item, self._bucket)
        keys: list[str] = [] if first is None else [first]
        keys += [key for key in raw_file_links.linked_keys(item, self._bucket) if key not in keys]
        for key in keys:
            self._one_upload(item, key)
        if item.get(raw_file_links.LINKED_FILES_MORE) is True:
            # (more files than the item records: its scope's upload folders are listed for review instead)
            for prefix in raw_file_links.upload_folders(item):
                self._listed_folder(prefix)

    def _one_upload(self, item: Mapping[str, Any], key: str) -> None:
        source = item_source(item)
        whole_source = self._run.get('field') == SOURCE_FIELD and source == self._run.get('source')
        if whole_source and not retention.is_deletable_upload(key):
            swept = retention.raw_source_prefix(source)
            if swept is None or not key.startswith(swept):
                note_review_file(self._run, key)
        elif not whole_source:
            note_review_file(self._run, key)
        elif key not in self._uploads_done:
            self._run['deleted_objects'] += retention.delete_whole_upload(self._s3, self._bucket, key)
            self._uploads_done.add(key)
