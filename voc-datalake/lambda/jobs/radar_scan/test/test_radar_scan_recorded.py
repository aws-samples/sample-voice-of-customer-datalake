"""voc-radar-scan records its deployment runs for the migration (3h-M1 item 6, ``scheduled_job_runs``;
shared/scheduled_runs.py): a scan of the deployment's brands, the schedule's tick or a "Scan now" naming no workspace,
runs inside ``recorded_run('radar_scan', …)``, its row written **before** the tick reads the freeze, live while it scans
and ended after, whatever happened. A workspace's own scan writes none (its rows are ``WS#…``, which the cut-over never
copies). Against moto: voc-aggregates holds the run rows, voc-workspaces the freeze."""
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from jobs.radar_scan import handler
from jobs.radar_scan.test.test_radar_scan_freeze import FROZEN, TICK, A, _freeze, world  # noqa: F401 (the fixture)
from jobs.radar_scan.test.test_radar_scan_workspace import _context
from shared.scheduled_runs import live_runs, runs_partition

#: The scan's own runs' partition (8.00.00: one per job).
SCAN_RUNS = runs_partition('radar_scan')


@pytest.fixture
def scan(request: pytest.FixtureRequest) -> Any:
    """test_radar_scan_freeze.py's world (the deployment and A each tracking a brand; the tick's invokes recorded)."""
    return request.getfixturevalue('world')


def _rows(aggregates) -> list[dict]:
    return aggregates.query(KeyConditionExpression='pk = :p', ExpressionAttributeValues={':p': SCAN_RUNS})['Items']


def _aggregates():
    return handler._tables('aggregates')[0]


def _live() -> dict[str, int]:
    return live_runs(_aggregates(), datetime.now(UTC), 100)


def _one_ended_row() -> dict:
    [row] = _rows(_aggregates())
    assert row['job'] == 'radar_scan'
    assert row.get('ended_at')
    return row


def test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after(scan):
    _, _, search, _ = scan
    seen: list[dict[str, int]] = []
    real = search.return_value
    search.side_effect = lambda *_args, **_kwargs: seen.append(_live()) or real
    assert handler.handle_event(dict(TICK), _context())['status'] == 'completed'
    assert seen
    assert all(counted == {'radar_scan': 1} for counted in seen)
    _one_ended_row()
    assert _live() == {}


def test_the_row_is_written_before_the_freeze_is_read_and_a_frozen_tick_ends_it(scan):
    _, workspaces, search, _ = scan
    _freeze(workspaces)
    real_read = handler.deployment_frozen
    at_read: list[dict[str, int]] = []
    with patch.object(handler, 'deployment_frozen', side_effect=lambda table: at_read.append(_live()) or real_read(table)):
        assert handler.handle_event(dict(TICK), _context()) == FROZEN
    assert at_read == [{'radar_scan': 1}]  # recorded when the freeze was read
    search.assert_not_called()
    _one_ended_row()
    assert _live() == {}


@pytest.mark.usefixtures('scan')
def test_a_scan_that_fails_still_ends_its_row():
    with patch.object(handler, '_scan_in', side_effect=RuntimeError('scan failed')), \
            pytest.raises(RuntimeError, match='scan failed'):
        handler.handle_event(dict(TICK), _context())
    _one_ended_row()


@pytest.mark.usefixtures('scan')
def test_a_scan_now_naming_no_workspace_is_recorded_too():
    assert handler.handle_event({'mode': 'manual'}, _context())['status'] == 'completed'
    _one_ended_row()


@pytest.mark.usefixtures('scan')
@pytest.mark.parametrize('event', [{'mode': 'scheduled', 'workspace_id': A.ws}, {'mode': 'manual', 'workspace_id': A.ws}],
                         ids=['workspace-tick', 'workspace-scan-now'])
def test_a_workspaces_own_scan_writes_no_run_row(event):
    assert handler.handle_event(dict(event), _context())['status'] == 'completed'
    assert _rows(_aggregates()) == []


def test_a_deployment_scan_with_no_aggregates_table_fails_before_it_reads_the_freeze(scan, monkeypatch):
    _, _, search, _ = scan
    monkeypatch.setattr(handler, 'AGGREGATES_TABLE', '')
    read = MagicMock()
    with patch.object(handler, 'deployment_frozen', read), pytest.raises(RuntimeError, match='AGGREGATES_TABLE'):
        handler.handle_event(dict(TICK), _context())
    read.assert_not_called()
    search.assert_not_called()


def test_a_tick_whose_row_cannot_be_written_scans_nothing_and_reads_no_freeze(scan):
    """voc-eval's 16:03 (1): a run that cannot be seen never runs the deployment's branch."""
    _, _, search, _ = scan
    throttled = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'PutItem')
    real_tables = handler._tables

    def tables(*names):  # the real helper's first put of the run row is refused; every other put goes through
        found = real_tables(*names)
        if names == (handler.AGGREGATES_TABLE,):
            table = found[0]
            real_put = table.put_item

            def put(**kwargs):
                if kwargs['Item']['pk'] == SCAN_RUNS:
                    raise throttled
                return real_put(**kwargs)
            table.put_item = put
        return found

    read = MagicMock()
    with patch.object(handler, '_tables', side_effect=tables), \
            patch.object(handler, 'deployment_frozen', read), \
            patch.object(handler, '_scan_in') as scan_in, pytest.raises(ClientError):
        handler.handle_event(dict(TICK), _context())
    read.assert_not_called()
    scan_in.assert_not_called()
    search.assert_not_called()
    assert _rows(_aggregates()) == []


def test_the_freeze_read_inside_the_record_is_strongly_consistent(scan):
    """voc-eval's 16:03 (2): read after the row's put, an eventually consistent read could miss a freeze M3 just set."""
    _, workspaces, _, _ = scan
    _freeze(workspaces)
    real_table = handler._tables
    calls: list[dict] = []

    def tables(*names):
        found = real_table(*names)
        if names == (handler.WORKSPACES_TABLE,):
            table = found[0]
            real_get = table.get_item
            table.get_item = lambda **kwargs: calls.append(kwargs) or real_get(**kwargs)
        return found

    with patch.object(handler, '_tables', side_effect=tables):
        assert handler.handle_event(dict(TICK), _context()) == FROZEN
    freeze_reads = [call for call in calls if call.get('Key') == {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}]
    assert len(freeze_reads) == 1
    assert freeze_reads[0]['ConsistentRead'] is True


@pytest.mark.usefixtures('scan')
def test_the_rows_deadline_is_the_invocations():
    context = _context()
    context.aws_request_id = 'req-1'
    context.get_remaining_time_in_millis.return_value = 300_000  # five minutes left: the deadline, not a fixed cap
    before = datetime.now(UTC)
    handler.handle_event({'mode': 'manual'}, context)
    row = _one_ended_row()
    assert row['sk'].startswith('radar_scan#req-1#')
    ends_by = datetime.fromisoformat(row['ends_by'])
    assert before + timedelta(seconds=299) <= ends_by <= datetime.now(UTC) + timedelta(seconds=300)
