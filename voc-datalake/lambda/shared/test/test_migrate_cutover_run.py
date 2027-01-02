"""``scripts/workspaces/migrate_cutover.py``, slice M3-3: the cut-over's one process. First part: M2's steps run
inside M3's one hold of the migration lock (``held_store``): a step's per-page take only renews M3's hold (refusing
once it is lost), and its release lets nothing go.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest

from shared import migration_lock
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, copy_deployment, loaded_script, run_copy_step
from shared.test.repo_paths import repo_root
from shared.test.test_migrate_cutover_script import READY, DryRuns, FakeStore

HOLDER = 'migration-m3-run123'
NOW = datetime(2026, 12, 7, 22, 0, tzinfo=UTC)


@pytest.fixture(scope='module', name='script')
def run_script():
    yield from loaded_script('migrate_cutover', repo_root() / 'scripts' / 'workspaces' / 'migrate_cutover.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover'))


class Lock:
    """M3's hold as the run keeps it: its renewals counted, and whether it is still held."""

    def __init__(self, held: bool = True):
        self.held, self.renewals = held, 0

    def renew(self, holder: str) -> bool:
        assert holder == HOLDER
        self.renewals += 1
        return self.held


def _m2_store(script, calls: list[tuple[Any, ...]]):
    """An M2 store whose own lock callables would record a real take and release (never used inside the hold)."""
    return script.m2.Store(
        default_holder=lambda: None, meta=lambda _ws: None, first_item_time=lambda: None, operator=lambda: 'op',
        take_lock=lambda holder: calls.append(('m2-take', holder)),
        release_lock=lambda holder: calls.append(('m2-release', holder)),
        create=lambda _at: '')


def _held_m2_store(script) -> tuple[Any, list[tuple[Any, ...]], Any]:
    """An M2 store inside M3's hold (``held_store``) of a lock that holds: (the store, M2's own lock calls, the lock)."""
    calls: list[tuple[Any, ...]] = []
    lock = Lock()
    return script.held_store(_m2_store(script, calls), HOLDER, lock.renew, delta=HOLDER), calls, lock


def test_inside_the_hold_a_steps_take_renews_m3s_hold_and_its_release_lets_nothing_go(script):
    held, calls, lock = _held_m2_store(script)
    held.take_lock(HOLDER)
    held.release_lock(HOLDER)
    assert held.renew_lock(HOLDER) is True
    assert calls == []   # M2's own take and release are never called
    assert lock.renewals == 2


def test_inside_the_hold_a_take_refuses_once_m3s_hold_is_lost(script):
    lock = Lock(held=False)
    held = script.held_store(_m2_store(script, []), HOLDER, lock.renew, delta=HOLDER)
    with pytest.raises(migration_lock.MigrationLockHeld):
        held.take_lock(HOLDER)


def test_inside_the_hold_a_take_under_another_holder_refuses(script):
    held = script.held_store(_m2_store(script, []), HOLDER, Lock().renew, delta=HOLDER)
    with pytest.raises(migration_lock.MigrationLockHeld):
        held.take_lock('migration-m2-elsewhere')


def test_an_m2_page_inside_the_hold_runs_and_the_hold_stays(script):
    held, calls, lock = _held_m2_store(script)
    ran = script.m2._held_for_a_page(held, HOLDER, lambda: 'page', script.m2.LockState())
    assert ran == 'page'
    assert calls == []
    assert lock.renewals == 1


def test_an_m2_page_inside_a_lost_hold_stops_named(script):
    held = script.held_store(_m2_store(script, []), HOLDER, Lock(held=False).renew, delta=HOLDER)
    with pytest.raises(script.m2.PageLockHeld) as stopped:
        script.m2._held_for_a_page(held, HOLDER, lambda: 'page', script.m2.LockState())
    assert stopped.value.reason == script.m2.MIGRATION_LOCK


def test_an_erasure_waiting_is_still_yielded_to_inside_the_hold(script):
    store = replace(_m2_store(script, []), erasure_waiting=lambda: True)
    held = script.held_store(store, HOLDER, Lock().renew, delta=HOLDER)
    with pytest.raises(script.m2.PageLockHeld) as stopped:
        script.m2._held_for_a_page(held, HOLDER, lambda: 'page', script.m2.LockState())
    assert stopped.value.reason == script.m2.ERASURE_WAITING


