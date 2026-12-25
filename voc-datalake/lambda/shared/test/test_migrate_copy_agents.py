"""``scripts/workspaces/migrate_copy.py agents``: M2's copy of the deployment's agents and workflows into default
(docs/multi-workspace.md, the row families' "Agents and workflows"), against moto (DynamoDB and KMS).

The family ``agents`` in voc-agents: an agent's ``AGENT#{id}`` / ``META`` (its ``gsi1pk`` ``AGENTS``) and its pause and
resume history ``LOG#…``, a workflow's ``WORKFLOW#{id}`` / ``CURRENT`` (``gsi1pk`` ``WORKFLOWS``) and its ``REV#…``
revisions. Each moves under default's prefix (its listing index's partition too); each partition is registered in
default's ``WS#{d}#AGENT_REGISTRY`` before its rows, the registry default's hard delete and export read. An agent's
runs are another family (``agent_runs``, a blocker until 3g3-r). No run starts in a workspace yet, so an agent turned
on is copied off, its being on kept for 3g3-r (``migration_enabled``). The engineering agents and flows move with
the others (3g3-c slice 3a). An id not shaped like one, a row form the family does not have, a live run, or an owner
who will not be default's member refuses the step. The script is loaded by path."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
from boto3.dynamodb.conditions import Key

from shared.test.migrate_scripts import (
    copied,
    copies_of,
    counted_then_redone,
    defaults_rows_to_m1,
    migrate_copy_script,
    recording_puts,
    rows_by_key,
    run_copy_step,
    table_deployment,
)
from shared.ws_repo import WorkspaceScope, agent_registry_pk

HOLDER = 'migration-m2-agents1'
TABLE = 'voc-agents'
STEP = 'agents'
AGENT, OFF_AGENT, WORKFLOW = 'ag_0123456789ab', 'ag_0123456789ac', 'wf_0123456789ab'
OWNER = 'sub-ada'
ROWS = [
    {'pk': f'AGENT#{AGENT}', 'sk': 'META', 'agent_id': AGENT, 'name': 'Weekly digest', 'gsi1pk': 'AGENTS',
     'gsi1sk': 'Weekly digest', 'owner_sub': OWNER, 'workflow_id': WORKFLOW, 'enabled': True},
    {'pk': f'AGENT#{AGENT}', 'sk': 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d', 'event': 'paused', 'by': OWNER,
     'username': 'ada', 'at': '2026-12-01T09:00:00+00:00', 'via': 'route'},
    {'pk': f'AGENT#{OFF_AGENT}', 'sk': 'META', 'agent_id': OFF_AGENT, 'name': 'Triage', 'gsi1pk': 'AGENTS',
     'gsi1sk': 'Triage', 'owner_sub': OWNER, 'workflow_id': 'wf_default', 'enabled': False},
    {'pk': f'WORKFLOW#{WORKFLOW}', 'sk': 'CURRENT', 'workflow_id': WORKFLOW, 'name': 'Digest', 'gsi1pk': 'WORKFLOWS',
     'gsi1sk': f'digest#{WORKFLOW}', 'definition': '{"schema": "voc-workflow/1", "steps": []}'},
    {'pk': f'WORKFLOW#{WORKFLOW}', 'sk': 'REV#000001', 'workflow_id': WORKFLOW,
     'definition': '{"schema": "voc-workflow/1", "steps": []}'},
]
#: Not this step's: an agent's run (agent_runs, a blocker), a seed marker (kept), a plan (kept).
LEFT = [
    {'pk': f'AGENT#{AGENT}', 'sk': 'RUN#ar_0123456789abcd', 'status': 'done'},
    {'pk': 'AGENTSEED#bug-fixer', 'sk': 'META', 'state': 'done', 'seeded_at': '2026-01-01T00:00:00+00:00'},
    {'pk': 'PLAN#p1', 'sk': 'META', 'title': 'a plan'},
]


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    for dep in table_deployment(script, TABLE, [*ROWS, *LEFT]):
        dep.store = replace(dep.store, is_member=lambda _ws, sub: sub == OWNER)
        yield dep


def _copies(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return copies_of(dep, dep.tables[TABLE])


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    """The agents step on ``store``, after a ready dry run (``apply`` False: a dry run of its own)."""
    return run_copy_step(script, STEP, store, HOLDER, apply=apply)


def test_a_dry_run_counts_the_family_and_writes_nothing_and_a_rerun_writes_nothing_twice(script, deployment):
    families = counted_then_redone(script, deployment, TABLE, STEP, HOLDER, 'agents', len(ROWS))
    assert families['agents']['agents_disabled'] == 1  # the rerun counts the one turned off again, as already there


def test_every_row_moves_under_defaults_prefix_with_its_listing_index(script, deployment):
    copied(_run(script, deployment.store))
    ws, copies = deployment.ws, _copies(deployment)
    assert {(f'WS#{ws}#{row["pk"]}', row['sk']) for row in ROWS} <= set(copies)
    meta = copies[f'WS#{ws}#AGENT#{OFF_AGENT}', 'META']
    assert (meta['gsi1pk'], meta['gsi1sk'], meta['owner_sub']) == (f'WS#{ws}#AGENTS', 'Triage', OWNER)
    current = copies[f'WS#{ws}#WORKFLOW#{WORKFLOW}', 'CURRENT']
    assert current['gsi1pk'] == f'WS#{ws}#WORKFLOWS'
    sources = {(row['migrated_from']['pk'], row['migrated_from']['sk']) for row in copies.values()
               if 'sk' in row.get('migrated_from', {})}
    assert not sources & {(row['pk'], row['sk']) for row in LEFT}


def test_an_agent_turned_on_is_copied_off_its_being_on_kept_for_the_runs_slice(script, deployment):
    """No run starts in a workspace yet (agents_handler.py ``_workspace_agent_fields``: a workspace's agent turned on
    is a 409), so a copy left on would make every edit of it in default a 409: it is copied off, and
    ``migration_enabled`` keeps that it was on, for 3g3-r to turn it back on."""
    report = _run(script, deployment.store)
    assert report['families']['agents']['agents_disabled'] == 1  # the runbook's count of those 3g3-r turns back on
    ws = deployment.ws
    meta = _copies(deployment)[f'WS#{ws}#AGENT#{AGENT}', 'META']
    assert (meta['enabled'], meta['migration_enabled']) == (False, True)
    off = _copies(deployment)[f'WS#{ws}#AGENT#{OFF_AGENT}', 'META']
    assert (off['enabled'], 'migration_enabled' in off) == (False, False)
    assert rows_by_key(deployment.tables[TABLE])[f'AGENT#{AGENT}', 'META']['enabled'] is True  # the deployment's as is


def test_a_paused_agent_copied_off_ends_its_pause_kept_for_the_runs_slice(script, deployment):
    """A paused agent is always an enabled one (shared/agents_store.py): copied off, its pause ends too, kept in
    ``migration_paused``; the copy writes no history row for it."""
    deployment.tables[TABLE].put_item(Item={**ROWS[0], 'paused': True, 'paused_at': '2026-12-02T09:00:00+00:00',
                                            'paused_by': 'ada'})
    _run(script, deployment.store)
    ws = deployment.ws
    meta = _copies(deployment)[f'WS#{ws}#AGENT#{AGENT}', 'META']
    assert (meta['enabled'], meta['paused'], 'paused_at' in meta, 'paused_by' in meta) == (False, False, False, False)
    assert meta['migration_paused'] == {'at': '2026-12-02T09:00:00+00:00', 'by': 'ada'}
    logs = [sk for (pk, sk) in _copies(deployment) if pk == f'WS#{ws}#AGENT#{AGENT}' and sk.startswith('LOG#')]
    assert len(logs) == 1  # the deployment's own history row, copied; none made


def test_an_agents_run_is_left_where_it_is(script, deployment):
    """An agent's runs are another family (agent_runs, a blocker until 3g3-r): its partition's ``RUN#`` row is never
    copied, though the agent's ``META`` and history are."""
    _run(script, deployment.store)
    ws = deployment.ws
    assert (f'WS#{ws}#AGENT#{AGENT}', 'RUN#ar_0123456789abcd') not in _copies(deployment)
    assert (f'AGENT#{AGENT}', 'RUN#ar_0123456789abcd') in rows_by_key(deployment.tables[TABLE])


