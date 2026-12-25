"""The memory scanner's and memory retention's scheduled runs, recorded for the migration (3h-M1 item 6,
shared/scheduled_runs.py; docs/multi-workspace.md "Quiescence"): each writes its running row in voc-aggregates before
it reads the freeze, keeps it while it works and ends it after, whatever happened; the scanner's direct enqueue
records nothing. On moto."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from memory.retention import handler as retention
from memory.scanner import handler as scanner
from shared.test.scheduled_run_support import (
    AGGREGATES,
    REQUEST_ID,
    Observed,
    lambda_context,
    moto_aggregates,
    run_rows,
    shown,
)

SCAN = {'scanned': 0, 'enqueued': 0}
SWEEP = {'checked': 0, 'expired': 0, 'decayed': 0}


@pytest.fixture
def scanning():
    """voc-aggregates on moto, named as the scanner reads it; ``scan_and_enqueue`` records the run rows it saw."""
    with moto_aggregates() as (resource, aggregates):
        scan = Observed(aggregates, lambda: SCAN)
        with patch.object(scanner, 'AGGREGATES_TABLE', AGGREGATES), \
                patch.object(scanner, 'get_dynamodb_resource', return_value=resource), \
                patch.object(scanner, 'scan_and_enqueue', side_effect=scan):
            yield aggregates, scan


@pytest.fixture
def sweeping():
    """voc-aggregates on moto, named as retention reads it; ``sweep`` records the run rows it saw."""
    with moto_aggregates() as (resource, aggregates):
        swept = Observed(aggregates, lambda: SWEEP)
        with patch.object(retention, 'AGGREGATES_TABLE', AGGREGATES), \
                patch.object(retention, 'get_dynamodb_resource', return_value=resource), \
                patch.object(retention.store, 'get_memory_table', return_value=MagicMock()), \
                patch.object(retention, 'sweep', side_effect=swept):
            yield aggregates, swept


def test_the_scan_is_recorded_live_while_it_runs_and_ended_after(scanning):
    aggregates, scan = scanning
    assert scanner.lambda_handler({'source': 'aws.events'}, lambda_context()) == SCAN

    assert (scan.seen, shown(run_rows(aggregates))) == (
        [[(f'memory_scanner#{REQUEST_ID}', False)]], [(f'memory_scanner#{REQUEST_ID}', True)])


def test_a_failing_scan_ends_its_row_and_fails(scanning):
    aggregates, _scan = scanning
    with patch.object(scanner, 'scan_and_enqueue', side_effect=RuntimeError('the scan failed')), \
            pytest.raises(RuntimeError, match='scan failed'):
        scanner.lambda_handler({'source': 'aws.events'}, lambda_context())

    assert shown(run_rows(aggregates)) == [(f'memory_scanner#{REQUEST_ID}', True)]


def test_a_direct_enqueue_records_nothing(scanning):
    aggregates, _scan = scanning
    with patch.object(scanner, 'enqueue_direct', return_value={'enqueued': 1}):
        scanner.lambda_handler({'kind': next(iter(scanner.DIRECT_KINDS)), 'ref': 'r', 'text': 't'}, lambda_context())

    assert run_rows(aggregates) == []


def test_without_the_aggregates_table_the_scan_fails_before_it_runs(scanning):
    _aggregates, scan = scanning
    with patch.object(scanner, 'AGGREGATES_TABLE', ''), pytest.raises(RuntimeError, match='AGGREGATES_TABLE'):
        scanner.lambda_handler({'source': 'aws.events'}, lambda_context())

    assert scan.seen == []


def test_the_sweep_is_recorded_live_while_it_runs_and_ended_after(sweeping):
    aggregates, swept = sweeping
    assert retention.lambda_handler({}, lambda_context()) == SWEEP

    assert (swept.seen, shown(run_rows(aggregates))) == (
        [[(f'memory_retention#{REQUEST_ID}', False)]], [(f'memory_retention#{REQUEST_ID}', True)])


def test_a_failing_sweep_ends_its_row_and_fails(sweeping):
    aggregates, _swept = sweeping
    with patch.object(retention, 'sweep', side_effect=RuntimeError('the sweep failed')), \
            pytest.raises(RuntimeError, match='sweep failed'):
        retention.lambda_handler({}, lambda_context())

    assert shown(run_rows(aggregates)) == [(f'memory_retention#{REQUEST_ID}', True)]


def test_without_the_aggregates_table_the_sweep_fails_before_it_runs(sweeping):
    _aggregates, swept = sweeping
    with patch.object(retention, 'AGGREGATES_TABLE', ''), pytest.raises(RuntimeError, match='AGGREGATES_TABLE'):
        retention.lambda_handler({}, lambda_context())

    assert swept.seen == []
