"""A person's raise of a live run's caps (8.00.00, G204: runtime/run_caps_raise.py, voc-engineering-start's
``raise_caps``) and the hand start of a flow's cross-run Learn pass (runtime/learn_now.py, its ``learn_now``).

A raise only goes up, on a live run, never past what the run's flow has left this month while the administrators'
hard cap is on; it is recorded with who, when, before and after and why on a ``RUNLOG#`` row, and META's caps change in
the same transaction. A Learn start hands the schedule's own invocation on for the flow named.
"""
from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import pytest
from boto3.dynamodb.conditions import Key

from engineering.budget_holds import flow_month, hold_key, run_month
from engineering.runtime import run_caps_raise
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.learn_now import learn_now
from engineering.runtime.run_caps_raise import parse, raise_caps
from engineering.runtime.runs import RunCaps, RunStore, hard_capped, run_pk
from engineering.runtime.test.conftest import RUN
from engineering.spend import MICROVM, Usage, Where, ledger_updates
from engineering.test.run_history_rows import history_key, note_of

NOW = 1797066000   # 2026-12-12 09:00 UTC
FLOW = 'wf_0123456789ab'


def _runs(table: Any, *, cost: float | None = 10.0, tokens: int | None = 1_000, budget: float | None = None) -> RunStore:
    runs = RunStore(table)
    runs.start(RUN, caps=RunCaps(max_tasks=5, max_tokens=tokens, max_cost_usd=cost), now=NOW, flow=FLOW,
               budget_usd=budget)
    return runs


def _ask(**fields: Any) -> Any:
    return parse({'run_id': RUN, 'actor': 'admin-sub', 'reason': 'More room for the fix.', **fields})


def _logs(table: Any) -> list[dict[str, Any]]:
    items = table.query(KeyConditionExpression=Key('pk').eq(history_key(RUN)) & Key('sk').begins_with('RUNLOG#'))['Items']
    return [item for item in items if item.get('kind') == 'caps_raised']


def test_a_raise_moves_the_run_s_caps_up_and_records_who_when_and_why(aws: tuple[Any, Any]) -> None:
    table = aws[1]
    runs = _runs(table)
    answer = raise_caps(runs, _ask(max_cost_usd=25.0, max_tokens=5_000), hard_cap_on=lambda: False, now=NOW + 60)
    assert answer == {'run_id': RUN, 'status': 'raised', 'caps': {'max_cost_usd': 25.0, 'max_tokens': 5_000},
                      'was': {'max_cost_usd': 10.0, 'max_tokens': 1_000}}
    run = runs.get(RUN)
    assert run is not None
    assert run.caps == RunCaps(max_tasks=5, max_tokens=5_000, max_cost_usd=25.0)
    (log,) = _logs(table)
    # (8.00.00, stream A5) the reason on a note row of its own, which an erasure can redact; the log row names it
    assert (log['actor'], 'note' in log, note_of(table, RUN, log), log['was_max_cost_usd'], log['max_cost_usd']) == (
        'admin-sub', False, 'More room for the fix.', '10.0', '25.0')


@pytest.mark.parametrize('fields', [{'max_cost_usd': 10.0}, {'max_cost_usd': 5.0}, {'max_tokens': 999}],
                         ids=['the same cost cap', 'a lower cost cap', 'a lower token cap'])
def test_a_cap_is_never_talked_down_and_nothing_is_written(aws: tuple[Any, Any], fields: dict[str, Any]) -> None:
    table = aws[1]
    runs = _runs(table)
    with pytest.raises(RuntimeRefused):
        raise_caps(runs, _ask(**fields), hard_cap_on=lambda: False, now=NOW + 60)
    assert _logs(table) == []
    run = runs.get(RUN)
    assert run is not None
    assert run.caps.max_cost_usd == 10.0


def test_a_run_with_no_cap_of_a_kind_keeps_none(aws: tuple[Any, Any]) -> None:
    runs = _runs(aws[1], tokens=None)
    with pytest.raises(RuntimeRefused, match='no token cap'):
        raise_caps(runs, _ask(max_tokens=5_000), hard_cap_on=lambda: False, now=NOW + 60)


