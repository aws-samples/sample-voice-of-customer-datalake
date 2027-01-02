"""M3's freeze on the projects API and a review link's reviewers (M3-2, 7.551.00; docs/multi-workspace.md, "The
cut-over mark", step 1).

While the projects' switch is off (``RESOLVE``, every deployment M3 moves), every projects write is the deployment's,
with a header or without: under the freeze each answers the retryable 503 ``deployment_moving`` and writes nothing
(the resolver's middleware without a header, the projects seam with one). Reads go on, and so does the posted read
(the chat context). With the switch on, a workspace's write goes on. A reviewer's comment on the deployment's link is
refused; on a workspace's link it goes on. Without the freeze everything is as before.

Built on test_review_links_workspace.py's world (two workspaces with a project each, the deployment's beside them).
"""
from __future__ import annotations

from typing import Any

import pytest
import test_review_links_workspace as links
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import ED, P_A, P_DEP, WS_A, _rows, seam_off

from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import MOVING

comments_world = links.comments_world
decisions = links.decisions
seam_world = links.seam_world
world = links.world
freeze = freeze_fixtures.freeze
frozen = freeze_fixtures.frozen


@pytest.mark.usefixtures('frozen')
@pytest.mark.parametrize('ws', [None, WS_A], ids=['no-header', 'a-header'])
@pytest.mark.parametrize(('method', 'path', 'body'), [
    ('PUT', f'/projects/{P_DEP}', {'name': 'Renamed'}),
    ('POST', '/projects', {'name': 'New'}),
    ('DELETE', f'/projects/{P_DEP}', None),
], ids=['edit', 'create', 'delete'])
def test_under_the_freeze_a_deployment_projects_write_is_refused_and_writes_nothing(world, ws, method, path, body):
    before = _rows(world.table)
    with seam_off():
        assert world(method, path, DAN, ws=ws, body=body) == (503, MOVING)
    assert _rows(world.table) == before


@pytest.mark.usefixtures('frozen')
def test_under_the_freeze_the_projects_reads_and_the_posted_read_go_on(world):
    with seam_off():
        status, answer = world('GET', '/projects', DAN)
        assert (status, [p['project_id'] for p in answer['projects']]) == (200, [P_DEP])
        assert world('GET', f'/projects/{P_DEP}', DAN, ws=WS_A)[0] == 200
        before = _rows(world.table)
        status, answer = world('POST', f'/projects/{P_DEP}/chat-context', DAN, body={})
        assert status == 200, answer
        assert _rows(world.table) == before   # a read: nothing written


@pytest.mark.usefixtures('frozen')
@pytest.mark.parametrize('ws', [None, WS_A], ids=['no-header', 'a-header'])
@pytest.mark.parametrize('path', [
    f'/projects/{P_DEP}/personas/persona-1/voice-sessions', f'/projects/{P_DEP}/personas/persona-1/voice-sessions/s-1',
    f'/projects/{P_DEP}/product-interview/voice-sessions', f'/projects/{P_DEP}/product-interview/voice-sessions/s-1',
], ids=['persona-offer', 'persona-status', 'interview-offer', 'interview-status'])
def test_under_the_freeze_a_deployment_voice_get_that_saves_sessions_is_refused(world, ws, path):
    """The voice offers and a session's state are GETs that write the deployment's ``VOICE#`` rows
    (projects_handler.py ``_FRESH_READS``), so the freeze refuses them like writes, before anything is read."""
    before = _rows(world.table)
    with seam_off():
        assert world('GET', path, DAN, ws=ws) == (503, MOVING)
    assert _rows(world.table) == before


def test_the_gets_that_write_are_the_projects_apis_fresh_voice_reads():
    import projects_handler  # by its bundle name (test_freeze_route_inventory.py)
    from shared import deployment_freeze_routes as routes_table
    voice_gets = {f'{m} {t}' for m, t in projects_handler._FRESH_READS if m == 'GET' and 'voice-sessions' in t}
    assert len(voice_gets) == 4
    assert sorted(route for route in voice_gets if not routes_table.writes_on_read(route)) == []
    assert not routes_table.writes_on_read('GET /projects/voice/usage')
    assert not routes_table.writes_on_read('GET /projects/<project_id>/members/candidates')


@pytest.mark.usefixtures('frozen')
def test_under_the_freeze_a_workspaces_project_write_goes_on_with_the_switch_on(world):
    status, answer = world('PUT', f'/projects/{P_A}', ED, ws=WS_A, body={'name': 'Renamed'})
    assert status == 200, answer


def test_without_the_freeze_a_deployment_projects_write_is_as_before(world, frozen):
    frozen(False)
    with seam_off():
        assert world('PUT', f'/projects/{P_DEP}', DAN, ws=WS_A, body={'name': 'Renamed'})[0] == 200
        assert world('PUT', f'/projects/{P_DEP}', DAN, body={'name': 'Again'})[0] == 200


def _deployment_link(world: Any) -> str:
    with seam_off():
        return links._made(world, DAN, P_DEP, None)


def test_under_the_freeze_a_reviewers_comment_on_the_deployments_link_is_refused_and_writes_nothing(world, frozen):
    frozen(False)
    share_id = _deployment_link(world)
    status, answer = links._review(world, share_id, 'POST', '/comments', {'text': 'Before'})
    assert status == 200
    thread_id = answer['thread']['comment_id']
    frozen(True)
    before = _rows(world.table)
    assert links._review(world, share_id, 'POST', '/comments', {'text': 'During'}) == (503, MOVING)
    assert links._review(world, share_id, 'POST', f'/comments/{thread_id}/replies', {'text': 'During'}) == (503, MOVING)
    assert _rows(world.table) == before
    assert links._review(world, share_id)[0] == 200    # the read goes on


#: Another workspace than WS_A, for the mark to name.
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


@pytest.mark.parametrize('mark', [None, OTHER], ids=['no-mark', 'another-marked'])
def test_under_the_freeze_a_reviewers_comment_on_a_workspaces_link_goes_on(world, freeze, mark):
    assert OTHER != WS_A
    freeze(True, mark=mark)
    share_id = links._made(world, ED, P_A, WS_A)
    status, answer = links._review(world, share_id, 'POST', '/comments', {'text': 'Looks right'})
    assert status == 200, answer
    assert links._review(world, share_id, 'POST', f'/comments/{answer["thread"]["comment_id"]}/replies',
                         {'text': 'One more'})[0] == 200


def test_under_the_mark_a_reviewers_comment_on_the_marked_workspaces_link_is_refused_and_writes_nothing(world,
                                                                                                        freeze):
    """The cut-over's mark (docs/multi-workspace.md, "The cut-over mark", step 4): a link routed to the marked
    workspace is refused as the deployment's; its read goes on."""
    share_id = links._made(world, ED, P_A, WS_A)
    freeze(True, mark=WS_A)
    before = _rows(world.table)
    assert links._review(world, share_id, 'POST', '/comments', {'text': 'During'}) == (503, MOVING)
    assert _rows(world.table) == before
    assert links._review(world, share_id)[0] == 200
