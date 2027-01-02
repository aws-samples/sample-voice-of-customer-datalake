"""The hard cap under concurrency (8.00.00, G156; engineering/budget_holds.py, runtime/runs.py ``hard_capped``).

Before 8.00.00 the hard cap read the flow's month once per start, so two runs of one flow started at once each got
what was left and could together spend past its budget. Now each hard-capped start holds its cap on the flow's month
row with a write conditional on the holds it read; the run's settle gives the hold back; the supervisor gives back the
hold of a start that died before its run was written. On moto's voc-engineering (the runtime tests' ``aws``)."""
from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from unittest import mock

import pytest

from engineering import budget_holds
from engineering.budget_holds import (
    HOLD_GRACE_SECONDS,
    flow_month,
    hold_key,
    reap_dead_holds,
    release_hold,
    run_month,
    take_hold,
)
from engineering.runtime import handler
from engineering.runtime import runs as runs_module
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.runs import RunCaps, hard_capped
from engineering.runtime.test.conftest import RUN
from engineering.runtime.test.test_engineering_runs import NOV, OTHER, _spend
from engineering.runtime.test.test_engineering_runtime_handler import (
    OTHER_RUN,
    _flow_spent,
    _hard_cap,
    _runs,
    _start_budgeted,
)
from shared import aws as shared_aws

THIRD = '01JD3R4NZXQ7Y2W8K4M6P9T0EF'
MONTH = '2026-11'


def _held(aws: Any, flow: str = 'wf_fix') -> Decimal:
    return flow_month(aws[1], MONTH, flow).held


def _capped(aws: Any, run_id: str, cap: float | None = None) -> float | None:
    return hard_capped(RunCaps(max_tasks=5, max_cost_usd=cap), budget_usd=10.0, flow='wf_fix', run_id=run_id,
                       table=aws[1], now=NOV).max_cost_usd


class TestTwoStartsAtOnce:
    def test_two_starts_at_the_edge_never_pass_the_budget_together(self, aws: Any):
        """Both read $4 left before either holds: the first holds the $4, the second's hold is refused by its
        condition, it reads again, finds nothing left and is refused (before 8.00.00 both got $4: $14 of $10)."""
        _spend(aws, '6')
        before = flow_month(aws[1], MONTH, 'wf_fix')
        assert _capped(aws, RUN) == 4.0
        real = runs_module.flow_month
        reads = iter([before])   # (the second start's first read: the month as it was before the first's hold)
        with mock.patch.object(runs_module, 'flow_month', side_effect=lambda *a: next(reads, None) or real(*a)), \
                pytest.raises(RuntimeRefused, match=r'\$6.00 spent and \$4.00 held, of \$10.00'):
            _capped(aws, OTHER)
        assert _held(aws) == Decimal('4.0')
        assert aws[1].get_item(Key=hold_key(MONTH, 'wf_fix', OTHER)).get('Item') is None

    def test_the_second_start_gets_what_is_left_after_the_firsts_hold(self, aws: Any):
        _spend(aws, '6')
        before = flow_month(aws[1], MONTH, 'wf_fix')
        assert _capped(aws, RUN, cap=1.5) == 1.5
        real = runs_module.flow_month
        reads = iter([before])
        with mock.patch.object(runs_module, 'flow_month', side_effect=lambda *a: next(reads, None) or real(*a)):
            assert _capped(aws, OTHER) == 2.5
        assert _held(aws) == Decimal('4.0')

    def test_a_retry_of_the_same_start_answers_its_own_hold_and_holds_nothing_more(self, aws: Any):
        assert _capped(aws, RUN, cap=3.0) == 3.0
        assert _capped(aws, RUN, cap=3.0) == 3.0
        assert _held(aws) == Decimal('3.0')

    def test_a_start_whose_month_keeps_changing_is_refused_as_a_passing_fault(self, aws: Any):
        with mock.patch.object(runs_module, 'take_hold', side_effect=budget_holds.HoldRaced), \
                pytest.raises(runs_module.StartReadFailed, match='kept changing'):
            _capped(aws, RUN)


