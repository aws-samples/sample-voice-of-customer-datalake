"""The deployment's engineering setup guide in the migration into default (8.00.00, stream A4).

``SETTINGS#engineering_setup`` / ``config`` (shared/agents_engineering_setup_routes.py) was a form M1 did not place, so
M1 refused a deployment that had ever saved the guide. A workspace has a guide of its own
(``WS#{ws}#SETTINGS#engineering_setup``), so the row moves: M2's ``engineering-settings`` step copies it into default's
partition, its registry row ``ENGINEERING#engineering_setup`` first (default's export and hard delete read the
partition through it), and ``engineering-audit`` copies its history written before 8.00.00 (``LOG#…``) into default's
history partition, beside the history written since. The originals stay. Against moto; the scripts are loaded by
path."""
from __future__ import annotations

import pytest

from shared.agents_engineering_setup_routes import SETUP_KEY, read_setup
from shared.engineering_settings_rows import history_partition
from shared.test.migrate_scripts import copies_of, rows_by_key, step_runner, table_deployment, with_people
from shared.ws_repo import WorkspaceScope

AGENTS = 'voc-agents'
AT = '2026-12-01T09:00:00+00:00'
#: The deployment's guide as the route saves it, and a change's history row from before 8.00.00.
GUIDE = {**SETUP_KEY, 'revision': 2, 'steps': {'connect': True}, 'updated_at': AT, 'updated_by': 'admin'}
OLD_HISTORY = {'pk': SETUP_KEY['pk'], 'sk': f'LOG#{AT}#a1b2c3d4', 'connect': True, 'revision': 2, 'by': 'admin'}
#: A row no code writes in the guide's partition: still refused, named.
STRAY = {'pk': SETUP_KEY['pk'], 'sk': 'other', 'x': 1}

_settings = step_runner('engineering-settings', 'migration-m2-su1234')
_audit = step_runner('engineering-audit', 'migration-m2-su5678')


@pytest.fixture(scope='module')
def script():
    from shared.test.migrate_scripts import migrate_copy_script

    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    for found in table_deployment(script, AGENTS, [GUIDE, OLD_HISTORY]):
        yield with_people(found, {'admin': 'sub-admin'})


def _checks(script, *rows) -> dict[str, bool]:
    counts = script.m1.families.count([script.m1.families.Row(AGENTS, row['pk'], row['sk']) for row in rows])
    return {check.name: check.passed for check in script.m1.family_checks(counts, '')}


def test_m1_accepts_a_deployment_with_a_setup_guide_and_still_refuses_a_row_no_code_writes(script):
    families = script.m1.families
    placed = [families.classify(AGENTS, row['pk'], row['sk']) for row in (GUIDE, OLD_HISTORY)]
    assert [(form.family, form.kind) for form in placed] == [
        ('engineering_settings', families.MOVES), ('engineering_audit', families.MOVES)]
    assert _checks(script, GUIDE, OLD_HISTORY) == {'families_placed': True, 'families_have_workspace_forms': True}
    assert _checks(script, GUIDE, STRAY)['families_placed'] is False


def test_the_guide_lands_in_defaults_partition_listed_first_and_defaults_routes_read_it(script, deployment):
    report = _settings(script, deployment.store)
    assert (report['status'], report['outcome'], report['families']['engineering_settings']['copied']) == (
        'ready', 'copied', 1)
    copies = copies_of(deployment, deployment.tables[AGENTS])
    scope = WorkspaceScope(deployment.ws)
    partition = f'WS#{deployment.ws}#SETTINGS#engineering_setup'
    assert set(copies) == {(partition, 'config'), (f'WS#{deployment.ws}#AGENT_REGISTRY', 'ENGINEERING#engineering_setup')}
    assert read_setup(deployment.tables[AGENTS], workspace=scope)['revision'] == 2
    assert rows_by_key(deployment.tables[AGENTS])[(GUIDE['pk'], GUIDE['sk'])] == GUIDE   # (the original kept)


def test_the_guides_history_from_before_the_release_lands_in_defaults_history_partition(script, deployment):
    report = _audit(script, deployment.store)
    assert report['families']['engineering_audit']['copied'] == 1
    copies = copies_of(deployment, deployment.tables[AGENTS])
    assert set(copies) == {(history_partition('engineering_setup', WorkspaceScope(deployment.ws)), OLD_HISTORY['sk'])}
    # (R3A) the copy names who by their sub, the original keeps the username it was written with
    assert next(iter(copies.values()))['by'] == 'sub-admin'
    assert rows_by_key(deployment.tables[AGENTS])[(OLD_HISTORY['pk'], OLD_HISTORY['sk'])] == OLD_HISTORY
