"""A board row's raw copies go with it, and a late copy of an erased row too (8.00.00, G82; TENETS.md D5;
docs/feature-requests.md -> Raw copies).

A request and each +1 may keep raw copies (shared/feature_requests_raw.py), every version of one row in its own folder,
``raw/feature_requests/{YYYY}/{MM}/{DD}/{id}/`` (a workspace's under ``ws/{ws}/``). The boards are a workspace artifact
(D5): deleting one really deletes it, its derived copies included; but only voc-retention deletes under ``raw/`` (the
raw bucket's policy, lib/stacks/core-buckets.ts). So the routes that delete a row, or find their own archive of an
edit landed after an erasure changed the row (``archived_late``), put one **sweep row** naming the folders, then
invoke voc-retention asynchronously (mode ``MODE``) to empty them (jobs/retention/board_raw_gone.py):

    JOB#erasure / RAWGONE#{iso}#{random}            the deployment's
    WS#{ws}#JOB#erasure / RAWGONE#{iso}#{random}    a workspace's

The row sits in the scope's erasure job partition, which the erasure listings read by ``er_`` only (shared/
erasure_listing.py), a workspace's export reads by ``er_`` only, and a workspace's hard delete sweeps whole. It holds
``kind``, ``entries`` (each folder with its row's key), ``status`` (``pending`` until swept, then ``swept`` with the
entries removed: they name a +1's id, which may derive from its supporter's address), ``queued_at`` and, for a late
copy and an erasure's own guard, ``cutoff``: only the versions written up to it go. A deleted row's folder loses every
version up to the sweep, but for a +1 given again under its id meanwhile (the same person, ``support_id_for``), whose
folder keeps the versions from its new ``created_at`` on. An invoke that never runs is held in voc-retention's failure
record; the row stays pending and every later erasure by email or name of the scope sweeps it first
(jobs/retention/boards.py). Nothing here deletes anything.
"""
from __future__ import annotations

import os
import secrets
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import engagement_config
from shared.archive_keys import archive_key_stem
from shared.aws import invoke_lambda_async
from shared.erasure_jobs import job_partition
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.raw_versions import item_folder
from shared.tables import configured_table
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

__all__ = ['ERASED_AT', 'KIND_DELETED', 'KIND_ERASURE', 'KIND_LATE', 'MODE', 'STATUS_PENDING',
           'STATUS_SWEPT', 'SWEEP_PREFIX', 'delete_with_copies', 'delete_with_copies_found', 'folder_of', 'queue_sweep',
           'sweep_if_late']

#: voc-retention's mode for one sweep row (jobs/retention/handler.py).
MODE: Final = 'board_raw_gone'
SWEEP_PREFIX: Final = 'RAWGONE#'
#: (8.00.00, review cdk-02) Every attribute a sweep row may hold (``sweep_row``): the engagement role's one write in the
#: erasure job partitions is a PutItem of these alone (lib/stacks/api-participants-lambda.ts ``SWEEP_ROW_ATTRIBUTES``,
#: LOCKSTEP), so it can write no erasure job row.
SWEEP_ROW_ATTRIBUTES: Final = ('pk', 'sk', 'kind', 'entries', 'status', 'queued_at', 'cutoff', 'workspace_id')
#: A deleted row (every version up to the sweep); an edit's copy archived after an erasure changed the row (up to the
#: row's ``cutoff``); an erasure's own guard against a crash between its change and its second sweep (boards.py).
KIND_DELETED: Final = 'deleted'
KIND_LATE: Final = 'late'
KIND_ERASURE: Final = 'erasure'
KINDS: Final = frozenset({KIND_DELETED, KIND_LATE, KIND_ERASURE})
STATUS_PENDING: Final = 'pending'
STATUS_SWEPT: Final = 'swept'
#: The attribute an erasure stamps on a request or +1 it changes (jobs/retention/boards.py), which ``archived_late``
#: compares with the archived version's ``updated_at``.
ERASED_AT: Final = 'erased_at'
RETENTION_FUNCTION_ENV: Final = 'RETENTION_FUNCTION'


def folder_of(scope: WorkspaceScope | None, item_id: object, created_at: object) -> str | None:
    """The raw folder of the row ``item_id`` created at ``created_at`` in ``scope``: the folder its copies are written
    to (shared/feature_requests_raw.py, through shared/raw_versions.py ``item_folder``), None without a readable
    ``created_at``."""
    if not isinstance(created_at, str):
        return None
    try:
        day = datetime.fromisoformat(created_at.replace('Z', '+00:00')).date()
    except ValueError:
        return None
    return item_folder(FEATURE_REQUESTS_SOURCE, day, archive_key_stem(item_id), scope)


def entry(scope: WorkspaceScope | None, row: Mapping[str, Any]) -> dict[str, str] | None:
    """One sweep entry of a request (META) or +1 row: its folder and its key, None without a folder."""
    item_id = row.get('support_id') or row.get('request_id')
    folder = folder_of(scope, item_id, row.get('created_at'))
    if folder is None or not row.get('pk') or not row.get('sk'):
        return None
    return {'folder': folder, 'pk': str(row['pk']), 'sk': str(row['sk'])}


def sweep_row(scope: WorkspaceScope | None, kind: str, entries: Sequence[Mapping[str, str]], *,
              cutoff: str | None = None) -> dict[str, Any]:
    """The sweep row of ``entries`` in ``scope``'s erasure job partition (the module docstring)."""
    if kind not in KINDS or not entries:
        raise ValueError(f'not a sweep row: {kind!r}')
    at = now_iso()
    row: dict[str, Any] = {'pk': job_partition(scope), 'sk': f'{SWEEP_PREFIX}{at}#{secrets.token_hex(4)}',
                           'kind': kind, 'entries': [dict(each) for each in entries], 'status': STATUS_PENDING,
                           'queued_at': at}
    if cutoff is not None:
        row['cutoff'] = cutoff
    if scope is not None:
        row['workspace_id'] = scope.ws
    # The engagement role may PutItem these attributes alone (the grant's dynamodb:Attributes, LOCKSTEP): the row is
    # built from that list, so an attribute added above without it never reaches DynamoDB as an AccessDenied.
    return {name: row[name] for name in SWEEP_ROW_ATTRIBUTES if name in row}


