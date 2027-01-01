"""The deployment's agents' pause and resume history since 8.00.00 in the migration into default (stream A4).

A pause's history row is written in the agent's own audit partition (``AUDIT#agent#<id>``, shared/agents_store.py
``agent_history_partition``), the person by their sub alone. The agent moves into default (``agents``, with its
history written before, ``AGENT#<id>`` / ``LOG#…``), so M1 places these rows as moving (family ``agent_audit``) and
M2's ``engineering-audit`` step copies each, put only if new, under default's prefix as it is
(``WS#{d}#AUDIT#agent#<id>``: shared/ws_repo.py ``agent_history_pk``, where default's export reads it). The originals
stay for good. Against moto; the script is loaded by path."""
from __future__ import annotations

import pytest

from shared.agents_store import agent_history_partition
from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import copies_of, counted_then_redone, rows_by_key, step_runner, table_deployment
from shared.ws_repo import WorkspaceScope, agent_history_pk

AGENTS = 'voc-agents'
FAMILY = 'agent_audit'
AGENT = 'ag_0123456789ab'
AT = '2026-12-01T09:00:00.000000+00:00'
#: Two history rows of one agent, as ``set_paused`` puts them since 8.00.00.
HISTORY = [{'pk': agent_history_partition(AGENT, workspace=None), 'sk': f'LOG#{AT}#a1b2c3d4', 'event': 'paused',
            'by': 'sub-admin', 'at': AT, 'via': 'route'},
           {'pk': agent_history_partition(AGENT, workspace=None), 'sk': f'LOG#{AT}#e5f6a7b8', 'event': 'resumed',
            'by': 'sub-admin', 'at': AT, 'via': 'disabled'}]
#: Another audit row of voc-agents: kept where it is, never this family's.
LEFT = [{'pk': 'AUDIT#delete', 'sk': f'{AT}#x', 'what': 'agent'}]

HOLDER = 'migration-m2-ah1234'

_run = step_runner('engineering-audit', HOLDER)


@pytest.fixture(scope='module')
def script():
    from shared.test.migrate_scripts import migrate_copy_script

    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    yield from table_deployment(script, AGENTS, [*HISTORY, *LEFT])


def test_m1_places_an_agents_history_as_moving_by_the_engineering_audit_step(script):
    families = script.m1.families
    for row in HISTORY:
        form = families.classify(AGENTS, row['pk'], row['sk'])
        assert (form.family, form.kind, form.personal) == (FAMILY, families.MOVES, True)
    assert families.classify(AGENTS, LEFT[0]['pk'], LEFT[0]['sk']).family == 'audit'
    assert FAMILY in script.COPY_STEPS['engineering-audit'][1]
    assert (AGENTS, FAMILY) in families.STEPPED
    assert script.GONE_POLICY[FAMILY] == script.GONE_STOP


def test_the_rows_land_in_defaults_history_partition_and_the_deployments_stay(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome'], report['families'][FAMILY]['copied']) == ('ready', 'copied', 2)
    copies = copies_of(deployment, deployment.tables[AGENTS])
    where = agent_history_pk(WorkspaceScope(deployment.ws), AGENT)
    assert set(copies) == {(where, row['sk']) for row in HISTORY}
    for row in HISTORY:
        copied = copies[(where, row['sk'])]
        assert {name: value for name, value in copied.items() if name in row and name != 'pk'} == {
            name: value for name, value in row.items() if name != 'pk'}
        assert MIGRATED_AT in copied
    rows = rows_by_key(deployment.tables[AGENTS])
    for row in (*HISTORY, *LEFT):   # (the deployment's rows, every one, unchanged)
        assert rows[(row['pk'], row['sk'])] == row


def test_a_dry_run_counts_the_rows_and_a_rerun_writes_nothing_twice(script, deployment):
    assert counted_then_redone(script, deployment, AGENTS, 'engineering-audit', HOLDER, FAMILY, 2)[FAMILY]['copied'] == 0
