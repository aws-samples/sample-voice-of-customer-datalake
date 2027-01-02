"""A person's raise of a live run's caps (8.00.00, G204): voc-engineering-start's ``raise_caps``, the Agents API's
``POST /agents/engineering/<run_id>/caps``.

A run past its token or cost cap holds every agent and waits at the ``budget`` decision point; a person's Resume is
refused while it is past (supervisor.py ``_may_resume``). Here a person raises the cap, so the Resume goes on:

- only up: a cap given is above the run's (the same or lower is refused: a cap is never talked down here), and a run
  with no cap of that kind keeps none;
- never past the deployment's: the Agents API holds each to the deployment's own caps (``-c engineeringRunCapUsd``,
  ``-c engineeringRunTokenCap``, shared/engineering_agent_runs.py ``run_caps``) before it asks;
- with the administrators' hard cap on (engineering/settings.py) and the run's flow budgeted, never past what is left
  of the flow's month for it (runs.py ``hard_capped``'s rule, read again now, on the month its start held in): what
  the run spent already, plus the budget less what the flow spent and what its live runs hold, the run's own hold
  aside (engineering/budget_holds.py; 8.00.00 review: the holds were not counted before, so a raised run beside other
  held runs could take the flow past its budget). The run's hold is raised to the new cap in the same transaction
  (its ``HOLD#<flow>#<run>`` row, and the flow's ``held_usd`` by the difference, conditional on the holds' version
  read: a start or raise racing it refuses this one, nothing written), and a run that held nothing gets a hold of
  its new cap, so every later start sees it;
- on a live run only (not ended); recorded with who, when and the caps before and after on a create-only
  ``RUNLOG#…#caps_raised#…`` row, the person's reason on a note row of its own (8.00.00, stream A5:
  engineering/run_history.py, which an erasure by email can redact), then META's caps changed in one transaction,
  conditional on the caps it read (a raise racing another is refused, nothing written).

Answers ``{run_id, status: "raised", caps, was}``. The start function's role writes the run's rows and the holds
already (engineering-start.ts ``StartRunRows``, ``StartBudgetHold``): no grant is added. Nothing resumes the run here: the person resumes it.
"""
from __future__ import annotations

import math
import secrets
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import ClientError

from engineering.budget_holds import RELEASED, flow_month, hold_key, run_month
from engineering.connectors.identity import current_ws
from engineering.run_history import plain_rows
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.runs import Run, RunStore, meta_key, run_pk, utc
from engineering.spend import flow_total_key, keyable
from shared.aws import consistent_item
from shared.engineering_people import ENDED
from shared.held_messages import HELD

__all__ = ['ACTION', 'parse', 'raise_caps']

ACTION: Final = 'raise_caps'
MAX_REASON: Final = 500
MAX_ACTOR: Final = 200


@dataclass(frozen=True)
class Raise:
    run_id: str
    actor: str
    reason: str
    max_cost_usd: float | None = None
    max_tokens: int | None = None


def _cost(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value) or value <= 0:
        raise RuntimeRefused('max_cost_usd is a positive amount')
    return float(value)


def _tokens(value: object) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise RuntimeRefused('max_tokens is a positive whole number')
    return value


def parse(event: Mapping[str, Any]) -> Raise:
    """The start function's event, checked before anything is read."""
    actor, reason = str(event.get('actor') or '')[:MAX_ACTOR], event.get('reason')
    if not actor:
        raise RuntimeRefused('a raise names the person who asked')
    if not isinstance(reason, str) or not reason.strip() or len(reason) > MAX_REASON:
        raise RuntimeRefused(f'a raise says why: reason is text of 1-{MAX_REASON} characters')
    found = Raise(str(event.get('run_id', '')), actor, reason.strip(), _cost(event.get('max_cost_usd')),
                  _tokens(event.get('max_tokens')))
    if found.max_cost_usd is None and found.max_tokens is None:
        raise RuntimeRefused('a raise names max_cost_usd, max_tokens or both')
    return found


