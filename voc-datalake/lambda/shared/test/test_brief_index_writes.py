"""The morning brief's citation index on moto (8.00.00, W7b; shared/briefing_citations.py, brief_index_writes.py,
brief_redaction.py): a write indexes the reviews its row cites, drops the index rows of those its replacement no
longer cites (never a newer build's), and applies an erasure that marked one of them meanwhile; a workspace's index is
its own; a row citing an erased review loses every word the model wrote."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

from shared import brief_redaction as redaction
from shared import briefing_citations as citations
from shared import briefing_store as store
from shared.brief_index_writes import index_existing, indexed_write
from shared.ws_repo import WorkspaceScope

NOW: Final = datetime(2026, 10, 17, 9, 0, tzinfo=UTC)
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_TWO: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
KEY: Final = store.brief_key('sub-ana', '2026-10-17', workspace=None)
TEXT: Final = 'The checkout page froze every single time I tried to pay'


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        yield resource.create_table(
            TableName='aggregates', BillingMode='PAY_PER_REQUEST',
            KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
            AttributeDefinitions=[{'AttributeName': 'pk', 'AttributeType': 'S'},
                                  {'AttributeName': 'sk', 'AttributeType': 'S'}])


def trending(*ids: str, title: str = 'Checkout complaints rise', body: str = '') -> dict[str, Any]:
    """A trending card as stored: its code title kept beside the model's words, a quote per id."""
    return {'id': 'trending_topic_0123456789abcdef', 'kind': 'trending_topic', 'layer': 'org', 'severity': 'info',
            'title': title, 'code_title': 'Checkout is trending: 9 reviews this week', 'body': body,
            'facts': {'category_label': 'Checkout', 'current': 9,
                      'quotes': [{'feedback_id': one, 'text': f'{TEXT} ({one})'} for one in ids]},
            'actions': [], 'feedback_ids': list(ids), 'urls': []}


def _write(table: Any, key: dict[str, str], cards: list[dict[str, Any]], generated_at: str,
           workspace: WorkspaceScope | None = None, **fields: Any) -> None:
    def put() -> Any:
        return table.put_item(Item={**key, 'cards': cards, 'generated_at': generated_at, **fields},
                              ReturnValues='ALL_OLD').get('Attributes')
    indexed_write(table, key, cards, generated_at, put, NOW, workspace=workspace)


def _index(table: Any, feedback_id: str, workspace: WorkspaceScope | None = None) -> list[str]:
    return sorted(f"{row['brief_pk']}|{row['brief_sk']}"
                  for row in citations.citations(table, feedback_id, workspace=workspace))


def _mark(_previous: object, removed: int) -> dict[str, Any]:
    return {'count': removed}


class TestTheIndex:
    def test_a_write_indexes_each_review_its_row_cites(self, table):
        _write(table, KEY, [trending('f1', 'f2')], '2026-10-17T09:00:00+00:00')
        assert _index(table, 'f1') == _index(table, 'f2') == [f"{KEY['pk']}|{KEY['sk']}"]
        assert table.get_item(Key=citations.citation_key('f1', KEY, None))['Item']['generated_at'] == \
            '2026-10-17T09:00:00+00:00'

    def test_a_rewrite_drops_the_reviews_it_no_longer_cites(self, table):
        _write(table, KEY, [trending('f1', 'f2')], '2026-10-17T09:00:00+00:00')
        _write(table, KEY, [trending('f2')], '2026-10-17T10:00:00+00:00')
        assert (_index(table, 'f1'), len(_index(table, 'f2'))) == ([], 1)

    def test_a_newer_builds_index_row_is_kept(self, table):
        """A build beside this one wrote f1's index row after the row this write replaced was built."""
        _write(table, KEY, [trending('f1')], '2026-10-17T09:00:00+00:00')
        citations.index_rows(table, KEY, ['f1'], '2026-10-17T09:30:00+00:00', workspace=None)
        _write(table, KEY, [trending('f2')], '2026-10-17T10:00:00+00:00')
        assert len(_index(table, 'f1')) == 1

    def test_a_workspaces_index_is_its_own_one_partition(self, table):
        scope = WorkspaceScope(WS)
        key = store.brief_key('sub-ana', '2026-10-17', workspace=scope)
        _write(table, key, [trending('f1')], '2026-10-17T09:00:00+00:00', scope)
        rows = table.query(KeyConditionExpression=Key('pk').eq(f'WS#{WS}#BRIEFCITE'))['Items']
        assert [row['sk'] for row in rows] == [f"f1#{key['sk']}"]
        assert (_index(table, 'f1', scope), _index(table, 'f1', WorkspaceScope(WS_TWO))) == ([f"{key['pk']}|{key['sk']}"], [])

    def test_no_index_row_names_another_scopes_brief(self, table):
        with pytest.raises(ValueError, match='not a brief row of the scope'):
            citations.index_rows(table, KEY, ['f1'], '', workspace=WorkspaceScope(WS))
        with pytest.raises(ValueError, match='not a brief row of the scope'):
            citations.index_rows(table, store.brief_key('sub-ana', '2026-10-17', workspace=WorkspaceScope(WS_TWO)),
                                 ['f1'], '', workspace=WorkspaceScope(WS))

    def test_an_index_row_naming_a_row_outside_the_scope_is_never_followed(self, table):
        table.put_item(Item={**citations.citation_key('f1', KEY, None), 'feedback_id': 'f1',
                             'brief_pk': 'SETTINGS#brand', 'brief_sk': 'config'})
        assert _index(table, 'f1') == []

    def test_an_id_sharing_a_prefix_is_another_reviews(self, table):
        scope = WorkspaceScope(WS)
        key = store.brief_key('sub-ana', '2026-10-17', workspace=scope)
        _write(table, key, [trending('f1#x', 'f1')], '2026-10-17T09:00:00+00:00', scope)
        assert len(_index(table, 'f1', scope)) == len(_index(table, 'f1#x', scope)) == 1


