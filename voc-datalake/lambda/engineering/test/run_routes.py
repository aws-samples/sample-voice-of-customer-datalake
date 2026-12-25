"""Test support: a run's routing row on the ``voc-engineering`` table (shared/engineering_run_scopes.py, the workspace a
run was started in), and the warm container's cache of those rows emptied around a test."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

from engineering.board.test.table import TABLE
from shared import engineering_run_scopes as run_scopes


def put_route(dynamo: Any, run_id: str, ws: str) -> None:
    """Run ``run_id``'s routing row naming ``ws``, as its start in ``ws`` writes it (a low-level client)."""
    dynamo.put_item(TableName=TABLE, Item={name: {'S': value}
                                           for name, value in run_scopes.route_item(run_id, ws, 'at').items()})


@pytest.fixture
def fresh_run_routes() -> Iterator[None]:
    """The warm container's routing rows forgotten before the test and after it: a fresh start each time (a test module
    uses it by name, ``pytestmark = pytest.mark.usefixtures('fresh_run_routes')``)."""
    run_scopes._cache.clear()
    yield
    run_scopes._cache.clear()
