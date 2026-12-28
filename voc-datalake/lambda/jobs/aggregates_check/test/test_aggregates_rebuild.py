"""voc-aggregates-rebuild, the rebuild an admin starts (8.00.00, G135; jobs/aggregates_check/rebuild.py) on moto: it
rebuilds one scope's counters for a range as absolute values (a drifted counter put right, an emptied bucket zeroed,
never deleted), leaves every other scope's rows alone, skips a day it cannot rebuild safely, checkpoints and hands over,
stops for a workspace being deleted, and refuses a row naming another scope."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from jobs.aggregates_check import rebuild
from jobs.aggregates_check.test.conftest import ACME, BIRCH, DAY, NOW, counter_rows, item
from shared import aggregates_rebuild_jobs as rebuild_jobs
from shared import reprocess_jobs
from shared.aggregate_rebuild import write_rows
from shared.aggregates_recount import recount_day
from shared.ws_repo import WorkspaceScope

START = datetime(2026, 12, 10, 8, 0, tzinfo=NOW.tzinfo)


@pytest.fixture
def context() -> MagicMock:
    worker = MagicMock()
    worker.function_name = 'voc-aggregates-rebuild'
    worker.get_remaining_time_in_millis.return_value = 900_000
    return worker


def _set_count(world: dict[str, Any], pk: str, count: int) -> None:
    """Drift a stored counter of ``DAY`` on purpose."""
    world['aggregates'].update_item(Key={'pk': pk, 'sk': DAY}, UpdateExpression='SET #c = :c',
                                    ExpressionAttributeNames={'#c': 'count'}, ExpressionAttributeValues={':c': count})


@pytest.fixture
def run(world: dict[str, Any], context: MagicMock) -> Iterator[Any]:
    """``run_job`` against the world, every workspace active and time enough unless a test says otherwise."""
    with patch.object(rebuild, '_tables', return_value=(world['feedback'], world['aggregates'])), \
            patch.object(rebuild, 'workspace_active', return_value=True), \
            patch.object(rebuild, 'invoke_lambda_async') as invoke:
        world['invoke'] = invoke
        yield lambda event: rebuild.run_job(event, context)


def _start(world: dict[str, Any], scope: str | None, first: str = DAY, last: str = DAY) -> dict[str, Any]:
    job = rebuild_jobs.start_job(world['aggregates'], date_from=first, date_to=last, started_by='alice',
                                 started_by_sub='admin-sub', now=START,
                                 scope=None if scope is None else WorkspaceScope(scope))
    assert job is not None
    return job


def _event(job: dict[str, Any], scope: str | None) -> dict[str, Any]:
    return {'job_id': job['sk'], **({} if scope is None else {'workspace_id': scope})}


def _job(world: dict[str, Any], job: dict[str, Any], scope: str | None) -> dict[str, Any]:
    found = reprocess_jobs.get_job(world['aggregates'], job['sk'], None if scope is None else WorkspaceScope(scope))
    assert found is not None
    return found


def _count(world: dict[str, Any], pk: str, day: str = DAY) -> Any:
    return world['aggregates'].get_item(Key={'pk': pk, 'sk': day}).get('Item', {}).get('count')


def test_a_workspaces_drift_is_put_right_an_emptied_bucket_zeroed_and_no_other_scope_touched(world, run):
    aggregates = world['aggregates']
    _set_count(world, f'WS#{ACME}#METRIC#daily_total', 7)
    # A bucket whose last item left the day: its stored row still counts one.
    aggregates.put_item(Item={'pk': f'WS#{ACME}#METRIC#daily_category#billing', 'sk': DAY, 'count': 1,
                              'ws_counter': f'WS#{ACME}#COUNTERS', 'updated_at': '2026-12-09T13:00:00+00:00'})
    others = {key: row for key, row in counter_rows(aggregates).items() if not key[0].startswith(f'WS#{ACME}#')}
    job = _start(world, ACME)
    assert run(_event(job, ACME)) == {'status': 'completed'}
    assert _count(world, f'WS#{ACME}#METRIC#daily_total') == 2
    assert _count(world, f'WS#{ACME}#METRIC#daily_category#billing') == 0  # zeroed, never deleted
    assert {key: row for key, row in counter_rows(aggregates).items()
            if not key[0].startswith(f'WS#{ACME}#')} == others
    done = _job(world, job, ACME)
    assert (done['status'], done['days_done'], done['items'], done['rows_zeroed']) == ('completed', 1, 2, 1)
    assert done['rows_written'] >= 2
    lock = aggregates.get_item(Key={'pk': f'WS#{ACME}#JOB#category_reprocess', 'sk': 'LOCK'})['Item']
    assert 'active_job_id' not in lock


def test_the_deployments_counters_are_rebuilt_from_its_own_items_only(world, run):
    aggregates = world['aggregates']
    _set_count(world, 'METRIC#daily_total', 9)
    acme_before = {key: row for key, row in counter_rows(aggregates).items() if key[0].startswith('WS#')}
    assert run(_event(_start(world, None), None)) == {'status': 'completed'}
    assert _count(world, 'METRIC#daily_total') == 2
    assert {key: row for key, row in counter_rows(aggregates).items() if key[0].startswith('WS#')} == acme_before


def test_a_day_with_an_item_still_settling_is_left_and_counted(world, run):
    world['feedback'].put_item(Item=item(BIRCH, 6, processed_at='2026-12-10T07:45:00+00:00'))
    _set_count(world, f'WS#{BIRCH}#METRIC#daily_total', 40)
    job = _start(world, BIRCH)
    run(_event(job, BIRCH))
    assert _count(world, f'WS#{BIRCH}#METRIC#daily_total') == 40  # not written while the stream may still count it
    assert _job(world, job, BIRCH)['days_unsettled'] == 1


def test_a_day_with_no_item_is_left_as_the_script_leaves_it(world, run):
    job = _start(world, ACME, '2026-12-01', '2026-12-01')
    run(_event(job, ACME))
    done = _job(world, job, ACME)
    assert (done['days_empty'], done['rows_written']) == (1, 0)


def test_out_of_time_it_checkpoints_the_next_day_and_hands_over_with_its_token(world, run):
    job = _start(world, ACME, DAY, '2026-12-10')
    with patch.object(rebuild, 'has_time_left', side_effect=[True, False]):
        assert run(_event(job, ACME))['status'] == 'continued'
    stored = _job(world, job, ACME)
    assert (stored['cursor'], stored['days_done'], stored['current_day']) == ('2026-12-10', 1, DAY)
    sent = world['invoke'].call_args.args
    assert sent[0] == 'voc-aggregates-rebuild'
    assert sent[1]['job_id'] == job['sk']
    assert sent[1]['workspace_id'] == ACME
    assert sent[1]['worker_token'] == stored['worker_token']
    assert run({**_event(job, ACME), 'worker_token': sent[1]['worker_token']}) == {'status': 'completed'}
    assert _job(world, job, ACME)['days_done'] == 2


def test_a_workspace_being_deleted_stops_its_rebuild_before_any_write(world, run):
    _set_count(world, f'WS#{ACME}#METRIC#daily_total', 7)
    job = _start(world, ACME)
    with patch.object(rebuild, 'workspace_active', return_value=False):
        assert run(_event(job, ACME)) == {'status': 'cancelled'}
    assert _count(world, f'WS#{ACME}#METRIC#daily_total') == 7
    assert _job(world, job, ACME)['error'] == rebuild.WORKSPACE_NOT_ACTIVE_ERROR


def test_a_row_that_names_another_workspace_fails_and_rebuilds_nothing(world, run):
    job = _start(world, ACME)
    world['aggregates'].update_item(Key={'pk': f'WS#{ACME}#JOB#category_reprocess', 'sk': job['sk']},
                                    UpdateExpression='SET workspace_id = :other',
                                    ExpressionAttributeValues={':other': BIRCH})
    assert run(_event(job, ACME)) == {'status': 'failed'}
    assert _job(world, job, ACME)['error'] == rebuild.WRONG_WORKSPACE_ERROR


@pytest.mark.parametrize('event', [{}, {'job_id': 'rp_000000000001'}, {'job_id': 'ab_'},
                                   {'job_id': 'ab_000000000001', 'workspace_id': 'not-a-workspace'}])
@pytest.mark.usefixtures('world')
def test_an_event_it_cannot_run_is_ignored(run, event):
    assert run(event) == {'status': 'ignored'}


def test_a_second_delivery_of_a_claimed_job_does_nothing(world, run):
    job = _start(world, ACME)
    assert reprocess_jobs.claim_job(world['aggregates'], job['sk'], 'first', scope=WorkspaceScope(ACME)) is not None
    assert run(_event(job, ACME)) == {'status': 'not_active'}


def test_the_writes_call_each_once_a_row_before_its_put_held_rows_included(world):
    """``write_rows``' ``each`` (the M3 counters' rebuild renews its hold with it): once per target row, before that
    row's put, also for a row already holding its value (no put)."""
    _set_count(world, f'WS#{ACME}#METRIC#daily_total', 7)
    plan = recount_day(world['stored'][ACME], WorkspaceScope(ACME), DAY, '9999')
    for key in plan.targets:
        stored = world['aggregates'].get_item(Key={'pk': f'WS#{ACME}#{key[0]}', 'sk': key[1]}).get('Item')
        if stored is not None:
            plan.existing[key] = {**stored, 'pk': key[0]}
    events: list[str] = []
    table = MagicMock(wraps=world['aggregates'])
    table.put_item.side_effect = lambda **kwargs: events.append(f"put {kwargs['Item']['pk']}")
    write_rows(table, plan, '2026-12-10T08:00:00+00:00', apply=True, each=lambda: events.append('each'))
    assert events.count('each') == len(plan.targets)
    assert events.count(f'put WS#{ACME}#METRIC#daily_total') == 1
    assert events[events.index(f'put WS#{ACME}#METRIC#daily_total') - 1] == 'each'
    assert sum(plan.unchanged.values()) == len(plan.targets) - sum(plan.written.values())
