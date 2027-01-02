"""The agents API inside a workspace (7.80.00, docs/multi-workspace.md, the project plan 3g3-a).

With ``X-Workspace-Id`` the agents and workflows routes act on that workspace's own rows: any member reads, its
admins acting for themselves write. Its admin's first listing seeds its own default agent
(test_agents_workspace_seed.py), an engineering agent or flow is refused, and no run
starts there (enable, Run now, cancel and decision answer 409 before any run or lock is written) until the agents'
runtime moves into the workspace. The two-workspace isolation of every route is proven by the cross-workspace suite
(cross_workspace_worlds.py); these are the rules inside one workspace."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from agents_handler_fixtures import ADMIN, api, call
from moto_helpers import sorted_rows

import agents_handler
from shared import (
    agent_runs_scope,
    agents_on,
    deployment_freeze_routes,
    engineering_scope,
    engineering_templates,
    request_workspace,
    workflow_schema,
)
from shared import agents_store as store
from shared.test.agents_fixtures import CATEGORIES, AgentsEnv, agent_body
from shared.workspace import MembershipCache
from shared.workspace_settings import settings_key
from shared.ws_repo import WorkspaceScope

WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
A = WorkspaceScope(WS_A)
#: A's admin, in no deployment group.
WENDY = {'sub': 'sub-wendy', 'cognito:username': 'wendy', 'cognito:groups': 'users'}
#: A's viewer.
VIC = {'sub': 'sub-vic', 'cognito:username': 'vic', 'cognito:groups': 'users'}
#: B's admin.
BEA = {'sub': 'sub-bea', 'cognito:username': 'bea', 'cognito:groups': 'users'}
#: An MCP token Wendy minted (a delegated caller acting for her).
WENDYS_TOKEN = {'sub': 'mcp:tok_1', 'voc:acting_subject': 'sub-wendy', 'cognito:groups': 'users'}
IN_A = {'X-Workspace-Id': WS_A}


@pytest.fixture
def env() -> Iterator[AgentsEnv]:
    with api() as made, patch.object(request_workspace, '_MEMBERSHIPS', MembershipCache()):
        made.add_member(WS_A, 'sub-wendy', role='admin')
        made.add_member(WS_A, 'sub-vic', role='viewer')
        made.add_member(WS_B, 'sub-bea', role='admin')
        # A's own categories (an agent's scope is checked against its workspace's, never the deployment's).
        made.aggregates.put_item(Item={**settings_key(WS_A, 'categories'), 'categories': CATEGORIES})
        yield made


def _in_a(lambda_context: Any, method: str, path: str, *, claims: dict = WENDY, **kwargs: Any) -> tuple[int, dict]:
    return call(lambda_context, method, path, claims=claims, headers=IN_A, **kwargs)


def _rows(env: AgentsEnv) -> list[dict[str, Any]]:
    return sorted_rows(env.agents)


#: The run id a test stores for its agent.
_RUN_ID = 'ar_019a2b3c4d5e0123'


def _assert_started_in_a(env: AgentsEnv, agent: dict, run_id: str) -> None:
    """The run's execution was started naming A."""
    execution = json.loads(env.sfn.start_execution.call_args.kwargs['input'])
    assert execution == {'run_id': run_id, 'agent_id': agent['agent_id'], 'workspace_id': WS_A}


def _with_run(env: AgentsEnv, lambda_context: Any, status: str) -> tuple[dict, str]:
    """A new agent of A, and a run of it in ``status`` stored in A's keys, naming A."""
    agent = _create(lambda_context)
    env.agents.put_item(Item={**store.run_key(agent['agent_id'], _RUN_ID, workspace=A), 'run_id': _RUN_ID,
                              'agent_id': agent['agent_id'], 'status': status, 'workspace_id': WS_A})
    return agent, _RUN_ID


def _with_copied_run(env: AgentsEnv, lambda_context: Any, **fields: Any) -> tuple[dict, str, dict]:
    """A new agent of A, and a run of it (``fields``, no ``workspace_id``) stored both in A's keys and, its original,
    in the deployment's; the agent, the run's id and the original row."""
    agent = _create(lambda_context)
    copied = {'run_id': _RUN_ID, 'agent_id': agent['agent_id'], **fields}
    env.agents.put_item(Item={**store.run_key(agent['agent_id'], _RUN_ID, workspace=A), **copied})
    original = {**store.run_key(agent['agent_id'], _RUN_ID, workspace=None), **copied}
    env.agents.put_item(Item=original)
    return agent, _RUN_ID, original


