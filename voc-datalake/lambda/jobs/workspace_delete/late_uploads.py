"""A late upload's sweep (8.00.00, G108; docs/multi-workspace.md, "Export and delete" step 4; the event:
shared/late_uploads.py).

An upload link minted just before a workspace's delete can land its file after the ``import_objects`` sweep and its
verify (S3 checks a link's expiry when the PUT starts, and a workspace's import links live 15 minutes). The import
trigger refuses to ingest it and hands it here (plugins/_shared/late_uploads.py). This sweeps the workspace's
``ws/{ws}/`` of the import bucket again, as the ``import_objects`` sweep does (every open upload aborted, then every
version and delete marker deleted by its version id), but only once the delete has begun deleting AND may have passed
that sweep:

* the job row's claim (``claim_late_sweep``, one conditional UpdateItem that adds 1 to ``late_upload_sweeps``) holds
  only while the row names the workspace, reads ``running``, ``failed`` or ``completed``, is in the ``import_objects``
  phase or a later one (``swept_phases``), and is no discard's (M4's discard holds the migration lock page by page;
  its own sweep and verify keep its prefix). A delete still in its fence deletes nothing (a cancel may still win, and
  the file is then the active workspace's again); one before ``import_objects`` will sweep the file itself. The claim
  is written before anything is deleted, so the row says a late sweep ran even if the invocation dies in it;
* the sweep stops when the time runs low: what it leaves is then either for the job's own sweep, or another late
  object's event (each object's notification hands its own);
* then the counts, on the job row (``late_objects_deleted``, ``late_uploads_aborted``, added) and in the platform's
  audit (an ``AUDIT#workspace-deletes`` row of kind ``late_uploads_removed``: the workspace, the counts, whether the
  prefix was left empty; never a key).

It never claims a generation, writes no checkpoint and invokes nothing. Any AWS error is raised (logged by its type
only): the invocation fails, visible in the worker's Lambda ``Errors``; the file is left to the bucket's 90-day expiry.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Final

from botocore.exceptions import ClientError

from shared import workspace_deletes
from shared.audit_rows import put_new_audit_row
from shared.aws import is_conditional_check_failure
from shared.logging import logger
from shared.workspace import audit_sort_key
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceObjectVersions, WorkspaceScope

#: The job row's counts of the late sweeps: claimed, objects deleted, open uploads aborted.
LATE_SWEEPS_FIELD: Final = 'late_upload_sweeps'
LATE_DELETED_FIELD: Final = 'late_objects_deleted'
LATE_ABORTED_FIELD: Final = 'late_uploads_aborted'
#: The platform audit row's kind.
LATE_UPLOADS_REMOVED: Final = 'late_uploads_removed'
#: Rounds a version S3 would not delete gets before the sweep fails (as sweeps.py ``_OBJECT_RETRIES``).
OBJECT_RETRIES: Final = 5
#: The job statuses of a delete that has begun deleting (a ``failed`` one in a later phase than the fence).
_BEGUN: Final = (workspace_deletes.RUNNING, workspace_deletes.FAILED, workspace_deletes.COMPLETED)


@dataclass(frozen=True)
class LateSweep:
    """What one late sweep removed, and whether it left the prefix empty (False: the time ran low)."""

    deleted: int
    aborted: int
    complete: bool


def claim_late_sweep(workspaces: Any, ws: str, swept_phases: Sequence[str]) -> bool:
    """Add 1 to the job row's ``late_upload_sweeps`` when its delete has begun deleting and may have passed the
    ``import_objects`` sweep (the module docstring); whether it was claimed. Any other DynamoDB error is raised."""
    if not swept_phases:
        raise ValueError('a late sweep needs the phases past the import sweep')
    phases = {f':phase{index}': phase for index, phase in enumerate(swept_phases)}
    statuses = {f':status{index}': status for index, status in enumerate(_BEGUN)}
    condition = (f'attribute_exists(pk) AND #ws = :ws AND #status IN ({", ".join(statuses)}) '
                 f'AND #phase IN ({", ".join(phases)}) AND (attribute_not_exists(#discard) OR #discard <> :true)')
    try:
        workspaces.update_item(
            Key=workspace_deletes.job_key(ws), UpdateExpression='ADD #sweeps :one', ConditionExpression=condition,
            ExpressionAttributeNames={'#sweeps': LATE_SWEEPS_FIELD, '#ws': WORKSPACE_FIELD, '#status': 'status',
                                      '#phase': 'phase', '#discard': workspace_deletes.DISCARD_FIELD},
            ExpressionAttributeValues={':one': 1, ':ws': ws, ':true': True, **statuses, **phases},
            ReturnValues='NONE')
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def sweep_prefix(versions: WorkspaceObjectVersions, time_left: Callable[[], bool]) -> LateSweep:
    """Abort every open upload under the workspace, then delete its versions and delete markers a page at a time
    while ``time_left()``; a version S3 refuses is listed again, and fails the sweep after ``OBJECT_RETRIES``
    rounds."""
    aborted = 0
    for key, upload_id in versions.open_uploads():
        versions.abort_upload(key, upload_id)
        aborted += 1
    deleted, failed_rounds = 0, 0
    while time_left():
        page = versions.list_page(None)
        if not page.versions:
            return LateSweep(deleted, aborted, complete=True)
        failures = versions.delete(page.versions)
        deleted += len(page.versions) - len(failures)
        if failures:
            failed_rounds += 1
            if failed_rounds >= OBJECT_RETRIES:
                raise RuntimeError(f'{len(failures)} object versions could not be deleted')
    return LateSweep(deleted, aborted, complete=False)


def record_late_sweep(workspaces: Any, ws: str, sweep: LateSweep, at: str) -> None:
    """The sweep's counts added on the job row, then the platform's ``late_uploads_removed`` audit row."""
    workspaces.update_item(
        Key=workspace_deletes.job_key(ws), UpdateExpression='ADD #deleted :deleted, #aborted :aborted',
        ConditionExpression='attribute_exists(pk)',
        ExpressionAttributeNames={'#deleted': LATE_DELETED_FIELD, '#aborted': LATE_ABORTED_FIELD},
        ExpressionAttributeValues={':deleted': sweep.deleted, ':aborted': sweep.aborted}, ReturnValues='NONE')
    put_new_audit_row(workspaces, {
        'pk': workspace_deletes.AUDIT_PARTITION, 'sk': audit_sort_key(at), 'kind': LATE_UPLOADS_REMOVED, 'at': at,
        'workspace_id': ws, 'objects_deleted': sweep.deleted, 'uploads_aborted': sweep.aborted,
        'complete': sweep.complete})


def handle_late_uploads(scope: WorkspaceScope, workspaces: Any, versions: WorkspaceObjectVersions, *,
                        swept_phases: Sequence[str], time_left: Callable[[], bool],
                        now: Callable[[], str]) -> dict[str, Any]:
    """One late upload's event (the module docstring): ``not_begun`` when the claim does not hold, else ``swept``
    with the counts."""
    if not claim_late_sweep(workspaces, scope.ws, swept_phases):
        logger.info('Late upload left to the delete (not begun, before its import sweep, a discard, or no delete)',
                    extra={'workspace_id': scope.ws})
        return {'status': 'not_begun', 'workspace_id': scope.ws}
    try:
        sweep = sweep_prefix(versions, time_left)
        record_late_sweep(workspaces, scope.ws, sweep, now())
    except Exception as error:
        # The error TYPE only: a message could quote a key back into the logs.
        logger.error('Late upload sweep failed',  # noqa: TRY400 — the error TYPE only: a traceback could quote a key
                     extra={'workspace_id': scope.ws, 'error_type': type(error).__name__})
        raise
    logger.info('Late uploads removed', extra={'workspace_id': scope.ws, 'objects_deleted': sweep.deleted,
                                               'uploads_aborted': sweep.aborted, 'complete': sweep.complete})
    return {'status': 'swept', 'workspace_id': scope.ws, 'objects_deleted': sweep.deleted,
            'uploads_aborted': sweep.aborted, 'complete': sweep.complete}
