"""Tests for `scripts/retention/backfill_review_dates.py` (8.00.00): feedback stored before the review-date index gets
its `gsi6pk` / `gsi6sk` as the processor writes them, scope by scope, then each scope its mark; a dry run counts and
writes nothing; a re-run sets nothing twice; no other attribute or row is touched. On moto, with the keys-only
`gsi6-by-review-date`, so a backfilled review is listed exactly as a review-date reader reads it."""
from collections.abc import Iterator

import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

from shared import review_date_index
from shared.test.moto_tables import create_pk_sk_table, gsi
from shared.test.repo_paths import repo_root, scoped_script
from shared.ws_repo import WorkspaceScope

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'backfill_review_dates.py'
WS, OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


@pytest.fixture(scope='module')
def backfill():
    yield from scoped_script('backfill_review_dates', _SCRIPT)


def _review(pk: str, feedback_id: str, **extra) -> dict:
    return {'pk': pk, 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id, 'date': '2026-12-10',
            'processed_at': '2026-12-10T10:00:00+00:00', 'source_created_at': '2026-11-02T08:00:00Z',
            'original_text': 'Late again', **extra}


@pytest.fixture
def tables() -> Iterator[tuple]:
    with mock_aws():
        feedback = create_pk_sk_table(
            'voc-feedback', index=gsi('gsi6-by-review-date', 'gsi6pk', 'gsi6sk',
                                      projection={'ProjectionType': 'KEYS_ONLY'}),
            index_attributes=('gsi6pk', 'gsi6sk'))
        aggregates = create_pk_sk_table('voc-aggregates')
        for item in (
            _review('SOURCE#web', 'd1'),
            _review(f'WS#{WS}#SOURCE#web', 'w1'),
            _review(f'WS#{OTHER}#SOURCE#app', 'o1', source_created_at='unavailable'),
            # keyed by the 8.00.00 processor already: left as it is
            _review('SOURCE#web', 'd2', gsi6pk='RDATE#2026-12-09', gsi6sk='2026-12-09T08:00:00Z#d2'),
            # no processing day: no key can be computed
            {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#d3', 'feedback_id': 'd3'},
            # (8.00.00) an original the feedback re-key moved: its copy holds the index keys, never it
            _review('SOURCE#Example Air', 'd4', rekeyed_to={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#d4'}),
            # not a feedback item: never touched
            {'pk': 'AUDIT#tombstone#web', 'sk': 'd9', 'date': '2026-12-10', 'feedback_id': 'd9'},
            {'pk': 'SOURCE#web', 'sk': 'LEGACY#x', 'date': '2026-12-10', 'feedback_id': 'x'},
        ):
            feedback.put_item(Item=item)
        yield feedback, aggregates


def _listed(feedback, partition: str) -> list[str]:
    return sorted(row['sk'] for row in feedback.query(
        IndexName='gsi6-by-review-date', KeyConditionExpression=Key('gsi6pk').eq(partition))['Items'])


def _mark(aggregates, pk: str) -> dict | None:
    return aggregates.get_item(Key={'pk': pk, 'sk': 'MARK'}).get('Item')


def _marked(aggregates, pk: str) -> dict:
    """The scope's mark, which the run wrote."""
    mark = _mark(aggregates, pk)
    assert mark is not None, pk
    return mark


def test_a_dry_run_counts_and_writes_nothing(backfill, tables):
    feedback, aggregates = tables
    report = backfill.run(feedback, aggregates, apply=False)
    counts = {name: (count.scanned, count.missing, count.updated, count.unkeyed)
              for name, count in report.scopes.items()}
    # (the moved original d4 scanned, never counted missing)
    assert counts == {'deployment': (4, 1, 0, 1), WS: (1, 1, 0, 0), OTHER: (1, 1, 0, 0)}
    assert _listed(feedback, 'RDATE#2026-11-02') == []
    assert aggregates.scan()['Items'] == []


def test_the_backfill_keys_every_scope_as_the_processor_would_and_marks_them(backfill, tables):
    feedback, aggregates = tables
    report = backfill.run(feedback, aggregates, apply=True)
    assert _listed(feedback, 'RDATE#2026-11-02') == ['FEEDBACK#d1']
    # (8.00.00) a moved original keeps no index key: its copy is the one listed
    assert 'gsi6pk' not in feedback.get_item(Key={'pk': 'SOURCE#Example Air', 'sk': 'FEEDBACK#d4'})['Item']
    assert _listed(feedback, f'WS#{WS}#RDATE#2026-11-02') == ['FEEDBACK#w1']
    # a source date that is no date: the processing day, as the review basis reads it
    assert _listed(feedback, f'WS#{OTHER}#RDATE#2026-12-10') == ['FEEDBACK#o1']
    d1 = feedback.get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#d1'})['Item']
    assert d1 == {**_review('SOURCE#web', 'd1'),
                  **review_date_index.item_index_keys(_review('SOURCE#web', 'd1'), None)}
    assert sorted(report.marked) == sorted(['deployment', WS, OTHER])
    assert _marked(aggregates, 'REVIEW_INDEX')['all_scopes'] is True
    assert _marked(aggregates, f'WS#{WS}#REVIEW_INDEX')['all_scopes'] is False


def test_rows_that_are_no_feedback_item_and_keyed_items_are_left_alone(backfill, tables):
    feedback, aggregates = tables
    backfill.run(feedback, aggregates, apply=True)
    assert 'gsi6pk' not in feedback.get_item(Key={'pk': 'AUDIT#tombstone#web', 'sk': 'd9'})['Item']
    assert 'gsi6pk' not in feedback.get_item(Key={'pk': 'SOURCE#web', 'sk': 'LEGACY#x'})['Item']
    assert 'gsi6pk' not in feedback.get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#d3'})['Item']
    assert feedback.get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#d2'})['Item']['gsi6pk'] == 'RDATE#2026-12-09'


def test_a_second_run_sets_nothing_and_keeps_the_marks(backfill, tables):
    feedback, aggregates = tables
    backfill.run(feedback, aggregates, apply=True)
    again = backfill.run(feedback, aggregates, apply=True)
    assert sum(count.updated for count in again.scopes.values()) == 0
    assert sorted(again.kept) == sorted(['deployment', WS, OTHER])


def test_one_scope_is_backfilled_and_marked_alone(backfill, tables):
    feedback, aggregates = tables
    report = backfill.run(feedback, aggregates, apply=True, only=WS)
    assert (list(report.scopes), report.marked) == ([WS], [WS])
    assert _listed(feedback, 'RDATE#2026-11-02') == []
    assert _mark(aggregates, 'REVIEW_INDEX') is None
    assert _marked(aggregates, f'WS#{WS}#REVIEW_INDEX')['all_scopes'] is False


def test_the_deployments_own_run_does_not_ready_its_workspaces_but_a_full_run_adds_it(backfill, tables):
    feedback, aggregates = tables
    backfill.run(feedback, aggregates, apply=True, only='deployment')
    assert _marked(aggregates, 'REVIEW_INDEX')['all_scopes'] is False
    assert review_date_index.index_ready(WorkspaceScope(WS), table=aggregates) is False
    review_date_index._ready.clear()
    backfill.run(feedback, aggregates, apply=True)
    assert _marked(aggregates, 'REVIEW_INDEX')['all_scopes'] is True
    assert review_date_index.index_ready(WorkspaceScope(WS), table=aggregates) is True


def test_an_item_keyed_between_the_scan_and_the_write_is_skipped_not_overwritten(backfill, tables, monkeypatch):
    feedback, aggregates = tables
    real = feedback.update_item

    def raced(**kwargs):
        real(Key=kwargs['Key'], UpdateExpression='SET gsi6pk = :p, gsi6sk = :s',
             ExpressionAttributeValues={':p': 'RDATE#2026-12-01', ':s': 'set-meanwhile'})
        return real(**kwargs)

    monkeypatch.setattr(feedback, 'update_item', raced)
    report = backfill.run(feedback, aggregates, apply=True, only='deployment')
    item = feedback.get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#d1'})['Item']
    assert ((report.scopes['deployment'].updated, report.scopes['deployment'].skipped), item['gsi6sk']) == (
        (0, 1), 'set-meanwhile')


def test_a_malformed_workspace_id_is_refused_before_anything_is_read(backfill, tables):
    feedback, aggregates = tables
    with pytest.raises(ValueError, match=r'^not a workspace id$'):
        backfill.run(feedback, aggregates, apply=True, only='ws_nope')


@pytest.mark.parametrize(('pk', 'expected'), [
    ('SOURCE#web', (True, None)),
    (f'WS#{WS}#SOURCE#web', (True, WorkspaceScope(WS))),
    (f'WS#{WS}#METRIC#x', (False, None)),
    ('AUDIT#tombstone#web', (False, None)),
    (None, (False, None)),
])
def test_only_a_source_partition_is_a_feedback_items(backfill, pk, expected):
    assert backfill.item_scope(pk) == expected
