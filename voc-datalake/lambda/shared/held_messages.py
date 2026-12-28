"""A deleting workspace's held messages (8.00.00, G107; docs/multi-workspace.md, "Export and delete", step 3): the
processing queue's messages of a workspace whose hard delete is still in its fence are held, not dropped, so a cancel
loses none of them; they are dropped only once the delete has begun deleting (its sweeps then remove what was held).

Rows, in the workspace's own control partition of voc-workspaces::

    WS#{ws} / HELD#{sent ms, 13 digits}#{SQS message id}   held_body (the message body as SQS delivered it, gzip),
                                                          held_sent (SQS's SentTimestamp), held_at

* **Holding** (the feedback processor, ``hold_message``): ONE transaction of a check that the delete's job row
  (shared/workspace_deletes.py ``job_key``) still reads ``waiting`` or ``failed`` in the ``fence`` phase, the state a
  cancel moves (so of the two, the job's ``begin_sweeps`` and a hold, exactly one wins: nothing is held after the
  delete began), and the held row, write-once (a redelivery of the same message holds nothing new). An UpdateItem of
  the row's own attributes only, never a Put: the processor's grant reaches no other attribute of a control row.
* **Swept** by the hard delete with every other row of ``WS#{ws}`` but ``META`` (jobs/workspace_delete/sweeps.py
  ``control_rows``), so a completed delete leaves none; the verify pass checks that partition is empty.
* **Replayed** after a cancel (jobs/workspace_delete/held_replay.py, started by ``cancel_delete``): each row's body is
  sent to the processing queue as it was, then its row deleted, oldest first. A message sent twice (a stop between the
  send and the delete) is processed once (the processor's idempotency key); the erased-item rule still reads the body's
  own ``ingested_at`` (shared/erased_items.py ``queued_at``), so a replay never revives an item erased meanwhile.

A body that does not fit a row once compressed (``MAX_HELD_BYTES``) is not held: the processor drops it as before,
counted on its own metric. No fixed cost: rows and requests are pay per use.
"""
from __future__ import annotations

import gzip
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aggregates_check import TOO_LARGE
from shared.aws import cancelled_by_condition
from shared.ws_repo import WorkspaceControlRows, WorkspaceScope, control_partition, control_query

__all__ = ['HeldMessage', 'HeldPage', 'ReplayCounts', 'held_key', 'held_message', 'held_page', 'hold_message',
           'replay_rows']

#: The held rows' sort key prefix in ``WS#{ws}``.
HELD_PREFIX: Final = 'HELD#'
#: A hold writes its keys, ``held_body``, ``held_sent`` and ``held_at`` only: the processor's grant is held to them
#: (lib/stacks/processing-roles.ts ``PROCESSOR_HOLD_ATTRIBUTES``; LOCKSTEP in shared/test/test_held_messages.py).
#: The largest compressed body a row holds (an item is at most 400 KB, with its keys and other attributes).
MAX_HELD_BYTES: Final = 350_000
#: The job row's states a hold needs: the ones a cancel moves (shared/workspace_deletes.py ``cancel_delete``).
_CANCELLABLE: Final = ('waiting', 'failed')
_FENCE: Final = 'fence'
#: Held rows read a page (a body is small; the page's 1 MB bounds it too).
PAGE: Final = 100

#: ``hold_message``'s answers.
HELD: Final = 'held'
ALREADY_HELD: Final = 'already_held'
NOT_CANCELLABLE: Final = 'not_cancellable'


@dataclass(frozen=True)
class HeldMessage:
    """One delivery of the processing queue, as SQS gave it: its id, its SentTimestamp (epoch ms) and its body."""

    message_id: str
    sent: str
    body: str


def held_message(message_id: object, sent: object, body: object) -> HeldMessage | None:
    """A ``HeldMessage`` from a delivery's fields, or None when one is missing or not what SQS sends (a message id with
    no ``#``, a SentTimestamp of digits), so a delivery that cannot be keyed is never held under a made-up key."""
    if not (isinstance(message_id, str) and message_id and '#' not in message_id and isinstance(body, str)):
        return None
    if not (isinstance(sent, str) and sent.isascii() and sent.isdigit()):
        return None
    return HeldMessage(message_id=message_id, sent=sent, body=body)


def held_key(scope: WorkspaceScope, message: HeldMessage) -> dict[str, str]:
    """The held row's key: the workspace's control partition (shared/ws_repo.py ``control_partition``), sorted by the
    message's queued time, so a replay sends them in the order they were queued."""
    return {'pk': control_partition(scope, 'meta'), 'sk': f'{HELD_PREFIX}{int(message.sent):013d}#{message.message_id}'}


