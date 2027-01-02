"""``voc-briefing``: the per-user morning brief worker (docs/briefing.md).

Two entry points on one function:

- EventBridge, every 15 minutes: the dispatcher queues the subscribers whose local
  brief hour has passed (``briefing/dispatch.py``): the deployment's (unless the migration's freeze or mark closes
  its pass, ``run_dispatch``), then each active workspace's own. Nobody subscribed = one empty Query, plus one per
  active workspace and one a page of the platform's listing.
- SQS ``voc-briefing`` (batch 1, at most 2 concurrent — the Bedrock quota is shared):
  build one user's brief (``briefing/build.py``), from a scheduled dispatch or a
  Refresh (``POST /settings/my-briefing/refresh``), in the workspace the message names (``workspace_id``) or the
  deployment's without one.

A message that cannot be valid is dropped (logged); a transient fault (Cognito,
DynamoDB, SNS) fails the record so SQS retries it, then the DLQ keeps it.

Bundled as ``briefing/`` + ``shared/``; tests import it as ``briefing.handler``.
"""
from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from briefing.build import BuildRequest, Tables, build_for_user
from briefing.dispatch import dispatch
from briefing.identity import DirectoryUnavailable
from shared import briefing_store as store
from shared.aws import get_dynamodb_resource, get_sqs_client
from shared.briefing_requests import REASON_REFRESH, REASON_SCHEDULED
from shared.exceptions import ApiError
from shared.ingest_tables import scoped_calls
from shared.invocation_cost import instrumented_handler
from shared.logging import logger, metrics
from shared.migration_freeze import deployment_frozen
from shared.migration_mark import BranchClosed, branch_closed_because, branch_skip, deployment_branch_closed
from shared.scheduled_runs import recorded_run
from shared.warm_init import warm_at_init
from shared.workspace_listing import active_workspaces
from shared.ws_repo import message_scope

REASONS: Final = (REASON_REFRESH, REASON_SCHEDULED)
TRANSIENT: Final = (DirectoryUnavailable, ClientError, BotoCoreError, ApiError)
_TABLE_ENVS: Final = {
    'feedback': 'FEEDBACK_TABLE', 'aggregates': 'AGGREGATES_TABLE', 'memory': 'MEMORY_TABLE',
    'agents': 'AGENTS_TABLE', 'projects': 'PROJECTS_TABLE', 'radar': 'RADAR_TABLE',
    'workspaces': 'WORKSPACES_TABLE',
}


def tables() -> Tables:
    names = {field: os.environ.get(env, '') for field, env in _TABLE_ENVS.items()}
    return Tables(**{field: _table(name) if name else None for field, name in names.items()})


def _table(name: str) -> Any:
    """The DynamoDB table ``name`` (one resource, built at INIT)."""
    return get_dynamodb_resource().Table(name)


def parse_request(body: str) -> BuildRequest | None:
    """The build request in a queue body, None when it is not one (a ``workspace_id`` that names no workspace
    included: such a brief is never built as the deployment's instead, shared/ws_repo.py ``message_scope``)."""
    try:
        message = json.loads(body)
    except ValueError:
        return None
    if not isinstance(message, dict) or message.get('kind') != 'build':
        return None
    sub, username, reason = message.get('sub'), message.get('username'), message.get('reason')
    if not (isinstance(sub, str) and sub and isinstance(username, str) and username and reason in REASONS):
        return None
    refused, workspace = message_scope(message)
    if refused:
        return None
    return BuildRequest(sub=sub, username=username, reason=str(reason), workspace=workspace)


def _site_url(aggregates: Any, request: BuildRequest) -> str:
    """The SPA link stored on the subscriber row (from the settings API's CORS origin and the workspace's path)."""
    key = store.subscriber_key(request.sub, workspace=request.workspace)
    item = scoped_calls(aggregates, request.workspace).get_item(Key=key).get('Item') or {}
    url = item.get('site_url')
    return url if isinstance(url, str) and url.startswith('https://') else ''


def consume(event: Mapping[str, Any], now: datetime) -> dict[str, list[dict[str, str]]]:
    """Partial-batch response: the records to retry."""
    resources = tables()
    failures: list[dict[str, str]] = []
    for record in event.get('Records') or []:
        request = parse_request(str(record.get('body') or ''))
        if request is None:
            logger.warning('Dropped an unreadable brief message')
            continue
        try:
            build_for_user(resources, replace(request, site_url=_site_url(resources.aggregates, request)), now)
        except TRANSIENT:
            logger.exception('Brief build failed; it will be retried')
            metrics.add_metric(name='BriefBuildErrors', unit='Count', value=1)
            failures.append({'itemIdentifier': str(record.get('messageId'))})
    return {'batchItemFailures': failures}


