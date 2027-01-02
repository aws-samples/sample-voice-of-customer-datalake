"""A confirmed CSV correction updates its stored row in place (issue #411, shared/csv_updates.py).

Before this, a `csv-row-v2` row re-sent with corrected content was skipped as a duplicate
(its id is stable across edits by design), so the correction never reached the stored
item. Every case drives the real `record_handler` against moto, because the guarantees are
conditional writes that only DynamoDB evaluates. The aggregator half (the MODIFY moves the
counters) follows the precedent of test_source_update_aggregates.py.
"""
import json
from contextlib import contextmanager
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from moto import mock_aws

from processor import handler
from processor.test.test_source_update_aggregates import _aggregate as aggregate_modify
from processor.test.test_source_update_aggregates import assert_moved_from_positive_quality_to_negative_performance
from processor.test.test_source_updates import CATEGORIES, insights, s3_client_of_this_mock
from shared.csv_datasets import csv_row_id_v2
from shared.feedback_keys import feedback_item_key
from shared.source_updates import idempotency_key_for
from shared.test.deployment_tables import patch_built_clients
from shared.test.moto_tables import create_pk_sk_table
from shared.test.silver_fixtures import ensure_raw_bucket

ROW_ID = csv_row_id_v2('example air q3', '4711')
HASH_A = 'a' * 32
HASH_B = 'b' * 32


def csv_message(text: str = 'teh app crashes', content_hash: str = HASH_A, *, replace: bool = False, **extra) -> dict:
    """A `csv-row-v2` queue message as manual_import_handler sends it."""
    return {
        'id': ROW_ID, 'csv_row_id': '4711', 'source_platform': 'manual_import', 'source_channel': 'csv_upload',
        'ingestion_method': 'csv_upload', 'text': text, 'rating': 2, 'author': 'Ann', 'title': None,
        'url': None, 'created_at': '2026-01-15T00:00:00Z', 's3_raw_uri': None, 'pii_policy_applied': 'allow',
        'csv_dataset': 'example air q3', 'csv_content_hash': content_hash,
        **({'csv_replace': True} if replace else {}), **extra,
    }


@contextmanager
def world(llm_answers: list[dict] | None = None):
    with mock_aws(), s3_client_of_this_mock():   # (the Silver write's client is this mock's: 7.205.00)
        patch_built_clients()   # (and the handler's import-time clients moto's: 7.626.00)
        ensure_raw_bucket()  # (8.00.00: a correction is made only once the row's version is kept there)
        feedback = create_pk_sk_table('test-feedback-csv')
        llm = MagicMock(side_effect=llm_answers or [insights(), insights()])
        with patch.object(handler, 'feedback_table', feedback), \
             patch.object(handler, 'persistence_layer', None), \
             patch.object(handler, 'idempotency_config', None), \
             patch.object(handler, 'get_categories_config', return_value=CATEGORIES), \
             patch.object(handler, 'get_dimensions_config', return_value=[]), \
             patch.object(handler, 'source_profile', return_value={}), \
             patch.object(handler, 'detect_language', return_value='en'), \
             patch.object(handler, 'translate_text', side_effect=lambda text, _s, _d: text), \
             patch.object(handler, 'get_comprehend_sentiment', return_value={'label': 'negative', 'score': -0.4}), \
             patch.object(handler, 'invoke_bedrock_llm', llm):
            yield feedback, llm


def deliver(message: dict) -> dict:
    return handler.record_handler(MagicMock(body=json.dumps(message)))


def items(feedback) -> list[dict]:
    return feedback.scan()['Items']


def csv_update_metrics(counted: MagicMock) -> list[str]:
    """The ``CsvUpdates*`` metric names a patched ``count_metric`` was called with, in order."""
    return [call.args[0] for call in counted.call_args_list if call.args[0].startswith('CsvUpdates')]


