"""3h-M1 item 6's last slice: M1 reads the scheduled jobs' run rows (``shared/scheduled_runs.py``, voc-aggregates
``MIGRATION#job_runs``) as a kind of work, ``job_runs`` (scripts/workspaces/migration_quiet.py ``job_runs_live``), so
``--wait`` samples it and a run under way refuses; and ``live_runs`` holds no row live past the longest a Lambda
invocation can run from its start (``MAX_RUN``), whatever its ``ends_by`` says (docs/multi-workspace.md, "The
scheduled jobs' runs, recorded")."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from moto import mock_aws

from shared import scheduled_runs as runs
from shared.test.migrate_scripts import loaded_script
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_quiet.py'
NOW = datetime(2026, 12, 7, 14, 0, tzinfo=UTC)


@pytest.fixture
def quiet():
    yield from loaded_script('migration_quiet', _SCRIPT, ('migration_quiet',))


@pytest.fixture
def table():
    with mock_aws():
        yield create_pk_sk_table('voc-aggregates')


def _row(table, sk: str, started: datetime, ends_by: datetime, *, ended: datetime | None = None,
         job: str = 'memory_scanner') -> None:
    table.put_item(Item={'pk': runs.runs_partition(job), 'sk': sk, 'job': job, 'started_at': started.isoformat(),
                         'ends_by': ends_by.isoformat(), **({'ended_at': ended.isoformat()} if ended else {})})


def test_the_longest_run_is_lambdas_fifteen_minutes():
    assert timedelta(minutes=15) == runs.MAX_RUN


def test_a_row_stops_counting_the_longest_run_after_its_start_whatever_its_ends_by(table):
    """No function runs longer than 15 minutes, so a row whose ``ends_by`` lies further from its start holds M1 no
    longer than a real run could: counted up to its start plus ``MAX_RUN``, never cut shorter than a real run's."""
    _row(table, 'memory_scanner#old#n1', NOW - timedelta(minutes=16), NOW + timedelta(days=30))
    assert runs.live_runs(table, NOW, max_rows=50) == {}
    _row(table, 'memory_scanner#new#n2', NOW - timedelta(minutes=5), NOW + timedelta(days=30))
    assert runs.live_runs(table, NOW, max_rows=50) == {'memory_scanner': 1}
    # A real run's window (its ends_by within the 15 minutes of its start) counts to its ends_by, as before.
    _row(table, 'cost_rollup#real#n3', NOW - timedelta(minutes=14), NOW + timedelta(minutes=1), job='cost_rollup')
    assert runs.live_runs(table, NOW, max_rows=50) == {'memory_scanner': 1, 'cost_rollup': 1}
    assert runs.live_runs(table, NOW + timedelta(seconds=61), max_rows=50) == {'memory_scanner': 1}


def test_m1s_job_runs_are_a_kind_of_work_that_refuses_while_one_runs(quiet):
    assert 'job_runs' in quiet.WORK
    zeros = dict.fromkeys(quiet.WORK, 0)
    assert quiet.work_verdict({**zeros, 'job_runs': 2}) == (False, 'running: job_runs: 2')
    assert quiet.work_verdict({**zeros, 'job_runs': None}) == (False, 'not read: job_runs')
    assert quiet.is_quiet({}, {**zeros, 'job_runs': 1}) is False


def test_m1s_reader_sums_every_jobs_live_rows_and_leaves_out_the_ended_and_the_expired(quiet, table):
    _row(table, 'memory_scanner#r1#n1', NOW - timedelta(minutes=1), NOW + timedelta(minutes=10))
    _row(table, 'radar_scan#r2#n2', NOW - timedelta(minutes=2), NOW + timedelta(minutes=8), job='radar_scan')
    _row(table, 'radar_scan#r3#n3', NOW - timedelta(minutes=9), NOW + timedelta(minutes=4), job='radar_scan')
    _row(table, 'cost_rollup#r4#n4', NOW - timedelta(minutes=3), NOW + timedelta(minutes=9),
         ended=NOW - timedelta(minutes=1), job='cost_rollup')
    _row(table, 'agent_heartbeat#r5#n5', NOW - timedelta(minutes=20), NOW - timedelta(minutes=6),
         job='agent_heartbeat')
    assert quiet.job_runs_live(table, 10, NOW) == 3
    assert quiet.job_runs_live(table, 10, NOW + timedelta(minutes=11)) == 0


def test_m1s_reader_past_its_cap_is_not_read_never_a_part(quiet, table):
    for n in range(3):
        _row(table, f'memory_scanner#r{n}#n{n}', NOW, NOW + timedelta(minutes=5))
    assert quiet.job_runs_live(table, 1, NOW, page=3) == 3
    with pytest.raises(quiet.CapReached):
        quiet.job_runs_live(table, 1, NOW, page=2)