def run_dispatch(now: datetime) -> dict[str, Any]:
    """The schedule's tick: queue the subscribers whose brief is due (``briefing/dispatch.py``), the deployment's and
    then every active workspace's (8.00.00, 3h-S10: shared/workspace_listing.py ``active_workspaces``, one Query a
    page of the platform's listing, then each workspace's own subscriber rows, ``WS#{ws}#BRIEF`` ``SUB#…``).

    The deployment's pass is skipped while the migration's freeze is set (``_deployment_frozen``, M3's cut-over:
    docs/multi-workspace.md "The scheduled jobs") and once the deployment moved (a mark and no freeze), counted
    ``BriefDispatchDeploymentFrozen`` and named in ``skipped``; the workspaces' passes run either way (a workspace
    that is not active, a migrating default among them, is not listed). A freeze or a mark that cannot be read fails
    the tick, the next one tries again. One workspace's failed pass is logged and counted
    (``BriefDispatchWorkspaceErrors``); the others still run. A Refresh is not a schedule (the settings API refuses
    the deployment's while frozen, shared/deployment_freeze.py), and a build already queued is drained by M3's
    quiescence."""
    queue_url = os.environ.get('BRIEFING_QUEUE_URL', '')
    resources = tables()
    if not queue_url or resources.aggregates is None:
        logger.warning('Brief dispatcher not configured; nothing to do')
        return {'subscribers': 0, 'queued': 0}
    sqs = get_sqs_client()
    summary: dict[str, Any] = {'subscribers': 0, 'queued': 0, 'workspaces': 0}
    if closed := _deployment_frozen():
        logger.info(f"Brief dispatch: the deployment's pass skipped: {branch_closed_because(closed)}")
        metrics.add_metric(name='BriefDispatchDeploymentFrozen', unit='Count', value=1)
        summary['skipped'] = branch_skip(closed)
    else:
        _add(summary, dispatch(resources.aggregates, sqs, queue_url, now, workspace=None))
    for workspace in active_workspaces(resources.workspaces) if resources.workspaces is not None else ():
        try:
            _add(summary, dispatch(resources.aggregates, sqs, queue_url, now, workspace=workspace))
            summary['workspaces'] += 1
        except TRANSIENT:
            logger.exception("Brief dispatch failed for one workspace's pass", extra={'workspace_id': workspace.ws})
            metrics.add_metric(name='BriefDispatchWorkspaceErrors', unit='Count', value=1)
    metrics.add_metric(name='BriefsQueued', unit='Count', value=summary['queued'])
    return summary


def _add(summary: dict[str, Any], one: Mapping[str, int]) -> None:
    summary['subscribers'] += one['subscribers']
    summary['queued'] += one['queued']


def _deployment_frozen() -> BranchClosed | None:
    """Why the dispatch is closed, else None: ``'frozen'`` while the migration's freeze is set, ``'moved'`` once the
    cut-over's mark stands with no freeze (shared/migration_mark.py ``deployment_branch_closed``: the freeze row, then
    the mark, each one strongly consistent GetItem in voc-workspaces; the name kept from before the mark, 7.581.00).
    Without ``WORKSPACES_TABLE`` nothing can tell, so it raises, as a failed read does: never read as open."""
    name = os.environ.get('WORKSPACES_TABLE', '')
    if not name:
        raise RuntimeError("WORKSPACES_TABLE is not configured: the migration's freeze or the mark cannot be read")
    return deployment_branch_closed(_table(name), read_freeze=deployment_frozen)


def _is_sqs(event: Mapping[str, Any]) -> bool:
    records = event.get('Records')
    return isinstance(records, list) and all(
        isinstance(r, Mapping) and r.get('eventSource') == 'aws:sqs' for r in records)


# Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
warm_at_init(get_dynamodb_resource, get_sqs_client)


@instrumented_handler
def lambda_handler(event: dict, context: Any) -> dict:
    now = datetime.now(UTC)
    if _is_sqs(event):
        return consume(event, now)
    # The tick's run is recorded in voc-aggregates before ``run_dispatch`` reads the freeze, and ended after it,
    # whatever happened (shared/scheduled_runs.py): so the migration sees a dispatch already under way when its freeze
    # lands. Without ``AGGREGATES_TABLE`` the tick fails before it dispatches.
    aggregates = os.environ.get('AGGREGATES_TABLE', '')
    with recorded_run(_table(aggregates) if aggregates else None, 'briefing_dispatch', context, now):
        return run_dispatch(now)
