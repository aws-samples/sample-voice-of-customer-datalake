"""A feedback selection's subcategory pairs (shared/subcategory_scope.py, 8.00.00): an agent's ``scope.subcategories``
carried to the persona, research and document jobs, so they read the subcategories it declares, never the whole
category; checked at the route, applied to every row of the job's read (``ItemFilters.subcategory_pairs``)."""
from typing import TYPE_CHECKING

import boto3
import moto
import pytest

from shared import api
from shared.document_feedback import document_feedback_filters, validated_feedback_lists
from shared.exceptions import ValidationError
from shared.feedback import context_query_args, feedback_context_exists, get_feedback_context
from shared.feedback_partitions import category_partition, date_partition, feedback_id_partition
from shared.item_filters import ItemFilters
from shared.subcategory_scope import (
    MAX_PAIR_TEXT_CHARS,
    MAX_PAIRS,
    stored_subcategory_pairs,
    subcategory_selection,
    validate_subcategory_pairs,
)
from shared.timestamps import now_iso

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.type_defs import GlobalSecondaryIndexTypeDef, ProjectionTypeDef

LATE = {'category': 'delivery', 'name': 'late'}
LOST = {'category': 'delivery', 'name': 'lost'}


def test_its_caps_are_the_selection_lists_ones():
    assert (MAX_PAIRS, MAX_PAIR_TEXT_CHARS) == (api.MAX_SELECTION_ENTRIES, api.MAX_SELECTION_ENTRY_CHARS)


def test_a_request_s_pairs_are_read_in_order_once_each_and_none_is_empty():
    assert validate_subcategory_pairs([LATE, LOST, LATE], 'subcategories') == [LATE, LOST]
    assert validate_subcategory_pairs(None, 'subcategories') == []


@pytest.mark.parametrize('value', [
    'late', [{'category': 'delivery'}], [{'category': 'delivery', 'name': ''}], [{**LATE, 'extra': 1}],
    [{'category': 3, 'name': 'late'}], [{'category': 'delivery', 'name': 'x' * (MAX_PAIR_TEXT_CHARS + 1)}],
    [LATE] * (MAX_PAIRS + 1),
], ids=['no-list', 'no-name', 'empty-name', 'extra-key', 'not-text', 'too-long', 'too-many'])
def test_a_malformed_selection_is_refused_naming_its_field(value):
    with pytest.raises(ValidationError, match='feedback_subcategories'):
        validate_subcategory_pairs(value, 'feedback_subcategories')


def test_a_persona_or_research_request_names_them_only_when_it_has_some():
    assert subcategory_selection({'subcategories': [LATE]}) == {'subcategories': [LATE]}
    assert subcategory_selection({}) == {}
    assert subcategory_selection({'subcategories': []}) == {}
    with pytest.raises(ValidationError):
        subcategory_selection({'subcategories': 'late'})


def test_a_stored_selection_s_pairs_skip_what_is_no_pair():
    assert stored_subcategory_pairs([LATE, 'late', {'category': 'delivery'}, LATE]) == (('delivery', 'late'),)
    assert stored_subcategory_pairs(None) == ()


class TestTheReadAppliesThemToEachRow:
    FILTERS = ItemFilters(subcategory_pairs=(('delivery', 'late'), ('delivery', 'lost')))

    @pytest.mark.parametrize(('item', 'admitted'), [
        ({'category': 'delivery', 'subcategory': 'late'}, True),
        ({'category': 'delivery', 'subcategory': 'lost'}, True),
        ({'category': 'delivery', 'subcategory': 'damaged'}, False),
        ({'category': 'delivery'}, False),
        # A category no pair names is untouched: the selection's categories bound it.
        ({'category': 'billing', 'subcategory': 'refunds'}, True),
    ], ids=['late', 'lost', 'another-subcategory', 'no-subcategory', 'another-category'])
    def test_a_category_a_pair_names_admits_its_subcategories_only(self, item, admitted):
        assert self.FILTERS.admits(item) is admitted

    def test_pairs_make_the_filters_active(self):
        assert self.FILTERS.active is True
        assert ItemFilters().active is False

    def test_a_job_s_stored_filters_carry_them_into_its_read(self):
        args = context_query_args({'categories': ['delivery'], 'subcategories': [LATE]})
        assert args['item_filters'].subcategory_pairs == (('delivery', 'late'),)
        assert args['categories'] == ['delivery']
        assert context_query_args({'categories': ['delivery']})['item_filters'].subcategory_pairs == ()