class TestAnErasureMeanwhile:
    def test_a_write_after_the_erasures_lookup_takes_the_review_out_itself(self, table):
        citations.put_erased(table, 'f1', {'job_id': 'er_1', 'mode': 'erase'}, NOW - timedelta(minutes=5),
                             workspace=None)
        _write(table, KEY, [trending('f1', 'f2')], '2026-10-17T09:00:00+00:00', headline='Hi', summary=TEXT)
        row = table.get_item(Key=KEY)['Item']
        assert row['cards'][0]['feedback_ids'] == ['f2']
        assert (row['headline'], row['summary'], row['erased_evidence']['job_id']) == ('', '', 'er_1')
        assert (_index(table, 'f1'), len(_index(table, 'f2'))) == ([], 1)

    def test_a_mark_older_than_its_lifetime_is_not_read(self, table):
        citations.put_erased(table, 'f1', {'job_id': 'er_1', 'mode': 'erase'}, NOW - timedelta(hours=2),
                             workspace=None)
        assert citations.erased_marks(table, ['f1'], NOW, workspace=None) == {}

    def test_a_legacy_row_indexed_on_reuse_is_marked_and_settled(self, table):
        table.put_item(Item={**KEY, 'cards': [trending('f1')], 'generated_at': 'g0'})
        citations.put_erased(table, 'f1', {'job_id': 'er_1', 'mode': 'erase'}, NOW, workspace=None)
        assert index_existing(table, table.get_item(Key=KEY)['Item'], NOW, workspace=None) is True
        row = table.get_item(Key=KEY)['Item']
        assert (row[citations.INDEXED_FIELD], row['cards'][0]['feedback_ids'], _index(table, 'f1')) == (True, [], [])

    def test_a_legacy_row_rewritten_meanwhile_is_left_to_its_writer(self, table):
        row = {**KEY, 'cards': [trending('f1')], 'generated_at': 'g0'}
        table.put_item(Item={**row, 'cards': [trending('f2')]})
        assert index_existing(table, row, NOW, workspace=None) is False
        assert citations.INDEXED_FIELD not in table.get_item(Key=KEY)['Item']


class TestTheRedaction:
    def test_every_model_word_goes_whichever_card_cited_the_review(self):
        other = {**trending('f9'), 'id': 'whats_new_0123456789abcdef', 'kind': 'whats_new',
                 'title': 'Reviews en hausse: la page de paiement gèle', 'code_title': '12 reviews in the last 7 days'}
        legacy = {**trending('f8'), 'id': 'spike_0123456789abcdef', 'kind': 'spike', 'title': 'A paraphrase'}
        legacy.pop('code_title')
        idea = {**trending('f1'), 'id': 'idea_0123456789abcdef', 'kind': 'idea', 'code_title': ''}
        row = {**KEY, 'cards': [trending('f1', 'f2', title='Paiement bloqué', body=TEXT), other, legacy, idea],
               'headline': 'Le paiement gèle', 'summary': 'Un client dit que tout gèle'}
        fields = redaction.redact(row, {'f1'}, _mark)
        assert fields is not None
        first, second, third = fields['cards']
        assert (first['title'], first['body'], first['feedback_ids']) == (
            'Checkout is trending: 9 reviews this week', '', ['f2'])
        assert (second['title'], second['body'], 'erased_evidence' in second) == ('12 reviews in the last 7 days', '',
                                                                                  False)
        assert (third['title'], fields['headline'], fields['summary']) == (redaction.NEUTRAL_TITLE, '', '')

    def test_a_row_citing_no_erased_review_is_not_changed(self):
        assert redaction.redact({**KEY, 'cards': [trending('f2')]}, {'f1'}, _mark) is None

    def test_a_row_that_keeps_changing_fails_named(self, table, monkeypatch):
        table.put_item(Item={**KEY, 'cards': [trending('f1')]})
        monkeypatch.setattr(redaction, '_update', lambda *_args: False)
        with pytest.raises(redaction.BriefKeptChanging):
            redaction.redact_row(table, KEY, {'f1'}, _mark, workspace=None)
