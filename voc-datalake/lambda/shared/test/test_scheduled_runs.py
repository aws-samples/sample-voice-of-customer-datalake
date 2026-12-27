"""``shared/scheduled_runs.py``: 3h-M1 item 6, a scheduled job's run of the deployment's branch, recorded (docs/
multi-workspace.md, "Quiescence" and "The scheduled jobs"): a row in voc-aggregates, beside the migration's own, from
before the job reads the freeze to its end, then written again as ended, so the migration sees every run under way;
``live_runs`` counts the rows not ended and not past their ``ends_by``, by job."""
from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import scheduled_runs as runs
from shared.test.migrate_scripts import loaded_script
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root

NOW = datetime(2026, 12, 6, 14, 0, tzinfo=UTC)
LATER = NOW + timedelta(minutes=15)
ENDED = NOW + timedelta(minutes=2)


@pytest.fixture
def table():
    with mock_aws():
        yield create_pk_sk_table('voc-aggregates')


def _rows(table) -> list[dict]:
    """Every run row, whichever job's partition it is in (the table holds nothing else)."""
    return table.scan(ConsistentRead=True)['Items']


def _run(table, job: str = 'memory_scanner', run_id: str = 'req-1', nonce: str = 'n1'):
    return runs.deployment_run(table, job, run_id, now=NOW, ends_by=LATER, clock=lambda: ENDED, nonce=lambda: nonce)


def test_the_runs_are_partitions_of_the_deployments_one_per_job_never_a_workspaces():
    assert (runs.RUNS_PARTITION_PREFIX, runs.LEGACY_RUNS_PARTITION) == ('MIGRATION#job_runs#', 'MIGRATION#job_runs')
    partitions = {runs.runs_partition(job) for job in runs.RECORDED_JOBS}
    assert len(partitions) == len(runs.RECORDED_JOBS)
    assert runs.runs_partition('memory_scanner') == 'MIGRATION#job_runs#memory_scanner'
    assert not any(partition.startswith('WS#') for partition in partitions)


def test_each_jobs_row_is_in_its_own_partition_so_iam_holds_its_put_to_it(table):
    """8.00.00: before, every job's rows shared one partition and IAM, which cannot pin a sort key, let one job's role
    overwrite another's live row."""
    with _run(table, 'memory_scanner', 'req-1'), _run(table, 'radar_scan', 'req-2'):
        seen = sorted((row['pk'], row['job']) for row in _rows(table))

    assert seen == [('MIGRATION#job_runs#memory_scanner', 'memory_scanner'),
                    ('MIGRATION#job_runs#radar_scan', 'radar_scan')]


def test_a_live_row_an_earlier_release_wrote_in_the_shared_partition_still_counts(table):
    """A migration started just after the upgrade still sees a run the earlier release recorded (at most MAX_RUN)."""
    table.put_item(Item={'pk': runs.LEGACY_RUNS_PARTITION, 'sk': 'cost_rollup#req-old#n0', 'job': 'cost_rollup',
                         'started_at': NOW.isoformat(), 'ends_by': LATER.isoformat()})

    assert runs.live_runs(table, NOW, max_rows=50) == {'cost_rollup': 1}


def test_a_run_is_recorded_live_while_it_runs(table):
    with _run(table):
        seen = _rows(table)

    assert [(row['sk'], row['job'], row['started_at'], row['ends_by'], 'ended_at' in row) for row in seen] == [
        ('memory_scanner#req-1#n1', 'memory_scanner', NOW.isoformat(), LATER.isoformat(), False)]


def test_two_invocations_with_one_request_id_are_two_rows_and_one_end_leaves_the_other_live(table):
    """An asynchronous retry reuses the Lambda request id: the random part keeps the two runs apart."""
    with _run(table, 'briefing_dispatch', 'req-same', 'n1'):
        with _run(table, 'briefing_dispatch', 'req-same', 'n2'):
            pass
        counted = runs.live_runs(table, NOW, max_rows=50)

    assert counted == {'briefing_dispatch': 1}


def test_the_random_part_differs_between_runs():
    table = MagicMock()
    for _ in range(2):
        with runs.deployment_run(table, 'memory_scanner', 'req-r', now=NOW, ends_by=LATER):
            pass
    keys = {call.kwargs['Item']['sk'] for call in table.put_item.call_args_list}

    assert len(keys) == 2


