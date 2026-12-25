"""agents/store.py, the runtime's view of voc-agents, for a run in a workspace (3g3-r2a, voc-lead's MUST-FIX): with the
run's scope bound (``bind_scope``), its end removes its active listing through the checked end
(shared/agents_store.py ``run_end_calls``, beside the workspace layer, which refuses any index removal), releases the
agent's lock and records the agent's last status, all in the workspace's keys; a cancelled run's end leaves the
listing too. Against moto."""
from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from moto import mock_aws

from agents import store
from agents.test.conftest import _create_table
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
#: Shaped as the workspace's key builders require (shared/agent_ids.py).
AGENT_ID, RUN_ID = 'ag_0123456789ab', 'ar_0123456789abcd'
SCOPE = WorkspaceScope(WS)
AGENT_KEY = {'pk': f'WS#{WS}#AGENT#{AGENT_ID}', 'sk': 'META'}
RUN_KEY = {'pk': f'WS#{WS}#AGENT#{AGENT_ID}', 'sk': f'RUN#{RUN_ID}'}


@pytest.fixture
def agents() -> Iterator[object]:
    """voc-agents (moto), the agent and its run in WS's keys, the run running and listed; the scope bound to WS."""
    import shared.aws
    with mock_aws():
        shared.aws._dynamodb_resource = None
        table = _create_table(os.environ['AGENTS_TABLE'])
        table.put_item(Item={**AGENT_KEY, 'agent_id': AGENT_ID, 'active_run_id': RUN_ID, 'last_run_id': RUN_ID,
                             'last_run_status': 'running'})
        table.put_item(Item={**RUN_KEY, 'run_id': RUN_ID, 'agent_id': AGENT_ID, 'status': 'running',
                             'workspace_id': WS, 'gsi1pk': f'WS#{WS}#RUNS_ACTIVE', 'gsi1sk': f'x#{RUN_ID}',
                             'resume': {'decision': 'accept'}})
        store.bind_scope(SCOPE)
        try:
            yield table
        finally:
            store.bind_scope(None)
            shared.aws._dynamodb_resource = None


def test_a_workspace_runs_end_leaves_its_listing_and_frees_its_agent(agents):
    assert store.finish_run(AGENT_ID, RUN_ID, store.RUN_COMPLETED) is True
    run = agents.get_item(Key=RUN_KEY)['Item']
    assert (run['status'], 'gsi1pk' in run, 'gsi1sk' in run, 'resume' in run) == ('completed', False, False, False)
    agent = agents.get_item(Key=AGENT_KEY)['Item']
    assert ('active_run_id' in agent, agent['last_run_status']) == (False, 'completed')


def test_a_workspace_runs_needs_human_end_writes_its_payload_and_drops_the_decision(agents):
    assert store.finish_run(AGENT_ID, RUN_ID, store.RUN_NEEDS_HUMAN, error='a person decides',
                            needs_human={'reason': 'verification'}) is True
    run = agents.get_item(Key=RUN_KEY)['Item']
    assert (run['status'], run['needs_human'], 'gsi1pk' in run) == ('needs_human', {'reason': 'verification'}, False)


def test_a_cancelled_workspace_runs_end_leaves_its_listing(agents):
    agents.update_item(Key=RUN_KEY, UpdateExpression='SET #s = :c', ExpressionAttributeNames={'#s': 'status'},
                       ExpressionAttributeValues={':c': store.RUN_CANCELLED})
    store.mark_cancelled_finished(AGENT_ID, RUN_ID)
    run = agents.get_item(Key=RUN_KEY)['Item']
    assert ('finished_at' in run, 'gsi1pk' in run) == (True, False)


@pytest.mark.usefixtures('agents')
def test_a_second_end_of_the_same_run_is_refused_by_its_condition():
    assert store.finish_run(AGENT_ID, RUN_ID, store.RUN_FAILED) is True
    assert store.finish_run(AGENT_ID, RUN_ID, store.RUN_FAILED) is False
