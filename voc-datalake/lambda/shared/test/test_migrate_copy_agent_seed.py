"""(8.00.00) ``scripts/workspaces/migrate_copy.py agents``: the seed markers move with the agents. A workspace seeds
its own agents once each, marked by its agents registry's ``SEED#<automation>`` rows (shared/agent_seed.py
``marker_key``), so the move copies the deployment's ``AGENTSEED`` / ``META`` ("Autonomous Product") to
``SEED#autonomous-product`` and each engineering agent's ``AGENTSEED#<slug>`` / ``META`` to ``SEED#<slug>``: default,
which holds the copied agents, an archived one included, seeds none of them again. Against moto (DynamoDB and KMS);
the script is loaded by path."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from shared import agent_seed
from shared.project_access import Caller
from shared.test.migrate_scripts import (
    copies_of,
    migrate_copy_script,
    redone_families,
    rows_by_key,
    run_copy_step,
    table_deployment,
)
from shared.ws_repo import WorkspaceScope, agent_registry_pk

HOLDER = 'migration-m2-seed01'
TABLE = 'voc-agents'
AGENT, BUG_FIXER = 'ag_0123456789ab', 'ag_0123456789ac'
OWNER = 'sub-ada'
AGENT_META = {'pk': f'AGENT#{AGENT}', 'sk': 'META', 'agent_id': AGENT, 'name': 'Autonomous Product',
              'gsi1pk': 'AGENTS', 'gsi1sk': 'Autonomous Product', 'owner_sub': OWNER, 'enabled': False}
#: The seeded Bug fixer, archived by an administrator before the move: only its marker keeps it from a reseed (an
#: archived agent is not "an active agent of its name", shared/agent_seed.py ``_already_has``).
ARCHIVED_BUG_FIXER = {'pk': f'AGENT#{BUG_FIXER}', 'sk': 'META', 'agent_id': BUG_FIXER, 'name': 'Bug fixer',
                      'gsi1pk': 'AGENTS', 'gsi1sk': 'Bug fixer', 'owner_sub': OWNER, 'enabled': False,
                      'status': 'archived', 'engineering': {'connection_id': 'conn_1', 'language': 'python'}}
MARKER = {'pk': 'AGENTSEED', 'sk': 'META', 'state': 'done', 'agent_id': AGENT, 'settled_at': '2026-11-01T08:00:00Z'}
ENGINEERING_MARKERS = [
    {'pk': 'AGENTSEED#issue-triage', 'sk': 'META', 'state': 'skipped', 'settled_at': '2026-11-01T08:00:01Z'},
    {'pk': 'AGENTSEED#bug-fixer', 'sk': 'META', 'state': 'done', 'agent_id': BUG_FIXER,
     'settled_at': '2026-11-01T08:00:02Z'},
    {'pk': 'AGENTSEED#feature-builder', 'sk': 'META', 'state': 'done', 'settled_at': '2026-11-01T08:00:03Z'},
]
ADMIN = Caller(subject=OWNER, is_admin=True, username='ada')


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture(autouse=True)
def _fresh_container():
    agent_seed._settled.clear()
    yield
    agent_seed._settled.clear()


def _deployment(script, rows):
    for dep in table_deployment(script, TABLE, rows):
        dep.store = replace(dep.store, is_member=lambda _ws, sub: sub == OWNER)
        yield dep


@pytest.fixture
def deployment(script):
    yield from _deployment(script, [AGENT_META, ARCHIVED_BUG_FIXER, MARKER, *ENGINEERING_MARKERS])


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'agents', store, HOLDER, apply=apply)


def _registry_key(dep, sk: str) -> tuple[str, str]:
    return agent_registry_pk(WorkspaceScope(dep.ws)), sk


def test_every_seed_marker_moves_with_the_agents(script):
    families = script.m1.families
    for pk in ('AGENTSEED', 'AGENTSEED#issue-triage', 'AGENTSEED#bug-fixer', 'AGENTSEED#feature-builder'):
        form = families.classify(TABLE, pk, 'META')
        assert form is not None
        assert (form.family, form.kind, form.personal) == ('agent_seed', families.MOVES, True)
    assert script.COPY_STEPS['agents'] == (TABLE, ('agents', 'agent_seed'))
    assert (TABLE, 'agent_seed') in families.STEPPED


def test_default_holds_each_marker_as_its_registry_seed_row_naming_the_copied_agent(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome'], report['families']['agent_seed']['copied']) == ('ready', 'copied', 4)
    copies = copies_of(deployment, deployment.tables[TABLE])
    default_seed = copies[_registry_key(deployment, 'SEED#autonomous-product')]
    assert {name: default_seed[name] for name in ('state', 'agent_id', 'settled_at')} == {
        'state': 'done', 'agent_id': AGENT, 'settled_at': '2026-11-01T08:00:00Z'}
    assert default_seed['migrated_from'] == {'pk': 'AGENTSEED', 'sk': 'META'}
    for source in ENGINEERING_MARKERS:
        slug = source['pk'].removeprefix('AGENTSEED#')
        copy = copies[_registry_key(deployment, f'SEED#{slug}')]
        assert {name: copy.get(name) for name in source if name not in ('pk', 'sk')} == {
            name: value for name, value in source.items() if name not in ('pk', 'sk')}
        assert copy['migrated_from'] == {'pk': source['pk'], 'sk': 'META'}
    assert (f'WS#{deployment.ws}#AGENT#{BUG_FIXER}', 'META') in copies  # the agent it names is default's too
    assert not [key for key in copies if 'AGENTSEED' in key[0]]  # only registry rows, never an AGENTSEED partition
    sources = rows_by_key(deployment.tables[TABLE])
    assert all((row['pk'], row['sk']) in sources for row in (AGENT_META, MARKER, *ENGINEERING_MARKERS))


def test_a_rerun_copies_each_marker_once(script, deployment):
    """A rerun with its checkpoint removed walks the markers again and finds each copy its own: nothing written."""
    families = redone_families(script, deployment, TABLE, 'agents', HOLDER)
    after = rows_by_key(deployment.tables[TABLE])
    seeds = families['agent_seed']
    assert (seeds['copied'], seeds['already']) == (0, 1 + len(ENGINEERING_MARKERS))
    registry = agent_registry_pk(WorkspaceScope(deployment.ws))
    assert sorted(key for key in after if key[0] == registry and key[1].startswith('SEED#')) == sorted(
        _registry_key(deployment, sk) for sk in (
            'SEED#autonomous-product', 'SEED#issue-triage', 'SEED#bug-fixer', 'SEED#feature-builder'))
    _run(script, deployment.store)
    assert rows_by_key(deployment.tables[TABLE]) == after


def test_an_archived_engineering_agent_is_not_seeded_again_in_default_after_the_move(script, deployment):
    """Default's admin listing seeds the engineering agents in default's own keys (shared/agent_seed.py
    ``ensure_engineering_agents``, ``workspace=``): the copied markers say each was decided, so nothing is created,
    the archived Bug fixer stays the only one, and the categories are never read. The one write: the Bug fixer, seeded
    before agents named their seed, gets its ``seed`` from its marker (8.00.00, G198 ``_stamp_seed``)."""
    _run(script, deployment.store)
    before = rows_by_key(deployment.tables[TABLE])

    def categories() -> list[dict]:
        raise AssertionError('a settled marker never reads the categories')

    created = agent_seed.ensure_engineering_agents(deployment.tables[TABLE], ADMIN, categories,
                                                   workspace=WorkspaceScope(deployment.ws))
    assert created == []
    after = rows_by_key(deployment.tables[TABLE])
    changed = {key: {field: value for field, value in row.items() if before[key].get(field) != value}
               for key, row in after.items() if row != before.get(key)}
    assert set(after) == set(before)
    assert [(key[0].rsplit('#', 1)[-1], fields) for key, fields in changed.items()] == [
        ('ag_0123456789ac', {'seed': 'bug-fixer'})]


@pytest.mark.parametrize('row', [{'pk': 'AGENTSEED', 'sk': 'v1'}, {'pk': 'AGENTSEED#nightly-digest', 'sk': 'META'},
                                 {'pk': 'AGENTSEED#bug-fixer', 'sk': 'v2'}])
def test_a_marker_row_of_another_shape_refuses_before_any_write(script, row):
    for dep in _deployment(script, [row]):
        before = rows_by_key(dep.tables[TABLE])
        report = _run(script, dep.store, apply=False)
        assert (report['status'], 'unknown_seed_row' in str(report)) == ('refused', True)
        assert rows_by_key(dep.tables[TABLE]) == before


#: (8.00.00) The default agent's marker as a 7.09.05 deployment leaves it (that release's shared/agent_seed.py
#: ``SEED_KEY`` ``AGENTSEED`` / ``META``, its only seed row: no engineering marker before this release), in each state
#: it writes: settled (``_settle``: ``state``, ``settled_at``, the agent's id when done) or a claim (``_claim``:
#: ``seeding``, ``claimed_by``, ``claimed_at``).
RELEASED_MARKERS = [
    {'pk': 'AGENTSEED', 'sk': 'META', 'state': 'done', 'settled_at': '2026-12-20T08:00:00+00:00', 'agent_id': AGENT},
    {'pk': 'AGENTSEED', 'sk': 'META', 'state': 'skipped', 'settled_at': '2026-12-20T08:00:00+00:00'},
    {'pk': 'AGENTSEED', 'sk': 'META', 'state': 'failed', 'settled_at': '2026-12-20T08:00:00+00:00'},
    {'pk': 'AGENTSEED', 'sk': 'META', 'state': 'seeding', 'claimed_by': OWNER,
     'claimed_at': '2026-12-20T08:00:00+00:00'},
]


@pytest.mark.parametrize('marker', RELEASED_MARKERS, ids=[str(row['state']) for row in RELEASED_MARKERS])
def test_a_7_09_05_tables_marker_is_copied_never_refused(script, marker):
    """The marker a 7.09.05 deployment writes is the default agent's own: copied as default's
    ``SEED#autonomous-product`` with every attribute as it stands, never ``unknown_seed_row``."""
    for dep in _deployment(script, [marker]):
        report = _run(script, dep.store)
        assert (report['status'], report['families']['agent_seed']['copied']) == ('ready', 1)
        assert 'unknown_seed_row' not in str(report)
        copy = copies_of(dep, dep.tables[TABLE])[_registry_key(dep, 'SEED#autonomous-product')]
        assert {name: copy.get(name) for name in marker if name not in ('pk', 'sk')} == {
            name: value for name, value in marker.items() if name not in ('pk', 'sk')}
        assert copy['migrated_from'] == {'pk': 'AGENTSEED', 'sk': 'META'}