def test_a_live_row_expires_a_day_after_its_end_time(table):
    with _run(table):
        row = _rows(table)[0]

    assert int(row['ttl']) == int(LATER.timestamp()) + runs.TTL_MARGIN_SECONDS


def test_the_row_is_ended_when_the_run_ends(table):
    with _run(table):
        pass

    assert [(row['ended_at'], int(row['ttl'])) for row in _rows(table)] == [
        (ENDED.isoformat(), int(ENDED.timestamp()) + runs.ENDED_TTL_SECONDS)]


def _fail_the_run() -> None:
    raise ValueError('the run failed')


def test_the_row_is_ended_when_the_run_raises(table):
    with pytest.raises(ValueError, match='the run'), _run(table, 'agent_heartbeat', 'req-2'):
        _fail_the_run()

    assert [row['ended_at'] for row in _rows(table)] == [ENDED.isoformat()]


def test_a_failed_first_put_raises_and_the_run_never_starts():
    """Never a run of the deployment's branch the migration cannot see: the job fails and is retried."""
    table = MagicMock()
    table.put_item.side_effect = ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'PutItem')
    started: list[bool] = []

    with pytest.raises(ClientError), _run(table, 'agent_heartbeat', 'req-3'):
        started.append(True)

    assert started == []


def _failing_end() -> MagicMock:
    table = MagicMock()
    table.put_item.side_effect = [None, ClientError({'Error': {'Code': 'ThrottlingException'}}, 'PutItem')]
    return table


def test_a_failed_end_leaves_the_runs_outcome_standing():
    """The row then counts until its ``ends_by``: the run's result is never lost to its record."""
    table = _failing_end()

    with _run(table, 'cost_rollup', 'req-4'):
        result = 'done'

    assert (result, table.put_item.call_count) == ('done', 2)


def test_a_failed_end_never_hides_the_runs_own_error():
    with pytest.raises(ValueError, match='its own'), _run(_failing_end(), 'cost_rollup', 'req-5'):
        raise ValueError('its own error')


def test_two_runs_of_one_job_are_two_rows(table):
    with _run(table, 'briefing_dispatch', 'req-a'), _run(table, 'briefing_dispatch', 'req-b'):
        counted = runs.live_runs(table, NOW, max_rows=50)

    assert counted == {'briefing_dispatch': 2}


def test_live_runs_counts_each_job_s_live_rows(table):
    with _run(table, 'memory_scanner', 'req-1'), _run(table, 'agent_heartbeat', 'req-2'):
        counted = runs.live_runs(table, NOW, max_rows=50)

    assert counted == {'memory_scanner': 1, 'agent_heartbeat': 1}


def test_an_ended_run_no_longer_counts(table):
    with _run(table):
        pass

    assert runs.live_runs(table, NOW, max_rows=50) == {}


def test_a_row_past_its_ends_by_no_longer_counts(table):
    """A run that died with its row live stops counting at its function's timeout."""
    table.put_item(Item={'pk': runs.runs_partition('agent_heartbeat'), 'sk': 'agent_heartbeat#dead',
                         'job': 'agent_heartbeat',
                         'started_at': (NOW - timedelta(hours=1)).isoformat(),
                         'ends_by': (NOW - timedelta(minutes=1)).isoformat()})

    assert runs.live_runs(table, NOW, max_rows=50) == {}


def test_nothing_running_counts_nothing(table):
    assert runs.live_runs(table, NOW, max_rows=50) == {}


def test_live_runs_reads_strongly_consistent():
    table = MagicMock()
    table.query.return_value = {'Items': []}
    runs.live_runs(table, NOW, max_rows=3)

    calls = table.query.call_args_list
    assert all(call.kwargs['ConsistentRead'] is True for call in calls)
    # One Query per recorded job's partition and one of the shared partition of before 8.00.00.
    assert [call.kwargs['ExpressionAttributeValues'][':p'] for call in calls] == [
        *(runs.runs_partition(job) for job in runs.RECORDED_JOBS), runs.LEGACY_RUNS_PARTITION]


def test_more_rows_than_the_cap_refuse_the_count_never_a_partial_one(table):
    for number in range(4):
        with _run(table, 'agent_heartbeat', f'req-{number}', f'n{number}'):
            pass

    with pytest.raises(runs.RowsExceeded, match='more than 3 rows'):
        runs.live_runs(table, NOW, max_rows=3)


