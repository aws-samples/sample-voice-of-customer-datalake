"""Tests for `scripts/retention/rebuild_aggregates.py`, the absolute-value aggregate rebuild.

The central property is that the rebuild produces the SAME rows the live aggregator
would have produced for the same items, so these tests drive the real
`aggregator.handler.record_handler` over the fixtures into one moto table, run the
rebuild into another, and compare the two. Lives under `lambda/` so the default
`testpaths` runs it; the script is loaded by path because `scripts/` is not a package.
"""
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from aws_lambda_powertools.utilities.data_classes.dynamo_db_stream_event import DynamoDBRecord
from moto import mock_aws

from aggregator.test.aggregator_fixtures import stream_record as _record
from shared.data_version import BatchBump
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root, scoped_script

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'rebuild_aggregates.py'
_OLD = '2026-01-01T00:00:00+00:00'  # processed long before any test's "now"


@pytest.fixture(scope='module')
def rebuild():
    yield from scoped_script('rebuild_aggregates', _SCRIPT)


def _item(n: int, day: str, **fields: Any) -> dict[str, Any]:
    base = {
        'pk': f'SOURCE#{fields.get("source_platform", "webscraper")}', 'sk': f'FEEDBACK#{n}',
        'feedback_id': f'f{n}', 'date': day, 'processed_at': _OLD,
    }
    return {**base, **fields}


# Every dimension and every edge the aggregator's bucketing has: defaults for absent
# fields, an out-of-enum persona, an explicit-null-ish persona, urgent/non-urgent,
# key-safe and unsafe subcategories, zero / absent / negative scores, three dates.
ITEMS = [
    _item(1, '2026-02-11', source_platform='webscraper', category='delivery', sentiment_label='negative',
          sentiment_score=Decimal('-0.8'), urgency='high', persona_type='churn_risk', subcategory='late'),
    _item(2, '2026-02-11', source_platform='webscraper', category='delivery', sentiment_label='positive',
          sentiment_score=Decimal('0.6'), urgency='low', persona_type='advocate', subcategory='has space'),
    _item(3, '2026-02-11', source_platform='feedback_form', category='pricing', sentiment_label='neutral',
          sentiment_score=Decimal('0'), persona_type='loyal'),
    _item(4, '2026-02-12', source_platform='manual_import', category='pricing', sentiment_label='mixed',
          sentiment_score=Decimal('0.1'), urgency='high', persona_type='', subcategory='refunds'),
    _item(5, '2026-02-12'),  # every field absent: aggregator defaults apply
    _item(6, '2026-06-15', source_platform='webscraper', category='support', sentiment_label='negative',
          sentiment_score=Decimal('-0.25'), persona_type='prospect'),
]


@pytest.fixture
def tables() -> Iterator[dict[str, Any]]:
    """feedback + two aggregates tables (one the live aggregator writes, one the rebuild writes)."""
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        yield {
            'feedback': create_pk_sk_table('rb-feedback', resource),
            'live': create_pk_sk_table('rb-live-aggregates', resource),
            'rebuilt': create_pk_sk_table('rb-rebuilt-aggregates', resource),
        }


def _aggregate(table, records: list[DynamoDBRecord]) -> None:
    """Run the REAL aggregator over stream records, writing into `table`."""
    from aggregator import handler

    # A fresh batch counter: the marks these direct record_handler calls leave are never flushed into another test.
    # Every workspace is active (the aggregator's status check has its own tests).
    with patch.object(handler, 'aggregates_table', table), patch.object(handler, 'IDEMPOTENCY_TABLE', ''), \
            patch.object(handler, 'workspace_active', lambda _scope: True), \
            patch.object(handler, 'data_changed', BatchBump(handler.bump_data_version)):
        handler._known_earliest_date = None
        for record in records:
            handler.record_handler(record)
        handler._known_earliest_date = None


def _put_feedback(table, items: list[dict]) -> None:
    for item in items:
        table.put_item(Item=item)


