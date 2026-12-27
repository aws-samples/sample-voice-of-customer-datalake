"""The hard cap's holds on a flow's month (8.00.00, G156): runs of one flow started at once never pass its budget.

The administrators' hard cap (settings.py) caps a run's first start at what is left of its flow's month. Before
8.00.00 that was read once per start from the flow's month total (spend.py ``flow_month_usd``), so runs of one flow
started at the same time each saw the same amount left and could together spend past the budget. Now a hard-capped
start holds its cap on the flow's month row before the run is written:

* the flow's month total, ``FLOW#<flow>`` in ``WS#<ws>#SPEND#<yyyy-mm>``, carries ``held_usd`` (what the live runs
  started under the hard cap may still spend: their caps) beside ``usd`` (what was spent) and ``hold_rev`` (one more
  at each hold). What is left for a start is the budget less both. The hold ADDs its amount there with a condition on
  the ``hold_rev`` its start read, so of two starts that read the same month, the second's write is refused and it
  reads again: it sees the first's hold, and gets what is left after it (or is refused with nothing left);
* each hold has its row, ``HOLD#<flow>#<run>`` in the same partition (``status`` ``held`` or ``released``, the amount,
  the run, when and by whom), written in the same transaction, and kept: cost records are never deleted (D5);
* when the run is settled (it ended and none of its agents is live, so its spend is all in ``usd``), the hold is
  released: its whole amount leaves ``held_usd``, which gives back the part the run did not spend (``release_hold``);
* a start that fails after its hold gives it back; one that died before it could (a timeout between the hold and the
  run's write) leaves a hold of a run nobody lists, which the supervisor's tick gives back once it is past
  ``HOLD_GRACE_SECONDS`` (``reap_dead_holds``).

While a run is live its spend so far is in both ``usd`` and its hold, so a start beside it is capped lower than it
needs to be, never higher (the safe side); the run's settle ends that. A run may still pass its own cap by one tick's
spend, as before; the holds bound the flow's month by its runs' caps. The partition's writers are the runtime's
(spend.py: the board, the router and the reports are denied writes there).
"""
from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import ClientError

from engineering.spend import flow_total_key, keyable, ledger_pk, month_of
from shared.aws import (
    CONDITION_FAILED,
    TRANSACTION_CONFLICT,
    cancellation_codes,
    cancelled_by_condition,
    consistent_item,
)
from shared.dynamo_paging import iter_query

HOLD_PREFIX: Final = 'HOLD#'
HELD: Final = 'held'
RELEASED: Final = 'released'
#: How long a hold whose run nobody lists is left to its start before the supervisor gives it back: far past a start's
#: own time (a Lambda's 15 minutes at most), so a start under way never loses its hold.
HOLD_GRACE_SECONDS: Final = 1_200
#: The most pages of a month's holds one tick reads (100 holds a page at least: far past a month's live runs).
MAX_HOLD_PAGES: Final = 10
#: Who wrote a change, as the rows record it (D4).
START: Final = 'runtime/start'
SETTLE: Final = 'runtime/settle'
REAPER: Final = 'runtime/supervisor'


@dataclass(frozen=True)
class FlowMonth:
    """A flow's month as its total row holds it: spent, held by its live hard-capped runs, and the holds' version."""
    spent: Decimal
    held: Decimal = Decimal(0)
    rev: int = 0


@dataclass(frozen=True)
class Hold:
    """A live hold: its run, its flow and when it was taken (epoch seconds)."""
    run_id: str
    flow: str
    held_epoch: int


class HoldRaced(Exception):
    """Another start held on the flow's month since this one read it (or the row was being written): read again."""


def flow_month(table: Any, month: str, flow: str) -> FlowMonth:
    """``flow``'s month: one strongly consistent GetItem of its total row (nothing spent, nothing held without one)."""
    item = table.get_item(Key=flow_total_key(month, flow), ConsistentRead=True).get('Item') or {}
    return FlowMonth(spent=Decimal(str(item.get('usd', 0))), held=Decimal(str(item.get('held_usd', 0))),
                     rev=int(item.get('hold_rev', 0)))


def hold_key(month: str, flow: str, run_id: str) -> dict[str, str]:
    """A run's hold row in its flow's month (a flow that keys its own totals, a run id with no separator)."""
    if not keyable(flow) or not run_id or '#' in run_id:
        raise ValueError('a hold is a keyed flow\'s and a run\'s')
    return {'pk': ledger_pk(month), 'sk': f'{HOLD_PREFIX}{flow}#{run_id}'}


def _iso(at: datetime) -> str:
    return at.astimezone(UTC).isoformat()


