"""The default agent of a workspace (8.00.00, shared/agent_seed.py): its admin's first ``GET /agents`` with
``X-Workspace-Id`` seeds "Autonomous Product" once, in the workspace's own keys (its agent, its workflow copy and its
marker, a row of its agents registry), never in another workspace's or the deployment's; the deployment's own seed (no
header) is unchanged."""
from __future__ import annotations

from typing import Any

import pytest
from agents_handler_fixtures import ADMIN, call
from moto_helpers import sorted_rows
from test_agents_workspace import VIC, WENDY, WENDYS_TOKEN, WS_A, WS_B
from test_agents_workspace import env as workspace_env

from shared import agent_seed
from shared import agents_store as store
from shared.engineering_scope import scope_of, use_scope
from shared.test.agents_fixtures import AgentsEnv
from shared.ws_repo import WorkspaceScope

BEA = {'sub': 'sub-bea', 'cognito:username': 'bea', 'cognito:groups': 'users'}
#: The workspace agents API's world (A: Wendy admin, Vic viewer; B: Bea admin), each test in a fresh container.
env = workspace_env


@pytest.fixture(autouse=True)
def _fresh_container():
    agent_seed._settled.clear()
    yield
    agent_seed._settled.clear()


def _list(lambda_context: Any, ws: str, claims: dict) -> tuple[int, dict]:
    return call(lambda_context, 'GET', '/agents', claims=claims, headers={'X-Workspace-Id': ws})


def _partitions(env: AgentsEnv) -> set[str]:
    return {str(row['pk']) for row in sorted_rows(env.agents)}


def _marker(env: AgentsEnv, ws: str) -> dict:
    key = agent_seed.marker_key(agent_seed.DEFAULT_SEED, WorkspaceScope(ws))
    return env.agents.get_item(Key=key).get('Item') or {}


def test_its_admins_first_listing_seeds_one_disabled_default_agent_in_its_own_keys(env, lambda_context):
    status, body = _list(lambda_context, WS_A, WENDY)
    assert (status, [item['name'] for item in body['items']]) == (200, ['Autonomous Product'])
    agent = store.get_agent(env.agents, body['items'][0]['agent_id'], workspace=WorkspaceScope(WS_A))
    assert agent is not None
    assert (agent['enabled'], agent['owner_sub']) == (False, 'sub-wendy')
    assert store.get_workflow(env.agents, agent['workflow_id'], workspace=WorkspaceScope(WS_A)) is not None
    assert _marker(env, WS_A)['state'] == 'done'
    # Everything it wrote is A's: no row of B's, none of the deployment's (no AGENTSEED marker).
    assert all(pk.startswith(f'WS#{WS_A}#') for pk in _partitions(env))


@pytest.mark.usefixtures('env')
def test_it_is_seeded_once_and_never_again_after_it_is_archived(lambda_context):
    agent_id = _list(lambda_context, WS_A, WENDY)[1]['items'][0]['agent_id']
    agent_seed._settled.clear()  # another warm container
    assert _list(lambda_context, WS_A, WENDY)[1]['count'] == 1
    assert call(lambda_context, 'DELETE', f'/agents/{agent_id}', claims=WENDY,
                headers={'X-Workspace-Id': WS_A})[0] == 200
    agent_seed._settled.clear()
    assert _list(lambda_context, WS_A, WENDY)[1]['count'] == 0


@pytest.mark.parametrize('claims', [VIC, WENDYS_TOKEN], ids=['a-viewer', 'a-token-for-its-admin'])
def test_a_viewer_or_a_credential_listing_seeds_nothing(env, lambda_context, claims):
    assert _list(lambda_context, WS_A, claims) == (200, {'items': [], 'count': 0})
    assert _partitions(env) == set()


def test_a_deployment_admin_who_is_only_its_editor_seeds_nothing_there(env, lambda_context):
    env.add_member(WS_A, 'admin-sub', role='editor')
    assert _list(lambda_context, WS_A, ADMIN)[1]['count'] == 0
    assert _partitions(env) == set()


