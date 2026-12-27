"""(8.01.00, G114) voc-aggregates-rebuild's daily run after cancelled workspace deletes (jobs/aggregates_check/
after_cancel.py) on moto: from a cancelled delete's ``counters_rebuild`` and the days the aggregator skipped
(shared/stale_counter_days.py), it starts one rebuild job (the 8.00.00 job) for the ended days, reads its outcome the
next day, takes the recounted days out, and ends ``completed``; it waits for today's days, for a workspace deleting
again and for the scope's replay lock; it tries a failed job again, then ends ``failed`` with what to do; a delete
cancelled before 8.01.00 (a string marker) gets its fence's and cancel's days."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from jobs.aggregates_check import after_cancel, rebuild
from jobs.aggregates_check.test.conftest import ACME, BIRCH, DAY, GONE, NOW
from shared import aggregates_rebuild_jobs as rebuild_jobs
from shared import reprocess_jobs
from shared import stale_counter_days as stale
from shared import workspace_deletes
from shared.ws_repo import WorkspaceScope

TODAY = NOW.date().isoformat()
CANCELLED_AT = '2026-12-09T09:00:00+00:00'
DELETING_AT = '2026-12-09T08:50:00+00:00'


@pytest.fixture
def context() -> MagicMock:
    worker = MagicMock()
    worker.function_name = 'voc-aggregates-rebuild'
    worker.get_remaining_time_in_millis.return_value = 900_000
    return worker


@pytest.fixture
def daily(world: dict[str, Any], context: MagicMock) -> Iterator[Any]:
    """The daily run against the world at ``now`` (default ``NOW``); its invokes recorded on ``world['invoke']``."""
    with patch.object(after_cancel, 'invoke_lambda_async') as invoke:
        world['invoke'] = invoke
        yield lambda now=NOW: after_cancel.run(world['workspaces'], world['aggregates'], context, now)


def _cancelled(world: dict[str, Any], ws: str, rebuild_state: object, days: frozenset[str] = frozenset()) -> None:
    """A cancelled delete's job row as cancel_delete leaves it, and the days the aggregator skipped meanwhile."""
    world['workspaces'].put_item(Item={
        **workspace_deletes.job_key(ws), 'workspace_id': ws, 'status': workspace_deletes.CANCELLED,
        'counters_rebuild': rebuild_state, 'deleting_at': DELETING_AT, 'cancelled_at': CANCELLED_AT})
    stale.record_stale_days(world['workspaces'], ws, set(days))


def _pending() -> dict[str, str]:
    return {'status': workspace_deletes.REBUILD_PENDING, 'requested_at': CANCELLED_AT}


def _state(world: dict[str, Any], ws: str = ACME) -> dict[str, Any]:
    return world['workspaces'].get_item(Key=workspace_deletes.job_key(ws))['Item']['counters_rebuild']


def _rebuild_job(world: dict[str, Any], ws: str = ACME) -> dict[str, Any]:
    job = reprocess_jobs.get_job(world['aggregates'], _state(world, ws)['job_id'], WorkspaceScope(ws))
    assert job is not None
    return job


def _set_job(world: dict[str, Any], ws: str, **fields: Any) -> None:
    """End the run's rebuild job as a test needs (one UpdateItem of its row)."""
    job = _rebuild_job(world, ws)
    names = {f'#f{n}': name for n, name in enumerate(fields)}
    world['aggregates'].update_item(
        Key={'pk': job['pk'], 'sk': job['sk']},
        UpdateExpression='SET ' + ', '.join(f'{alias} = :v{n}' for n, alias in enumerate(names)),
        ExpressionAttributeNames=names,
        ExpressionAttributeValues={f':v{n}': value for n, value in enumerate(fields.values())})


def _run_the_job(world: dict[str, Any], context: MagicMock) -> dict[str, Any]:
    """What the invoke the run made does: the 8.00.00 rebuild of its job."""
    event = world['invoke'].call_args.args[1]
    with patch.object(rebuild, '_tables', return_value=(world['feedback'], world['aggregates'])), \
            patch.object(rebuild, 'workspace_active', return_value=True), \
            patch.object(rebuild, 'invoke_lambda_async'):
        return rebuild.run_job(event, context)


