"""M3's freeze through the global MCP server (M3-2, 7.551.00): a domain route's 503 ``deployment_moving`` (the
deployment's write refused while M3's freeze stands, shared/deployment_freeze.py ``DeploymentMoving``) reaches the MCP
client as retryable, the way a rate limit does: HTTP 503 with ``Retry-After`` and the JSON-RPC error
``MCP_DEPLOYMENT_MOVING``, never "could not complete". Any other 5xx is still the internal error. Built on
test_mcp_global_handler_mutation.py's rig."""
from __future__ import annotations

from typing import Any

import pytest
import test_mcp_global_handler_mutation as suite
from test_mcp_global_handler_mutation import BEARER, GET_PROJECT, T0, TOKEN_ID, Rig, _body, _post, _row, _rpc

import mcp_global_handler as h
from shared import mcp_global_tokens as gt
from shared.deployment_freeze import DeploymentMoving
from shared.mcp_delegate import DelegationUnavailable, DomainResult
from mcp_before_the_move import before_the_move  # noqa: F401  (autouse: before the move into default)

rig = suite.rig

MOVING_BODY = {'success': False, 'error': 'This deployment is moving into its workspace; please try again shortly.',
               'code': 'deployment_moving', 'retry_after': 60}


def _call(lambda_context: Any) -> dict:
    return _post(lambda_context, _rpc('tools/call', {'name': 'projects_get', 'arguments': {'project_id': 'proj_a'}}),
                 headers={'Authorization': BEARER})


def test_the_routes_body_is_the_freeze_refusals():
    assert DeploymentMoving().body() == MOVING_BODY


def test_a_deployment_moving_route_passes_through_as_a_retryable_503(lambda_context: Any, rig: Rig):
    rig.call_domain.return_value = DomainResult(503, MOVING_BODY)
    response = _call(lambda_context)
    assert response['statusCode'] == 503
    assert response['headers']['Retry-After'] == '60'
    assert _body(response) == {'jsonrpc': '2.0', 'id': 7, 'error': {
        'code': h.MCP_DEPLOYMENT_MOVING, 'message': MOVING_BODY['error'],
        'data': {'code': 'deployment_moving', 'retry_after': 60}}}
    assert h.MCP_DEPLOYMENT_MOVING == -32003
    rig.jobs.put_item.assert_called_once_with(Item=gt.audit_item(
        TOKEN_ID, tool='projects_get', project_id='proj_a', outcome='failed', now=T0))


@pytest.mark.parametrize(('retry_after', 'sent'), [(30, '30'), (0, '60'), (True, '60'), ('60', '60'), (7200, '60')])
def test_the_routes_own_retry_after_is_sent_when_it_is_sane(lambda_context: Any, rig: Rig, retry_after, sent):
    rig.call_domain.return_value = DomainResult(503, {**MOVING_BODY, 'retry_after': retry_after})
    assert _call(lambda_context)['headers']['Retry-After'] == sent


@pytest.mark.parametrize('payload', [{'code': 'something_else'}, {'error': 'down'}, None, 'text'])
def test_another_503_is_still_the_internal_error(rig: Rig, payload):
    rig.call_domain.return_value = DomainResult(503, payload)
    with pytest.raises(DelegationUnavailable, match=r'^route answered 503$'):
        h._run_tool(h.ToolCall(GET_PROJECT, {}, 'proj_a'), _row())


def test_deployment_moving_on_another_status_is_not_read_as_the_freeze(rig: Rig):
    rig.call_domain.return_value = DomainResult(500, MOVING_BODY)
    with pytest.raises(DelegationUnavailable):
        h._run_tool(h.ToolCall(GET_PROJECT, {}, 'proj_a'), _row())