def take_hold(table: Any, month: str, flow: str, run_id: str, amount: Decimal, *, rev: int, now: datetime) -> Decimal:
    """Hold ``amount`` for ``run_id`` on ``flow``'s ``month``, conditional on the holds' version ``rev`` read with it,
    and answer what is held: ``amount``, or the run's own live hold when it has one already (a retry of its start).
    ``HoldRaced`` when another hold landed since the read (read again); any other AWS error raises."""
    at = _iso(now)
    total: dict[str, Any] = {
        'TableName': table.name, 'Key': flow_total_key(month, flow),
        'UpdateExpression': 'ADD held_usd :amount SET hold_rev = :next, hold_at = :at, hold_by = :by',
        'ConditionExpression': 'hold_rev = :rev' if rev else 'attribute_not_exists(hold_rev)',
        'ExpressionAttributeValues': {':amount': amount, ':next': rev + 1, ':at': at, ':by': START,
                                      **({':rev': rev} if rev else {})}}
    hold = {
        'TableName': table.name, 'Key': hold_key(month, flow, run_id),
        'UpdateExpression': ('SET #status = :held, amount_usd = :amount, run_id = :run, flow = :flow, held_at = :at, '
                             'held_epoch = :epoch, held_by = :by REMOVE released_at, released_by'),
        # (a released hold of the same run is held again: a retry of a start whose hold its failure gave back)
        'ConditionExpression': 'attribute_not_exists(sk) OR #status = :released',
        'ExpressionAttributeNames': {'#status': 'status'},
        'ExpressionAttributeValues': {':held': HELD, ':released': RELEASED, ':amount': amount, ':run': run_id,
                                      ':flow': flow, ':at': at, ':epoch': int(now.timestamp()), ':by': START}}
    try:
        table.meta.client.transact_write_items(TransactItems=[{'Update': total}, {'Update': hold}])
    except ClientError as error:
        codes = cancellation_codes(error)
        if len(codes) > 1 and codes[1] == CONDITION_FAILED:
            found = consistent_item(table, hold_key(month, flow, run_id))
            if found is not None and found.get('status') == HELD:
                return Decimal(str(found.get('amount_usd', 0)))
            raise HoldRaced from error   # (released in between: read again)
        if codes and (codes[0] == CONDITION_FAILED or TRANSACTION_CONFLICT in codes):
            raise HoldRaced from error
        raise
    return amount


def release_hold(table: Any, month: str, flow: str, run_id: str, *, now: datetime, by: str) -> bool:
    """Give ``run_id``'s live hold back: its row released, its whole amount out of the flow's ``held_usd`` (the run's
    spend is in ``usd`` already), together. False when it has no live hold (none taken, or released already)."""
    key = hold_key(month, flow, run_id)
    found = consistent_item(table, key)
    if found is None or found.get('status') != HELD:
        return False
    amount = Decimal(str(found.get('amount_usd', 0)))
    released = {
        'TableName': table.name, 'Key': key,
        'UpdateExpression': 'SET #status = :released, released_at = :at, released_by = :by',
        'ConditionExpression': '#status = :held AND amount_usd = :amount',
        'ExpressionAttributeNames': {'#status': 'status'},
        'ExpressionAttributeValues': {':released': RELEASED, ':held': HELD, ':amount': amount, ':at': _iso(now),
                                      ':by': by}}
    given_back = {
        'TableName': table.name, 'Key': flow_total_key(month, flow),
        'UpdateExpression': 'ADD held_usd :given_back SET hold_at = :at, hold_by = :by',
        'ExpressionAttributeValues': {':given_back': -amount, ':at': _iso(now), ':by': by}}
    try:
        table.meta.client.transact_write_items(TransactItems=[{'Update': released}, {'Update': given_back}])
    except ClientError as error:
        if cancelled_by_condition(error, 0):
            return False   # (another release gave it back first)
        raise
    return True


def run_month(started_at: int) -> str:
    """The month a run's start held in: the month of its start (the start writes the run with the hold's time)."""
    return month_of(datetime.fromtimestamp(started_at, UTC))


def held_holds(table: Any, month: str) -> list[Hold]:
    """``month``'s live holds: one Query of the partition's ``HOLD#`` rows, kept to the held ones, bounded."""
    query = {'KeyConditionExpression': 'pk = :pk AND begins_with(sk, :hold)', 'FilterExpression': '#status = :held',
             'ExpressionAttributeNames': {'#status': 'status'}, 'ConsistentRead': True,
             'ExpressionAttributeValues': {':pk': ledger_pk(month), ':hold': HOLD_PREFIX, ':held': HELD}}
    return [Hold(run_id=str(item.get('run_id', '')), flow=str(item.get('flow', '')),
                 held_epoch=int(item.get('held_epoch', 0)))
            for item in iter_query(table, query, max_pages=MAX_HOLD_PAGES)]


def reap_dead_holds(table: Any, listed: Collection[str], now: int) -> list[str]:
    """Give back each live hold of this month and the month before whose run nobody lists (its start died after its
    hold, or its settle did not give it back) once it is past ``HOLD_GRACE_SECONDS``: the runs whose holds went back.
    A listed run's hold waits for its settle."""
    at = datetime.fromtimestamp(now, UTC)
    months = (month_of(at), month_of(at.replace(day=1) - timedelta(days=1)))
    reaped: list[str] = []
    for month in months:
        for hold in held_holds(table, month):
            if hold.run_id in listed or now - hold.held_epoch < HOLD_GRACE_SECONDS or not keyable(hold.flow):
                continue
            if release_hold(table, month, hold.flow, hold.run_id, now=at, by=REAPER):
                reaped.append(hold.run_id)
    return reaped
