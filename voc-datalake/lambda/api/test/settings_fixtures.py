"""The settings API suites' voc-aggregates: a moto table the settings handler reads and writes."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

from moto import mock_aws

import settings_handler
from shared.test.moto_tables import create_pk_sk_table


def settings_aggregates(*items: dict[str, Any]) -> Iterator[Any]:
    """A fixture's body (``yield from`` it): inside ``mock_aws``, voc-aggregates (``test-aggregates``) holding
    ``items``, ``settings_handler.aggregates_table`` while the test runs; yields the table."""
    with mock_aws():
        table = create_pk_sk_table('test-aggregates')
        for item in items:
            table.put_item(Item=item)
        with patch.object(settings_handler, 'aggregates_table', table):
            yield table
