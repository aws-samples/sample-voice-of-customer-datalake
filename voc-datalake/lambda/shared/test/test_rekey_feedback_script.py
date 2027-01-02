"""Tests for `scripts/retention/rekey_feedback.py` (8.00.00, G22/G23): every stored item under an old brand key gets a
copy at `SOURCE#<source_platform>` (a workspace's `WS#<ws>#SOURCE#…`), the copy taking its index keys; the original
keeps every other attribute and names its copy; a dry run writes nothing; a re-run copies nothing twice; a collision
or a change between the read and the write leaves the scope unmarked; nothing is ever deleted. On moto, with
gsi1-by-date and gsi4-by-feedback-id, so "no index lists a review twice" is read as a reader reads it."""
from collections.abc import Iterator

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

from shared.feedback_rekey import REKEY_OF, REKEYED_TO, is_rekey_write
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root, scoped_script

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'rekey_feedback.py'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
_INDEXES = (('gsi1-by-date', 'gsi1pk', 'gsi1sk'), ('gsi4-by-feedback-id', 'gsi4pk', None))


@pytest.fixture(scope='module')
def rekey():
    yield from scoped_script('rekey_feedback', _SCRIPT)


def _review(pk: str, feedback_id: str, source: str = 'webscraper', **extra) -> dict:
    prefix = pk[:pk.index('SOURCE#')]
    return {'pk': pk, 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id, 'source_platform': source,
            'brand_name': 'Example Air', 'date': '2026-12-10', 'original_text': 'Late again',
            'gsi1pk': f'{prefix}DATE#2026-12-10', 'gsi1sk': f'2026-12-10T10:00:00#{feedback_id}',
            'gsi4pk': f'{prefix}FEEDBACK#{feedback_id}', 'category': 'delivery', **extra}


