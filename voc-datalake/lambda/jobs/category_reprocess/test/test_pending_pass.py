"""The re-enrich pass (8.00.00, G177; jobs/category_reprocess/pending.py).

A review the processor stored pending on a Bedrock outage (``enrichment: 'pending'``, no category, sentiment or
persona, its ``ENRICH_PENDING`` registry row) is enriched in place by the hourly pass: its fields and its gsi2 / gsi3
keys set, the mark removed, conditional on it, the version kept first, stamped ``enrichment_retry``; then its row
goes. Before 8.00.00 nothing enriched such a review: every case here fails on the old code (no pass, no mode).
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import MagicMock, patch

import boto3
import pytest

from jobs.category_reprocess import handler, pending
from jobs.category_reprocess.pending import claim_lease, run_pass
from jobs.category_reprocess.test.conftest import CATEGORIES
from shared.categorization import Enrichment
from shared.converse import BedrockThrottlingError, ConverseResult
from shared.enrichment_pending import registry_key, registry_row
from shared.test.moto_tables import create_pk_sk_table
from shared.timestamps import now_iso
from shared.workspace_ids import ACTIVE
from shared.workspace_settings import settings_key
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
SCOPE = WorkspaceScope(WS)
PROCESSED_AT = '2026-12-20T08:00:00+00:00'
INSIGHTS = {'category': 'shipping', 'subcategory': 'late', 'urgency': 'high', 'sentiment_score': -0.7,
            'problem_summary': 'The parcel came two weeks late', 'persona': {'name': 'Waiting buyer'}}


def pending_item(feedback_id: str, ws: str | None = None, **overrides) -> dict:
    """A review as the processor stores it on an outage's last receive: no category, sentiment, urgency or persona,
    no gsi2 / gsi3 keys, the mark."""
    prefix = '' if ws is None else f'WS#{ws}#'
    item = {
        'pk': f'{prefix}SOURCE#web', 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id,
        'gsi1pk': f'{prefix}DATE#2026-12-20', 'gsi1sk': f'{PROCESSED_AT}#{feedback_id}',
        'date': '2026-12-20', 'processed_at': PROCESSED_AT, 'source_platform': 'web', 'source_channel': 'reviews',
        'original_text': 'Mein Paket kam zwei Wochen zu spät', 'enrichment': 'pending',
        'llm_metadata': {'error': 'ThrottlingException'},
    }
    item.update(overrides)
    return item


def _register(tables, item: dict, scope: WorkspaceScope | None = None) -> None:
    tables['feedback'].put_item(Item=item)
    tables['aggregates'].put_item(Item=registry_row(scope, item, 'ThrottlingException', now_iso()))


def _item(tables, item: dict) -> dict:
    stored = tables['feedback'].get_item(Key={'pk': item['pk'], 'sk': item['sk']}).get('Item')
    assert stored is not None, 'the review is gone'
    return stored


def _row(tables, feedback_id: str, scope: WorkspaceScope | None = None) -> dict | None:
    return tables['aggregates'].get_item(Key=registry_key(scope, feedback_id)).get('Item')


def _answer(**_kwargs: object) -> ConverseResult:
    return ConverseResult(text=json.dumps(INSIGHTS), model_id='test-model', requested_model_id='test-model')


@pytest.fixture
def workspaces(tables) -> Iterator:  # noqa: ARG001 - in the tables' moto context
    """voc-workspaces' listing: this workspace and another, both active."""
    listing = create_pk_sk_table('test-workspaces-table', boto3.resource('dynamodb', region_name='us-east-1'))
    for ws in (WS, OTHER):
        listing.put_item(Item={'pk': 'WORKSPACES', 'sk': f'Team#{ws}', 'workspace_id': ws, 'name': 'Team',
                               'slug': f'team-{ws[-2:].lower()}', 'status': ACTIVE, 'created_at': '2026-12-01'})
    with patch.object(pending, 'get_workspaces_table', return_value=listing):
        yield listing


