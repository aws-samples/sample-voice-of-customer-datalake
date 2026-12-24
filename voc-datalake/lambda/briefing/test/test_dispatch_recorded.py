"""The brief dispatch's run, recorded for the migration (3h-M1 item 6, shared/scheduled_runs.py; docs/multi-workspace.md
"Quiescence"): the scheduled tick writes its running row in voc-aggregates before it reads the freeze, keeps it while
it dispatches and ends it after, whatever happened; a build from the queue records nothing. On moto."""
from __future__ import annotations

from unittest.mock import patch

import pytest

from briefing import handler
from shared.test.scheduled_run_support import (
    AGGREGATES,
    REQUEST_ID,
    Observed,
    lambda_context,
    moto_aggregates,
    run_rows,
    shown,
)

#: The real freeze read, taken before conftest.py's autouse stand-in replaces it for each test.
REAL_DEPLOYMENT_FROZEN = handler._deployment_frozen
SCHEDULE = {'source': 'aws.events', 'detail-type': 'Scheduled Event'}
ROW = f'briefing_dispatch#{REQUEST_ID}'


@pytest.fixture
def deployment(monkeypatch):
    """voc-aggregates and voc-workspaces on moto, the queue named; ``dispatch`` records the run rows it saw."""
    monkeypatch.setenv('WORKSPACES_TABLE', 'workspaces')
    monkeypatch.setenv('AGGREGATES_TABLE', AGGREGATES)
    monkeypatch.setenv('BRIEFING_QUEUE_URL', 'https://sqs.us-east-1.amazonaws.com/123456789012/voc-briefing')
    with moto_aggregates('workspaces') as (resource, aggregates):
        dispatched = Observed(aggregates, lambda: {'subscribers': 1, 'queued': 1})
        with patch.object(handler, 'get_dynamodb_resource', return_value=resource), \
                patch.object(handler, 'dispatch', side_effect=dispatched), patch.object(handler, 'get_sqs_client'):
            yield resource, aggregates, dispatched


def test_the_tick_is_recorded_live_while_it_dispatches(deployment):
    _resource, _aggregates, dispatched = deployment
    handler.lambda_handler(SCHEDULE, lambda_context())

    assert dispatched.seen == [[(ROW, False)]]


def test_the_ticks_row_is_ended_after_it(deployment):
    _resource, aggregates, _dispatched = deployment
    handler.lambda_handler(SCHEDULE, lambda_context())

    assert shown(run_rows(aggregates)) == [(ROW, True)]


def test_the_row_is_written_before_the_freeze_is_read(deployment, monkeypatch):
    """So a tick that reads "not frozen" just before M3's freeze lands is already visible to M3's wait."""
    _resource, aggregates, _dispatched = deployment
    read = Observed(aggregates, REAL_DEPLOYMENT_FROZEN)
    monkeypatch.setattr(handler, '_deployment_frozen', read)
    handler.lambda_handler(SCHEDULE, lambda_context())

    assert read.seen == [[(ROW, False)]]


def test_a_frozen_tick_ends_its_row_too(deployment, monkeypatch):
    resource, aggregates, dispatched = deployment
    monkeypatch.setattr(handler, '_deployment_frozen', REAL_DEPLOYMENT_FROZEN)
    resource.Table('workspaces').put_item(Item={'pk': 'MIGRATION#freeze', 'sk': 'freeze'})

    assert handler.lambda_handler(SCHEDULE, lambda_context())['skipped'] == 'deployment_frozen'
    assert (dispatched.seen, shown(run_rows(aggregates))) == ([], [(ROW, True)])


def test_a_failing_tick_ends_its_row_and_fails(deployment):
    _resource, aggregates, _dispatched = deployment
    with patch.object(handler, 'dispatch', side_effect=RuntimeError('the dispatch failed')), \
            pytest.raises(RuntimeError, match='dispatch failed'):
        handler.lambda_handler(SCHEDULE, lambda_context())

    assert shown(run_rows(aggregates)) == [(ROW, True)]


def test_a_build_from_the_queue_records_nothing(deployment):
    _resource, aggregates, _dispatched = deployment
    with patch.object(handler, 'consume', return_value={'batchItemFailures': []}):
        handler.lambda_handler({'Records': [{'eventSource': 'aws:sqs', 'body': '{}'}]}, lambda_context())

    assert run_rows(aggregates) == []


def test_without_the_aggregates_table_the_tick_fails_before_it_dispatches(deployment, monkeypatch):
    """Never a dispatch the migration cannot see: the tick fails and the next one tries again."""
    _resource, _aggregates, dispatched = deployment
    monkeypatch.delenv('AGGREGATES_TABLE')

    with pytest.raises(RuntimeError, match='AGGREGATES_TABLE'):
        handler.lambda_handler(SCHEDULE, lambda_context())
    assert dispatched.seen == []
