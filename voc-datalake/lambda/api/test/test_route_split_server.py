"""The route split's small server changes (slice A of (e4), 7.566.00), each before and after the move (a mark row and no
freeze; shared/deployment_freeze.py ``deployment_moved``) and with a mark that cannot be read:

* ``GET /me/workspaces`` says ``workspaces_required`` and ``deployment_moved`` once moved (the web app's gate,
  slice E);
* ``PUT /sources/<source>/enable`` clears the deployment's breaker row only before the move (its family moved into
  default), turning the shared schedule on either way;
* a write to the shared stores is never refused for sharing (since 8.00.00 they are split per workspace), before the
  move, after it or when it cannot be told.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
import test_workspaces_handler as workspaces_tests
from botocore.exceptions import ClientError
from handler_events_fixtures import call_route
from test_workspaces_handler import SAM, _get

from shared import project_request_scope
from shared.project_request_scope import refuse_deployment_write_in_workspace
from shared.test import freeze_fixtures

freeze = freeze_fixtures.freeze
table = workspaces_tests.table   # the workspaces API's moto table, taken by name
MARKED = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
UNREADABLE = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')


@pytest.mark.parametrize(('mark', 'answer'), [
    (MARKED, {'workspaces': [], 'workspaces_required': True, 'deployment_moved': True}),
    (None, {'workspaces': []}),
    (UNREADABLE, {'workspaces': []}),   # cannot tell: says nothing (the writes fail closed themselves)
], ids=['moved', 'not-moved', 'unreadable'])
def test_my_workspaces_says_the_deployment_moved(table, lambda_context, freeze, mark, answer):
    freeze(False, mark=mark)
    assert _get(table, lambda_context, '/me/workspaces', SAM) == (200, answer)


def test_my_workspaces_under_the_freeze_says_nothing_of_a_move(table, lambda_context, freeze):
    freeze(True, mark=MARKED)
    assert _get(table, lambda_context, '/me/workspaces', SAM) == (200, {'workspaces': []})


@pytest.mark.parametrize(('scope', 'member', 'named'), [
    (MARKED, True, MARKED), (MARKED, False, None), ('default', True, None),
], ids=['scope-and-member', 'not-a-member', 'scope-still-default'])
def test_my_workspaces_names_the_engineering_agents_workspace_to_its_member(table, lambda_context, freeze, scope,
                                                                            member, named):
    """3g3-c slice 3b: once the engineering scope is a workspace's id (M3's step 7 deploy), a member of it is told
    which (the web app names it on the engineering calls, api/client.ts); anyone else, and before, nothing."""
    from shared import agent_runs_scope

    freeze(False, mark=MARKED)
    if member:
        table.put_item(Item={'pk': 'USER#sub-sam', 'sk': f'WS#{MARKED}', 'name': 'Default', 'slug': 'default',
                             'role': 'admin'})
    with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', scope):
        status, answer = _get(table, lambda_context, '/me/workspaces', SAM)
    assert (status, answer.get('engineering_workspace')) == (200, named)


def _enable(api_gateway_event, lambda_context) -> tuple[dict, dict, MagicMock, MagicMock]:
    from integrations_handler import lambda_handler

    with patch('integrations_handler.events_client') as events, patch('integrations_handler.clear_circuit') as clear:
        events.enable_rule.return_value = {}
        response, body = call_route(lambda_handler, api_gateway_event, lambda_context, method='PUT',
                                    path='/sources/webscraper/enable', path_params={'source': 'webscraper'})
    return response, body, events, clear


def test_enabling_a_source_before_the_move_clears_the_deployments_breaker(api_gateway_event, lambda_context, freeze):
    freeze(False, mark=None)
    response, body, events, clear = _enable(api_gateway_event, lambda_context)
    assert (response['statusCode'], body['enabled'], body['circuit']['tripped']) == (200, True, False)
    events.enable_rule.assert_called_once_with(Name='voc-ingest-webscraper-schedule')
    clear.assert_called_once()


def test_enabling_a_source_after_the_move_leaves_the_moved_breaker_and_says_so(api_gateway_event, lambda_context,
                                                                               freeze):
    freeze(False, mark=MARKED)
    response, body, events, clear = _enable(api_gateway_event, lambda_context)
    assert (response['statusCode'], body['enabled'], body['circuit_reset']) == (200, True, False)
    assert 'circuit' not in body   # never "closed" while default's breaker is untouched
    events.enable_rule.assert_called_once_with(Name='voc-ingest-webscraper-schedule')
    clear.assert_not_called()


def test_enabling_a_source_while_the_move_cannot_be_told_is_the_retryable_503_and_does_nothing(
        api_gateway_event, lambda_context, freeze):
    freeze(False, mark=UNREADABLE)
    response, body, events, clear = _enable(api_gateway_event, lambda_context)
    assert (response['statusCode'], body['code']) == (503, 'deployment_moving')
    events.enable_rule.assert_not_called()
    clear.assert_not_called()



@pytest.mark.parametrize('resolve', [True, False], ids=['switch-on', 'switch-off'])
@pytest.mark.parametrize('mark', [MARKED, None, UNREADABLE], ids=['moved', 'not-moved', 'unreadable'])
@pytest.mark.parametrize('ws', [MARKED, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'], ids=['default', 'another'])
def test_a_shared_stores_write_naming_any_workspace_goes_on_and_reads_no_move(freeze, mark, ws, resolve):
    """Since 8.00.00 the shared stores are split per workspace: before the move, after it or when it cannot be told,
    the switch on or off, nothing is refused for sharing and the move is not read."""
    reads = freeze(False, mark=mark)
    with patch.object(project_request_scope, 'RESOLVE', resolve):
        assert refuse_deployment_write_in_workspace({'headers': {'X-Workspace-Id': ws}}) is None
    assert reads.count == 0