class TestTheRelease:
    def test_the_settle_gives_back_what_the_run_did_not_spend(self, aws: Any):
        _spend(aws, '2')
        assert _capped(aws, RUN) == 8.0
        _spend(aws, '3')   # (the run spends $3 of its $8)
        assert release_hold(aws[1], MONTH, 'wf_fix', RUN, now=datetime.fromtimestamp(NOV, UTC), by='test') is True
        state = flow_month(aws[1], MONTH, 'wf_fix')
        assert (state.spent, state.held) == (Decimal('5'), Decimal('0'))
        # (released once; the row is kept, released, never deleted)
        assert release_hold(aws[1], MONTH, 'wf_fix', RUN, now=datetime.fromtimestamp(NOV, UTC), by='test') is False
        row = aws[1].get_item(Key=hold_key(MONTH, 'wf_fix', RUN))['Item']
        assert (row['status'], row['released_by'], row['amount_usd']) == ('released', 'test', Decimal('8.0'))
        assert _capped(aws, OTHER) == 5.0

    def test_a_run_with_no_hold_releases_nothing(self, aws: Any):
        assert release_hold(aws[1], MONTH, 'wf_fix', RUN, now=datetime.fromtimestamp(NOV, UTC), by='test') is False
        assert _held(aws) == Decimal('0')


class TestTheReaper:
    def test_a_dead_starts_hold_is_given_back_past_its_grace_and_a_listed_runs_never(self, aws: Any):
        at = datetime.fromtimestamp(NOV, UTC)
        for run_id in (RUN, OTHER):
            take_hold(aws[1], MONTH, 'wf_fix', run_id, Decimal('2'), rev=flow_month(aws[1], MONTH, 'wf_fix').rev, now=at)
        assert reap_dead_holds(aws[1], {OTHER}, NOV + HOLD_GRACE_SECONDS - 1) == []   # (a start may still be at it)
        assert reap_dead_holds(aws[1], {OTHER}, NOV + HOLD_GRACE_SECONDS) == [RUN]
        assert _held(aws) == Decimal('2')   # (OTHER is listed: its settle gives its hold back)
        assert reap_dead_holds(aws[1], {OTHER}, NOV + HOLD_GRACE_SECONDS + 60) == []

    def test_last_months_dead_hold_is_given_back_in_the_new_month(self, aws: Any):
        last = int(datetime(2026, 11, 30, 23, 50, tzinfo=UTC).timestamp())
        take_hold(aws[1], MONTH, 'wf_fix', RUN, Decimal('2'), rev=0, now=datetime.fromtimestamp(last, UTC))
        december = int(datetime(2026, 12, 1, 0, 30, tzinfo=UTC).timestamp())
        assert reap_dead_holds(aws[1], set(), december) == [RUN]
        assert _held(aws) == Decimal('0')

    def test_a_runs_month_is_its_starts(self):
        assert run_month(NOV) == MONTH