def test_a_cancel_s_stale_days_are_rebuilt_by_one_job_then_taken_out_and_the_rebuild_completes(world, daily, context):
    _cancelled(world, ACME, _pending(), frozenset({DAY}))

    assert daily() == {'status': 'done', 'outcomes': {'running': 1}}

    state = _state(world)
    assert (state['status'], state['days'], state['requested_at']) == ('running', [DAY], CANCELLED_AT)
    job = _rebuild_job(world)
    assert (job['kind'], job['date_from'], job['date_to'], job['workspace_id'], job['started_by']) == (
        'aggregates_rebuild', DAY, DAY, ACME, after_cancel.STARTED_BY)
    world['invoke'].assert_called_once_with('voc-aggregates-rebuild', {'job_id': job['sk'], 'workspace_id': ACME})

    assert _run_the_job(world, context)['status'] == reprocess_jobs.STATUS_COMPLETED
    assert daily(NOW + timedelta(days=1)) == {'status': 'done', 'outcomes': {'completed': 1}}

    state = _state(world)
    assert (state['status'], state['rebuilt_days'], state['last_job_id']) == ('completed', 1, job['sk'])
    assert 'job_id' not in state
    assert stale.read_stale_days(world['workspaces'], ACME) == set()
    # Completed: the next day's run looks at it no more.
    assert daily(NOW + timedelta(days=2))['outcomes'] == {}


def test_a_job_still_moving_is_waited_for(world, daily):
    _cancelled(world, ACME, _pending(), frozenset({DAY}))
    daily()
    world['invoke'].reset_mock()

    assert daily(NOW + timedelta(minutes=5))['outcomes'] == {'waiting': 1}
    world['invoke'].assert_not_called()
    assert _state(world)['status'] == 'running'


def test_today_s_days_wait_for_the_next_day_and_no_job_starts(world, daily):
    _cancelled(world, ACME, _pending(), frozenset({TODAY}))

    assert daily()['outcomes'] == {'pending': 1}

    world['invoke'].assert_not_called()
    assert rebuild_jobs.latest_job(world['aggregates'], WorkspaceScope(ACME)) is None
    assert stale.read_stale_days(world['workspaces'], ACME) == {TODAY}


def test_a_workspace_deleting_again_is_left_for_its_delete_or_its_next_cancel(world, daily):
    _cancelled(world, GONE, _pending(), frozenset({DAY}))

    assert daily()['outcomes'] == {'waiting': 1}

    world['invoke'].assert_not_called()
    assert _state(world, GONE) == _pending()


def test_a_replay_already_holding_the_workspace_s_lock_leaves_the_rebuild_pending(world, daily):
    held = rebuild_jobs.start_job(world['aggregates'], date_from=DAY, date_to=DAY, started_by='alice',
                                  started_by_sub='admin-sub', now=NOW, scope=WorkspaceScope(ACME))
    assert held is not None
    _cancelled(world, ACME, _pending(), frozenset({DAY}))

    assert daily()['outcomes'] == {'pending': 1}

    world['invoke'].assert_not_called()
    assert 'job_id' not in _state(world)


def test_the_window_is_the_earliest_ended_days_one_job_holds():
    first = datetime.fromisoformat('2026-01-01').date()
    days = {(first + timedelta(days=n)).isoformat() for n in range(rebuild_jobs.MAX_RANGE_DAYS + 3)}
    chosen = after_cancel.window(days | {'2027-01-01', 'not a day'}, datetime.fromisoformat('2026-12-31').date())
    assert chosen[0] == '2026-01-01'
    assert len(chosen) == rebuild_jobs.MAX_RANGE_DAYS
    assert after_cancel.window({'2026-12-31'}, datetime.fromisoformat('2026-12-31').date()) == []


@pytest.mark.parametrize('ending', [{'status': reprocess_jobs.STATUS_FAILED},
                                    {'status': reprocess_jobs.STATUS_CANCELLED},
                                    {'status': reprocess_jobs.STATUS_COMPLETED, 'days_unsettled': 1}])
