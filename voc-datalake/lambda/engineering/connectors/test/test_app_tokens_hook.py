"""``move_hook`` (8.00.00, G219): an App made in a workspace before 8.00.00 has its hook on the deployment's address,
where its deliveries are refused; the token function moves it to the workspace's own endpoint with the App's JWT. Only
that address is taken (``…/webhooks/github_issues/<ws>``, the request's own scope), the hook is read first and patched
only when it differs, and nothing but its URL changes."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws

from engineering.connectors import app_tokens
from engineering.connectors.app_tokens import AppTokensRefused, parse_request
from engineering.connectors.connections import app_key_parameter
from engineering.connectors.test.app_keys import pem
from engineering.connectors.test.scripted_hosts import answer
from engineering.connectors.test.test_app_tokens import APP_ID, PREFIX, FakeGitHub, claims, tokens
from shared.engineering_scope import SCOPE_FIELD, use_scope

WS = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'
OTHER_WS = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0BB'
DEPLOYMENT_HOOK = 'https://abc.execute-api.us-east-1.amazonaws.com/v1/webhooks/github_issues'
WORKSPACE_HOOK = f'{DEPLOYMENT_HOOK}/{WS}'


def move(url: str = WORKSPACE_HOOK, scope: str = WS) -> dict[str, Any]:
    return {'action': 'move_hook', 'app_id': APP_ID, 'url': url, SCOPE_FIELD: scope}


def hooked_at(url: str) -> FakeGitHub:
    """GitHub whose App hook is at *url*, taking a PATCH of it."""
    return FakeGitHub(routes={('GET', '/app/hook/config'): answer(200, {'url': url, 'content_type': 'json',
                                                                        'insecure_ssl': '0'}),
                              ('PATCH', '/app/hook/config'): answer(200, {'url': WORKSPACE_HOOK})})


@pytest.fixture
def workspace_ssm() -> Iterator[Any]:
    """The workspace's own App key, under its parameters (connections.py ``app_key_parameter`` in its scope)."""
    with mock_aws():
        client = boto3.client('ssm', region_name='us-east-1')
        with use_scope(WS):
            name = app_key_parameter(PREFIX, APP_ID)
        client.put_parameter(Name=name, Type='SecureString',
                             Value=json.dumps({'app_id': APP_ID, 'slug': 'voc-agents-x', 'private_key': pem()}))
        yield client


def test_the_request_parses_to_the_app_its_url_and_the_urls_workspace():
    assert parse_request(move()) == ('move_hook', {'app_id': APP_ID, 'url': WORKSPACE_HOOK, 'hook_workspace': WS,
                                                   'workspace_id': None, 'scope': WS})


@pytest.mark.parametrize('event', [
    move(DEPLOYMENT_HOOK),                                     # the deployment's address
    move(f'http://abc.example.com/v1/webhooks/github_issues/{WS}'),   # not https
    move(f'https://abc.example.com/v1/webhooks/other/{WS}'),   # another plugin's
    move(f'{DEPLOYMENT_HOOK}/not-a-workspace'),
    move(f'{WORKSPACE_HOOK}?x=1'),
    move('https://abc.example.com/' + 'a' * 520 + f'/webhooks/github_issues/{WS}'),
    {**move(), 'secret': 's'},
    {'action': 'move_hook', 'app_id': APP_ID, SCOPE_FIELD: WS},
])
def test_any_other_address_or_shape_is_refused_before_anything_is_read(event: dict[str, Any]) -> None:
    with patch.object(app_tokens, 'app_tokens', side_effect=AssertionError('read')) as built, \
            pytest.raises(AppTokensRefused):
        app_tokens.lambda_handler(event, None)
    built.assert_not_called()


@pytest.mark.parametrize('scope', [OTHER_WS, 'default'])
def test_a_hook_moves_only_to_the_requests_own_workspace(scope: str) -> None:
    with patch.object(app_tokens, 'app_tokens', return_value=None), \
            pytest.raises(AppTokensRefused, match='its own workspace'):
        app_tokens.lambda_handler(move(scope=scope), None)


def test_a_hook_on_the_deployments_address_is_patched_with_the_apps_jwt(workspace_ssm: Any) -> None:
    github = hooked_at(DEPLOYMENT_HOOK)
    with patch.object(app_tokens, 'app_tokens', return_value=tokens(workspace_ssm, github)):
        assert app_tokens.lambda_handler(move(), None) == {'moved': True}
    read, patched = github.sent
    assert ((read.method, read.path), (patched.method, patched.path, patched.body), claims(patched.authorization)['iss'])\
        == (('GET', '/app/hook/config'), ('PATCH', '/app/hook/config', {'url': WORKSPACE_HOOK}), APP_ID)


def test_a_hook_already_there_is_left_as_it_is(workspace_ssm: Any) -> None:
    github = hooked_at(WORKSPACE_HOOK)
    with patch.object(app_tokens, 'app_tokens', return_value=tokens(workspace_ssm, github)):
        assert app_tokens.lambda_handler(move(), None) == {'moved': False}
    assert [sent.method for sent in github.sent] == ['GET']
