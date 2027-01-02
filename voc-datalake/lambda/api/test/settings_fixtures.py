"""The settings API suites' voc-aggregates: a moto table the settings handler reads and writes."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any
from unittest.mock import patch

from handler_events_fixtures import call_route
from moto import mock_aws

import settings_handler
from shared.test.moto_tables import create_pk_sk_table


def settings_route(path: str, claims: dict[str, str]) -> Callable[..., tuple[dict, Any]]:
    """``call(api_gateway_event, lambda_context, method, body=None, claims=claims)``: one request to the settings API's
    ``path`` (its response and decoded body)."""
    def call(api_gateway_event: Any, lambda_context: Any, method: str, body: dict | None = None,
             claims: dict[str, str] = claims) -> tuple[dict, Any]:
        return call_route(settings_handler.lambda_handler, api_gateway_event, lambda_context, method=method,
                          path=path, body=body, claims=claims)
    return call


def settings_aggregates(*items: dict[str, Any]) -> Iterator[Any]:
    """A fixture's body (``yield from`` it): inside ``mock_aws``, voc-aggregates (``test-aggregates``) holding
    ``items``, ``settings_handler.aggregates_table`` while the test runs; yields the table."""
    with mock_aws():
        table = create_pk_sk_table('test-aggregates')
        for item in items:
            table.put_item(Item=item)
        with patch.object(settings_handler, 'aggregates_table', table):
            yield table
