"""voc-retention's layout backfills (8.00.00, G113; jobs/retention/layout_backfills.py), on moto: the counters'
``ws_counter`` and the plans' registry, run by the worker itself, in order, each marked only by a pass that started at
least ``SETTLE`` (12 hours) after its first; a born deployment needs no counters mark; every daily window starts them
while a mark is missing."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any, Final
from unittest.mock import MagicMock, patch

import boto3
import pytest

from jobs.retention import handler
from jobs.retention import layout_backfills as lb
from shared import agents_store
from shared import plans_store as ps
from shared.metric_keys import WORKSPACE_COUNTER_ATTRIBUTE
from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED
from shared.test.moto_tables import create_table_with_gsi1
from shared.test.plan_fixture_plans import fixture_plan, legacy_workspace_plan
from shared.ws_repo import WorkspaceScope, agent_registry_pk

AGENTS_TABLE: Final = 'test-agents-layout'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
T0: Final = datetime(2026, 12, 20, 2, 0, tzinfo=UTC)
COUNTER: Final = {'pk': f'WS#{WS}#METRIC#daily_total', 'sk': '2026-01-05', 'count': 3}


@pytest.fixture
def tables(aws) -> Iterator[dict[str, Any]]:
    """The conftest's voc-aggregates and a voc-agents with its listing index, the handler pointed at it."""
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    agents = create_table_with_gsi1(resource, AGENTS_TABLE, agents_store.AGENTS_INDEX)
    with patch.object(handler, 'AGENTS_TABLE', AGENTS_TABLE):
        yield {'aggregates': aws['aggregates'], 'agents': agents}


def _old_plan(tables: dict[str, Any]) -> str:
    """A plan approved in WS before 7.617.00: its rows (at ``PLAN#{id}``, before 8.00.00), and no registry row."""
    return legacy_workspace_plan(tables['agents'], WS, approver=ps.Approver(sub='sub-ada', username='ada'), now=T0,
                                 registry=False)


def _registry(tables: dict[str, Any]) -> list[str]:
    rows = tables['agents'].query(KeyConditionExpression='pk = :p',
                                  ExpressionAttributeValues={':p': agent_registry_pk(WorkspaceScope(WS))})['Items']
    return [str(row['sk']) for row in rows]


def _counter(tables: dict[str, Any]) -> dict[str, Any]:
    return tables['aggregates'].get_item(Key={'pk': COUNTER['pk'], 'sk': COUNTER['sk']})['Item']


def _run(tables: dict[str, Any], at: datetime, *, has_time: bool = True) -> tuple[dict[str, Any], MagicMock]:
    reinvoke = MagicMock()
    result = lb.run_alone(tables, {'mode': lb.MODE, lb.GENERATION: 0}, lambda: has_time, reinvoke, lambda: at)
    return result, reinvoke


class TestOrderAndMarks:
    def test_the_counters_step_runs_before_the_plans_step(self, tables):
        order: list[str] = []
        real = lb.step

        def spy(given: Any, name: str, now: datetime) -> bool:
            order.append(name)
            return real(given, name, now)

        with patch.object(lb, 'step', spy):
            _run(tables, T0)
        assert lb.STEPS == ('ws_counter', 'plans_registry', 'deployment_counters', 'deployment_plans')
        assert order[:4] == list(lb.STEPS)
        assert order.index('plans_registry') > max(i for i, name in enumerate(order) if name == 'ws_counter')

    def test_the_first_pass_fixes_the_old_rows_and_marks_nothing(self, tables):
        tables['aggregates'].put_item(Item=COUNTER)
        plan_id = _old_plan(tables)
        result, _reinvoke = _run(tables, T0)
        assert result == {'status': 'completed', 'pending': ['ws_counter', 'plans_registry', 'deployment_counters',
                                                             'deployment_plans']}
        assert _counter(tables)[WORKSPACE_COUNTER_ATTRIBUTE] == f'WS#{WS}#COUNTERS'
        assert _registry(tables) == [f'PLAN#{plan_id}']
        assert not ps.backfill_done(tables['agents'])
        assert not ps.counters_backfill_done(tables['agents'])

    def test_a_pass_that_started_12_hours_after_the_first_writes_both_marks(self, tables):
        _run(tables, T0)
        # An older writer adds a row after the first pass read past it: the marking pass lists it too.
        tables['aggregates'].put_item(Item=COUNTER)
        plan_id = _old_plan(tables)
        assert _run(tables, T0 + lb.SETTLE)[0] == {'status': 'completed', 'pending': []}
        assert ps.backfill_done(tables['agents'])
        assert ps.counters_backfill_done(tables['agents'])
        assert _counter(tables)[WORKSPACE_COUNTER_ATTRIBUTE] == f'WS#{WS}#COUNTERS'
        assert _registry(tables) == [f'PLAN#{plan_id}']
        for name in lb.STEPS:
            assert lb.progress(tables['aggregates'], name)[lb.STEP_NO] == 2

    def test_before_12_hours_a_window_does_not_start_them_and_a_run_writes_nothing(self, tables):
        _run(tables, T0)
        reinvoke = MagicMock()
        early = T0 + lb.SETTLE - timedelta(minutes=1)
        assert lb.start_if_pending(tables, reinvoke, early) is False
        reinvoke.assert_not_called()
        before = {name: lb.progress(tables['aggregates'], name) for name in lb.STEPS}
        assert _run(tables, early)[0]['pending'] == list(lb.STEPS)
        assert {name: lb.progress(tables['aggregates'], name) for name in lb.STEPS} == before

    def test_once_marked_a_run_reads_the_marks_alone(self, tables):
        _run(tables, T0)
        _run(tables, T0 + lb.SETTLE)
        assert lb.start_if_pending(tables, MagicMock(), T0 + 2 * lb.SETTLE) is False
        with patch.object(tables['aggregates'], 'scan', side_effect=AssertionError('no Scan')), \
                patch.object(tables['agents'], 'scan', side_effect=AssertionError('no Scan')):
            assert _run(tables, T0 + 2 * lb.SETTLE)[0] == {'status': 'completed', 'pending': []}

    def test_a_mark_the_script_wrote_stays_as_it_is(self, tables):
        script_mark = {**ps.BACKFILL_MARK, 'at': '2026-06-01T00:00:00+00:00'}
        tables['agents'].put_item(Item=script_mark)
        _run(tables, T0)
        _run(tables, T0 + lb.SETTLE)
        assert tables['agents'].get_item(Key=dict(ps.BACKFILL_MARK))['Item'] == script_mark
        assert lb.pending(tables['agents']) == []

    def test_out_of_time_it_hands_over_to_itself(self, tables):
        with patch.object(lb, 'SCAN_PAGE', 1):
            for day in range(3):
                tables['aggregates'].put_item(Item={**COUNTER, 'sk': f'2026-01-0{day + 1}'})
            result, reinvoke = _run(tables, T0, has_time=False)
        assert result == {'status': 'continued'}
        assert reinvoke.call_args.args[0] == {'mode': lb.MODE, lb.GENERATION: 1}