@pytest.fixture
def nlp() -> Iterator[MagicMock]:
    """Comprehend reads German, negative; Translate answers in English; the model answers ``INSIGHTS``."""
    comprehend = MagicMock()
    comprehend.detect_dominant_language.return_value = {'Languages': [{'LanguageCode': 'de'}]}
    comprehend.detect_sentiment.return_value = {'Sentiment': 'NEGATIVE',
                                                'SentimentScore': {'Positive': 0.1, 'Negative': 0.8}}
    translate = MagicMock()
    translate.translate_text.return_value = {'TranslatedText': 'My parcel came two weeks late'}
    model = MagicMock(side_effect=_answer)
    with patch.object(handler, '_comprehend_client', return_value=comprehend), \
            patch.object(handler, '_translate_client', return_value=translate), \
            patch.object(pending, 'converse_detailed', model):
        yield model


@pytest.fixture
def hand_over() -> Iterator[MagicMock]:
    mock = MagicMock()
    with patch.object(pending, 'invoke_lambda_async', mock):
        yield mock


@pytest.mark.usefixtures('workspaces')
class TestEnrichesInPlace:
    def test_a_deployment_review_gets_its_fields_and_keys_and_loses_its_mark(self, tables, nlp, kept_versions,
                                                                              worker_context, hand_over):
        item = pending_item('a')
        _register(tables, item)

        result = run_pass({'mode': 'pending'}, worker_context)

        after = _item(tables, item)
        assert result['status'] == 'completed'
        assert result['enriched'] == 1
        assert 'enrichment' not in after
        assert after['category'] == 'shipping'
        assert after['urgency'] == 'high'
        assert after['gsi2pk'] == 'CATEGORY#shipping'
        assert after['gsi2sk'] == f'{after["sentiment_score"]}#{PROCESSED_AT}'
        assert after['gsi3pk'] == 'URGENCY#high'
        assert after['gsi3sk'] == PROCESSED_AT
        assert after['persona_name'] == 'Waiting buyer'
        assert after['normalized_text'] == 'My parcel came two weeks late'
        assert after['enrichment_mode'] == 'llm'
        assert after['llm_metadata']['model_name'] == 'test-model'
        assert after['change_reason'] == 'enrichment_retry'
        assert after['updated_by'] == {'sub': 'enrichment_retry', 'kind': 'job'}
        assert after['gsi1pk'] == item['gsi1pk']  # the day it was processed stays
        assert _row(tables, 'a') is None
        kept_versions.assert_called_once()
        assert kept_versions.call_args.kwargs['reason'] == 'enrichment_retry'
        assert kept_versions.call_args.args[0]['enrichment'] == 'pending'  # the review as it was
        hand_over.assert_not_called()
        nlp.assert_called_once()

    @pytest.mark.usefixtures('nlp', 'hand_over')
    def test_a_workspace_review_is_enriched_in_its_own_partitions(self, tables, worker_context):
        for ws in (WS, OTHER):  # each workspace's own taxonomy (never the deployment's: shared/workspace_config.py)
            tables['aggregates'].put_item(Item={**settings_key(ws, 'categories'), 'categories': CATEGORIES})
        mine, theirs = pending_item('w1', WS), pending_item('w2', OTHER)
        _register(tables, mine, SCOPE)
        _register(tables, theirs, WorkspaceScope(OTHER))

        run_pass({'mode': 'pending'}, worker_context)

        after = _item(tables, mine)
        assert after['gsi2pk'] == f'WS#{WS}#CATEGORY#shipping'
        assert after['gsi3pk'] == f'WS#{WS}#URGENCY#high'
        assert 'enrichment' not in after
        assert _row(tables, 'w1', SCOPE) is None
        assert _item(tables, theirs)['gsi2pk'] == f'WS#{OTHER}#CATEGORY#shipping'  # its own pass, its own keys

    @pytest.mark.usefixtures('nlp', 'hand_over')
    def test_a_workspace_not_active_is_passed_over(self, tables, worker_context):
        item = pending_item('w1', WS)
        _register(tables, item, SCOPE)
        with patch.object(handler, 'workspace_active', lambda scope: scope != SCOPE):
            run_pass({'mode': 'pending'}, worker_context)
        assert _item(tables, item)['enrichment'] == 'pending'
        assert _row(tables, 'w1', SCOPE) is not None

    @pytest.mark.usefixtures('nlp', 'hand_over')
    def test_a_summary_only_review_is_enriched_from_its_raw_object_and_keeps_the_summary(self, tables,
                                                                                          worker_context):
        item = pending_item('s', pii_policy='summary_only', original_text='[withheld]')
        _register(tables, item)
        archived = {'text': 'Mein Paket kam zwei Wochen zu spät', 'source_platform': 'web',
                    'source_channel': 'reviews', 'rating': None}
        with patch.object(handler, '_raw_record_from_s3', return_value=archived):
            run_pass({'mode': 'pending'}, worker_context)
        after = _item(tables, item)
        assert after['original_text'] == INSIGHTS['problem_summary']
        assert 'normalized_text' not in after
        assert 'direct_customer_quote' not in after
        assert after['category'] == 'shipping'

    @pytest.mark.usefixtures('hand_over')
    def test_a_summary_only_review_without_a_raw_object_stays_pending(self, tables, nlp, worker_context):
        item = pending_item('s', pii_policy='summary_only', original_text='[withheld]')
        _register(tables, item)
        result = run_pass({'mode': 'pending'}, worker_context)
        assert result['no_text'] == 1
        assert _item(tables, item)['enrichment'] == 'pending'
        assert _row(tables, 's') is not None
        nlp.assert_not_called()