class TestCorrections:
    def test_a_confirmed_correction_updates_the_stored_row_instead_of_adding_one(self):
        with world() as (feedback, llm):
            deliver(csv_message())
            deliver(csv_message('the app crashes', HASH_B, replace=True, rating=4, author='Ann B'))
            (item,) = items(feedback)

        assert item['original_text'] == 'the app crashes'
        assert (item['rating'], item['author'], item['csv_content_hash']) == (Decimal(4), 'Ann B', HASH_B)
        assert item['sk'] == feedback_item_key('manual_import', ROW_ID)['sk']
        assert 'source_refreshed_at' in item
        assert llm.call_count == 2  # the corrected text was enriched again

    def test_the_first_import_stores_the_dataset_and_the_digest(self):
        with world() as (feedback, _):
            deliver(csv_message())
            (item,) = items(feedback)
        assert (item['csv_dataset'], item['csv_content_hash'], item['csv_row_id']) == ('example air q3', HASH_A, '4711')

    def test_an_unconfirmed_resend_with_new_content_is_still_a_duplicate(self):
        with world() as (feedback, _):
            deliver(csv_message())
            result = deliver(csv_message('the app crashes', HASH_B))
            (item,) = items(feedback)
        assert result == {'status': 'skipped', 'reason': 'duplicate'}
        assert item['original_text'] == 'teh app crashes'

    def test_a_correction_with_the_stored_digest_writes_nothing(self):
        with world() as (feedback, llm):
            deliver(csv_message())
            before = items(feedback)
            deliver(csv_message(replace=True))
            after = items(feedback)
        assert after == before
        assert llm.call_count == 1

    def test_a_correction_of_only_the_rating_is_not_re_enriched(self):
        with world() as (feedback, llm):
            deliver(csv_message())
            deliver(csv_message(content_hash=HASH_B, replace=True, rating=5))
            (item,) = items(feedback)
        assert item['rating'] == Decimal(5)
        assert llm.call_count == 1

    def test_a_failed_model_call_keeps_the_stored_enrichment_and_digest_and_applies_the_row_fields(self):
        """Like an issue refresh: the fallback never overwrites a good enrichment; the stored
        digest stays, so the row still previews as changed and a later upload retries the text."""
        failed = {'insights': {}, 'metadata': {'error': 'unparseable'}}
        with world([insights('performance', -0.9, 'high'), failed]) as (feedback, llm):
            deliver(csv_message())
            (before,) = items(feedback)
            deliver(csv_message('the app crashes', HASH_B, replace=True, rating=4))
            (after,) = items(feedback)
        assert llm.call_count == 2
        enriched = ('original_text', 'category', 'sentiment_score', 'sentiment_label', 'urgency', 'csv_content_hash')
        assert {k: after.get(k) for k in enriched} == {k: before.get(k) for k in enriched}
        assert after['csv_content_hash'] == HASH_A
        assert after['rating'] == Decimal(4)
        assert 'source_refreshed_at' in after

    @pytest.mark.parametrize(('second', 'expected'), [
        (insights(), 'CsvUpdatesReenriched'),
        ({'insights': {}, 'metadata': {'error': 'unparseable'}}, 'CsvUpdatesFieldsOnly'),
    ])
    def test_each_correction_outcome_counts_one_metric_of_its_own(self, second, expected):
        """A failed re-enrichment is counted as fields-only, never also as a plain update."""
        with world([insights(), second]) as _, patch.object(handler, 'count_metric') as counted:
            deliver(csv_message())
            counted.reset_mock()
            deliver(csv_message('the app crashes', HASH_B, replace=True))
        assert csv_update_metrics(counted) == [expected]

    def test_a_rating_only_correction_counts_as_applied(self):
        with world() as _, patch.object(handler, 'count_metric') as counted:
            deliver(csv_message())
            counted.reset_mock()
            deliver(csv_message(content_hash=HASH_B, replace=True, rating=5))
        assert csv_update_metrics(counted) == ['CsvUpdatesApplied']

    def test_a_correction_never_moves_a_manual_category(self):
        with world([insights('product_quality'), insights('performance')]) as (feedback, _):
            deliver(csv_message())
            key = {'pk': items(feedback)[0]['pk'], 'sk': items(feedback)[0]['sk']}
            feedback.update_item(Key=key, UpdateExpression='SET category_source = :m', ExpressionAttributeValues={':m': 'manual'})
            deliver(csv_message('it is slow now', HASH_B, replace=True))
            (item,) = items(feedback)
        assert (item['category'], item['original_text']) == ('product_quality', 'it is slow now')

    def test_a_correction_whose_row_was_deleted_is_stored_as_new(self):
        with world() as (feedback, _):
            deliver(csv_message('the app crashes', HASH_B, replace=True))
            (item,) = items(feedback)
        assert item['csv_content_hash'] == HASH_B

    def test_a_correction_of_a_summary_only_row_keeps_no_customer_words(self):
        answer = insights()
        answer['insights']['problem_summary'] = 'App crashes on start'
        with world([insights(), answer]) as (feedback, _):
            deliver(csv_message(pii_policy_applied='summary_only'))
            deliver(csv_message('my name is Ann and the app crashes', HASH_B, replace=True,
                                pii_policy_applied='summary_only'))
            (item,) = items(feedback)
        assert item['original_text'] == 'App crashes on start'
        assert 'author' not in item
        assert item['pii_policy'] == 'summary_only'


