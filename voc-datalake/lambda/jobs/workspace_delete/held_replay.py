"""voc-workspace-delete's replay of a cancelled delete's held messages (8.01.00, G107; shared/held_messages.py).

Started by the cancel (shared/workspace_deletes.py ``start_replay``) with ``{workspace_id, replay_held: true}``, the
workspace named by the cancel's stored job row, never a body. It runs only while that row reads ``cancelled`` and the
workspace's ``META`` reads ``active`` (a delete requested again meanwhile keeps the rows: its sweeps remove them, or
its own cancel replays them). Then, a page at a time, oldest first: each held body is sent to the processing queue as
SQS first delivered it (one SendMessage), then its row deleted (shared/held_messages.py ``replay_rows``). Before its
time runs out it hands the rest to a new invocation of itself (``{…, replayed, unreadable, start}``). At the end the
job row's ``held_replay`` reads ``completed`` with its counts and the platform's ``AUDIT#workspace-deletes`` gets a
``held_replayed`` row (counts, never a body).

A failure (an AWS error, a hand-over that cannot be invoked) leaves the rows not yet sent where they are and the job
row ``failed`` with the error's type only: a platform admin's repeated cancel starts it again, and a message sent twice
is processed once (the processor's idempotency key).

Env: ``WORKSPACES_TABLE``, ``PROCESSING_QUEUE_URL``.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import held_messages, workspace_deletes
from shared.audit_rows import put_new_audit_row
from shared.aws import get_sqs_client, invoke_lambda_async
from shared.jobs import has_time_left
from shared.logging import logger
from shared.tables import get_workspaces_table
from shared.workspace import audit_sort_key
from shared.workspace_ids import ACTIVE
from shared.ws_repo import (
    LOOKUP_SORT_KEY,
    WORKSPACE_FIELD,
    WorkspaceScope,
    control_partition,
    control_query,
    message_scope,
)

#: Hand over when less than this is left (a page's sends and deletes fit well inside it).
TIME_RESERVE_MS: Final = 60 * 1000
PROCESSING_QUEUE_URL_ENV: Final = 'PROCESSING_QUEUE_URL'
#: The platform audit row's kind.
HELD_REPLAYED: Final = 'held_replayed'
NOT_CONFIGURED: Final = 'The processing queue is not configured: the held messages were kept'
_AWS_ERRORS: Final = (ClientError, BotoCoreError)


def _counts(event: Mapping[str, Any]) -> held_messages.ReplayCounts:
    def number(name: str) -> int:
        value = event.get(name)
        return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0
    return held_messages.ReplayCounts(replayed=number('replayed'), unreadable=number('unreadable'))


def _start(event: Mapping[str, Any], scope: WorkspaceScope) -> dict[str, Any] | None:
    """The page a hand-over carried, only when it names the workspace's own control partition (the layer checks it
    again: shared/ws_repo.py ``control_query``)."""
    start = event.get('start')
    if (isinstance(start, Mapping) and start.get('pk') == control_partition(scope, 'meta')
            and isinstance(start.get('sk'), str)):
        return {'pk': start['pk'], 'sk': start['sk']}
    return None


def _active(workspaces: Any, scope: WorkspaceScope) -> bool:
    """Whether ``META`` reads ``active``: a strongly consistent Query of the control partition, the job's own check
    (handler.py ``_active_again``), so the role needs no GetItem of voc-workspaces."""
    page = control_query(scope, workspaces, 'meta', sort_condition='#sk = :meta',
                         ExpressionAttributeNames={'#sk': 'sk'},
                         ExpressionAttributeValues={':meta': LOOKUP_SORT_KEY}, ConsistentRead=True)
    found = page.get('Items')
    return isinstance(found, list) and bool(found) and found[0].get('status') == ACTIVE


def _record(workspaces: Any, ws: str, status: str, counts: held_messages.ReplayCounts, **extra: str) -> bool:
    """The job row's ``held_replay``, written only while the row reads ``cancelled``; whether it was."""
    return workspace_deletes.record_replay(workspaces, ws, {
        'status': status, 'at': datetime.now(UTC).isoformat(), 'replayed': counts.replayed,
        'unreadable': counts.unreadable, **extra})


