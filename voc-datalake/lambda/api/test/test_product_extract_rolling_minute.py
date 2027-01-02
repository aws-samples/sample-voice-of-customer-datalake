"""The product extract's per-minute limit is a rolling 60 s (7.135.00, shared/product_proposals.py): a second extract
0.2 s later across a UTC minute boundary is still a 429, one 61 s (or exactly 60 s) later passes, one 59.999 s later
is a 429, and the daily cap still stops the
eleventh of the day. The routes, tables and project are test_product_proposal_routes.py's."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from test_product_proposal_routes import EDITOR, EXTRACT, PROJECT, _frozen_at, _jobs, _lock
from test_product_proposal_routes import call as routes_call
from test_product_proposal_routes import project as routes_project
from test_product_proposal_routes import tables as routes_tables

# The routes' fixtures, under their own names so pytest finds them here.
tables = routes_tables
project = routes_project
call = routes_call


def _noon_plus(second: float) -> datetime:
    return datetime(2026, 11, 29, 12, 0, tzinfo=UTC) + timedelta(seconds=second)


def _extract_and_finish(call: Any, tables: Any) -> int:
    """One extract by the editor, its lock then released as the finished job releases it: the status it answered."""
    status = call(EDITOR, 'POST', EXTRACT, {})[0]
    lock_id = _lock(tables[0]).get('lock_id')
    if lock_id is not None:
        from shared.product_proposals import release_lock
        release_lock(tables[0], PROJECT, lock_id, workspace=None)
    return status


@pytest.mark.usefixtures('project')
class TestTheExtract:
    def test_a_second_extract_0_2_seconds_later_across_a_minute_boundary_is_a_429(self, call, tables):
        """7.135.00: "at most 1 a minute" is a rolling 60 s, not the UTC calendar minute: 12:00:59.9 then 12:01:00.1
        counted in two minute keys and both passed."""
        with _frozen_at(59.9) as clock:
            assert _extract_and_finish(call, tables) == 202
            clock.move_to(_noon_plus(60.1))
            status, body, invoke = call(EDITOR, 'POST', EXTRACT, {})
        assert (status, body.get('code')) == (429, 'rate_limited')
        assert body['error'] == ('Too many extracts: at most 1 a minute and 10 a day per project, 20 a day per person. '
                                 'Try again later.')
        invoke.assert_not_called()
        assert 'lock_id' not in _lock(tables[0])

    def test_a_second_extract_61_seconds_later_passes(self, call, tables):
        with _frozen_at(30) as clock:
            assert _extract_and_finish(call, tables) == 202
            clock.move_to(_noon_plus(91))
            assert _extract_and_finish(call, tables) == 202
        assert len(_jobs(tables)) == 2

    def test_a_second_extract_exactly_60_seconds_later_passes(self, call, tables):
        """The window's edge: one exactly 60.0 s after the last is outside it (shared/aws.py's ``<=``)."""
        with _frozen_at(30) as clock:
            assert _extract_and_finish(call, tables) == 202
            clock.move_to(_noon_plus(90))
            assert _extract_and_finish(call, tables) == 202

    def test_a_second_extract_59_999_seconds_later_is_a_429(self, call, tables):
        """The window's edge: one 59.999 s after the last is still inside it."""
        with _frozen_at(30) as clock:
            assert _extract_and_finish(call, tables) == 202
            clock.move_to(_noon_plus(89.999))
            status, body, _invoke = call(EDITOR, 'POST', EXTRACT, {})
        assert (status, body.get('code')) == (429, 'rate_limited')

    def test_the_daily_cap_still_stops_the_eleventh_extract_of_the_day(self, call, tables):
        with _frozen_at(0) as clock:
            for index in range(10):
                clock.move_to(_noon_plus(61 * index))
                assert _extract_and_finish(call, tables) == 202
            clock.move_to(_noon_plus(61 * 10))
            status, body, _invoke = call(EDITOR, 'POST', EXTRACT, {})
        assert (status, body.get('code')) == (429, 'rate_limited')
        assert len(_jobs(tables)) == 10
