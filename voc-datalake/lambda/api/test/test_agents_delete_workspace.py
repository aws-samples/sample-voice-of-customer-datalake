"""A workspace's agent or workflow deleted for good (8.00.00, G118; shared/agents_delete.py, TENETS.md D5).

``DELETE /agents/{id}?permanent=true`` and ``DELETE /workflows/{id}?permanent=true``: a workspace admin's delete of an
ARCHIVED one of that workspace, recorded first in the workspace's own audit (``AUDIT#WS#{ws}``), its rows removed
through the workspace layer, its registry rows kept; refused while a run is live, for one still active, an engineering
one, a workflow an agent still names, the deployment's own, and (the archive's own gate) anyone but the workspace's
admin. Without ``permanent`` the routes archive, as before. On test_agents_workspace.py's world (moto): A with its
admin Wendy and viewer Vic, B with its admin Bea.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import patch

import pytest
from agents_handler_fixtures import call
from botocore.exceptions import ClientError
from moto_helpers import sorted_rows
from test_agents_workspace import BEA, VIC, WS_A, WS_B, A, _create, _in_a, env  # noqa: F401 (env: the fixture)

from shared import agents_delete
from shared import agents_store as store
from shared.test.agents_fixtures import agent_body
from shared.ws_repo import agent_registry_pk, agent_run_pk

RUN_ID: Final = 'ar_019a2b3c4d5e0123'
PERMANENT: Final = {'permanent': 'true'}


def _archived_agent(world: Any, lambda_context: Any, *, run_status: str = 'completed') -> dict:
    """A new agent of A, archived, with one run (``run_status``), its journal's event and the run's registry row."""
    agent = _create(lambda_context)
    world.agents.put_item(Item={**store.run_key(agent['agent_id'], RUN_ID, workspace=A), 'run_id': RUN_ID,
                                'agent_id': agent['agent_id'], 'status': run_status, 'workspace_id': WS_A})
    world.agents.put_item(Item={'pk': agent_run_pk(A, RUN_ID), 'sk': 'EVT#00000001', 'kind': 'message'})
    world.agents.put_item(Item={'pk': agent_registry_pk(A), 'sk': f'RUN#{RUN_ID}', 'run_id': RUN_ID})
    assert _in_a(lambda_context, 'DELETE', f"/agents/{agent['agent_id']}")[0] == 200
    return agent


def _delete(lambda_context: Any, path: str, **kwargs: Any) -> tuple[int, dict]:
    return _in_a(lambda_context, 'DELETE', path, query=PERMANENT, **kwargs)


def _partition(world: Any, pk: str) -> list[dict]:
    return [row for row in sorted_rows(world.agents) if row['pk'] == pk]


def _records(world: Any, ws: str = WS_A) -> list[dict]:
    return [row for row in sorted_rows(world.workspaces) if row['pk'] == f'AUDIT#WS#{ws}']


class TestAnAgentDeletedForGood:
    def test_its_rows_go_its_registry_stays_and_the_delete_is_recorded(
            self, env, lambda_context):  # noqa: F811 (the imported fixture)
        agent = _archived_agent(env, lambda_context)
        agent_id = agent['agent_id']
        status, answer = _delete(lambda_context, f'/agents/{agent_id}')
        assert (status, answer) == (200, {'success': True, 'deleted': agent_id, 'runs_deleted': 1})
        assert _partition(env, store.agent_key(agent_id, workspace=A)['pk']) == []
        assert _partition(env, agent_run_pk(A, RUN_ID)) == []
        assert {row['sk'] for row in _partition(env, agent_registry_pk(A))} >= {f'AGENT#{agent_id}', f'RUN#{RUN_ID}'}
        [record] = [row for row in _records(env) if row['kind'] == agents_delete.AGENT_DELETED]
        assert (record['agent_id'], record['runs'], record['actor']) == (
            agent_id, 1, {'sub': 'sub-wendy', 'kind': 'user'})

    def test_one_still_active_is_refused_and_keeps_everything(
            self, env, lambda_context):  # noqa: F811 (the imported fixture)
        agent = _create(lambda_context)
        before = sorted_rows(env.agents)
        status, answer = _delete(lambda_context, f"/agents/{agent['agent_id']}")
        assert (status, answer['code']) == (409, 'not_archived')
        assert sorted_rows(env.agents) == before

    @pytest.mark.parametrize('run_status', ['queued', 'running', 'needs_human'])
    def test_one_with_a_live_run_is_refused(self, env, lambda_context, run_status):  # noqa: F811 (the imported fixture)
        agent = _archived_agent(env, lambda_context, run_status=run_status)
        before = sorted_rows(env.agents)
        status, answer = _delete(lambda_context, f"/agents/{agent['agent_id']}")
        assert (status, answer['code']) == (409, 'run_live')
        assert sorted_rows(env.agents) == before

    def test_one_whose_record_cannot_be_written_keeps_everything_with_the_503(
            self, env, lambda_context):  # noqa: F811 (the imported fixture)
        agent = _archived_agent(env, lambda_context)
        before = sorted_rows(env.agents)
        refused = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'PutItem')
        with patch.object(agents_delete, 'put_workspace_audit_row', side_effect=refused):
            status, answer = _delete(lambda_context, f"/agents/{agent['agent_id']}")
        assert (status, answer['code']) == (503, 'delete_not_recorded')
        assert sorted_rows(env.agents) == before

    def test_another_workspaces_admin_finds_no_such_agent(
            self, env, lambda_context):  # noqa: F811 (the imported fixture)
        agent = _archived_agent(env, lambda_context)
        before = sorted_rows(env.agents)
        status, _answer = call(lambda_context, 'DELETE', f"/agents/{agent['agent_id']}", claims=BEA,
                               headers={'X-Workspace-Id': WS_B}, query=PERMANENT)
        assert status == 404
        assert sorted_rows(env.agents) == before

    def test_a_viewer_deletes_nothing(self, env, lambda_context):  # noqa: F811 (the imported fixture)
        agent = _archived_agent(env, lambda_context)
        before = sorted_rows(env.agents)
        assert _delete(lambda_context, f"/agents/{agent['agent_id']}", claims=VIC)[0] == 403
        assert sorted_rows(env.agents) == before

    def test_a_word_other_than_true_or_false_is_a_400(self, env, lambda_context):  # noqa: F811 (the imported fixture)
        agent = _archived_agent(env, lambda_context)
        status, _answer = _in_a(lambda_context, 'DELETE', f"/agents/{agent['agent_id']}",
                                query={'permanent': 'yes'})
        assert status == 400
        assert _partition(env, store.agent_key(agent['agent_id'], workspace=A)['pk']) != []


def test_the_deployments_agent_keeps_its_archive(env, lambda_context):  # noqa: F811 (the imported fixture)
    """The deployment's own agents are archived, never deleted for good (400 ``workspace_only``)."""
    status, created = call(lambda_context, 'POST', '/agents', body=agent_body(name='Deployment crew',
                                                                              scope={'all': True}))
    assert status == 201, created
    agent_id = created['agent']['agent_id']
    assert call(lambda_context, 'DELETE', f'/agents/{agent_id}')[0] == 200
    status, answer = call(lambda_context, 'DELETE', f'/agents/{agent_id}', query=PERMANENT)
    assert (status, answer['code']) == (400, 'workspace_only')
    kept = store.get_agent(env.agents, agent_id, workspace=None)
    assert kept is not None
    assert kept['status'] == store.AGENT_STATUS_ARCHIVED


