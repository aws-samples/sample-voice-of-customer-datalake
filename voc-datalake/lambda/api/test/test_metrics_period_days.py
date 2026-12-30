"""What ``period_days`` means on every ``/metrics/*`` answer (8.00.00 live run: ``/metrics/sources?days=30`` in a
workspace made that morning answered ``period_days: 1``, which read as a wrong window).

It is the number of days the answer covers: the requested ``days`` held to the scope's data history (the
earliest-data watermark, ``METRIC#meta`` / ``earliest_date``, inclusive), so a scope whose first review arrived today
covers 1 day, whatever window was asked for (``shared/api.py`` ``effective_window_days``). Not a bug: the field says
how far back there was anything to count. These cases pin it on the live route."""
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
from handler_events_fixtures import call_route

pytestmark = pytest.mark.usefixtures('deployment_wide_metrics_request')


def _day(days_ago: int) -> str:
    return (datetime.now(UTC) - timedelta(days=days_ago)).strftime('%Y-%m-%d')


def _sources(agg: MagicMock, api_gateway_event, lambda_context, *, history_days_ago: int) -> dict:
    """``GET /metrics/sources?days=30`` with the data's history starting ``history_days_ago`` days ago."""
    from metrics_handler import lambda_handler
    agg.get_item.return_value = {'Item': {'pk': 'METRIC#meta', 'sk': 'earliest_date', 'date': _day(history_days_ago)}}
    agg.query.return_value = {'Items': [
        {'pk': 'METRIC#daily_source#app_reviews_ios', 'sk': _day(0), 'count': 250},
        {'pk': 'METRIC#daily_source#app_reviews_android', 'sk': _day(0), 'count': 500},
    ]}
    _, body = call_route(lambda_handler, api_gateway_event, lambda_context, method='GET', path='/metrics/sources',
                         query_params={'days': '30'})
    return body


@pytest.mark.parametrize(('history_days_ago', 'period_days'), [
    (0, 1),      # the live case: the workspace's first reviews arrived today
    (9, 10),     # a history shorter than the request: the history, today included
    (400, 30),   # a longer one: the request
])
@patch('metrics_handler.feedback_table', new=MagicMock())
@patch('metrics_handler.aggregates_table')
def test_period_days_is_the_requested_window_held_to_the_datas_history(
        agg, api_gateway_event, lambda_context, history_days_ago, period_days):
    body = _sources(agg, api_gateway_event, lambda_context, history_days_ago=history_days_ago)

    assert body['period_days'] == period_days
    # Whatever it says, every review of the window is counted.
    assert body['sources'] == {'app_reviews_android': 500, 'app_reviews_ios': 250}
