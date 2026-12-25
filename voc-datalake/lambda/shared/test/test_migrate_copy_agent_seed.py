"""(8.00.00) ``scripts/workspaces/migrate_copy.py agents``: the default agent's seed marker moves with the agents. A
workspace seeds its own "Autonomous Product" once, marked by its agents registry's ``SEED#autonomous-product`` row
(shared/agent_seed.py ``marker_key``), so the move copies the deployment's ``AGENTSEED`` / ``META`` there: default,
which holds the copied agent, never seeds a second one. The engineering seeds' markers stay the deployment's. Against
moto (DynamoDB and KMS); the script is loaded by path."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from shared.test.migrate_scripts import copies_of, migrate_copy_script, rows_by_key, run_copy_step, table_deployment
from shared.ws_repo import WorkspaceScope, agent_registry_pk

HOLDER = 'migration-m2-seed01'
TABLE = 'voc-agents'
AGENT = 'ag_0123456789ab'
OWNER = 'sub-ada'
AGENT_META = {'pk': f'AGENT#{AGENT}', 'sk': 'META', 'agent_id': AGENT, 'name': 'Autonomous Product',
              'gsi1pk': 'AGENTS', 'gsi1sk': 'Autonomous Product', 'owner_sub': OWNER, 'enabled': False}
MARKER = {'pk': 'AGENTSEED', 'sk': 'META', 'state': 'done', 'agent_id': AGENT, 'settled_at': '2026-11-01T08:00:00Z'}
ENGINEERING_MARKER = {'pk': 'AGENTSEED#bug-fixer', 'sk': 'META', 'state': 'done'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _deployment(script, rows):
    for dep in table_deployment(script, TABLE, rows):
        dep.store = replace(dep.store, is_member=lambda _ws, sub: sub == OWNER)
        yield dep


@pytest.fixture
def deployment(script):
    yield from _deployment(script, [AGENT_META, MARKER, ENGINEERING_MARKER])


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'agents', store, HOLDER, apply=apply)


def test_the_default_agents_marker_moves_and_the_engineering_markers_stay(script):
    families = script.m1.families
    moving, kept = (families.classify(TABLE, pk, 'META') for pk in ('AGENTSEED', 'AGENTSEED#bug-fixer'))
    assert moving is not None
    assert kept is not None
    assert ((moving.family, moving.kind), (kept.family, kept.kind)) == (
        ('agent_seed', families.MOVES), ('agent_seeds', families.KEPT))
    assert script.COPY_STEPS['agents'] == (TABLE, ('agents', 'agent_seed'))
    assert (TABLE, 'agent_seed') in families.STEPPED


def test_default_holds_the_marker_as_its_registry_seed_row_naming_the_copied_agent(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome'], report['families']['agent_seed']['copied']) == ('ready', 'copied', 1)
    copies = copies_of(deployment, deployment.tables[TABLE])
    seed_key = (agent_registry_pk(WorkspaceScope(deployment.ws)), 'SEED#autonomous-product')
    seed = copies[seed_key]
    assert {name: seed[name] for name in ('state', 'agent_id', 'settled_at')} == {
        'state': 'done', 'agent_id': AGENT, 'settled_at': '2026-11-01T08:00:00Z'}
    assert seed['migrated_from'] == {'pk': 'AGENTSEED', 'sk': 'META'}
    assert (f'WS#{deployment.ws}#AGENT#{AGENT}', 'META') in copies  # the agent it names is default's too
    assert not [key for key in copies if 'AGENTSEED' in key[0]]  # the engineering marker is not copied
    sources = rows_by_key(deployment.tables[TABLE])
    assert all((row['pk'], row['sk']) in sources for row in (AGENT_META, MARKER, ENGINEERING_MARKER))


def test_a_rerun_writes_no_second_marker(script, deployment):
    _run(script, deployment.store)
    after = rows_by_key(deployment.tables[TABLE])
    _run(script, deployment.store)
    assert rows_by_key(deployment.tables[TABLE]) == after


def test_a_marker_row_of_another_shape_refuses_before_any_write(script):
    for dep in _deployment(script, [{'pk': 'AGENTSEED', 'sk': 'v1'}]):
        before = rows_by_key(dep.tables[TABLE])
        report = _run(script, dep.store, apply=False)
        assert (report['status'], 'unknown_seed_row' in str(report)) == ('refused', True)
        assert rows_by_key(dep.tables[TABLE]) == before
