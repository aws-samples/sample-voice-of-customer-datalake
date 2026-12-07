"""``scripts/workspaces/migration_quiet.py`` ``scheduled_runs_running``: M1's precondition 6, a deployment-wide scheduled
ingestor run under way (3h-M1 item 5). The run records itself first (plugins/_shared/base_ingestor.py
``SCHEDULED_RUN#{plugin}`` / ``{started_at}#{run id}``, ``running``) and moves its row at its end. A ``running`` row is
counted only while it is fresh (``SCHEDULED_RUN_STALE_AFTER``, twice Lambda's cap), so a run its timeout killed ages
out instead of refusing for good. Counts only; a reading past its cap is never a count."""
from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta

import pytest
from moto import mock_aws

from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_quiet.py'
NOW = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)
WS = 'ws_01HZY5W2X3C4V5B6N7M8K9J0H1'


@pytest.fixture
def quiet(monkeypatch):
    """The script loaded by path; monkeypatch puts its module-table entry back after the test."""
    monkeypatch.setitem(sys.modules, 'migration_quiet', sys.modules.get('migration_quiet'))
    return load_module_from_path('migration_quiet', _SCRIPT)


@pytest.fixture
def aggregates():
    with mock_aws():
        yield create_pk_sk_table('voc-aggregates')


def _run(table, *, plugin: str = 'webscraper', started: datetime, status: str = 'running', pk: str | None = None):
    at = started.isoformat()
    table.put_item(Item={'pk': pk or f'SCHEDULED_RUN#{plugin}', 'sk': f'{at}#a1b2c3d4', 'status': status,
                         'started_at': at, 'ttl': 1767225600})


def test_a_scheduled_run_under_way_is_counted(quiet, aggregates):
    _run(aggregates, started=NOW - timedelta(minutes=2))
    _run(aggregates, plugin='app_store', started=NOW - timedelta(minutes=5))
    assert quiet.scheduled_runs_running(aggregates, 10, NOW) == 2


@pytest.mark.parametrize('status', ['completed', 'error'])
def test_a_scheduled_run_that_ended_is_not_counted(quiet, aggregates, status):
    _run(aggregates, started=NOW - timedelta(minutes=2), status=status)
    assert quiet.scheduled_runs_running(aggregates, 10, NOW) == 0


def test_a_running_row_older_than_the_stale_window_is_a_dead_run(quiet, aggregates):
    """A run its Lambda timeout killed never moves its row: past twice Lambda's cap it is not counted."""
    _run(aggregates, started=NOW - quiet.SCHEDULED_RUN_STALE_AFTER - timedelta(seconds=1))
    _run(aggregates, plugin='app_store', started=NOW - quiet.SCHEDULED_RUN_STALE_AFTER)
    assert quiet.scheduled_runs_running(aggregates, 10, NOW) == 1  # at the window's edge it still counts


def test_a_workspaces_row_is_not_the_deployments(quiet, aggregates):
    _run(aggregates, started=NOW - timedelta(minutes=2), pk=f'WS#{WS}#SCHEDULED_RUN#webscraper')
    assert quiet.scheduled_runs_running(aggregates, 10, NOW) == 0


def test_a_manual_runs_row_is_counted_by_runs_not_here(quiet, aggregates):
    aggregates.put_item(Item={'pk': 'SOURCE_RUN#webscraper', 'sk': 'exec-1', 'status': 'running',
                              'started_at': NOW.isoformat()})
    assert quiet.scheduled_runs_running(aggregates, 10, NOW) == 0
    assert quiet.runs_running(aggregates, 10) == 1


def test_a_reading_past_its_cap_is_never_a_count(quiet):
    class _Endless:
        def scan(self, **_call):
            return {'Count': 0, 'LastEvaluatedKey': {'pk': 'x', 'sk': 'y'}}

    with pytest.raises(quiet.CapReached):
        quiet.scheduled_runs_running(_Endless(), 2, NOW)


def test_scheduled_runs_are_a_kind_of_work_that_refuses(quiet):
    assert 'scheduled_runs' in quiet.WORK
    zeros = dict.fromkeys(quiet.WORK, 0)
    assert quiet.work_verdict({**zeros, 'scheduled_runs': 1}) == (False, 'running: scheduled_runs: 1')


def test_the_window_covers_lambdas_cap_twice_over(quiet):
    assert timedelta(seconds=2 * 900) <= quiet.SCHEDULED_RUN_STALE_AFTER
