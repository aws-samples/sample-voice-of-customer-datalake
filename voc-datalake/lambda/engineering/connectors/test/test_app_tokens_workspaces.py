"""The token function per workspace (8.00.00, W4): a workspace's run is minted tokens of its own workspace's GitHub
App only, a deployment-wide run of the deployment's only; since W5b every action may name the workspace whose App it
acts for and runs in that scope (its key read from the workspace's own parameters); any other spelling of a workspace
is still refused before anything is read."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws

from engineering.connectors import app_tokens
from engineering.connectors.app_tokens import APP_OWNERS_TABLE_ENV, AppTokensRefused, app_belongs_to, parse_request
from shared.engineering_scope import ENGINEERING_SCOPE, SCOPE_FIELD, current_scope
from shared.test.moto_tables import create_pk_sk_table

APP_ID = '4242'
OTHER_APP = '4343'
WS_A = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'
WS_B = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0BB'
AGENTS = 'voc-agents-test'
ANSWER = {'tokens': [], 'uncovered': []}


@pytest.fixture
def agents(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    """voc-agents with workspace A's App APP_ID, the deployment's App OTHER_APP and a removed App of B's."""
    monkeypatch.setenv('AWS_DEFAULT_REGION', 'us-east-1')
    monkeypatch.setenv(APP_OWNERS_TABLE_ENV, AGENTS)
    with mock_aws():
        from shared import aws as shared_aws
        monkeypatch.setattr(shared_aws, '_dynamodb_resource', None)
        table = create_pk_sk_table(AGENTS, boto3.resource('dynamodb', region_name='us-east-1'))
        table.put_item(Item={'pk': f'CONNECTIONS#{WS_A}', 'sk': f'GITHUB_APP#{APP_ID}', 'app_id': APP_ID})
        table.put_item(Item={'pk': 'CONNECTIONS#default', 'sk': f'GITHUB_APP#{OTHER_APP}', 'app_id': OTHER_APP})
        table.put_item(Item={'pk': f'CONNECTIONS#{WS_B}', 'sk': f'GITHUB_APP#{OTHER_APP}', 'removed': True})
        yield table


def _issues(app_id: str, workspace_id: str | None = None) -> dict[str, Any]:
    event: dict[str, Any] = {'action': 'issues_token', 'app_id': app_id, 'repositories': ['o/r']}
    if workspace_id is not None:
        event['workspace_id'] = workspace_id
    with patch.object(app_tokens, 'app_tokens') as built:
        built.return_value.issues.return_value = ANSWER
        return app_tokens.lambda_handler(event, None)


@pytest.mark.usefixtures('agents')
def test_a_workspaces_run_is_minted_its_own_apps_tokens() -> None:
    assert _issues(APP_ID, WS_A) == ANSWER


@pytest.mark.usefixtures('agents')
def test_a_workspaces_run_naming_another_scopes_app_is_refused() -> None:
    for app_id, workspace_id in ((APP_ID, WS_B), (OTHER_APP, WS_A), (OTHER_APP, WS_B)):
        with pytest.raises(AppTokensRefused, match='not this workspace'):
            _issues(app_id, workspace_id)


@pytest.mark.usefixtures('agents')
def test_a_deployment_wide_run_is_minted_the_deployments_apps_tokens_only() -> None:
    assert _issues(OTHER_APP) == ANSWER
    with pytest.raises(AppTokensRefused, match='not this workspace'):
        _issues(APP_ID)   # (workspace A's App)


def test_the_owner_check_reads_the_scopes_row_and_a_removed_app_is_nobodys(agents: Any) -> None:
    assert app_belongs_to(agents, WS_A, APP_ID) is True
    assert (app_belongs_to(agents, WS_B, OTHER_APP), app_belongs_to(agents, None, APP_ID)) == (False, False)


@pytest.mark.usefixtures('agents')
def test_with_no_owners_table_named_nothing_is_minted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(APP_OWNERS_TABLE_ENV)
    with pytest.raises(AppTokensRefused, match='names no table'):
        _issues(APP_ID, WS_A)


@pytest.mark.parametrize('event', [
    {'action': 'issues_token', 'app_id': APP_ID, 'repositories': ['o/r'], 'workspace_id': 'ws-1'},
    {'action': 'issues_token', 'app_id': APP_ID, 'repositories': ['o/r'], 'ws': WS_A},
    {'action': 'issues_token', 'app_id': APP_ID, 'repositories': ['o/r'], 'workspace_id': WS_A, 'ws': WS_A},
    {'action': 'issues_token', 'app_id': APP_ID, 'repositories': ['o/r'], 'workspace_id': WS_A, SCOPE_FIELD: WS_B},
    {'action': 'inspect_installation', 'app_id': APP_ID, 'installation_id': 7, 'workspace_id': WS_A},
    {'action': 'inspect_installation', 'app_id': APP_ID, 'installation_id': 7, 'workspace': WS_A},
    {'action': 'inspect_installation', 'app_id': APP_ID, 'installation_id': 7, SCOPE_FIELD: 'ws_bad'},
])
def test_any_other_workspace_field_or_action_naming_one_is_refused(event: dict[str, Any]) -> None:
    with pytest.raises(AppTokensRefused, match=r'workspace|scope'):
        parse_request(event)


def test_a_workspaces_issues_request_parses_with_its_workspace() -> None:
    action, request = parse_request({'action': 'issues_token', 'app_id': APP_ID, 'repositories': ['o/r'],
                                     'workspace_id': WS_A})
    assert (action, request) == ('issues_token', {'app_id': APP_ID, 'repositories': ('o/r',), 'workspace_id': WS_A,
                                                  'scope': WS_A})


def test_every_action_runs_in_the_engineering_scope_its_sender_names() -> None:
    """8.00.00 (W5b): an App made in a workspace has its key under that workspace's own parameters, so the Agents
    API's inspection, label and public reads carry its request's engineering scope (``scoped_request``)."""
    assert parse_request({'action': 'inspect_installation', 'app_id': APP_ID, 'installation_id': 7,
                          SCOPE_FIELD: WS_A}) == (
        'inspect_installation', {'app_id': APP_ID, 'installation_id': 7, 'workspace_id': None, 'scope': WS_A})


@pytest.mark.parametrize(('named', 'scope'), [({SCOPE_FIELD: WS_A}, WS_A), ({}, ENGINEERING_SCOPE)])
def test_an_action_runs_in_the_scope_of_the_app_it_names(named: dict[str, str], scope: str) -> None:
    """The handler reads the App's key in the request's scope (credentials.py AppKeys names it from there)."""
    seen: list[str] = []

    def inspect(*_args: object) -> dict[str, Any]:
        seen.append(current_scope())
        return {}

    event: dict[str, Any] = {'action': 'inspect_installation', 'app_id': APP_ID, 'installation_id': 7, **named}
    with patch.object(app_tokens, 'app_tokens') as built:
        built.return_value.inspect.side_effect = inspect
        app_tokens.lambda_handler(event, None)
    assert seen == [scope]
    assert current_scope() == ENGINEERING_SCOPE   # (nothing of the request's scope outlives it)


def test_the_agents_apis_invoke_carries_its_requests_scope() -> None:
    """The Agents API names the token function's scope with the engineering scope's one field (``scoped_request``):
    inside a workspace its id, the deployment's own scope none."""
    from shared.engineering_scope import scoped_request, use_scope

    with use_scope(WS_A):
        assert scoped_request({'action': 'inspect_installation'})[SCOPE_FIELD] == WS_A
    assert SCOPE_FIELD not in scoped_request({'action': 'inspect_installation'})
