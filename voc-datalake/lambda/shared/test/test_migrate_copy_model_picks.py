"""``scripts/workspaces/migrate_copy.py model-picks``: the deployment's AI-model picks copied into default (8.00.00).

Since 8.00.00 a workspace reads its own picks, ``WS#{ws}#SETTINGS#model`` (shared/model_config.py ``picks_key``), and
never the deployment's per-surface picks: without a copy, default would lose them at the move. The step copies the
deployment's ``SETTINGS#model`` / ``config`` under default's prefix as it is; the deployment's row stays where it is,
every workspace's floor (migration_families.py ``COPIED_AND_KEPT``). Against moto; the script is loaded by path."""
from __future__ import annotations

from typing import Any

import pytest

from shared.migration_writes import MIGRATED_AT
from shared.model_config import picks_key, surface_allowlist, surface_default
from shared.test.migrate_scripts import copies_of, copy_deployment, migrate_copy_script, rows_by_key, step_runner

HOLDER = 'migration-m2-mp1234'
SURFACE = 'chat'
#: Two models of the surface's allowlist, neither its built-in default (so Automatic never reads as one of them).
CHAT_PICK, OTHER_PICK = sorted(set(surface_allowlist(SURFACE)) - {surface_default(SURFACE)})[:2]
#: The deployment's picks as the settings route saves them (api/settings_handler.py ``_put_model_item``): a
#: per-surface pick only, so the floor (its pick for all surfaces) cannot answer for it.
PICKS = {**picks_key(None), 'surfaces': {SURFACE: CHAT_PICK}, 'updated_at': '2026-12-01T09:00:00Z'}
#: Rows the step must leave alone: another family's setting (the settings step's) and another workspace's own picks.
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
LEFT = [{'pk': 'SETTINGS#brand', 'sk': 'config', 'name': 'Example Air'},
        {**picks_key(OTHER_WS), 'surfaces': {SURFACE: OTHER_PICK}}]

_run = step_runner('model-picks', HOLDER)


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    yield from copy_deployment(script, [PICKS, *LEFT])


def _data_rows(deployment: Any) -> dict[tuple[str, str], dict[str, Any]]:
    """Every row but the run's own ``MIGRATION#`` records."""
    return {key: row for key, row in rows_by_key(deployment.aggregates).items() if not key[0].startswith('MIGRATION#')}


def test_the_step_is_registered_and_m1_places_the_picks_as_copied_and_kept(script):
    families = script.m1.families
    assert script.COPY_STEPS['model-picks'] == ('voc-aggregates', ('model_picks',))
    form = families.classify('voc-aggregates', 'SETTINGS#model', 'config')
    assert (form.family, form.kind, form.personal) == ('model_picks', families.MOVES, False)
    assert ('voc-aggregates', 'model_picks') in families.STEPPED
    assert 'model_picks' in families.COPIED_AND_KEPT
    # the pin made at deploy stays the deployment's alone: never copied
    assert families.classify('voc-aggregates', 'SETTINGS#model_default', 'config').kind == families.KEPT
    assert script.GONE_POLICY['model_picks'] == script.GONE_STOP


def test_a_dry_run_counts_the_picks_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.aggregates)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report['outcome'], report['families']['model_picks']) == ('ready', 'would_copy', 1)
    assert rows_by_key(deployment.aggregates) == before


def test_the_picks_land_on_the_key_defaults_calls_read_and_the_deployments_row_stays(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome'], report['families']['model_picks']['copied']) == (
        'ready', 'copied', 1)
    key = picks_key(deployment.ws)
    copies = copies_of(deployment)
    assert set(copies) == {(key['pk'], key['sk'])}   # nothing else under default's prefix
    copied = copies[(key['pk'], key['sk'])]
    assert {name: copied[name] for name in PICKS if name != 'pk'} == {name: PICKS[name] for name in PICKS if name != 'pk'}
    assert (copied['migrated_from'], MIGRATED_AT in copied) == ({'pk': 'SETTINGS#model', 'sk': 'config'}, True)
    rows = rows_by_key(deployment.aggregates)
    # the deployment's picks (every workspace's floor) and the rows the step leaves alone are all still there, unchanged
    for row in (PICKS, *LEFT):
        assert rows[(row['pk'], row['sk'])] == row


def test_defaults_calls_run_the_copied_per_surface_pick(script, deployment, monkeypatch):
    """The point of the step: a call attributed to default resolves the deployment's per-surface pick from the copy
    (without it, a workspace never reads the deployment's per-surface picks)."""
    from shared import model_config, usage_meter

    monkeypatch.setenv('AGGREGATES_TABLE', 'voc-aggregates')
    monkeypatch.setattr('shared.model_config._LAST_CHECK', {})
    model_config.clear_model_cache()
    try:
        with usage_meter.attributed(deployment.ws):
            before = model_config.resolved_model_id(SURFACE)
        _run(script, deployment.store)
        model_config.clear_model_cache()
        with usage_meter.attributed(deployment.ws):
            after = model_config.resolved_model_id(SURFACE)
    finally:
        model_config.clear_model_cache()
    assert (before != CHAT_PICK, after) == (True, CHAT_PICK)


def test_a_rerun_of_a_finished_copy_writes_nothing(script, deployment):
    _run(script, deployment.store)
    after = _data_rows(deployment)
    assert (_run(script, deployment.store)['outcome'], _data_rows(deployment)) == ('copied', after)


def test_a_deployment_without_picks_copies_nothing(script):
    for empty in copy_deployment(script, LEFT):
        report = _run(script, empty.store)
        assert (report['status'], report['outcome']) == ('ready', 'copied')
        assert copies_of(empty) == {}