def test_an_ended_run_keeps_the_caps_it_ran_with(aws: tuple[Any, Any]) -> None:
    runs = _runs(aws[1])
    runs.end(RUN, 'stopped', now=NOW + 30, actor='admin-sub')
    with pytest.raises(RuntimeRefused, match='ended'):
        raise_caps(runs, _ask(max_cost_usd=25.0), hard_cap_on=lambda: False, now=NOW + 60)


def test_with_the_hard_cap_on_a_raise_never_passes_what_the_flow_has_left_this_month(aws: tuple[Any, Any]) -> None:
    table = aws[1]
    # (a run whose cost cap is $2, so $6 is a raise: at the default $10 it would be refused as a lowering first)
    runs = _runs(table, cost=2.0, budget=40.0)
    # (the flow spent $35 of its $40 this month, this run included: $5 is left beyond what the run spent)
    table.meta.client.transact_write_items(TransactItems=ledger_updates(
        table.name, datetime.fromtimestamp(NOW, UTC), Where('01JD3R4NZXQ7Y2W8K4M6P9T0ZZ', 'fixer-1', FLOW),
        {MICROVM: Usage(usd=Decimal('35'))}))
    with pytest.raises(RuntimeRefused, match='hard cap is on'):
        raise_caps(runs, _ask(max_cost_usd=6.0), hard_cap_on=lambda: True, now=NOW + 60)
    assert raise_caps(runs, _ask(max_cost_usd=6.0), hard_cap_on=lambda: False, now=NOW + 60)['status'] == 'raised'


OTHER = '01JD3R4NZXQ7Y2W8K4M6P9T0ZZ'


def _start_held(runs: RunStore, run_id: str, cap: float) -> None:
    """``run_id`` started under the hard cap on a $100 flow, capped at ``cap`` and holding it."""
    caps = hard_capped(RunCaps(max_tasks=5, max_cost_usd=cap), budget_usd=100.0, flow=FLOW, run_id=run_id,
                       table=runs.table, now=NOW)
    runs.start(run_id, caps=caps, now=NOW, flow=FLOW, budget_usd=100.0)


def _held_runs(table: Any) -> RunStore:
    """(8.00.00 review, engineering-14) A $100 flow whose two runs started under the hard cap hold $50 each; RUN spent
    its $50 and waits at its budget."""
    runs = RunStore(table)
    for run_id in (RUN, OTHER):
        _start_held(runs, run_id, 50.0)
    table.meta.client.transact_write_items(TransactItems=ledger_updates(
        table.name, datetime.fromtimestamp(NOW, UTC), Where(RUN, 'fixer-1', FLOW), {MICROVM: Usage(usd=Decimal('50'))}))
    # (its agent's priced total, what runs.spend reads, beside the flow's month the ledger write moved)
    table.put_item(Item={'pk': run_pk(RUN), 'sk': 'AGENT#fixer-1', 'cost_usd': Decimal('50')})
    return runs


def test_a_raise_under_the_hard_cap_counts_the_other_runs_holds(aws: tuple[Any, Any]) -> None:
    table = aws[1]
    runs = _held_runs(table)
    # (before the fix the ceiling read $50 spent + $50 left = $100, as if OTHER's $50 hold were not there)
    with pytest.raises(RuntimeRefused, match=r'may reach \$50\.00'):
        raise_caps(runs, _ask(max_cost_usd=100.0), hard_cap_on=lambda: True, now=NOW + 60)
    assert _logs(table) == []
    assert flow_month(table, run_month(NOW), FLOW).held == Decimal('100')