class TestMarker:
    @pytest.mark.parametrize('change', [
        {'ingestion_method': 'json_upload'}, {'ingestion_method': None},
        {'csv_dataset': None}, {'csv_content_hash': None},
    ])
    def test_a_replace_from_anything_but_a_csv_dataset_row_is_refused_and_changes_nothing(self, change):
        with world() as (feedback, _):
            deliver(csv_message())
            with pytest.raises(handler.MessageRejectedError):
                deliver({**csv_message('the app crashes', HASH_B, replace=True), **change})
            (item,) = items(feedback)
        assert (item['original_text'], item['csv_content_hash']) == ('teh app crashes', HASH_A)

    def test_a_forged_replace_aimed_at_a_non_csv_item_is_refused_before_any_model_call(self):
        """An item no dataset stored (no csv_dataset) that merely shares the key is never overwritten,
        and the refusal costs no Bedrock call (each SQS retry would otherwise enrich again)."""
        with world() as (feedback, llm):
            deliver({**csv_message(), 'csv_dataset': None, 'csv_content_hash': None,
                     'ingestion_method': 'json_upload'})
            (before,) = items(feedback)
            with pytest.raises(handler.CsvReplaceRefusedError):
                deliver(csv_message('the app crashes', HASH_B, replace=True, rating=5))
            (after,) = items(feedback)
        assert 'csv_dataset' not in before
        assert after == before
        assert llm.call_count == 1  # only the first import was enriched

    def test_a_replace_naming_another_dataset_is_refused_before_any_model_call(self):
        with world() as (feedback, llm):
            deliver(csv_message())
            (before,) = items(feedback)
            with pytest.raises(handler.CsvReplaceRefusedError):
                deliver(csv_message('the app crashes', HASH_B, replace=True, csv_dataset='example air q4'))
            (after,) = items(feedback)
        assert after == before
        assert llm.call_count == 1

    def test_the_conditional_write_still_refuses_a_dataset_that_changed_after_the_read(self):
        """The pre-check is an optimisation; the condition on csv_dataset stays the guard."""
        with world() as (feedback, _):
            deliver(csv_message())
            (before,) = items(feedback)
            moved = {**before, 'csv_dataset': 'example air q4'}
            feedback.put_item(Item=moved)  # changed after the processor's read (the patched one below)
            with patch.object(handler, 'load_stored_item', return_value=before), \
                 pytest.raises(handler.ConcurrentSourceUpdateError):
                deliver(csv_message(content_hash=HASH_B, replace=True, rating=5))
            (after,) = items(feedback)
        assert after == moved

    def test_a_correction_gets_an_idempotency_key_of_its_own(self):
        first, correction = csv_message(), csv_message(content_hash=HASH_B, replace=True)
        assert idempotency_key_for(first) == f'manual_import:{ROW_ID}'
        assert idempotency_key_for(correction) == f'manual_import:{ROW_ID}:csv:{HASH_B}'


WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


def _channel_indexed_table(name: str):
    """voc-feedback with gsi5-by-channel as core-stack.ts keys it (gsi5pk + gsi1sk; all projected here)."""
    import boto3

    return boto3.resource('dynamodb', region_name='us-east-1').create_table(
        TableName=name, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': key, 'AttributeType': 'S'} for key in ('pk', 'sk', 'gsi5pk', 'gsi1sk')],
        GlobalSecondaryIndexes=[{
            'IndexName': 'gsi5-by-channel', 'Projection': {'ProjectionType': 'ALL'},
            'KeySchema': [{'AttributeName': 'gsi5pk', 'KeyType': 'HASH'}, {'AttributeName': 'gsi1sk', 'KeyType': 'RANGE'}],
        }],
    )


