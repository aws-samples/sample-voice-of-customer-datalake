"""The metric and list routes leave the VoC app's own micro-feedback out (an item tagged ``voc_app``, 7.66.00,
shared/item_filters.py), as the aggregates the unfiltered routes read do; not even a filter on the tag itself reads it
(the form's own Results, Report and CSV, the Data Explorer and a review opened by its id do) (moto)."""
from __future__ import annotations

from contextlib import ExitStack
from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import patch

import pytest
from handler_events_fixtures import call_route
from moto import mock_aws
from moto_helpers import aggregates_with_categories, dated_feedback_table, indexed_table

from metrics_handler import lambda_handler
from shared.api import clear_categories_cache

ADMIN_CLAIMS = {'sub': 'sub-admin', 'cognito:groups': 'admins', 'cognito:username': 'ada'}
#: Each review: its id, source and tags (two are the micro-feedback's).
REVIEWS = [('w1', 'web', []), ('w2', 'web', ['beta']), ('f1', 'feedback_form', ['voc_app']),
           ('f2', 'feedback_form', ['VOC_APP', 'beta'])]


def _review(today: str, n: int, row: tuple[str, str, list[str]]) -> dict:
    fid, source, tags = row
    item = {'pk': f'SOURCE#{source}', 'sk': f'FEEDBACK#{fid}', 'feedback_id': fid, 'gsi1pk': f'DATE#{today}',
            'gsi1sk': f'{today}T00:00:0{n}', 'date': today, 'source_platform': source, 'category': 'delivery',
            'sentiment_label': 'negative', 'sentiment_score': Decimal('0'), 'problem_summary': f'Problem {fid}'}
    return {**item, 'tags': tags} if tags else item


@pytest.fixture
def get(api_gateway_event, lambda_context):
    with ExitStack() as stack:
        stack.enter_context(mock_aws())
        clear_categories_cache()
        feedback = dated_feedback_table('app-feedback', REVIEWS, _review)
        aggregates = aggregates_with_categories('app-aggregates', ['delivery'])
        stack.enter_context(patch('metrics_handler.feedback_table', feedback))
        stack.enter_context(patch('metrics_handler.aggregates_table', aggregates))

        def call(path: str, **params: str) -> tuple[int, dict]:
            response, body = call_route(lambda_handler, api_gateway_event, lambda_context, method='GET',
                                        path=path, query_params={'days': '1', **params}, claims=ADMIN_CLAIMS)
            return response['statusCode'], body

        yield call
    clear_categories_cache()


def test_a_filtered_metric_leaves_the_app_feedback_out(get):
    _, summary = get('/metrics/summary', source='web,feedback_form')
    _, sources = get('/metrics/sources', category='delivery')
    _, tagged = get('/metrics/summary', tag='beta')
    assert summary['total_feedback'] == 2
    assert sources['sources'] == {'web': 2}
    assert tagged['total_feedback'] == 1


def test_not_even_a_filter_on_its_tag_counts_it(get):
    # (review round 1 of the second gate, 7.66.00: no way back in through the metrics: the form's own Results,
    # Report and CSV, the Data Explorer and a review opened by its id are the ways to see it)
    _, summary = get('/metrics/summary', tag='voc_app')
    _, sources = get('/metrics/sources', tag='VOC_APP')
    assert summary['total_feedback'] == 0
    assert sources['sources'] == {}


def test_the_feedback_list_and_search_leave_it_out_whatever_they_ask(get):
    _, listed = get('/feedback', source='feedback_form')
    _, tagged = get('/feedback', tag='voc_app')
    _, searched = get('/feedback/search', q='Problem')
    _, asked = get('/feedback/search', q='Problem', tag='voc_app')
    assert [listed['items'], tagged['items']] == [[], []]
    assert [sorted(item['feedback_id'] for item in searched['items']), asked['items']] == [['w1', 'w2'], []]


def test_the_similar_reviews_leave_it_out(get):
    """Review round 3 (7.66.00): ``/feedback/{id}/similar`` (the web app's Similar panel, and the assistant's
    ``get_feedback_item`` and MCP ``feedback_get`` with ``include_similar``, which both call this route) ranks no
    micro-feedback, though it shares the review's category partition."""
    today = datetime.now(UTC).strftime('%Y-%m-%d')
    text = {'normalized_text': 'The courier delivered the parcel late and the box was crushed'}
    source, *candidates = [{**_review(today, n, row), **text} for n, row in enumerate(REVIEWS)]
    with patch('metrics_handler._feedback_by_id', return_value=source), \
            patch('metrics_handler._feedback_query', return_value={'Items': [source, *candidates]}) as read:
        status, similar = get('/feedback/w1/similar')
    assert read.call_args.kwargs['IndexName'] == 'gsi2-by-category'
    assert (status, [item['feedback_id'] for item in similar['items']]) == (200, ['w2'])


def test_the_entities_issue_sample_leaves_it_out(get):
    """Review round 3 (7.66.00): ``/feedback/entities``' issue sample (its projected rows carry the tags now) counts no
    micro-feedback's problem, as the aggregates beside it count none of its reviews; a filtered request's sample too."""
    import boto3
    aggregates = indexed_table(boto3.resource('dynamodb', region_name='us-east-1'), 'app-aggregates-indexed',
                               {'gsi1-by-metric-type': ('metric_type', 'pk')})
    aggregates.put_item(Item={'pk': 'SETTINGS#categories', 'sk': 'config', 'categories': [{'name': 'delivery'}]})
    with patch('metrics_handler.aggregates_table', aggregates):   # (the unfiltered branch reads the aggregates' index)
        _, entities = get('/feedback/entities')
    _, filtered = get('/feedback/entities', source='web,feedback_form')
    assert [sorted(entities['entities']['issues']), sorted(filtered['entities']['issues'])] == [
        ['problem w1', 'problem w2'], ['problem w1', 'problem w2']]


class TestAReadById:
    """8.00.00 (G215, the owner's decision of 2026-12-26): a micro-feedback answer is refused on a read by id (the
    web app's review page, MCP ``feedback_get``, the assistant's lookup) with the 404 of an invisible item, unless the
    request comes from its own form's pages, which name the form (``?form=<form id>``)."""

    @staticmethod
    def _item(row: tuple[str, str, list[str]], channel: str | None = None) -> dict:
        today = datetime.now(UTC).strftime('%Y-%m-%d')
        item = _review(today, 0, row)
        return {**item, 'source_channel': channel} if channel else item

    def _read(self, get, path: str, item: dict, **params: str) -> int:
        with patch('metrics_handler._feedback_query', return_value={'Items': [item]}):
            status, _body = get(path, **params)
        return status

    def test_an_answer_opened_by_its_id_alone_is_not_found(self, get):
        item = self._item(REVIEWS[2], 'form_frm_app')
        assert self._read(get, '/feedback/f1', item) == 404
        assert self._read(get, '/feedback/f1/similar', item) == 404

    def test_from_its_own_forms_pages_it_is_read(self, get):
        assert self._read(get, '/feedback/f1', self._item(REVIEWS[2], 'form_frm_app'), form='frm_app') == 200

    @pytest.mark.parametrize('form', ['frm_other', '', 'form_frm_app'])
    def test_naming_another_form_finds_nothing(self, get, form):
        assert self._read(get, '/feedback/f1', self._item(REVIEWS[2], 'form_frm_app'), form=form) == 404

    def test_a_customers_review_is_read_by_id_with_or_without_a_form(self, get):
        review = self._item(REVIEWS[0])
        assert self._read(get, '/feedback/w1', review) == 200
        assert self._read(get, '/feedback/w1', review, form='x') == 200