def _rows(table, prefix: str = '') -> dict[tuple[str, str], dict[str, Any]]:
    """Every METRIC# counter row of one scope (`prefix`: '' the deployment's, `WS#{ws}#` a workspace's), reduced to
    the attributes the read paths use."""
    out = {}
    for row in table.scan()['Items']:
        pk = row['pk']
        if pk == f'{prefix}METRIC#meta' or not pk.startswith(f'{prefix}METRIC#'):
            continue
        out[(pk, row['sk'])] = {k: row[k] for k in ('count', 'sum', 'metric_type') if k in row}
    return out


WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


def _rebuilt_beside_live(rebuild, tables, stored: list[dict], counted: list[dict]):
    """``stored`` in voc-feedback and ``counted`` through the aggregator into the live table, then the rebuild, whose
    deployment-wide rows must equal the live ones; its plan."""
    _put_feedback(tables['feedback'], stored)
    _aggregate(tables['live'], [_record('INSERT', new=item) for item in counted])

    plan = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True)

    assert _rows(tables['rebuilt']) == _rows(tables['live'])
    return plan


def test_the_rebuild_matches_what_the_aggregator_produced_for_the_same_items(rebuild, tables):
    plan = _rebuilt_beside_live(rebuild, tables, ITEMS, ITEMS)

    expected = _rows(tables['live'])
    # Spot checks that the comparison is about something: every read family is present.
    assert expected[('METRIC#daily_total', '2026-02-11')]['count'] == 3
    assert expected[('METRIC#urgent', '2026-02-12')]['count'] == 1
    assert expected[('METRIC#daily_source#webscraper', '2026-02-11')]['metric_type'] == 'source'
    assert expected[('METRIC#persona#unknown', '2026-02-11')] == {'count': 1, 'metric_type': 'persona'}
    assert expected[('METRIC#daily_sentiment_avg', '2026-02-11')] == {'sum': Decimal('-0.2'), 'count': 2}
    assert ('METRIC#daily_subcategory#delivery#late', '2026-02-11') in expected
    # 8.00.00 (G226): the category and sentiment pair per source, rebuilt like every other family.
    assert expected[('METRIC#daily_source_category_sentiment#webscraper#delivery#negative', '2026-02-11')] == {'count': 1}
    # 8.00.00 (the owner's decision of 2026-12-27): the subcategory per source, a key-safe subcategory only (item 2's
    # 'has space' gets no row).
    assert {pk: values for (pk, day), values in expected.items()
            if day == '2026-02-11' and pk.startswith('METRIC#daily_source_subcategory#')} == {
        'METRIC#daily_source_subcategory#webscraper#delivery#late': {'count': 1}}
    assert rebuild.daily_total_sum(plan) == len(ITEMS)
    assert plan.conflicted == []
    meta = tables['rebuilt'].get_item(Key={'pk': 'METRIC#meta', 'sk': 'earliest_date'})['Item']
    assert meta['date'] == '2026-02-11'


def test_a_workspace_item_is_left_out_of_the_deployments_rebuild(rebuild, tables):
    """A workspace's items count in the workspace (docs/multi-workspace.md): the deployment's rebuild leaves them out
    of the deployment-wide METRIC# rows, as the stream does."""
    workspace = [{**item, 'pk': f"WS#{WS}#{item['pk']}"} for item in ITEMS[:3]]
    plan = _rebuilt_beside_live(rebuild, tables, ITEMS + workspace, ITEMS + workspace)

    assert _rows(tables['rebuilt'], f'WS#{WS}#') == {}
    assert rebuild.daily_total_sum(plan) == len(ITEMS)
    assert plan.workspace_items == len(workspace)
    assert any('MATCHES' in line for line in rebuild.summary_lines(plan, apply=True))
    assert '  workspace items (not counted): 3' in rebuild.summary_lines(plan, apply=True)