def _above(new: float | None, old: float | None, what: str) -> None:
    if new is None:
        return
    if old is None:
        raise RuntimeRefused(f'the run has no {what} cap: there is none to raise')
    if new <= old:
        raise RuntimeRefused(f'the run\'s {what} cap is {old:g} already: a raise is above it')


@dataclass(frozen=True)
class MonthHold:
    """The run's place on its flow's month under the hard cap, as read for a raise: the month its start held in, the
    holds' version, the run's own live hold (0 without one) and what its cost cap may reach."""

    month: str
    rev: int
    own: Decimal
    ceiling: Decimal


def _month_hold(runs: RunStore, run: Run, spent: float) -> MonthHold | None:
    """What the run's cost cap may reach under the hard cap: its own spend plus the flow's budget less what the flow
    spent and what its live runs hold, its own hold aside (a live run's spend is in both). None for a run with no
    budget or no flow its totals key by."""
    if run.budget_usd is None or not keyable(run.flow):
        return None
    month = run_month(run.started_at)
    state = flow_month(runs.table, month, run.flow)
    found = consistent_item(runs.table, hold_key(month, run.flow, run.run_id))
    own = Decimal(str(found.get('amount_usd', 0))) if found is not None and found.get('status') == HELD else Decimal(0)
    left = Decimal(str(run.budget_usd)) - state.spent - state.held + own
    return MonthHold(month, state.rev, own, Decimal(str(spent)) + max(left, Decimal(0)))


def _hold_items(table: Any, run: Run, held: MonthHold, cap: Decimal, *, actor: str, at: str,
                epoch: int) -> list[dict[str, Any]]:
    """The raise's writes of the hold: the flow's ``held_usd`` up by the difference (on the holds' version read) and
    the run's hold row at the new cap (on the amount read; created when the run held nothing)."""
    revision = {':rev': held.rev} if held.rev else {}
    total = {'TableName': table.name, 'Key': flow_total_key(held.month, run.flow),
             'UpdateExpression': 'ADD held_usd :delta SET hold_rev = :next, hold_at = :at, hold_by = :by',
             'ConditionExpression': 'hold_rev = :rev' if held.rev else 'attribute_not_exists(hold_rev)',
             'ExpressionAttributeValues': {':delta': cap - held.own, ':next': held.rev + 1, ':at': at, ':by': actor,
                                           **revision}}
    key = hold_key(held.month, run.flow, run.run_id)
    if held.own:
        hold = {'TableName': table.name, 'Key': key,
                'UpdateExpression': 'SET amount_usd = :amount, raised_at = :at, raised_by = :by',
                'ConditionExpression': '#status = :held AND amount_usd = :own',
                'ExpressionAttributeNames': {'#status': 'status'},
                'ExpressionAttributeValues': {':amount': cap, ':at': at, ':by': actor, ':held': HELD,
                                              ':own': held.own}}
    else:
        hold = {'TableName': table.name, 'Key': key,
                'UpdateExpression': ('SET #status = :held, amount_usd = :amount, run_id = :run, flow = :flow, '
                                     'held_at = :at, held_epoch = :epoch, held_by = :by REMOVE released_at, released_by'),
                'ConditionExpression': 'attribute_not_exists(sk) OR #status = :released',
                'ExpressionAttributeNames': {'#status': 'status'},
                'ExpressionAttributeValues': {':held': HELD, ':released': RELEASED, ':amount': cap,
                                              ':run': run.run_id, ':flow': run.flow, ':at': at, ':epoch': epoch,
                                              ':by': actor}}
    return [{'Update': total}, {'Update': hold}]


