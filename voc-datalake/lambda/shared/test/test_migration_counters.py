"""(7.603.00) The opening's counters (scripts/workspaces/migration_counters.py): default's counters rebuilt from its
items in the run's hold, only once the aggregator's stream is drained, only when every metric's totals equal the
deployment's (both as their items give them, from one strongly consistent pass), the hold renewed during the pass; a
rebuild that matches what the live aggregator would have produced in default."""
from __future__ import annotations

import sys
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

import boto3
import pytest
from moto import mock_aws

from aggregator.test.aggregator_fixtures import stream_record as _record
from shared.test.migrate_scripts import answered
from shared.test.migration_cutover_test_support import RenewLog
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root
from shared.test.test_rebuild_aggregates_script import ITEMS, WS, _aggregate, _put_feedback, _rows

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_counters.py'
NOW = datetime(2026, 12, 15, 1, 0, tzinfo=UTC)


@pytest.fixture(scope='module')
def counters() -> Iterator[ModuleType]:
    loaded = {name for name in ('migration_counters', 'rebuild_aggregates', 'retention_tools', 'retention_common') if name in sys.modules}
    module = load_module_from_path('migration_counters', _SCRIPT)
    try:
        yield module
    finally:
        for name in ('migration_counters', 'rebuild_aggregates', 'retention_tools', 'retention_common'):
            if name not in loaded:
                sys.modules.pop(name, None)


@pytest.fixture
def tables() -> Iterator[dict[str, Any]]:
    """voc-feedback and two aggregates tables (one the live aggregator writes, one the step writes), as the rebuild's
    own tests have them."""
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        yield {'feedback': create_pk_sk_table('mc-feedback', resource),
               'live': create_pk_sk_table('mc-live-aggregates', resource),
               'rebuilt': create_pk_sk_table('mc-rebuilt-aggregates', resource)}


def _copies(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Default's copies of the deployment's items (M2's key rewrite: ``WS#{d}#`` before the partition)."""
    return [{**item, 'pk': f"WS#{WS}#{item['pk']}"} for item in items]


def _rebuild(counters: ModuleType, tables: dict[str, Any], **changed: Any) -> dict[str, Any]:
    options: dict[str, Any] = {'stream_drained': True, 'renew': lambda: True, 'now': lambda: NOW, **changed}
    return counters.rebuild_counters(tables['feedback'], tables['rebuilt'], WS, **options)


def test_with_the_stream_drained_defaults_counters_are_what_the_aggregator_would_have_written(counters, tables):
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    _aggregate(tables['live'], [_record('INSERT', new=item) for item in _copies(ITEMS)])
    answer = _rebuild(counters, tables)
    assert answer.get('status') == 'ready', answer
    assert _rows(tables['rebuilt'], f'WS#{WS}#') == _rows(tables['live'], f'WS#{WS}#')
    assert _rows(tables['rebuilt']) == {}   # the deployment's counters are never written
    assert (answer.get('summary') or {}).get('items') == len(ITEMS)
    assert (answer.get('summary') or {}).get('rows') == len(_rows(tables['live'], f'WS#{WS}#'))
    meta = tables['rebuilt'].get_item(Key={'pk': f'WS#{WS}#METRIC#meta', 'sk': 'earliest_date'}).get('Item') or {}
    assert meta.get('date') == min(item['date'] for item in ITEMS)   # default's earliest-date watermark too


def test_the_pass_reads_voc_feedback_strongly_consistent(counters, tables, monkeypatch):
    asked: list[dict[str, Any]] = []
    real = counters.scan_all

    def scan(table: Any, **kwargs: Any) -> Any:
        asked.append(kwargs)
        return real(table, **kwargs)

    monkeypatch.setattr(counters, 'scan_all', scan)
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    assert _rebuild(counters, tables).get('status') == 'ready'
    assert asked == [{'ConsistentRead': True}]


def test_a_row_the_aggregator_wrote_since_the_pass_began_refuses(counters, tables):
    """A real conditional put refused: default's daily total for a day stored with an ``updated_at`` after the pass
    began; that row kept as it was, no watermark written."""
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    late = {'pk': f'WS#{WS}#METRIC#daily_total', 'sk': ITEMS[0]['date'], 'count': 99,
            'updated_at': '2026-12-15T02:00:00+00:00'}   # after NOW (01:00): a write since the pass began
    tables['rebuilt'].put_item(Item=late)
    answer = _rebuild(counters, tables)
    assert (answer.get('status'), answer.get('reason'), answer.get('rows_conflicted')) == ('refused', 'counters_conflicted', 1)
    assert (tables['rebuilt'].get_item(Key={'pk': late['pk'], 'sk': late['sk']}).get('Item') or {}).get('count') == 99
    assert 'Item' not in tables['rebuilt'].get_item(Key={'pk': f'WS#{WS}#METRIC#meta', 'sk': 'earliest_date'})


def test_a_default_whose_totals_differ_from_the_deployments_refuses_and_writes_nothing(counters, tables):
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS[1:]))   # one item short
    answer = _rebuild(counters, tables)
    assert (answer.get('status'), answer.get('reason')) == ('refused', 'counters_differ')
    assert (answer.get('rows_differing') or 0) > 0
    assert 'METRIC#daily_total' in (answer.get('families') or ())
    assert _rows(tables['rebuilt'], f'WS#{WS}#') == {}