def _finish(workspaces: Any, ws: str, counts: held_messages.ReplayCounts) -> dict[str, Any]:
    at = datetime.now(UTC).isoformat()
    put_new_audit_row(workspaces, {'pk': workspace_deletes.AUDIT_PARTITION, 'sk': audit_sort_key(at),
                                   'kind': HELD_REPLAYED, 'at': at, 'workspace_id': ws, 'replayed': counts.replayed,
                                   'unreadable': counts.unreadable})
    _record(workspaces, ws, workspace_deletes.REPLAY_COMPLETED, counts)
    logger.info('Held messages replayed', extra={'workspace_id': ws, 'replayed': counts.replayed,
                                                 'unreadable': counts.unreadable})
    return {'status': 'replayed', 'replayed': counts.replayed, 'unreadable': counts.unreadable}


def _walk(workspaces: Any, scope: WorkspaceScope, event: Mapping[str, Any], context: Any, queue_url: str,
          counts: held_messages.ReplayCounts) -> dict[str, Any]:
    sqs = get_sqs_client()
    start = _start(event, scope)
    while True:
        if not has_time_left(context, TIME_RESERVE_MS):
            invoke_lambda_async(context.function_name, {
                WORKSPACE_FIELD: scope.ws, workspace_deletes.REPLAY_EVENT_FIELD: True, 'replayed': counts.replayed,
                'unreadable': counts.unreadable, **({'start': start} if start else {})})
            _record(workspaces, scope.ws, workspace_deletes.REPLAY_RUNNING, counts)
            return {'status': 'continued', 'replayed': counts.replayed}
        page = held_messages.held_page(workspaces, scope, start)
        held_messages.replay_rows(workspaces, scope, page,
                                  lambda body: sqs.send_message(QueueUrl=queue_url, MessageBody=body), counts)
        if page.following is None:
            return _finish(workspaces, scope.ws, counts)
        start = page.following


def handle(event: Mapping[str, Any], context: Any) -> dict[str, Any]:
    """One invocation of the replay (the module docstring)."""
    refused, scope = message_scope(event)
    if refused or scope is None:
        logger.error('Held messages replay event without a valid workspace')
        return {'status': 'ignored'}
    workspaces = get_workspaces_table()
    counts = _counts(event)
    # The job row moves to `running` only while it reads `cancelled`: that write is the check (no read of the row).
    if not (_active(workspaces, scope) and _record(workspaces, scope.ws, workspace_deletes.REPLAY_RUNNING, counts)):
        logger.info('Held messages not replayed: the delete is no longer cancelled or the workspace not active',
                    extra={'workspace_id': scope.ws})
        return {'status': 'not_cancelled'}
    queue_url = os.environ.get(PROCESSING_QUEUE_URL_ENV, '')
    if not queue_url:
        logger.error(NOT_CONFIGURED, extra={'workspace_id': scope.ws})
        _record(workspaces, scope.ws, workspace_deletes.REPLAY_NOT_STARTED, counts, error=NOT_CONFIGURED)
        return {'status': 'not_configured'}
    try:
        return _walk(workspaces, scope, event, context, queue_url, counts)
    except _AWS_ERRORS as error:
        # The error's type only: a message could quote a body. The rows not sent stay for the next replay.
        logger.error('Held messages replay failed', extra={'workspace_id': scope.ws,  # noqa: TRY400 - the type only
                                                           'error_type': type(error).__name__})
        _record(workspaces, scope.ws, workspace_deletes.FAILED, counts,
                error=f'The replay stopped ({type(error).__name__}): cancel the delete again to resume it')
        return {'status': 'failed', 'replayed': counts.replayed}
