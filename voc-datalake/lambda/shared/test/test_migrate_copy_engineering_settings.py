"""``scripts/workspaces/migrate_copy.py engineering-settings``: the deployment's engineering settings copied into
default (8.00.00).

Since 8.00.00 a run reads its own scope's engineering settings (engineering/settings.py ``scope_settings``), and once
the engineering scope is default's id that is ``WS#{d}#SETTINGS#engineering``, never the deployment's: without a copy,
default would run every role on its default model with no hard cap and the Fable switch off after the move. The step
copies ``SETTINGS#engineering`` / ``HARD_CAP``, ``ROLE_MODELS`` and ``JUDGEMENT_FABLE`` under default's prefix as they
are, the partition registered first in default's ``WS#{d}#AGENT_REGISTRY`` / ``ENGINEERING#engineering`` (which
default's hard delete and export read); the partition's ``LOG#`` history and the Kiro key's rows stay the deployment's.
Against moto; the script is loaded by path."""
from __future__ import annotations

from typing import Any

import pytest

from engineering import judgement_fable
from engineering.settings import ROLE_MODELS_KEY, SETTINGS_KEY, read_hard_cap, read_role_models, scope_settings
from shared.engineering_scope import use_scope
from shared.engineering_settings_rows import read_setting
from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import copies_of, counted_then_redone, rows_by_key, step_runner, table_deployment

HOLDER = 'migration-m2-es1234'
AGENTS = 'voc-agents'
STEP = 'engineering-settings'
FAMILY = 'engineering_settings'
BY, AT = 'admin-1', '2026-12-01T09:00:00+00:00'
#: The deployment's three settings, as the Agents API saves them.
SETTINGS = [{**SETTINGS_KEY, 'hard_cap': True, 'updated_at': AT, 'updated_by': BY},
            {**ROLE_MODELS_KEY, 'model:fixer': 'opus', 'at:fixer': AT, 'by:fixer': BY},
            {'pk': 'SETTINGS#engineering', 'sk': judgement_fable.SETTING_SK, 'on': True, 'by': BY, 'at': AT}]
#: Rows of the same partition the step leaves the deployment's: a setting's history row (since stream A4 copied by
#: the ``engineering-audit`` step instead, into default's history partition) and the Kiro key's state (kept).
LEFT = [{'pk': 'SETTINGS#engineering', 'sk': f'LOG#{AT}#a1b2c3d4', 'hard_cap': True, 'by': BY, 'at': AT},
        {'pk': 'SETTINGS#engineering', 'sk': 'KIRO_KEY', 'set': True, 'last4': 'ab12'}]

_run = step_runner(STEP, HOLDER)


@pytest.fixture(scope='module')
def script():
    from shared.test.migrate_scripts import migrate_copy_script

    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    yield from table_deployment(script, AGENTS, [*SETTINGS, *LEFT])


def _agents(deployment: Any) -> Any:
    return deployment.tables[AGENTS]


def test_the_step_is_registered_and_m1_places_only_the_three_settings_as_moving(script):
    families = script.m1.families
    assert script.COPY_STEPS[STEP] == (AGENTS, (FAMILY,))
    for row in SETTINGS:
        form = families.classify(AGENTS, row['pk'], row['sk'])
        assert (form.family, form.kind) == (FAMILY, families.MOVES)
    placed = [families.classify(AGENTS, row['pk'], row['sk']) for row in LEFT]
    assert [(form.family, form.kind) for form in placed] == [('engineering_audit', families.MOVES),
                                                             ('deployment_settings', families.KEPT)]
    assert (AGENTS, FAMILY) in families.STEPPED
    assert script.GONE_POLICY[FAMILY] == script.GONE_STOP


def test_the_settings_land_in_defaults_partition_with_its_registry_row_and_the_deployments_stay(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome'], report['families'][FAMILY]['copied']) == ('ready', 'copied', 3)
    copies = copies_of(deployment, _agents(deployment))
    partition = f'WS#{deployment.ws}#SETTINGS#engineering'
    assert set(copies) == {*((partition, row['sk']) for row in SETTINGS),
                           (f'WS#{deployment.ws}#AGENT_REGISTRY', 'ENGINEERING#engineering')}
    for row in SETTINGS:
        copied = copies[(partition, row['sk'])]
        assert {name: value for name, value in copied.items() if name in row and name != 'pk'} == {
            name: value for name, value in row.items() if name != 'pk'}
        assert MIGRATED_AT in copied
    registry = copies[(f'WS#{deployment.ws}#AGENT_REGISTRY', 'ENGINEERING#engineering')]
    assert 'created_at' in registry
    rows = rows_by_key(_agents(deployment))
    for row in (*SETTINGS, *LEFT):   # (the deployment's rows, every one, unchanged)
        assert rows[(row['pk'], row['sk'])] == row


def test_a_run_in_default_reads_the_copied_settings(script, deployment):
    """The point of the step: in default's scope the settings read are the deployment's, from the copy."""
    table = _agents(deployment)
    with use_scope(deployment.ws):
        before = (read_hard_cap(table, workspace=scope_settings()).on, read_role_models(table, workspace=scope_settings()))
        _run(script, deployment.store)
        workspace = scope_settings()
        after = (read_hard_cap(table, workspace=workspace).on,
                 {role: model.choice for role, model in read_role_models(table, workspace=workspace).items()},
                 read_setting(table, 'engineering', judgement_fable.SETTING_SK, workspace).get('on'))
    assert before == (False, {})
    assert after == (True, {'fixer': 'opus'}, True)


def test_a_dry_run_counts_the_settings_and_a_rerun_writes_nothing_twice(script, deployment):
    families = counted_then_redone(script, deployment, AGENTS, STEP, HOLDER, FAMILY, 3)
    assert families[FAMILY]['copied'] == 0


def test_a_deployment_that_never_saved_a_setting_copies_nothing(script):
    for empty in table_deployment(script, AGENTS, LEFT):
        report = _run(script, empty.store)
        assert (report['status'], report['outcome']) == ('ready', 'copied')
        assert copies_of(empty, _agents(empty)) == {}