def test_each_partition_is_registered_in_default_before_its_rows(script, deployment):
    store, written = recording_puts(deployment.store)
    _run(script, store)
    ws = deployment.ws
    registry = agent_registry_pk(WorkspaceScope(ws))
    entries = {sk: row for (pk, sk), row in _copies(deployment).items() if pk == registry}
    assert set(entries) == {f'AGENT#{AGENT}', f'AGENT#{OFF_AGENT}', f'WORKFLOW#{WORKFLOW}'}
    assert (entries[f'AGENT#{AGENT}']['agent_id'], entries[f'WORKFLOW#{WORKFLOW}']['workflow_id']) == (AGENT, WORKFLOW)
    for sort_key, partition in ((f'AGENT#{AGENT}', f'WS#{ws}#AGENT#{AGENT}'),
                                (f'WORKFLOW#{WORKFLOW}', f'WS#{ws}#WORKFLOW#{WORKFLOW}')):
        first_row = min(index for index, (pk, _sk) in enumerate(written) if pk == partition)
        assert written.index((registry, sort_key)) < first_row


def test_default_s_hard_delete_reaches_every_copied_row(script, deployment):
    """jobs/workspace_delete/sweeps.py: the agents' owner list reads ``WS#{d}#AGENT_REGISTRY`` and deletes each
    partition it names whole, then the registry: every copy is in one of them."""
    from jobs.workspace_delete import sweeps

    _run(script, deployment.store)
    scope = WorkspaceScope(deployment.ws)
    registry = agent_registry_pk(scope)
    named = deployment.tables[TABLE].query(KeyConditionExpression=Key('pk').eq(registry))['Items']
    reached = {registry} | {part for row in named for part in sweeps._agent_partitions(scope, row)}
    assert {pk for pk, _sk in _copies(deployment)} <= reached


