"""``scripts/workspaces/migrate_copy.py engineering-audit``: the deployment's engineering audit trails copied into
default (8.00.00, stream A3).

The deployment's engineering audit (``AUDIT#engineering``), its repository connections' audit
(``AUDIT#engineering#connections``) and its engineering settings' history (``AUDIT#engineering#settings#<which>``) are
audit partitions of voc-agents, kept where they are for good. The connections' audit rows written before they had a
partition of their own move with ``CONNECTIONS#default`` (the ``engineering-agents`` step), so without this step
default's export would hold those and lack the rows written since. The step copies each row, put only if new, under
default's prefix as it is (``WS#{d}#AUDIT#engineering…``, the keys default's export reads); the originals stay.
Against moto; the script is loaded by path."""
from __future__ import annotations

import pytest

from jobs.workspace_export.engineering_agents import own_partitions
from shared.engineering_agents_partitions import connections_audit_pk
from shared.engineering_settings_rows import history_partition
from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import copies_of, counted_then_redone, rows_by_key, step_runner, table_deployment
from shared.ws_repo import WorkspaceScope

HOLDER = 'migration-m2-ea1234'
AGENTS = 'voc-agents'
STEP = 'engineering-audit'
FAMILY = 'engineering_audit'
AT = '2026-12-01T09:00:00+00:00'
#: The deployment's audit rows, as their writers put them (the sort keys their writers build).
AUDIT = [{'pk': 'AUDIT#engineering', 'sk': f'{AT}#a1b2#done', 'kind': 'skill.promote', 'actor': 'sub-1'},
         {'pk': 'AUDIT#engineering#connections', 'sk': f'LOG#{AT}#c3d4', 'action': 'connection_saved', 'by': 'sub-1'},
         {'pk': history_partition('engineering', None), 'sk': f'LOG#{AT}#e5f6', 'hard_cap': True, 'by': 'admin'},
         {'pk': history_partition('engineering_setup', None), 'sk': f'LOG#{AT}#a7b8', 'revision': 1, 'by': 'admin'}]
#: Audit rows of voc-agents the step leaves alone: no engineering audit trail.
LEFT = [{'pk': 'AUDIT#delete', 'sk': f'{AT}#x', 'what': 'agent'}]

_run = step_runner(STEP, HOLDER)


@pytest.fixture(scope='module')
def script():
    from shared.test.migrate_scripts import migrate_copy_script

    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    yield from table_deployment(script, AGENTS, [*AUDIT, *LEFT])


def test_the_step_is_registered_and_m1_places_the_engineering_audit_trails_as_moving(script):
    families = script.m1.families
    assert script.COPY_STEPS[STEP] == (AGENTS, (FAMILY,))
    for row in AUDIT:
        form = families.classify(AGENTS, row['pk'], row['sk'])
        assert (form.family, form.kind, form.personal) == (FAMILY, families.MOVES, True)
    for row in LEFT:
        assert families.classify(AGENTS, row['pk'], row['sk']).kind == families.KEPT
    assert (AGENTS, FAMILY) in families.STEPPED
    assert script.GONE_POLICY[FAMILY] == script.GONE_STOP


def test_the_rows_land_in_defaults_audit_partitions_as_they_are_and_the_deployments_stay(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome'], report['families'][FAMILY]['copied']) == ('ready', 'copied', 4)
    copies = copies_of(deployment, deployment.tables[AGENTS])
    assert set(copies) == {(f'WS#{deployment.ws}#{row["pk"]}', row['sk']) for row in AUDIT}
    for row in AUDIT:
        copied = copies[(f'WS#{deployment.ws}#{row["pk"]}', row['sk'])]
        assert {name: value for name, value in copied.items() if name in row and name != 'pk'} == {
            name: value for name, value in row.items() if name != 'pk'}
        assert MIGRATED_AT in copied
    rows = rows_by_key(deployment.tables[AGENTS])
    for row in (*AUDIT, *LEFT):   # (the deployment's rows, every one, unchanged)
        assert rows[(row['pk'], row['sk'])] == row


def test_the_copies_are_at_the_keys_defaults_export_reads(script, deployment):
    """The point of the step: the connections' audit and the settings' history at default's own audit partitions."""
    _run(script, deployment.store)
    copied = {pk for pk, _sk in copies_of(deployment, deployment.tables[AGENTS])}
    scope = WorkspaceScope(deployment.ws)
    assert connections_audit_pk(deployment.ws) in copied
    assert connections_audit_pk(deployment.ws) in own_partitions(deployment.ws)
    assert {history_partition(which, scope) for which in ('engineering', 'engineering_setup')} <= copied


def test_a_dry_run_counts_the_rows_and_a_rerun_writes_nothing_twice(script, deployment):
    families = counted_then_redone(script, deployment, AGENTS, STEP, HOLDER, FAMILY, 4)
    assert families[FAMILY]['copied'] == 0


def test_a_deployment_with_no_engineering_audit_copies_nothing(script):
    for empty in table_deployment(script, AGENTS, LEFT):
        report = _run(script, empty.store)
        assert (report['status'], report['outcome']) == ('ready', 'copied')
        assert copies_of(empty, empty.tables[AGENTS]) == {}
