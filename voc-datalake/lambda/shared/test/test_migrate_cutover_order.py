"""``scripts/workspaces/migrate_cutover.py``'s delta order (7.459.01): M3-3b's ``delta-gone`` reads every copy the
migration made again, so it runs last in the delta, whatever its place in M2's steps (its own file, so the accepted
verdicts of test_migrate_cutover_run.py keep their digests)."""
from __future__ import annotations

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.repo_paths import repo_root


@pytest.fixture(scope='module', name='script')
def order_script():
    yield from loaded_script('migrate_cutover', repo_root() / 'scripts' / 'workspaces' / 'migrate_cutover.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover'))


def test_delta_gone_runs_last_in_the_delta_whatever_its_place_in_m2s_steps(script, monkeypatch):
    def gone(*_args, **_kwargs):
        return {'status': 'ready', 'outcome': 'copied'}

    early = {script.DELTA_GONE: gone, **script.m2.STEP_RUNS}   # M3-3b's step placed first, before every copy step
    monkeypatch.setattr(script.m2, 'STEP_RUNS', early)
    names = script.delta_steps()
    assert names[-1] == script.DELTA_GONE
    assert names.count(script.DELTA_GONE) == 1
    assert names.index('objects') == names.index('feedback') - 1   # the first move kept beside the second


def test_the_deltas_real_order_runs_objects_before_both_gated_steps_and_delta_gone_last(script):
    names = script.delta_steps()   # M2's own STEP_RUNS: a delta pass never runs them in their raw order
    gated = [names.index(script.m2.FEEDBACK_STEP), names.index(script.m2.RADAR_REVIEWS_STEP)]
    assert names.index(script.m2.OBJECTS) < min(gated)   # feedback's and radar-reviews' gate reads the objects walk
    assert names[-1] == script.DELTA_GONE