# ── the run: freeze, delta, verify, lift, under one hold ─────────────────────


class Steps:
    """M2's steps as the run calls them: each answers in turn (the last repeats), each call recorded."""

    def __init__(self, **answers: list[dict[str, Any]]):
        self.answers, self.calls = {name: list(given) for name, given in answers.items()}, []

    def step(self, name: str):
        def run(store, dry_run, *, apply, holder, **_given):
            self.calls.append((name, apply, holder, dry_run().get('status')))
            store.take_lock(holder)   # as an M2 page would: inside the hold, a renewal
            store.release_lock(holder)
            given = self.answers[name]
            return given.pop(0) if len(given) > 1 else given[0]
        return run

    def runs(self):
        return {name: self.step(name) for name in self.answers}


def _copied(*families_changed: tuple[str, int]) -> dict[str, Any]:
    return {'status': 'ready', 'outcome': 'copied',
            'families': {family: {'read': 2, 'copied': 1, 'already': 1 - changed, 'changed': changed}
                         for family, changed in families_changed}}


def _run(script, fake, steps, *, apply=True, dry=None):
    return script.run_step(fake.store(script), _m2_store(script, []), dry or DryRuns(), apply=apply, holder=HOLDER,
                           now=lambda: NOW, steps=steps.runs())


def test_the_run_freezes_runs_every_step_inside_one_hold_verifies_then_lifts_and_releases(script):
    fake = FakeStore(timeout=30)
    steps = Steps(members=[{'status': 'ready', 'outcome': 'members_added'}], runs=[_copied(('source_runs', 0))])
    report = _run(script, fake, steps)
    assert (report.get('status'), report.get('outcome')) == ('ready', 'delta_unchanged')
    assert [call[0] for call in steps.calls] == ['members', 'runs']
    assert all(call[1] is True and call[2] == HOLDER and call[3] == 'ready' for call in steps.calls)
    kinds = [call[0] for call in fake.calls]
    assert kinds.count('take') == 1   # one take: the run's own; the steps' takes only renew it
    assert kinds.index('put_freeze') < kinds.index('delete_freeze') < kinds.index('release')
    assert kinds[-1] == 'release'


def test_the_members_the_delta_settled_are_named_in_the_runs_report(script):
    """7.603.00, ruling B: every new admin, removal and role set, by sub, on the run's own report (the raises first)."""
    settled = {'status': 'ready', 'outcome': 'members_added', 'members_raised_to_admin': ['sub-eve'],
               'members_removed': ['sub-bob'], 'members_roles_set': [{'sub': 'sub-ada', 'from': 'admin', 'to': 'editor'}]}
    steps = Steps(members=[settled], runs=[_copied(('source_runs', 0))])

    report = _run(script, FakeStore(timeout=30), steps)

    assert report.get('outcome') == 'delta_unchanged'
    assert (report.get('members_raised_to_admin'), report.get('members_removed')) == (['sub-eve'], ['sub-bob'])
    assert report.get('members_roles_set') == [{'sub': 'sub-ada', 'from': 'admin', 'to': 'editor'}]
    row = script.m2.run_record(HOLDER, report, '7.603.0', NOW.isoformat(), script.RUN_FIELDS)   # the D4 record
    assert 'sub-' not in str(row)   # the names are the report's alone, never the deployment's record


def test_the_members_named_stay_on_a_later_stops_report(script):
    settled = {'status': 'ready', 'outcome': 'members_added', 'members_raised_to_admin': ['sub-eve']}
    steps = Steps(members=[settled], runs=[{'status': 'refused', 'reason': 'object_differs'}])

    report = _run(script, FakeStore(timeout=30), steps)

    assert (report.get('status'), report.get('delta_step'), report.get('members_raised_to_admin')) == (
        'refused', 'runs', ['sub-eve'])


def test_a_step_with_more_pages_is_run_again_until_copied(script):
    steps = Steps(runs=[{'status': 'ready', 'outcome': 'more_pages'}, _copied(('source_runs', 0))])
    report = _run(script, FakeStore(timeout=30), steps)
    assert report.get('outcome') == 'delta_unchanged'
    assert [call[0] for call in steps.calls] == ['runs', 'runs']


