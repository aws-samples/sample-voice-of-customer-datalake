"""shared/agents_store.py, a run in a workspace (3g3-r2a): started, counted, journalled and finished in the workspace's
own keys, its journal registered for the workspace's hard delete, its execution's input naming the workspace; the
deployment's run as before. The store takes the scope the caller checked (shared/agent_runs_scope.py)."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from shared import agents_store as store
from shared import workflow_schema
from shared.engineering_scope import use_scope
from shared.test.agents_fixtures import CATEGORIES, agent_body, agents_env
from shared.ws_repo import OutOfScopeError, WorkspaceScope

NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
WS = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
SCOPE = WorkspaceScope(WS)


def _agent(env: Any, workspace: WorkspaceScope | None) -> dict:
    fields = store.normalize_agent(agent_body(), CATEGORIES)
    fields['workflow_id'] = workflow_schema.DEFAULT_WORKFLOW_ID
    created = store.create_agent(env.agents, fields, created_by='sub-ada', now=NOW, workspace=workspace)
    stored = store.get_agent(env.agents, created['agent_id'], workspace=workspace)
    assert stored is not None
    return stored


def _start(env: Any, agent: dict, workspace: WorkspaceScope | None) -> dict:
    run = store.start_run(env.agents, agent, store.RunStart(trigger='manual', requested_by='sub-ada',
                                                            workflow_revision=1, workspace=workspace), now=NOW)
    assert run is not None
    return run


def _rows(env: Any) -> dict[tuple[str, str], dict]:
    return {(row['pk'], row['sk']): row for row in env.agents.scan(ConsistentRead=True)['Items']}


class TestARunInAWorkspace:
    def test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row(self):
        with agents_env() as env:
            agent = _agent(env, SCOPE)
            run = _start(env, agent, SCOPE)
            rows = _rows(env)
            # Each row read with .get: a break that leaves one out is red at its assert, never a KeyError.
            stored = rows.get((f"WS#{WS}#AGENT#{agent['agent_id']}", f"RUN#{run['run_id']}"), {})
            assert (stored.get('gsi1pk'), stored.get('workspace_id')) == (f'WS#{WS}#RUNS_ACTIVE', WS)
            assert rows.get((f'WS#{WS}#AGENT_REGISTRY', f"RUN#{run['run_id']}"), {}).get('run_id') == run['run_id']
            assert rows.get((f"WS#{WS}#AGENT#{agent['agent_id']}", 'META'), {}).get('active_run_id') == run['run_id']
            assert all(pk.startswith(f'WS#{WS}#') for pk, _sk in rows)

    def test_its_journal_counter_and_finish_stay_in_the_workspace(self):
        with agents_env() as env:
            agent = _agent(env, SCOPE)
            run = _start(env, agent, SCOPE)
            event = store.append_event(env.agents, agent['agent_id'], run['run_id'], 'decision', 'queued', now=NOW,
                                       role='system', workspace=SCOPE)
            assert event['pk'] == f"WS#{WS}#RUN#{run['run_id']}"
            store.count_month_calls(env.agents, agent, 2, now=NOW, workspace=SCOPE)
            finished = store.finish_run(env.agents, agent['agent_id'], run['run_id'], 'completed', now=NOW,
                                        workspace=SCOPE)
            assert finished is not None
            assert finished['status'] == 'completed'
            assert 'gsi1pk' not in finished
            meta = _rows(env)[f"WS#{WS}#AGENT#{agent['agent_id']}", 'META']
            assert ('active_run_id' in meta, meta['month_calls'], meta['last_run_status']) == (False, 2, 'completed')
            assert all(pk.startswith(f'WS#{WS}#') for pk, _sk in _rows(env))

    def test_its_execution_input_names_the_workspace_and_the_deployments_does_not(self):
        sfn = MagicMock()
        sfn.start_execution.return_value = {'executionArn': 'arn:x'}
        with patch.object(store, 'stepfunctions_client', return_value=sfn), \
                patch.object(store, 'state_machine_arn', return_value='arn:aws:states:r:1:stateMachine:m'):
            store.start_execution({'run_id': 'ar_1', 'agent_id': 'ag_1'}, workspace=SCOPE)
            store.start_execution({'run_id': 'ar_2', 'agent_id': 'ag_1'}, workspace=None)
        inputs = [json.loads(c.kwargs['input']) for c in sfn.start_execution.call_args_list]
        assert inputs == [{'run_id': 'ar_1', 'agent_id': 'ag_1', 'workspace_id': WS},
                          {'run_id': 'ar_2', 'agent_id': 'ag_1'}]

    def test_the_run_rows_scope_is_read_back_and_none_names_the_deployment(self):
        assert store.run_workspace({'workspace_id': WS}) == SCOPE
        assert store.run_workspace({}) is None
        with pytest.raises(ValueError, match='workspace'):
            store.run_workspace({'workspace_id': 'not-a-workspace'})


class TestTheDeploymentsRun:
    def test_is_written_and_finished_as_before(self):
        with agents_env() as env:
            agent = _agent(env, None)
            run = _start(env, agent, None)
            rows = _rows(env)
            stored = rows[f"AGENT#{agent['agent_id']}", f"RUN#{run['run_id']}"]
            assert stored['gsi1pk'] == 'RUNS_ACTIVE'
            assert 'workspace_id' not in stored
            assert not any(pk.startswith('WS#') for pk, _sk in rows)
            assert store.finish_run(env.agents, agent['agent_id'], run['run_id'], 'failed', now=NOW,
                                    workspace=None) is not None


class TestTheEndsListingRemoval:
    """The one update sent on the table beside the workspace layer: a run's end removing its own active listing."""

    def test_a_key_outside_the_workspace_is_refused_before_anything_is_sent(self):
        table = MagicMock()
        update = {'Key': {'pk': 'AGENT#ag_1', 'sk': 'RUN#ar_1'}, 'UpdateExpression': 'SET a = :a REMOVE gsi1pk, gsi1sk'}
        with pytest.raises(OutOfScopeError):
            store._run_calls(table, SCOPE, update, True)
        assert table.method_calls == []

    @pytest.mark.parametrize('expression', [
        'SET gsi1pk = :p REMOVE gsi1pk, gsi1sk',
        'SET a = :a REMOVE gsi2pk',
        'REMOVE gsi1pk, gsi1sk',
        'SET a = :a REMOVE b REMOVE gsi1pk, gsi1sk',
        'SET a = :a REMOVE gsi1pk, gsi1sk, gsi2pk',
        'SET pk = :p REMOVE gsi1pk, gsi1sk',
        'SET a = :a REMOVE gsi1pk',
    ])
    def test_any_other_expression_is_refused(self, expression):
        update = {'Key': {'pk': f'WS#{WS}#AGENT#ag_1', 'sk': 'RUN#ar_1'}, 'UpdateExpression': expression}
        with pytest.raises(OutOfScopeError):
            store._run_calls(MagicMock(), SCOPE, update, True)

    @pytest.mark.parametrize('expression', [
        'SET a = :a REMOVE gsi1pk, gsi1sk',
        'SET #status = :status, finished_at = :now REMOVE gsi1pk, gsi1sk, resume, decision',
        'SET finished_at = if_not_exists(finished_at, :now) REMOVE gsi1pk, gsi1sk',
    ])
    def test_a_runs_own_end_is_sent_on_the_table(self, expression):
        table = MagicMock()
        update = {'Key': {'pk': f'WS#{WS}#AGENT#ag_1', 'sk': 'RUN#ar_1'}, 'UpdateExpression': expression,
                  'ExpressionAttributeNames': {'#status': 'status'}}
        assert store.run_end_calls(table, update, workspace=SCOPE) is table