def test_the_cap_holds_across_the_jobs_partitions(table):
    for number, job in enumerate(('memory_scanner', 'memory_scanner', 'agent_heartbeat', 'agent_heartbeat')):
        with _run(table, job, f'req-{number}', f'n{number}'):
            pass

    with pytest.raises(runs.RowsExceeded, match='more than 3 rows'):
        runs.live_runs(table, NOW, max_rows=3)


def test_a_job_name_is_one_of_the_known_jobs():
    """The jobs that record (each with its schedule, M1's list): a typo never makes a row nobody counts by name."""
    table = MagicMock()
    with pytest.raises(ValueError, match='not a recorded job'), _run(table, 'memory-scaner', 'req-6'):
        pass

    assert table.put_item.call_count == 0


def test_an_invocation_is_its_request_id_and_its_deadline():
    context = SimpleNamespace(aws_request_id='req-8', get_remaining_time_in_millis=lambda: 90_000)

    assert runs.invocation_window(context, NOW) == ('req-8', NOW + timedelta(seconds=90))


def test_a_recorded_run_is_the_invocations(table):
    context = SimpleNamespace(aws_request_id='req-9', get_remaining_time_in_millis=lambda: 60_000)

    with runs.recorded_run(table, 'briefing_dispatch', context, NOW):
        row = _rows(table)[0]

    assert (str(row['sk']).rsplit('#', 1)[0], row['ends_by']) == (
        'briefing_dispatch#req-9', (NOW + timedelta(minutes=1)).isoformat())


def test_without_the_table_the_run_refuses_before_it_starts():
    """No ``AGGREGATES_TABLE``: the job fails before its freeze read, so no run of it goes unseen."""
    context = SimpleNamespace(aws_request_id='req-10', get_remaining_time_in_millis=lambda: 60_000)
    started: list[bool] = []

    with pytest.raises(RuntimeError, match='AGGREGATES_TABLE'), runs.recorded_run(None, 'briefing_dispatch', context,
                                                                                   NOW):
        started.append(True)

    assert started == []


GRANT_MODULE = repo_root() / 'lib' / 'utils' / 'scheduled-run-grant.ts'


def _grant_list(name: str) -> list[str]:
    listed = re.search(rf"{name} = \[([^\]]*)\]", GRANT_MODULE.read_text('utf-8'))
    assert listed is not None
    return re.findall(r"'([^']+)'", listed.group(1))


def test_every_put_writes_only_the_fields_its_grant_allows():
    """LOCKSTEP with lib/utils/scheduled-run-grant.ts ``SCHEDULED_RUN_ATTRIBUTES`` and
    ``SCHEDULED_RUNS_PARTITION_PREFIX``: IAM refuses a put of any other field, or in any other partition."""
    table = MagicMock()
    with _run(table) as row:
        row.waiting(NOW)   # (7.612.00) the waiting mark's put too
        row.not_waiting()
    written = {name for call in table.put_item.call_args_list for name in call.kwargs['Item']}
    grants = GRANT_MODULE.read_text('utf-8')

    assert sorted(written) == sorted(_grant_list('SCHEDULED_RUN_ATTRIBUTES'))
    assert f"SCHEDULED_RUNS_PARTITION_PREFIX = '{runs.RUNS_PARTITION_PREFIX}'" in grants
    partitions = {call.kwargs['Item']['pk'] for call in table.put_item.call_args_list}
    assert partitions == {runs.runs_partition('memory_scanner')}


def test_the_grants_jobs_are_the_recorded_jobs_but_the_retention_window():
    """LOCKSTEP with lib/utils/scheduled-run-grant.ts ``ScheduledJob``: each job granted its own partition is a recorded
    job; voc-retention's ``retention_window`` writes its rows through its own table-wide grant."""
    declared = re.search(r"export type ScheduledJob =([^;]*);", GRANT_MODULE.read_text('utf-8'))
    assert declared is not None

    assert set(re.findall(r"'([a-z_]+)'", declared.group(1))) == set(runs.RECORDED_JOBS) - {'retention_window'}


def test_each_recorded_job_is_a_schedule_m1_names_as_skipping_or_the_retention_window():
    """migration_quiet.py ``SCHEDULE_SKIPS`` (LOCKSTEP): the retention window is deferred, not skipped (its run waits
    for quiescence), so it is the one recorded job that is no skip."""
    path = repo_root() / 'scripts' / 'workspaces' / 'migration_quiet.py'
    skipping: set[str] = set()
    for quiet in loaded_script('migration_quiet', path, ('migration_quiet',)):
        skipping = set(quiet.SCHEDULE_SKIPS)

    assert set(runs.RECORDED_JOBS.values()) - skipping == {'RetentionWorkerRetentionSchedule'}