def test_a_moved_original_of_the_rekey_is_not_counted_twice(rebuild, tables):
    """(8.00.00, G22/G23) After the feedback re-key a review is stored twice: its copy, counted, and its moved original
    (``rekeyed_to``), whose stream records the aggregator skips: the rebuild leaves the original out the same way."""
    copies = [{**item, 'rekey_of': {'pk': 'SOURCE#Example Air', 'sk': item['sk']}} for item in ITEMS]
    originals = [{**item, 'pk': 'SOURCE#Example Air', 'rekeyed_to': {'pk': item['pk'], 'sk': item['sk']}}
                 for item in ITEMS]
    # counted: the items as the aggregator counted them before the re-key (the copy's and the original's writes move
    # nothing)
    plan = _rebuilt_beside_live(rebuild, tables, copies + originals, ITEMS)

    assert rebuild.daily_total_sum(plan) == len(ITEMS)
    assert plan.moved_originals == len(ITEMS)
    assert f'  moved originals (re-key):      {len(ITEMS)}' in rebuild.summary_lines(plan, apply=True)


def test_a_workspace_rebuild_matches_what_the_aggregator_produced_in_it(rebuild, tables):
    """`--workspace`: that workspace's counters (WS#{ws}#METRIC#…, its metric_type and watermark) from its items
    only; the deployment's and another workspace's items and rows are left alone."""
    mine = [{**item, 'pk': f"WS#{WS}#{item['pk']}"} for item in ITEMS]
    theirs = [{**item, 'pk': f"WS#{OTHER_WS}#{item['pk']}"} for item in ITEMS[:2]]
    unscoped = [{**ITEMS[0], 'pk': 'WS#garbage#SOURCE#web'}]
    _put_feedback(tables['feedback'], ITEMS + mine + theirs + unscoped)
    _aggregate(tables['live'], [_record('INSERT', new=item) for item in mine])

    plan = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True, scope=rebuild._workspace(WS))

    expected = _rows(tables['live'], f'WS#{WS}#')
    assert _rows(tables['rebuilt'], f'WS#{WS}#') == expected
    assert expected[(f'WS#{WS}#METRIC#daily_source#webscraper', '2026-02-11')]['metric_type'] == f'WS#{WS}#source'
    assert _rows(tables['rebuilt']) == {}  # no deployment row
    assert _rows(tables['rebuilt'], f'WS#{OTHER_WS}#') == {}
    assert (plan.workspace_items, plan.unscoped_items) == (len(ITEMS) + len(theirs), 1)
    assert rebuild.daily_total_sum(plan) == len(ITEMS)
    meta = tables['rebuilt'].get_item(Key={'pk': f'WS#{WS}#METRIC#meta', 'sk': 'earliest_date'})['Item']
    assert meta['date'] == '2026-02-11'
    lines = rebuild.summary_lines(plan, apply=True)
    assert f'  counters rebuilt:              {WS}' in lines
    assert any('MATCHES' in line for line in lines)

    again = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True, scope=rebuild._workspace(WS))
    assert sum(again.written.values()) == 0  # idempotent: the stored rows are read back under the workspace


def _counters_index(table, prefix: str) -> dict[tuple[str, str], str | None]:
    """Each stored counter row of one scope and the ``ws_counter`` it carries (P3-3's keys-only index: None, none)."""
    return {(row['pk'], row['sk']): row.get('ws_counter') for row in table.scan()['Items']
            if row['pk'].startswith(f'{prefix}METRIC#') and row['pk'] != f'{prefix}METRIC#meta'}


def test_a_workspace_rebuild_keeps_every_row_on_the_workspaces_counters_index(rebuild, tables):
    """voc-lead's 12-19 08:54 MUST-FIX (P3-3): a ``--workspace`` rebuild (after a cancelled delete, M3's counters)
    writes each row whole, so each one, a zeroed one included, names its workspace's counters partition as the
    aggregator does; else it falls off ``gsi2-by-workspace-counter`` and outlives the workspace's hard delete."""
    mine = [{**item, 'pk': f"WS#{WS}#{item['pk']}"} for item in ITEMS]
    _put_feedback(tables['feedback'], mine)
    stale = {'pk': f'WS#{WS}#METRIC#daily_category#gone', 'sk': '2026-02-11', 'count': 4, 'updated_at': _OLD,
             'ws_counter': f'WS#{WS}#COUNTERS'}
    tables['rebuilt'].put_item(Item=stale)

    plan = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True, scope=rebuild._workspace(WS))

    index = _counters_index(tables['rebuilt'], f'WS#{WS}#')
    assert plan.zeroed['METRIC#daily_category#*'] == 1
    assert len(index) == len(plan.targets)
    assert set(index.values()) == {f'WS#{WS}#COUNTERS'}