@pytest.mark.parametrize(('row', 'reason'), [
    ({'pk': 'AGENT#not_an_id', 'sk': 'META', 'gsi1pk': 'AGENTS'}, 'malformed_id'),
    ({'pk': 'WORKFLOW#wf_short', 'sk': 'CURRENT', 'gsi1pk': 'WORKFLOWS'}, 'malformed_id'),
    ({'pk': f'AGENT#{AGENT}', 'sk': 'OTHER'}, 'unknown_agent_row'),
    ({'pk': f'WORKFLOW#{WORKFLOW}', 'sk': 'OTHER'}, 'unknown_agent_row'),
    ({'pk': f'AGENT#{AGENT}', 'sk': 'LOG#2026-12-02#1', 'gsi1pk': 'AGENTS'}, 'unknown_listing_index'),
    ({'pk': 'AGENT#ag_0123456789ad', 'sk': 'META', 'gsi1pk': 'WORKFLOWS'}, 'unknown_listing_index'),
    ({'pk': 'AGENT#ag_0123456789ad', 'sk': 'META', 'gsi1pk': 'AGENTS', 'active_run_id': 'ar_0123456789abcd'},
     'active_run'),
    ({'pk': 'AGENT#ag_0123456789ad', 'sk': 'META', 'gsi1pk': 'AGENTS', 'owner_sub': 'sub-gone'}, 'owner_not_member'),
])
@pytest.mark.parametrize('apply', [True, False])
def test_a_row_the_copy_cannot_take_refuses_the_step_before_any_write(script, deployment, row, reason, apply):
    deployment.tables[TABLE].put_item(Item=row)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'agents'), report
    assert _copies(deployment) == {}


def test_an_engineering_agent_and_its_flow_move_like_any_other(script, deployment):
    """3g3-c Option A makes them default's (slice 3a): the agent copied with its engineering settings as they are (its
    connection an id the engineering scope resolves), turned off as any enabled agent; the flow as any workflow."""
    engineering = {'connection': 'conn_0123456789ab', 'language': 'python', 'feedback_type': 'bug'}
    deployment.tables[TABLE].put_item(Item={
        'pk': 'AGENT#ag_0123456789ad', 'sk': 'META', 'agent_id': 'ag_0123456789ad', 'name': 'Bug fixer',
        'gsi1pk': 'AGENTS', 'gsi1sk': 'Bug fixer', 'owner_sub': OWNER, 'engineering': engineering, 'enabled': True})
    deployment.tables[TABLE].put_item(Item={
        'pk': 'WORKFLOW#wf_0123456789ac', 'sk': 'CURRENT', 'workflow_id': 'wf_0123456789ac', 'gsi1pk': 'WORKFLOWS',
        'definition': '{"schema": "voc-workflow/2", "steps": []}'})

    copied(_run(script, deployment.store))

    ws, copies = deployment.ws, _copies(deployment)
    agent = copies[f'WS#{ws}#AGENT#ag_0123456789ad', 'META']
    flow = copies[f'WS#{ws}#WORKFLOW#wf_0123456789ac', 'CURRENT']
    assert (agent['engineering'], agent['enabled'], agent['migration_enabled']) == (engineering, False, True)
    assert flow['definition'] == '{"schema": "voc-workflow/2", "steps": []}'


def test_the_copies_are_defaults_rows_to_m1(script, deployment):
    _run(script, deployment.store)
    assert defaults_rows_to_m1(script, TABLE, _copies(deployment))
