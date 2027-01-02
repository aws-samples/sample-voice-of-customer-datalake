"""A workspace's hard delete: its request, its job row, its cancel and resume (docs/multi-workspace.md, "Export and
delete", steps 3 and 4; decision 17).

Shared by the workspaces API (``POST /me/workspaces/current/delete``, ``POST /platform/workspaces/{ws}/delete/resume``
and ``…/delete/cancel``, lambda/api/workspaces_handler.py) and the delete job (``voc-workspace-delete``,
lambda/jobs/workspace_delete/). Its rows, all in voc-workspaces::

    WSDELETE                / {ws}             the job: status, phase, generation, progress_at, checkpoint, counts,
                                               requested_at, deleting_at, fence_at, requested_by_sub, platform_admin,
                                               legal_basis, name, slug, listing_sk, workspace_id, error,
                                               started_at, completed_at, cancelled_at, resumes, request_token: kept
                                               for good
    WS#{ws}                 / WSDELETE_DROPS   dropped: the messages the processor dropped while the workspace was
                                               not active (``count_dropped``); put at 0 by the request, deleted by a
                                               cancel and swept by the delete with the workspace's control rows
    WSDELETE                / {ws}#STALE       stale_days: the days of the stream records the aggregator skipped while
                                               the workspace was not active (8.00.00, G114), taken out as the rebuild
                                               after a cancel recounts them; kept for good beside the job row
    AUDIT#workspace-deletes / {iso}#{random}   kind requested, cancelled, resumed or completed: the workspace's id,
                                               name and slug, the actor, the basis, the counts; never a row's content
    AUDIT#WS#{ws}           / {iso}#{random}   kind workspace_delete_requested or workspace_delete_cancelled

* **The request** (a member admin, or an entered platform admin: the route's gate): the slug typed exactly and a
  basis (shared/legal_basis.py ``required_legal_basis``); the workspace's export lock and its erasure lock taken for
  ``delete-{ws}`` (409 while an export or an erasure holds one: ``DeleteBlocked``), then ONE transaction: ``META``
  and the listing row ``active`` → ``deleting`` with ``deleting_at``, the job row (conditional: no row, or a cancelled
  one, so it is also the one-delete-per-workspace lock), the drop counter at 0 and both audit rows, sent with a
  ``ClientRequestToken``, also stored on the job row (``request_token``). On any error of it the job row is read: one
  that is this request's own (its token alone: the transaction committed, its answer lost or a retry meeting its own
  rows) goes on
  to the invoke; a repeat whose transaction met another request's job answers that job (idempotent). With no job row,
  the row is read again after ``CONFIRM_FAILURE_WAIT_SECONDS`` (a concurrent request's transaction, or this one's own, still
  landing) before the locks this request took are freed and the error raised, so a request whose transaction
  commits just after this one's failure keeps them (a narrower window, not a proof: a commit later than the wait
  can still find its locks freed). Once the workspace reads ``deleting`` every route, this one too, answers
  the workspace's one 404. Then the job's asynchronous invoke with ``{workspace_id}`` only.
* **The fence**: the job deletes nothing before ``fence_at`` (``deleting_at`` + ``FENCE``: the writers' 300 s status
  cache, one 15-minute invocation and a minute, shared/ws_repo.py ``ACTIVE_STATUS_TTL_SECONDS``). The fence ends when
  the job moves its row ``waiting`` → ``running`` (``begin_sweeps``, conditional), the same row a cancel moves: of
  the two, exactly one wins.
* **Cancel** (a platform admin, until the job begins deleting: its row still in the ``fence`` phase, also past
  ``fence_at`` when the job never began): one transaction: the row ``waiting`` (or ``failed`` while still in the
  fence phase) → ``cancelled``, ``META`` and the listing row back to ``active`` (each only from ``deleting``,
  the listing row's condition 7.497.00's), both audit rows; then both
  locks are freed. (8.00.00, G107) The messages that arrived meanwhile were HELD, not dropped (shared/
  held_messages.py: the processor keeps each in the workspace's own ``WS#{ws}`` / ``HELD#…`` rows while this row is
  cancellable), so the cancel's transaction marks ``held_replay`` ``pending`` and then asks the delete job to send
  them back to the processing queue (``start_replay``; the job records ``held_replay`` ``completed`` with its counts
  and an audit row). The processor still drops a message it cannot hold (the hard delete off, one too large to hold,
  one of a delete past its fence) and
  adds it to the workspace's drop counter (``count_dropped``, once per SQS batch per workspace, only
  while the counter exists), and the cancel's audit rows record the count it read (``dropped_messages``), then the
  same transaction deletes the counter. It is a lower bound: counting is best effort, and a batch that lands after
  the cancel's read (a container keeps the not-active status up to 30 s, shared/ws_repo.py
  ``INACTIVE_STATUS_TTL_SECONDS``) is not counted. The completed audit row carries the count the delete read when it
  swept the counter, a lower bound too. The counters are
  marked for a rebuild (``counters_rebuild`` ``{status: pending, requested_at}``, 8.00.00, G114): the aggregator
  recorded the day of every stream record it skipped while the workspace was not active (shared/stale_counter_days.py),
  and
  the daily ``voc-aggregates-rebuild`` run (jobs/aggregates_check/after_cancel.py) rebuilds those days once each has
  ended and settled, one job at a time, recording each job's id and its outcome on this row; no operator step.
* **Resume** (a platform admin): a ``failed`` job, or one whose ``progress_at`` is older than ``STALE_AFTER`` (an
  invocation the timeout killed, a hand-over dropped), is invoked again from its checkpoint, the next generation.
* **The generation claim**: invocation ``g`` claims the row only at generation ``g - 1`` (none for 0) while it is
  ``waiting`` or ``running`` and moved within ``STALE_AFTER`` (created within it, for 0), so a duplicate, stale or late
  delivery changes nothing.
"""
from __future__ import annotations

import functools
import json
import os
import sys
import time
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import migration_freeze, migration_lock, migration_mark, ops_alerts
from shared.audit_rows import put_new_audit_row
from shared.aws import cancelled_by_condition, consistent_item, is_conditional_check_failure
from shared.digests import SHA256_HEX_RE
from shared.dynamo_values import plain
from shared.erasure_jobs import acquire_lock, lock_holder, release_lock, release_quietly
from shared.exceptions import AuthorizationError, ConflictError, NotFoundError, ServiceError, ValidationError
from shared.export_jobs import DELETE_HOLDER_PREFIX, ERASURE_HOLDER_PREFIX, progress_stalled
from shared.legal_basis import required_legal_basis, required_review_ticket
from shared.logging import logger, metrics
from shared.migration_lock import MIGRATION_HOLDER_PREFIX
from shared.model_pick import DEPLOYMENT_DIMENSION, deployment_of
from shared.platform_workspaces import LISTING_PK, listing_sort_key
from shared.request_body import reject_unknown_fields
from shared.source_erasure import STALE_AFTER
from shared.status_words import COMPLETED, FAILED, RUNNING
from shared.update_expressions import set_clause
from shared.workspace import ACTIVE, WorkspaceContext, audit_key, audit_sort_key, is_workspace_id
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG, MIGRATING
from shared.workspace_routing import workspace_payload
from shared.ws_repo import (
    DELETING,
    WORKSPACE_FIELD,
    WorkspaceScope,
    WorkspaceTable,
    erasure_job_pk,
    export_job_pk,
    scope_from_message,
)

__all__ = [
    'begin_sweeps',
    'cancel_delete',
    'claim_generation',
    'count_dropped',
    'finish_job',
    'hard_delete_enabled',
    'parse_delete_request',
    'read_delete',
    'rebuild_state',
    'rebuild_unfinished',
    'record_progress',
    'record_replay',
    'request_delete',
    'require_hard_delete',
    'resume_delete',
    'write_rebuild_state',
]