@pytest.mark.parametrize(('drained', 'reason'), [(False, 'stream_not_drained'), (None, 'iterator_age_unread')])
def test_a_stream_not_drained_or_not_read_refuses_before_any_read_or_write(counters, tables, drained, reason):
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    answer = _rebuild(counters, tables, stream_drained=drained)
    assert answer == {'status': 'refused', 'reason': reason}
    assert _rows(tables['rebuilt'], f'WS#{WS}#') == {}


def test_the_hold_is_renewed_during_the_pass_and_a_lost_hold_stops_it(counters, tables, monkeypatch):
    monkeypatch.setattr(counters, 'RENEW_EVERY', 2)
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    renewals: list[int] = []
    answer = _rebuild(counters, tables, renew=lambda: (renewals.append(1), True)[1])
    assert answer.get('status') == 'ready'
    # every two of: the pass's items, the stored rows read back (none yet) and the rows written; and once before each
    # Scan page of the two stored rows' reads, default's and the deployment's for the drift's note (one page each)
    rows = (answer.get('summary') or {}).get('rows')
    assert isinstance(rows, int)
    assert len(renewals) == (2 * len(ITEMS) + rows) // 2 + 2
    lost = _rebuild(counters, tables, renew=lambda: False)
    assert lost == {'status': 'refused', 'reason': 'lock_lost'}


def test_the_stream_reads_drained_only_when_every_point_is_under_the_bound_or_there_is_none(counters):
    assert counters.drained([0.0, 450.0, 29_999.0]) is True   # a caught-up stream's small per-batch ages
    assert counters.drained([]) is True   # an enabled mapping with nothing to read invokes nothing
    assert counters.drained([0.0, 30_000.0]) is False
    assert counters.drained(None) is None


class _Lambda:
    def __init__(self, answer: Any) -> None:
        self.answer, self.asked = answer, []

    def list_event_source_mappings(self, **request: Any) -> Any:
        self.asked.append(request)
        if isinstance(self.answer, Exception):
            raise self.answer
        return {'EventSourceMappings': self.answer}


@pytest.mark.parametrize(('mappings', 'live'), [
    ([{'State': 'Enabled', 'LastProcessingResult': 'OK'}], True),
    ([{'State': 'Enabled', 'LastProcessingResult': 'No records processed'}], True),
    ([{'State': 'Disabled', 'LastProcessingResult': 'OK'}], False),
    ([{'State': 'Enabled', 'LastProcessingResult': 'PROBLEM: Function call failed'}], False),
    ([{'State': 'Enabled'}, {'State': 'Updating'}], False),
    ([], False),
    (RuntimeError('denied'), None)], ids=['ok', 'idle', 'disabled', 'failing', 'one-updating', 'none', 'unread'])
def test_the_aggregators_stream_mappings_read_live_only_when_each_is_enabled_and_healthy(counters, mappings, live):
    client = _Lambda(mappings)
    assert counters.mappings_live(client, 'b-voc-aggregator') is live
    assert client.asked == [{'FunctionName': 'b-voc-aggregator'}]


