"""The rebuild lists the deployment's counters on the counters index, never by a Scan (8.00.00, review cdk-01;
jobs/aggregates_check/rebuild.py, shared/aggregates_recount.py ``existing_rows``): a deployment counter carries
``ws_counter`` ``COUNTERS``; a row written before 8.00.00 is listed once voc-retention's layout backfill stamped it
(jobs/retention/layout_backfills.py, step ``deployment_counters``), and until its mark is written a deployment job ends
failed by name, before it reads or writes a counter, while a workspace's job runs as before."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Final
from unittest.mock import patch

from jobs.aggregates_check import rebuild
from jobs.aggregates_check.test.conftest import ACME, DAY, NOW, counter_rows
from jobs.retention import layout_backfills as lb
from shared import aggregates_rebuild_jobs as rebuild_jobs
from shared import plans_store as ps
from shared import reprocess_jobs
from shared.earliest_date import EARLIEST_DATE_KEY
from shared.metric_keys import (
    DEPLOYMENT_COUNTERS_PARTITION,
    WORKSPACE_COUNTER_ATTRIBUTE,
    counter_listing_partition,
    deployment_counter_partition,
)
from shared.ws_repo import WorkspaceScope

START: Final = datetime(2026, 12, 10, 8, 0, tzinfo=NOW.tzinfo)
#: A deployment bucket whose last item left the day, written before 8.00.00: no ``ws_counter``.
LEGACY: Final = {'pk': 'METRIC#daily_category#billing', 'sk': DAY, 'count': 1, 'updated_at': '2026-11-01T00:00:00+00:00'}


def _start(world: dict[str, Any], ws: str | None, now: datetime = START) -> dict[str, Any]:
    job = rebuild_jobs.start_job(world['aggregates'], date_from=DAY, date_to=DAY, started_by='alice',
                                 started_by_sub='admin-sub', now=now, scope=None if ws is None else WorkspaceScope(ws))
    assert job is not None
    return job


def _run_deployment_job(world: dict[str, Any], run: Any,
                        now: datetime = START) -> tuple[dict[str, Any], dict[str, Any]]:
    """Start and run one deployment job (a later one started at a later ``now``: a job id is its start's)."""
    job = _start(world, None, now)
    outcome = run({'job_id': job['sk']})
    found = reprocess_jobs.get_job(world['aggregates'], job['sk'], None)
    assert found is not None
    return outcome, found


def _count(world: dict[str, Any], key: dict[str, Any]) -> Any:
    return world['aggregates'].get_item(Key={'pk': key['pk'], 'sk': key['sk']})['Item']['count']


def _forget_the_mark(world: dict[str, Any]) -> None:
    world['agents'].delete_item(Key=dict(ps.DEPLOYMENT_COUNTERS_BACKFILL_MARK))


def _backfill(world: dict[str, Any], at: datetime) -> bool:
    return lb.step({'aggregates': world['aggregates'], 'agents': world['agents']}, lb.STEP_DEPLOYMENT_COUNTERS, at)


class TestTheListing:
    def test_a_deployment_counter_names_the_deployments_partition_and_a_workspaces_its_own(self):
        assert (counter_listing_partition(None), counter_listing_partition(WorkspaceScope(ACME))) == (
            'COUNTERS', f'WS#{ACME}#COUNTERS')

    def test_only_a_deployment_counter_row_is_stamped_never_the_watermark_or_a_workspaces_row(self):
        assert [deployment_counter_partition(pk) for pk in (
            'METRIC#daily_total', EARLIEST_DATE_KEY['pk'], 'METRIC#', f'WS#{ACME}#METRIC#daily_total', 'SETTINGS#x',
            None)] == [DEPLOYMENT_COUNTERS_PARTITION, None, None, None, None, None]

    def test_the_mark_is_read_from_the_table_agents_table_names(self, world):
        with patch.object(rebuild, 'env_tables', return_value={'AGENTS_TABLE': world['agents']}) as tables:
            assert rebuild.deployment_listing_ready() is True
        tables.assert_called_once_with(('AGENTS_TABLE',))

    def test_an_emptied_deployment_bucket_on_the_index_is_zeroed_never_deleted(self, world, run):
        world['aggregates'].put_item(Item={**LEGACY, WORKSPACE_COUNTER_ATTRIBUTE: 'COUNTERS'})
        outcome, job = _run_deployment_job(world, run)
        assert outcome == {'status': 'completed'}
        assert (_count(world, LEGACY), job['rows_zeroed']) == (0, 1)

    def test_the_rebuild_never_scans_the_aggregates_table(self, world, run):
        with patch.object(type(world['aggregates']), 'scan', side_effect=AssertionError('a Scan')):
            assert _run_deployment_job(world, run)[0] == {'status': 'completed'}


class TestAnUpgradedDeployment:
    def test_without_the_mark_a_deployment_job_fails_by_name_and_writes_no_counter(self, world, run):
        _forget_the_mark(world)
        world['aggregates'].put_item(Item=LEGACY)
        before = counter_rows(world['aggregates'])
        outcome, job = _run_deployment_job(world, run)
        assert outcome == {'status': 'failed'}
        assert (job['status'], job['error']) == ('failed', rebuild.DEPLOYMENT_LISTING_PENDING_ERROR)
        assert counter_rows(world['aggregates']) == before

    def test_without_the_mark_a_workspaces_job_still_runs(self, world, run):
        _forget_the_mark(world)
        job = _start(world, ACME)
        assert run({'job_id': job['sk'], 'workspace_id': ACME}) == {'status': 'completed'}

    def test_a_born_deployments_plans_mark_stands_for_it(self, world, run):
        _forget_the_mark(world)
        world['agents'].put_item(Item={**ps.BACKFILL_MARK, 'by': 'deployment', ps.BORN_FIELD: True})
        assert _run_deployment_job(world, run)[0] == {'status': 'completed'}

    def test_the_backfill_stamps_a_row_written_before_and_the_next_rebuild_zeroes_it(self, world, run):
        _forget_the_mark(world)
        world['aggregates'].put_item(Item=LEGACY)
        first = NOW
        assert _backfill(world, first) is True
        stamped = world['aggregates'].get_item(Key={'pk': LEGACY['pk'], 'sk': DAY})['Item']
        assert stamped[WORKSPACE_COUNTER_ATTRIBUTE] == 'COUNTERS'
        assert ps.deployment_counters_backfill_done(world['agents']) is False  # one pass: not settled yet
        assert _run_deployment_job(world, run)[0] == {'status': 'failed'}
        assert _backfill(world, first + lb.SETTLE + timedelta(minutes=1)) is True
        assert ps.deployment_counters_backfill_done(world['agents']) is True
        outcome, job = _run_deployment_job(world, run, START + timedelta(minutes=1))
        assert outcome == {'status': 'completed'}
        assert (_count(world, LEGACY), job['rows_zeroed']) == (0, 1)

    def test_the_backfill_leaves_the_watermark_and_a_workspaces_rows_alone(self, world):
        _forget_the_mark(world)
        world['aggregates'].put_item(Item={**EARLIEST_DATE_KEY, 'date': DAY})
        workspace_rows = {key: row for key, row in counter_rows(world['aggregates']).items()
                          if key[0].startswith('WS#')}
        _backfill(world, NOW)
        watermark = world['aggregates'].get_item(Key=dict(EARLIEST_DATE_KEY))['Item']
        assert WORKSPACE_COUNTER_ATTRIBUTE not in watermark
        assert {key: row for key, row in counter_rows(world['aggregates']).items()
                if key[0].startswith('WS#')} == workspace_rows
