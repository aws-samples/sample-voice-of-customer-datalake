"""The daily email limits per scope (8.00.00; shared/participants_asks.py ``claim_send``, shared/participants_settings.py
``workspace_daily_max``, docs/participants.md).

Every scope sends from the deployment's one SES account, 5,000 emails a UTC day together (``COUNT``). Each scope's own
cap counts its own emails: a workspace's (``SCOPE#{ws}``) is at most the deployment's ``workspace_daily_max`` (1,000 by
default, set by the deployment's administrators only), and the deployment's own asks have their own count
(``SCOPE#deployment``), so one workspace's sends use up neither another workspace's cap nor the deployment's.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from engagement_fixtures import ADMIN, engagement_world, event, ok

from shared import participants_access
from shared.exceptions import TooManyRequestsError
from shared.participants_ask_routes import _check_capacity
from shared.participants_asks import DEPLOYMENT_DAILY_CEILING, claim_send
from shared.participants_intake import scope_settings
from shared.participants_settings import DEFAULT_WORKSPACE_DAILY_MAX, SETTINGS_KEY, settings_key
from shared.workspace import WorkspaceContext
from shared.ws_repo import WorkspaceScope

WS_A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
WS_B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')


@pytest.fixture
def world():
    with engagement_world() as built:
        yield built


def _day() -> str:
    return datetime.now(UTC).date().isoformat()


def _count(world, sk: str, value: int) -> None:
    world.participants.put_item(Item={'pk': f'SENDCOUNT#{_day()}', 'sk': sk, 'count': value})


def _cap(world, workspace: WorkspaceScope | None) -> int:
    return int(scope_settings(world.participants, workspace=workspace)['daily_send_cap'])


def _put_settings(lambda_context, body: dict, workspace: WorkspaceScope | None) -> tuple[int, dict]:
    import engagement_handler
    request = event('PUT', '/participants/settings', claims=ADMIN, body=body)
    resolved = None
    if workspace is not None:
        request['headers']['X-Workspace-Id'] = workspace.ws
        resolved = WorkspaceContext(ws=workspace.ws, role='admin', name='Team', slug='team', platform_admin=False,
                                    sub=ADMIN['sub'])
    with patch.object(participants_access, 'request_workspace', return_value=resolved):
        response = engagement_handler.lambda_handler(request, lambda_context)
    return response['statusCode'], json.loads(response['body'])


class TestAWorkspacesMaximum:
    def test_one_workspace_stops_at_its_maximum_while_another_still_sends(self, world):
        world.participants.put_item(Item={**SETTINGS_KEY, 'workspace_daily_max': 2})
        world.participants.put_item(Item={**settings_key(workspace=WS_A), 'daily_send_cap': 3000})
        assert _cap(world, WS_A) == 2
        sends = [claim_send(world.participants, _cap(world, WS_A), '', workspace=WS_A) for _ in range(3)]
        assert sends == [None, None, 'daily_cap']
        assert claim_send(world.participants, _cap(world, WS_B), '', workspace=WS_B) is None

    def test_the_default_maximum_is_a_thousand_and_a_lower_own_cap_holds(self, world):
        world.participants.put_item(Item={**settings_key(workspace=WS_A), 'daily_send_cap': 5000})
        world.participants.put_item(Item={**settings_key(workspace=WS_B), 'daily_send_cap': 40})
        assert (DEFAULT_WORKSPACE_DAILY_MAX, _cap(world, WS_A), _cap(world, WS_B)) == (1000, 1000, 40)
        assert scope_settings(world.participants, workspace=WS_A)['daily_send_max'] == 1000
        assert 'workspace_daily_max' not in scope_settings(world.participants, workspace=WS_A)

    def test_the_route_refuses_an_ask_over_the_workspaces_maximum(self, world):
        world.participants.put_item(Item={**SETTINGS_KEY, 'workspace_daily_max': 2})
        _count(world, f'SCOPE#{WS_A.ws}', 2)
        with pytest.raises(TooManyRequestsError, match='daily_cap'):
            _check_capacity(world.participants, 1, '', WS_A)
        _check_capacity(world.participants, 1, '', WS_B)


class TestTheDeploymentsTotal:
    def test_every_scope_together_still_stops_at_five_thousand(self, world):
        _count(world, 'COUNT', DEPLOYMENT_DAILY_CEILING - 1)
        assert claim_send(world.participants, 1000, '', workspace=WS_A) is None
        assert claim_send(world.participants, 1000, '', workspace=WS_B) == 'daily_cap'
        assert claim_send(world.participants, 500, '', workspace=None) == 'daily_cap'
        counts = {row['sk']: int(row['count']) for row in world.participants.scan()['Items']
                  if row['pk'].startswith('SENDCOUNT#')}
        assert counts == {'COUNT': DEPLOYMENT_DAILY_CEILING, f'SCOPE#{WS_A.ws}': 1, f'SCOPE#{WS_B.ws}': 0,
                          'SCOPE#deployment': 0}

    def test_the_route_refuses_an_ask_of_the_deployment_over_the_total(self, world):
        _count(world, 'COUNT', DEPLOYMENT_DAILY_CEILING)
        with pytest.raises(TooManyRequestsError, match='daily_cap'):
            _check_capacity(world.participants, 1, '', None)


class TestTheDeploymentsOwnSends:
    def test_are_counted_apart_from_the_workspaces(self, world):
        # 900 emails of workspaces today: the deployment's own cap (500) is its own sends' only
        _count(world, 'COUNT', 900)
        _count(world, f'SCOPE#{WS_A.ws}', 900)
        assert claim_send(world.participants, _cap(world, None), '', workspace=None) is None
        _count(world, 'SCOPE#deployment', 500)
        assert claim_send(world.participants, _cap(world, None), '', workspace=None) == 'daily_cap'
        assert claim_send(world.participants, _cap(world, WS_B), '', workspace=WS_B) is None


class TestTheSetting:
    def test_the_deployments_administrators_set_the_maximum(self, world, lambda_context):
        status, answer = _put_settings(lambda_context, {'workspace_daily_max': 300}, None)
        assert (status, answer['settings']['workspace_daily_max']) == (200, 300)
        assert int(world.participants.get_item(Key=SETTINGS_KEY)['Item']['workspace_daily_max']) == 300
        assert ok(lambda_context, 'GET', '/participants/settings')['settings']['workspace_daily_max'] == 300

    def test_a_workspace_may_not_set_it_nor_a_cap_above_it(self, world, lambda_context):
        world.participants.put_item(Item={**SETTINGS_KEY, 'workspace_daily_max': 300})
        refused = [_put_settings(lambda_context, body, WS_A)
                   for body in ({'workspace_daily_max': 5000}, {'daily_send_cap': 301})]
        assert [status for status, _ in refused] == [400, 400]
        assert world.participants.get_item(Key=settings_key(workspace=WS_A)).get('Item') is None
        status, answer = _put_settings(lambda_context, {'daily_send_cap': 300}, WS_A)
        assert (status, answer['settings']['daily_send_cap'], answer['settings']['daily_send_max']) == (200, 300, 300)
        assert 'workspace_daily_max' not in answer['settings']

    @pytest.mark.usefixtures('world')
    @pytest.mark.parametrize('value', [0, 5001, True, '100'])
    def test_a_maximum_out_of_range_is_refused(self, lambda_context, value):
        status, _ = _put_settings(lambda_context, {'workspace_daily_max': value}, None)
        assert status == 400
