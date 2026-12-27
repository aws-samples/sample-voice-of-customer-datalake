"""
Memory retention (``voc-memory-retention``) — daily EventBridge schedule.

Archives (never deletes — archive is restorable) every company and personal
memory that ``memory_policy.should_archive`` says has run out:

* ``decay``     — no +1 / use / confirmation for 90 days;
* ``dated``     — past ``expires_at`` (e.g. a quarter objective at quarter end);
* ``long_term`` — never.

Reads the gsi1 status partitions (active, proposed, conflict) so personal
memories are covered without enumerating users, projected to the fields the
decision needs (no embeddings). The deployment's first, then each active
workspace's own (``WS#{ws}#MEMSTATUS#…``; the workspaces from the platform's
listing in voc-workspaces, shared/platform_workspaces.py). Bounded by the
invocation's remaining time; whatever is left is picked up the next day. While
the migration's freeze is set, and once the deployment moved (its mark), the
deployment's are left (``sweep``'s ``frozen``).
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable, Mapping
from datetime import UTC, datetime
from typing import Any, Final

from aws_lambda_powertools.metrics import MetricUnit

from shared import memory_policy as policy
from shared import memory_store as store
from shared import usage_meter
from shared.aws import get_dynamodb_resource, is_conditional_check_failure
from shared.invocation_cost import instrumented_handler
from shared.logging import logger, metrics
from shared.migration_freeze import deployment_frozen
from shared.migration_mark import BranchClosed, branch_closed_because, deployment_branch_closed
from shared.scheduled_runs import recorded_run
from shared.timestamps import now_iso
from shared.warm_init import warm_at_init
from shared.workspace_listing import active_workspaces
from shared.ws_repo import WorkspaceScope, partition_scope

SWEPT_STATUSES: Final = (policy.STATUS_ACTIVE, policy.STATUS_PROPOSED, policy.STATUS_CONFLICT)
SAFETY_MARGIN_MS: Final = 15_000
# voc-aggregates: the sweep's run row only (shared/scheduled_runs.py).
AGGREGATES_TABLE = os.environ.get('AGGREGATES_TABLE', '')
DECISION_ATTRIBUTES: Final = (
    'pk', 'sk', 'memory_id', 'scope', 'status', 'retention', 'expires_at',
    'created_at', 'last_reinforced_at', 'last_used_at',
)


def archive(table, item: Mapping[str, Any], reason: str, now: datetime) -> bool:
    """Archive one memory; False when it vanished meanwhile."""
    try:
        store.set_fields(table, item, {'status': policy.STATUS_ARCHIVED, 'archived_reason': reason,
                                       'archived_at': now_iso(now)}, now=now)
    except Exception as exc:
        if is_conditional_check_failure(exc):
            return False
        raise
    workspace = partition_scope(item.get('pk'))
    store.append_event(table, str(item.get('memory_id')), 'archived', detail={'reason': reason}, now=now,
                       workspace=workspace)
    return True


def sweep(table, now: datetime, time_left_ms,
          workspaces: Callable[[], Iterable[WorkspaceScope]] = tuple,
          frozen: Callable[[], BranchClosed | bool | None] = lambda: None) -> dict[str, int]:
    """The deployment's memories first, then each workspace's (``workspaces()``, read only once the deployment's sweep
    is done, so a listing fault never stops it; logged and counted, those wait for the next run), in an order that
    rotates by day, so a run that ends on its time budget does not leave the same workspaces out every day.

    While the migration's freeze is set (``frozen()``, M3's cut-over: docs/multi-workspace.md "The scheduled jobs")
    the deployment's sweep is skipped (``MemoryRetentionDeploymentFrozen``) and only the workspaces' run, and so it
    is once the deployment moved (``frozen()`` answering ``'moved'``: a mark and no freeze, 7.581.00; counted the
    same, its log line saying it moved). A freeze or a mark that cannot be read skips it too (never read as open);
    the workspaces are still swept, then the error is raised, so the run fails and is counted."""
    archived = {'expired': 0, 'decayed': 0}
    unread: Exception | None = None
    try:
        skip = frozen()
    except Exception as error:  # raised below, after the workspaces' sweep
        logger.exception("The migration's freeze or the cut-over's mark could not be read; the deployment's memories "
                         'are left')
        skip, unread = True, error
    checked, stopped = 0, False
    if skip:
        if unread is None:
            logger.info(f"The deployment's memories are left: {branch_closed_because(skip)}")
            metrics.add_metric(name='MemoryRetentionDeploymentFrozen', unit=MetricUnit.Count, value=1)
    else:
        checked, stopped = _sweep_one(table, now, time_left_ms, None, archived)
    if not stopped:
        for workspace in _rotated(_listed(workspaces), now):
            more, stopped = _sweep_one(table, now, time_left_ms, workspace, archived)
            checked += more
            if stopped:
                break
    if unread is not None:
        raise unread
    return {'checked': checked, **archived}


def _listed(workspaces: Callable[[], Iterable[WorkspaceScope]]) -> list[WorkspaceScope]:
    try:
        return list(workspaces())
    except Exception:
        logger.exception('The workspaces could not be listed; their memories are swept on the next run')
        metrics.add_metric(name='MemoryRetentionListingFailures', unit=MetricUnit.Count, value=1)
        return []


def _rotated(workspaces: list[WorkspaceScope], now: datetime) -> list[WorkspaceScope]:
    """``workspaces`` starting at a different one each day."""
    if not workspaces:
        return []
    start = now.toordinal() % len(workspaces)
    return workspaces[start:] + workspaces[:start]


def _sweep_one(table, now: datetime, time_left_ms, workspace: WorkspaceScope | None,
               archived: dict[str, int]) -> tuple[int, bool]:
    """One partition set's sweep (the deployment's, or a workspace's): ``(checked, stopped on the time budget)``. Its
    lines are that scope's (shared/usage_meter.py ``attributed``, TENETS.md D8)."""
    with usage_meter.attributed(None if workspace is None else workspace.ws):
        checked = 0
        for scope in policy.SCOPES:
            for status in SWEPT_STATUSES:
                for item in store.query_status(table, scope, status, attributes=DECISION_ATTRIBUTES,
                                               workspace=workspace):
                    if time_left_ms() < SAFETY_MARGIN_MS:
                        logger.warning('Memory retention stopped on its time budget')
                        return checked, True
                    checked += 1
                    reason = policy.should_archive(item, now)
                    if reason is not None and archive(table, item, reason, now):
                        archived[reason] += 1
        return checked, False