class TestAWorkflowDeletedForGood:
    def test_one_an_archived_agent_still_names_is_refused_until_that_agent_is_gone(
            self, env, lambda_context):  # noqa: F811 (the imported fixture)
        agent = _archived_agent(env, lambda_context)
        workflow_id = agent['workflow_id']
        assert _in_a(lambda_context, 'DELETE', f'/workflows/{workflow_id}')[0] == 200
        status, answer = _delete(lambda_context, f'/workflows/{workflow_id}')
        assert (status, answer['code']) == (409, 'workflow_in_use')
        assert _delete(lambda_context, f"/agents/{agent['agent_id']}")[0] == 200
        status, answer = _delete(lambda_context, f'/workflows/{workflow_id}')
        assert (status, answer['deleted']) == (200, workflow_id)
        assert _partition(env, store.workflow_current_key(workflow_id, workspace=A)['pk']) == []
        assert f'WORKFLOW#{workflow_id}' in {row['sk'] for row in _partition(env, agent_registry_pk(A))}

    def test_its_delete_is_recorded_with_its_revisions(self, env, lambda_context):  # noqa: F811 (the imported fixture)
        agent = _archived_agent(env, lambda_context)
        workflow_id = agent['workflow_id']
        _in_a(lambda_context, 'DELETE', f'/workflows/{workflow_id}')
        _delete(lambda_context, f"/agents/{agent['agent_id']}")
        status, answer = _delete(lambda_context, f'/workflows/{workflow_id}')
        [record] = [row for row in _records(env) if row['kind'] == agents_delete.WORKFLOW_DELETED]
        assert (status, record['workflow_id'], record['revisions']) == (200, workflow_id, answer['revisions_deleted'])
        assert answer['revisions_deleted'] >= 1

    def test_one_still_active_is_refused(self, env, lambda_context):  # noqa: F811 (the imported fixture)
        workflow_id = _create(lambda_context)['workflow_id']
        status, answer = _delete(lambda_context, f'/workflows/{workflow_id}')
        assert (status, answer['code']) == (409, 'not_archived')
        assert _partition(env, store.workflow_current_key(workflow_id, workspace=A)['pk']) != []