def test_a_stored_row_off_the_counters_index_is_rewritten_not_taken_as_unchanged(rebuild, tables):
    """A row written before 7.616.00 (or by an older rebuild) holds the right counts but no ``ws_counter``: the next
    ``--workspace`` rebuild writes it again, so a second run puts back what the first one missed."""
    mine = [{**item, 'pk': f"WS#{WS}#{item['pk']}"} for item in ITEMS]
    _put_feedback(tables['feedback'], mine)
    first = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True, scope=rebuild._workspace(WS))
    for row in tables['rebuilt'].scan()['Items']:
        if 'ws_counter' in row:
            tables['rebuilt'].put_item(Item={key: value for key, value in row.items() if key != 'ws_counter'})

    again = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True, scope=rebuild._workspace(WS))

    assert (sum(first.written.values()), sum(again.written.values())) == (len(first.targets), len(first.targets))
    assert set(_counters_index(tables['rebuilt'], f'WS#{WS}#').values()) == {f'WS#{WS}#COUNTERS'}


def test_the_deployments_rebuild_writes_the_deployments_counters_partition(rebuild, tables):
    """The deployment's own rows name no workspace, and (8.00.00, review cdk-01) the deployment's own partition of the
    counters index, ``COUNTERS``, as the aggregator writes them."""
    _put_feedback(tables['feedback'], ITEMS)

    rebuild.run(tables['feedback'], tables['rebuilt'], apply=True)

    assert set(_counters_index(tables['rebuilt'], '').values()) == {'COUNTERS'}


def test_the_workspace_option_refuses_what_is_not_a_workspace_id(rebuild):
    with pytest.raises(rebuild.argparse.ArgumentTypeError):
        rebuild._workspace('ws_not-an-id')


def test_rebuilt_rows_carry_no_ttl_and_overwrite_a_wrong_count(rebuild, tables):
    _put_feedback(tables['feedback'], ITEMS)
    tables['rebuilt'].put_item(Item={'pk': 'METRIC#daily_total', 'sk': '2026-02-11', 'count': 99,
                                     'ttl': 1, 'updated_at': _OLD})

    rebuild.run(tables['feedback'], tables['rebuilt'], apply=True)

    row = tables['rebuilt'].get_item(Key={'pk': 'METRIC#daily_total', 'sk': '2026-02-11'})['Item']
    assert row['count'] == 3
    assert all('ttl' not in item for item in tables['rebuilt'].scan()['Items'] if item['pk'] != 'METRIC#meta')


def test_the_dry_run_writes_nothing(rebuild, tables):
    _put_feedback(tables['feedback'], ITEMS)
    seeded = {'pk': 'METRIC#daily_category#gone', 'sk': '2026-02-11', 'count': 4, 'updated_at': _OLD}
    tables['rebuilt'].put_item(Item=seeded)

    plan = rebuild.run(tables['feedback'], tables['rebuilt'], apply=False)

    assert sum(plan.written.values()) > 0
    assert plan.zeroed['METRIC#daily_category#*'] == 1
    assert tables['rebuilt'].scan()['Items'] == [seeded]
    assert plan.watermark_written is False


def test_apply_is_idempotent(rebuild, tables):
    _put_feedback(tables['feedback'], ITEMS)
    first = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True)
    after_first = tables['rebuilt'].scan()['Items']

    second = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True)

    assert sum(first.written.values()) == len(first.targets)
    assert sum(second.written.values()) == 0
    assert sum(second.unchanged.values()) == len(first.targets)
    assert tables['rebuilt'].scan()['Items'] == after_first