@pytest.mark.usefixtures('workspaces', 'nlp', 'hand_over')
class TestRowsWithoutAPendingReview:
    def test_a_gone_review_s_row_is_deleted(self, tables, worker_context):
        item = pending_item('gone')
        tables['aggregates'].put_item(Item=registry_row(None, item, 'ThrottlingException', now_iso()))
        assert run_pass({'mode': 'pending'}, worker_context)['gone'] == 1
        assert _row(tables, 'gone') is None

    def test_an_already_enriched_review_s_row_is_deleted_and_the_review_left(self, tables, worker_context):
        item = pending_item('done')
        _register(tables, item)
        tables['feedback'].update_item(Key={'pk': item['pk'], 'sk': item['sk']}, UpdateExpression='REMOVE enrichment')
        assert run_pass({'mode': 'pending'}, worker_context)['already_enriched'] == 1
        assert _row(tables, 'done') is None
        assert 'category' not in _item(tables, item)

    def test_a_row_naming_another_scope_s_item_is_left(self, tables, worker_context):
        item = pending_item('x', OTHER)
        tables['feedback'].put_item(Item=item)
        tables['aggregates'].put_item(Item={**registry_row(None, pending_item('x'), 'ThrottlingException', now_iso()),
                                            'item_pk': item['pk']})
        assert run_pass({'mode': 'pending'}, worker_context)['refused'] == 1
        assert _item(tables, item)['enrichment'] == 'pending'


@pytest.mark.usefixtures('workspaces')
class TestAnOutageAgain:
    def test_a_throttle_stops_the_pass_and_leaves_every_row(self, tables, nlp, worker_context, hand_over):
        first, second = pending_item('a'), pending_item('b')
        _register(tables, first)
        _register(tables, second)
        nlp.side_effect = BedrockThrottlingError('throttled')

        result = run_pass({'mode': 'pending'}, worker_context)

        assert result['status'] == 'outage'
        assert nlp.call_count == 1  # the second review is not tried
        for item in (first, second):
            assert _item(tables, item)['enrichment'] == 'pending'
            assert _row(tables, item['feedback_id']) is not None
        hand_over.assert_not_called()

    @pytest.mark.usefixtures('hand_over')
    def test_the_lease_is_freed_after_an_outage(self, tables, nlp, worker_context):
        _register(tables, pending_item('a'))
        nlp.side_effect = BedrockThrottlingError('throttled')
        run_pass({'mode': 'pending'}, worker_context)
        # deleted, not emptied: an idle registry partition holds no row (the migration's blocker family)
        assert 'Item' not in tables['aggregates'].get_item(Key={'pk': 'ENRICH_PENDING', 'sk': 'LEASE'})


