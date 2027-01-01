"""The ``voc-engineering`` table's shared pieces: a run's partition key, the reads of rows (a run's rows of a kind,
``WS#<ws>#RUN#<run>`` / ``<prefix>…``, any partition's, one row), a low-level item's values, the tail rule of a
reader of numbered rows, and what every store shares."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.dynamo_paging import count_query, query_all
from shared.ids import is_key_collision
from shared.timestamps import utc_now

#: How far below its cursor a reader of numbered rows re-reads (the conversation, an inbox): more than the messages of
#: a run in flight at once, since two writers may commit their numbers out of order.
TAIL_WINDOW = 20

#: (8.00.00, stream R3A) The sort-key prefixes of an engineering store's log rows, of the note rows beside them (what
#: a person typed, ``NOTE#<the log row's sort key>``, named by the log row's ``note_sk``) and of a run's actor rows: one
#: spelling for their writers (connectors/connections.py, run_history.py, skills/store.py) and for voc-retention's walks
#: of them (jobs/retention/engineering_actors.py, engineering_notes.py), which ship this module.
LOG_PREFIX = 'LOG#'
NOTE_PREFIX = 'NOTE#'
ACTOR_PREFIX = 'ACTOR#'

#: The attribute a launch holds an agent's ``AGENT#`` row by until its session is written (runtime/sessions.py
#: ``SessionStore.hold_launch``): a row with it and no ``seq`` is a launch under way or lost, not an agent yet, so
#: every reader of agents skips it (reports/facts.py too).
LAUNCH_HOLD = 'launching_until'


def window_start(after: int) -> int:
    """Where a read of numbered rows after ``after`` starts: ``TAIL_WINDOW`` below it, on every page, so a number taken
    before the reader passed it but committed after (a full page's end as much as the tail) is still read. The reader
    keeps each row once; a read takes at most its limit plus the window."""
    return max(0, after - TAIL_WINDOW)


def window_page[T](after: int, rows: Sequence[T], limit: int, seq: Callable[[T], int]) -> list[T]:
    """A page of rows read from ``window_start(after)`` in seq order: the window's again, then at most ``limit``
    above ``after``."""
    above = [row for row in rows if seq(row) > after][:limit]
    return [*(row for row in rows if seq(row) <= after), *above]


def next_after(after: int, seqs: list[int]) -> int:
    """Where the next read's ``after`` is: the highest seq read, or ``after`` when there is none above it. Moving the
    cursor that far never skips a number still committing, since the next read starts at ``window_start`` of it."""
    return max([after, *seqs])


def run_pk(ws: str, run_id: str) -> str:
    return f'WS#{ws}#RUN#{run_id}'


def get_row(client: Any, table: str, key: Mapping[str, Any]) -> dict[str, Any] | None:
    """One row by its key, read consistently (a low-level client's item), None when it is not there."""
    return client.get_item(TableName=table, Key=key, ConsistentRead=True).get('Item')


def string_attr(item: Mapping[str, Any], key: str) -> str:
    """A low-level item's string attribute, ``''`` when it is absent."""
    return str(item.get(key, {}).get('S', ''))


def text_value(value: Any) -> str:
    """A low-level attribute value's string (``item.get('x')``), ``''`` when it is absent or not one."""
    return str(value.get('S', '')) if isinstance(value, dict) else ''


def number_value(value: Any) -> int:
    """A low-level attribute value's whole number (``item.get('x')``), 0 when it is absent or not one."""
    return int(value.get('N', '0')) if isinstance(value, dict) else 0


def _query(table: str, pk: str, prefix: str) -> dict[str, Any]:
    return {'TableName': table, 'ConsistentRead': True, 'KeyConditionExpression': 'pk = :pk AND begins_with(sk, :p)',
            'ExpressionAttributeValues': {':pk': {'S': pk}, ':p': {'S': prefix}}}


def partition_rows(client: Any, table: str, pk: str, prefix: str, *, max_items: int | None = None) -> list[dict[str, Any]]:
    """Every row of the partition ``pk`` whose sort key starts with ``prefix``, in key order, read consistently
    (at most ``max_items`` of them when given: the read stops there)."""
    return query_all(client, _query(table, pk, prefix), max_items=max_items)


def run_rows(client: Any, table: str, ws: str, run_id: str, prefix: str) -> list[dict[str, Any]]:
    """Every row of the run whose sort key starts with ``prefix``, in key order (a low-level client's items)."""
    return partition_rows(client, table, run_pk(ws, run_id), prefix)


def run_rows_between(client: Any, table: str, ws: str, run_id: str, sk_from: str, sk_to: str,
                     limit: int) -> list[dict[str, Any]]:
    """Up to ``limit`` rows of the run whose sort key is between ``sk_from`` and ``sk_to`` (both included), in key
    order, read consistently and following DynamoDB's page cursor (a page cut at 1 MB never reads as the tail)."""
    return query_all(client, {
        'TableName': table, 'ConsistentRead': True, 'Limit': limit,
        'KeyConditionExpression': 'pk = :pk AND sk BETWEEN :from AND :to',
        'ExpressionAttributeValues': {':pk': {'S': run_pk(ws, run_id)}, ':from': {'S': sk_from},
                                      ':to': {'S': sk_to}}}, max_items=limit)


def count_run_rows(client: Any, table: str, ws: str, run_id: str, prefix: str) -> int:
    return count_query(client, _query(table, run_pk(ws, run_id), prefix))


def budget_view(meta: Mapping[str, Any]) -> dict[str, Any] | None:
    """A run's flow budget from its low-level META (runtime/runs.py: ``budget_usd`` at its start, the flag
    ``budget_alert`` / ``budget_alert_month`` as its flow's month passed levels): ``{monthly_usd, alert_percent,
    alert_month}``, the flag's two None until a level was said; None for a run with no budget."""
    try:   # (kept as a string: runs.py writes str(budget_usd))
        monthly = Decimal(string_attr(meta, 'budget_usd') or '0')
    except InvalidOperation:
        return None
    if not monthly.is_finite() or monthly <= 0:
        return None
    alert = int(amount_attr(meta, 'budget_alert'))
    return {'monthly_usd': float(monthly), 'alert_percent': alert or None,
            'alert_month': (string_attr(meta, 'budget_alert_month') or None) if alert else None}


def amount_attr(item: Mapping[str, Any], key: str) -> Decimal:
    """A number attribute of a low-level item: 0 when missing, malformed, negative or not finite."""
    try:
        value = Decimal(str(item.get(key, {}).get('N', '0')))
    except InvalidOperation:
        return Decimal(0)
    return value if value.is_finite() and value >= 0 else Decimal(0)


def create_only(item: Mapping[str, Any], table: str) -> dict[str, Any]:
    """A transaction's Put of ``item`` that fails when its key exists (versions, logs: written once)."""
    return {'Put': {'TableName': table, 'Item': item, 'ConditionExpression': 'attribute_not_exists(pk)'}}


def put_once(client: Any, table: str, item: Mapping[str, Any]) -> bool:
    """``item`` written once (``attribute_not_exists``); False when its key was written already, never over it."""
    try:
        client.put_item(TableName=table, Item=item, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as exc:
        if is_conditional_check_failure(exc):
            return False
        raise
    return True


def transact_or_refuse(client: Any, items: Sequence[Mapping[str, Any]], refused: Exception) -> None:
    """``items`` in one transaction; ``refused`` raised (from the error) when one of their conditions failed."""
    try:
        client.transact_write_items(TransactItems=items)
    except ClientError as exc:
        if not any(is_key_collision(exc, put_index=i) for i in range(len(items))):
            raise
        raise refused from exc


@dataclass(frozen=True)
class RoleStore(ABC):
    """What a store of one role's rows on a connection shares (skills/store.py ``SkillStore``,
    learning/late_reactions.py ``LateReactions``): the client, the table, the clock, and a row's key in the role's
    partition, which each store's ``partition`` names."""

    #: A low-level DynamoDB client on ``voc-engineering``.
    client: Any
    table: str
    now: Callable[[], datetime] = utc_now

    @abstractmethod
    def partition(self, ws: str, connection: str, role: str) -> str:
        """The partition key of ``role``'s rows on ``connection`` in ``ws``."""

    def _key(self, ws: str, connection: str, role: str, sk: str) -> dict[str, Any]:
        return {'pk': {'S': self.partition(ws, connection, role)}, 'sk': {'S': sk}}


class KindedError(Exception):
    """An error with a ``kind`` beside its message: why, which its caller answers the status of."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


class Refused(KindedError):
    """An operation refused; ``kind`` names why, and its caller answers the status that goes with it."""