class TestTheDeploymentsPlans:
    """(8.00.00, review retention-04 residual) A deployment plan approved before the deployment's plans registry is
    listed there, so the deployment's erasure by email reaches it (plan_approvers.py)."""

    def _deployment_registry(self, tables: dict[str, Any]) -> list[str]:
        rows = tables['agents'].query(KeyConditionExpression='pk = :p',
                                      ExpressionAttributeValues={':p': ps.DEPLOYMENT_REGISTRY_PK})['Items']
        return [str(row['sk']) for row in rows]

    def test_an_older_deployment_plan_is_listed_and_a_workspace_plan_is_not(self, tables):
        listed = ps.create_plan(tables['agents'], fixture_plan(), approver=ps.Approver(sub='sub-bo', username='bo'),
                                conversation_id=None, now=T0)['plan_id']
        older = ps.create_plan(tables['agents'], fixture_plan(), approver=ps.Approver(sub='sub-bo', username='bo'),
                               conversation_id=None, now=T0)['plan_id']
        tables['agents'].delete_item(Key=ps.deployment_registry_key(older))
        _old_plan(tables)
        assert self._deployment_registry(tables) == [f'PLAN#{listed}']

        _run(tables, T0)

        assert sorted(self._deployment_registry(tables)) == sorted([f'PLAN#{listed}', f'PLAN#{older}'])
        assert lb.progress(tables['aggregates'], lb.STEP_DEPLOYMENT_PLANS)[lb.FIXED] == 1
        _run(tables, T0 + lb.SETTLE)
        assert tables['agents'].get_item(Key=dict(ps.DEPLOYMENT_PLANS_BACKFILL_MARK)).get('Item') is not None


class TestABornDeployment:
    def test_its_plans_mark_with_born_stands_for_the_counters_mark(self, tables):
        tables['agents'].put_item(Item={**ps.BACKFILL_MARK, 'by': 'deployment', ps.BORN_FIELD: True})
        assert ps.counters_backfill_done(tables['agents']) is True
        assert ps.deployment_counters_backfill_done(tables['agents']) is True
        # The steps still run once on a born deployment (they find nothing to fix), and then mark themselves.
        assert lb.pending(tables['agents']) == ['ws_counter', 'deployment_counters', 'deployment_plans']

    def test_a_plans_mark_without_born_does_not(self, tables):
        tables['agents'].put_item(Item={**ps.BACKFILL_MARK, 'by': 'operator'})
        assert ps.counters_backfill_done(tables['agents']) is False
        assert ps.deployment_counters_backfill_done(tables['agents']) is False


class TestTheDailyWindow:
    def test_a_window_with_nothing_to_retain_starts_them_while_a_mark_is_missing(self, tables, worker_context,
                                                                                    invoke_mock):
        tables['aggregates'].put_item(Item={**RETENTION_DEFAULTS_KEY, 'windows': [], 'state': STATE_STRIPPED,
                                            'written_at': '2026-11-28T00:00:00+00:00'})
        handler.handle_event({'mode': 'retention'}, worker_context)
        assert {'mode': lb.MODE, lb.GENERATION: 0} in [call.args[1] for call in invoke_mock.call_args_list]

    def test_their_own_invocation_runs_them(self, tables, worker_context, invoke_mock):
        tables['aggregates'].put_item(Item=COUNTER)
        result = handler.handle_event({'mode': lb.MODE, lb.GENERATION: 0}, worker_context)
        assert result['status'] == 'completed'
        assert _counter(tables)[WORKSPACE_COUNTER_ATTRIBUTE] == f'WS#{WS}#COUNTERS'
        invoke_mock.assert_not_called()

    def test_a_generation_that_is_not_one_is_refused(self, tables):
        with pytest.raises(ValueError, match='generation'):
            lb.run_alone(tables, {'mode': lb.MODE, lb.GENERATION: True}, lambda: True, MagicMock())