def _deployment_frozen(workspaces_name: str) -> BranchClosed | None:
    """Why the deployment's sweep is skipped, else None: ``'frozen'`` or ``'moved'`` (shared/migration_mark.py
    ``deployment_branch_closed``, in voc-workspaces ``workspaces_name``; the name kept from before the mark,
    7.581.00); without the table nothing can tell, so it raises."""
    if not workspaces_name:
        raise RuntimeError("WORKSPACES_TABLE is not configured: the migration's freeze or the mark cannot be read")
    return deployment_branch_closed(_table(workspaces_name), read_freeze=deployment_frozen)


def _table(name: str) -> Any:
    """A table that is not a data-path one, by its name: voc-workspaces (the control plane: its listing, the
    migration's freeze row and the cut-over's mark) and voc-aggregates (the sweep's run row only,
    shared/scheduled_runs.py)."""
    return get_dynamodb_resource().Table(name)


# Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
warm_at_init(get_dynamodb_resource)


@instrumented_handler
def lambda_handler(_event: dict, context: Any) -> dict:
    table = store.get_memory_table()
    if table is None:
        raise RuntimeError('MEMORY_TABLE is not configured')
    workspaces_name = os.environ.get('WORKSPACES_TABLE', '')

    def workspaces() -> list[WorkspaceScope]:
        return active_workspaces(_table(workspaces_name)) if workspaces_name else []

    now = datetime.now(UTC)
    # The sweep is recorded in voc-aggregates before it reads the freeze, and ended after it, whatever happened
    # (shared/scheduled_runs.py): so the migration sees a sweep already under way when its freeze lands. Without
    # ``AGGREGATES_TABLE`` the sweep fails before it reads a memory.
    with recorded_run(_table(AGGREGATES_TABLE) if AGGREGATES_TABLE else None, 'memory_retention', context, now):
        result = sweep(table, now, context.get_remaining_time_in_millis, workspaces=workspaces,
                       frozen=lambda: _deployment_frozen(workspaces_name))
    total = result['expired'] + result['decayed']
    if total:
        metrics.add_metric(name='MemoriesArchived', unit=MetricUnit.Count, value=total)
    return result