#: The job rows' partition and the platform audit partition (voc-workspaces).
JOB_PARTITION: Final = 'WSDELETE'
AUDIT_PARTITION: Final = 'AUDIT#workspace-deletes'
#: How long after ``deleting_at`` the job waits before it deletes anything (the module docstring).
FENCE: Final = timedelta(minutes=21)
WAITING: Final = 'waiting'
CANCELLED: Final = 'cancelled'
#: The phase of a job that has deleted nothing yet (the job's first phase).
PHASE_FENCE: Final = 'fence'
#: The kinds of the audit rows (``AUDIT#WS#{ws}`` and ``AUDIT_PARTITION``).
WORKSPACE_DELETE_REQUESTED: Final = 'workspace_delete_requested'
WORKSPACE_DELETE_CANCELLED: Final = 'workspace_delete_cancelled'
REQUESTED: Final = 'requested'
CANCELLED_KIND: Final = 'cancelled'
RESUMED: Final = 'resumed'
#: The 400s and 409s of the routes.
SLUG_MISMATCH: Final = "Type the workspace's slug exactly to confirm the delete"
CHANGED_MEANWHILE: Final = 'The workspace changed while the delete was being requested. Reload and try again'
TOO_LATE_TO_CANCEL: Final = 'The delete has begun deleting: it can no longer be cancelled'
#: 7.497.00: a start refused by the listing row alone (META active, the listing row not: a marked default before the
#: cut-over opens its writes), and a cancel refused by the listing row alone (it is no longer `deleting`).
LISTING_NOT_ACTIVE: Final = ("This workspace is still being set up by the deployment's move into workspaces: it can be "
                             'deleted once that move opens it to writes')
LISTING_OUT_OF_STEP: Final = ("The delete was not cancelled: the workspace's listing row no longer reads deleting, "
                              'and the delete still runs when its waiting period ends. Ask an operator to find why '
                              'the row moved before then (one reading migrating is the deployment\'s move and must '
                              'not be set back), then cancel again')
NOT_RESUMABLE: Final = 'The delete is not stopped: only a failed delete, or one that has not moved for an hour, resumes'
NO_DELETE: Final = 'No delete of this workspace'
#: How many times a platform admin may resume one delete; each resume grants the job a fresh budget of hand-overs
#: (lambda/jobs/workspace_delete/handler.py ``MAX_GENERATIONS``).
MAX_RESUMES: Final = 10
TOO_MANY_RESUMES: Final = (f'The delete was resumed {MAX_RESUMES} times and did not finish: it needs an operator. '
                           'Read its job row and the job\'s logs to see what stops it, fix that, then resume it')
START_FAILED: Final = 'The delete could not start. A platform admin can resume it.'
#: A resume whose audit row or invoke failed (the row is failed again, so it can be resumed at once).
RESUME_FAILED: Final = 'The delete could not be resumed. Try the resume again.'
#: The requester's 500 when the job's invoke failed after the workspace was marked `deleting`.
NOT_STARTED_FOR_REQUESTER: Final = ('The workspace is marked for deletion, but its delete could not start. '
                                    'Ask a platform admin to cancel or resume it.')
#: The workspace's drop counter (``count_dropped``): its sort key in the workspace's own control partition, and its
#: one attribute. Apart from the job row, so the processor's grant reaches no job row.
DROPS_SORT_KEY: Final = 'WSDELETE_DROPS'
DROPPED_FIELD: Final = 'dropped'
#: How long a failed request waits before it reads the job row again and frees its locks (``_after_failed_request``).
CONFIRM_FAILURE_WAIT_SECONDS: Final = 1.0
#: The cancel's counters rebuild, on the job row and its audit rows (8.00.00, G114: ``{status, requested_at, …}``,
#: moved by the daily ``voc-aggregates-rebuild`` run, jobs/aggregates_check/after_cancel.py; before 8.00.00 a string
#: naming the operator's script, read as pending).
COUNTERS_REBUILD_FIELD: Final = 'counters_rebuild'
REBUILD_PENDING: Final = 'pending'
REBUILD_RUNNING: Final = 'running'
REBUILD_COMPLETED: Final = 'completed'
REBUILD_FAILED: Final = 'failed'
_UNFINISHED: Final = (WAITING, RUNNING)


#: The deployment flag (``-c workspaceHardDelete``, lib/utils/workspace-hard-delete.ts): on by default, ``false``
#: leaves it out. A delete
#: destroys members' conversations and personal memories, of which the workspace's export holds no copy: the web app
#: says so before the admin confirms (owner decision, 7.40.00).
HARD_DELETE_ENV: Final = 'WORKSPACE_HARD_DELETE'
HARD_DELETE_DISABLED: Final = 'Deleting a workspace is not available in this deployment'
#: The one id whose M4 discard the delete job's engineering sweeps take (``-c discardWorkspace``,
#: lib/utils/discard-workspace.ts; LOCKSTEP with its ``DISCARD_ENGINEERING_ENV``): set only for the discard, before
#: any cut-over, with the engineering grants of that id alone.
DISCARD_ENGINEERING_ENV: Final = 'DISCARD_ENGINEERING_WORKSPACE'


#: The 409 of a hard delete of the workspace M3-4's mark names (``refuse_marked_default``).
MARKED_DEFAULT_KEPT: Final = ("This workspace can't be deleted yet. It holds the data moved in when workspaces were "
                              "turned on, and the original copies are kept until the move's cleanup has checked "
                              'them. Ask a platform admin')
#: The 409 of every hard delete while a mark stands that names no workspace (``refuse_marked_default``): fail closed.
MARK_UNREADABLE: Final = ("Workspaces can't be deleted right now: the record of this deployment's move into "
                          'workspaces is unreadable. Ask a platform admin to check it')


def refuse_marked_default(workspaces: Any, ws: object) -> None:
    """409 ``MARKED_DEFAULT_KEPT`` while M3-4's mark names ``ws``, and ``MARK_UNREADABLE`` for every workspace while a
    mark row stands whose ``migrated_to`` is not a workspace id (fail closed, as ``deployment_moved`` reads a
    malformed mark); nothing for any other workspace, or with no mark. One strongly consistent GetItem of the mark's
    key (shared/migration_mark.py ``MARK_KEY``, ``MARK_READ_ATTRIBUTES``); a failed read raises, never read as no
    mark.

    Past the mark the deployment's old keys hold the originals of default's copies until M4's cleanup verifies each
    against default and removes it; a hard delete of default would leave them for good, with nothing left to verify
    them against (a 7.509.00 follow-up). The cleanup's slice lifts this once it records its end; until it is
    built, the refusal stands for as long as the mark does. The discard needs no exception: it runs only before any
    mark (``request_discard``'s transaction checks that none exists), and no mark is written while default reads
    ``deleting``. The job itself does not read the mark: a delete of default can only be requested after it (before,
    default reads ``migrating``, which ``request_delete`` refuses), and both routes refuse it here."""
    try:
        # The strict reader every fail-closed reader shares (shared/migration_mark.py, 7.483.00): one rule of a
        # well-formed mark.
        named = migration_mark.mark_names(workspaces)
    except migration_mark.MalformedMark:
        raise ConflictError(MARK_UNREADABLE) from None
    if named is not None and named == ws:
        raise ConflictError(MARKED_DEFAULT_KEPT)


def hard_delete_enabled() -> bool:
    """Whether this deployment allows the hard delete (``WORKSPACE_HARD_DELETE`` is ``true``; anything else: no)."""
    return os.environ.get(HARD_DELETE_ENV) == 'true'


def require_hard_delete() -> None:
    """The request's and the resume's first step: 403 "not available in this deployment" with the flag off, before
    anything is read or written (a platform admin's entry row included). Never the cancel's: it only restores a
    workspace."""
    if not hard_delete_enabled():
        raise AuthorizationError(HARD_DELETE_DISABLED)


class DeleteBlocked(ConflictError):
    """An export or an erasure of the workspace holds its lock: the route answers 409 with what to wait for."""


@dataclass(frozen=True)
class DeleteRequest:
    """A validated ``POST /me/workspaces/current/delete`` body."""

    confirm_slug: str
    legal_basis: str


def parse_delete_request(body: Mapping[str, Any]) -> DeleteRequest:
    """``{confirm_slug, legal_basis}`` validated (400 otherwise, checked before the workspace is resolved)."""
    reject_unknown_fields(body, ('confirm_slug', 'legal_basis'))
    slug = body.get('confirm_slug')
    if not isinstance(slug, str) or not slug:
        raise ValidationError("confirm_slug is required: type the workspace's slug")
    try:
        basis = required_legal_basis(body.get('legal_basis'))
    except ValueError as error:
        raise ValidationError(str(error)) from error
    return DeleteRequest(confirm_slug=slug, legal_basis=basis)


def holder(ws: str) -> str:
    """The id the delete holds the workspace's export and erasure locks under."""
    return f'{DELETE_HOLDER_PREFIX}{ws}'


def job_key(ws: str) -> dict[str, str]:
    """The key of a workspace's delete job row; ValueError for an id that is not a workspace id."""
    if not is_workspace_id(ws):
        raise ValueError('not a workspace id')
    return {'pk': JOB_PARTITION, 'sk': ws}