def test_a_step_that_refuses_stops_the_run_named_and_the_freeze_is_lifted(script):
    fake = FakeStore(timeout=30)
    steps = Steps(members=[{'status': 'refused', 'reason': 'role_differs'}], runs=[_copied()])
    report = _run(script, fake, steps)
    assert (report.get('status'), report.get('reason'), report.get('delta_step'), report.get('delta_reason')) == (
        'refused', 'delta_refused', 'members', 'role_differs')
    assert [call[0] for call in steps.calls] == ['members']
    kinds = [call[0] for call in fake.calls]
    assert 'delete_freeze' in kinds   # no freeze row outlives the run's hold
    assert kinds[-1] == 'release'


def test_a_family_that_changed_since_m2_refuses_the_verify_by_name(script):
    removed = {'status': 'ready', 'outcome': 'copied', 'families': {
        'source_runs': {'read': 1, 'already': 1, 'changed': 0},
        'import_runs': {'read': 2, 'already': 0, 'changed': 0, 'objects_removed': 2}}}
    steps = Steps(runs=[removed])
    report = _run(script, FakeStore(timeout=30), steps)
    assert (report.get('status'), report.get('reason'), report.get('changed')) == (
        'refused', 'delta_changed', {'runs': ['import_runs']})


def test_a_freeze_that_refuses_runs_no_step_and_lifts_its_row(script):
    fake = FakeStore(timeout=30)
    steps = Steps(runs=[_copied()])
    report = _run(script, fake, steps, dry=DryRuns(READY, {'status': 'refused', 'checks': []}))
    assert report.get('reason') == 'refused_under_freeze'
    assert steps.calls == []
    assert 'delete_freeze' in [call[0] for call in fake.calls]


def test_without_apply_the_run_says_its_plan_and_writes_nothing(script):
    fake = FakeStore(timeout=30)
    steps = Steps(members=[_copied()], runs=[_copied()])
    report = _run(script, fake, steps, apply=False)
    assert (report.get('outcome'), report.get('delta_steps')) == ('would_run', ['members', 'runs'])
    assert steps.calls == []
    assert fake.writes() == []


def test_the_runs_held_lock_is_refused_to_another_and_takes_nothing(script):
    fake = FakeStore(timeout=30, lock_held=True)
    steps = Steps(runs=[_copied()])
    assert _run(script, fake, steps).get('reason') == 'migration_lock'
    assert steps.calls == []


def test_the_delta_runs_m2s_steps_after_create_default_in_m2s_order(script):
    names = script.delta_steps()
    assert names[0] == 'members'
    assert 'create-default' not in names
    assert sorted(names) == sorted(name for name in script.m2.STEP_RUNS if name != 'create-default')
    # M2's order but for one move: the objects walk before feedback, whose gate reads the delta's own objects walk
    assert names.index('objects') == names.index('feedback') - 1
    rest = [name for name in names if name != 'objects']
    assert rest == [name for name in script.m2.STEP_RUNS if name not in ('create-default', 'objects')]


def test_inside_the_hold_feedbacks_gate_passes_once_the_deltas_own_objects_walk_ended(script):
    done_key = 'MIGRATION#' + script.m2.OBJECTS_STORE + '#objects#delta#' + HOLDER
    ended = {'pk': 'WS#ws_1', 'sk': done_key, 'done': True, 'families': {}, 'pages': 1}
    store = replace(_m2_store(script, []), checkpoint=lambda key: ended if key['sk'] == done_key else None)
    held = script.held_store(store, HOLDER, Lock().renew, delta=HOLDER)
    assert script.m2._objects_walk_done(held, 'ws_1') is True   # the delta's objects walk read, M2's not needed
    assert script.m2._objects_walk_done(store, 'ws_1') is False  # M2's own name: nothing there in this store