def _create(lambda_context: Any, **overrides: Any) -> dict:
    status, body = _in_a(lambda_context, 'POST', '/agents', body=agent_body(**overrides))
    assert status == 201, body
    return body['agent']


def _run_now(lambda_context: Any) -> tuple[dict, str]:
    """A new agent of A and the run its Run now started in A (202)."""
    agent = _create(lambda_context)
    status, answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/run")
    assert status == 202, answer
    return agent, answer['run']['run_id']


def _outside_a(env: AgentsEnv) -> list[tuple[str, str]]:
    """Every row's key that is not A's own, but the heartbeat's registry row of A (W1: shared/agents_on.py)."""
    return [(row['pk'], row['sk']) for row in _rows(env) if not row['pk'].startswith(f'WS#{WS_A}#')
            and (row['pk'], row['sk']) != (agents_on.REGISTRY_PK, f'WS#{WS_A}')]


class TestAgentsOfAWorkspace:
    def test_its_admin_creates_lists_and_reads_its_own_agents(self, env, lambda_context):
        agent = _create(lambda_context)
        # The agent and its own copy of the template, each with its registry row, all in A's partitions.
        assert {row['pk'].split('#')[2] for row in _rows(env)} == {'AGENT', 'WORKFLOW', 'AGENT_REGISTRY'}
        assert all(row['pk'].startswith(f'WS#{WS_A}#') for row in _rows(env))
        status, listed = _in_a(lambda_context, 'GET', '/agents')
        assert (status, [item['agent_id'] for item in listed['items']]) == (200, [agent['agent_id']])
        assert _in_a(lambda_context, 'GET', f"/agents/{agent['agent_id']}", claims=VIC)[0] == 200
        # Without the header: the deployment's agents (the default one seeded for its admin), never A's.
        status, deployment = call(lambda_context, 'GET', '/agents')
        assert status == 200
        assert agent['agent_id'] not in [item['agent_id'] for item in deployment['items']]
        assert call(lambda_context, 'GET', f"/agents/{agent['agent_id']}")[0] == 404

    def test_a_deployment_admin_who_is_its_viewer_sees_every_agent(self, env, lambda_context):
        """As on the workspace's other routes, a deployment admin acting for themselves is not narrowed by the
        workspace's categories: as its viewer they see an agent scoped to a category (and cannot write)."""
        env.add_member(WS_A, 'admin-sub', role='viewer')
        agent = _create(lambda_context, scope={'all': False, 'categories': ['billing']})
        status, listed = _in_a(lambda_context, 'GET', '/agents', claims=ADMIN)
        assert (status, [item['agent_id'] for item in listed['items']]) == (200, [agent['agent_id']])
        assert _in_a(lambda_context, 'GET', f"/agents/{agent['agent_id']}", claims=ADMIN)[0] == 200
        assert _in_a(lambda_context, 'PUT', f"/agents/{agent['agent_id']}", claims=ADMIN, body={'name': 'x'})[0] == 403

    @pytest.mark.parametrize('claims', [VIC, ADMIN, WENDYS_TOKEN], ids=['a-viewer', 'a-deployment-admin', 'a-token'])
    def test_only_its_admin_acting_for_themselves_writes(self, env, lambda_context, claims):
        """A viewer, an editor who is a deployment admin (the ``admins`` group grants nothing in a workspace) and a
        token acting for A's admin are each refused, nothing written."""
        if claims is ADMIN:
            env.add_member(WS_A, 'admin-sub', role='editor')
        status, _body = _in_a(lambda_context, 'POST', '/agents', claims=claims, body=agent_body())
        assert status == 403
        assert _rows(env) == []

    def test_an_engineering_agent_is_refused_in_a_workspace(self, env, lambda_context):
        body = agent_body(engineering={'connection': None, 'language': None, 'feedback_type': 'bug'})
        status, answer = _in_a(lambda_context, 'POST', '/agents', body=body)
        assert status == 400
        assert 'deployment' in answer['error']
        assert _rows(env) == []

    def test_a_workflow_of_another_workspace_is_no_workflow_here(self, env, lambda_context):
        theirs = store.create_workflow(env.agents, workflow_schema.default_template(), created_by='sub-bea',
                                       username='bea', now=store.utc_now(), workspace=WorkspaceScope(WS_B))
        before = _rows(env)
        status, answer = _in_a(lambda_context, 'POST', '/agents', body=agent_body(workflow_id=theirs['workflow_id']))
        assert (status, answer['error']) == (400, 'workflow_id does not name a workflow')
        assert _rows(env) == before

    def test_its_agent_runs_as_one_of_its_current_members_only(self, env, lambda_context):
        """``owner_sub`` (who an agent's runs act as) named in a workspace is one of its current members: another
        workspace's admin, someone who was removed or anyone else is 400 and nothing is written or changed; a member
        (its viewer too) is kept. Unnamed, the agent runs as the admin who created it, as in the deployment."""
        env.add_member(WS_A, 'sub-gone', role='editor')
        env.workspaces.delete_item(Key={'pk': f'WS#{WS_A}', 'sk': 'MEMBER#sub-gone'})
        for stranger in ('sub-bea', 'sub-gone', 'admin-sub'):
            status, answer = _in_a(lambda_context, 'POST', '/agents', body=agent_body(owner_sub=stranger))
            assert (status, answer['error']) == (400, agents_handler.OWNER_NOT_A_MEMBER), stranger
        assert _rows(env) == []
        assert _create(lambda_context)['owner_sub'] == 'sub-wendy'
        agent = _create(lambda_context, name='Viewer run', owner_sub='sub-vic')
        assert agent['owner_sub'] == 'sub-vic'
        path = f"/agents/{agent['agent_id']}"
        before = _rows(env)
        status, answer = _in_a(lambda_context, 'PUT', path, body={'owner_sub': 'sub-bea'})
        assert (status, answer['error'], _rows(env)) == (400, agents_handler.OWNER_NOT_A_MEMBER, before)
        # An edit that names no owner keeps the stored one, even once that member has left.
        env.workspaces.delete_item(Key={'pk': f'WS#{WS_A}', 'sk': 'MEMBER#sub-vic'})
        status, answer = _in_a(lambda_context, 'PUT', path, body={'description': 'Still here'})
        assert (status, answer['agent']['owner_sub']) == (200, 'sub-vic')


