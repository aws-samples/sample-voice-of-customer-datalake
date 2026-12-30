"""Builders for the category-access handler tests."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

from shared.category_access import access_key

RESTRICTED_SUB = 'sub-restricted'
RESTRICTED_CLAIMS = {'sub': RESTRICTED_SUB, 'cognito:groups': 'users', 'cognito:username': 'rita'}
CATEGORIES_CONFIG = {
    'pk': 'SETTINGS#categories', 'sk': 'config',
    'categories': [{'name': 'delivery'}, {'name': 'billing'}, {'name': 'app'}],
}


def aggregates_with(*items: dict) -> MagicMock:
    """A mock aggregates table whose `get_item` answers from `items` by (pk, sk)."""
    rows = {(item['pk'], item['sk']): item for item in items}
    table = MagicMock()

    def get_item(Key, **_kwargs):
        row = rows.get((Key['pk'], Key['sk']))
        return {'Item': row} if row else {}

    table.get_item.side_effect = get_item
    table.query.return_value = {'Items': []}
    return table


def restricted_to(*categories: str) -> MagicMock:
    """Aggregates for a caller restricted to `categories`, with the categories config."""
    return aggregates_with(
        {**access_key(RESTRICTED_SUB, workspace=None), 'categories': list(categories)}, CATEGORIES_CONFIG)


def get_metrics_route(api_gateway_event: Any, lambda_context: Any, path: str, query: dict | None, *,
                      feedback_table: Any, aggregates: Any = None, claims: dict | None = None):
    """``GET path?query`` on the metrics handler over ``feedback_table`` and ``aggregates`` (default: an
    empty one), as ``claims`` when given; ``(response, body)`` like ``call_route``."""
    from handler_events_fixtures import call_route

    from metrics_handler import lambda_handler

    with patch('metrics_handler.feedback_table', feedback_table), \
            patch('metrics_handler.aggregates_table', aggregates or aggregates_with()):
        kwargs = {'claims': claims} if claims else {}
        return call_route(lambda_handler, api_gateway_event, lambda_context,
                          method='GET', path=path, query_params=query, **kwargs)
