"""POST /settings/erasure/agent-memory-lift (8.00.00; shared/erasure_lift.py, shared/agent_memory_lifts.py,
docs/source-policies.md "The engineering agents").

An erasure by email refuses the person to the engineering agents' memory for good (a tombstone, never changed: D4).
An admin of the tombstone's scope lifts it with a reason: the deployment's admins its deployment-wide tombstone, a
workspace's admins that workspace's own, never a delegated caller. The lift is recorded first (the deployment's
``AUDIT#erasure_resolutions``, a workspace's own ``AUDIT#WS#{ws}``), then put once as its own row; the person is then
no longer refused, and another workspace's tombstone, or the deployment's, is never lifted by a workspace.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError
from handler_events_fixtures import call_route
from moto import mock_aws
from moto_helpers import pk_sk_table

import settings_handler
from settings_handler import lambda_handler
from shared import agent_memory_lifts, erasure_lift, erasure_scope
from shared.test.moto_tables import create_aggregates_table_with_metric_index
from shared.workspace_request import RequestWorkspace

WS_A: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
ENGINEERING: Final = 'test-engineering-lift'
DANA: Final = '0b7c6f2e-1a2b-4c3d-8e9f-0123456789ab'
EMAIL: Final = 'dana@example.com'
REASON: Final = 'Ticket SEC-77: the person asked to be remembered again'
ADMIN_A: Final = {'sub': 'sub-ad', 'cognito:groups': 'users', 'cognito:username': 'ad'}
EDITOR_A: Final = {'sub': 'sub-ed', 'cognito:groups': 'users', 'cognito:username': 'ed'}
DEPLOYMENT_ADMIN: Final = {'sub': 'sub-dep', 'cognito:groups': 'admins', 'cognito:username': 'dep'}
USER: Final = {'sub': 'sub-us', 'cognito:groups': 'users', 'cognito:username': 'us'}


class Directory:
    """``cognito-idp`` as the route reads it: one account, Dana's, by her verified address."""

    def __init__(self, *, verified: bool = True) -> None:
        self.verified = verified

    def admin_get_user(self, *, Username: str, **_pool: Any) -> dict:
        if Username != EMAIL:
            raise ClientError({'Error': {'Code': 'UserNotFoundException', 'Message': 'none'}}, 'AdminGetUser')
        return {'Username': 'dana', 'UserAttributes': [
            {'Name': 'sub', 'Value': DANA}, {'Name': 'email', 'Value': EMAIL},
            {'Name': 'email_verified', 'Value': 'true' if self.verified else 'false'}]}


@pytest.fixture
def world(monkeypatch) -> Iterator[dict[str, Any]]:
    with mock_aws():
        aggregates = create_aggregates_table_with_metric_index('test-aggregates-agent-memory-lift')
        workspaces = pk_sk_table('workspaces')
        engineering = pk_sk_table(ENGINEERING)
        for ws in (WS_A, WS_B):
            workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'status': 'active', 'name': ws, 'slug': ws[-6:]})
        for member, role in ((ADMIN_A, 'admin'), (EDITOR_A, 'editor')):
            workspaces.put_item(Item={'pk': f'WS#{WS_A}', 'sk': f"MEMBER#{member['sub']}", 'role': role})
        resolver = RequestWorkspace(table=lambda: workspaces,
                                    confirm_platform_admin=erasure_scope.no_platform_admin_entry)
        directory = Directory()
        monkeypatch.setenv('ENGINEERING_TABLE', ENGINEERING)
        client = boto3.client('dynamodb', region_name='us-east-1')
        with patch.object(settings_handler, 'aggregates_table', aggregates), \
                patch.object(settings_handler, '_erasure_workspace', resolver), \
                patch.object(settings_handler, 'invoke_lambda_async', MagicMock()), \
                patch.object(erasure_lift, 'get_workspaces_table', return_value=workspaces), \
                patch.object(erasure_lift, 'get_dynamodb_client', return_value=client), \
                patch.object(erasure_lift, 'get_cognito_idp_client', return_value=directory):
            yield {'aggregates': aggregates, 'workspaces': workspaces, 'engineering': engineering,
                   'client': client, 'directory': directory}


@pytest.fixture
def route(api_gateway_event, lambda_context):
    """``route(claims=…, ws=None, body=…)`` -> ``(status, decoded body)``."""
    def call(*, claims: dict, ws: str | None = None, body: dict | None = None) -> tuple[int, Any]:
        headers = {'X-Workspace-Id': ws} if ws is not None else {}
        response, answer = call_route(lambda_handler, api_gateway_event, lambda_context, method='POST',
                                      path='/settings/erasure/agent-memory-lift',
                                      body={'email': EMAIL, 'reason': REASON} if body is None else body,
                                      claims=claims, headers=headers)
        return response['statusCode'], answer
    return call