def drops_key(ws: str) -> dict[str, str]:
    """The key of a workspace's drop counter, ``WS#{ws}`` / ``WSDELETE_DROPS``; ValueError for an id that is not a
    workspace id."""
    if not is_workspace_id(ws):
        raise ValueError('not a workspace id')
    return {'pk': f'WS#{ws}', 'sk': DROPS_SORT_KEY}


def read_dropped(workspaces: Any, ws: str) -> int:
    """The workspace's drop counter now (strongly consistent; 0 when there is none)."""
    return int((consistent_item(workspaces, drops_key(ws)) or {}).get(DROPPED_FIELD) or 0)


# ── The counters after a cancel (8.00.00, G114; the stale days: shared/stale_counter_days.py) ────────────────────

def rebuild_state(value: object) -> dict[str, Any] | None:
    """A job row's ``counters_rebuild`` as a state ``{status, …}``: a map as stored, a string written before 8.00.00
    (the operator's command) as ``pending`` and ``legacy``, None for none."""
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, str) and value:
        return {'status': REBUILD_PENDING, 'legacy': True}
    return None


def rebuild_unfinished(value: object) -> bool:
    """Whether a counters rebuild is still owed (pending or running, a legacy marker included)."""
    state = rebuild_state(value)
    return state is not None and state.get('status') in (REBUILD_PENDING, REBUILD_RUNNING)


def write_rebuild_state(workspaces: Any, ws: str, state: Mapping[str, Any]) -> None:
    """The job row's ``counters_rebuild`` replaced by ``state``, only while the row has one (nothing returned)."""
    workspaces.update_item(Key=job_key(ws), UpdateExpression='SET #rebuild = :state',
                           ConditionExpression='attribute_exists(#rebuild)',
                           ExpressionAttributeNames={'#rebuild': COUNTERS_REBUILD_FIELD},
                           ExpressionAttributeValues={':state': dict(state)}, ReturnValues='NONE')


def stored_scope(row: Mapping[str, Any]) -> WorkspaceScope:
    """The workspace a stored job row names (its ``workspace_id``, which the route wrote from a resolved membership),
    checked against the row's key: ValueError for a row that names another workspace than its key."""
    scope = scope_from_message(row)
    if row.get('sk') != scope.ws:
        raise ValueError('a delete job row names another workspace than its key')
    return scope


def _read_job(workspaces: Any, ws: str) -> dict[str, Any] | None:
    return consistent_item(workspaces, job_key(ws))


# ── What a reader sees ─────────────────────────────────────────────────────────────────────────────────────────

_VIEW_FIELDS: Final = ('phase', 'requested_at', 'deleting_at', 'fence_at', 'started_at', 'progress_at',
                       'completed_at', 'cancelled_at', 'counts', 'error', 'counters_rebuild', 'held_replay',
                       # A late upload's sweeps (8.00.00, G108: jobs/workspace_delete/late_uploads.py).
                       'late_upload_sweeps', 'late_objects_deleted', 'late_uploads_aborted')
#: The metric a cancel adds: the workspace's counters are scheduled for the daily rebuild (8.00.00: no operator step).
COUNTERS_REBUILD_METRIC: Final = 'WorkspaceCountersRebuildRequired'
#: A job that has not moved for this long is stalled (its invocation died, or its hand-over was dropped).
STALLED: Final = 'The delete stopped before it finished. A platform admin can resume it.'