class TestATokenMintedInTheWorkspace:
    """7.80.00: an MCP token minted inside A sends A's X-Workspace-Id to the agents API too (shared/mcp_delegate.py):
    its agents_list is A's agents, and its Run now is refused (a delegated caller writes nothing in a workspace), so
    the MCP server does not offer it agents_run (api/mcp_global_handler.py ``NOT_OFFERED_TO_A_WORKSPACE_TOKEN``)."""

    @pytest.mark.usefixtures('env')
    def test_its_agents_list_is_the_workspaces_agents(self, lambda_context):
        agent = _create(lambda_context)
        status, listed = _in_a(lambda_context, 'GET', '/agents', claims=WENDYS_TOKEN)
        assert (status, [item['agent_id'] for item in listed['items']]) == (200, [agent['agent_id']])

    def test_its_run_now_is_refused_and_starts_nothing(self, env, lambda_context):
        agent = _create(lambda_context)
        before = _rows(env)
        status, _body = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/run", claims=WENDYS_TOKEN)
        assert (status, _rows(env)) == (403, before)
        env.sfn.start_execution.assert_not_called()


class TestRunsInAnyWorkspace:
    """W1 (7.617.00): without the engineering scope set, a workspace's agent is turned on and runs in its own keys;
    turning it on registers the workspace for the heartbeat (shared/agents_on.py), and nothing else is outside it."""

    @pytest.mark.parametrize(('method', 'tail', 'body'), [('POST', '/enable', None), ('PUT', '', {'enabled': True})],
                             ids=['enable', 'update'])
    def test_an_agent_is_turned_on_there_and_its_workspace_registered(self, env, lambda_context, method, tail, body):
        agent = _create(lambda_context)
        assert agents_on.listed(env.agents) == ([], None)
        status, answer = _in_a(lambda_context, method, f"/agents/{agent['agent_id']}{tail}", body=body)
        assert (status, answer['agent']['enabled']) == (200, True), answer
        assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS_A]
        assert _outside_a(env) == []
        # Turning it off is a plain update.
        assert _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/disable")[0] == 200

    def test_an_agent_created_on_registers_its_workspace(self, env, lambda_context):
        status, made = _in_a(lambda_context, 'POST', '/agents', body=agent_body(enabled=True))
        assert (status, made['agent']['enabled']) == (201, True), made
        assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS_A]

    def test_run_now_starts_a_run_in_the_workspaces_own_keys(self, env, lambda_context):
        agent, run_id = _run_now(lambda_context)
        run = store.get_run(env.agents, agent['agent_id'], run_id, workspace=A) or {}
        assert (run.get('workspace_id'), _outside_a(env)) == (WS_A, [])
        _assert_started_in_a(env, agent, run_id)

    @pytest.mark.parametrize(('tail', 'body', 'was', 'status'), [('cancel', None, 'running', 'cancelled'),
                                                                 ('decision', {'decision': 'stop'}, 'needs_human',
                                                                  'completed')])
    def test_a_runs_cancel_and_decision_act_in_the_workspaces_own_keys(self, env, lambda_context, tail, body, was,
                                                                        status):
        agent, run_id = _with_run(env, lambda_context, was)
        answered, _answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/runs/{run_id}/{tail}", body=body)
        assert answered == 200
        stored = store.get_run(env.agents, agent['agent_id'], run_id, workspace=A) or {}
        assert (stored.get('status'), _outside_a(env)) == (status, [])

    @pytest.mark.usefixtures('env')
    def test_a_pause_needs_an_agent_that_is_on(self, lambda_context):
        agent = _create(lambda_context)
        assert _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/pause")[0] == 409
        status, answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/resume")
        assert (status, answer['agent']['paused']) == (200, False)