@pytest.mark.usefixtures('wired')
class TestThroughTheRuntime:
    def test_a_hard_capped_run_holds_its_cap_until_it_ends(self) -> None:
        _flow_spent('7')
        _hard_cap(True)
        _start_budgeted()
        run = _runs().get(OTHER_RUN)
        assert run is not None
        month = run_month(run.started_at)
        assert flow_month(_runs().table, month, 'wf_cap').held == Decimal('3.0')
        # A second run of the flow meanwhile: nothing left once the first's hold is counted.
        with pytest.raises(RuntimeRefused, match='held'):
            handler.lambda_handler({'action': 'start_run', 'run_id': THIRD, 'max_tasks': 5, 'flow': 'wf_cap',
                                    'budget_usd': 10.0}, None)
        assert _runs().get(THIRD) is None
        handler.lambda_handler({'action': 'end_run', 'run_id': OTHER_RUN, 'status': 'done'}, None)
        assert flow_month(_runs().table, month, 'wf_cap').held == Decimal('0')

    def test_a_start_that_fails_after_its_hold_gives_it_back(self) -> None:
        _hard_cap(True)
        with mock.patch.object(handler.RunStore, 'start', side_effect=RuntimeError('the write failed')), \
                pytest.raises(RuntimeError):
            _start_budgeted()
        month = run_month(int(handler.clock()))
        assert flow_month(_runs().table, month, 'wf_cap').held == Decimal('0')
        row = _runs().table.get_item(Key=hold_key(month, 'wf_cap', OTHER_RUN))['Item']
        assert row['status'] == 'released'

    @staticmethod
    def _parent_ended(*, settled: bool) -> None:
        """OTHER_RUN ended failed; ``settled``: its hold given back too (its settle), else still held."""
        handler._runs().end(OTHER_RUN, 'failed', now=int(handler.clock()), actor='supervisor')
        parent = _runs().get(OTHER_RUN)
        assert parent is not None
        if settled:
            handler._give_back_hold(_runs(), 'wf_cap', OTHER_RUN, parent.started_at)

    @staticmethod
    def _restart(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
        """A person's Restart of OTHER_RUN, ended failed: its child THIRD (the seeding's hand-on dropped)."""
        monkeypatch.setattr(shared_aws, 'invoke_lambda_async', lambda *_: None)
        monkeypatch.setenv('ENGINEERING_RUNTIME_FUNCTION', 'voc-engineering-runtime')
        return handler.start_handler({'action': 'restart_run', 'run_id': OTHER_RUN, 'child_run_id': THIRD,
                                      'mode': 'restart', 'base': 'same', 'actor': 'admin-2'}, None)

    def test_a_restart_under_the_hard_cap_holds_what_is_left_of_the_month_for_its_child(
            self, monkeypatch: pytest.MonkeyPatch) -> None:
        """(8.00.00 review, engineering-13) A child is capped and held as a first start is, never the parent's cap
        as it was: two children of a spent flow would otherwise pass its budget together."""
        _flow_spent('7')
        _hard_cap(True)
        _start_budgeted()
        self._parent_ended(settled=True)
        _flow_spent('1')   # (the parent spent $1 of its $3: $2 left of the month)
        assert self._restart(monkeypatch)['run_id'] == THIRD
        child = _runs().get(THIRD)
        assert child is not None
        assert child.caps.max_cost_usd == 2.0
        month = run_month(child.started_at)
        assert flow_month(_runs().table, month, 'wf_cap').held == Decimal('2.0')
        assert _runs().table.get_item(Key=hold_key(month, 'wf_cap', THIRD))['Item']['status'] == 'held'

    def test_a_restart_of_a_spent_flow_under_the_hard_cap_is_refused_and_writes_no_child(
            self, monkeypatch: pytest.MonkeyPatch) -> None:
        _flow_spent('7')
        _hard_cap(True)
        _start_budgeted()
        self._parent_ended(settled=False)
        _flow_spent('3')   # (the parent's hold, $3, is still held: nothing is left)
        with pytest.raises(RuntimeRefused):
            self._restart(monkeypatch)
        assert _runs().get(THIRD) is None

    def test_a_child_that_is_not_written_gives_its_hold_back(self, monkeypatch: pytest.MonkeyPatch) -> None:
        _hard_cap(True)
        _start_budgeted()
        self._parent_ended(settled=True)
        with mock.patch.object(handler.RunStore, 'start', side_effect=RuntimeError('the write failed')), \
                pytest.raises(RuntimeError):
            self._restart(monkeypatch)
        month = run_month(int(handler.clock()))
        assert flow_month(_runs().table, month, 'wf_cap').held == Decimal('0')
        assert _runs().table.get_item(Key=hold_key(month, 'wf_cap', THIRD))['Item']['status'] == 'released'
