"""shared/form_submission_cap.py: a public form's daily submission cap (8.00.00, G25), against moto; an admin's raised
limit per form (G25's follow-up)."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from moto import mock_aws

from shared import form_submission_cap as cap
from shared.exceptions import TooManyRequestsError, ValidationError
from shared.test.moto_tables import create_pk_sk_table

NOW = datetime(2026, 12, 26, 9, 30, tzinfo=UTC)
#: A form that keeps the default limit, and one an admin raised (as DynamoDB hands it back: a Decimal).
PLAIN: dict = {}
RAISED = {cap.LIMIT_ATTRIBUTE: Decimal(25_000), cap.SET_BY_ATTRIBUTE: 'sub-ad', cap.SET_AT_ATTRIBUTE: 'at'}


@pytest.fixture
def aggregates():
    with mock_aws():
        yield create_pk_sk_table('aggregates')


def _count(table, form_id: str, now: datetime = NOW) -> int:
    item = table.get_item(Key=cap.submission_count_key(form_id, now)).get('Item') or {}
    return int(item.get('count', 0))


def test_each_response_counts_once_on_its_forms_row_of_the_day(aggregates):
    cap.count_submission(aggregates, PLAIN, 'ff_one', NOW)
    cap.count_submission(aggregates, PLAIN, 'ff_one', NOW)
    cap.count_submission(aggregates, PLAIN, 'ff_two', NOW)
    assert (_count(aggregates, 'ff_one'), _count(aggregates, 'ff_two')) == (2, 1)
    assert cap.submission_count_key('ff_one', NOW) == {'pk': 'FORMSUBMITS#ff_one#2026-12-26', 'sk': 'COUNT'}


def test_the_response_past_the_days_cap_is_a_429_the_widget_shows_and_another_form_is_untouched(aggregates):
    aggregates.put_item(Item={**cap.submission_count_key('ff_busy', NOW), 'count': cap.DEFAULT_DAILY_LIMIT})
    with pytest.raises(TooManyRequestsError, match='This form has taken all the answers it can today') as refused:
        cap.count_submission(aggregates, PLAIN, 'ff_busy', NOW)
    assert refused.value.code == cap.FORM_DAILY_LIMIT == 'form_daily_limit'
    assert _count(aggregates, 'ff_busy') == cap.DEFAULT_DAILY_LIMIT
    cap.count_submission(aggregates, PLAIN, 'ff_quiet', NOW)
    assert _count(aggregates, 'ff_quiet') == 1


def test_a_raised_form_counts_past_the_default_up_to_its_own_limit(aggregates):
    aggregates.put_item(Item={**cap.submission_count_key('ff_big', NOW), 'count': cap.DEFAULT_DAILY_LIMIT})
    cap.count_submission(aggregates, RAISED, 'ff_big', NOW)
    assert _count(aggregates, 'ff_big') == cap.DEFAULT_DAILY_LIMIT + 1
    aggregates.put_item(Item={**cap.submission_count_key('ff_big', NOW), 'count': 25_000})
    with pytest.raises(TooManyRequestsError):
        cap.count_submission(aggregates, RAISED, 'ff_big', NOW)


def test_a_new_utc_day_starts_a_new_count(aggregates):
    aggregates.put_item(Item={**cap.submission_count_key('ff_busy', NOW), 'count': cap.DEFAULT_DAILY_LIMIT})
    tomorrow = NOW + timedelta(days=1)
    cap.count_submission(aggregates, PLAIN, 'ff_busy', tomorrow)
    assert _count(aggregates, 'ff_busy', tomorrow) == 1


def test_the_row_expires_and_the_limits_are_ten_thousand_by_default_and_a_hundred_thousand_at_most(aggregates):
    cap.count_submission(aggregates, PLAIN, 'ff_one', NOW)
    item = aggregates.get_item(Key=cap.submission_count_key('ff_one', NOW))['Item']
    assert int(item['ttl']) == int((NOW + timedelta(days=2)).timestamp())
    assert (cap.DEFAULT_DAILY_LIMIT, cap.HIGHEST_DAILY_LIMIT) == (10_000, 100_000)


@pytest.mark.parametrize(('stored', 'limit'), [
    (Decimal(25_000), 25_000), (25_000, 25_000), (Decimal(100_000), 100_000), (Decimal(10_000), 10_000),
    # Never written by the route: each reads as the default, so a malformed row never raises the cap.
    (Decimal(100_001), 10_000), (Decimal(9_999), 10_000), (Decimal('25000.5'), 10_000), ('25000', 10_000),
    (True, 10_000), (None, 10_000),
])
def test_a_forms_limit_is_its_stored_whole_number_in_range_else_the_default(stored, limit):
    assert cap.daily_limit_of({cap.LIMIT_ATTRIBUTE: stored}) == limit


def test_the_view_says_whether_it_was_raised_and_by_whom():
    assert cap.daily_limit_view(PLAIN) == {'limit': 10_000, 'default': 10_000, 'highest': 100_000, 'raised': False}
    assert cap.daily_limit_view(RAISED) == {'limit': 25_000, 'default': 10_000, 'highest': 100_000, 'raised': True,
                                            'set_by': 'sub-ad', 'set_at': 'at'}
    # A stamp left beside a default limit is not shown.
    assert 'set_by' not in cap.daily_limit_view({cap.SET_BY_ATTRIBUTE: 'sub-ad'})


@pytest.mark.parametrize('value', [10_000, 55_555, 100_000, None])
def test_a_request_takes_a_whole_number_in_range_or_null(value):
    assert cap.validated_daily_limit({'daily_limit': value}) == value


@pytest.mark.parametrize('body', [{}, {'daily_limit': 9_999}, {'daily_limit': 100_001}, {'daily_limit': True},
                                  {'daily_limit': '20000'}, {'daily_limit': 20_000.0}, {'daily_limit': [1]}])
def test_anything_else_is_a_400_naming_the_range(body):
    with pytest.raises(ValidationError) as refused:
        cap.validated_daily_limit(body)
    assert refused.value.code == cap.LIMIT_OUT_OF_RANGE


def test_the_update_stores_or_removes_the_limit_with_who_and_when_and_never_the_save_count():
    raised = cap.limit_update(30_000, 'sub-ad', 'now')
    assert raised['UpdateExpression'] == ('SET #limit = :limit, #by = :actor, #at = :now, updated_at = :now, '
                                          'updated_by = :actor')
    assert raised['ExpressionAttributeValues'] == {':limit': 30_000, ':actor': 'sub-ad', ':now': 'now'}
    back = cap.limit_update(None, 'sub-ad', 'now')
    assert back['UpdateExpression'] == 'SET updated_at = :now, updated_by = :actor REMOVE #limit, #by, #at'
    assert ':limit' not in back['ExpressionAttributeValues']
    for update in (raised, back):
        assert update['ConditionExpression'] == 'attribute_exists(sk)'
        assert 'write_count' not in update['UpdateExpression']
