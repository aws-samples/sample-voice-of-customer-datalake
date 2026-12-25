"""M3's freeze on the engagement API (M3-2, 7.551.00; docs/multi-workspace.md, "The cut-over mark", step 1).

``POST /unsubscribe`` goes through under the freeze, an opt-out as what removes access is (the owner, 2026-12-09): a
token of the deployment's, of any workspace's (the marked one's too) and an unknown one all answer 200, as without the
freeze. The
participants are split per workspace since 8.00.00: a write naming no workspace is refused, one naming another
workspace goes on to its route (the boards and a request's edits act in the request's workspace since 7.455.00, a new
request and a +1 since 7.557.00, Promote since 8.00.00: test_freeze_workspace_scoped_routes.py).
"""
from __future__ import annotations

import json

import pytest
import test_engagement_workspace as engagement
from engagement_fixtures import USER, event
from test_engagement_workspace import PERSON, TOKEN, WS_A, A, B

from shared.participants_asks import UNSUBSCRIBE_SK, token_key
from shared.participants_store import get_person
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import MOVING
from shared.ws_repo import WORKSPACE_FIELD

world = engagement.world
freeze = freeze_fixtures.freeze
frozen = freeze_fixtures.frozen


def _statuses(world) -> dict:
    return {scope: (get_person(world.participants, PERSON, workspace=scope) or {}).get('status')
            for scope in (None, A, B)}


def _post(lambda_context, path: str, *, claims=None, ws: str | None = None, **kwargs) -> tuple[int, dict, dict]:
    import engagement_handler
    request = event('POST', path, claims=claims, **kwargs)
    if ws is not None:
        request['headers']['X-Workspace-Id'] = ws
    response = engagement_handler.lambda_handler(request, lambda_context)
    return response['statusCode'], json.loads(response['body']), response.get('multiValueHeaders') or {}


@pytest.mark.usefixtures('frozen')
@pytest.mark.parametrize('stored', [True, False], ids=['the-deployments-token', 'an-unknown-token'])
def test_under_the_freeze_one_click_unsubscribe_goes_through(world, lambda_context, stored):
    """An opt-out removes access (the owner, 2026-12-09): a mail provider's one request is never retried, so it is
    not refused; an unknown token answers the same 200 and unsubscribes nobody."""
    if stored:
        world.participants.put_item(Item={**token_key(TOKEN, UNSUBSCRIBE_SK), 'person_id': PERSON})
    status, body, _headers = _post(lambda_context, '/unsubscribe', query={'t': TOKEN})
    assert (status, body) == (200, {'success': True})
    assert _statuses(world) == {None: 'unsubscribed' if stored else 'active', A: 'active', B: 'active'}


@pytest.mark.parametrize('mark', [None, WS_A], ids=['no-mark', 'marked'])
def test_under_the_freeze_a_workspaces_token_unsubscribes_its_person_the_marked_workspaces_too(world, lambda_context,
                                                                                               freeze, mark):
    freeze(True, mark=mark)
    world.participants.put_item(Item={**token_key(TOKEN, UNSUBSCRIBE_SK), 'person_id': PERSON, WORKSPACE_FIELD: WS_A})
    status, body, _headers = _post(lambda_context, '/unsubscribe', query={'t': TOKEN})
    assert ((status, body), _statuses(world)) == ((200, {'success': True}),
                                                  {None: 'active', A: 'unsubscribed', B: 'active'})


def test_without_the_freeze_the_deployments_token_unsubscribes_as_before(world, frozen, lambda_context):
    frozen(False)
    assert engagement._unsubscribe(world, lambda_context) == {None: 'unsubscribed', A: 'active', B: 'active'}


@pytest.mark.usefixtures('world', 'frozen')
@pytest.mark.parametrize('path', ['/participants/lists'])
def test_under_the_freeze_a_participants_write_naming_no_workspace_is_refused(lambda_context, path):
    """The deployment's own participants are frozen with the rest of its rows."""
    status, body, _headers = _post(lambda_context, path, claims=USER, body={'name': 'Pilot', 'title': 'Pilot'})
    assert (status, body) == (503, MOVING)


@pytest.mark.usefixtures('world', 'frozen')
@pytest.mark.parametrize('path', ['/participants/lists'])
def test_under_the_freeze_a_participants_write_naming_another_workspace_goes_on_to_its_route(lambda_context, path):
    """8.00.00: the participants are split per workspace, so a write naming a workspace other than the marked one is
    not the freeze's to refuse: it reaches its route, whose own checks answer (here a caller who is no member)."""
    status, body, _headers = _post(lambda_context, path, claims=USER, ws=WS_A,
                                   body={'name': 'Pilot', 'title': 'Pilot'})
    assert (status, body) != (503, MOVING)