def _tombstone(world: dict[str, Any], ws: str | None) -> str:
    key = agent_memory_lifts.tombstone_sk(DANA, ws)
    world['engineering'].put_item(Item={'pk': agent_memory_lifts.TOMBSTONE_PK, 'sk': key,
                                        'legal_basis': 'GDPR art. 17', 'deleted_at': '2026-12-01T10:00:00+00:00'})
    return key


def _refused(world: dict[str, Any], ws: str) -> bool:
    def get(pk: str, sk: str):
        return world['client'].get_item(TableName=ENGINEERING, Key={'pk': {'S': pk}, 'sk': {'S': sk}}).get('Item')
    return agent_memory_lifts.is_refused(get, ws, DANA)


def _lifts(world: dict[str, Any]) -> list[dict]:
    return [row for row in world['engineering'].scan()['Items'] if row['pk'] == agent_memory_lifts.LIFT_PK]


def test_the_deployments_admin_lifts_its_refusal_recorded_first(world, route):
    key = _tombstone(world, None)
    assert _refused(world, WS_A) is True

    status, answer = route(claims=DEPLOYMENT_ADMIN)

    assert status == 200, answer
    assert {name: answer['lift'][name] for name in ('tombstone_sk', 'tombstone_at', 'lifted_by', 'reason')} == {
        'tombstone_sk': key, 'tombstone_at': '2026-12-01T10:00:00+00:00', 'lifted_by': 'sub-dep', 'reason': REASON}
    assert _refused(world, WS_A) is False
    [lift] = _lifts(world)
    assert (lift['sk'], lift['person_hash']) == (key, key)
    [record] = [row for row in world['aggregates'].scan()['Items'] if row['pk'] == 'AUDIT#erasure_resolutions']
    assert (record['kind'], record['reason'], record['lifted_by'], record['tombstone_sk']) == (
        'agent_memory_lift', REASON, 'sub-dep', key)
    assert EMAIL not in repr(record)
    assert DANA not in repr(record)


def test_a_second_lift_is_a_conflict(world, route):
    _tombstone(world, None)
    assert route(claims=DEPLOYMENT_ADMIN)[0] == 200
    status, answer = route(claims=DEPLOYMENT_ADMIN)
    assert (status, len(_lifts(world))) == (409, 1), answer


def test_a_workspace_admin_lifts_its_own_refusal_only(world, route):
    _tombstone(world, None)
    own = _tombstone(world, WS_A)

    status, answer = route(claims=ADMIN_A, ws=WS_A)

    assert status == 200, answer
    assert answer['lift']['tombstone_sk'] == own
    # the deployment's tombstone still refuses Dana everywhere: a workspace never lifts it
    assert _refused(world, WS_A) is True
    [record] = [row for row in world['workspaces'].scan()['Items'] if row['pk'] == f'AUDIT#WS#{WS_A}'
                and row.get('kind') == 'agent_memory_lift']
    assert (record['reason'], record['lifted_by']) == (REASON, 'sub-ad')


def test_another_workspaces_refusal_is_not_found(world, route):
    _tombstone(world, WS_B)
    status, _ = route(claims=ADMIN_A, ws=WS_A)
    assert (status, _lifts(world)) == (404, [])


@pytest.mark.parametrize(('claims', 'ws'), [(EDITOR_A, WS_A), (USER, None)])
def test_anyone_but_the_scopes_admin_is_refused(world, route, claims, ws):
    _tombstone(world, ws)
    assert route(claims=claims, ws=ws)[0] == 403
    assert _lifts(world) == []


def test_a_delegated_caller_is_refused(world, route):
    _tombstone(world, None)
    with patch.object(erasure_lift, 'caller_from_event', return_value=MagicMock(delegated=True)):
        assert route(claims=DEPLOYMENT_ADMIN)[0] == 403
    assert _lifts(world) == []


@pytest.mark.parametrize('body', [
    {'email': EMAIL, 'reason': ''},
    {'email': EMAIL, 'reason': 'Lifted for dana@example.com'},  # personal data in a reason kept for good
    {'email': 'not an address', 'reason': REASON},
    {'reason': REASON},
])
def test_a_bad_body_is_refused(world, route, body):
    _tombstone(world, None)
    assert route(claims=DEPLOYMENT_ADMIN, body=body)[0] == 400
    assert _lifts(world) == []


def test_an_unverified_or_unknown_address_is_not_found(world, route):
    _tombstone(world, None)
    world['directory'].verified = False
    assert route(claims=DEPLOYMENT_ADMIN)[0] == 404
    assert route(claims=DEPLOYMENT_ADMIN, body={'email': 'nobody@example.com', 'reason': REASON})[0] == 404
    assert _lifts(world) == []


@pytest.mark.usefixtures('world')
def test_without_the_engineering_agents_there_is_nothing_to_lift(route, monkeypatch):
    monkeypatch.delenv('ENGINEERING_TABLE')
    assert route(claims=DEPLOYMENT_ADMIN)[0] == 404
