"""Where a run's review lists are kept (8.00.00, TENETS.md D8: a workspace's data is its own).

A run lists, by key only, the whole files an erasure kept (``files_needing_review``), the product documents it could
not judge (``files_not_checked``) and the live engineering runs that held one it reached (``engineering_runs_holding``),
each ``{count, keys, more}`` (runs.py). The deployment's own runs keep the lists on their ``AUDIT#retention`` row, as
before. A WORKSPACE's job (runs.py ``job_scope`` not None: its job row is in the workspace's own partition) names the
workspace's own objects and runs there, so its lists go to the workspace's own audit, ``AUDIT#WS#{ws}`` in
voc-workspaces (the layer's ``control_partition``), one row per run (``KIND``), and the deployment-wide row keeps the
counts alone (``count``, ``more``) with ``REVIEW_LISTS_IN`` saying where the keys are. The workspace's job row
(``WS#{ws}#JOB#erasure``, runs.py ``finish_erasure_job``) keeps the lists too, as before: the erasure panel reads them
there.

The workspace's row is put once (TENETS.md D4): its sort key is the run's own (``{started_at}#{run_id}``, the same at
every hand-over and every retry) and the put is conditional on a new key, so a retried put whose first attempt landed
(botocore retries a put whose answer was lost) finds the row there and counts it written; nothing reads it back (the
role holds no read of the workspace's audit partition, and only the named audit writers may put a row there).

When that row cannot be written (an AWS fault, or no voc-workspaces configured), the deployment's row still carries
the counts and says the lists are on the job's row only (``LISTS_ON_JOB_ROW``), the alarm's metric is emitted
(registries.py ``FAILED_METRIC``, by this failure's name) and the invocation then fails (``ReviewListsNotRecorded``,
raised by runs.py ``write_audit`` once the deployment's row is written): never silent, and the keys never reach the
deployment-wide row.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from jobs.retention import registries
from shared.aws import is_conditional_check_failure
from shared.logging import logger
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope, control_partition

#: The workspace audit row's kind.
KIND: Final = 'erasure_review_lists'
#: On the deployment's row of a workspace's job: where the keys of its lists are.
REVIEW_LISTS_IN: Final = 'review_lists_in'
#: The workspace's own audit, ``AUDIT#WS#{ws}`` (the row was written).
LISTS_IN_WORKSPACE_AUDIT: Final = 'workspace_audit'
#: The workspace's job row only (the workspace's audit row could not be written).
LISTS_ON_JOB_ROW: Final = 'workspace_job_row'
#: The run fields the workspace's row carries beside its lists, when the run has them.
_ROW_FIELDS: Final = ('job_id', 'mode', 'field', 'source', 'legal_basis', 'started_at')


class ReviewListsNotRecorded(RuntimeError):
    """A workspace job's review lists could not be put in the workspace's own audit (the job row still holds them)."""


def counts_only(lists: Mapping[str, Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Each list as ``{count, more}``: what the deployment's row of a workspace's job says of it, never a key."""
    return {name: {'count': listed['count'], 'more': listed['more']} for name, listed in lists.items()}


def _sort_key(run: Mapping[str, Any]) -> str:
    """The run's own sort key: the same at every hand-over and every retry of the put."""
    return f"{run['started_at']}#{run['run_id']}"


def put_workspace_lists(workspaces_table: Any, scope: WorkspaceScope, run: Mapping[str, Any], status: str,
                        lists: Mapping[str, Mapping[str, Any]]) -> None:
    """Put the run's lists in ``scope``'s own audit, once: a row already at the run's key is this run's (written)."""
    item = {
        'pk': control_partition(scope, 'audit'), 'sk': _sort_key(run), 'kind': KIND, 'run_id': run['run_id'],
        'status': status, **{name: run[name] for name in _ROW_FIELDS if run.get(name)}, **lists, 'at': now_iso(),
    }
    try:
        workspaces_table.put_item(Item=item, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as e:
        if not is_conditional_check_failure(e):
            raise
        logger.info('The review lists were already in the workspace audit', extra={'run_id': run['run_id']})


def audit_fields(workspaces_table: Any, scope: WorkspaceScope | None, run: Mapping[str, Any], status: str,
                 lists: Mapping[str, Mapping[str, Any]]) -> tuple[dict[str, Any], ReviewListsNotRecorded | None]:
    """The deployment row's fields for the run's ``lists`` (each ``{count, keys, more}``, only the non-empty ones),
    and the failure ``write_audit`` raises once that row is written. The deployment's own run (``scope`` None) keeps
    the lists whole, as before; a workspace's job puts them in its own audit and keeps the counts alone."""
    if not lists:
        return {}, None
    if scope is None:
        return dict(lists), None
    reason = 'voc-workspaces is not configured' if workspaces_table is None else None
    if reason is None:
        try:
            put_workspace_lists(workspaces_table, scope, run, status, lists)
        except (ClientError, BotoCoreError) as e:
            reason = type(e).__name__
    if reason is None:
        return {**counts_only(lists), REVIEW_LISTS_IN: LISTS_IN_WORKSPACE_AUDIT}, None
    logger.error('Could not put the review lists in the workspace audit; they stay on its job row',
                 extra={'run_id': run['run_id'], 'workspace_id': scope.ws, 'error_type': reason})
    registries.emit(registries.FAILED_METRIC, ReviewListsNotRecorded.__name__)
    return {**counts_only(lists), REVIEW_LISTS_IN: LISTS_ON_JOB_ROW}, ReviewListsNotRecorded(reason)
