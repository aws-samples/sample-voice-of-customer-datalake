"""``scripts/workspaces/migrate_copy.py agent-runs``: M2's copy of the deployment's agents' runs into default (3g3-r1,
docs/multi-workspace.md, the row families' "Agents and workflows"), against moto (DynamoDB and KMS).

The family ``agent_runs`` in voc-agents: a run's own row in its agent's partition (``AGENT#{agent}`` / ``RUN#{run}``)
and its journal (``RUN#{run}`` / ``EVT#…``). Each moves under default's prefix as it is; each journal is registered in
default's ``WS#{d}#AGENT_REGISTRY`` / ``RUN#{run}`` before its rows, the row default's hard delete builds the journal's
partition from, and a run's own row's partition as its agent's. A run still under way, an id not shaped like one, a
row form the family does not have, a journal row with a listing index, or a status the store never writes refuses
the step before anything is written. The script is loaded by path."""
from __future__ import annotations

from typing import Any

import pytest
from boto3.dynamodb.conditions import Key

from jobs.workspace_delete import sweeps
from shared.test.migrate_scripts import VOC_AGENTS_KEPT_ROWS, CopyStep, migrate_copy_script, table_deployment
from shared.ws_repo import WorkspaceScope, agent_registry_pk

HOLDER = 'migration-m2-runs1'
TABLE = 'voc-agents'
STEP = 'agent-runs'
AGENT, RUN, FAILED_RUN = 'ag_0123456789ab', 'ar_0123456789abcd', 'ar_0123456789abce'
ROWS = [
    {'pk': f'AGENT#{AGENT}', 'sk': f'RUN#{RUN}', 'run_id': RUN, 'agent_id': AGENT, 'status': 'completed',
     'started_at': '2026-12-01T09:00:00+00:00', 'finished_at': '2026-12-01T09:02:00+00:00', 'started_by': 'sub-ada'},
    {'pk': f'AGENT#{AGENT}', 'sk': f'RUN#{FAILED_RUN}', 'run_id': FAILED_RUN, 'agent_id': AGENT, 'status': 'failed',
     'started_at': '2026-12-02T09:00:00+00:00', 'error': 'the source answered 503'},
    {'pk': f'RUN#{RUN}', 'sk': 'EVT#00000001', 'kind': 'started', 'at': '2026-12-01T09:00:00+00:00'},
    {'pk': f'RUN#{RUN}', 'sk': 'EVT#00000002', 'kind': 'finished', 'at': '2026-12-01T09:02:00+00:00'},
]
#: Not this step's: the agent's own row (agents), a seed marker (kept), a plan (kept).
LEFT = [
    {'pk': f'AGENT#{AGENT}', 'sk': 'META', 'agent_id': AGENT, 'name': 'Weekly digest', 'gsi1pk': 'AGENTS',
     'gsi1sk': 'Weekly digest', 'owner_sub': 'sub-ada', 'enabled': False},
    *VOC_AGENTS_KEPT_ROWS,
]


@pytest.fixture(scope='module')
def step():
    for script in migrate_copy_script():
        yield CopyStep(script, TABLE, STEP, HOLDER)


@pytest.fixture
def deployment(step):
    yield from table_deployment(step.script, TABLE, [*ROWS, *LEFT])


def _registry(dep) -> dict[str, dict[str, Any]]:
    """Default's agents registry, by ``sk``."""
    page = dep.tables[TABLE].query(KeyConditionExpression=Key('pk').eq(agent_registry_pk(WorkspaceScope(dep.ws))))
    return {str(row['sk']): row for row in page['Items']}


def test_a_dry_run_writes_nothing_and_a_second_run_copies_nothing_again(step, deployment):
    dry, unchanged = step.dry_run(deployment)
    assert (unchanged, dry.get('families')) == (True, {'agent_runs': len(ROWS)})
    again = step.redone(deployment)['agent_runs']
    assert (again['copied'], again['already']) == (0, len(ROWS))


