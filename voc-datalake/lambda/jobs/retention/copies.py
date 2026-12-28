"""voc-retention: the tombstone and the copies of each matched item (shared/retention.py says what).

For every item a run deletes, a tombstone is written FIRST, in one batch per
scanned page (``AUDIT#tombstone#{source}`` / ``{feedback_id}`` in
voc-aggregates, no content and no ``ttl``: TENETS.md D4, D5; a workspace's item
``{ws}#{feedback_id}`` with its ``workspace_id``, ``tombstone_key``). A crash or a
hand-over can therefore leave a tombstone whose item is still there (the next
generation deletes it, and re-writes the same key), never a delete without a
tombstone.

Then (a review) every morning brief of its scope that cites it is redacted (briefs.py ``reach``: by the brief's
citation index, before the item goes), an email item's original and content row go (email_copies.py, 8.00.00), and
the item goes with its own raw archive (``retention.delete_item`` /
``retention.delete_radar_item``). The whole file an item came from (a CSV / JSON upload, a form import's original
or a paste, in either scope) is deleted only by a whole-source erasure (the deployment's CSV / JSON upload; a paste
file or a form import's original goes with that erasure's sweep of ``raw/{source}/``); any other run lists it for
review. An S3 import's
original file is named by its items since 8.00.00 (``import_file_uri``), so a run that deletes one lists that file
for review; an item stored before names none, and the originals folder of its scope is listed instead
(``shared/retention.py``).

While ``default`` holds the migration's copies (the deleter's ``copy``: shared/platform_workspaces.py
``migrating_default``, read by the handler: while default is migrating, or once M3's mark names it, up to the
opening of writes), a deployment item's copies there go or are listed with its own: its
archive's and Silver versions' copies before the item (``retention.delete_copied_objects``), a whole file's copy deleted
or listed as the file itself is (``_copied_upload``), and the copy of each folder listed for review listed too. A
default item (the migration's copy of a deployment item) has its whole file handled as its source's
(``_copied_from``): the deployment's rules on the deployment's key, with its copy.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import Any, Final

from jobs.retention import briefs, email_copies, exports, file_rewrite, review_reach, workspaces
from jobs.retention.runs import (
    MODE_ERASE,
    job_scope,
    note_erased_source,
    note_lineage_workspace,
    note_radar_workspace,
    note_review_file,
)
from shared import raw_file_links, retention
from shared.enrichment_pending import delete_registry_row, is_pending
from shared.erased_items import tombstone_kind
from shared.feedback_rekey import is_moved_original, moved_original_of
from shared.ingest_tables import table_view
from shared.legal_basis import legal_basis_or_legacy
from shared.retention import (
    REKEYED_ORIGINALS_COUNTER,
    SOURCE_FIELD,
    STORE_FEEDBACK,
    STORE_RADAR,
    WORKSPACE_ITEM_COUNTER,
    WORKSPACE_RADAR_COUNTER,
    item_source,
)
from shared.retention import item_feedback_id as _feedback_id
from shared.timestamps import now_iso
from shared.ws_repo import TOMBSTONE_PARTITION_PREFIX, WorkspaceScope, s3_prefix, ws_table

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


#: The time field of each action of a record of a DE-IDENTIFICATION (a row kept, a person's data taken out of it),
#: never ``deleted_at``, since nothing is deleted (7.338.00's follow-up: one field name for one action): the attempt
#: (``deidentifying``) says when it was ``started_at``, which an attempt left by a job that stopped (a row that kept
#: changing) must never claim as done; its outcome (``deidentified``) says ``deidentified_at``.
DEIDENTIFY_TIME_FIELDS: Final[Mapping[str, str]] = MappingProxyType({
    'deidentifying': 'started_at', 'deidentified': 'deidentified_at'})


def tombstone_record(run: Mapping[str, Any], source: str, item_id: str, store: str, now: str,
                     scope: WorkspaceScope | None = None, *, action: str | None = None) -> dict[str, Any]:
    """The fields every tombstone carries: its key, the run, the legal basis, the time, a workspace item's
    ``workspace_id``, and on a removal's (no ``action``) which removal made it (``kind``, 7.604.00:
    shared/erased_items.py ``tombstone_kind``: a person's or an item's erasure request, a whole-source erase, a
    retention window; the processor's erased-item rule reads it); never content.

    ``action``, when given, is the record's (``action``) and decides its time's name: a de-identification's
    (``DEIDENTIFY_TIME_FIELDS``: the attempt's ``started_at``, the outcome's ``deidentified_at``); a deletion's (no
    action: a deleted item's tombstone; or any other, a ballots erasure's ``erasing`` / ``erased``) ``deleted_at``."""
    time_field = DEIDENTIFY_TIME_FIELDS.get(action or '', 'deleted_at')
    return {
        **tombstone_key(source, item_id, scope), 'source': source, 'store': store,
        'mode': run['mode'], 'run_id': run['run_id'], 'legal_basis': legal_basis_for(run, source),
        time_field: now, **({'job_id': run['job_id']} if run.get('job_id') else {}),
        **({'workspace_id': scope.ws} if scope is not None else {}),
        **({'action': action} if action is not None else {}),
        # (7.604.00) which removal made it: only a removal's (no action); a de-identification removes nothing
        **({'kind': tombstone_kind(run['mode'], run.get('field'))} if action is None else {}),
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

    def __init__(self, run: dict[str, Any], s3: Any, bucket: str, tables: Mapping[str, Any],
                 copy: WorkspaceScope | None = None, value: str = '') -> None:
        self._run = run
        self._s3 = s3
        self._bucket = bucket
        self._tables = tables
        # The migrating default whose object copy a deployment item's deletes reach too (the module docstring).
        self._copy = copy
        # Whole-file uploads already deleted in this invocation (a repeat would only list nothing).
        self._uploads_done: set[str] = set()
        # Folders already looked at in this invocation, listed once each: S3 import originals, and (follow-up d) the
        # upload folders of an item that was in more files than it records; and the migration's copies of whole files.
        self._originals_seen: set[str] = set()
        # (8.00.00, G66, G67) An email item's original folder and content row (email_copies.py).
        self._email = email_copies.EmailCopies(run, s3, tables, inbound=email_copies.inbound_bucket(),
                                               raw_bucket=bucket)
        # (8.00.00, G91) a whole file an erasure by ``value`` reaches is rewritten without its records (file_rewrite.py)
        self._rewriter = file_rewrite.FileRewriter(run, s3, bucket, tables.get('aggregates'), value)

    def delete(self, item: Mapping[str, Any], store: str) -> None:
        """The item's whole-file upload (see the module docstring), then the item with its own archive."""
        run = self._run
        scope = retention.item_scope(item)
        if scope is not None:
            # Its exports hold a copy of the item: closed before any of it goes, cleared by the `exports` phase, in an
            # erasure and (8.00.00, G87) a retention window alike: a window's deleted item stays in no export.
            exports.note_workspace(run, scope, self._tables['aggregates'])
        self._whole_upload(item)
        self._import_originals(item)
        # (8.00.00, G94) an item with more date folders than it records: its source's raw folder, for review
        unrecorded = retention.unrecorded_archives_folder(item, self._bucket)
        if unrecorded is not None:
            self._listed_folder(unrecorded)
        if store == STORE_RADAR:
            # (W7b item 6) The assistant's Radar tool quotes another brand's reviews too: its conversations and memories
            # citing this one first, as for an item (review_reach.py).
            review_reach.reach(self._tables, run, item, _feedback_id(item), scope)
            copied = self._delete_copies(item, silver=False)
            _, objects = retention.delete_radar_item(self._tables[STORE_RADAR], self._s3, self._bucket, item)
            objects += copied
            run['deleted_radar_items'] += 1
            if scope is not None:
                # Its workspace's own Radar version moves after the run's deletes (handler.py), not the deployment's.
                # Only its own workspace's projects may cite it (a deployment's cite the deployment's reviews: handler.py
                # ``_deleted_anything``), so the `workspace_lineage` phase looks its tombstone up there, as for an item.
                run[WORKSPACE_RADAR_COUNTER] = int(run.get(WORKSPACE_RADAR_COUNTER) or 0) + 1
                note_radar_workspace(run, scope.ws)
                note_lineage_workspace(run, scope.ws)
        elif is_moved_original(item):
            # (8.00.00, G22/G23) An original the feedback re-key copied: its review is its copy's, whose objects, briefs
            # and citations its copy's erasure reaches; the row alone goes, counted apart (D5: both copies erased).
            self._delete_moved_original(item, scope)
            return
        else:
            # Its morning-brief copies first (briefs.py): after its tombstone, before it goes, so a crash in between
            # meets it again and reaches them again.
            briefs.reach(self._tables['aggregates'], run, _feedback_id(item), scope)
            # (W7b item 6) and the assistant conversations and memories citing it, the same way (review_reach.py).
            review_reach.reach(self._tables, run, item, _feedback_id(item), scope)
            # (8.00.00, G66, G67) an email's original and content row, before it goes (email_copies.py)
            self._email.reach_item(item)
            copied = self._delete_copies(item, silver=True)
            _, objects = retention.delete_item(self._tables[STORE_FEEDBACK], self._s3, self._bucket, item)
            objects += copied
            run['deleted_items'] += 1
            # (8.00.00, G22/G23) a re-key copy's original goes with it: the review is erased under both keys (D5)
            original = moved_original_of(item)
            if original is not None:
                self._delete_moved_original(original, scope)
            if is_pending(item):
                # (8.00.00, G177) A review stored pending on a Bedrock outage: its registry row (no content) goes after
                # it, so the re-enrich pass never reads it again (a crash between finds the review gone, and deletes it).
                delete_registry_row(table_view(scope, self._tables['aggregates']), scope, _feedback_id(item))
            if scope is not None:
                run[WORKSPACE_ITEM_COUNTER] = int(run.get(WORKSPACE_ITEM_COUNTER) or 0) + 1
                # Its workspace's projects may cite it: the `workspace_lineage` phase looks its tombstone up there.
                note_lineage_workspace(run, scope.ws)
        run['deleted_objects'] += objects
        # A workspace item's source too: the deployment's lineage pass looks up `{feedback_id}` tombstone keys, which
        # a workspace tombstone (`{ws}#{feedback_id}`) never is; the workspace's pass looks up its own.
        note_erased_source(run, item_source(item))

    def _delete_moved_original(self, key: Mapping[str, Any], scope: WorkspaceScope | None) -> None:
        """The row of a moved original (``key``: its own, or its copy's ``rekey_of``), its tombstone the copy's (the same
        source and id); counted in ``REKEYED_ORIGINALS_COUNTER`` once, by the delete that removed it (a run meets it
        twice: by its own match and by its copy's)."""
        table = self._tables[STORE_FEEDBACK]
        row_key = {'pk': str(key['pk']), 'sk': str(key['sk'])}
        answer = table.delete_item(Key=row_key, ReturnValues='ALL_OLD') if scope is None \
            else ws_table(scope, table).delete_item(row_key, ReturnValues='ALL_OLD')
        if answer.get('Attributes'):
            self._run[REKEYED_ORIGINALS_COUNTER] = int(self._run.get(REKEYED_ORIGINALS_COUNTER) or 0) + 1

    def _import_originals(self, item: Mapping[str, Any]) -> None:
        """The S3 import original the item came from, listed for review: since 8.00.00 (G93) the exact file its
        ``import_file_uri`` names (``retention.import_original_key``), else (an item stored before, or a key outside
        its scope's originals folder) the originals folder of the item's scope, when it holds any file."""
        prefix = retention.import_originals_prefix(item)
        if prefix is None:
            return
        key = retention.import_original_key(item, self._bucket)
        if key is not None:
            self._rewritten_or_listed(key, item_source(item))
            copy = self._deployment_copy(item)
            copied = retention.migration_copy_key(key, copy) if copy is not None else None
            if copied is not None:
                self._rewritten_or_listed(copied, item_source(item))
            return
        self._listed_folder(prefix)
        self._listed_copy(item, prefix)

    def _delete_copies(self, item: Mapping[str, Any], *, silver: bool) -> int:
        """The migration's copies of the item's own objects (``retention.delete_copied_objects``), before the item;
        a copy the worker may not delete (default's S3 import originals) listed for review instead. The files
        deleted."""
        deleted, kept = retention.delete_copied_objects(self._s3, self._bucket, item, self._copy, silver=silver)
        for key in kept:
            if key.endswith('/'):
                self._listed_folder(key)
            else:
                self._listed_key(key)
        return deleted

    def _listed_key(self, key: str) -> None:
        """``key`` listed for review once per invocation, when a version holding data is at exactly it."""
        if key in self._originals_seen or not self._bucket:
            return
        self._originals_seen.add(key)  # looked at once per invocation, as a folder is
        if retention.holds_key(self._s3, self._bucket, key):
            note_review_file(self._run, key)

    def _copied_from(self, item: Mapping[str, Any], key: str) -> tuple[dict[str, Any], str] | None:
        """For the migration's copy of a deployment item (an item of the migrating default) whose file is the copy
        of a deployment key (``ws/{d}/`` and that key: M2's object copy), the deployment item it copies and that key,
        so the file is deleted, swept or listed by the deployment's rules, with its copy (``_one_upload``,
        ``_copied_upload``); None for any other item or key."""
        copy = self._copy
        scope = retention.item_scope(item)
        if copy is None or scope is None or scope.ws != copy.ws:
            return None
        root = s3_prefix(copy)
        origin = key.removeprefix(root)
        if not key.startswith(root) or retention.migration_copy_key(origin, copy) != key:
            return None
        return {**item, 'pk': str(item['pk']).removeprefix(copy.prefix)}, origin

    def _deployment_copy(self, item: Mapping[str, Any]) -> WorkspaceScope | None:
        """The migrating default whose copies a deployment item reaches; None for a workspace's item or no copy."""
        return self._copy if retention.item_scope(item) is None else None

    def _listed_copy(self, item: Mapping[str, Any], prefix: str) -> None:
        """The migration's copy of a deployment folder listed for review (``_listed_folder``), when there is one."""
        copy = self._deployment_copy(item)
        copied = retention.migration_copy_key(prefix, copy) if copy is not None else None
        if copied is not None:
            self._listed_folder(copied)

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
            copied = self._copied_from(item, key)
            if copied is None:
                self._one_upload(item, key)
            else:  # the migration's copy of a deployment item: its file goes as its source's does
                self._one_upload(*copied)
        if item.get(raw_file_links.LINKED_FILES_MORE) is True:
            # (more files than the item records: its scope's upload folders are listed for review instead)
            for prefix in raw_file_links.upload_folders(item):
                self._listed_folder(prefix)
                self._listed_copy(item, prefix)

    def _one_upload(self, item: Mapping[str, Any], key: str) -> None:
        source = item_source(item)
        whole_source = self._run.get('field') == SOURCE_FIELD and source == self._run.get('source')
        # Default's own whole-source job (7.475.00): its own uploads and its own folder of the source (``ws/{d}/…``).
        named = job_scope(self._run) if whole_source else None
        if whole_source and not retention.is_deletable_upload(key, named):
            swept = retention.raw_source_prefix(source)
            if swept is not None and named is not None:
                swept = retention.migration_copy_key(swept, named)
            if swept is None or not key.startswith(swept):
                note_review_file(self._run, key)
        elif not whole_source:
            # (8.00.00, G91) rewritten without the erased records, else listed for review as before
            if not self._rewriter.rewrite(key, source):
                note_review_file(self._run, key)
        elif key not in self._uploads_done:
            self._run['deleted_objects'] += retention.delete_whole_upload(self._s3, self._bucket, key, named)
            self._uploads_done.add(key)
        self._copied_upload(item, key, whole_source)

    def _copied_upload(self, item: Mapping[str, Any], key: str, whole_source: bool) -> None:
        """The migration's copy of a deployment item's whole file (``retention.migration_copy_key``), treated as the
        file itself is (``_one_upload``): deleted by the whole-source erasure that deletes the deployment's CSV /
        JSON upload, left to that erasure's sweep of its folder's copy (``handler._sweep_raw``) when the file is under
        ``raw/{source}/``, else listed for review when the copy holds a file (``retention.holds_key``). Nothing for a
        key outside the deployment's roots (it has no copy) or with no migration copying."""
        copy = self._deployment_copy(item)
        copied = retention.migration_copy_key(key, copy) if copy is not None else None
        if copy is None or copied is None:
            return
        if whole_source and retention.is_deletable_upload(key):
            if copied not in self._uploads_done:
                self._run['deleted_objects'] += retention.delete_whole_upload_copy(self._s3, self._bucket, key, copy)
                self._uploads_done.add(copied)
            return
        swept = retention.raw_source_prefix(item_source(item)) if whole_source else None
        if swept is not None and key.startswith(swept):
            return
        self._rewritten_or_listed(copied, item_source(item))

    def _rewritten_or_listed(self, key: str, source: str) -> None:
        """(8.00.00, G91) ``key`` rewritten without the erased records (file_rewrite.py), else listed for review once
        a version holding data is at it (``_listed_key``)."""
        if not self._rewriter.rewrite(key, source):
            self._listed_key(key)