def hold_message(workspaces: Any, scope: WorkspaceScope, message: HeldMessage, job_key: Mapping[str, str],
                 now: datetime) -> str:
    """Hold ``message`` for the workspace while its delete (the job row at ``job_key``) can still be cancelled (the
    module docstring): ``HELD``; ``ALREADY_HELD`` for a redelivery; ``NOT_CANCELLABLE`` when the job row reads
    anything else (none, begun deleting, completed or cancelled), with nothing written; ``TOO_LARGE`` for a body that
    does not fit a row, before anything is sent. Any other error is raised (the record fails and SQS retries it)."""
    body = gzip.compress(message.body.encode('utf-8'))
    if len(body) > MAX_HELD_BYTES:
        return TOO_LARGE
    check = {'ConditionCheck': {
        'TableName': workspaces.name, 'Key': dict(job_key),
        'ConditionExpression': '#status IN (:waiting, :failed) AND #phase = :fence',
        'ExpressionAttributeNames': {'#status': 'status', '#phase': 'phase'},
        'ExpressionAttributeValues': {':waiting': _CANCELLABLE[0], ':failed': _CANCELLABLE[1], ':fence': _FENCE}}}
    hold = {'Update': {
        'TableName': workspaces.name, 'Key': held_key(scope, message),
        'UpdateExpression': 'SET held_body = :body, held_sent = :sent, held_at = :at',
        'ConditionExpression': 'attribute_not_exists(pk)',
        'ExpressionAttributeValues': {':body': body, ':sent': message.sent, ':at': now.isoformat()}}}
    try:
        workspaces.meta.client.transact_write_items(TransactItems=[check, hold])
    except ClientError as error:
        if cancelled_by_condition(error, 0):
            return NOT_CANCELLABLE
        if cancelled_by_condition(error, 1):
            return ALREADY_HELD
        raise
    return HELD


@dataclass(frozen=True)
class HeldPage:
    """One page of held rows: their sort keys and bodies (None for a row whose body cannot be read), and the next
    page's start (None at the end)."""

    rows: list[tuple[str, str | None]]
    following: dict[str, Any] | None


def _body(row: Mapping[str, Any]) -> str | None:
    stored = row.get('held_body')
    raw = getattr(stored, 'value', stored)   # boto3's Binary, or bytes
    if not isinstance(raw, (bytes, bytearray)):
        return None
    try:
        return gzip.decompress(bytes(raw)).decode('utf-8')
    except (OSError, EOFError, UnicodeDecodeError):
        return None


def held_page(workspaces: Any, scope: WorkspaceScope, start: Mapping[str, Any] | None) -> HeldPage:
    """One page of the workspace's held rows, oldest first, from ``start`` (a previous page's cursor): a strongly
    consistent Query of its control partition through the workspace layer (``control_query``: the key condition is the
    layer's, a cursor of another partition refused)."""
    page = control_query(scope, workspaces, 'meta', sort_condition='begins_with(sk, :held)',
                         ExpressionAttributeValues={':held': HELD_PREFIX}, ConsistentRead=True, Limit=PAGE,
                         **({'ExclusiveStartKey': dict(start)} if start else {}))
    found = page.get('Items')
    rows = ([(str(row['sk']), _body(row)) for row in found if isinstance(row, Mapping)]
            if isinstance(found, list) else [])
    last = page.get('LastEvaluatedKey')
    return HeldPage(rows, dict(last) if isinstance(last, Mapping) and last else None)


@dataclass
class ReplayCounts:
    """What a replay did: sent (each then deleted) and unreadable (left, counted: never sent as something else)."""

    replayed: int = 0
    unreadable: int = 0


def replay_rows(workspaces: Any, scope: WorkspaceScope, page: HeldPage, send: Callable[[str], object],
                counts: ReplayCounts) -> None:
    """Send each readable row's body (``send``: one SendMessage to the processing queue), then delete its row (through
    the workspace layer: ``WorkspaceControlRows.delete_partition_row``, its partition built from the scope). A failed
    send raises with its row kept, so a later replay sends it again."""
    rows = WorkspaceControlRows(scope, workspaces)
    for sort_key, body in page.rows:
        if body is None:
            counts.unreadable += 1
            continue
        send(body)
        rows.delete_partition_row(sort_key)
        counts.replayed += 1