def test_a_raise_under_the_hard_cap_raises_the_runs_hold_with_its_cap(aws: tuple[Any, Any]) -> None:
    table = aws[1]
    runs = RunStore(table)
    _start_held(runs, RUN, 20.0)
    assert raise_caps(runs, _ask(max_cost_usd=60.0), hard_cap_on=lambda: True, now=NOW + 60)['status'] == 'raised'
    month = run_month(NOW)
    assert flow_month(table, month, FLOW).held == Decimal('60')
    row = table.get_item(Key=hold_key(month, FLOW, RUN))['Item']
    assert (row['status'], row['amount_usd'], row['raised_by']) == ('held', Decimal('60'), 'admin-sub')
    # A start beside it now sees $40 left, not $80.
    other = hard_capped(RunCaps(max_tasks=5), budget_usd=100.0, flow=FLOW, run_id=OTHER, table=table, now=NOW + 120)
    assert other.max_cost_usd == 40.0


def test_a_raise_of_a_run_that_held_nothing_holds_its_new_cap(aws: tuple[Any, Any]) -> None:
    table = aws[1]
    runs = _runs(table, cost=2.0, budget=40.0)   # (started before the hard cap was on: no hold)
    raise_caps(runs, _ask(max_cost_usd=6.0), hard_cap_on=lambda: True, now=NOW + 60)
    month = run_month(NOW)
    assert flow_month(table, month, FLOW).held == Decimal('6')
    assert table.get_item(Key=hold_key(month, FLOW, RUN))['Item']['status'] == 'held'


def test_a_raise_that_races_another_hold_is_refused_and_writes_nothing(
        aws: tuple[Any, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    table = aws[1]
    runs = RunStore(table)
    _start_held(runs, RUN, 20.0)
    read = run_caps_raise._month_hold

    def then_another_start(*args: Any) -> Any:
        found = read(*args)
        hard_capped(RunCaps(max_tasks=5, max_cost_usd=10.0), budget_usd=100.0, flow=FLOW, run_id=OTHER, table=table,
                    now=NOW)
        return found
    monkeypatch.setattr(run_caps_raise, '_month_hold', then_another_start)
    with pytest.raises(RuntimeRefused, match='changed meanwhile'):
        raise_caps(runs, _ask(max_cost_usd=60.0), hard_cap_on=lambda: True, now=NOW + 60)
    assert _logs(table) == []
    assert flow_month(table, run_month(NOW), FLOW).held == Decimal('30')


@pytest.mark.parametrize('event', [{'run_id': RUN, 'actor': 'admin-sub', 'reason': 'Why', 'max_cost_usd': -1},
                                   {'run_id': RUN, 'actor': 'admin-sub', 'reason': 'Why'},
                                   {'run_id': RUN, 'actor': 'admin-sub', 'reason': ' ', 'max_cost_usd': 5},
                                   {'run_id': RUN, 'reason': 'Why', 'max_cost_usd': 5},
                                   {'run_id': RUN, 'actor': 'admin-sub', 'reason': 'Why', 'max_tokens': 1.5}],
                         ids=['a negative cap', 'no cap', 'no reason', 'no person', 'tokens that are no number'])
def test_an_event_off_its_shape_is_refused_before_anything_is_read(event: dict[str, Any]) -> None:
    with pytest.raises(RuntimeRefused):
        parse(event)


def test_a_learn_start_hands_the_schedule_s_own_invocation_on() -> None:
    sent: list[dict[str, Any]] = []
    answer = learn_now({'flow': FLOW, 'actor': 'admin-sub'}, hand_on=sent.append,
                       now=datetime(2026, 12, 26, 9, tzinfo=UTC))
    assert (answer, sent) == ({'flow': FLOW, 'week': '2026-W52', 'status': 'asked'},
                              [{'action': 'learn_cross_run', 'flow': FLOW}])


@pytest.mark.parametrize('event', [{'flow': FLOW}, {'flow': 'no-flow', 'actor': 'a'}, {'flow': 7, 'actor': 'a'}],
                         ids=['no person', 'the no-flow name', 'a flow that is no text'])
def test_a_learn_start_off_its_shape_hands_nothing_on(event: dict[str, Any]) -> None:
    sent: list[dict[str, Any]] = []
    with pytest.raises(RuntimeRefused):
        learn_now(event, hand_on=sent.append, now=datetime(2026, 12, 26, tzinfo=UTC))
    assert sent == []