def test_every_finished_run_and_its_journal_move_under_defaults_prefix_as_they_are(step, deployment):
    outcome = step.run(deployment)
    assert (outcome['status'], outcome.get('outcome')) == ('ready', 'copied'), outcome
    ws = deployment.ws
    copies = step.copies(deployment)
    assert {(f'WS#{ws}#{row["pk"]}', row['sk']) for row in ROWS} <= set(copies)
    run = copies[f'WS#{ws}#AGENT#{AGENT}', f'RUN#{RUN}']
    assert {name: run[name] for name in ROWS[0] if name not in ('pk', 'sk')} == {
        name: value for name, value in ROWS[0].items() if name not in ('pk', 'sk')}
    assert not step.copied_from(deployment) & {(row['pk'], row['sk']) for row in LEFT}


def test_each_journal_is_registered_where_defaults_delete_finds_it(step, deployment):
    """Default's hard delete reaches a run's journal only through its ``RUN#{run}`` registry row (sweeps.py
    ``_AGENT_REGISTRY_KINDS``): the copy puts it, and the delete's own builder makes the copied journal's partition
    from it; the run's own row is reached through its agent's registry row."""
    step.run(deployment)
    ws = deployment.ws
    registry = _registry(deployment)
    assert registry[f'RUN#{RUN}']['run_id'] == RUN
    assert f'AGENT#{AGENT}' in registry
    built = sweeps._agent_partitions(WorkspaceScope(ws), registry[f'RUN#{RUN}'])
    assert built == [f'WS#{ws}#RUN#{RUN}']
    assert {key for key in step.copies(deployment) if key[0] == built[0]} == {
        (f'WS#{ws}#RUN#{RUN}', 'EVT#00000001'), (f'WS#{ws}#RUN#{RUN}', 'EVT#00000002')}


#: The active listing a run under way carries (shared/agents_store.py ``start_run``), until its end removes it.
LISTED = {'gsi1pk': 'RUNS_ACTIVE', 'gsi1sk': f'2026-12-01T09:00:00+00:00#{RUN}'}


@pytest.mark.parametrize('fields', [
    pytest.param({'status': 'queued', **LISTED}, id='queued'),
    pytest.param({'status': 'running', **LISTED}, id='running'),
    pytest.param(LISTED, id='listed-whatever-its-status'),
    # voc-eval3's ask: a run whose listing was lost, or not yet written, is still under way by its status
    pytest.param({'status': 'running'}, id='running-with-no-listing'),
])
def test_a_run_under_way_refuses_the_step_before_any_write(step, deployment, fields):
    deployment.tables[TABLE].put_item(Item={**ROWS[0], **fields})
    report = step.run(deployment)
    assert (report['status'], report.get('reason')) == ('refused', 'active_run'), report
    assert step.copies(deployment) == {}


@pytest.mark.parametrize(('row', 'reason'), [
    ({'pk': 'RUN#not-a-run', 'sk': 'EVT#00000001'}, 'malformed_id'),
    ({'pk': 'AGENT#not-an-agent', 'sk': f'RUN#{RUN}', 'status': 'completed'}, 'malformed_id'),
    ({'pk': f'AGENT#{AGENT}', 'sk': 'RUN#not-a-run', 'status': 'completed'}, 'malformed_id'),
    ({'pk': f'RUN#{RUN}', 'sk': 'NOTE#1'}, 'unknown_run_row'),
    ({'pk': f'RUN#{RUN}', 'sk': 'EVT#00000003', 'gsi1pk': 'RUNS_ACTIVE'}, 'unknown_listing_index'),
    ({'pk': f'AGENT#{AGENT}', 'sk': f'RUN#{FAILED_RUN}', 'status': 'paused'}, 'unknown_run_status'),
])
def test_a_row_the_family_cannot_take_refuses_the_step_before_any_write(step, deployment, row, reason):
    deployment.tables[TABLE].put_item(Item=row)
    report = step.run(deployment)
    assert (report['status'], report.get('reason')) == ('refused', reason), report
    assert step.copies(deployment) == {}


def test_a_row_of_neither_form_is_refused_by_the_rule_itself(step):
    """M1's classify routes only a journal and a run's row to the family; the rule refuses anything else on its own,
    so it never relies on that routing (``unknown_run_row``)."""
    item = {'pk': 'WS#ws_x#AGENT#ag_0123456789ab', 'sk': 'META',
            'migrated_from': {'pk': f'AGENT#{AGENT}', 'sk': 'META'}}
    with pytest.raises(step.script.copier.ItemRefused) as refused:
        step.script.run_rules.runs_item(item)
    assert (refused.value.family, refused.value.reason) == ('agent_runs', 'unknown_run_row')
