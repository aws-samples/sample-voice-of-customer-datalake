"""``scripts/workspaces/migration_unroute.py``'s report of a stopped undo (7.537.00's carry follow-up): a stop names
the routes its own pass finished, with that pass's counts, and no other (before, a stop in the writes also listed the
later routes with the check pass's counts, as if they had been written). Its world is test_migration_routes_unroute.py's
(moto, the real routes applied first), taken from there so that file and its registered tests stay as they are."""
from __future__ import annotations

from dataclasses import replace

from shared.test.routes_fixtures import (  # noqa: F401  (fixtures, taken by name)
    routes,
    tables,
)
from shared.test.test_migration_routes_unroute import (  # noqa: F401  (fixtures and the world's rows, by name)
    AGGREGATE_ROWS,
    KEY,
    NOW,
    PARTICIPANT_ROWS,
    ROWS,
    SHARE,
    WS,
    _routed,
    _undo,
    _undone_without_the_saved_link,
    unroute,
    world,
)

WRITTEN_FIRST = ('tokens', 'participant-tokens', 'plans', 'voice-sessions', 'forms')


def test_a_stop_in_the_writes_reports_only_the_routes_it_wrote(routes, unroute, world):
    """The writes stop at ``review-links`` (its put-back's condition fails): the report names the five routes the
    writes finished, each ``unrouted``, and never ``review-links``' check counts as if it had been written."""
    _routed(routes, world)
    answer = unroute.unroute(replace(world['store'], put_back=lambda _back: False), WS, KEY, apply=True,
                             now=NOW.timestamp)
    assert (answer.get('stopped_at'), answer.get('checked')) == ('review-links', False)
    assert {route: counts.get('outcome') for route, counts in answer.get('routes', {}).items()} == dict.fromkeys(
        WRITTEN_FIRST, 'unrouted')


def test_a_stop_in_the_checks_reports_the_routes_it_checked_as_checks(routes, unroute, world):
    answer = _undone_without_the_saved_link(routes, unroute, world)
    assert (answer.get('stopped_at'), answer.get('checked')) == ('review-links', True)
    assert {route: counts.get('outcome') for route, counts in answer.get('routes', {}).items()} == dict.fromkeys(
        WRITTEN_FIRST, 'would_unroute')
