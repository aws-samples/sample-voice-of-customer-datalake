"""voc-retention: the board sweep rows, a deleted row's raw copies and a late copy of an erased one (8.00.00, G82; TENETS
D5; docs/feature-requests.md -> Raw copies; shared/feature_requests_raw_gone.py writes the rows).

One sweep row names folders under its scope's ``raw/feature_requests/`` (a workspace's ``ws/{ws}/raw/…``) with the key
of the row each holds. Each folder loses its versions (and delete markers) last modified up to the entry's cutoff:

- ``deleted`` (a route deleted the row): up to now, but when a row stands at the key again (a +1 given again under its
  id, ``support_id_for``; or a delete that failed after its sweep row was put) only up to that row's ``created_at``,
  so its own copies stay (a failed delete loses nothing); a standing row with no readable ``created_at`` leaves the
  folder unswept and the sweep row pending (logged), for a later sweep;
- ``late`` (a route archived the row after an erasure changed it): up to the row's ``cutoff``, the route's read;
- ``erasure`` (boards.py's crash guard, closed by its own job after its second sweep): up to its ``cutoff`` (the guard
  put plus ``ERASURE_GRACE``), or now when sooner; a guard whose cutoff is still ahead stays pending once swept.

While the migration copies into default, a deployment folder's copy there (``ws/{d}/raw/…``) goes the same way. Then
the row is closed: ``status`` ``swept``, its ``entries`` removed (they name a +1's id), ``swept_at`` and the count kept
(``close``). An entry outside its row's scope (a folder or a key of another place) is never swept, and is logged.

``handle`` runs one row (the mode ``board_raw_gone``, the route's invoke); ``drain`` runs every pending row of the
scopes an erasure reaches (boards.py, first, so a row whose invoke never ran is swept at the latest by the next erasure
of its scope). Load: per row one GetItem (``handle``) or one Query page per 1,000 rows of a scope's job partition
(``drain``), per entry one GetItem (``deleted``) and one ListObjectVersions page per 1,000 versions and one
DeleteObjects per page that deletes, then one UpdateItem. IAM: the grants the worker holds already (aggregates
Query/Get/Update, voc-feature-requests GetItem, the raw bucket's listing and version deletes).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError

from jobs.retention.workspaces import every_listed_workspace
from shared import retention
from shared.aws import is_conditional_check_failure
from shared.dynamo_paging import query_all
from shared.erasure_jobs import job_partition
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE
from shared.feature_requests_raw_gone import (
    KIND_DELETED,
    KIND_ERASURE,
    KIND_LATE,
    MODE,
    STATUS_PENDING,
    STATUS_SWEPT,
    SWEEP_PREFIX,
)
from shared.logging import logger
from shared.platform_workspaces import migrating_default
from shared.raw_versions import raw_root
from shared.timestamps import now_iso, parse_iso
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, has_plain_segments, scope_from_message

__all__ = ['ERASURE_GRACE', 'MODE', 'close', 'default_copy', 'drain', 'erasure_scopes', 'handle']

#: How long after an erasure's guard is put the versions it covers were archived: the longest a worker invocation runs.
ERASURE_GRACE: Final = timedelta(minutes=15)


def handle(event: Mapping[str, Any], tables: Mapping[str, Any], s3: Any, bucket: str,
           copy: WorkspaceScope | None) -> dict[str, Any]:
    """The route's invoke: the one sweep row the event names, in the event's scope (``workspace_id``)."""
    scope = scope_from_message(event) if event.get('workspace_id') else None
    sk = event.get('sweep')
    if not isinstance(sk, str) or not sk.startswith(SWEEP_PREFIX):
        logger.error('Board sweep event without a sweep row')
        return {'status': 'ignored'}
    aggregates = tables['aggregates']
    row = aggregates.get_item(Key={'pk': job_partition(scope), 'sk': sk}, ConsistentRead=True).get('Item')
    if not isinstance(row, dict) or row.get('status') != STATUS_PENDING:
        return {'status': 'nothing'}
    # While the migration copies into default (it holds no lock here, as an erasure does) a deployment row is swept and
    # left pending: the next erasure, which holds the migration lock, sweeps it again (a version copied meanwhile).
    copy = None if scope is not None else copy
    deleted = Sweeper(tables, s3, bucket, scope, copy, keep=copy is not None).run(row)
    return {'status': 'swept', 'deleted_objects': deleted}


def drain(tables: Mapping[str, Any], s3: Any, bucket: str, scopes: Iterable[WorkspaceScope | None],
          copy: WorkspaceScope | None) -> int:
    """Every pending sweep row of ``scopes`` (an erasure's, before its boards); the files deleted."""
    deleted = 0
    for scope in scopes:
        rows = query_all(tables['aggregates'], {
            'KeyConditionExpression': Key('pk').eq(job_partition(scope)) & Key('sk').begins_with(SWEEP_PREFIX),
            'FilterExpression': Attr('status').eq(STATUS_PENDING), 'ConsistentRead': True})
        sweeper = Sweeper(tables, s3, bucket, scope, None if scope is not None else copy)
        for row in rows:
            deleted += sweeper.run(row)
    return deleted


def erasure_scopes(scope: WorkspaceScope | None, listing: Any) -> list[WorkspaceScope | None]:
    """The scopes an erasure's boards reach: a workspace job its own; the deployment's its own and every listed
    workspace's (its Scan reaches every workspace's boards; one listing page per 1,000 workspaces or 1 MB, then one Query
    per workspace)."""
    if scope is not None:
        return [scope]
    return [None] if listing is None else [None, *every_listed_workspace(listing)]


def default_copy(listing: Any) -> WorkspaceScope | None:
    """The default the migration copies the deployment's ``raw/`` into, while it does (shared/platform_workspaces.py
    ``migrating_default``), else None."""
    ws = migrating_default(listing) if listing is not None else None
    return None if ws is None else scope_from_message({WORKSPACE_FIELD: ws})


def close(aggregates: Any, row: Mapping[str, Any], deleted: int = 0) -> None:
    """The row swept: its entries removed, ``swept_at`` and the count kept; only while it is still pending."""
    try:
        aggregates.update_item(
            Key={'pk': row['pk'], 'sk': row['sk']}, ConditionExpression='#s = :pending',
            UpdateExpression='SET #s = :swept, swept_at = :at, deleted_objects = :n REMOVE entries',
            ExpressionAttributeNames={'#s': 'status'},
            ExpressionAttributeValues={':pending': STATUS_PENDING, ':swept': STATUS_SWEPT, ':at': now_iso(),
                                       ':n': deleted})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        # closed meanwhile (another sweep of it, or its own job)


class _Undecided:
    """``Sweeper._until``'s answer for an entry whose folder it cannot bound: the row stays pending."""


_UNDECIDED: Final = _Undecided()


class Sweeper:
    """Sweeps the rows of one scope (the module docstring)."""

    def __init__(self, tables: Mapping[str, Any], s3: Any, bucket: str, scope: WorkspaceScope | None,
                 copy: WorkspaceScope | None, *, keep: bool = False) -> None:
        self._keep = keep
        self._boards, self._aggregates = tables[FEATURE_REQUESTS_SOURCE], tables['aggregates']
        self._s3, self._bucket, self._scope, self._copy = s3, bucket, scope, copy
        self._root = f'{raw_root(scope)}{FEATURE_REQUESTS_SOURCE}/'

    def run(self, row: Mapping[str, Any]) -> int:
        """One row's folders swept, then the row closed (a guard whose cutoff is still ahead stays pending, and every row
        while ``keep``). A ``deleted`` entry whose folder the sweep cannot bound (a row stands at its key with no
        readable ``created_at``) is left, logged, and keeps the row pending, so a later sweep tries it again instead of
        closing a row that no longer says its folder was never swept."""
        now = datetime.now(UTC)
        kind, cutoff = row.get('kind'), parse_iso(row.get('cutoff'))
        deleted, undecided = 0, False
        for entry in row.get('entries') or []:
            if not self._ours(entry):
                logger.warning('A board sweep entry outside its scope is left', extra={'kind': str(kind)})
                continue
            until = self._until(kind, cutoff, entry, now)
            if isinstance(until, _Undecided):
                logger.warning('A board sweep entry whose standing row has no readable created_at is left pending',
                               extra={'kind': str(kind)})
                undecided = True
                continue
            if until is None:
                continue
            for folder in self._folders(str(entry['folder'])):
                deleted += sweep_folder(self._s3, self._bucket, folder, until)
        if not (self._keep or undecided or (kind == KIND_ERASURE and cutoff is not None and cutoff > now)):
            close(self._aggregates, row, deleted)
        return deleted

    def _ours(self, entry: object) -> bool:
        """An entry whose folder is a folder (``/``-ended, plain segments) under the scope's boards folder and whose key
        is the scope's."""
        if not isinstance(entry, Mapping):
            return False
        folder = str(entry.get('folder', ''))
        if not (folder.startswith(self._root) and folder.endswith('/') and has_plain_segments(folder[:-1])):
            return False
        try:
            return retention.item_scope(entry) == self._scope and bool(entry.get('sk'))
        except ValueError:
            return False

    def _until(self, kind: object, cutoff: datetime | None, entry: Mapping[str, Any],
               now: datetime) -> datetime | _Undecided | None:
        """The last modification time the entry's folder loses (None: nothing; ``_Undecided``: a ``deleted`` entry
        whose standing row has no readable ``created_at``, so no bound keeps that row's own copies)."""
        if kind == KIND_DELETED:
            standing = self._boards.get_item(Key={'pk': entry['pk'], 'sk': entry['sk']}, ConsistentRead=True,
                                             ProjectionExpression='created_at').get('Item')
            if standing is None:
                return now
            created = parse_iso(standing.get('created_at'))
            return _UNDECIDED if created is None else min(now, created - timedelta(microseconds=1))
        if kind in (KIND_LATE, KIND_ERASURE) and cutoff is not None:
            return min(now, cutoff)
        return None

    def _folders(self, folder: str) -> list[str]:
        """The folder, and first its copy in the migrating default (a deployment folder only)."""
        copied = retention.migration_copy_key(folder, self._copy) if self._copy is not None else None
        return ([copied] if copied is not None else []) + [folder]


def sweep_folder(s3: Any, bucket: str, folder: str, until: datetime) -> int:
    """Every version and delete marker under ``folder`` last modified up to ``until`` (shared/retention.py, the one
    deleter of raw versions); the files that lost a version holding data."""
    return retention.delete_prefix_versions_until(s3, bucket, folder, until)