def job_view(row: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    """The delete as the API shows it: ``{job_id, workspace_id, status, phase, requested_at, …}`` (the job's id is its
    workspace's: one delete per workspace), ``failed`` for one that stopped moving; never the requester's sub or the
    checkpoint."""
    view: dict[str, Any] = {'job_id': row.get('sk'), 'workspace_id': row.get('sk'), 'status': row.get('status')}
    view.update({field: row[field] for field in _VIEW_FIELDS if row.get(field) is not None})
    if progress_stalled(row, now, _UNFINISHED, 'requested_at'):
        view.update(status=FAILED, error=STALLED)
    return plain(view)


# ── The request ────────────────────────────────────────────────────────────────────────────────────────────────

#: The 409s of a held lock, by its partition's kind.
_HELD: Final = {
    'export': 'An export of this workspace is running: wait for it to finish, then delete the workspace',
    'erasure': 'An erasure is running in this workspace: delete the workspace when it ends',
}


def _take(view: WorkspaceTable, partition: str, kind: str, ws: str, now: datetime) -> bool:
    """Take the lock of ``partition`` for the delete: True when this call took it, False when the delete already
    held it (a repeat); ``DeleteBlocked`` when an export or an erasure does."""
    try:
        acquire_lock(view, partition, holder(ws), now, DeleteBlocked(_HELD[kind]))
    except DeleteBlocked:
        current = lock_holder(view, partition)
        if current == holder(ws):
            return False
        # An erasure that reached the workspace holds its export lock too (shared/export_jobs.py hold_for_erasure).
        if current is not None and current.startswith(ERASURE_HOLDER_PREFIX):
            raise DeleteBlocked(_HELD['erasure']) from None
        raise
    return True


def _release(view: WorkspaceTable, partition: str, ws: str, now: datetime) -> None:
    release_quietly(lambda: release_lock(view, partition, holder(ws), now), 'workspace delete')


def _put(table: Any, item: Mapping[str, Any], condition: str = 'attribute_not_exists(pk)',
         values: Mapping[str, Any] | None = None) -> dict[str, Any]:
    put: dict[str, Any] = {'TableName': table.name, 'Item': dict(item), 'ConditionExpression': condition}
    if values:
        put['ExpressionAttributeValues'] = dict(values)
    return {'Put': put}


def _status_update(table: Any, key: Mapping[str, str], to: str, condition: str, values: Mapping[str, Any],
                   deleting_at: str | None) -> dict[str, Any]:
    """An Update entry moving a control row's status (``META``, the listing row), ``deleting_at`` set or removed."""
    expression = 'SET #status = :to, deleting_at = :at' if deleting_at else 'SET #status = :to REMOVE deleting_at'
    return {'Update': {'TableName': table.name, 'Key': dict(key), 'UpdateExpression': expression,
                       'ConditionExpression': condition, 'ExpressionAttributeNames': {'#status': 'status'},
                       'ExpressionAttributeValues': {':to': to, **({':at': deleting_at} if deleting_at else {}),
                                                     **values}}}


def _audit_rows(table: Any, ws: str, workspace_kind: str, platform_kind: str, fields: Mapping[str, Any],
                at: str) -> list[dict[str, Any]]:
    """The two audit puts of a request or a cancel: the workspace's own trail and the platform's."""
    return [_put(table, {'pk': audit_key(ws), 'sk': audit_sort_key(at), 'kind': workspace_kind, 'at': at, **fields}),
            _put(table, {'pk': AUDIT_PARTITION, 'sk': audit_sort_key(at), 'kind': platform_kind, 'at': at,
                         'workspace_id': ws, **fields})]


def request_delete(workspaces: Any, jobs: WorkspaceTable, context: WorkspaceContext, actor: str,
                   request: DeleteRequest, invoke: Callable[[dict[str, Any]], Any], now: datetime) -> dict[str, Any]:
    """Begin the hard delete of the resolved workspace (the module docstring); the job as ``job_view`` shows it.

    ``jobs`` is the workspace's view of voc-aggregates (its export and erasure locks). 400 for a slug that is not
    the workspace's, ``DeleteBlocked`` while an export or an erasure runs, a ``ConflictError`` when the workspace
    changed meanwhile or its listing row is still ``migrating`` (``LISTING_NOT_ACTIVE``, 7.497.00); 409
    ``MARKED_DEFAULT_KEPT`` for the workspace M3-4's mark names (and ``MARK_UNREADABLE`` for any while a malformed
    mark stands), after one read of the mark and before anything of the delete is written (``refuse_marked_default``;
    an entered platform admin's entry audit row is the route's, before it). The engineering scope's own workspace
    (default's) is deleted like any other since 3g3-c part 4 (its engineering data by the job's ``engineering`` and
    ``engineering_agents`` sweeps)."""
    refuse_marked_default(workspaces, context.ws)
    if request.confirm_slug != context.slug or not context.slug:
        raise ValidationError(SLUG_MISMATCH)
    ws = context.ws
    taken = _take_job_locks(jobs, ws, now)
    at = now.isoformat()
    # A cancelled delete's row is replaced: a counters rebuild it still owes carries over (the daily rebuild runs it
    # once this delete is cancelled too; a completed delete removes the counters anyway).
    # Nothing is written yet, so a failed read frees the locks this request took before it raises.
    try:
        previous = _read_job(workspaces, ws) or {}
    except (ClientError, BotoCoreError):
        _release_all(jobs, taken, ws, now)
        raise
    carried = ({COUNTERS_REBUILD_FIELD: previous[COUNTERS_REBUILD_FIELD]}
               if previous.get('status') == CANCELLED and rebuild_unfinished(previous.get(COUNTERS_REBUILD_FIELD))
               else {})
    row = workspace_payload(_job_fields(ws, now, actor=actor, platform_admin=context.platform_admin,
                                        legal_basis=request.legal_basis, name=context.name, slug=context.slug,
                                        carried=carried), context)
    # (8.00.00 review, D5) never the name: an audit row is never changed or removed, and a name may name a person
    # (workspace_rename.py's rule); the slug and the id identify the workspace
    fields = {'actor': actor, 'platform_admin': context.platform_admin, 'legal_basis': request.legal_basis,
              'slug': context.slug}
    items = _request_items(workspaces, row, ACTIVE, _audit_rows(workspaces, ws, WORKSPACE_DELETE_REQUESTED, REQUESTED,
                                                                 fields, at))
    try:
        _send_request(workspaces, items, row)
    except (ClientError, BotoCoreError) as error:
        repeat = _after_failed_request(workspaces, jobs, ws, taken, row, error, now)
        if repeat is not None:
            return repeat
    logger.info('Workspace delete requested', extra={'workspace_id': ws})
    try:
        invoke(workspace_payload({}, context))
    except (ClientError, BotoCoreError) as error:
        _fail_unstarted(workspaces, ws)
        # The workspace already reads `deleting` (and answers its members the one 404): the requester is told who can
        # act on it now, not a generic failure.
        raise ServiceError(NOT_STARTED_FOR_REQUESTER) from error
    return job_view(row, now)


def _take_job_locks(jobs: WorkspaceTable, ws: str, now: datetime) -> list[str]:
    """Take the workspace's export lock, then its erasure lock, for the delete: the partitions this call took (a lock
    the delete already held is not among them); ``DeleteBlocked`` with every lock it took freed again."""
    taken: list[str] = []
    for partition, kind in ((export_job_pk(jobs.scope), 'export'), (erasure_job_pk(jobs.scope), 'erasure')):
        try:
            if _take(jobs, partition, kind, ws, now):
                taken.append(partition)
        except DeleteBlocked:
            _release_all(jobs, taken, ws, now)
            raise
    return taken


def _release_all(jobs: WorkspaceTable, taken: list[str], ws: str, now: datetime) -> None:
    for held in taken:
        _release(jobs, held, ws, now)


def _job_fields(ws: str, now: datetime, *, actor: str, platform_admin: bool, legal_basis: str, name: object,
                slug: object, carried: Mapping[str, Any]) -> dict[str, Any]:
    """A new job row's fields, ``waiting`` in the fence (its ``workspace_id`` the caller's to set)."""
    at = now.isoformat()
    return {
        # progress_at from the start: a start never claimed (throttled past the event age) reads stalled an hour
        # later, so a platform admin can resume it.
        **job_key(ws), 'status': WAITING, 'phase': PHASE_FENCE, 'requested_at': at, 'deleting_at': at,
        'progress_at': at,
        'fence_at': (now + FENCE).isoformat(), 'requested_by_sub': actor, 'platform_admin': platform_admin,
        'legal_basis': legal_basis, 'name': name, 'slug': slug,
        'listing_sk': listing_sort_key(str(name), ws), 'counts': {}, 'resumes': 0,
        # This request's own token, sent with its transaction too: how a failed answer tells its own row from
        # another request's (two tabs of one admin can share a requested_at).
        'request_token': str(uuid.uuid4()), **carried}


def _request_items(workspaces: Any, row: Mapping[str, Any], before: str,
                   audit: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The request's transaction: ``META`` ``before`` → ``deleting`` and the listing row with it, the job row
    (none, or a cancelled one), the drop counter at 0 and ``audit``."""
    ws, at = str(row['sk']), str(row['requested_at'])
    items = [
        _status_update(workspaces, {'pk': f'WS#{ws}', 'sk': 'META'}, DELETING, '#status = :before',
                       {':before': before}, at),
        # 7.497.00 (the delete belt, for M3-2's refusal): the listing row moves only from the status META moves from
        # (`active` for the route's delete, `migrating` for a discard), so a marked default's `migrating` listing row
        # (7.476.00: META active, the listing migrating until M3-5) is never touched by the route's delete: the start
        # is refused (LISTING_NOT_ACTIVE)
        _status_update(workspaces, {'pk': LISTING_PK, 'sk': row['listing_sk']}, DELETING,
                       'workspace_id = :ws AND #status = :before', {':ws': ws, ':before': before}, at),
        _put(workspaces, row, 'attribute_not_exists(pk) OR #status = :cancelled', {':cancelled': CANCELLED}),
        # The drop counter, at 0: the processor adds only to one that exists (count_dropped), so none is created for
        # a workspace with no delete, and none again after the delete swept it.
        {'Put': {'TableName': workspaces.name, 'Item': {**drops_key(ws), DROPPED_FIELD: 0}}},
        *audit,
    ]
    items[2]['Put']['ExpressionAttributeNames'] = {'#status': 'status'}
    return items


def _send_request(workspaces: Any, items: list[dict[str, Any]], row: Mapping[str, Any]) -> None:
    # The token makes the transaction idempotent: botocore's own retry of it (a lost answer, a timeout) is the same
    # request to DynamoDB for ten minutes, never a second write.
    workspaces.meta.client.transact_write_items(TransactItems=items, ClientRequestToken=row['request_token'])


# ── The discard (M4) ───────────────────────────────────────────────────────────────────────────────────────────

#: The job row's mark of a discard (``True``), with the report's sha256 and the reviewer beside the basis.
DISCARD_FIELD: Final = 'discard'
#: The discard holds the migration lock under ``migration-discard-{d}#{token}``, one token per request (so a second
#: request, from another shell, is refused by the first's hold and never frees it): a ``migration-`` holder, so M2's
#: steps and M3 never yield to it as they yield to an erasure (shared/migration_lock.py). The job row keeps it
#: (``LOCK_HOLDER_FIELD``), and the job holds the lock under the same id.
DISCARD_HOLDER_PREFIX: Final = f'{MIGRATION_HOLDER_PREFIX}discard-'
LOCK_HOLDER_FIELD: Final = 'lock_holder'
#: The audit kinds of a discard's request (``AUDIT#WS#{d}`` and ``AUDIT_PARTITION``).
MIGRATION_DISCARD_REQUESTED: Final = 'migration_discard_requested'
DISCARD_REQUESTED: Final = 'discard_requested'
NOT_MIGRATING: Final = ("The workspace is not the migration's default copy (its META does not read migrating, or "
                        'its slug is not default): there is nothing to discard')
MIGRATION_LOCK_HELD: Final = ('The migration lock is held (a migration step, the cut-over or an erasure of the '
                              "deployment's scope): wait for it to end, then run the discard's dry run again")
DISCARD_NOT_CANCELLABLE: Final = ("This delete discards the migration's default copy: it cannot be cancelled (a cancel "
                                  'would reopen a half-deleted copy). A stopped one is resumed instead')
DISCARD_NOT_STARTED: Final = ("Default is marked for its discard, but the delete could not start: resume it "
                              '(POST /platform/workspaces/{ws}/delete/resume)')


def discard_holder(ws: str, token: str) -> str:
    """The id one discard request (``token``) holds the migration lock under, from its request to the end of its
    sweeps."""
    return f'{DISCARD_HOLDER_PREFIX}{ws}#{token}'


def is_discard_holder(holder_id: object, ws: object) -> bool:
    """Whether ``holder_id`` is a discard's of ``ws`` (any request's)."""
    return isinstance(holder_id, str) and isinstance(ws, str) and holder_id.startswith(f'{DISCARD_HOLDER_PREFIX}{ws}#')


def discard_lock_holder(row: Mapping[str, Any]) -> str | None:
    """The migration lock's holder a discard's job row names (its request's), or None when it names none of its own
    workspace's."""
    holder_id = row.get(LOCK_HOLDER_FIELD)
    return holder_id if is_discard_holder(holder_id, row.get('sk')) and isinstance(holder_id, str) else None


def is_discard(row: Mapping[str, Any]) -> bool:
    """Whether a job row is a discard's (``request_discard``)."""
    return row.get(DISCARD_FIELD) is True


@dataclass(frozen=True)
class DiscardRequest:
    """A reviewed discard (scripts/workspaces/migrate_discard.py, after shared review: scripts/workspaces/
    reviewed_run.py): why, who runs it, who reviewed its dry run, and that dry run's report's sha256."""

    legal_basis: str
    operator: str
    reviewer: str
    report_sha256: str


def _person(name: str) -> list[str]:
    return name.casefold().split()


def _checked(request: DiscardRequest) -> DiscardRequest:
    """``request`` trimmed, or ``ValidationError``: an operator, a reviewer, a basis and a report's sha256 (64
    lowercase hex). The reviewer and the basis land on the job row and on audit rows kept for good, which no erasure
    reaches: the basis is held to ``required_legal_basis`` (no email, phone number or the like), and the reviewer is
    the review's ticket id (``required_review_ticket``, ``CR-1234``), never a person's name. That someone other than
    the operator reviewed is the ticket's to show (the runbook's): the code cannot tell two people apart, and the
    operator is recorded as a role (S0's ``applied_by``), so the equality refused here is only a typo's guard."""
    if not _person(request.operator):
        raise ValidationError('operator is required: who runs the discard')
    if not _person(request.reviewer) or _person(request.reviewer) == _person(request.operator):
        raise ValidationError("reviewer is required: the review's ticket, someone other than the operator, who "
                              'reviewed the dry run')
    if not SHA256_HEX_RE.fullmatch(request.report_sha256):
        raise ValidationError("report_sha256 is required: the reviewed dry run's report's sha256")
    try:
        basis = required_legal_basis(request.legal_basis)
        reviewer = required_review_ticket(request.reviewer)
    except ValueError as error:
        raise ValidationError(str(error)) from error
    return DiscardRequest(legal_basis=basis, operator=' '.join(request.operator.split()), reviewer=reviewer,
                          report_sha256=request.report_sha256)


def _absent(table_name: str, key: Mapping[str, str]) -> dict[str, Any]:
    return {'ConditionCheck': {'TableName': table_name, 'Key': dict(key),
                               'ConditionExpression': 'attribute_not_exists(pk)'}}


def _lock_still_mine(aggregates: Any, holder_id: str) -> dict[str, Any]:
    return {'ConditionCheck': {
        'TableName': aggregates.name, 'Key': dict(migration_lock.MIGRATION_LOCK_KEY),
        'ConditionExpression': '#holder = :me AND attribute_not_exists(#released)',
        'ExpressionAttributeNames': {'#holder': 'job_id', '#released': 'released_at'},
        'ExpressionAttributeValues': {':me': holder_id}}}


def _repeat_of(workspaces: Any, ws: str, request: DiscardRequest, now: datetime) -> dict[str, Any] | None:
    """The view of this same reviewed discard already requested (its report's sha256), or None."""
    previous = _read_job(workspaces, ws) or {}
    if is_discard(previous) and previous.get('report_sha256') == request.report_sha256:
        return job_view(previous, now)
    return None


def request_discard(workspaces: Any, aggregates: Any, jobs: WorkspaceTable, request: DiscardRequest,
                    invoke: Callable[[dict[str, Any]], Any], now: datetime) -> dict[str, Any]:
    """Hand the migration's ``default`` (``jobs.scope``), still ``migrating``, to the hard delete: the M4 discard
    (docs/multi-workspace.md, "The discard"); the job as ``job_view`` shows it.

    ``aggregates`` is voc-aggregates itself (the migration lock's row), ``jobs`` default's view of it (its export and
    erasure locks). In order: the deployment flag (``require_hard_delete``),
    before anything is read; the request's review (``_checked``); default's ``META`` reading ``migrating`` with the
    slug ``default`` (``NOT_MIGRATING``; a repeat of this same reviewed discard answers its job; past the cut-over,
    when the engineering scope may name default's id, default reads ``active`` and is refused here, and
    scripts/workspaces/migrate_discard.py's ``engineering_scope`` refusal, read from the delete job's own
    environment, names that case first); the migration lock
    taken as ``discard_holder`` (``DeleteBlocked`` ``MIGRATION_LOCK_HELD`` while M2, M3 or an erasure holds it);
    default's export and erasure locks (``DeleteBlocked``, the migration lock freed again); then the request's ONE
    transaction, as the route's, from ``migrating`` (never ``active``: ``request_delete`` keeps refusing
    ``migrating``), its job row marked ``discard`` with the reviewer and the report's sha256, its audit rows
    ``migration_discard_requested``, and three checks in it: the lock still this discard's, no M3 mark and no
    freeze row (shared/migration_mark.py, shared/migration_freeze.py). A failed transaction frees every lock this
    request took (``_after_failed_request``). The migration lock stays held after it: the worker takes it as the
    same holder at its first page (jobs/workspace_delete/discard_lock.py), so no M2 page and no erasure of the
    deployment's scope runs between the flip and the start; it goes stale after ``STALE_AFTER`` if the job never
    starts. Then the job's invoke; a failed one leaves the job ``failed`` for a resume (a discard is never
    cancelled: ``cancel_delete``)."""
    require_hard_delete()
    ws = jobs.scope.ws
    request = _checked(request)
    meta = consistent_item(workspaces, {'pk': f'WS#{ws}', 'sk': 'META'}) or {}
    if meta.get('status') != MIGRATING or meta.get('slug') != DEFAULT_WORKSPACE_SLUG:
        repeat = _repeat_of(workspaces, ws, request, now)
        if repeat is not None:
            return repeat
        raise ConflictError(NOT_MIGRATING)
    holder_id = discard_holder(ws, uuid.uuid4().hex)
    try:
        migration_lock.take(aggregates, holder_id, now, mark=False)
    except migration_lock.MigrationLockHeld:
        raise DeleteBlocked(MIGRATION_LOCK_HELD) from None
    sent = _Sent()
    try:
        return _discard_under_the_lock(workspaces, aggregates, jobs, request, meta, invoke, now, holder_id, sent)
    finally:
        # The lock goes with a request that has no job of its own (anything raised before its transaction was sent,
        # a failure ``_after_failed_request`` confirmed, or its answer of another request's job); one that may have
        # committed (its confirming read failed, or the invoke after the commit) keeps it for its job, stale after
        # ``STALE_AFTER`` if the job never starts.
        if not sent.may_have_committed:
            # Quietly: a failed release (stale after STALE_AFTER) must not hide the request's own error.
            release_quietly(functools.partial(migration_lock.release, aggregates, holder_id, now), 'migration discard')


@dataclass
class _Sent:
    """Whether a discard's transaction may have committed (so its lock must stay for its job)."""

    may_have_committed: bool = False


def _discard_under_the_lock(workspaces: Any, aggregates: Any, jobs: WorkspaceTable, request: DiscardRequest,
                            meta: Mapping[str, Any], invoke: Callable[[dict[str, Any]], Any], now: datetime,
                            holder_id: str, sent: _Sent) -> dict[str, Any]:
    ws = jobs.scope.ws
    taken = _take_job_locks(jobs, ws, now)
    at = now.isoformat()
    actor = request.operator
    # The row names its workspace from the scope the caller built from default's own slug guard, never a field.
    row = {**_job_fields(ws, now, actor=actor, platform_admin=False, legal_basis=request.legal_basis,
                         name=meta.get('name'), slug=meta.get('slug'), carried={}),
           DISCARD_FIELD: True, 'reviewer': request.reviewer, 'report_sha256': request.report_sha256,
           LOCK_HOLDER_FIELD: holder_id, WORKSPACE_FIELD: ws}
    fields = {'actor': actor, 'platform_admin': False, 'legal_basis': request.legal_basis, 'slug': meta.get('slug'),
              'reviewer': request.reviewer, 'report_sha256': request.report_sha256}
    items = [*_request_items(workspaces, row, MIGRATING,
                             _audit_rows(workspaces, ws, MIGRATION_DISCARD_REQUESTED, DISCARD_REQUESTED, fields, at)),
             _lock_still_mine(aggregates, holder_id),
             _absent(workspaces.name, migration_mark.MARK_KEY),
             _absent(workspaces.name, migration_freeze.FREEZE_KEY)]
    sent.may_have_committed = True
    try:
        _send_request(workspaces, items, row)
    except (ClientError, BotoCoreError) as error:
        try:
            repeat = _after_failed_request(workspaces, jobs, ws, taken, row, error, now)
        except ConflictError:
            sent.may_have_committed = False  # confirmed: no job of this request
            raise
        except (ClientError, BotoCoreError) as raised:
            # Its own error raised again: confirmed after both reads. Any other: a confirming read failed.
            sent.may_have_committed = raised is not error
            raise
        if repeat is not None:
            sent.may_have_committed = False  # another request's job: this request's hold is not its job's
            return repeat
    logger.info('Migration discard requested', extra={'workspace_id': ws})
    try:
        invoke({WORKSPACE_FIELD: ws})
    except (ClientError, BotoCoreError) as error:
        _fail_unstarted(workspaces, ws)
        raise ServiceError(DISCARD_NOT_STARTED.format(ws=ws)) from error
    return job_view(row, now)


def _after_failed_request(workspaces: Any, jobs: WorkspaceTable, ws: str, taken: list[str], row: Mapping[str, Any],
                          error: ClientError | BotoCoreError, now: datetime) -> dict[str, Any] | None:
    """What a request does when its transaction answered an error, decided from the job row as it is now (strongly
    consistent): None when the row is this request's own (its ``request_token``, and nothing else: the transaction
    committed and only its answer was lost, or a retry met the rows it had written), so the request goes on to the
    invoke; the view of any other job that is not ``cancelled`` (waiting, running, failed or completed) for a repeat
    (nothing new written, no lock released); otherwise, read again after ``CONFIRM_FAILURE_WAIT_SECONDS`` and only
    then, with still no such job, the locks this request took are released and the error raised
    (``CHANGED_MEANWHILE`` for a cancelled transaction; ``LISTING_NOT_ACTIVE`` when only the listing row refused and
    it reads ``migrating``, 7.497.00). A read that fails here raises with the locks kept: the
    transaction may have committed, so freeing them could take them from a running job; they go stale after
    ``STALE_AFTER``."""
    # Read twice, the second time after a short wait: a transaction still landing (a concurrent request's, or this
    # one's own after a timeout) must not find the locks freed under it.
    for attempt in range(2):
        if attempt:
            time.sleep(CONFIRM_FAILURE_WAIT_SECONDS)
        existing = _read_job(workspaces, ws)
        if existing is not None and existing.get('request_token') == row['request_token']:
            logger.info('Workspace delete request committed despite its error', extra={
                'workspace_id': ws, 'error_type': type(error).__name__})
            return None
        if existing is not None and existing.get('status') != CANCELLED:
            # A repeat of a request that already began this delete: the same job, nothing new written.
            return job_view(existing, now)
    for held in taken:
        _release(jobs, held, ws, now)
    if isinstance(error, ClientError) and error.response.get('Error', {}).get('Code') == 'TransactionCanceledException':
        if (cancelled_by_condition(error, 1) and not cancelled_by_condition(error, 0)
                and _listing_migrating(workspaces, row, ws)):
            raise ConflictError(LISTING_NOT_ACTIVE) from error   # META active, the listing row migrating (7.497.00)
        raise ConflictError(CHANGED_MEANWHILE) from error
    raise error


def _listing_migrating(workspaces: Any, row: Mapping[str, Any], ws: str) -> bool:
    """7.497.00: whether the start's listing row, read again (strongly), is this workspace's and reads ``migrating``.
    Only then is the refusal named ``LISTING_NOT_ACTIVE``: a listing row that is gone (a rename moved its sort key
    meanwhile) or in another status was a change meanwhile, which a reload settles. A read that fails says no (the
    older, safe answer); the locks are already freed, the transaction having been refused."""
    try:
        listing = consistent_item(workspaces, {'pk': LISTING_PK, 'sk': row['listing_sk']}, ('workspace_id', 'status'))
    except (ClientError, BotoCoreError):
        return False
    return listing is not None and listing.get('workspace_id') == ws and listing.get('status') == MIGRATING


def _fail_unstarted(workspaces: Any, ws: str, error: str = START_FAILED) -> None:
    """A job the worker never received (its start, or a resume): its row ends ``failed`` (a platform admin may resume
    it, or cancel one still in the fence), best effort, so the invoke's error is the one reported."""
    try:
        finish_job(workspaces, ws, None, FAILED, {'error': error})
    except (ClientError, BotoCoreError) as exc:
        logger.warning('Could not mark the unstarted delete failed', extra={'error_type': type(exc).__name__})


# ── The job's row (lambda/jobs/workspace_delete/handler.py) ────────────────────────────────────────────────────

def _update(workspaces: Any, ws: str, fields: Mapping[str, Any], condition: str, names: Mapping[str, str],
            values: Mapping[str, Any], *, returning: bool = False) -> dict[str, Any] | None:
    """SET ``fields`` on the job row when ``condition`` holds (every name aliased: ``status`` and ``error`` are
    reserved words): the row as it is now (``returning``) or ``{}``, or None when the condition failed."""
    clauses, field_names, field_values = set_clause(fields)
    try:
        response = workspaces.update_item(
            Key=job_key(ws), UpdateExpression=f'SET {clauses}', ConditionExpression=condition,
            ExpressionAttributeNames={**field_names, **names}, ExpressionAttributeValues={**field_values, **values},
            **({'ReturnValues': 'ALL_NEW'} if returning else {}))
    except ClientError as error:
        if is_conditional_check_failure(error):
            return None
        raise
    attributes = response.get('Attributes') if returning else {}
    return dict(attributes) if isinstance(attributes, Mapping) else {}


def claim_generation(workspaces: Any, ws: str, generation: int, now: datetime) -> dict[str, Any] | None:
    """Claim invocation ``generation``: the row (``waiting`` or ``running`` at that generation now), or None when it
    is missing, finished, at another generation, or stale (the module docstring)."""
    if generation == 0:
        # Fresh since the request, or since a resume of a job whose start was never received.
        condition = ('attribute_exists(pk) AND #status = :waiting AND attribute_not_exists(#generation) '
                     'AND (requested_at > :fresh OR progress_at > :fresh)')
        values: dict[str, Any] = {':waiting': WAITING}
    else:
        condition = ('attribute_exists(pk) AND #status IN (:waiting, :running) AND #generation = :previous '
                     'AND progress_at > :fresh')
        values = {':waiting': WAITING, ':running': RUNNING, ':previous': generation - 1}
    return _update(workspaces, ws, {'generation': generation, 'progress_at': now.isoformat()}, condition,
                   {'#status': 'status', '#generation': 'generation'},
                   {**values, ':fresh': (now - STALE_AFTER).isoformat()}, returning=True)


def begin_sweeps(workspaces: Any, ws: str, generation: int, first_phase: str, now: datetime) -> bool:
    """End the fence: the row ``waiting`` → ``running`` in ``first_phase``, only while it is waiting at this
    generation in the fence (a cancel moves the same row, so of the two one wins); whether it moved."""
    return _update(workspaces, ws, {'status': RUNNING, 'phase': first_phase, 'started_at': now.isoformat(),
                                    'progress_at': now.isoformat()},
                   '#status = :waiting AND #generation = :generation AND #phase = :fence',
                   {'#status': 'status', '#generation': 'generation', '#phase': 'phase'},
                   {':waiting': WAITING, ':generation': generation, ':fence': PHASE_FENCE}) is not None


def record_progress(workspaces: Any, ws: str, generation: int, fields: Mapping[str, Any]) -> bool:
    """Write ``fields`` on the job while it is unfinished at ``generation``; whether it was written. A checkpoint in
    the fence needs the row ``waiting`` in the fence; any other needs it ``running`` (past the fence, which only
    ``begin_sweeps`` ends), so no run records a sweep's progress on a row a cancel can still take."""
    names = {'#status': 'status', '#generation': 'generation'}
    if fields.get('phase') == PHASE_FENCE:
        condition, values = '#status = :waiting AND #phase = :fence', {':waiting': WAITING, ':fence': PHASE_FENCE}
        names['#phase'] = 'phase'
    else:
        condition, values = '#status = :running', {':running': RUNNING}
    return _update(workspaces, ws, fields, f'{condition} AND #generation = :generation', names,
                   {**values, ':generation': generation}) is not None


def finish_job(workspaces: Any, ws: str, generation: int | None, status: str, fields: Mapping[str, Any]) -> bool:
    """Record the job's outcome while it is unfinished (at ``generation``, when one is given); whether it was
    written."""
    condition = 'attribute_exists(pk) AND #status IN (:waiting, :running)'
    names = {'#status': 'status'}
    values: dict[str, Any] = {':waiting': WAITING, ':running': RUNNING}
    if generation is not None:
        condition += ' AND #generation = :generation'
        names['#generation'] = 'generation'
        values[':generation'] = generation
    return _update(workspaces, ws, {'status': status, **fields}, condition, names, values) is not None


def count_dropped(workspaces: Any, ws: str, dropped: int) -> bool:
    """Add ``dropped`` to the workspace's drop counter (the feedback processor, once per SQS batch per workspace whose
    messages it dropped): one UpdateItem, no read and nothing returned, touching ``pk``, ``sk`` and ``dropped`` alone
    (the processor's grant allows no other attribute). Only while the counter exists (``attribute_exists(pk)``): the
    request puts it, a cancel and the delete remove it, so no counter is ever made for a workspace with no delete, or
    again after one. True when it was added; False for nothing to add or no counter; any other error is raised."""
    if dropped <= 0:
        return False
    try:
        workspaces.update_item(
            Key=drops_key(ws), UpdateExpression='ADD #dropped :n', ConditionExpression='attribute_exists(pk)',
            ExpressionAttributeNames={'#dropped': DROPPED_FIELD}, ExpressionAttributeValues={':n': dropped},
            ReturnValues='NONE')
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def audit_completed(workspaces: Any, row: Mapping[str, Any], counts: Mapping[str, Any], kept: Mapping[str, str],
                    at: str, dropped: int = 0, verified: Mapping[str, int] | None = None) -> None:
    """The platform's ``completed`` row: the workspace's id and slug (never its name: 8.00.00 review), who asked, the basis, the counts, at
    least how many of its messages the processor dropped while it was deleting (``dropped_messages``, the counter as
    the delete read it before sweeping it), what the verify pass found left per sweep (``verified``, 8.00.00, G109:
    every sweep named, 0 each on a completion) and what is kept or left to expire; never a row's content. Put once (a
    retried put of the same row passes)."""
    put_new_audit_row(workspaces, {
        'pk': AUDIT_PARTITION, 'sk': f'{row.get("requested_at")}#completed#{row.get("sk")}', 'kind': COMPLETED,
        'at': at, 'workspace_id': row.get('sk'), 'slug': row.get('slug'),
        'actor': row.get('requested_by_sub'), 'platform_admin': row.get('platform_admin'),
        'legal_basis': row.get('legal_basis'), 'requested_at': row.get('requested_at'),
        'counts': dict(counts), 'dropped_messages': dropped, 'verified': dict(verified or {}), 'kept': dict(kept)})


# ── The platform routes ────────────────────────────────────────────────────────────────────────────────────────

def _platform_job(workspaces: Any, ws: object) -> dict[str, Any]:
    """The stored job row of the workspace a platform route names, or the one 404 (also for an id that is not one)."""
    if not is_workspace_id(ws):
        raise NotFoundError(NO_DELETE)
    row = _read_job(workspaces, str(ws))
    if row is None:
        raise NotFoundError(NO_DELETE)
    return row


def read_delete(workspaces: Any, ws: object, now: datetime) -> dict[str, Any]:
    """``GET /platform/workspaces/{ws}/delete`` (8.00.00, G110): the workspace's delete as ``job_view`` shows it (a
    stalled one ``failed``, with ``STALLED``), so a platform admin sees its progress once the workspace answers its one
    404 to everyone else; the one 404 ``NO_DELETE`` for a workspace with no delete or an id that is not one. Reads
    only: one strongly consistent GetItem of the job row, never the requester's sub, the checkpoint or the request's
    token."""
    return job_view(_platform_job(workspaces, ws), now)


def cancel_delete(workspaces: Any, aggregates: Callable[[WorkspaceScope], WorkspaceTable], ws: object, actor: str,
                  now: datetime, replay: Callable[[dict[str, Any]], Any] | None = None) -> dict[str, Any]:
    """Cancel a delete that has not begun deleting (the module docstring): the row ``cancelled``, ``META`` and the
    listing row ``active`` again, both audit rows, in one transaction; then both locks freed. ``aggregates`` makes the
    workspace's view of voc-aggregates (its locks). The row's own state decides, not the clock: ``waiting`` or
    ``failed`` in the ``fence`` phase has deleted nothing (only ``begin_sweeps`` leaves that phase, moving the same row
    to ``running``, so of the two one wins), also past ``fence_at`` (a start whose invoke failed, or a job the flag
    turned off, would otherwise leave the workspace ``deleting`` for good). 409 once the delete has begun; a repeat
    answers the cancelled job. (8.00.00, G107) The row's ``held_replay`` is ``pending`` in the same transaction, and
    ``replay`` (the delete job's asynchronous invoke; None without the job) is then asked to send the messages held
    meanwhile back to the processing queue (``start_replay``); a repeat asks again while that replay has not
    completed."""
    row = _platform_job(workspaces, ws)
    scope = stored_scope(row)
    if is_discard(row):
        # A cancel moves META back to `active`: on a discard that would open the migration's half-swept copy.
        raise ConflictError(DISCARD_NOT_CANCELLABLE)
    if row.get('status') == CANCELLED:
        return _repeated_cancel(workspaces, row, scope.ws, replay, now)
    at = now.isoformat()
    fields = {'actor': actor, 'platform_admin': True, 'slug': row.get('slug'),
              # At least: a batch the processor counts after this read is not in it (the module docstring).
              'dropped_messages': read_dropped(workspaces, scope.ws),
              # (8.00.00, G114) rebuilt by the daily voc-aggregates-rebuild run once the stream has settled
              # (jobs/aggregates_check/after_cancel.py), from the days the aggregator skipped, shared/stale_counter_days.py
              COUNTERS_REBUILD_FIELD: {'status': REBUILD_PENDING, 'requested_at': at},
              'deleting_at': row.get('deleting_at')}
    job = {'Update': {
        'TableName': workspaces.name, 'Key': job_key(scope.ws),
        # Who cancelled is the audit rows' (below); the row says when, and what the counters need.
        'UpdateExpression': ('SET #status = :cancelled, cancelled_at = :at, counters_rebuild = :rebuild, '
                             f'{HELD_REPLAY_FIELD} = :replay'),
        'ConditionExpression': '#status IN (:waiting, :failed) AND #phase = :fence',
        'ExpressionAttributeNames': {'#status': 'status', '#phase': 'phase'},
        'ExpressionAttributeValues': {':cancelled': CANCELLED, ':at': at, ':rebuild': fields['counters_rebuild'],
                                      ':replay': {'status': REPLAY_PENDING, 'at': at},
                                      ':waiting': WAITING, ':failed': FAILED, ':fence': PHASE_FENCE}}}
    items = [
        job,
        _status_update(workspaces, {'pk': f'WS#{scope.ws}', 'sk': 'META'}, ACTIVE, '#status = :deleting',
                       {':deleting': DELETING}, None),
        # 7.497.00: back to `active` only from `deleting` (the start's own move), never from another status
        _status_update(workspaces, {'pk': LISTING_PK, 'sk': str(row.get('listing_sk'))}, ACTIVE,
                       'workspace_id = :ws AND #status = :deleting', {':ws': scope.ws, ':deleting': DELETING}, None),
        # The drop counter goes with the cancel: the processor counts no more for an active workspace.
        {'Delete': {'TableName': workspaces.name, 'Key': drops_key(scope.ws)}},
        *_audit_rows(workspaces, scope.ws, WORKSPACE_DELETE_CANCELLED, CANCELLED_KIND, fields, at),
    ]
    try:
        workspaces.meta.client.transact_write_items(TransactItems=items)
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'TransactionCanceledException':
            raise
        now_row = _read_job(workspaces, scope.ws) or {}
        if now_row.get('status') == CANCELLED:
            return job_view(now_row, now)
        # DynamoDB reports every entry whose condition failed, so the job row and META both passed here.
        if (cancelled_by_condition(error, 2) and not cancelled_by_condition(error, 0)
                and not cancelled_by_condition(error, 1)):
            # only the listing row refused (7.497.00): the delete goes on, so say it where an operator looks (D5)
            logger.warning('Workspace delete cancel refused: its listing row is out of step; the delete still runs',
                           extra={'workspace_id': scope.ws, 'fence_at': str(now_row.get('fence_at'))})
            raise ConflictError(LISTING_OUT_OF_STEP) from error
        raise ConflictError(TOO_LATE_TO_CANCEL) from error
    view = aggregates(scope)
    for partition in (export_job_pk(scope), erasure_job_pk(scope)):
        _release(view, partition, scope.ws, now)
    metrics.add_metric(name=COUNTERS_REBUILD_METRIC, unit='Count', value=1)
    logger.info('Workspace delete cancelled; its counters are rebuilt once the stream has settled',
                extra={'workspace_id': scope.ws})
    start_replay(workspaces, scope.ws, replay, now, pending=False)
    return job_view(_read_job(workspaces, scope.ws) or row, now)


# ── The held messages' replay (8.00.00, G107; shared/held_messages.py, jobs/workspace_delete/held_replay.py) ──

#: The job row's record of the replay: ``{status, at, replayed?, unreadable?, error?}``.
HELD_REPLAY_FIELD: Final = 'held_replay'
#: The delete job's event field that asks for the replay instead of a delete run.
REPLAY_EVENT_FIELD: Final = 'replay_held'
REPLAY_PENDING: Final = 'pending'
REPLAY_RUNNING: Final = 'running'
REPLAY_COMPLETED: Final = 'completed'
REPLAY_NOT_STARTED: Final = 'not_started'
#: Why a replay did not start (the row's ``held_replay.error``): what the platform admin can do.
REPLAY_INVOKE_FAILED: Final = "The held messages' replay could not start: cancel the delete again to retry it"
REPLAY_UNAVAILABLE: Final = ('The hard delete is off in this deployment: the messages held while it was on stay '
                             'kept until it is on again, then cancel the delete again to replay them')


def _repeated_cancel(workspaces: Any, row: Mapping[str, Any], ws: str,
                     replay: Callable[[dict[str, Any]], Any] | None, now: datetime) -> dict[str, Any]:
    """A cancel of a delete already cancelled: the cancelled job, its held messages' replay asked again first while
    that replay has not completed (a row from before 8.00.00 names none: nothing was held)."""
    previous = row.get(HELD_REPLAY_FIELD)
    if isinstance(previous, Mapping) and previous.get('status') != REPLAY_COMPLETED:
        start_replay(workspaces, ws, replay, now)
        return job_view(_read_job(workspaces, ws) or row, now)
    return job_view(row, now)


def record_replay(workspaces: Any, ws: str, replay: Mapping[str, Any]) -> bool:
    """Write the job row's ``held_replay`` while the row reads ``cancelled``; whether it was written."""
    return _update(workspaces, ws, {HELD_REPLAY_FIELD: dict(replay)}, '#status = :cancelled', {'#status': 'status'},
                   {':cancelled': CANCELLED}) is not None


def start_replay(workspaces: Any, ws: str, replay: Callable[[dict[str, Any]], Any] | None, now: datetime, *,
                 pending: bool = True) -> None:
    """Ask the delete job to replay the workspace's held messages (``replay``: its asynchronous invoke with
    ``{workspace_id, replay_held: true}``), the row's ``held_replay`` ``pending`` first (``pending``; the cancel's own
    transaction wrote it already). Without the job (the flag off) or when the invoke fails, the row says
    ``not_started`` and why, best effort: the cancel itself has succeeded, and a repeat of it asks again."""
    at = now.isoformat()
    try:
        if replay is None:
            record_replay(workspaces, ws, {'status': REPLAY_NOT_STARTED, 'at': at, 'error': REPLAY_UNAVAILABLE})
            return
        if pending:
            record_replay(workspaces, ws, {'status': REPLAY_PENDING, 'at': at})
        try:
            replay({WORKSPACE_FIELD: ws, REPLAY_EVENT_FIELD: True})
        except (ClientError, BotoCoreError) as error:
            logger.warning('Could not start the held messages replay',
                           extra={'workspace_id': ws, 'error_type': type(error).__name__})
            record_replay(workspaces, ws, {'status': REPLAY_NOT_STARTED, 'at': at, 'error': REPLAY_INVOKE_FAILED})
    except (ClientError, BotoCoreError) as error:
        logger.warning('Could not record the held messages replay on the delete job row',
                       extra={'workspace_id': ws, 'error_type': type(error).__name__})


#: The delete job's Powertools service (lib/utils/function-names.ts ``WORKSPACE_DELETE_FUNCTION_BASE_NAME``, the same
#: in every deployment): the dimension of ``needs_operator``'s metric whoever prints it, the job or the resume route,
#: which is what the logs API's alarm reads (``OPS_ALERTS_WORKSPACE_DELETE_SERVICE``).
WORKSPACE_DELETE_SERVICE: Final = 'voc-workspace-delete'


def needs_operator(ws: str, *, discard: bool) -> None:
    """Say that the delete of ``ws`` needs an operator (no resume left: shared/ops_alerts.py alarms on it): one EMF
    line, ``WorkspaceDeleteNeedsOperator`` = 1 by the deployment and the delete's service (the deployment since
    8.00.00: the service is the same in every deployment), and an error log naming the workspace and whether it is
    M4's discard; no row content. Printed by the job when it ends failed at the cap, and by ``resume_delete`` when it
    refuses a stopped delete at the cap or its last resume's invoke fails."""
    metric = {'Namespace': ops_alerts.WORKSPACE_DELETE_METRICS_NAMESPACE,
              'Dimensions': [[DEPLOYMENT_DIMENSION, 'service']],
              'Metrics': [{'Name': ops_alerts.WORKSPACE_DELETE_NEEDS_OPERATOR_METRIC, 'Unit': 'Count'}]}
    sys.stdout.write(json.dumps({'_aws': {'Timestamp': int(time.time() * 1000), 'CloudWatchMetrics': [metric]},
                                 DEPLOYMENT_DIMENSION: deployment_of(), 'service': WORKSPACE_DELETE_SERVICE,
                                 ops_alerts.WORKSPACE_DELETE_NEEDS_OPERATOR_METRIC: 1}) + '\n')
    sys.stdout.flush()
    logger.error('Workspace delete needs an operator: no resume left', extra={'workspace_id': ws, 'discard': discard})


def resume_delete(workspaces: Any, ws: object, actor: str, invoke: Callable[[dict[str, Any]], Any],
                  now: datetime) -> dict[str, Any]:
    """Invoke a stopped delete again from its checkpoint (the module docstring): 409 for one that is still moving or
    finished. The resume is recorded on the row (``resumes``) and in a ``resumed`` platform audit row first."""
    row = _platform_job(workspaces, ws)
    scope = stored_scope(row)
    refuse_marked_default(workspaces, scope.ws)
    # A finished job, or one still moving, first: its answer is NOT_RESUMABLE whatever its resume count.
    stopped = row.get('status') == FAILED or progress_stalled(row, now, _UNFINISHED, 'requested_at')
    if not stopped:
        raise ConflictError(NOT_RESUMABLE)
    if int(row.get('resumes') or 0) >= MAX_RESUMES:
        # A stalled job (it died without ending failed) is seen here first: said, as the job says its own failure.
        needs_operator(scope.ws, discard=is_discard(row))
        raise ConflictError(TOO_MANY_RESUMES)
    status = WAITING if row.get('phase') == PHASE_FENCE else RUNNING
    resumed = _update(
        workspaces, scope.ws, {'status': status, 'progress_at': now.isoformat(),
                               'resumes': int(row.get('resumes') or 0) + 1},
        # Stopped: failed, or unfinished and unmoved for STALE_AFTER (a row whose start was never claimed has no
        # progress_at if it was written before the request wrote one: its requested_at says how old it is).
        '(#status = :failed OR (#status IN (:waiting, :running) AND (progress_at < :stale OR '
        '(attribute_not_exists(progress_at) AND requested_at < :stale)))) '
        'AND (attribute_not_exists(resumes) OR resumes < :max)', {'#status': 'status'},
        {':failed': FAILED, ':waiting': WAITING, ':running': RUNNING, ':stale': (now - STALE_AFTER).isoformat(),
         ':max': MAX_RESUMES},
        returning=True)
    if resumed is None:
        raise ConflictError(NOT_RESUMABLE)
    at = now.isoformat()
    generation = resumed.get('generation')
    event: dict[str, Any] = {WORKSPACE_FIELD: scope.ws}
    if generation is not None:
        # The next generation from the last one claimed (a job that never claimed one starts at 0 again). The
        # generation only: the job reads where it is from the row's checkpoint, never from its event.
        event['run'] = {'generation': int(generation) + 1}
    try:
        put_new_audit_row(workspaces, {'pk': AUDIT_PARTITION, 'sk': audit_sort_key(at), 'kind': RESUMED, 'at': at,
                                       'workspace_id': scope.ws, 'actor': actor, 'platform_admin': True,
                                       'phase': resumed.get('phase')})
        invoke(event)
    except (ClientError, BotoCoreError) as error:
        # The row reads moving since the update above: it ends `failed` again (best effort), so the platform admin
        # can resume at once instead of an hour later, and is told so.
        _fail_unstarted(workspaces, scope.ws, RESUME_FAILED)
        if int(resumed.get('resumes') or 0) >= MAX_RESUMES:  # the last resume never reached the job
            needs_operator(scope.ws, discard=is_discard(resumed))
        raise ServiceError(RESUME_FAILED) from error
    logger.info('Workspace delete resumed', extra={'workspace_id': scope.ws})
    return job_view(resumed, now)
