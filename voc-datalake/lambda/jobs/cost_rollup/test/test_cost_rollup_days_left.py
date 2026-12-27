"""(8.00.00) Two edges of voc-cost-rollup's counting (docs/multi-workspace.md, "Cost per workspace"):

- a workspace that is no longer active (a delete's 21-minute fence, a cancelled delete) whose own row of the day is
  still there is counted in that row, never again in ``DEPLOYMENT#COST``'s ``deleted_workspaces``;
- the deployment's days the migration's freeze left are recorded (``DEPLOYMENT#COST`` / ``DAYS_LEFT``) and rolled
  up by the first run that is not frozen, at most ``MAX_DAYS_BACK`` back; an older one is dropped and counted.

On moto, in the world of test_cost_rollup.py.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from jobs.cost_rollup import days_left, handler
from jobs.cost_rollup.handler import MAX_DAYS_BACK, RollupIncomplete, handle_event
from jobs.cost_rollup.test.test_cost_rollup import (
    ACME,
    BEFORE,
    BIRCH,
    GROUPS,
    NOW,
    YESTERDAY,
    Logs,
    World,
    by_day,
    usage,
)
from jobs.cost_rollup.test.test_cost_rollup import world as world  # the shared moto world (a fixture)

TODAY = NOW.date()
#: A day the freeze left, past the scheduled run's two.
EARLIER = (TODAY - timedelta(days=5)).isoformat()


def _record(world: World) -> list[str] | None:
    item = world.aggregates.get_item(Key=dict(days_left.DAYS_LEFT_KEY)).get('Item')
    return None if item is None else list(item['days'])


def _calls(world: World, pk: str) -> dict[str, int]:
    return {row['sk']: row['totals']['calls'] for row in world.rows(pk)}


def _every_day(rows: list[Any]) -> Logs:
    """Each day queried answers the same ``rows``."""
    return Logs(GROUPS, lambda _query: ('Complete', rows))


class TestAWorkspaceNoLongerActive:
    def test_with_its_own_row_of_the_day_it_is_not_counted_again(self, world):
        """The delete's fence: the day was rolled up while BIRCH was active (its row), and again once it is deleting."""
        logs = Logs(GROUPS, by_day({YESTERDAY: [usage(ACME, calls=1), usage(BIRCH, calls=4)]}))
        handle_event({'days': [YESTERDAY]}, world.rollup(logs, is_active=lambda _scope: True))
        assert _calls(world, f'WS#{BIRCH}#COST') == {YESTERDAY: 4}

        outcome = handle_event({'days': [YESTERDAY]}, world.rollup(logs))   # BIRCH no longer active

        assert outcome['written'][YESTERDAY]['deleted_workspaces'] == 0
        assert _calls(world, f'WS#{BIRCH}#COST') == {YESTERDAY: 4}
        assert world.rows('DEPLOYMENT#COST') == []   # no deployment call that day, and BIRCH's counted in its row

    def test_without_one_it_counts_to_deleted_workspaces_as_before(self, world):
        logs = Logs(GROUPS, by_day({YESTERDAY: [usage(BIRCH, calls=4)]}))
        outcome = handle_event({'days': [YESTERDAY]}, world.rollup(logs))
        assert outcome['written'][YESTERDAY]['deleted_workspaces'] == 1
        [deployment] = world.rows('DEPLOYMENT#COST')
        assert deployment['deleted_workspaces']['totals']['calls'] == 4

    def test_its_row_is_read_through_the_workspace_layer_by_its_own_key(self, world):
        logs = Logs(GROUPS, by_day({YESTERDAY: [usage(BIRCH, calls=4)]}))
        with patch.object(handler, 'ws_table', wraps=handler.ws_table) as layer:
            handle_event({'days': [YESTERDAY]}, world.rollup(logs))
        assert [call.args[0].ws for call in layer.call_args_list] == [BIRCH]


class TestTheDaysTheFreezeLeft:
    def test_a_frozen_run_records_every_day_it_left(self, world):
        handle_event({'mode': 'scheduled'}, world.rollup(_every_day([usage('DEPLOYMENT', calls=2)]),
                                                         frozen=lambda: True))
        assert world.rows('DEPLOYMENT#COST') == []
        assert _record(world) == [BEFORE, YESTERDAY]

    def test_a_second_frozen_run_adds_to_the_record(self, world):
        days_left.write_days_left(world.aggregates, [date.fromisoformat(EARLIER)], 'then')
        handle_event({'mode': 'scheduled'}, world.rollup(_every_day([]), frozen=lambda: True))
        assert _record(world) == [EARLIER, BEFORE, YESTERDAY]

    def test_the_first_run_after_the_freeze_rolls_them_up_and_empties_the_record(self, world):
        days_left.write_days_left(world.aggregates, [date.fromisoformat(EARLIER)], 'then')
        outcome = handle_event({'mode': 'scheduled'}, world.rollup(_every_day([usage('DEPLOYMENT', calls=2)])))
        assert outcome['days_owed'] == [EARLIER]
        assert sorted(_calls(world, 'DEPLOYMENT#COST')) == [EARLIER, BEFORE, YESTERDAY]
        assert (_record(world), outcome['days_left']) == ([], [])

    def test_an_owed_day_that_fails_stays_recorded(self, world):
        days_left.write_days_left(world.aggregates, [date.fromisoformat(EARLIER)], 'then')

        def answer(query: dict[str, Any]) -> tuple[str, list]:
            failing = handler._epoch(date.fromisoformat(EARLIER)) == query['startTime']
            return ('Failed', []) if failing else ('Complete', [usage('DEPLOYMENT')])

        with pytest.raises(RollupIncomplete, match=EARLIER):
            handle_event({'mode': 'scheduled'}, world.rollup(Logs(GROUPS, answer)))
        assert _record(world) == [EARLIER]
        assert sorted(_calls(world, 'DEPLOYMENT#COST')) == [BEFORE, YESTERDAY]

    def test_a_day_past_the_logs_retention_is_dropped_and_counted(self, world):
        gone = (TODAY - timedelta(days=MAX_DAYS_BACK + 1)).isoformat()
        days_left.write_days_left(world.aggregates, [date.fromisoformat(gone)], 'then')
        with patch.object(days_left.metrics, 'add_metric') as metric:
            outcome = handle_event({'mode': 'scheduled'}, world.rollup(_every_day([])))
        assert (outcome['days_owed'], _record(world)) == ([], [])
        metric.assert_called_once_with(name=days_left.DAYS_LOST_METRIC, unit='Count', value=1)

    def test_a_record_that_cannot_be_read_fails_the_run_after_its_own_days(self, world):
        refused = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
        with patch.object(days_left, 'read_days_left', side_effect=refused), \
                pytest.raises(RollupIncomplete, match='days_left'):
            handle_event({'days': [YESTERDAY]}, world.rollup(_every_day([usage(ACME, calls=1)])))
        assert _calls(world, f'WS#{ACME}#COST') == {YESTERDAY: 1}
        assert _record(world) is None

    def test_the_record_is_no_day_of_the_routes_range(self):
        """shared/platform_costs.py reads ``sk`` BETWEEN two dates: no ISO date sorts after a letter."""
        assert days_left.DAYS_LEFT_KEY['sk'] > '9999-12-31'