@pytest.mark.usefixtures('workspaces', 'hand_over')
def test_a_failed_model_call_that_is_no_outage_guesses_nothing_and_leaves_the_row(tables, nlp, worker_context):
    item = pending_item('a')
    _register(tables, item)
    nlp.side_effect = None
    nlp.return_value = ConverseResult(text='not json', model_id='test-model', requested_model_id='test-model')

    result = run_pass({'mode': 'pending'}, worker_context)

    assert (result['status'], result['failed']) == ('completed', 1)
    assert _item(tables, item) == item  # no fallback 'other', still pending
    assert _row(tables, 'a') is not None


@pytest.mark.usefixtures('workspaces', 'nlp')
class TestOnePassAtATime:
    @pytest.mark.usefixtures('hand_over')
    def test_a_tick_while_another_pass_holds_the_lease_does_nothing(self, tables, worker_context):
        item = pending_item('a')
        _register(tables, item)
        assert claim_lease(tables['aggregates'], 'other-pass', datetime.now(UTC), renew=False)

        assert run_pass({'mode': 'pending'}, worker_context) == {'status': 'busy'}
        assert _item(tables, item)['enrichment'] == 'pending'

    def test_it_hands_over_before_its_time_runs_out_and_the_next_goes_on_after_the_last_done(
            self, tables, worker_context, hand_over):
        items = [pending_item(name) for name in ('a', 'b')]
        for item in items:
            _register(tables, item)
        calls = iter([True, False])
        with patch.object(pending, 'has_time_left', lambda _context, _reserve: next(calls, False)):
            assert run_pass({'mode': 'pending'}, worker_context)['status'] == 'handed_over'

        event = hand_over.call_args.args[1]
        assert event['mode'] == 'pending'
        assert event['generation'] == 1
        assert event['cursor'] == {'ws': '', 'start': registry_key(None, 'a')}
        assert 'enrichment' not in _item(tables, items[0])
        assert _item(tables, items[1])['enrichment'] == 'pending'

        result = run_pass(event, worker_context)  # the same token renews the lease
        assert result == {**result, 'status': 'completed', 'enriched': 1}
        assert 'enrichment' not in _item(tables, items[1])


def test_the_worker_routes_the_schedule_s_event_to_the_pass(worker_context):
    with patch.object(pending, 'run_pass', return_value={'status': 'completed'}) as passed, \
            patch.object(handler, 'run_job') as job:
        assert handler.lambda_handler({'mode': 'pending'}, worker_context) == {'status': 'completed'}
    passed.assert_called_once()
    job.assert_not_called()


def test_a_reprocess_job_leaves_a_pending_review_to_the_pass(tables):
    counters = dict.fromkeys(('scanned', 'updated', 'unchanged', 'skipped_manual', 'failed', 'raw_fallback'), 0)
    item = pending_item('a')
    tables['feedback'].put_item(Item=item)
    handler.reprocess_item(tables['feedback'], item, {'mode': 'raw'}, [], counters)
    assert counters['unchanged'] == 1
    assert counters['updated'] == 0
    assert _item(tables, item) == item


def test_the_sentiment_score_and_the_keys_follow_the_processor_s_shape():
    """The gsi2 sort key is the score then the processing time, as the processor writes it."""
    item = pending_item('a')
    fields = pending.enriched_fields(
        item, _enrichment(), {'text': item['original_text']}, pending.Configs([], []), PROCESSED_AT)
    assert fields['gsi2sk'] == f'{Decimal("-0.7")}#{PROCESSED_AT}'
    assert fields['enrichment_mode'] == 'llm'


def _enrichment() -> Enrichment:
    """A model answer the enrichment kept (its score a Decimal, as run_enrichment stores it)."""
    return Enrichment(attributes={'category': 'shipping', 'subcategory': None, 'urgency': 'high',
                                  'sentiment_score': Decimal('-0.7'), 'sentiment_label': 'negative'},
                      llm_result={'insights': INSIGHTS, 'metadata': {'model_name': 'test-model'}})


def test_a_category_a_person_set_while_it_waited_is_kept():
    item = pending_item('a', category='billing', subcategory='refund', category_source='manual')
    fields = pending.enriched_fields(item, _enrichment(), {'text': item['original_text']}, pending.Configs([], []),
                                     PROCESSED_AT)
    assert (fields['category'], fields['subcategory'], fields['gsi2pk']) == ('billing', 'refund', 'CATEGORY#billing')