def test_a_stream_mapping_not_live_refuses_before_any_read_or_write(counters, tables):
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    assert _rebuild(counters, tables, mappings=False) == {'status': 'refused', 'reason': 'stream_mapping_not_live'}
    assert _rebuild(counters, tables, mappings=None) == {'status': 'refused', 'reason': 'iterator_age_unread'}
    assert _rows(tables['rebuilt'], f'WS#{WS}#') == {}


class _CloudWatch:
    def __init__(self, answer: Any) -> None:
        self.answer, self.asked = answer, []

    def get_metric_data(self, **request: Any) -> Any:
        self.asked.append(request)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def test_iterator_age_is_the_aggregators_maximum_over_the_window_and_a_bad_answer_is_not_read(counters):
    complete = _CloudWatch({'MetricDataResults': [{'Id': 'age', 'StatusCode': 'Complete', 'Values': [0, 0]}]})
    assert counters.iterator_age_points(complete, 'b-voc-aggregator', NOW) == [0.0, 0.0]
    assert len(complete.asked) == 1, complete.asked
    request = complete.asked[0]
    stat = ((request.get('MetricDataQueries') or [{}])[0]).get('MetricStat') or {}
    metric = stat.get('Metric') or {}
    assert (metric.get('MetricName'), stat.get('Stat'), metric.get('Dimensions')) == (
        'IteratorAge', 'Maximum', [{'Name': 'FunctionName', 'Value': 'b-voc-aggregator'}])
    assert {'StartTime', 'EndTime'} <= set(request), request
    assert request['EndTime'] - request['StartTime'] == counters.AGE_WINDOW
    partial = _CloudWatch({'MetricDataResults': [{'Id': 'age', 'StatusCode': 'PartialData', 'Values': [0]}]})
    assert counters.iterator_age_points(partial, 'b-voc-aggregator', NOW) is None
    assert counters.iterator_age_points(_CloudWatch(RuntimeError('denied')), 'b-voc-aggregator', NOW) is None


def _function(logical: str, name: str) -> dict[str, str]:
    return {'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': logical, 'PhysicalResourceId': name}


def test_the_aggregator_is_the_one_function_of_its_construct(counters):
    one = [_function('AggregationProcessorA1B2', 'b-voc-aggregator'), _function('OtherFn', 'b-voc-other')]
    assert counters.aggregator_name(one) == 'b-voc-aggregator'
    assert counters.aggregator_name([_function('OtherFn', 'b-voc-other')]) is None
    assert counters.aggregator_name([*one, _function('AggregationProcessorC3', 'b-voc-two')]) is None


class _Aws:
    def __init__(self, cloudwatch: _CloudWatch, lambda_client: _Lambda) -> None:
        self.cloudwatch, self.lambda_client, self.clients = cloudwatch, lambda_client, []

    def client(self, name: str) -> Any:
        self.clients.append(name)
        return self.cloudwatch if name == 'cloudwatch' else self.lambda_client


_Held = RenewLog


def test_the_wired_step_reads_its_two_named_reads_alone_beside_the_tables_and_renews_as_the_runs_holder(
        counters, tables, monkeypatch):
    """The stream mappings and IteratorAge are the step's two new reads (TENETS.md tenet 6's row names them): no other
    client is asked."""
    monkeypatch.setattr(counters, 'RENEW_EVERY', 1)
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    aws = _Aws(_CloudWatch({'MetricDataResults': [{'Id': 'age', 'StatusCode': 'Complete', 'Values': []}]}),
               _Lambda([{'State': 'Enabled', 'LastProcessingResult': 'OK'}]))
    step = counters.counters_for(aws, [_function('AggregationProcessorA1', 'b-voc-aggregator')], tables['feedback'],
                                 tables['rebuilt'], 'migration-m3-run1', lambda: NOW)
    held = _Held()
    assert step(held, WS).get('status') == 'ready'
    assert aws.clients == ['lambda', 'cloudwatch']
    assert set(held.renewed) == {'migration-m3-run1'}
    unwired = counters.counters_for(aws, [], tables['feedback'], tables['rebuilt'], 'migration-m3-run1', lambda: NOW)
    assert unwired(held, WS) == {'status': 'refused', 'reason': 'aggregator_not_found'}   # (7.610.00, follow-up 12)


