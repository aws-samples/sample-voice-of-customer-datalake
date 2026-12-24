"""voc-workspace-export (W6c, 7.617.00, jobs/workspace_export/agents.py): a workspace's agent runs, their journals and
their crew transcripts in its export, written by the run's own writers (shared/agents_store.py's start, execution and
end, the runtime's agents/store.py running updates, events and transcript), each row with only the fields its kind
lists: an allow-list, held here to every field those writers set (``RUN_LEFT_OUT`` the decided rest). Not covered: a
field a writer this walk does not call sets (a new ``update_running`` key of the conductor's, say): a change that adds
one extends ``_a_run`` to send it, and until then the allow-list leaves the field out of the export."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from unittest.mock import patch

import boto3

from agents import store as runtime
from jobs.workspace_export import agents
from jobs.workspace_export.test.conftest import AGENTS_TABLE, OTHER, WS, World, seed
from jobs.workspace_export.test.test_handler import _jsonl, _unzip
from jobs.workspace_export.test.test_memory import _run
from shared import agents_store as store
from shared.model_profile import E2E_PROFILE, model_profile_scope
from shared.ws_repo import WorkspaceScope

NOW = datetime(2026, 12, 19, 17, 0, tzinfo=UTC)


def _a_run(world: World, ws: str, name: str, seen=lambda: None) -> tuple[str, str]:
    """An agent of workspace ``ws`` and one run of it through its writers, ``seen()`` after each write: started,
    its execution attached, running with its state, an event with its technical line, a transcript message, a model
    call, a stop for a person, then the person's decision."""
    scope = WorkspaceScope(ws)
    fields = store.normalize_agent({'name': name, 'enabled': True}, [])
    agent = store.create_agent(world.agents, fields, created_by='sub-owner', now=NOW, workspace=scope)
    agent_id = agent['agent_id']
    with model_profile_scope(E2E_PROFILE):   # (the starter's profile, written on the run)
        run = store.start_run(world.agents, {**agent, 'owner_sub': 'sub-owner'}, store.RunStart(
            trigger='manual', requested_by='sub-owner', workflow_revision=1, workspace=scope), now=NOW)
    assert run is not None
    run_id = run['run_id']
    seen()
    store.attach_execution(world.agents, agent_id, run_id, 'arn:aws:states:us-east-1:1:execution:m:x', workspace=scope)
    seen()
    # The runtime's store (agents/store.py) on the fixture's voc-agents.
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    with patch.dict('os.environ', {'AGENTS_TABLE': AGENTS_TABLE}), \
            patch.object(runtime, 'get_dynamodb_resource', return_value=resource):
        runtime.bind_scope(scope)
        runtime.start_run(agent_id, run_id, 1)
        seen()
        runtime.update_running(agent_id, run_id, {'current_node_id': 'n1', 'poll_attempts': 0, 'steps': 1,
                                                  'loop_rounds': {}, 'pending_nodes': ['n2'], 'done_nodes': ['n0'],
                                                  'context': {'project_id': 'proj_1'}, 'project_id': 'proj_1'})
        seen()
        runtime.append_event(agent_id, run_id, 'node_started', f'{name} step', node_id='n1', role='worker',
                             detail='a technical line')
        runtime.append_mate(agent_id, run_id, 'worker', 'n1', 'to_mate', f'{name} brief')
        runtime.reserve_model_call(runtime.get_agent(agent_id) or {}, run_id, 10)
        seen()
        runtime.finish_run(agent_id, run_id, store.RUN_NEEDS_HUMAN, error='waiting',
                           needs_human={'reason': 'loop_exhausted', 'node_id': 'n1'})
        seen()
        runtime.bind_scope(None)
    world.agents.update_item(Key=store.run_key(agent_id, run_id, workspace=scope),
                             UpdateExpression='SET decision = :d',
                             ExpressionAttributeValues={':d': {'decision': 'stop', 'by_username': 'owner'}})
    seen()
    return agent_id, run_id


def _rows(world: World) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    _run(world)
    files = _unzip(world)
    return _jsonl(files, 'agents_workflows'), json.loads(files['manifest.json'])


def test_the_workspaces_runs_journals_and_transcripts_are_exported_with_their_listed_fields_only(world):
    seed(world)
    agent_id, run_id = _a_run(world, WS, 'Ours')
    _a_run(world, OTHER, 'Theirs')
    rows, manifest = _rows(world)
    runs = [row for row in rows if row['sk'].startswith('RUN#')]
    journal = [row for row in rows if row['pk'] == f'WS#{WS}#RUN#{run_id}']
    [ours] = runs
    assert (ours['run_id'], ours['agent_id'], ours['status'], ours['requested_by']) == (
        run_id, agent_id, store.RUN_NEEDS_HUMAN, 'sub-owner')
    assert (ours['context'], ours['decision']['decision'], ours['workspace_id']) == ({'project_id': 'proj_1'}, 'stop', WS)
    assert set(ours) <= set(agents.RUN_FIELDS)
    assert not set(ours) & agents.RUN_LEFT_OUT
    [event] = [row for row in journal if row['sk'].startswith('EVT#')]
    [mate] = [row for row in journal if row['sk'].startswith('MATE#')]
    assert (event['summary'], event['detail'], mate['text']) == ('Ours step', 'a technical line', 'Ours brief')
    assert set(event) <= set(agents.RUN_EVENT_FIELDS)
    assert set(mate) <= set(agents.MATE_FIELDS)
    assert 'Theirs' not in json.dumps(rows)
    assert manifest['agents']['runs_not_exported'] == 0
    assert 'agent_runs' in manifest['excluded']
    assert 'agent_runs' not in manifest['not_exported']


def test_every_field_the_runs_writers_set_is_exported_or_left_out_by_a_decision(world):
    """An allow-list: a field these writers add to a run row fails here until agents.py lists it, exported or
    ``RUN_LEFT_OUT``; and every field left out is one a writer sets."""
    written: set[str] = set()
    journal: dict[str, set[str]] = {'EVT': set(), 'MATE': set()}

    def seen() -> None:
        for row in world.agents.scan()['Items']:
            if str(row['sk']).startswith('RUN#') and str(row['pk']).startswith(f'WS#{WS}#AGENT#'):
                written.update(row)
            elif str(row['pk']).startswith(f'WS#{WS}#RUN#'):
                journal[str(row['sk']).split('#')[0]].update(row)

    _a_run(world, WS, 'Ours', seen)
    assert written - set(agents.RUN_FIELDS) <= agents.RUN_LEFT_OUT, written - set(agents.RUN_FIELDS)
    assert agents.RUN_LEFT_OUT - {'resume', 'resume_count', 'web_queries'} <= written
    assert journal['EVT'] <= set(agents.RUN_EVENT_FIELDS)
    assert journal['MATE'] <= set(agents.MATE_FIELDS)
