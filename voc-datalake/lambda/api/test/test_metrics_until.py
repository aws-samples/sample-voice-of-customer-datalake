"""``until=YYYY-MM-DD`` (8.00.00, G231; shared/window_end.py): the routes the Categories page reads take a window that
ends on a past day, so the morning brief's release window opens as that range; every other route, and the review-date
basis, refuse it rather than answer a window ending today."""
from datetime import UTC, date, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
from feedback_page_fixtures import serve_page_by_key
from handler_events_fixtures import call_route
from test_metrics_handler_date_basis import _item

from metrics_handler import lambda_handler
from shared.exceptions import ValidationError
from shared.window_end import ENDING_PATHS, before_end, end_moment, parse_until

TODAY = datetime.now(UTC).date()


def _day(days_ago: int) -> str:
    return (TODAY - timedelta(days=days_ago)).isoformat()


class TestParsing:
    def test_no_until_is_a_window_ending_today(self):
        assert parse_until(None, TODAY, path='/feedback', review_basis=False) is None
        assert parse_until('', TODAY, path='/feedback', review_basis=False) is None

    def test_a_past_day_on_an_ending_route_is_that_day(self):
        assert parse_until(_day(3), TODAY, path='/feedback/search', review_basis=False) == TODAY - timedelta(days=3)

    @pytest.mark.parametrize('value', ['2026-13-01', '20260101', 'yesterday', 7])
    def test_a_malformed_day_is_a_400(self, value):
        with pytest.raises(ValidationError, match='YYYY-MM-DD'):
            parse_until(value, TODAY, path='/feedback', review_basis=False)

    def test_a_future_day_is_a_400(self):
        with pytest.raises(ValidationError, match='today at the latest'):
            parse_until((TODAY + timedelta(days=1)).isoformat(), TODAY, path='/feedback', review_basis=False)

    def test_another_route_and_the_review_basis_refuse_it(self):
        with pytest.raises(ValidationError, match='not supported'):
            parse_until(_day(1), TODAY, path='/metrics/summary', review_basis=False)
        with pytest.raises(ValidationError, match='imported date'):
            parse_until(_day(1), TODAY, path='/feedback', review_basis=True)

    def test_the_ending_routes_are_the_categories_pages_reads(self):
        assert ENDING_PATHS == {'/feedback', '/feedback/urgent', '/feedback/search', '/feedback/entities',
                                '/metrics/categories', '/metrics/sentiment'}

    def test_the_window_ends_on_the_day_and_later_items_are_left_out(self):
        assert end_moment(date(2026, 3, 4)).date() == date(2026, 3, 4)
        rows = [{'date': '2026-03-04'}, {'date': '2026-03-05'}, {}]
        assert before_end(rows, date(2026, 3, 4)) == [{'date': '2026-03-04'}]
        assert before_end(rows, None) == rows


class TestTheRoutes:
    @patch('metrics_handler.aggregates_table', new=MagicMock())
    @patch('metrics_handler.feedback_table')
    def test_the_category_index_is_cut_at_until(self, mock_fb, api_gateway_event, lambda_context):
        """The category index is time-unbounded: an item imported after `until` is left out, one before is kept."""
        items = [_item('after', imported_days_ago=1, written_days_ago=1),
                 _item('inside', imported_days_ago=4, written_days_ago=4)]
        mock_fb.query.return_value = {'Items': items}
        serve_page_by_key(mock_fb, items)
        _, body = call_route(lambda_handler, api_gateway_event, lambda_context, path='/feedback',
                             query_params={'days': '7', 'category': 'delivery', 'until': _day(3)})
        assert [item['feedback_id'] for item in body['items']] == ['inside']

    @patch('metrics_handler.aggregates_table', new=MagicMock())
    @patch('metrics_handler.feedback_table', new=MagicMock())
    def test_the_day_walk_starts_on_until(self, api_gateway_event, lambda_context):
        """Each day's partition the walk reads: the window's days ending on `until`, never today."""
        with patch('metrics_handler._query_partition', return_value=([], False)) as day_reads:
            call_route(lambda_handler, api_gateway_event, lambda_context, path='/feedback',
                       query_params={'days': '2', 'until': _day(5)})
        partitions = [str(call.args[2]) for call in day_reads.call_args_list]
        assert partitions == [f'DATE#{_day(5)}', f'DATE#{_day(6)}']

    @pytest.mark.parametrize(('path', 'query'), [
        ('/metrics/summary', {'days': '7', 'until': _day(2)}),
        ('/feedback', {'days': '7', 'until': _day(2), 'date_basis': 'review'}),
        ('/feedback', {'days': '7', 'until': (TODAY + timedelta(days=2)).isoformat()}),
    ])
    @patch('metrics_handler.aggregates_table', new=MagicMock())
    @patch('metrics_handler.feedback_table', new=MagicMock())
    def test_a_window_it_cannot_end_there_is_a_400(self, api_gateway_event, lambda_context, path, query):
        response, _ = call_route(lambda_handler, api_gateway_event, lambda_context, path=path, query_params=query)
        assert response['statusCode'] == 400