def test_no_aggregator_found_refuses_by_that_name_before_any_client_is_asked(counters, tables):
    """(7.610.00, the owner's follow-up 12) No function of the aggregator's construct among the stacks' is its own
    refusal: not ``iterator_age_unread``, as when the stream's age could not be read; nothing is read or asked."""
    aws = _Aws(_CloudWatch({'MetricDataResults': []}), _Lambda([]))
    step = counters.counters_for(aws, [_function('OtherFn', 'b-voc-other')], tables['feedback'], tables['rebuilt'],
                                 'migration-m3-run1', lambda: NOW)

    assert (step(_Held(), WS), aws.clients) == ({'status': 'refused', 'reason': 'aggregator_not_found'}, [])


def test_a_stored_row_of_default_the_items_no_longer_give_is_zeroed(counters, tables):
    """A counter row already under default on a rebuilt date (one the aggregator wrote before default was migrating,
    say) that its items do not give: written 0, as the rebuild does, never left counting."""
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    day = ITEMS[0]['date']
    tables['rebuilt'].put_item(Item={'pk': f'WS#{WS}#METRIC#daily_category#ghost', 'sk': day, 'count': 5,
                                     'updated_at': '2026-01-01T00:00:00+00:00'})
    answer = _rebuild(counters, tables)
    assert (answer.get('summary') or {}).get('rows_zeroed') == 1
    row = tables['rebuilt'].get_item(Key={'pk': f'WS#{WS}#METRIC#daily_category#ghost', 'sk': day}).get('Item') or {}
    assert row.get('count') == 0


def test_the_aggregators_import_time_environment_is_both_its_tables(counters, monkeypatch):
    import os
    # (set through monkeypatch first, so the values the step writes are put back after the test)
    monkeypatch.setenv('AGGREGATES_TABLE', 'before')
    monkeypatch.setenv('WORKSPACES_TABLE', 'before')
    counters.aggregator_environment(aggregates_table='b-voc-aggregates', workspaces_table='b-voc-workspaces')
    assert (os.environ['AGGREGATES_TABLE'], os.environ['WORKSPACES_TABLE']) == ('b-voc-aggregates', 'b-voc-workspaces')


def test_the_deployments_stored_rows_drifted_from_its_items_are_named_as_a_note_never_a_refusal(counters, tables):
    """voc-eval2's 23:52: the owner sees the deployment's drift before default opens on rebuilt counters."""
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    _aggregate(tables['rebuilt'], [_record('INSERT', new=item) for item in ITEMS])   # the deployment's own rows
    assert 'drift' not in _rebuild(counters, tables)   # its stored rows are its items': nothing to note
    day = ITEMS[0]['date']
    tables['rebuilt'].update_item(Key={'pk': 'METRIC#daily_total', 'sk': day}, UpdateExpression='SET #c = :n',
                                  ExpressionAttributeNames={'#c': 'count'}, ExpressionAttributeValues={':n': 99})
    answer = _rebuild(counters, tables)
    assert answer.get('status') == 'ready'   # a note, never a stop
    assert (answer.get('drift'), answer.get('drift_rows')) == (['daily_total'], 1)
    assert (tables['rebuilt'].get_item(Key={'pk': 'METRIC#daily_total', 'sk': day}).get('Item') or {}).get('count') == 99   # untouched
    tables['rebuilt'].delete_item(Key={'pk': 'METRIC#daily_total', 'sk': day})   # a row the stream never wrote
    assert _rebuild(counters, tables).get('drift') == ['daily_total']


def test_a_stored_row_on_a_date_no_item_counts_drifts_too(counters, tables):
    """A row left counting where the items give nothing (an erasure that missed its decrement, say)."""
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    _aggregate(tables['rebuilt'], [_record('INSERT', new=item) for item in ITEMS])
    tables['rebuilt'].put_item(Item={'pk': 'METRIC#daily_category#ghost', 'sk': '2025-01-01', 'count': 3})
    answer = _rebuild(counters, tables)
    assert (answer.get('status'), answer.get('drift'), answer.get('drift_rows')) == ('ready', ['daily_category'], 1)
    tables['rebuilt'].put_item(Item={'pk': 'METRIC#daily_category#ghost', 'sk': '2025-01-01', 'count': 0})
    assert 'drift' not in _rebuild(counters, tables)   # a zero is no drift