class TestRunsInTheEngineeringScopesWorkspace:
    """3g3-r2a: with ``-c engineeringWorkspace`` naming A (default's id after the cut-over), a run of A's agent is
    started, cancelled and decided in A, every row in A's keys; since W1 every other workspace's runs in its own."""

    @pytest.fixture(autouse=True)
    def scope_is_a(self) -> Iterator[None]:
        # (both readers, as -c engineeringWorkspace sets the one variable they read: 3g3-c slice 3a's gate reads
        # shared/engineering_scope.py's)
        with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', WS_A), \
                patch.object(engineering_scope, 'ENGINEERING_SCOPE', WS_A):
            yield

    def test_run_now_starts_a_run_in_the_workspaces_own_keys(self, env, lambda_context):
        agent, run_id = _run_now(lambda_context)
        rows = {(row['pk'], row['sk']): row for row in _rows(env)}
        assert all(pk.startswith(f'WS#{WS_A}#') for pk, _sk in rows)
        run = rows[f"WS#{WS_A}#AGENT#{agent['agent_id']}", f'RUN#{run_id}']
        assert (run['workspace_id'], run['gsi1pk']) == (WS_A, f'WS#{WS_A}#RUNS_ACTIVE')
        assert rows[f'WS#{WS_A}#AGENT_REGISTRY', f'RUN#{run_id}']['run_id'] == run_id
        assert any(pk == f'WS#{WS_A}#RUN#{run_id}' and sk.startswith('EVT#') for pk, sk in rows)
        _assert_started_in_a(env, agent, run_id)

    @pytest.mark.usefixtures('env')
    def test_it_is_turned_on_there_the_heartbeat_waking_it(self, lambda_context):
        """3g3-r2b: the heartbeat wakes default's agents in default's workspace, so an agent there may be turned on."""
        agent = _create(lambda_context)
        status, answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/enable")
        assert (status, answer['agent']['enabled']) == (200, True)

    def test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys(self, env, lambda_context):
        """The run lock's refusal reads the agent again (7.462.00 ``_run_refused``) in the run's workspace: the busy
        409, never the 404 of the deployment's rows, where the agent is not."""
        agent = _create(lambda_context)
        first, _answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/run")
        status, answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/run")
        assert (first, status, answer['error']) == (202, 409, agents_handler.RUN_IN_PROGRESS)
        assert env.sfn.start_execution.call_count == 1

    def test_an_owner_who_left_is_refused_with_its_code_on_a_run_and_on_turning_it_on(self, env, lambda_context):
        """3g3-r2d: a copied agent whose owner has left default is never turned on (Enable, or an update turning it
        on): 409 ``agent_owner_left``, as its Run now, and nothing written; it is turned on once its owner is a member."""
        agent = _create(lambda_context)
        before = _rows(env)
        with patch.object(agents_handler, 'is_current_member', return_value=False):
            answers = [_in_a(lambda_context, method, path, body=body) for method, path, body in (
                ('POST', f"/agents/{agent['agent_id']}/run", None),
                ('POST', f"/agents/{agent['agent_id']}/enable", None),
                ('PUT', f"/agents/{agent['agent_id']}", {'enabled': True}))]
        assert [(status, answer['code']) for status, answer in answers] == [(409, 'agent_owner_left')] * 3
        assert _rows(env) == before
        status, answer = _in_a(lambda_context, 'PUT', f"/agents/{agent['agent_id']}", body={'enabled': True})
        assert (status, answer['agent']['enabled']) == (200, True)

    @pytest.mark.usefixtures('env')
    def test_enable_and_an_update_agree_for_an_agent_already_on_whose_owner_left(self, lambda_context):
        """3g3-r2e: the owner check is the turning on's (3g3-r2d); an agent already on is not turned on again, so
        Enable and an update with ``enabled: true`` both answer 200, as before. Its runs are still refused
        (``agent_owner_left``) and every tick skips it (``owner_not_member``)."""
        agent = _create(lambda_context)
        assert _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/enable")[0] == 200
        with patch.object(agents_handler, 'is_current_member', return_value=False):
            answers = [_in_a(lambda_context, method, path, body=body) for method, path, body in (
                ('POST', f"/agents/{agent['agent_id']}/enable", None),
                ('PUT', f"/agents/{agent['agent_id']}", {'enabled': True}),
                ('POST', f"/agents/{agent['agent_id']}/run", None))]
        assert [status for status, _answer in answers] == [200, 200, 409]
        assert answers[2][1]['code'] == 'agent_owner_left'

    def test_a_run_whose_owner_left_the_workspace_starts_nothing(self, env, lambda_context):
        agent = _create(lambda_context)
        before = _rows(env)
        with patch.object(agents_handler, 'is_current_member', return_value=False):
            status, answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/run")
        assert (status, answer['error']) == (409, agents_handler.OWNER_LEFT)
        assert _rows(env) == before
        env.sfn.start_execution.assert_not_called()

    def test_its_run_is_cancelled_in_its_own_keys(self, env, lambda_context):
        agent, run_id = _with_run(env, lambda_context, 'running')
        status, _answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/runs/{run_id}/cancel")
        assert status == 200
        rows = {(row['pk'], row['sk']): row for row in _rows(env)}
        assert rows[f"WS#{WS_A}#AGENT#{agent['agent_id']}", f'RUN#{run_id}']['status'] == 'cancelled'
        assert any(pk == f'WS#{WS_A}#RUN#{run_id}' for pk, _sk in rows)
        assert all(pk.startswith(f'WS#{WS_A}#') for pk, _sk in rows)

    def test_its_run_is_decided_in_its_own_keys(self, env, lambda_context):
        agent, run_id = _with_run(env, lambda_context, 'needs_human')
        status, answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/runs/{run_id}/decision",
                               body={'decision': 'stop'})
        assert (status, answer['run']['status']) == (200, 'completed'), answer
        assert all(row['pk'].startswith(f'WS#{WS_A}#') for row in _rows(env))

    @pytest.mark.parametrize(('decision', 'status'), [('stop', 'completed'), ('accept', 'queued')])
    def test_a_copied_run_is_decided_in_the_workspace_and_never_on_the_deployments_row(self, env, lambda_context,
                                                                                       decision, status):
        """M2's copy of a deployment run (7.433.00) names no ``workspace_id``: it is still decided in the scope it was
        read in, its resume stamped with the workspace and its execution naming it; the deployment's own row (the
        copy's original) is never touched."""
        agent, run_id, original = _with_copied_run(  # a gate: accept or stop
            env, lambda_context, status='needs_human', model_calls=0, steps=0,
            needs_human={'reason': 'no_fail_path', 'node_id': 'a'})
        status_code, answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/runs/{run_id}/decision",
                                    body={'decision': decision})
        assert (status_code, answer['run']['status']) == (200, status), answer
        rows = {(row['pk'], row['sk']): row for row in _rows(env)}
        assert rows[original['pk'], original['sk']] == original
        copy = rows[f"WS#{WS_A}#AGENT#{agent['agent_id']}", f'RUN#{run_id}']
        assert copy['status'] == status
        assert any(pk == f'WS#{WS_A}#RUN#{run_id}' for pk, _sk in rows)
        if decision == 'accept':
            assert copy['workspace_id'] == WS_A
            execution = json.loads(env.sfn.start_execution.call_args.kwargs['input'])
            assert execution['workspace_id'] == WS_A

    def test_a_copied_run_is_cancelled_in_the_workspace(self, env, lambda_context):
        agent, run_id, original = _with_copied_run(env, lambda_context, status='running')
        status_code, _answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/runs/{run_id}/cancel")
        assert status_code == 200
        rows = {(row['pk'], row['sk']): row for row in _rows(env)}
        assert rows[original['pk'], original['sk']] == original
        assert rows[f"WS#{WS_A}#AGENT#{agent['agent_id']}", f'RUN#{run_id}']['status'] == 'cancelled'

    def test_an_engineering_agent_there_is_its_scopes_own_and_gated_as_its_routes(self, env, lambda_context):
        """3g3-c slice 3a: in the engineering scope's own workspace an engineering agent (M2's copy) is no longer
        refused as another workspace's. Its Run now is gated as every engineering route there (shared/
        engineering_gate.py): with the projects seam off here the header cannot be resolved, so it fails closed, 409
        pointing to default; its enable meets the engineering module's own check (off here). Nothing is written."""
        agent = _create(lambda_context)
        env.agents.update_item(Key=store.agent_key(agent['agent_id'], workspace=A), UpdateExpression='SET engineering = :e',
                               ExpressionAttributeValues={':e': {'feedback_type': 'bug'}})
        before = _rows(env)
        status, answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/run")
        assert (status, answer['code'], answer['error']) == (
            409, 'moved_into_default', deployment_freeze_routes.ENGINEERING_IN_DEFAULT_MESSAGE)
        status, answer = _in_a(lambda_context, 'POST', f"/agents/{agent['agent_id']}/enable")
        assert (status, answer['error']) == (
            400, 'an engineering agent needs the engineering agents module (-c engineeringAgents=true)')
        assert _rows(env) == before
        env.sfn.start_execution.assert_not_called()

    @pytest.mark.parametrize('owner', [None, 'sub-gone'], ids=['ownerless', 'not-a-member'])
    @pytest.mark.parametrize(('method', 'path', 'body'), [('POST', '/enable', None), ('PUT', '', {'enabled': True})],
                             ids=['enable', 'update'])
    def test_an_engineering_agent_with_no_current_owner_is_turned_on_by_defaults_admin(
            self, env, lambda_context, owner: str | None, method: str, path: str, body: dict | None):
        """7.590.00's landing review: an M2-copied engineering agent whose owner an erasure cleared, or who is no member
        of default, is turned on by one of default's admins, who it then runs as (``_run_as``; the heartbeat re-checks
        that owner against default's admins). Its owner cannot be chosen (400 ``RUNS_AS_ENABLER``), so the owner check
        of another agent's turning on (409 ``agent_owner_left``) would leave it off for good."""
        agent = _create(lambda_context)
        key = store.agent_key(agent['agent_id'], workspace=A)
        env.agents.update_item(Key=key, UpdateExpression='SET engineering = :e, enabled = :f',
                               ExpressionAttributeValues={':e': {'feedback_type': 'bug'}, ':f': False})
        if owner is None:   # (as the erasure leaves it: owner_sub and owner_username REMOVEd, the agent off)
            env.agents.update_item(Key=key, UpdateExpression='REMOVE owner_sub, owner_username')
        else:
            env.agents.update_item(Key=key, UpdateExpression='SET owner_sub = :o', ExpressionAttributeValues={':o': owner})
        with patch.object(agents_handler, '_check_engineering'), \
                patch.object(agents_handler, '_not_ready', return_value=None):
            status, answer = _in_a(lambda_context, method, f"/agents/{agent['agent_id']}{path}", body=body)
        stored = store.get_agent(env.agents, agent['agent_id'], workspace=A) or {}
        assert (status, answer.get('code'), stored.get('enabled'), stored.get('owner_sub')) == (
            200, None, True, 'sub-wendy')

    def test_another_workspaces_run_starts_in_its_own_keys(self, env, lambda_context):
        bea = {'sub': 'sub-bea', 'cognito:username': 'bea', 'cognito:groups': 'users'}
        in_b = {'X-Workspace-Id': WS_B}
        env.aggregates.put_item(Item={**settings_key(WS_B, 'categories'), 'categories': CATEGORIES})
        status, made = call(lambda_context, 'POST', '/agents', claims=bea, headers=in_b, body=agent_body())
        assert status == 201, made
        status, answer = call(lambda_context, 'POST', f"/agents/{made['agent']['agent_id']}/run", claims=bea,
                              headers=in_b)
        assert status == 202, answer
        execution = json.loads(env.sfn.start_execution.call_args.kwargs['input'])
        assert execution['workspace_id'] == WS_B
        assert all(not row['pk'].startswith(f'WS#{WS_A}#') for row in _rows(env)
                   if row.get('agent_id') == made['agent']['agent_id'])


