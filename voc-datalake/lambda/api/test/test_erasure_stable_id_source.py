"""POST /settings/erasure: a restart carries the failed job's erasure id only for the same source (7.544.00, 7.538.00's
follow-up from train 40's carry; api/settings_handler.py ``_continued_erasure``).

An erasure is the value hash, the field AND the source: a failed job of the same address limited to one source, or not
limited at all, is another erasure, so a new job of the other kind gets an id of its own.

In moto, through the route (the deployment's path, where a whole erasure may name a source).
"""
from __future__ import annotations

from typing import Final

import pytest
import test_erasure_stable_id as stable
import test_erasure_workspace_routes as routes

world, route = routes.world, routes.route   # (the module's fixtures: moto's tables and the route's caller)

SOURCE: Final = 'webscraper'


@pytest.mark.parametrize(('failed', 'started'), [(SOURCE, None), (None, SOURCE)],
                         ids=['a source failed, none asked', 'none failed, a source asked'])
def test_a_failure_of_another_source_gives_a_new_id(world, route, failed, started):
    aggregates, _, _ = world
    stable._put(aggregates, None, stable.FAILED_ID, 'failed', stable.EMAIL, erasure_id=stable.FIRST_ID,
                **({'source': failed} if failed else {}))
    body = {**stable.EMAIL, **({'source': started} if started else {})}

    job = stable._started(route, None, body)

    assert job['erasure_id'] == job['job_id']


def test_a_failure_of_the_same_source_is_carried(world, route):
    aggregates, _, _ = world
    stable._put(aggregates, None, stable.FAILED_ID, 'failed', stable.EMAIL, erasure_id=stable.FIRST_ID, source=SOURCE)

    job = stable._started(route, None, {**stable.EMAIL, 'source': SOURCE})

    assert job['erasure_id'] == stable.FIRST_ID