def test_a_document_s_pairs_are_checked_with_its_lists_and_reach_its_filters():
    assert validated_feedback_lists({'feedback_subcategories': [LATE]}) == {'feedback_subcategories': [LATE]}
    assert document_feedback_filters({'feedback_categories': ['delivery'],
                                      'feedback_subcategories': [LATE]})['subcategories'] == [LATE]
    assert document_feedback_filters({})['subcategories'] == []
    with pytest.raises(ValidationError, match='feedback_subcategories'):
        validated_feedback_lists({'feedback_subcategories': [{'category': 'delivery'}]})


class TestAJobReadOnAProjectingTable:
    """8.00.00 review (metrics-feedback-05): the pool's rows are projected (``POOL_FIELDS``) before the pairs judge
    them, so the projection carries ``subcategory``; in moto, which applies the projection, a pair-scoped read finds
    its subcategory's reviews, and the pre-check says so."""

    @pytest.fixture
    def table(self):
        with moto.mock_aws():
            full: ProjectionTypeDef = {'ProjectionType': 'ALL'}
            names = ('pk', 'sk', 'gsi1pk', 'gsi1sk', 'gsi2pk', 'gsi2sk', 'gsi4pk')
            ranged: list[GlobalSecondaryIndexTypeDef] = [
                {'IndexName': f'gsi{n}-{label}', 'Projection': full, 'KeySchema': [
                    {'AttributeName': f'gsi{n}pk', 'KeyType': 'HASH'},
                    {'AttributeName': f'gsi{n}sk', 'KeyType': 'RANGE'}]}
                for n, label in ((1, 'by-date'), (2, 'by-category'))
            ]
            by_id: GlobalSecondaryIndexTypeDef = {'IndexName': 'gsi4-by-feedback-id', 'Projection': full,
                                                  'KeySchema': [{'AttributeName': 'gsi4pk', 'KeyType': 'HASH'}]}
            created = boto3.resource('dynamodb', region_name='us-east-1').create_table(
                TableName='feedback', BillingMode='PAY_PER_REQUEST',
                KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
                AttributeDefinitions=[{'AttributeName': name, 'AttributeType': 'S'} for name in names],
                GlobalSecondaryIndexes=[*ranged, by_id])
            at = now_iso()
            day = at[:10]
            for word, subcategory in (('late-one', 'late'), ('lost-one', 'lost')):
                created.put_item(Item={
                    'pk': 'SOURCE#web', 'sk': f'FEEDBACK#{word}', 'feedback_id': word, 'date': day,
                    'gsi1pk': date_partition(None, day), 'gsi1sk': f'{at}#{word}',
                    'gsi2pk': category_partition(None, 'delivery'), 'gsi2sk': f'{at}#{word}',
                    'gsi4pk': feedback_id_partition(None, word), 'source_platform': 'web', 'category': 'delivery',
                    'subcategory': subcategory, 'sentiment_label': 'negative', 'original_text': word})
            yield created

    def test_the_pairs_subcategory_s_reviews_are_read_and_the_rest_of_its_category_is_not(self, table):
        filters = {'days': 1, 'categories': ['delivery'], 'subcategories': [LATE]}
        assert [item['feedback_id'] for item in get_feedback_context(table, filters, workspace=None)] == ['late-one']
        assert feedback_context_exists(table, filters, workspace=None) is True