def test_a_stale_bucket_is_zeroed_not_deleted(rebuild, tables):
    _put_feedback(tables['feedback'], ITEMS)
    table = tables['rebuilt']
    # A category that no longer has items on a rebuilt date, and an average row on a
    # rebuilt date whose items carry no score; plus a row on a date with no feedback.
    table.put_item(Item={'pk': 'METRIC#daily_category#gone', 'sk': '2026-02-11', 'count': 4, 'updated_at': _OLD})
    table.put_item(Item={'pk': 'METRIC#daily_source#old', 'sk': '2026-02-12', 'count': 2,
                         'metric_type': 'source', 'ttl': 5, 'updated_at': _OLD})
    table.put_item(Item={'pk': 'METRIC#daily_total', 'sk': '2025-12-31', 'count': 7, 'updated_at': _OLD})

    plan = rebuild.run(tables['feedback'], table, apply=True)

    gone = table.get_item(Key={'pk': 'METRIC#daily_category#gone', 'sk': '2026-02-11'})['Item']
    assert gone['count'] == 0
    old = table.get_item(Key={'pk': 'METRIC#daily_source#old', 'sk': '2026-02-12'})['Item']
    assert (old['count'], old['metric_type'], 'ttl' in old) == (0, 'source', False)
    untouched = table.get_item(Key={'pk': 'METRIC#daily_total', 'sk': '2025-12-31'})['Item']
    assert untouched['count'] == 7
    assert plan.untouched_existing_dates == {'2025-12-31'}
    assert sum(plan.zeroed.values()) == 2


def test_a_zeroed_average_row_holds_zero_sum_and_count(rebuild, tables):
    _put_feedback(tables['feedback'], [_item(1, '2026-03-01', sentiment_score=Decimal('0'))])
    tables['rebuilt'].put_item(Item={'pk': 'METRIC#daily_sentiment_avg', 'sk': '2026-03-01',
                                     'sum': Decimal('2.5'), 'count': 5, 'updated_at': _OLD})

    rebuild.run(tables['feedback'], tables['rebuilt'], apply=True)

    row = tables['rebuilt'].get_item(Key={'pk': 'METRIC#daily_sentiment_avg', 'sk': '2026-03-01'})['Item']
    assert (row['sum'], row['count']) == (0, 0)


def _persona_row(table, bucket: str, day: str, count: int) -> None:
    table.put_item(Item={'pk': f'METRIC#persona#{bucket}', 'sk': day, 'count': count,
                         'metric_type': 'persona', 'updated_at': _OLD})


def _count(table, bucket: str, day: str) -> int:
    return table.get_item(Key={'pk': f'METRIC#persona#{bucket}', 'sk': day})['Item']['count']


def test_a_persona_row_of_the_old_axis_is_zeroed_on_every_date(rebuild, tables):
    """8.00.00: no reversal brings down a row the pre-6.x `persona_name` derivation wrote, so the rebuild zeroes one
    on a rebuilt date and on a date with no feedback left alike; an archetype row on that date is left alone."""
    _put_feedback(tables['feedback'], ITEMS)
    table = tables['rebuilt']
    _persona_row(table, 'Unknown', '2026-02-11', 6000)
    _persona_row(table, 'Veronica Chen', '2025-12-31', 3)
    _persona_row(table, 'advocate', '2025-12-31', 4)

    plan = rebuild.run(tables['feedback'], table, apply=True)

    assert (_count(table, 'Unknown', '2026-02-11'), _count(table, 'Veronica Chen', '2025-12-31')) == (0, 0)
    assert _count(table, 'advocate', '2025-12-31') == 4
    assert plan.zeroed['METRIC#persona#*'] == 2


def test_the_window_bounds_the_dates_an_old_axis_row_is_zeroed_on(rebuild, tables):
    _put_feedback(tables['feedback'], ITEMS)
    table = tables['rebuilt']
    _persona_row(table, 'Unknown', '2025-12-31', 5)
    _persona_row(table, 'Unknown', '2026-03-01', 7)

    rebuild.run(tables['feedback'], table, apply=True, window=('2026-02-01', None))

    assert (_count(table, 'Unknown', '2025-12-31'), _count(table, 'Unknown', '2026-03-01')) == (5, 0)


