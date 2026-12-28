"""(8.00.00, G114) A stream record the aggregator skips for a workspace that is not active records the day it would
have counted under on the workspace's stale counter days (shared/stale_counter_days.py, ``WSDELETE`` / ``{ws}#STALE``),
so the rebuild after a cancelled delete recounts exactly those days (jobs/aggregates_check/after_cancel.py). With the
real status check and a real recorder, which conftest.py otherwise stands in for."""
from __future__ import annotations

from unittest.mock import patch

import boto3
import pytest
from aws_lambda_powertools.utilities.batch.exceptions import BatchProcessingError
from botocore.exceptions import ClientError
from moto import mock_aws

from aggregator import handler
from aggregator.test.test_removal_run import _item, _raw, _rows
from aggregator.test.test_workspace_records import _apply, _in_workspace
from shared.stale_counter_days import StaleDayRecorder, read_stale_days, stale_days_key
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceStatusCheck

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


@pytest.fixture
def tables(monkeypatch):
    """voc-aggregates, and voc-workspaces with ``WS`` deleting and ``OTHER`` active, the real check and recorder."""
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        aggregates = create_pk_sk_table('agg-stale', resource)
        workspaces = create_pk_sk_table('workspaces-stale', resource)
        workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'status': 'deleting'})
        workspaces.put_item(Item={'pk': f'WS#{OTHER}', 'sk': 'META', 'status': 'active'})
        monkeypatch.setattr(handler, 'workspace_active', WorkspaceStatusCheck(workspaces))
        monkeypatch.setattr(handler, 'note_stale_days', StaleDayRecorder(workspaces))
        yield aggregates, workspaces


def test_each_skipped_records_day_is_recorded_in_a_coalesced_batch(tables):
    aggregates, workspaces = tables
    first, second = _item(1, date='2026-12-01'), _item(2, date='2026-12-03')
    records = [_raw('INSERT', 1, new=_in_workspace(first, WS)), _raw('INSERT', 2, new=_in_workspace(second, WS))]

    response, names = _apply(aggregates, records)

    assert response == {'batchItemFailures': []}
    assert _rows(aggregates) == []
    assert names.count(handler.INACTIVE_WORKSPACE_METRIC) == 2
    assert read_stale_days(workspaces, WS) == {'2026-12-01', '2026-12-03'}


def test_a_modify_records_both_images_days_and_a_remove_its_old_images(tables):
    aggregates, workspaces = tables
    before, after = _item(1, date='2026-11-30'), _item(1, date='2026-12-02')
    gone = _item(2, date='2026-12-05')
    records = [_raw('MODIFY', 1, new=_in_workspace(after, WS), old=_in_workspace(before, WS)),
               _raw('REMOVE', 2, old=_in_workspace(gone, WS))]

    _apply(aggregates, records, coalesce=False)

    assert read_stale_days(workspaces, WS) == {'2026-11-30', '2026-12-02', '2026-12-05'}


def test_an_active_workspaces_records_record_nothing(tables):
    aggregates, workspaces = tables

    _apply(aggregates, [_raw('INSERT', 1, new=_in_workspace(_item(1, date='2026-12-01'), OTHER))])

    assert workspaces.get_item(Key=stale_days_key(OTHER)).get('Item') is None
    assert workspaces.get_item(Key=stale_days_key(WS)).get('Item') is None
    assert {row['pk'].split('#METRIC#')[0] for row in _rows(aggregates)} == {f'WS#{OTHER}'}


def test_a_container_writes_a_day_once_for_a_burst_of_records(tables):
    aggregates, workspaces = tables
    records = [_raw('REMOVE', n, old=_in_workspace(_item(n, date='2026-12-01'), WS)) for n in range(1, 6)]

    with patch.object(workspaces, 'update_item', wraps=workspaces.update_item) as update:
        _apply(aggregates, records)

    assert update.call_count == 1
    assert read_stale_days(workspaces, WS) == {'2026-12-01'}


def _throttled() -> ClientError:
    """The stale-day write refused, as DynamoDB throttles it."""
    return ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'UpdateItem')


def test_a_failed_write_fails_the_record_so_the_stream_retries_it(tables):
    aggregates, workspaces = tables
    throttled = _throttled()
    record = _raw('INSERT', 1, new=_in_workspace(_item(1, date='2026-12-01'), WS))

    # A batch whose every record failed is raised, for the stream to redeliver it (Powertools'
    # raise_on_entire_batch_failure, as the handler's own test of a wholly failed batch pins).
    with patch.object(workspaces, 'update_item', side_effect=throttled), \
            pytest.raises(BatchProcessingError, match='ProvisionedThroughputExceededException'):
        _apply(aggregates, [record])

    # The retry writes it: the failed day was never remembered.
    assert _apply(aggregates, [record])[0] == {'batchItemFailures': []}
    assert read_stale_days(workspaces, WS) == {'2026-12-01'}


def test_a_failed_write_fails_only_its_own_record_in_a_batch(tables):
    aggregates, workspaces = tables
    throttled = _throttled()
    skipped = _raw('INSERT', 1, new=_in_workspace(_item(1, date='2026-12-01'), WS))
    counted = _raw('INSERT', 2, new=_in_workspace(_item(2, date='2026-12-01'), OTHER))

    with patch.object(workspaces, 'update_item', side_effect=throttled):
        response, _names = _apply(aggregates, [skipped, counted])

    assert response == {'batchItemFailures': [{'itemIdentifier': '1001'}]}
    assert {row['pk'].split('#METRIC#')[0] for row in _rows(aggregates)} == {f'WS#{OTHER}'}
