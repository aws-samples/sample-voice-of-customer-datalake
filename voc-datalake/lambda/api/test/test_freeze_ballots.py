"""M3's freeze on the room votes (M3-2, 7.551.00; docs/multi-workspace.md, "The cut-over mark", step 1).

A phone's ballot on the deployment's board (a session no routing row names) answers the retryable 503
``deployment_moving`` and writes nothing; a workspace's session (its ``VOTE#`` routing row) goes on; the phone's
config read goes on. A facilitator's open on the deployment's board is refused too, with or without a header while
the projects' switch is off (the projects seam). Built on test_ballots_routes_workspace.py's world.
"""
from __future__ import annotations

import pytest
import test_ballots_routes_workspace as votes
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import ED, WS_A, seam_off

from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import MOVING

seam_world = votes.seam_world
world = votes.world
freeze = freeze_fixtures.freeze


def test_under_the_freeze_a_ballot_on_the_deployments_board_is_refused_and_writes_nothing(world, freeze):
    session_id = votes._open(world, DAN, votes.ROW_DEP, None)
    freeze(True)
    before = votes._items(world)
    assert world('POST', f'/voting-sessions/{session_id}/submit', None, body={'impact': 5}) == (503, MOVING)
    # A header on the public route changes nothing (the session's route decides).
    assert world('POST', f'/voting-sessions/{session_id}/submit', None, ws=WS_A, body={'impact': 5}) == (503, MOVING)
    assert votes._items(world) == before
    assert world('GET', f'/voting-sessions/{session_id}/config', None)[0] == 200


def test_under_the_freeze_a_ballot_on_a_workspaces_board_goes_on(world, freeze):
    session_id = votes._open(world, ED, votes.ROW_A, WS_A)
    freeze(True)
    status, answer = world('POST', f'/voting-sessions/{session_id}/submit', None, body={'reach': 4})
    assert status == 200, answer


#: Another workspace than WS_A, for the mark to name.
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


@pytest.mark.parametrize(('mark', 'refused'), [(WS_A, True), (OTHER, False)], ids=['marked', 'another-marked'])
def test_under_the_mark_a_ballot_on_the_marked_workspaces_board_is_refused_and_writes_nothing(world, freeze, mark,
                                                                                              refused):
    """The cut-over's mark (docs/multi-workspace.md, "The cut-over mark", step 4): a session routed to the marked
    workspace is refused as the deployment's; one routed to another workspace goes on."""
    assert OTHER != WS_A
    session_id = votes._open(world, ED, votes.ROW_A, WS_A)
    freeze(True, mark=mark)
    before = votes._items(world)
    status, answer = world('POST', f'/voting-sessions/{session_id}/submit', None, body={'reach': 4})
    if refused:
        assert ((status, answer), votes._items(world)) == ((503, MOVING), before)
    else:
        assert status == 200, answer


def test_under_the_freeze_an_unknown_session_is_answered_as_the_deployments(world, freeze):
    """No routing row names it, so it is read as the deployment's board, as before: refused the same way, so the
    answer tells no known session from an unknown one. A malformed id costs no read and is the unknown one's 404."""
    freeze(True)
    assert world('POST', f'/voting-sessions/{votes.SESSION_UNKNOWN}/submit', None, body={'impact': 3}) == (503, MOVING)
    status, answer = world('POST', '/voting-sessions/not-a-session/submit', None, body={'impact': 3})
    assert (status, answer['reason']) == (404, 'not_found')


def test_under_the_freeze_a_facilitators_open_on_the_deployments_board_is_refused(world, freeze):
    freeze(True)
    before = votes._items(world)
    body = {'row_id': votes.ROW_DEP, 'row_title': 'vote'}
    assert world('POST', '/voting-sessions', DAN, body=body) == (503, MOVING)
    with seam_off():
        assert world('POST', '/voting-sessions', DAN, ws=WS_A, body=body) == (503, MOVING)
    assert votes._items(world) == before
    # A workspace's open goes on (the switch on: the header is the workspace's).
    assert votes._open(world, ED, votes.ROW_A, WS_A)


def test_without_the_freeze_the_deployments_ballot_is_as_before(world, freeze):
    freeze(False)
    session_id = votes._open(world, DAN, votes.ROW_DEP, None)
    status, answer = world('POST', f'/voting-sessions/{session_id}/submit', None, body={'impact': 5})
    assert status == 200, answer