def test_two_workspaces_each_get_their_own_and_never_see_the_others(env, lambda_context):
    a_ids = [item['agent_id'] for item in _list(lambda_context, WS_A, WENDY)[1]['items']]
    b_ids = [item['agent_id'] for item in _list(lambda_context, WS_B, BEA)[1]['items']]
    assert len(a_ids) == len(b_ids) == 1
    assert a_ids != b_ids
    assert _marker(env, WS_A)['state'] == _marker(env, WS_B)['state'] == 'done'
    assert call(lambda_context, 'GET', f'/agents/{b_ids[0]}', claims=WENDY,
                headers={'X-Workspace-Id': WS_A})[0] == 404


def test_the_deployments_seed_is_its_own_and_unchanged(env, lambda_context):
    """No header: the deployment's admin seeds the deployment's agent (its AGENTSEED marker), apart from A's."""
    _list(lambda_context, WS_A, WENDY)
    status, body = call(lambda_context, 'GET', '/agents')
    assert (status, [item['name'] for item in body['items']]) == (200, ['Autonomous Product'])
    assert env.agents.get_item(Key=agent_seed.DEFAULT_SEED.key)['Item']['state'] == 'done'
    assert body['items'][0]['agent_id'] not in [
        item['agent_id'] for item in _list(lambda_context, WS_A, WENDY)[1]['items']]


def _list_in_engineering_scope(lambda_context: Any, ws: str, claims: dict) -> tuple[int, dict]:
    """``_list`` inside ``ws``'s engineering scope, as the agents API's middleware enters it with the projects seam on
    (shared/engineering_workspace.py; the seam is off in this world)."""
    with use_scope(scope_of(ws)):
        return _list(lambda_context, ws, claims)


def test_its_admins_listing_seeds_its_own_engineering_agents_where_they_run_there(env, lambda_context, monkeypatch):
    """G3: with the engineering agents on, A's admin's listing inside A's engineering scope seeds Issue triage, Bug
    fixer and Feature builder in A's keys (before, only outside a workspace), lists them after Autonomous Product in
    the loop's order, and writes nothing of B's or of the deployment's."""
    monkeypatch.setenv('ENGINEERING_AGENTS', 'on')
    status, body = _list_in_engineering_scope(lambda_context, WS_A, WENDY)
    assert (status, [item['name'] for item in body['items']]) == (
        200, ['Autonomous Product', 'Issue triage', 'Bug fixer', 'Feature builder'])
    assert all(pk.startswith(f'WS#{WS_A}#') for pk in _partitions(env))
    markers = [env.agents.get_item(Key=agent_seed.marker_key(seed, WorkspaceScope(WS_A))).get('Item') or {}
               for seed in agent_seed.ENGINEERING_SEEDS]
    assert [marker.get('state') for marker in markers] == ['done', 'done', 'done']
    # B's admin gets B's own, never A's.
    b_ids = {item['agent_id'] for item in _list_in_engineering_scope(lambda_context, WS_B, BEA)[1]['items']}
    assert len(b_ids) == 4
    assert not b_ids & {item['agent_id'] for item in body['items']}


def test_outside_its_engineering_scope_a_workspace_gets_no_engineering_agent(env, lambda_context, monkeypatch):
    """The engineering agents on but the request not in A's engineering scope (the seam off): nothing engineering is
    seeded there, as the listing would not show it."""
    monkeypatch.setenv('ENGINEERING_AGENTS', 'on')
    assert [item['name'] for item in _list(lambda_context, WS_A, WENDY)[1]['items']] == ['Autonomous Product']
    assert {seed.key['pk'] for seed in agent_seed.ENGINEERING_SEEDS}.isdisjoint(_partitions(env))
    assert len(store.list_agents(env.agents, workspace=WorkspaceScope(WS_A))) == 1