def test_the_delta_walks_under_a_checkpoint_of_its_own_not_m2s_finished_one(script):
    read: list[dict[str, str]] = []
    store = replace(_m2_store(script, []), checkpoint=lambda key: read.append(dict(key)))
    held = script.held_store(store, HOLDER, Lock().renew, delta=HOLDER)
    assert (held.delta, store.delta) == (HOLDER, '')   # M2's own walks keep their names
    script.m2._objects_walk_done(held, 'ws_1')
    script.m2._objects_walk_done(store, 'ws_1')
    objects_key = 'MIGRATION#' + script.m2.OBJECTS_STORE + '#objects'
    assert [key['sk'] for key in read] == [objects_key + '#delta#' + HOLDER, objects_key]


def test_a_lift_that_fails_is_said_in_the_report(script):
    fake = FakeStore(timeout=30, delete_ok=False)
    report = _run(script, fake, Steps(runs=[_copied(('source_runs', 0))]))
    assert (report.get('outcome'), report.get('freeze_lifted')) == ('delta_unchanged', False)
    assert _run(script, FakeStore(timeout=30), Steps(runs=[_copied()])).get('freeze_lifted') is True


def test_the_deployments_run_record_keeps_why_the_delta_stopped(script):
    report = {'step': 'run', 'status': 'refused', 'reason': 'delta_refused', 'delta_step': 'members',
              'delta_reason': 'role_differs', 'delta_status': 'refused', 'changed': {'runs': ['import_runs']},
              'freeze_lifted': True}
    row = script.m2.run_record(HOLDER, report, '7.459.0', NOW.isoformat(), script.RUN_FIELDS)
    kept = ('delta_step', 'delta_reason', 'delta_status', 'changed', 'freeze_lifted')
    assert {key: row.get(key) for key in kept} == {key: report[key] for key in kept}


def test_a_steps_own_differs_stop_refuses_by_its_own_name(script):
    # in a delta pass a changed item is put again by the step itself (recopied): a differs stop is a foreign write
    steps = Steps(objects=[{'status': 'refused', 'reason': 'object_differs', 'family': 'source_objects'}],
                  runs=[_copied()])
    report = _run(script, FakeStore(timeout=30), steps)
    assert (report.get('reason'), report.get('delta_step'), report.get('delta_reason')) == (
        'delta_refused', 'objects', 'object_differs')
    assert report.get('changed') is None


def test_the_delta_pass_is_named_for_the_freeze_the_run_holds_a_resumed_one_too(script):
    earlier = 'migration-m3-earlier1'
    held = script.held_store(_m2_store(script, []), HOLDER, Lock().renew, delta=earlier)
    assert held.delta == earlier   # a run that resumes an earlier run's freeze resumes that pass's walks
    fake = FakeStore(timeout=30, freeze={'pk': 'MIGRATION#freeze', 'sk': 'freeze', 'holder': earlier})
    seen: list[str] = []
    def runs(store, *_args, **_kwargs):
        seen.append(store.delta)
        return _copied()
    script.run_step(fake.store(script), _m2_store(script, []), DryRuns(), apply=True, holder=HOLDER,
                    now=lambda: NOW, steps={'runs': runs})
    assert seen == [earlier]
    seen.clear()   # a fresh freeze: the pass is this run's own, the holder it froze under
    script.run_step(FakeStore(timeout=30).store(script), _m2_store(script, []), DryRuns(), apply=True,
                    holder=HOLDER, now=lambda: NOW, steps={'runs': runs})
    assert seen == [HOLDER]


def test_a_row_object_removed_since_m2_refuses_the_counts_check_a_recopied_one_does_not(script):
    for count, outcome in (('objects_removed', 'delta_changed'), ('objects_recopied', 'delta_unchanged')):
        moved = {'status': 'ready', 'outcome': 'copied', 'families': {
            'projects': {'read': 1, 'copied': 0, 'already': 1, 'changed': 0, count: 1}}}
        report = _run(script, FakeStore(timeout=30), Steps(projects=[moved]))
        assert report.get('reason', report.get('outcome')) == outcome


def test_a_step_that_never_ends_its_walk_stops_at_the_cap_named_and_lifts(script, monkeypatch):
    monkeypatch.setattr(script, 'MAX_STEP_RUNS', 3)
    fake = FakeStore(timeout=30)
    steps = Steps(runs=[{'status': 'ready', 'outcome': 'more_pages'}])
    report = _run(script, fake, steps)
    assert (report.get('reason'), report.get('delta_step'), report.get('delta_reason')) == (
        'delta_refused', 'runs', 'step_runs_cap')
    assert len(steps.calls) == 3
    kinds = [call[0] for call in fake.calls]
    assert kinds.index('delete_freeze') < kinds.index('release')


