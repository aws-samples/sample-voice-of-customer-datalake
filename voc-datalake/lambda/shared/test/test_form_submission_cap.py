"""shared/form_submission_cap.py: a public form's daily submission cap (8.00.00, G25), against moto."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from moto import mock_aws

from shared import form_submission_cap as cap
from shared.exceptions import TooManyRequestsError
from shared.test.moto_tables import create_pk_sk_table

NOW = datetime(2026, 12, 26, 9, 30, tzinfo=UTC)


@pytest.fixture
def aggregates():
    with mock_aws():
        yield create_pk_sk_table('aggregates')


def _count(table, form_id: str, now: datetime = NOW) -> int:
    item = table.get_item(Key=cap.submission_count_key(form_id, now)).get('Item') or {}
    return int(item.get('count', 0))


def test_each_response_counts_once_on_its_forms_row_of_the_day(aggregates):
    cap.count_submission(aggregates, 'ff_one', NOW)
    cap.count_submission(aggregates, 'ff_one', NOW)
    cap.count_submission(aggregates, 'ff_two', NOW)
    assert (_count(aggregates, 'ff_one'), _count(aggregates, 'ff_two')) == (2, 1)
    assert cap.submission_count_key('ff_one', NOW) == {'pk': 'FORMSUBMITS#ff_one#2026-12-26', 'sk': 'COUNT'}


def test_the_response_past_the_days_cap_is_a_429_the_widget_shows_and_another_form_is_untouched(aggregates):
    aggregates.put_item(Item={**cap.submission_count_key('ff_busy', NOW), 'count': cap.MAX_SUBMISSIONS_PER_FORM_DAY})
    with pytest.raises(TooManyRequestsError, match='This form has taken all the answers it can today') as refused:
        cap.count_submission(aggregates, 'ff_busy', NOW)
    assert refused.value.code == cap.FORM_DAILY_LIMIT == 'form_daily_limit'
    assert _count(aggregates, 'ff_busy') == cap.MAX_SUBMISSIONS_PER_FORM_DAY
    cap.count_submission(aggregates, 'ff_quiet', NOW)
    assert _count(aggregates, 'ff_quiet') == 1


def test_a_new_utc_day_starts_a_new_count(aggregates):
    aggregates.put_item(Item={**cap.submission_count_key('ff_busy', NOW), 'count': cap.MAX_SUBMISSIONS_PER_FORM_DAY})
    tomorrow = NOW + timedelta(days=1)
    cap.count_submission(aggregates, 'ff_busy', tomorrow)
    assert _count(aggregates, 'ff_busy', tomorrow) == 1


def test_the_row_expires_and_the_cap_is_ten_thousand_a_day(aggregates):
    cap.count_submission(aggregates, 'ff_one', NOW)
    item = aggregates.get_item(Key=cap.submission_count_key('ff_one', NOW))['Item']
    assert int(item['ttl']) == int((NOW + timedelta(days=2)).timestamp())
    assert cap.MAX_SUBMISSIONS_PER_FORM_DAY == 10_000