class TestWorkflowsOfAWorkspace:
    @pytest.mark.usefixtures('env')
    def test_its_library_holds_its_own_flows_and_who_uses_them(self, lambda_context):
        agent = _create(lambda_context)
        status, library = _in_a(lambda_context, 'GET', '/workflows', claims=VIC)
        assert status == 200
        stored = [item for item in library['items'] if not item['builtin']]
        assert [item['workflow_id'] for item in stored] == [agent['workflow_id']]
        assert [user['agent_id'] for user in stored[0]['used_by']['automations']] == [agent['agent_id']]
        assert [item['workflow_id'] for item in call(lambda_context, 'GET', '/workflows')[1]['items']] == [
            workflow_schema.DEFAULT_WORKFLOW_ID]

    def test_an_engineering_flow_is_refused_in_a_workspace(self, env, lambda_context):
        definition = engineering_templates.list_templates()[0]['definition']
        status, answer = _in_a(lambda_context, 'POST', '/workflows', body={'definition': definition})
        assert status == 409
        assert 'deployment' in answer['error']
        assert _rows(env) == []


@pytest.mark.parametrize('resolve', [False, True], ids=['seam-off', 'born-on-workspaces'])
@pytest.mark.parametrize('engineering', [False, True], ids=['no-engineering', 'engineering-on'])
@pytest.mark.usefixtures('env')
def test_a_workflow_and_an_agent_created_in_a_workspace_read_back_there_only(lambda_context, resolve, engineering):
    """The live e2e saw ``GET /workflows/{id}`` 404 after its create: on the server both use the request's scope, on a
    deployment born on workspaces (``PROJECTS_RESOLVE``) and with the engineering agents' middleware on alike, so a
    create read back with the same header finds it, and B or no header does not."""
    from shared import project_request_scope

    with patch.object(project_request_scope, 'RESOLVE', resolve), \
            patch.object(agents_handler, 'engineering_agents_on', return_value=engineering):
        status, created = _in_a(lambda_context, 'POST', '/workflows', body={'definition': _named_flow()})
        assert status == 201, created
        workflow_id = created['workflow']['workflow_id']
        agent = _create(lambda_context, workflow_id=workflow_id)
        for path in (f'/workflows/{workflow_id}', f"/agents/{agent['agent_id']}"):
            status, body = _in_a(lambda_context, 'GET', path, claims=VIC)
            assert status == 200, (path, body)
            assert call(lambda_context, 'GET', path, headers={'X-Workspace-Id': WS_B}, claims=BEA)[0] == 404
            assert call(lambda_context, 'GET', path)[0] == 404
        assert _in_a(lambda_context, 'GET', f'/workflows/{workflow_id}')[1]['workflow']['used_by']['automations'][0][
            'agent_id'] == agent['agent_id']


def _named_flow() -> dict[str, Any]:
    return {**workflow_schema.default_template(), 'name': 'Trail flow'}
