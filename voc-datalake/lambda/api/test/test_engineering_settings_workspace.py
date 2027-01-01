"""The engineering agents' hard cap and setup guide inside a workspace, behind the projects seam (docs/multi-workspace.md,
the project plan 3g3-c, slice c1; shared/engineering_workspace.py, shared/engineering_settings_rows.py).

With the seam on (shared/project_request_scope.py ``RESOLVE``, as at the flip), ``GET``/``PUT
/agents/engineering/settings`` and ``…/setup`` act on the workspace ``X-Workspace-Id`` names: its own rows
(``WS#{ws}#SETTINGS#engineering`` / ``HARD_CAP``, ``WS#{ws}#SETTINGS#engineering_setup`` / ``config``), its admins acting
for themselves. A member of A naming B gets, byte for byte, the answer for a workspace that exists nowhere, and nothing
is written. Every other engineering route answers 409 ``not_per_workspace_yet`` inside a workspace before it runs.
Without the header, and with the seam off whatever the header, the deployment's rows and rules, as before."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from unittest.mock import patch

import pytest
from agents_handler_fixtures import ADMIN, api, call
from moto_helpers import sorted_rows

from engineering.settings import read_hard_cap, save_hard_cap
from shared import deployment_freeze_routes, project_request_scope, request_workspace
from shared.agents_engineering_setup_routes import read_setup
from shared.test.agents_fixtures import AgentsEnv
from shared.workspace import NOT_FOUND, MembershipCache
from shared.ws_repo import WorkspaceScope, agent_registry_pk, engineering_settings_history_pk, engineering_settings_pk

WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
WS_UNKNOWN = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'
A, B = WorkspaceScope(WS_A), WorkspaceScope(WS_B)
#: A's admin, in no deployment group.
WENDY = {'sub': 'sub-wendy', 'cognito:username': 'wendy', 'cognito:groups': 'users'}
#: A's admin who is also in the deployment's admins group (the strongest caller who is not a platform admin).
DORA = {'sub': 'sub-dora', 'cognito:username': 'dora', 'cognito:groups': 'admins'}
VIC = {'sub': 'sub-vic', 'cognito:username': 'vic', 'cognito:groups': 'users'}
ED = {'sub': 'sub-ed', 'cognito:username': 'ed', 'cognito:groups': 'users'}
#: An MCP token Wendy minted (a delegated caller acting for her).
WENDYS_TOKEN = {'sub': 'mcp:tok_1', 'voc:acting_subject': 'sub-wendy', 'cognito:groups': 'users'}
AT = datetime(2026, 12, 4, 15, tzinfo=UTC)
BEA = {'sub': 'sub-bea', 'cognito:username': 'bea', 'cognito:groups': 'users'}

SETTINGS, SETUP = '/agents/engineering/settings', '/agents/engineering/setup'
#: Each moved route and a body its PUT takes.
ROUTES = {
    'GET settings': ('GET', SETTINGS, None), 'PUT settings': ('PUT', SETTINGS, {'hard_cap': True}),
    'GET setup': ('GET', SETUP, None), 'PUT setup': ('PUT', SETUP, {'revision': 0, 'intro': 'started'}),
}


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch) -> Iterator[AgentsEnv]:
    with api() as made, patch.object(request_workspace, '_MEMBERSHIPS', MembershipCache()):
        monkeypatch.setenv('ENGINEERING_AGENTS', 'on')
        monkeypatch.setenv('ENGINEERING_TABLE', 'test-engineering')
        monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
        made.add_member(WS_A, 'sub-wendy', role='admin')
        made.add_member(WS_A, 'sub-dora', role='admin')
        made.add_member(WS_A, 'sub-vic', role='viewer')
        made.add_member(WS_A, 'sub-ed', role='editor')
        made.add_member(WS_B, 'sub-bea', role='admin')
        yield made


def _rows(env: AgentsEnv) -> list[dict[str, Any]]:
    return sorted_rows(env.agents)


def _in(lambda_context: Any, ws: str, name: str, claims: dict = WENDY) -> tuple[int, dict]:
    method, path, body = ROUTES[name]
    return call(lambda_context, method, path, claims=claims, headers={'X-Workspace-Id': ws}, body=body)


def test_a_workspaces_admin_saves_and_reads_its_own_hard_cap(env: AgentsEnv, lambda_context: Any) -> None:
    status, saved = _in(lambda_context, WS_A, 'PUT settings')
    assert (status, saved['hard_cap'], saved['updated_by']) == (200, True, 'wendy')
    assert _in(lambda_context, WS_A, 'GET settings')[1]['hard_cap'] is True
    assert read_hard_cap(env.agents, workspace=A).on is True
    # (the row, its history row and its registry row, all A's; the deployment's hard cap untouched; since stream A3
    # the history row in A's settings audit partition, naming who by their sub alone, R3A)
    assert {(row['pk'], row['sk'].split('#')[0]) for row in _rows(env)} == {
        (engineering_settings_pk(A, 'engineering'), 'HARD_CAP'),
        (engineering_settings_history_pk(A, 'engineering'), 'LOG'), (agent_registry_pk(A), 'ENGINEERING')}
    (log,) = [row for row in _rows(env) if row['sk'].startswith('LOG#')]
    assert (log['by'], sorted(log)) == (WENDY['sub'], ['at', 'by', 'hard_cap', 'pk', 'sk'])
    assert call(lambda_context, 'GET', SETTINGS)[1]['hard_cap'] is False
    assert read_hard_cap(env.agents).on is False


def test_a_later_save_keeps_the_registry_rows_first_created_at(env: AgentsEnv) -> None:
    save_hard_cap(env.agents, on=True, by='wendy', by_sub='sub-admin', at=AT, workspace=A)
    save_hard_cap(env.agents, on=False, by='wendy', by_sub='sub-admin', at=datetime(2026, 12, 5, 9, tzinfo=UTC), workspace=A)
    row = env.agents.get_item(Key={'pk': agent_registry_pk(A), 'sk': 'ENGINEERING#engineering'})['Item']
    assert row['created_at'] == AT.isoformat()


def test_a_workspaces_admin_saves_and_reads_its_own_setup_guide(env: AgentsEnv, lambda_context: Any) -> None:
    status, saved = _in(lambda_context, WS_A, 'PUT setup')
    assert (status, saved['intro'], saved['revision']) == (200, 'started', 1)
    assert _in(lambda_context, WS_A, 'GET setup')[1]['intro'] == 'started'
    assert all(row['pk'].startswith(f'WS#{WS_A}#') for row in _rows(env))
    assert read_setup(env.agents)['intro'] == 'unseen'
    assert call(lambda_context, 'GET', SETUP)[1]['revision'] == 0


@pytest.mark.parametrize('claims', [WENDY, DORA], ids=['a-admin', 'a-admin-in-the-deployment-admins'])
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_naming_another_workspace_is_answered_as_a_workspace_that_exists_nowhere(env: AgentsEnv, lambda_context: Any,
                                                                                 name: str, claims: dict) -> None:
    save_hard_cap(env.agents, on=True, by='bea', by_sub='sub-admin', at=AT, workspace=B)
    before = _rows(env)
    refused = _in(lambda_context, WS_B, name, claims)
    assert refused == _in(lambda_context, WS_UNKNOWN, name, claims)
    assert refused[0] == 404
    assert 'bea' not in str(refused)
    assert _rows(env) == before


@pytest.mark.parametrize('claims', [VIC, ED, WENDYS_TOKEN, ADMIN],
                         ids=['a-viewer', 'an-editor', 'a-token-of-its-admin', 'a-deployment-admin-not-a-member'])
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_only_the_workspaces_admin_acting_for_themselves_reaches_them(env: AgentsEnv, lambda_context: Any, name: str,
                                                                      claims: dict) -> None:
    """A viewer, an editor and a token acting for A's admin are refused (403); a deployment admin who is not a
    member gets the one 404 (no platform admin's entry here, ``elevate=False``); nothing is written."""
    status, _ = _in(lambda_context, WS_A, name, claims)
    assert status == (404 if claims is ADMIN else 403)
    assert _rows(env) == []


def test_b_s_admin_reaches_b_s_rows_so_the_refusals_above_are_isolation(env: AgentsEnv, lambda_context: Any) -> None:
    assert _in(lambda_context, WS_B, 'PUT settings', BEA)[0] == 200
    assert read_hard_cap(env.agents, workspace=B).on is True
    assert read_hard_cap(env.agents, workspace=A).on is False


def test_without_the_header_the_deployments_rows_and_admins_as_before(env: AgentsEnv, lambda_context: Any) -> None:
    assert call(lambda_context, 'PUT', SETTINGS, body={'hard_cap': True})[0] == 200
    assert call(lambda_context, 'PUT', SETTINGS, claims=WENDY, body={'hard_cap': False})[0] == 403
    assert read_hard_cap(env.agents).on is True
    assert {row['pk'] for row in _rows(env)} == {'SETTINGS#engineering', 'AUDIT#engineering#settings#engineering'}
    assert _in(lambda_context, WS_A, 'GET settings')[1]['hard_cap'] is False


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_with_the_seam_off_the_header_changes_nothing(env: AgentsEnv, lambda_context: Any, name: str,
                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    """Off (every deployment until the flip): A's admin who is no deployment admin is refused as before, and the
    deployment's admin naming A acts on the deployment's rows."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert _in(lambda_context, WS_A, name, WENDY)[0] == 403
    assert _in(lambda_context, WS_A, name, ADMIN)[0] == 200
    assert all(not row['pk'].startswith('WS#') for row in _rows(env))


NOT_MOVED_ROUTES = [('GET', '/agents/engineering/spend'), ('GET', '/agents/engineering/connections'),
                    ('POST', '/agents/engineering/runs'), ('GET', '/agents/engineering/01JD0000000000000000000001'),
                    ('PUT', '/agents/engineering/registry/fixer/model'), ('GET', '/workflows/templates'),
                    ('GET', '/workflows/wf_0123456789ab/expanded')]


@pytest.mark.parametrize(('method', 'path'), NOT_MOVED_ROUTES, ids=[f'{m} {p}' for m, p in NOT_MOVED_ROUTES])
def test_every_engineering_route_runs_inside_a_workspace_for_its_admins(env: AgentsEnv, lambda_context: Any,
                                                                        method: str, path: str) -> None:
    """(8.00.00, W4) Every engineering route works in every workspace: never the 409 of before; A's admin in A and
    B's in B reach the route itself, and nothing is written in the deployment's rows."""
    for claims, ws in ((WENDY, WS_A), (BEA, WS_B)):
        status, answer = call(lambda_context, method, path, claims=claims, headers={'X-Workspace-Id': ws}, body={})
        assert status != 409, (claims['sub'], answer)
    assert all(row['pk'].startswith('WS#') for row in _rows(env))


def _connection(env: AgentsEnv, ws: str | None, connection_id: str) -> None:
    """A stored connection, written in ``ws``'s engineering scope (None: the deployment's)."""
    from engineering.connectors.connections import ROW_PREFIX, partition
    from shared.engineering_scope import scope_of, use_scope
    with use_scope(scope_of(ws)):
        env.agents.put_item(Item={'pk': partition(), 'sk': f'{ROW_PREFIX}{connection_id}',
                                  'connection_id': connection_id, 'host': 'github',
                                  'repository': f'example-air/{connection_id}', 'default_branch': 'main',
                                  'credential_set': True, 'version': 1})


def test_two_workspaces_engineering_connections_never_mix(env: AgentsEnv, lambda_context: Any) -> None:
    """A's connection is listed in A alone, B's in B alone, the deployment's without a header alone."""
    _connection(env, WS_A, 'refunds')
    _connection(env, WS_B, 'billing')
    _connection(env, None, 'checkout')

    def listed(claims: dict, ws: str | None) -> list[str]:
        headers = {} if ws is None else {'X-Workspace-Id': ws}
        status, answer = call(lambda_context, 'GET', '/agents/engineering/connections', claims=claims,
                              headers=headers)
        assert status == 200, answer
        return [row['connection_id'] for row in answer['connections']]

    assert (listed(WENDY, WS_A), listed(BEA, WS_B), listed(ADMIN, None)) == (['refunds'], ['billing'], ['checkout'])


def test_an_editor_of_the_workspace_is_refused_its_engineering_routes(env: AgentsEnv, lambda_context: Any) -> None:
    env.add_member(WS_A, 'sub-eddy', role='editor')
    eddy = {'sub': 'sub-eddy', 'cognito:username': 'eddy', 'cognito:groups': 'users'}
    status, _answer = call(lambda_context, 'GET', '/agents/engineering/connections', claims=eddy,
                           headers={'X-Workspace-Id': WS_A})
    assert status == 403


@pytest.mark.parametrize(('method', 'path'), NOT_MOVED_ROUTES, ids=[f'{m} {p}' for m, p in NOT_MOVED_ROUTES])
def test_a_workspace_the_caller_may_not_enter_is_the_one_404(env: AgentsEnv, lambda_context: Any,
                                                                     method: str, path: str) -> None:
    """Naming a workspace the caller is not in (B, for A's admin, and one that exists nowhere; and A for someone in
    the deployment's admins group who is in no workspace) answers the one 404, the same body each time: the
    middleware resolves before the route runs, as every switched route does. Nothing is written."""
    answers = [call(lambda_context, method, path, claims=claims, headers={'X-Workspace-Id': ws}, body={})
               for claims, ws in ((WENDY, WS_B), (WENDY, WS_UNKNOWN), (ADMIN, WS_A))]
    assert answers == [(404, {'success': False, 'error': NOT_FOUND})] * 3, answers
    assert _rows(env) == []


@pytest.mark.usefixtures('env')
def test_an_engineering_route_is_the_deployments_without_the_header_or_with_the_seam_off(
        lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    assert call(lambda_context, 'GET', '/agents/engineering/settings/x', claims=ADMIN)[0] == 404
    assert call(lambda_context, 'GET', '/workflows/templates', claims=ADMIN)[0] == 200
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert call(lambda_context, 'GET', '/workflows/templates', claims=ADMIN, headers={'X-Workspace-Id': WS_A})[0] == 200


@pytest.mark.usefixtures('env')
def test_a_general_agents_route_is_never_refused_by_the_engineering_middleware(lambda_context: Any) -> None:
    status, listed = call(lambda_context, 'GET', '/agents', claims=WENDY, headers={'X-Workspace-Id': WS_A})
    # Wendy administers A, so her first list seeds A's own default agent (8.00.00, shared/agent_seed.py) and, the
    # engineering agents being on here, A's own three engineering agents (D4, ensure_engineering_agents(workspace=)).
    assert (status, sorted(agent['name'] for agent in listed['items'])) == (
        200, ['Autonomous Product', 'Bug fixer', 'Feature builder', 'Issue triage'])



@pytest.mark.parametrize('name', ['GET settings', 'PUT settings'])
def test_naming_no_workspace_once_the_engineering_agents_moved_is_409(env: AgentsEnv, lambda_context: Any,
                                                                      name: str) -> None:
    """review 8.00.00 agents-02: the hard cap's routes take the engineering gate, as every engineering route: once the
    deployment's engineering agents moved into default, a request naming no workspace is 409 ``moved_into_default``
    (the runs read default's row), never a 200 on a row no run reads; nothing is written."""
    method, path, body = ROUTES[name]
    with patch.object(deployment_freeze_routes, 'engineering_workspace', return_value=WS_A):
        status, answer = call(lambda_context, method, path, claims=ADMIN, body=body)
    assert (status, answer.get('code')) == (409, 'moved_into_default')
    assert _rows(env) == []