def test_a_hold_lost_during_the_drift_read_stops_lock_lost_never_unread(counters, tables, monkeypatch):
    """The note's read renews as the pass does: a hold lost there is the step's stop, not a note left unread."""
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    real = counters.rebuild.load_existing

    def losing(table: Any, plan: Any, each: Any = None, page: Any = None) -> None:
        if plan.scope is None:   # the deployment's: the note's read, its first page's renewal lost
            raise counters.LockLost
        real(table, plan, each, page)

    monkeypatch.setattr(counters.rebuild, 'load_existing', losing)
    assert _rebuild(counters, tables) == {'status': 'refused', 'reason': 'lock_lost'}


def test_a_stale_row_of_any_counter_attribute_drifts(counters, tables):
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    _aggregate(tables['rebuilt'], [_record('INSERT', new=item) for item in ITEMS])
    tables['rebuilt'].put_item(Item={'pk': 'METRIC#daily_source#ghost', 'sk': '2025-01-01', 'positive': 2,
                                     'updated_at': '2025-01-01T00:00:00+00:00'})
    assert _rebuild(counters, tables).get('drift') == ['daily_source']


def test_the_drift_read_runs_after_the_writes_and_a_fault_there_leaves_the_note_unread(counters, tables, monkeypatch):
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    real = counters.rebuild.load_existing

    def failing(table: Any, plan: Any, each: Any = None, page: Any = None) -> None:
        if plan.scope is None:   # the deployment's: the note's read
            raise RuntimeError('throttled')
        real(table, plan, each, page)

    monkeypatch.setattr(counters.rebuild, 'load_existing', failing)
    answer = answered(lambda: _rebuild(counters, tables), RuntimeError, "the drift read's fault")
    assert (answer.get('status'), answer.get('drift_unread')) == ('ready', True)
    assert _rows(tables['rebuilt'], f'WS#{WS}#') != {}   # default's rows written before it


def test_a_metric_familys_name_as_a_code(counters):
    assert counters.drift_code('METRIC#daily_source#*') == 'daily_source'
    assert counters.drift_code('METRIC#daily_total') == 'daily_total'


def test_a_stored_counter_the_items_do_not_give_drifts_on_a_counted_date_too(counters, tables):
    """The one rule's widening: on a date the items count, a stored row they give nothing for is zeroed
    (``{'count': 0}``), and its other counter attribute still drifts."""
    _put_feedback(tables['feedback'], ITEMS + _copies(ITEMS))
    _aggregate(tables['rebuilt'], [_record('INSERT', new=item) for item in ITEMS])
    tables['rebuilt'].put_item(Item={'pk': 'METRIC#daily_source#ghost', 'sk': ITEMS[0]['date'], 'positive': 2})
    assert _rebuild(counters, tables).get('drift') == ['daily_source']


def test_a_flag_is_no_counter_and_a_zero_is_no_drift(counters):
    """One rule for a stored row and an items' total: a bool (an int in Python) is never a counter, a 0 reads as none."""
    assert counters._counters({'pk': 'METRIC#daily_total', 'count': 0, 'rebuilt': True, 'positive': 2}) == {'positive': 2}


def test_the_rebuild_and_its_scan_are_scripts_retentions_own_through_the_typed_module(counters):
    """(7.603.00, voc-lead's 22:27) migration_counters.py takes scripts/retention/'s rebuild and Scan through
    retention_tools.py (typed for pyright without its configuration): the very modules, so a test replacing one of
    their functions replaces it for the rebuild."""
    retention = Path(_SCRIPT).resolve().parents[1] / 'retention'

    assert Path(counters.rebuild.__file__).resolve() == retention / 'rebuild_aggregates.py'
    assert counters.scan_all is getattr(sys.modules.get('retention_common'), 'scan_all', None)
    assert getattr(sys.modules.get('retention_tools'), 'rebuild', None) is counters.rebuild