class TestACorrectedChannelMovesTheChannelIndex:
    """A correction that changes the channel moves ``gsi5pk`` with it: the item is found under the new channel only."""

    def test_deployment_wide(self):
        from shared.channel_index import walk_channel
        from shared.time_budget import WalkBudget

        with world() as (_, _llm):
            table = _channel_indexed_table('test-feedback-csv-channel')
            with patch.object(handler, 'feedback_table', table):
                deliver(csv_message())
                deliver(csv_message(content_hash=HASH_B, replace=True, source_channel='email'))
            (item,) = table.scan()['Items']
            new, _ = walk_channel(table, 'email', '2000-01-01', WalkBudget(seconds=60))
            old, _ = walk_channel(table, 'csv_upload', '2000-01-01', WalkBudget(seconds=60))

        assert (item['source_channel'], item['gsi5pk']) == ('email', 'CHANNEL#email')
        assert [row['sk'] for row in new] == [item['sk']]
        assert old == []

    def test_in_a_workspace(self):
        from boto3.dynamodb.conditions import Key

        with world() as (_, _llm):
            table = _channel_indexed_table('test-feedback-csv-channel-ws')
            with patch.object(handler, 'feedback_table', table):
                deliver(csv_message(workspace_id=WS))
                deliver(csv_message(content_hash=HASH_B, replace=True, source_channel='email', workspace_id=WS))
            (item,) = table.scan()['Items']

            def under(channel: str) -> list[dict]:
                return table.query(IndexName='gsi5-by-channel',
                                   KeyConditionExpression=Key('gsi5pk').eq(channel))['Items']

            found = (under(f'WS#{WS}#CHANNEL#email'), under(f'WS#{WS}#CHANNEL#csv_upload'), under('CHANNEL#email'))

        assert str(item['pk']).startswith(f'WS#{WS}#')
        assert item['gsi5pk'] == f'WS#{WS}#CHANNEL#email'
        assert ([row['sk'] for row in found[0]], found[1], found[2]) == ([item['sk']], [], [])


class TestACorrectedReviewDateMovesTheReviewDateIndex:
    """(8.00.00) A correction that changes the review's date moves ``gsi6pk`` / ``gsi6sk`` with it, on the stored
    item's processing day (shared/review_date_index.py): a review-date window finds it on its new day only."""

    def test_deployment_wide(self):
        with world() as (feedback, _llm):
            deliver(csv_message())
            (first,) = items(feedback)
            deliver(csv_message(content_hash=HASH_B, replace=True, created_at='2026-01-10T09:30:00Z'))
            (item,) = items(feedback)

        assert first['gsi6pk'] == 'RDATE#2026-01-15'
        assert (item['gsi6pk'], item['gsi6sk']) == (
            'RDATE#2026-01-10', f"{item['source_created_at']}#{item['feedback_id']}")
        assert item['source_created_at'].startswith('2026-01-10T09:30')

    def test_in_a_workspace(self):
        with world() as (feedback, _llm):
            deliver(csv_message(workspace_id=WS))
            deliver(csv_message(content_hash=HASH_B, replace=True, created_at='2026-01-10T09:30:00Z', workspace_id=WS))
            (item,) = items(feedback)

        assert item['gsi6pk'] == f'WS#{WS}#RDATE#2026-01-10'


def test_the_corrections_modify_moves_the_aggregates_without_double_counting():
    """Same precedent and helper as test_source_update_aggregates: the INSERT, then the real MODIFY images."""
    answers = [insights('product_quality', 0.6, 'low', 'positive'), insights('performance', -0.9, 'high')]
    with world(answers) as (feedback, _):
        deliver(csv_message())
        (before,) = items(feedback)
        deliver(csv_message('it takes 30 seconds to load', HASH_B, replace=True))
        (after,) = items(feedback)
        _, counts = aggregate_modify(before, after)

    assert_moved_from_positive_quality_to_negative_performance(counts)