def test_later_stream_events_on_top_of_a_rebuild_match_a_fresh_rebuild(rebuild, tables):
    """The safety argument: absolute rows plus the aggregator's later deltas stay correct."""
    _put_feedback(tables['feedback'], ITEMS)
    rebuild.run(tables['feedback'], tables['live'], apply=True)

    edited = {**ITEMS[0], 'category': 'pricing', 'sentiment_label': 'neutral', 'urgency': 'low'}
    arrival = _item(7, '2026-06-15', source_platform='feedback_form', category='support',
                    sentiment_label='positive', sentiment_score=Decimal('0.9'))
    _put_feedback(tables['feedback'], [edited, arrival])
    _aggregate(tables['live'], [_record('MODIFY', old=ITEMS[0], new=edited), _record('INSERT', new=arrival)])

    rebuild.run(tables['feedback'], tables['rebuilt'], apply=True)

    live, fresh = _rows(tables['live']), _rows(tables['rebuilt'])
    # The aggregator never deletes the bucket an edit emptied; it leaves it at 0,
    # exactly as the rebuild would zero it on a table that had it.
    assert {k: v for k, v in live.items() if v.get('count') != 0} == fresh
    assert live[('METRIC#urgent', '2026-02-11')]['count'] == 0


def test_a_row_the_aggregator_wrote_during_the_rebuild_is_not_overwritten(rebuild, tables):
    _put_feedback(tables['feedback'], ITEMS)
    future = (datetime.now(UTC) + timedelta(minutes=5)).isoformat()
    tables['rebuilt'].put_item(Item={'pk': 'METRIC#daily_total', 'sk': '2026-02-11', 'count': 4,
                                     'updated_at': future})

    plan = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True)

    assert plan.conflicted == [('METRIC#daily_total', '2026-02-11')]
    row = tables['rebuilt'].get_item(Key={'pk': 'METRIC#daily_total', 'sk': '2026-02-11'})['Item']
    assert row['count'] == 4


def test_apply_refuses_while_feedback_may_still_be_in_the_stream(rebuild, tables):
    recent = _item(9, '2026-06-15', processed_at=datetime.now(UTC).isoformat())
    _put_feedback(tables['feedback'], [*ITEMS, recent])

    with pytest.raises(rebuild.RecentFeedbackError):
        rebuild.run(tables['feedback'], tables['rebuilt'], apply=True)
    assert tables['rebuilt'].scan()['Items'] == []

    dry = rebuild.run(tables['feedback'], tables['rebuilt'], apply=False)
    assert dry.recent_items == 1
    forced = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True, allow_recent=True)
    assert rebuild.daily_total_sum(forced) == len(ITEMS) + 1


def test_a_row_stored_with_text_numbers_is_recounted_as_numbers(rebuild, tables):
    """(#600) A row a replay stored with its numbers as text (S) keeps them so; the recount still reads its score and
    its rating as numbers: the day's average gets the score and the rating profile counts it under its stars."""
    replayed = _item(9, '2026-03-01', source_platform='webscraper', category='delivery', sentiment_label='positive',
                     sentiment_score='0.8', rating='4')
    _put_feedback(tables['feedback'], [replayed])
    stored = tables['feedback'].get_item(Key={'pk': replayed['pk'], 'sk': replayed['sk']})['Item']
    assert (stored['sentiment_score'], stored['rating']) == ('0.8', '4')   # (S, as the replay stored them)

    rebuild.run(tables['feedback'], tables['rebuilt'], apply=True)

    rows = _rows(tables['rebuilt'])
    assert rows.get(('METRIC#daily_sentiment_avg', '2026-03-01')) == {'sum': Decimal('0.8'), 'count': 1}
    assert rows.get(('METRIC#daily_profile_rating#webscraper#4', '2026-03-01'), {}).get('count') == 1
    assert ('METRIC#daily_profile_rating#webscraper#none', '2026-03-01') not in rows


def test_undated_items_are_reported_and_a_window_limits_the_dates(rebuild, tables):
    undated = {k: v for k, v in _item(8, '').items() if k != 'date'}
    _put_feedback(tables['feedback'], [*ITEMS, undated])

    plan = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True, window=('2026-02-12', '2026-02-12'))

    assert plan.undated_items == 1
    assert plan.outside_window == 4
    assert plan.dates == {'2026-02-12'}
    assert {sk for _, sk in _rows(tables['rebuilt'])} == {'2026-02-12'}