def _feedback_table():
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    indexes = []
    attributes = {'pk', 'sk'}
    for name, hash_key, range_key in _INDEXES:
        schema = [{'AttributeName': hash_key, 'KeyType': 'HASH'}]
        attributes.add(hash_key)
        if range_key:
            schema.append({'AttributeName': range_key, 'KeyType': 'RANGE'})
            attributes.add(range_key)
        indexes.append({'IndexName': name, 'KeySchema': schema, 'Projection': {'ProjectionType': 'ALL'}})
    return resource.create_table(
        TableName='voc-feedback', BillingMode='PAY_PER_REQUEST', GlobalSecondaryIndexes=indexes,
        KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': name, 'AttributeType': 'S'} for name in sorted(attributes)])


@pytest.fixture
def tables() -> Iterator[tuple]:
    with mock_aws():
        feedback = _feedback_table()
        aggregates = create_pk_sk_table('voc-aggregates')
        for item in (
            _review('SOURCE#Example Air', 'd1'),
            _review(f'WS#{WS}#SOURCE#Example Air', 'w1', source='app_reviews_ios'),
            # stored without a brand: at its new key already
            _review('SOURCE#manual_import', 'd2', source='manual_import'),
            # not a feedback item: never touched
            {'pk': 'AUDIT#tombstone#webscraper', 'sk': 'd9', 'feedback_id': 'd9'},
        ):
            feedback.put_item(Item=item)
        yield feedback, aggregates


def _get(feedback, pk: str, sk: str) -> dict | None:
    return feedback.get_item(Key={'pk': pk, 'sk': sk}).get('Item')


def _stored(table, pk: str, sk: str) -> dict:
    """The item at ``pk`` / ``sk``, which the test expects to be there."""
    item = _get(table, pk, sk)
    assert item is not None, f'no item at {pk} / {sk}'
    return item


def _listed(feedback, index: str, attribute: str, value: str) -> list[str]:
    rows = feedback.query(IndexName=index, KeyConditionExpression=Key(attribute).eq(value))['Items']
    return sorted(row['pk'] for row in rows)


def test_a_dry_run_counts_and_writes_nothing(rekey, tables):
    feedback, aggregates = tables
    before = sorted((row['pk'], row['sk']) for row in feedback.scan()['Items'])
    report = rekey.run(feedback, aggregates, apply=False)
    counts = {name: (count.scanned, count.in_place, count.to_copy, count.copied)
              for name, count in report.scopes.items()}
    assert counts == {'deployment': (2, 1, 1, 0), WS: (1, 0, 1, 0)}
    assert sorted((row['pk'], row['sk']) for row in feedback.scan()['Items']) == before
    assert aggregates.scan()['Items'] == []


def test_apply_copies_each_item_to_its_source_key_and_moves_its_index_keys(rekey, tables):
    feedback, aggregates = tables
    original_before = _stored(feedback, 'SOURCE#Example Air', 'FEEDBACK#d1')
    report = rekey.run(feedback, aggregates, apply=True)
    assert report.marked == ['deployment', WS]

    copy = _get(feedback, 'SOURCE#webscraper', 'FEEDBACK#d1')
    assert copy is not None
    assert copy[REKEY_OF] == {'pk': 'SOURCE#Example Air', 'sk': 'FEEDBACK#d1'}
    # every attribute of the original, at its new key
    assert {name: value for name, value in copy.items() if name not in ('pk', REKEY_OF, 'rekeyed_at')} \
        == {name: value for name, value in original_before.items() if name != 'pk'}

    original = _stored(feedback, 'SOURCE#Example Air', 'FEEDBACK#d1')
    assert original[REKEYED_TO] == {'pk': 'SOURCE#webscraper', 'sk': 'FEEDBACK#d1'}
    assert not {'gsi1pk', 'gsi1sk', 'gsi4pk'} & set(original)
    # every other attribute kept: nothing deleted
    assert {name: value for name, value in original.items() if name not in (REKEYED_TO, 'rekeyed_at')} \
        == {name: value for name, value in original_before.items() if not name.startswith('gsi')}

    # no index lists a review twice
    assert _listed(feedback, 'gsi4-by-feedback-id', 'gsi4pk', 'FEEDBACK#d1') == ['SOURCE#webscraper']
    assert _listed(feedback, 'gsi1-by-date', 'gsi1pk', 'DATE#2026-12-10') == ['SOURCE#manual_import',
                                                                              'SOURCE#webscraper']
    ws_copy = _get(feedback, f'WS#{WS}#SOURCE#app_reviews_ios', 'FEEDBACK#w1')
    assert ws_copy is not None
    assert ws_copy['gsi4pk'] == f'WS#{WS}#FEEDBACK#w1'
    assert _stored(feedback, 'SOURCE#manual_import', 'FEEDBACK#d2').get(REKEY_OF) is None

    marks = {row['pk']: row for row in aggregates.scan()['Items']}
    assert marks['FEEDBACK_REKEY']['all_scopes'] is True
    assert marks[f'WS#{WS}#FEEDBACK_REKEY']['all_scopes'] is False


def test_a_re_run_copies_nothing_twice_and_keeps_the_marks(rekey, tables):
    feedback, aggregates = tables
    rekey.run(feedback, aggregates, apply=True)
    items = feedback.scan()['Items']
    report = rekey.run(feedback, aggregates, apply=True)
    assert {name: (count.copies, count.moved, count.copied) for name, count in report.scopes.items()} \
        == {'deployment': (1, 1, 0), WS: (1, 1, 0)}
    assert report.kept == ['deployment', WS]
    assert report.marked == []
    assert sorted(feedback.scan()['Items'], key=lambda row: (row['pk'], row['sk'])) \
        == sorted(items, key=lambda row: (row['pk'], row['sk']))


def test_the_report_counts_this_runs_own_copies_apart_from_an_earlier_runs(rekey, tables, monkeypatch, capsys):
    """A Scan read a page at a time meets, in a later page, the copies this run just wrote: the report names them as
    this run's, never as copies "from earlier runs" (live: "1500 items; 750 copies")."""
    feedback, aggregates = tables
    scan_all = rekey._scan
    monkeypatch.setattr(rekey, '_scan', lambda table, **kwargs: scan_all(table, Limit=1, **kwargs))
    report = rekey.run(feedback, aggregates, apply=True)
    deployment = report.scopes['deployment']
    assert (deployment.copied, deployment.own_copies, deployment.copies) == (1, 1, 0)
    rekey._print(report, apply=True)
    line = next(row for row in capsys.readouterr().out.splitlines() if row.startswith('deployment:'))
    assert '3 items read (1 of them copies this run wrote)' in line
    assert '0 copies and 0 moved originals from earlier runs' in line
    # the next run's Scan meets them as an earlier run's
    again = rekey.run(feedback, aggregates, apply=True).scopes['deployment']
    assert (again.copies, again.own_copies) == (1, 0)


def test_a_collision_leaves_both_items_and_the_scope_unmarked(rekey, tables):
    feedback, aggregates = tables
    # the same review stored again under its new key (a brand renamed, then re-ingested): not this one's copy
    feedback.put_item(Item=_review('SOURCE#webscraper', 'd1', original_text='Late again (second copy)'))
    report = rekey.run(feedback, aggregates, apply=True)
    assert report.scopes['deployment'].collided == ['SOURCE#Example Air / FEEDBACK#d1 -> SOURCE#webscraper']
    assert report.unmarked == ['deployment']
    assert report.marked == [WS]
    original = _stored(feedback, 'SOURCE#Example Air', 'FEEDBACK#d1')
    assert REKEYED_TO not in original
    assert original['gsi4pk'] == 'FEEDBACK#d1'
    assert _stored(feedback, 'SOURCE#webscraper', 'FEEDBACK#d1')['original_text'] == 'Late again (second copy)'
    # the deployment unmarked: a workspace is not done through it either
    assert _get(aggregates, 'FEEDBACK_REKEY', 'MARK') is None


def test_an_item_changed_after_the_read_is_not_copied_and_a_re_run_copies_it(rekey, tables):
    feedback, aggregates = tables
    original = _stored(feedback, 'SOURCE#Example Air', 'FEEDBACK#d1')
    count = rekey.ScopeCount()
    feedback.update_item(Key={'pk': original['pk'], 'sk': original['sk']},
                         UpdateExpression='SET updated_at = :u', ExpressionAttributeValues={':u': '2026-12-29'})
    rekey.copy_one(feedback, original, {'pk': 'SOURCE#webscraper', 'sk': original['sk']}, count, '2026-12-29T00:00')
    assert count.changed == 1
    assert count.copied == 0
    assert _get(feedback, 'SOURCE#webscraper', 'FEEDBACK#d1') is None
    rekey.run(feedback, aggregates, apply=True)
    assert _stored(feedback, 'SOURCE#webscraper', 'FEEDBACK#d1')['updated_at'] == '2026-12-29'


def test_one_scope_alone(rekey, tables):
    feedback, aggregates = tables
    report = rekey.run(feedback, aggregates, apply=True, only=WS)
    assert list(report.scopes) == [WS]
    assert report.marked == [WS]
    assert _get(feedback, 'SOURCE#webscraper', 'FEEDBACK#d1') is None
    assert _stored(aggregates, f'WS#{WS}#FEEDBACK_REKEY', 'MARK')['all_scopes'] is False


def test_a_malformed_scope_is_refused_before_anything_is_read(rekey, tables):
    feedback, aggregates = tables
    with pytest.raises(ValueError, match='not a workspace id'):
        rekey.run(feedback, aggregates, apply=True, only='not-a-workspace')


def test_the_aggregator_counts_none_of_the_rekeys_writes(rekey, tables):
    """The stream records the transaction makes (the copy's insert, the original's change) and a later removal of
    the original are the re-key's own; the copy's own later changes and removal are counted."""
    feedback, aggregates = tables
    before = _stored(feedback, 'SOURCE#Example Air', 'FEEDBACK#d1')
    rekey.run(feedback, aggregates, apply=True)
    copy = _stored(feedback, 'SOURCE#webscraper', 'FEEDBACK#d1')
    original = _stored(feedback, 'SOURCE#Example Air', 'FEEDBACK#d1')
    assert is_rekey_write('INSERT', copy, None)
    assert is_rekey_write('MODIFY', original, before)
    assert is_rekey_write('REMOVE', None, original)
    assert not is_rekey_write('MODIFY', {**copy, 'category': 'pricing'}, copy)
    assert not is_rekey_write('REMOVE', None, copy)
    assert not is_rekey_write('INSERT', before, None)