def test_m1_places_the_run_rows_as_kept_rows_of_the_deployment():
    """scripts/workspaces/migration_families.py: a row M1 counts in voc-aggregates is never unplaced, the run rows sit
    with the migration's own (its lock, its runs' record), and they hold no person's data."""
    path = repo_root() / 'scripts' / 'workspaces' / 'migration_families.py'
    placed = None
    for families in loaded_script('migration_families', path, ('migration_families',)):
        forms = [families.classify('voc-aggregates', partition, 'briefing_dispatch#req-1#n1', {})
                 for partition in (runs.runs_partition('briefing_dispatch'), runs.LEGACY_RUNS_PARTITION)]
        placed = [(form.family, form.kind, form.personal) for form in forms], families.KEPT

    assert placed == ([('migration_job_runs', 'kept', False)] * 2, 'kept')


def test_the_known_jobs_name_their_schedules():
    assert runs.RECORDED_JOBS == {
        'memory_scanner': 'MemoryWorkersMemoryScannerSchedule',
        'memory_retention': 'MemoryWorkersMemoryRetentionSchedule',
        'briefing_dispatch': 'BriefingWorkerDispatchSchedule',
        'agent_heartbeat': 'AgentRuntimeAgentHeartbeatSchedule',
        'cost_rollup': 'CostRollupWorkerCostRollupSchedule',
        'adoption_rollup': 'AdoptionRollupWorkerAdoptionRollupSchedule',
        'retention_window': 'RetentionWorkerRetentionSchedule',
        'radar_scan': 'RadarScanWorkerRadarScanSchedule',
        'aggregates_check': 'AggregatesCheckWorkerAggregatesCheckSchedule',
    }


def test_a_run_waiting_for_the_migration_lock_is_not_counted(table):
    """(7.612.00, voc-lead's 09:06) A run that holds nothing and writes nothing while it waits for the migration lock
    (a daily window's tries) is no run under way for M1 (``job_runs_live``) or M3: its row marked waiting."""
    with _run(table) as row:
        row.waiting(NOW)
        counted = runs.live_runs(table, NOW, max_rows=50)

    assert counted == {}


def test_a_run_that_stops_waiting_is_counted_again(table):
    with _run(table) as row:
        row.waiting(NOW)
        row.not_waiting()
        counted = runs.live_runs(table, NOW, max_rows=50)

    assert counted == {'memory_scanner': 1}


def test_a_waiting_rows_end_is_an_end(table):
    """Ended while marked waiting (a window that gave up): the row reads ended, as any run's end."""
    with _run(table) as row:
        row.waiting(NOW)

    assert [('ended_at' in item, runs.WAITING in item) for item in _rows(table)] == [(True, False)]


def _failing_puts(table, failing: Any) -> None:
    """``table``'s PutItem raises for an item ``failing`` picks; every other put goes through."""
    put = table.put_item

    def maybe(**kwargs: Any) -> Any:
        if failing(kwargs['Item']):
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'PutItem')
        return put(**kwargs)

    table.put_item = maybe


def test_a_mark_that_cannot_be_written_leaves_the_run_counted(table):
    """(7.612.00) Best effort: the waiting mark's failed put never fails the run, which stays counted (the safe
    direction)."""
    raised: ClientError | None = None
    with _run(table) as row:
        _failing_puts(table, lambda item: runs.WAITING in item)
        try:
            row.waiting(NOW)
        except ClientError as error:   # a break of the best effort: red at the assert, not as an error
            raised = error
        counted = runs.live_runs(table, NOW, max_rows=50)

    assert (raised, counted) == (None, {'memory_scanner': 1})


def test_a_mark_that_cannot_be_cleared_never_fails_the_run(table):
    """The clear's failed put never fails the run either: the lock the run then holds covers it, the end clears it."""
    raised: ClientError | None = None
    with _run(table) as row:
        row.waiting(NOW)
        _failing_puts(table, lambda item: runs.WAITING not in item and 'ended_at' not in item)
        try:
            row.not_waiting()
        except ClientError as error:   # a break of the best effort: red at the assert, not as an error
            raised = error

    assert (raised, [('ended_at' in item, runs.WAITING in item) for item in _rows(table)]) == (None, [(True, False)])