class TestAnIssueRunInAWorkspace:
    """review 8.00.00 agents-04: a workspace's issue-triggered start puts its claim, ``ISSUE_RUN#{ws}`` (the engineering
    scope's own key, outside ``WS#{ws}#``), in the run's transaction; the workspace's view refused it on every tick."""

    @staticmethod
    def _claimed_start(env: Any, agent: dict, run_id: str) -> dict | None:
        claim = store.issue_claim_item('Example-Org/Shop', 7, agent_id=agent['agent_id'], run_id=run_id,
                                       engineering_run_id='01JDA7K3M9Q2R5T8V0W4X6Y1Z3', feedback_id='f', now=NOW)
        return store.start_run(env.agents, agent, store.RunStart(
            trigger='github_issue', requested_by='heartbeat', workflow_revision=1, run_fields={'kind': 'engineering'},
            issue_claim=claim, run_id=run_id, workspace=SCOPE), now=NOW)

    def test_its_run_and_its_claim_are_one_transaction_and_a_second_start_is_refused(self):
        with agents_env() as env, use_scope(WS):
            agent = _agent(env, SCOPE)
            run = self._claimed_start(env, agent, 'ar_0123456789ab0001')
            assert run is not None
            rows = _rows(env)
            assert rows.get((f'ISSUE_RUN#{WS}', 'example-org/shop#7'), {}).get('agent_run_id') == run['run_id']
            assert (f"WS#{WS}#AGENT#{agent['agent_id']}", f"RUN#{run['run_id']}") in rows
            assert (f'WS#{WS}#AGENT_REGISTRY', f"RUN#{run['run_id']}") in rows
            store.release_lock(env.agents, agent['agent_id'], run['run_id'], 'completed', workspace=SCOPE)

            with pytest.raises(store.IssueClaimed):
                self._claimed_start(env, _agent_again(env, agent), 'ar_0123456789ab0002')
            assert len(store.list_runs(env.agents, agent['agent_id'], limit=10, workspace=SCOPE)[0]) == 1

    def test_a_claim_of_another_scope_is_refused_before_anything_is_sent(self):
        with agents_env() as env:
            agent = _agent(env, SCOPE)
            with use_scope('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB'), pytest.raises(OutOfScopeError):
                self._claimed_start(env, agent, 'ar_0123456789ab0003')
            assert store.list_runs(env.agents, agent['agent_id'], limit=10, workspace=SCOPE)[0] == []


def _agent_again(env: Any, agent: dict) -> dict:
    stored = store.get_agent(env.agents, agent['agent_id'], workspace=SCOPE)
    assert stored is not None
    return stored