def test_a_step_that_raises_still_lifts_the_row_records_the_error_and_releases(script):
    fake = FakeStore(timeout=30)

    def broken(*_args, **_kwargs):
        raise RuntimeError('a fault part-way through the delta')

    with pytest.raises(RuntimeError):
        script.run_step(fake.store(script), _m2_store(script, []), DryRuns(), apply=True, holder=HOLDER,
                        now=lambda: NOW, steps={'runs': broken})
    kinds = [call[0] for call in fake.calls]
    assert kinds.index('delete_freeze') < kinds.index('release')
    assert [call[0] for call in fake.calls].count('record') == 1   # the run that raised is recorded, once


def test_a_run_that_lost_its_hold_to_another_m3_run_never_lifts_the_row_it_resumed(script):
    fake = FakeStore(timeout=30)
    store = replace(fake.store(script), still_held=lambda _holder: False)   # a second M3 run has the lock now
    report = script.run_step(store, _m2_store(script, []), DryRuns(), apply=True, holder=HOLDER, now=lambda: NOW,
                             steps=Steps(runs=[_copied()]).runs())
    assert report.get('freeze_lifted') is False
    assert not [call for call in fake.calls if call[0] == 'delete_freeze']   # the row is the other run's to lift


def test_a_refused_objects_walk_ends_the_delta_before_feedback(script):
    differs = {'status': 'refused', 'reason': 'object_differs', 'family': 'source_objects'}
    steps = Steps(objects=[differs], feedback=[{'status': 'refused', 'reason': script.m2.OBJECTS_NOT_DONE}])
    report = _run(script, FakeStore(timeout=30), steps)
    assert (report.get('delta_step'), report.get('delta_reason')) == ('objects', 'object_differs')
    assert [call[0] for call in steps.calls] == ['objects']   # feedback never asked to read a walk left unended


def test_a_refusal_after_a_change_keeps_the_change_in_the_report(script):
    removed = {'status': 'ready', 'outcome': 'copied', 'families': {'import_runs': {'read': 1, 'objects_removed': 1}}}
    steps = Steps(runs=[removed], members=[{'status': 'refused', 'reason': 'role_differs'}])
    report = _run(script, FakeStore(timeout=30), steps)
    assert (report.get('reason'), report.get('delta_step'), report.get('changed')) == (
        'delta_refused', 'members', {'runs': ['import_runs']})


def test_a_step_whose_own_run_record_failed_stops_the_delta_named(script):
    unrecorded = {**_copied(('source_runs', 0)), 'run_recorded': False}
    steps = Steps(runs=[unrecorded], members=[_copied()])
    report = _run(script, FakeStore(timeout=30), steps)
    assert (report.get('reason'), report.get('delta_step'), report.get('delta_reason')) == (
        'delta_refused', 'runs', 'step_not_recorded')
    assert [call[0] for call in steps.calls] == ['runs']


def test_m1_is_asked_once_under_the_freeze_and_every_delta_step_takes_that_answer(script):
    dry = DryRuns()
    steps = Steps(members=[{'status': 'ready', 'outcome': 'members_added'}],
                  runs=[{'status': 'ready', 'outcome': 'more_pages'}, _copied(('source_runs', 0))])
    report = _run(script, FakeStore(timeout=30), steps, dry=dry)
    assert report.get('outcome') == 'delta_unchanged'
    assert len(steps.calls) == 3   # members, runs, runs again: each read M1's answer
    assert dry.holders == [None, HOLDER]   # the opening's, before the lock; then once under the freeze, as the run


