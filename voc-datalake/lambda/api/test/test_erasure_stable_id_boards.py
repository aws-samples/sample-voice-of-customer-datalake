"""POST /settings/erasure: a restart switching between an unlimited erasure by email and one limited to the boards'
own source keeps the erasure's id, so its re-key secret (7.548.00, 7.544.00's follow-up;
api/settings_handler.py ``_continued_erasure``).

Both re-key the boards' +1s (jobs/retention/boards.py ``applies``: an erasure by email or, 8.00.00, G65, by name,
unlimited or limited to ``feature_requests``), so to the restart's lookup they are one erasure: a failed job of either
carries its id to a new job of the other. Any other source stays an erasure of its own (test_erasure_stable_id_source.py),
and so does another field.

In moto, through the route (the deployment's path).
"""
from __future__ import annotations

from typing import Final

import pytest
import test_erasure_stable_id as stable
import test_erasure_workspace_routes as routes

world, route = routes.world, routes.route   # (the module's fixtures: moto's tables and the route's caller)

BOARDS: Final = 'feature_requests'


def _sourced(source: str | None, base: dict[str, str] = stable.EMAIL) -> dict[str, str]:
    """The erasure ``base`` (by email by default), limited to ``source`` (None: unlimited)."""
    return base if source is None else {**base, 'source': source}


@pytest.mark.parametrize(('failed', 'started'), [(None, BOARDS), (BOARDS, None)],
                         ids=['unlimited failed, boards asked', 'boards failed, unlimited asked'])
def test_a_restart_between_unlimited_and_the_boards_keeps_the_id(world, route, failed, started):
    failed_row = {'erasure_id': stable.FIRST_ID, **({} if failed is None else {'source': failed})}
    stable._put(world[0], None, stable.FAILED_ID, 'failed', stable.EMAIL, **failed_row)

    restarted = stable._started(route, None, _sourced(started))['erasure_id']

    assert restarted == stable.FIRST_ID


@pytest.mark.parametrize(('failed', 'started'), [(None, BOARDS), (BOARDS, None)],
                         ids=['unlimited failed, boards asked', 'boards failed, unlimited asked'])
def test_an_erasure_by_author_and_its_boards_limited_twin_are_one_erasure(world, route, failed, started):
    """(8.00.00, G65) An erasure by name re-keys the boards too (shared/feature_requests_raw.py
    ``erasure_reaches_boards``), so, as for an email, the unlimited one and the one limited to the boards are one."""
    aggregates, _, _ = world
    author = {**stable.EMAIL, 'field': 'author', 'value': 'Dana'}
    failed_row = {'erasure_id': stable.FIRST_ID, **({} if failed is None else {'source': failed})}
    stable._put(aggregates, None, stable.FAILED_ID, 'failed', author, **failed_row)

    job = stable._started(route, None, _sourced(started, author))

    assert job['erasure_id'] == stable.FIRST_ID


def test_an_erasure_by_author_is_another_erasure_than_one_by_email(world, route):
    """The field stays part of the erasure: a failed erasure by name carries nothing to one by email."""
    aggregates, _, _ = world
    author = {**stable.EMAIL, 'field': 'author'}
    stable._put(aggregates, None, stable.FAILED_ID, 'failed', author, erasure_id=stable.FIRST_ID)

    job = stable._started(route, None, _sourced(BOARDS))

    assert job['erasure_id'] == job['job_id']
