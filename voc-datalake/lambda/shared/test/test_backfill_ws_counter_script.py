"""Tests for `scripts/retention/backfill_ws_counter.py` (7.616.00, P3-3): a workspace's counter rows written before
7.616.00 get the `ws_counter` its delete lists them by, a deployment's and every other row stay as they are; a dry
run counts and writes nothing; a re-run sets nothing twice. On moto's voc-aggregates, with its two indexes, so the
backfilled rows are listed by the workspace counters index exactly as the delete reads it."""
import sys
from collections.abc import Iterator

import pytest
from moto import mock_aws

from shared.test.moto_tables import create_aggregates_table_with_metric_index
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'backfill_ws_counter.py'
WS, OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


@pytest.fixture(scope='module')
def backfill():
    module = load_module_from_path('backfill_ws_counter', _SCRIPT)
    try:
        yield module
    finally:
        sys.modules.pop(module.__name__, None)


@pytest.fixture
def aggregates() -> Iterator:
    with mock_aws():
        table = create_aggregates_table_with_metric_index('voc-aggregates')
        for item in (
            {'pk': f'WS#{WS}#METRIC#daily_subcategory#delivery#free_text', 'sk': '2026-12-01', 'count': 0},
            {'pk': f'WS#{WS}#METRIC#daily_category#retired', 'sk': '2026-12-02', 'count': 0},
            {'pk': f'WS#{OTHER}#METRIC#daily_total', 'sk': '2026-12-02', 'count': 3},
            # (already backfilled, or written by 7.616.00: left as it is)
            {'pk': f'WS#{WS}#METRIC#daily_total', 'sk': '2026-12-03', 'count': 1, 'ws_counter': f'WS#{WS}#COUNTERS'},
            # (the deployment's counter, and a workspace's other rows: never touched)
            {'pk': 'METRIC#daily_subcategory#delivery#free_text', 'sk': '2026-12-01', 'count': 2},
            {'pk': f'WS#{WS}#SETTINGS#categories', 'sk': 'config'},
            {'pk': f'WS#{WS}#SOURCE_RUN#web', 'sk': 'LAST'},
        ):
            table.put_item(Item=item)
        yield table


def _listed(table, ws: str) -> list[str]:
    """The pks the workspace counters index lists for ``ws``, as the delete's ``ws`` stage reads them."""
    return sorted(row['pk'] for row in table.query(
        IndexName='gsi2-by-workspace-counter', KeyConditionExpression='ws_counter = :c',
        ExpressionAttributeValues={':c': f'WS#{ws}#COUNTERS'})['Items'])


def test_a_dry_run_counts_the_rows_it_would_set_and_writes_nothing(backfill, aggregates):
    report = backfill.run(aggregates, apply=False)
    assert ((report.scanned, report.missing, report.updated), _listed(aggregates, WS)) == (
        (7, 3, 0), [f'WS#{WS}#METRIC#daily_total'])


def test_the_backfill_sets_each_workspaces_rows_and_no_other(backfill, aggregates):
    report = backfill.run(aggregates, apply=True)
    deployment = aggregates.get_item(Key={'pk': 'METRIC#daily_subcategory#delivery#free_text', 'sk': '2026-12-01'})
    settings = aggregates.get_item(Key={'pk': f'WS#{WS}#SETTINGS#categories', 'sk': 'config'})
    assert ((report.missing, report.updated, report.skipped), _listed(aggregates, WS), _listed(aggregates, OTHER),
            'ws_counter' in deployment['Item'], 'ws_counter' in settings['Item']) == (
        (3, 3, 0),
        [f'WS#{WS}#METRIC#daily_category#retired', f'WS#{WS}#METRIC#daily_subcategory#delivery#free_text',
         f'WS#{WS}#METRIC#daily_total'],
        [f'WS#{OTHER}#METRIC#daily_total'], False, False)


def test_a_second_run_sets_nothing(backfill, aggregates):
    backfill.run(aggregates, apply=True)
    again = backfill.run(aggregates, apply=True)
    assert (again.missing, again.updated) == (0, 0)


def test_a_row_set_between_the_scan_and_the_write_is_skipped_not_overwritten(backfill, aggregates, monkeypatch):
    """The write is conditional: a row the aggregator tagged meanwhile is left as it is, and counted skipped."""
    real = aggregates.update_item

    def raced(**kwargs):
        aggregates.put_item(Item={**kwargs['Key'], 'count': 9, 'ws_counter': 'set-meanwhile'})
        return real(**kwargs)

    monkeypatch.setattr(aggregates, 'update_item', raced)
    report = backfill.run(aggregates, apply=True)
    row = aggregates.get_item(Key={'pk': f'WS#{WS}#METRIC#daily_category#retired', 'sk': '2026-12-02'})['Item']
    assert ((report.updated, report.skipped), row['ws_counter']) == ((0, 3), 'set-meanwhile')


@pytest.mark.parametrize(('pk', 'value'), [
    (f'WS#{WS}#METRIC#daily_total', f'WS#{WS}#COUNTERS'),
    ('METRIC#daily_total', None),
    (f'WS#{WS}#SETTINGS#categories', None),
    (f'WS#{WS}#METRIC#', None),
    (7, None),
], ids=['workspace-counter', 'deployment', 'workspace-other', 'no-name', 'not-text'])
def test_only_a_workspace_counter_partition_names_its_workspace(backfill, pk, value):
    assert backfill.counter_partition(pk) == value