def queue_sweep(aggregates: Any, scope: WorkspaceScope | None, kind: str, rows: Sequence[Mapping[str, Any]], *,
                cutoff: str | None = None) -> dict[str, Any] | None:
    """Put the sweep row of ``rows`` (those with a folder) through ``scope``'s view of voc-aggregates (a workspace's
    refuses a key outside it); the row, or None when no row has one. A failed put raises: a delete route calls this
    before its delete, so nothing is deleted without its sweep row."""
    entries = [each for each in (entry(scope, row) for row in rows) if each is not None]
    if not entries:
        return None
    row = sweep_row(scope, kind, entries, cutoff=cutoff)
    table_view(scope, aggregates).put_item(row, ConditionExpression='attribute_not_exists(pk)')
    return row


def run_sweep(row: Mapping[str, Any] | None, scope: WorkspaceScope | None) -> None:
    """Invoke voc-retention for a queued sweep row (none: nothing); a failed invoke is logged and leaves the row
    pending for the next erasure of the scope (voc-retention's failure record holds an invoke that never ran)."""
    if row is None:
        return
    function = os.environ.get(RETENTION_FUNCTION_ENV, '')
    if not function:
        logger.warning('Board raw copies not swept now', extra={'kind': row.get('kind'), 'error_type': 'NotConfigured'})
        return
    event: dict[str, Any] = {'mode': MODE, 'sweep': row['sk'], **({'workspace_id': scope.ws} if scope else {})}
    try:
        invoke_lambda_async(function, event)
    except (ClientError, BotoCoreError) as exc:   # the row stays pending: the next erasure of the scope sweeps it
        logger.warning('Board raw copies not swept now', extra={'kind': row.get('kind'),
                                                                'error_type': type(exc).__name__})


def delete_with_copies(scope: WorkspaceScope | None, rows: Sequence[Mapping[str, Any]],
                       delete: Callable[[], object]) -> None:
    """A delete of ``rows`` (a request with its +1s, or one +1) that takes their raw copies with it: the sweep row
    first, then ``delete``, then the sweep (after the delete: a sweep of a row still standing takes nothing,
    jobs/retention/board_raw_gone.py)."""
    row = queue_sweep(_aggregates(), scope, KIND_DELETED, rows)
    delete()
    run_sweep(row, scope)


#: (8.00.00 review) A sweep row's entries at most (each a folder and a key, about 250 bytes): a request with thousands
#: of +1s is queued in several rows, each well under DynamoDB's 400 KB item limit.
MAX_SWEEP_ENTRIES: Final = 1_000


def delete_with_copies_found(scope: WorkspaceScope | None, rows: Sequence[Mapping[str, Any]],
                             delete: Callable[[Callable[[Sequence[Mapping[str, Any]]], None]], object]) -> None:
    """``delete_with_copies`` for a delete that finds more rows itself (a request's: shared/feature_requests_store.py
    ``delete_request``): ``rows``' sweep row first, then ``delete`` run with a hook it calls with each set of rows it
    is about to delete, whose sweep rows (``MAX_SWEEP_ENTRIES`` entries each) are put before they go; then every
    sweep. So every +1 the delete removes has its raw copies swept, however many and however late it landed (8.00.00
    review: a capped read before the delete's mark left the rest, past 2,000 or given meanwhile, for good, D5)."""
    aggregates = _aggregates()
    queued = [queue_sweep(aggregates, scope, KIND_DELETED, rows)]

    def found(more: Sequence[Mapping[str, Any]]) -> None:
        queued.extend(queue_sweep(aggregates, scope, KIND_DELETED, more[start:start + MAX_SWEEP_ENTRIES])
                      for start in range(0, len(more), MAX_SWEEP_ENTRIES))

    delete(found)
    for row in queued:
        run_sweep(row, scope)


def sweep_if_late(scope: WorkspaceScope | None, archived: Mapping[str, Any], current: Mapping[str, Any] | None) -> bool:
    """After a route archived ``archived``: when the row read again (``current``) says the copy came late
    (``archived_late``), its folder is swept, every version up to now (the row gone: as a deleted row's). Whether it
    was."""
    if not archived_late(archived, current):
        return False
    aggregates = _aggregates()
    if current is None:
        row = queue_sweep(aggregates, scope, KIND_DELETED, [archived])
    else:
        row = queue_sweep(aggregates, scope, KIND_LATE, [archived], cutoff=now_iso())
    run_sweep(row, scope)
    return row is not None


def _aggregates() -> Any:
    """The engagement API's voc-aggregates (shared/engagement_config.py), a ConfigurationError (500) when unset."""
    return configured_table(engagement_config.aggregates_table(), 'Aggregates')


def archived_late(archived: Mapping[str, Any], current: Mapping[str, Any] | None) -> bool:
    """Whether a copy just archived of ``archived`` may hold what an erasure removed: the row is gone since (a delete,
    or a +1's re-key), or an erasure changed it after the version archived was written (``ERASED_AT`` past its
    ``updated_at``)."""
    if current is None:
        return True
    erased_at, written = current.get(ERASED_AT), archived.get('updated_at') or archived.get('created_at')
    return isinstance(erased_at, str) and (not isinstance(written, str) or erased_at >= written)
