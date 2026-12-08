"""``scripts/workspaces/migrate_cutover.py``, slice M3-1's second review round: the freeze inside one hold of the
migration lock (the earlier files' tests hold accepted verdicts, so these live beside them and reuse their fakes):

- after M1's check under the freeze (its scans may outlast the last renewal), the hold read again before ``frozen``;
- ``freeze_held``, the part the cut-over's one process calls inside the hold it keeps, takes and releases no lock;
- ``main`` refuses ``freeze --apply`` before it reads the stacks, so no AWS error stands in for the refusal.
"""
from __future__ import annotations

import json
from dataclasses import replace

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.repo_paths import repo_root
from shared.test.test_migrate_cutover_script import FREEZE_KEY, HOLDER, NOW, OURS, READY, DryRuns, FakeStore


@pytest.fixture(scope='module', name='script')
def held_script():
    yield from loaded_script('migrate_cutover', repo_root() / 'scripts' / 'workspaces' / 'migrate_cutover.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover'))


def test_a_hold_lost_during_m1s_check_under_the_freeze_stops_frozen_named(script):
    fake = FakeStore()
    store = replace(fake.store(script), still_held=lambda holder: holder != HOLDER)
    report = script.freeze_step(store, DryRuns(READY, READY), apply=True, holder=HOLDER, now=lambda: NOW)
    assert (report['status'], report['reason'], report['under_freeze']['status']) == ('refused', 'lock_lost', 'ready')
    # its hold lost, the run leaves the row for the run that holds the lock now, or for unfreeze (7.459.00)
    assert ('delete_freeze', script.HOLDER_PREFIX) not in fake.calls
    assert report['freeze_lifted'] is False
    assert fake.calls[-1][0] == 'release'


def test_the_held_part_runs_inside_its_callers_hold_taking_and_releasing_none(script):
    fake = FakeStore(timeout=900)
    store = fake.store(script)
    report = script.m2.Reporter('freeze', True, lambda: NOW)
    opened = script.freeze_opening(store, DryRuns(), report)
    assert isinstance(opened, script.FreezePlan)
    assert (opened.wait, opened.shown['workspace_id']) == (960, OURS)
    done = script.freeze_held(store, DryRuns(), report, HOLDER, opened.wait, opened.shown, lambda: NOW)
    assert (done['status'], done['outcome'], done['freeze_holder']) == ('ready', 'frozen', HOLDER)
    kinds = [call[0] for call in fake.calls]
    assert 'take' not in kinds
    assert 'release' not in kinds
    assert 'put_freeze' in kinds


def test_main_refuses_freeze_apply_before_reading_the_stacks(script, monkeypatch, tmp_path):
    def never(*_args, **_kwargs):
        raise AssertionError('the stacks were read')

    monkeypatch.setattr(script.m1, 'read_deployment', never)
    monkeypatch.setattr(script, 'store_for', never)
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc1234', True))
    path = tmp_path / 'report.json'
    assert script.main(['freeze', '--apply', '--region', 'us-west-2', '--report', str(path)]) == 1
    written = json.loads(path.read_text())
    assert (written['status'], written['reason'], written['step']) == ('refused', 'freeze_runs_with_the_cut_over',
                                                                       'freeze')
    assert FREEZE_KEY['pk'] == 'MIGRATION#freeze'   # (the row no refused run writes)