def test_the_cli_dry_run_prints_a_per_dimension_summary(rebuild, tables, capsys, monkeypatch):
    _put_feedback(tables['feedback'], ITEMS)
    monkeypatch.setenv('AGGREGATES_TABLE', 'test-aggregates')

    code = rebuild.main(['--feedback-table', 'rb-feedback', '--aggregates-table', 'rb-rebuilt-aggregates',
                         '--region', 'us-east-1'])

    out = capsys.readouterr().out
    assert code == 0
    assert 'DRY RUN' in out
    assert 'sum of daily totals:           6 (MATCHES dated items)' in out
    assert 'METRIC#daily_category#*' in out
    assert tables['rebuilt'].scan()['Items'] == []


# 8.00.00: the day the per-source category counters are whole from (shared/source_counters_from.py).
SOURCE_COUNTERS_FROM = {'pk': 'METRIC#meta', 'sk': 'source_counters_from'}


def _source_counters_from(table, key: dict[str, str] = SOURCE_COUNTERS_FROM) -> str | None:
    item = table.get_item(Key=key).get('Item')
    return None if item is None else item['date']


def test_a_rebuild_to_the_newest_data_lowers_the_per_source_counters_start(rebuild, tables):
    """The aggregator recorded the day after its first count; a rebuild of every day makes them whole from the
    oldest rebuilt day, and a later run never moves it later."""
    _put_feedback(tables['feedback'], ITEMS)
    tables['rebuilt'].put_item(Item={**SOURCE_COUNTERS_FROM, 'date': '2026-12-28', 'updated_at': _OLD})

    plan = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True)

    assert (plan.source_counters_from, _source_counters_from(tables['rebuilt'])) == ('2026-02-11', '2026-02-11')
    assert '  per-source counters from:      2026-02-11 (lowered)' in rebuild.summary_lines(plan, apply=True)
    again = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True, window=('2026-02-12', None))
    assert (again.source_counters_from, _source_counters_from(tables['rebuilt'])) == (None, '2026-02-11')


def test_a_rebuild_from_a_day_records_that_day_even_with_no_row_yet(rebuild, tables):
    _put_feedback(tables['feedback'], ITEMS)

    plan = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True, window=('2026-02-01', None))

    assert (plan.source_counters_from, _source_counters_from(tables['rebuilt'])) == ('2026-02-01', '2026-02-01')


def test_a_window_that_stops_before_the_newest_data_or_a_dry_run_leaves_it(rebuild, tables):
    """Days after ``--to`` are not rebuilt, so a later start cannot move earlier; a dry run writes nothing."""
    _put_feedback(tables['feedback'], ITEMS)
    tables['rebuilt'].put_item(Item={**SOURCE_COUNTERS_FROM, 'date': '2026-12-28', 'updated_at': _OLD})

    windowed = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True, window=(None, '2026-02-12'))
    dry = rebuild.run(tables['feedback'], tables['rebuilt'], apply=False)

    assert (windowed.source_counters_from, dry.source_counters_from) == (None, None)
    assert _source_counters_from(tables['rebuilt']) == '2026-12-28'
    assert '  per-source counters from:      unchanged' in rebuild.summary_lines(dry, apply=False)


def test_a_workspace_rebuild_lowers_the_workspaces_own_start(rebuild, tables):
    workspace = [{**item, 'pk': f"WS#{WS}#{item['pk']}"} for item in ITEMS[:3]]
    _put_feedback(tables['feedback'], workspace)

    plan = rebuild.run(tables['feedback'], tables['rebuilt'], apply=True, scope=rebuild._workspace(WS))

    assert plan.source_counters_from == '2026-02-11'
    assert _source_counters_from(tables['rebuilt'], {'pk': f'WS#{WS}#METRIC#meta', 'sk': 'source_counters_from'}) \
        == '2026-02-11'
    assert _source_counters_from(tables['rebuilt']) is None