def test_a_job_that_did_not_recount_every_day_is_tried_again_then_needs_an_operator(world, daily, ending):
    _cancelled(world, ACME, _pending(), frozenset({DAY}))
    now = NOW
    daily(now)
    for attempt in range(1, after_cancel.MAX_ATTEMPTS):
        _set_job(world, ACME, **ending)
        now += timedelta(days=1)
        assert daily(now)['outcomes'] == {'running': 1}
        assert _state(world)['attempts'] == attempt

    _set_job(world, ACME, **ending)
    with patch.object(after_cancel.metrics, 'add_metric') as add_metric:
        assert daily(now + timedelta(days=1))['outcomes'] == {'failed': 1}

    state = _state(world)
    assert state['status'] == 'failed'
    assert state['error'] == after_cancel.TRIES_SPENT.format(n=after_cancel.MAX_ATTEMPTS, first=DAY, last=DAY)
    add_metric.assert_called_once_with(name=after_cancel.FAILED_METRIC, unit='Count', value=1)
    # Its days stay owed (an operator rebuilds them), and nothing more is started for it.
    assert stale.read_stale_days(world['workspaces'], ACME) == {DAY}
    assert daily(now + timedelta(days=2))['outcomes'] == {}


def test_a_day_too_large_for_one_rebuild_ends_it_failed_at_once_naming_the_script(world, daily):
    _cancelled(world, ACME, _pending(), frozenset({DAY}))
    daily()
    _set_job(world, ACME, status=reprocess_jobs.STATUS_COMPLETED, days_too_large=1)

    assert daily(NOW + timedelta(days=1))['outcomes'] == {'failed': 1}

    assert _state(world)['error'] == after_cancel.DAY_TOO_LARGE.format(ws=ACME, first=DAY, last=DAY)


def test_a_marker_from_before_8_01_00_gets_its_fence_s_and_cancel_s_days_once(world, daily):
    _cancelled(world, ACME, 'required: scripts/retention/rebuild_aggregates.py --workspace x --apply')

    assert daily()['outcomes'] == {'running': 1}

    state = _state(world)
    assert (state['legacy'], state['legacy_days_added'], state['days']) == (True, True, [DAY])
    assert stale.read_stale_days(world['workspaces'], ACME) == {DAY}


def test_only_cancelled_deletes_that_still_owe_a_rebuild_are_looked_at(world, daily):
    _cancelled(world, ACME, {'status': workspace_deletes.REBUILD_COMPLETED}, frozenset({DAY}))
    world['workspaces'].put_item(Item={**workspace_deletes.job_key(BIRCH), 'workspace_id': BIRCH,
                                       'status': workspace_deletes.WAITING, 'counters_rebuild': _pending()})
    # A row whose key and workspace disagree is no job row of its key.
    world['workspaces'].put_item(Item={'pk': 'WSDELETE', 'sk': GONE, 'workspace_id': ACME,
                                       'status': workspace_deletes.CANCELLED, 'counters_rebuild': _pending()})

    assert daily()['outcomes'] == {}
    world['invoke'].assert_not_called()


def test_a_row_whose_step_fails_on_aws_is_left_for_tomorrow_and_the_others_go_on(world, daily):
    _cancelled(world, ACME, _pending(), frozenset({DAY}))
    _cancelled(world, BIRCH, _pending(), frozenset({DAY}))
    real = stale.read_stale_days
    throttled = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')

    def read(table: Any, ws: str) -> set[str]:
        if ws == ACME:
            raise throttled
        return real(table, ws)

    with patch.object(after_cancel.stale_counter_days, 'read_stale_days', side_effect=read):
        assert daily()['outcomes'] == {'error': 1, 'running': 1}

    assert _state(world, ACME) == _pending()
    assert _state(world, BIRCH)['status'] == 'running'


def test_the_handler_runs_it_for_its_mode_and_a_job_event_as_before(world, context):
    with patch.object(rebuild, 'get_workspaces_table', return_value=world['workspaces']), \
            patch.object(rebuild, '_tables', return_value=(world['feedback'], world['aggregates'])), \
            patch.object(after_cancel, 'run', return_value={'status': 'done', 'outcomes': {}}) as run, \
            patch.object(rebuild, 'run_job', return_value={'status': 'ignored'}) as run_job:
        assert rebuild.lambda_handler({'mode': after_cancel.MODE}, context) == {'status': 'done', 'outcomes': {}}
        run.assert_called_once_with(world['workspaces'], world['aggregates'], context)
        assert rebuild.lambda_handler({'job_id': 'ab_000000000000'}, context) == {'status': 'ignored'}
        run_job.assert_called_once()