def raise_caps(runs: RunStore, request: Raise, *, hard_cap_on: Callable[[], bool], now: int) -> dict[str, Any]:
    """The raise (the module's doc)."""
    run = runs.get(request.run_id)
    if run is None:
        raise RuntimeRefused('no such run')
    if run.status in ENDED:
        raise RuntimeRefused('the run has ended: its caps are what it ran with')
    was = run.caps
    _above(request.max_cost_usd, was.max_cost_usd, 'cost')
    _above(None if request.max_tokens is None else float(request.max_tokens),
           None if was.max_tokens is None else float(was.max_tokens), 'token')
    held = None
    if request.max_cost_usd is not None and hard_cap_on():
        held = _month_hold(runs, run, runs.spend(request.run_id)[1])
        if held is not None and Decimal(str(request.max_cost_usd)) > held.ceiling:
            raise RuntimeRefused(f'the hard cap is on: the run may reach ${held.ceiling:,.2f}, what it spent plus what '
                                 'its flow has left this month after its other runs\' holds; raise the flow\'s budget '
                                 'first')
    cost = was.max_cost_usd if request.max_cost_usd is None else request.max_cost_usd
    tokens = was.max_tokens if request.max_tokens is None else request.max_tokens
    at = utc(now).isoformat().replace('+00:00', 'Z')
    log = {'pk': run_pk(request.run_id), 'sk': f'RUNLOG#{at}#caps_raised#{secrets.token_hex(4)}', 'kind': 'caps_raised',
           'actor': request.actor, 'at': at, 'note': request.reason,
           'was_max_cost_usd': None if was.max_cost_usd is None else str(was.max_cost_usd),
           'was_max_tokens': was.max_tokens, 'max_cost_usd': None if cost is None else str(cost), 'max_tokens': tokens}
    changes = {name: (new, old) for name, new, old in (
        ('max_cost_usd', None if cost is None else str(cost), None if was.max_cost_usd is None else str(was.max_cost_usd)),
        ('max_tokens', tokens, was.max_tokens)) if new != old}
    holds = [] if held is None or cost is None else _hold_items(
        runs.table, run, held, Decimal(str(cost)), actor=request.actor, at=at, epoch=now)
    _write(runs.table, request.run_id, plain_rows({k: v for k, v in log.items() if v is not None}, 'note',
                                                  current_ws(), request.run_id), changes, holds)
    return {'run_id': request.run_id, 'status': 'raised', 'caps': {'max_cost_usd': cost, 'max_tokens': tokens},
            'was': {'max_cost_usd': was.max_cost_usd, 'max_tokens': was.max_tokens}}


def _write(table: Any, run_id: str, log: Sequence[Mapping[str, Any]], changes: Mapping[str, tuple[Any, Any]],
           holds: Sequence[Mapping[str, Any]] = ()) -> None:
    """The log row and its reason's note row (``log``: engineering/run_history.py, each create-only), META's changed
    caps, each conditional on the value read, on a run not ended, and the hold's writes (``_hold_items``), in one
    transaction; a transaction cancelled by a condition is the person's refusal, nothing written."""
    ended = sorted(ENDED)
    values: dict[str, Any] = {f':e{i}': status for i, status in enumerate(ended)}
    sets, conditions = [], ['attribute_exists(pk)', f'NOT (#status IN ({", ".join(values)}))']
    for name, (new, old) in changes.items():
        sets.append(f'{name} = :{name}')
        conditions.append(f'{name} = :was_{name}')
        values |= {f':{name}': new, f':was_{name}': old}
    try:
        # (the resource's client serialises plain values itself, boto3's DynamoDB transformation, as runs.py's own
        # transactions on it: a value in the low-level form would be written as a map)
        table.meta.client.transact_write_items(TransactItems=[
            {'Put': {'TableName': table.name, 'Item': dict(log[0]), 'ConditionExpression': 'attribute_not_exists(sk)'}},
            {'Update': {'TableName': table.name, 'Key': meta_key(run_id),
                        'UpdateExpression': 'SET ' + ', '.join(sets), 'ConditionExpression': ' AND '.join(conditions),
                        'ExpressionAttributeNames': {'#status': 'status'}, 'ExpressionAttributeValues': values}},
            *holds,
            # (the note last: the transaction's other items keep their places)
            *({'Put': {'TableName': table.name, 'Item': dict(note), 'ConditionExpression': 'attribute_not_exists(sk)'}}
              for note in log[1:])])
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') == 'TransactionCanceledException':
            raise RuntimeRefused('the run\'s caps or state changed meanwhile: read it again') from error
        raise