def test_a_real_copy_step_inside_the_hold_walks_again_under_the_deltas_own_name(script):
    rows = [{'pk': 'SOURCE_RUN#src_1', 'sk': 'RUN#2026-12-01', 'status': 'done'},
            {'pk': 'CIRCUIT#webscraper', 'sk': 'STATE', 'open': False}]
    for found in copy_deployment(script.m2, rows):
        m2_run = run_copy_step(script.m2, 'runs', found.store, 'migration-m2-abc123')
        assert m2_run.get('outcome') == 'copied'
        rerun = run_copy_step(script.m2, 'runs', found.store, 'migration-m2-abc123')
        # M2's walk ended: a rerun under its name walks nothing, its finished checkpoint's counts given back
        assert ((rerun.get('families') or {}).get('source_runs') or {}).get('already') == 0
        held = script.held_store(found.store, HOLDER, Lock().renew, delta=HOLDER)
        delta = run_copy_step(script.m2, 'runs', held, HOLDER)   # a fresh walk: the copy found already there
        assert (delta.get('outcome'), ((delta.get('families') or {}).get('source_runs') or {}).get('already')) == ('copied', 1)
        control = [row['sk'] for row in found.workspaces.scan()['Items'] if str(row['sk']).startswith('MIGRATION#')]
        assert any(sk.endswith('#runs#delta#' + HOLDER) for sk in control)
        assert any(sk.endswith('#runs') for sk in control)   # M2's own checkpoint kept beside it


def _run_with_a_lift_that_raises(script, fault: Exception) -> dict[str, Any]:
    def raising(_prefix):
        raise fault

    store = replace(FakeStore(timeout=30).store(script), delete_freeze=raising)
    return script.run_step(store, _m2_store(script, []), DryRuns(), apply=True, holder=HOLDER, now=lambda: NOW,
                           steps=Steps(runs=[_copied()]).runs())


def test_a_lift_whose_fault_is_no_aws_error_still_never_masks_the_works_own(script):
    report = _run_with_a_lift_that_raises(script, KeyError('holder'))
    assert (report.get('outcome'), report.get('freeze_lifted')) == ('delta_unchanged', False)


def test_an_aws_error_in_a_delta_step_is_the_runs_error_not_a_refusal(script):
    fake = FakeStore(timeout=30)
    steps = Steps(runs=[{'status': 'error', 'error_code': 'ThrottlingException'}], members=[_copied()])
    report = _run(script, fake, steps)
    assert (report.get('status'), report.get('reason'), report.get('delta_step'), report.get('delta_reason')) == (
        'error', 'delta_error', 'runs', 'ThrottlingException')
    assert [call[0] for call in steps.calls] == ['runs']
    kinds = [call[0] for call in fake.calls]
    assert kinds.index('delete_freeze') < kinds.index('release')


def test_a_table_familys_foreign_item_refuses_named_never_read_as_a_change(script):
    steps = Steps(runs=[{'status': 'refused', 'reason': 'family_differs', 'family': 'source_runs'}])
    report = _run(script, FakeStore(timeout=30), steps)
    assert (report.get('reason'), report.get('delta_step'), report.get('delta_reason')) == (
        'delta_refused', 'runs', 'family_differs')
    assert 'changed' not in report


def test_an_object_missing_already_at_m2_is_no_change_since(script):
    missing = {'status': 'ready', 'outcome': 'copied', 'families': {
        'projects': {'read': 1, 'copied': 0, 'already': 1, 'changed': 0, 'objects_missing': 1}}}
    assert _run(script, FakeStore(timeout=30), Steps(projects=[missing])).get('outcome') == 'delta_unchanged'


def test_an_unrecorded_step_keeps_its_removed_objects_in_the_report(script):
    stop = {'status': 'ready', 'outcome': 'copied', 'run_recorded': False,
            'families': {'plugins': {'read': 2, 'copied': 0, 'already': 1, 'objects_removed': 1}}}
    report = _run(script, FakeStore(timeout=30), Steps(plugins=[stop]))
    assert (report.get('reason'), report.get('delta_reason'), report.get('changed')) == (
        'delta_refused', 'step_not_recorded', {'plugins': ['plugins']})


def test_a_lift_that_raises_is_said_and_never_masks_the_works_own_outcome(script):
    from botocore.exceptions import ClientError

    report = _run_with_a_lift_that_raises(
        script, ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'DeleteItem'))
    assert (report.get('outcome'), report.get('freeze_lifted')) == ('delta_unchanged', False)
