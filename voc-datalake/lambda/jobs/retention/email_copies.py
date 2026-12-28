"""voc-retention: an email's own copies outside its feedback item (8.00.00, G66 and G67; TENETS.md D5;
docs/email-intake.md#erasure-of-the-copies).

What the email inbox keeps of one accepted email beside its item (email_intake/intake.py):

- its original, attachments included and unredacted, under ``inbound-raw/<item id>/`` in the inbound bucket (a
  workspace's ``inbound-raw/ws/<ws>/<item id>/`` since 8.00.00; shared/email_intake_keys.py ``original_prefix``),
  expired by the bucket's 90-day lifecycle;
- its content row in voc-watermarks (``email_intake#content#<hash of sender|content hash>``, 14 days): the sender's
  address hashed with the email's content hash, which the item keeps as ``metadata.message_hash``;
- under ``pii: allow``, its raw copy in the raw lake (``raw/email_intake/…/<item id>/<sha16>.eml``), which the item's
  ``s3_raw_uri`` names, so it goes with the item already (shared/retention.py ``delete_item``); a filtered email's
  copy, and a copy whose item was never queued, are named by no item.

Two ways reach them:

1. **The item path** (``reach_item``, from copies.py ``ItemDeleter``, after the item's tombstone and before the item):
   every run that deletes an ``email_intake`` item, whatever matched it (a window, an erasure by any field), deletes
   every version under the item's original folder and, when the item keeps its sender's address (``metadata.email``,
   a source under ``pii: allow``), its content row, rebuilt from the address and ``metadata.message_hash``, with its
   directory rows in a workspace (both listings: a row listed before 8.00.00 is in ``WS#{ws}#WATERMARK_KEYS``). A
   forward's item keeps the original author's address while its content row is the forwarder's: not that person's,
   left to its ``ttl``. A workspace item written before 8.00.00 has its original at the deployment's shape, one object
   for every workspace the email reached: a deployment-wide run deletes it (it reaches the person wherever they are);
   a job that names one workspace lists it for review instead (it never deletes another workspace's copy, D8).
2. **The index path** (``erase_indexed``, from email_senders.py, an erasure by email): the intake names every copy
   under each person the email names (its sender, a forward's original author) before it queues the message
   (email_intake/state.py ``record_copies``): the day's copies row (the originals, its ``ttl`` past theirs) and the
   month's raw copies row (the raw-lake copies no item may name, kept with no ``ttl`` as the copies are). The erasure
   reads the address's rows of every day an original can still exist (``COPIES_ERASURE_DAYS``) and every month since
   the first that has any (``erasure_months``), one BatchGetItem per 100 keys, deletes every version of each copy a
   row names (an original's folder in the inbound bucket, a raw copy's key in the raw bucket), each with a tombstone
   first (``AUDIT#tombstone#email_intake`` / ``original#<item id>`` or ``rawcopy#<item id>``, a workspace's
   ``{ws}#…``), then the row and, in a workspace, its directory row. So a redacted item's original, which keeps the
   address the item does not, is reached too. A key a row names outside the shape of its own scope (another
   workspace's, a ``..``) is listed for review, never deleted.

Counted on the job and audit rows: ``email_copies_deleted`` (the objects both paths deleted, also in
``deleted_objects``) and ``email_content_rows_deleted`` (the content rows that existed). Without the inbound bucket
(``INBOUND_EMAIL_BUCKET``: a deployment without ``-c inboundEmailDomain``) or voc-watermarks (``EMAIL_SENDERS_TABLE``)
the part that needs it does nothing.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from datetime import date
from typing import Any, Final

# ``copies`` as a module: copies.py's ItemDeleter imports this one, so its names are read at call time.
from jobs.retention import copies, workspaces
from jobs.retention.runs import note_review_file
from shared import retention
from shared.email_intake_keys import (
    COPIES_ERASURE_DAYS,
    INBOUND_RAW_PREFIX,
    content_tail,
    copies_tail,
    directory_key,
    erasure_days,
    erasure_months,
    legacy_directory_key,
    original_prefix,
    raw_copies_tail,
    row_key,
    sender_address_of,
)
from shared.email_intake_settings import EMAIL_INTAKE_SOURCE
from shared.ingest_tables import table_view
from shared.raw_versions import raw_root
from shared.row_ids import HEX32_RE
from shared.timestamps import now_iso
from shared.ws_repo import WATERMARK_PARTITION, WorkspaceScope

__all__ = ['CONTENT_ROWS_COUNTER', 'COPIES_COUNTER', 'INBOUND_BUCKET_ENV', 'STORE_WATERMARKS', 'EmailCopies',
           'inbound_bucket']

#: The inbound bucket's name (lib/stacks/retention-email-copies.ts sets it with the email inbox).
INBOUND_BUCKET_ENV: Final = 'INBOUND_EMAIL_BUCKET'
#: voc-watermarks' key in the run's tables (email_senders.py's ``STORE_WATERMARKS`` is this one).
STORE_WATERMARKS: Final = 'watermarks'
COPIES_COUNTER: Final = retention.EMAIL_COPIES_COUNTER
CONTENT_ROWS_COUNTER: Final = retention.EMAIL_CONTENT_ROW_COUNTER
#: The store a copy's tombstone names (the item's own tombstone names ``feedback``).
TOMBSTONE_STORE: Final = 'email_copies'
#: An email item's id (email_intake/intake.py ``_item_id``: ``em_`` and 32 hex characters).
_ITEM_ID_RE: Final = re.compile(r'\Aem_[0-9a-f]{32}\Z')
#: A content hash as the intake keeps it (``metadata.message_hash``, text_cleanup.py ``content_hash``).
_CONTENT_HASH_RE: Final = HEX32_RE
_RAW_COPY_SUFFIX: Final = '.eml'


def inbound_bucket() -> str:
    """The inbound bucket the worker was handed, '' without the email inbox."""
    return os.environ.get(INBOUND_BUCKET_ENV, '')


class EmailCopies:
    """One run's reach to the email copies outside an item (the module docstring), counting into ``run``."""

    def __init__(self, run: dict[str, Any], s3: Any, tables: Mapping[str, Any], *, inbound: str,
                 raw_bucket: str) -> None:
        self._run, self._s3, self._tables = run, s3, tables
        self._inbound, self._raw_bucket = inbound, raw_bucket

    # -- the item path -------------------------------------------------------------------------

    def reach_item(self, item: Mapping[str, Any]) -> None:
        """An ``email_intake`` item's original folder and content row, before the item goes (nothing for another
        source's item)."""
        if item.get('source_platform') != EMAIL_INTAKE_SOURCE:
            return
        scope = retention.item_scope(item)
        item_id = item.get('source_id')
        if isinstance(item_id, str) and _ITEM_ID_RE.match(item_id):
            self._item_originals(item_id, scope)
        self._content_row(item, scope)

    def _item_originals(self, item_id: str, scope: WorkspaceScope | None) -> None:
        if not self._inbound:
            return
        self._delete_folder(original_prefix(item_id, scope))
        if scope is None:
            return
        # A workspace item of before 8.00.00: its original is at the deployment's shape, shared by every workspace the
        # email reached (the module docstring).
        shared = original_prefix(item_id, None)
        if workspaces.named(self._run) is None:
            self._delete_folder(shared)
        elif retention.holds_files(self._s3, self._inbound, shared):
            note_review_file(self._run, shared)

    def _content_row(self, item: Mapping[str, Any], scope: WorkspaceScope | None) -> None:
        watermarks = self._tables.get(STORE_WATERMARKS)
        metadata = item.get('metadata')
        if watermarks is None or not isinstance(metadata, Mapping):
            return
        message_hash, email = metadata.get('message_hash'), metadata.get('email')
        address = sender_address_of(email) if isinstance(email, str) else None
        if address is None or not isinstance(message_hash, str) or not _CONTENT_HASH_RE.match(message_hash):
            return
        tail = content_tail(address, message_hash)
        gone = table_view(scope, watermarks, WATERMARK_PARTITION).delete_item(
            row_key(tail, scope), ReturnValues='ALL_OLD').get('Attributes')
        if gone:
            workspaces.count(self._run, CONTENT_ROWS_COUNTER)
        self._unlist(tail, scope)

    # -- the index path ------------------------------------------------------------------------

    def erase_indexed(self, address: str, scope: WorkspaceScope | None, today: date) -> None:
        """Every copy ``scope``'s copies rows of ``address`` name, then the rows (the module docstring)."""
        watermarks = self._tables.get(STORE_WATERMARKS)
        if watermarks is None:
            return
        tails = [copies_tail(address, day) for day in erasure_days(today, COPIES_ERASURE_DAYS)]
        tails += [raw_copies_tail(address, month) for month in erasure_months(today)]
        keys = {row_key(tail, scope)[WATERMARK_PARTITION]: tail for tail in tails}
        view = table_view(scope, watermarks, WATERMARK_PARTITION)
        rows = view.batch_get_item([{WATERMARK_PARTITION: source} for source in keys])
        for row in sorted(rows, key=lambda found: str(found[WATERMARK_PARTITION])):
            source = str(row[WATERMARK_PARTITION])
            for key in sorted(str(named) for named in row.get('keys') or ()):
                self._erase_named(key, scope)
            view.delete_item({WATERMARK_PARTITION: source})
            self._unlist(keys[source], scope)

    def _erase_named(self, key: str, scope: WorkspaceScope | None) -> None:
        """One copy a row names: deleted when it has its scope's own shape, else listed for review."""
        item_id = _original_id(key, scope)
        if item_id is not None and self._inbound:
            self._tombstone(f'original#{item_id}', scope)
            self._delete_folder(key)
            return
        item_id = _raw_copy_id(key, scope)
        if item_id is not None and self._raw_bucket:
            self._tombstone(f'rawcopy#{item_id}', scope)
            self._count(retention.delete_key_versions(self._s3, self._raw_bucket, key))
            return
        note_review_file(self._run, key)

    # -- shared steps -------------------------------------------------------------------------

    def _delete_folder(self, prefix: str) -> None:
        self._count(retention.delete_prefix_versions(self._s3, self._inbound, prefix))

    def _count(self, objects: int) -> None:
        self._run['deleted_objects'] += objects
        workspaces.count(self._run, COPIES_COUNTER, objects)

    def _tombstone(self, record_id: str, scope: WorkspaceScope | None) -> None:
        """The copy's record, before its delete (as an item's tombstone before the item): no content, no address."""
        record = copies.tombstone_record(self._run, EMAIL_INTAKE_SOURCE, record_id, TOMBSTONE_STORE, now_iso(), scope)
        self._tables['aggregates'].put_item(Item=record)

    def _unlist(self, tail: str, scope: WorkspaceScope | None) -> None:
        """A workspace row's directory rows, in the senders' listing and where a row of before 8.00.00 is: a delete
        of a key that is not there is a no-op."""
        if scope is None:
            return
        view = table_view(scope, self._tables['aggregates'])
        view.delete_item(directory_key(scope, tail))
        view.delete_item(legacy_directory_key(scope, tail))


def _original_id(key: str, scope: WorkspaceScope | None) -> str | None:
    """The item id of an original folder of ``scope``'s own shape (``original_prefix``), else None."""
    if not key.startswith(INBOUND_RAW_PREFIX) or not key.endswith('/'):
        return None
    item_id = key.rstrip('/').rpartition('/')[2]
    return item_id if _ITEM_ID_RE.match(item_id) and original_prefix(item_id, scope) == key else None


def _raw_copy_id(key: str, scope: WorkspaceScope | None) -> str | None:
    """The item id of a raw-lake ``.eml`` copy under ``scope``'s own ``email_intake/`` folder
    (``…/<item id>/<sha16>.eml``, email_intake/raw_keep.py), else None."""
    root = f'{raw_root(scope)}{EMAIL_INTAKE_SOURCE}/'
    parts = key.split('/')
    if not key.startswith(root) or not key.endswith(_RAW_COPY_SUFFIX) or '..' in parts:
        return None
    item_id = parts[-2]
    return item_id if _ITEM_ID_RE.match(item_id) else None
