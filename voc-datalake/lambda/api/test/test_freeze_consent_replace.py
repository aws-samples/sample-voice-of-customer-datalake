"""The OAuth consent during M3's freeze (the owner's yes of 12-15 15:30; voc-lead's 15:31; train 62, 7.603.00): a
consent replaces the person's grant for its client whatever workspace that grant named (one grant per person and
client), so while the freeze stands, one approved in another workspace that would replace a grant naming the marked
workspace or the deployment refuses with the freeze's retryable 503, the grant unchanged. A consent that replaces
nothing, or another workspace's grant, goes through; without the freeze nothing changes. Through the real route
(``mcp_tokens_handler``, its middleware included), on moto."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from unittest.mock import patch
from urllib.parse import urlencode

import pytest
from global_mcp_oauth_world import oauth_world
from moto_helpers import rest_event

import mcp_tokens_handler as h
from shared import mcp_oauth_grants as grants
from shared import mcp_workspace_pin
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import MOVING
from shared.test.mcp_oauth_fixtures import CLIENTS
from shared.workspace import WorkspaceContext

freeze = freeze_fixtures.freeze

MARKED = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DM'   # the workspace M3's mark names (default)
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'    # another workspace the person belongs to
REDIRECT = 'http://127.0.0.1:5000/oauth/callback'


@pytest.fixture
def oauth(lambda_context) -> Any:
    with oauth_world(lambda_context) as built:
        yield built


def _inside_other(sub: str):
    """The consent resolves to OTHER, as ``sub``'s editor membership there."""
    def resolved(_event, _public_error, **_options):
        return WorkspaceContext(ws=OTHER, role='editor', name='Other', slug='other', platform_admin=False, sub=sub)
    return patch.object(mcp_workspace_pin, 'request_workspace', resolved)


def _grant(oauth: Any, workspace: str | None) -> dict[str, Any]:
    """Alice's stored grant for the client, naming ``workspace`` (None: the deployment's)."""
    item = grants.grant_item(subject=oauth.world.subs['alice'], username='alice', is_admin=False,
                             client_id=CLIENTS['kiro'], client_kind='kiro', scope='read', project_id=None,
                             code_challenge='earlier', now=datetime(2026, 12, 1, tzinfo=UTC), workspace=workspace)
    oauth.world.projects.put_item(Item=item)
    return item


def _stored(oauth: Any) -> dict[str, Any] | None:
    key = {'pk': 'MCPGTOKEN', 'sk': f"TOKEN#{grants.grant_id(oauth.world.subs['alice'], CLIENTS['kiro'])}"}
    return oauth.world.projects.get_item(Key=key, ConsistentRead=True).get('Item')


def _consent_in_other(oauth: Any) -> tuple[int, dict[str, Any]]:
    query = oauth.authorize_query(CLIENTS['kiro'], REDIRECT)
    event = rest_event('POST', '/connect/oauth/consent', claims=oauth.world.claims('alice'),
                       body={'authorize_query': urlencode(query), 'scope': 'read'})
    event['headers']['X-Workspace-Id'] = OTHER
    with _inside_other(oauth.world.subs['alice']):
        response = h.lambda_handler(event, oauth.world.context)
    return response['statusCode'], json.loads(response['body'])


@pytest.mark.parametrize('named', [MARKED, None], ids=['the-marked-workspaces', 'the-deployments'])
def test_under_the_freeze_a_consent_replacing_a_frozen_grant_refuses_with_the_freezes_503(oauth, freeze, named):
    freeze(True, mark=MARKED)
    before = _grant(oauth, named)

    assert _consent_in_other(oauth) == (503, MOVING)
    assert _stored(oauth) == before   # the grant left as it was


def test_under_the_freeze_a_consent_that_replaces_nothing_goes_through(oauth, freeze):
    freeze(True, mark=MARKED)

    status, body = _consent_in_other(oauth)

    assert status == 200, body
    assert (_stored(oauth) or {}).get('workspace') == OTHER


def test_under_the_freeze_a_consent_replacing_another_workspaces_grant_goes_through(oauth, freeze):
    freeze(True, mark=MARKED)
    before = _grant(oauth, OTHER)

    status, body = _consent_in_other(oauth)

    assert status == 200, body
    stored = _stored(oauth) or {}
    assert stored.get('workspace') == OTHER
    assert stored.get('consent_challenge_sha256') != before['consent_challenge_sha256']   # replaced by this consent


def test_without_the_freeze_a_consent_replaces_any_grant_as_before(oauth, freeze):
    freeze(False, mark=MARKED)   # after the move: the mark, no freeze
    _grant(oauth, MARKED)

    status, body = _consent_in_other(oauth)

    assert status == 200, body
    assert (_stored(oauth) or {}).get('workspace') == OTHER


def _counting_grant_reads():
    """The route's read of the grant a consent would replace (``store.replaced_grant``), counted; it still reads."""
    from shared import mcp_oauth_consent_routes as routes
    reads: list[str] = []
    real = routes.store.replaced_grant

    def counted(table, grant_id):
        reads.append(grant_id)
        return real(table, grant_id)
    return reads, patch.object(routes.store, 'replaced_grant', counted)


def test_without_the_freeze_a_consent_reads_no_grant_it_would_replace(oauth, freeze):
    """(7.610.00, the owner's follow-up 2) The freeze is asked first: with none standing nothing is read, so a consent
    pays no strongly consistent read of the grant it replaces; under the freeze it reads it, to judge it."""
    freeze(False, mark=MARKED)
    _grant(oauth, MARKED)
    reads, counting = _counting_grant_reads()
    with counting:
        status, body = _consent_in_other(oauth)

    assert (status, reads) == (200, []), body


def test_under_the_freeze_a_consent_reads_the_grant_it_would_replace(oauth, freeze):
    freeze(True, mark=MARKED)
    _grant(oauth, OTHER)
    reads, counting = _counting_grant_reads()
    with counting:
        status, body = _consent_in_other(oauth)

    assert (status, len(reads)) == (200, 1), body
