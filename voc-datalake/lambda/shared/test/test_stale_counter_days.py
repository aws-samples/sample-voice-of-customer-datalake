"""(8.01.00, G114) shared/stale_counter_days.py on moto: the days of the stream records the aggregator skips while a
workspace is not active, kept on ``WSDELETE`` / ``{ws}#STALE`` (day strings only), added without a read, taken out
only as recounted, and written by a warm container once per (workspace, day) within the hour. The aggregator's own use:
lambda/aggregator/test/test_inactive_stale_days.py."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws

from shared import stale_counter_days as stale
from shared import workspace_deletes
from shared.test.moto_tables import create_pk_sk_table

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


@pytest.fixture
def workspaces() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('voc-workspaces')


def test_the_row_sits_beside_the_delete_job_rows_lockstep_with_workspace_deletes():
    assert stale.DELETE_JOB_PARTITION == workspace_deletes.JOB_PARTITION
    assert stale.stale_days_key(WS) == {'pk': 'WSDELETE', 'sk': f'{WS}#STALE'}
    # Its sort key is no workspace id: never taken for a job row (after_cancel.py reads job rows by that test).
    assert stale.stale_days_key(WS)['sk'] != workspace_deletes.job_key(WS)['sk']


@pytest.mark.parametrize('ws', ['', 'WS#x', 'default', f'{WS}#STALE'])
def test_a_key_is_refused_for_anything_but_a_workspace_id(ws):
    with pytest.raises(ValueError, match='not a workspace id'):
        stale.stale_days_key(ws)


def test_days_are_added_read_and_taken_out_only_as_named(workspaces):
    stale.record_stale_days(workspaces, WS, {'2026-12-01', '2026-12-02'})
    stale.record_stale_days(workspaces, WS, {'2026-12-02', '2026-12-04'})
    assert stale.read_stale_days(workspaces, WS) == {'2026-12-01', '2026-12-02', '2026-12-04'}

    stale.take_out_stale_days(workspaces, WS, {'2026-12-01', '2026-12-02'})

    assert stale.read_stale_days(workspaces, WS) == {'2026-12-04'}
    assert stale.read_stale_days(workspaces, OTHER) == set()
    row = workspaces.get_item(Key=stale.stale_days_key(WS))['Item']
    assert set(row) == {'pk', 'sk', 'stale_days'}  # day strings only, nothing else of the workspace


def test_nothing_is_written_for_no_day(workspaces):
    with patch.object(workspaces, 'update_item') as update:
        stale.record_stale_days(workspaces, WS, set())
        stale.take_out_stale_days(workspaces, WS, set())
    update.assert_not_called()


def test_taking_out_of_a_row_that_does_not_exist_writes_no_row(workspaces):
    with pytest.raises(workspaces.meta.client.exceptions.ConditionalCheckFailedException):
        stale.take_out_stale_days(workspaces, WS, {'2026-12-01'})
    assert workspaces.get_item(Key=stale.stale_days_key(WS)).get('Item') is None


@pytest.mark.parametrize(('event', 'new', 'old', 'expected'), [
    ('INSERT', {'date': '2026-12-01'}, None, {'2026-12-01'}),
    ('MODIFY', {'date': '2026-12-02'}, {'date': '2026-11-30'}, {'2026-11-30', '2026-12-02'}),
    ('MODIFY', {'date': '2026-12-02'}, {'date': '2026-12-02'}, {'2026-12-02'}),
    ('REMOVE', None, {'date': '2026-12-05'}, {'2026-12-05'}),
    ('REMOVE', None, {}, set()),
    ('MODIFY', {'date': 'not a day'}, {'date': 7}, set()),
])
def test_a_records_days_are_the_aggregators_buckets(event, new, old, expected):
    assert stale.record_days(event, new, old) == expected


def test_an_insert_with_no_day_counts_under_today_as_the_aggregator_does():
    """The aggregator's ``_image_date`` fallback; a MODIFY or a REMOVE with no day moves no counter, so none."""
    fixed = datetime(2026, 12, 9, 23, 59, tzinfo=UTC)
    with patch.object(stale, 'datetime') as clock:
        clock.now.return_value = fixed
        assert stale.record_days('INSERT', {'feedback_id': 'f1'}, None) == {'2026-12-09'}
        assert stale.record_days('MODIFY', {'feedback_id': 'f1'}, {'feedback_id': 'f1'}) == set()
    clock.now.assert_called_once_with(UTC)


def test_a_recorder_writes_a_day_once_within_the_hour_then_again(workspaces):
    clock = [1000.0]
    recorder = stale.StaleDayRecorder(workspaces, clock=lambda: clock[0])
    with patch.object(workspaces, 'update_item', wraps=workspaces.update_item) as update:
        recorder(WS, ['2026-12-01'])
        recorder(WS, ['2026-12-01'])
        recorder(OTHER, ['2026-12-01'])     # another workspace's day is its own
        assert update.call_count == 2
        clock[0] += stale.REMEMBER_SECONDS - 1
        recorder(WS, ['2026-12-01', '2026-12-02'])   # only the new day
        assert update.call_args.kwargs['ExpressionAttributeValues'] == {':days': {'2026-12-02'}}
        clock[0] += 1
        recorder(WS, ['2026-12-01'])         # an hour on: written again, so a day taken out meanwhile comes back
        assert update.call_count == 4
    assert stale.read_stale_days(workspaces, WS) == {'2026-12-01', '2026-12-02'}


def test_a_day_whose_write_failed_is_not_remembered(workspaces):
    recorder = stale.StaleDayRecorder(workspaces)
    with patch.object(stale, 'record_stale_days', side_effect=RuntimeError('throttled')), \
            pytest.raises(RuntimeError, match='throttled'):
        recorder(WS, ['2026-12-01'])
    recorder(WS, ['2026-12-01'])
    assert stale.read_stale_days(workspaces, WS) == {'2026-12-01'}
