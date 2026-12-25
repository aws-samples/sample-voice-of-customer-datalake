"""``scripts/workspaces/migrate_cutover.py``, slice M3-1's review round: the paths test_migrate_cutover_script.py does
not walk (that file's tests hold accepted verdicts, so these live beside it and reuse its fakes):

- under the freeze's lock, the mark and the row read again (an unfreeze or a mark landing between the opening checks
  and the lock);
- the unfreeze's delete losing its condition, and a mark landing under its lock;
- M1 answering an error under the freeze;
- M1's precondition 7 given the run's own holder through ``run_dry_run`` itself;
- the command line: ``freeze --apply`` refused until the cut-over runs as one process, M1's drain capped under the
  freeze, the arguments and the report's name.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable
from dataclasses import replace
from typing import Any

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.repo_paths import repo_root
from shared.test.test_migrate_cutover_script import FREEZE_ROW, HOLDER, NOW, OURS, READY, DryRuns, FakeStore
from shared.test.test_migrate_default_script import VERSION, _readers

MARK = {'migrated_to': OURS}


@pytest.fixture(scope='module', name='script')
def cutover_script():
    yield from loaded_script('migrate_cutover', repo_root() / 'scripts' / 'workspaces' / 'migrate_cutover.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover'))


def _answers(*answers: Any) -> Callable[[], Any]:
    """A reader answering in turn (the last answer repeats)."""
    left = list(answers)
    return lambda: left.pop(0) if len(left) > 1 else left[0]


def _store(script, fake: FakeStore, **reads: Iterable[Any]):
    """``fake``'s store with some readers answering in turn (``mark_row``, ``freeze_row``)."""
    return replace(fake.store(script), **{name: _answers(*values) for name, values in reads.items()})


def _freeze(script, store, dry_runs=None, *, apply=True):
    return script.freeze_step(store, dry_runs or DryRuns(), apply=apply, holder=HOLDER, now=lambda: NOW)


def _calls(fake: FakeStore, kind: str) -> list[tuple[Any, ...]]:
    return [call for call in fake.calls if call[0] == kind]


# ── under the freeze's lock: the mark and the row read again ─────────────────

def test_a_row_an_unfreeze_lifted_before_the_lock_is_put_again(script):
    fake = FakeStore()
    report = _freeze(script, _store(script, fake, freeze_row=(FREEZE_ROW, None)))
    assert (report['outcome'], report['resumed'], report['freeze_holder']) == ('frozen', False, HOLDER)
    assert len(_calls(fake, 'put_freeze')) == 1


def test_a_mark_set_before_the_lock_refuses_and_puts_no_row(script):
    fake = FakeStore()
    report = _freeze(script, _store(script, fake, mark_row=(None, MARK)))
    assert (report['status'], report['reason']) == ('refused', 'marked')
    assert _calls(fake, 'put_freeze') == []
    assert fake.calls[-1][0] == 'release'


def test_a_foreign_row_found_under_the_lock_refuses(script):
    fake = FakeStore()
    report = _freeze(script, _store(script, fake, freeze_row=(None, {**FREEZE_ROW, 'holder': 'someone-else'})))
    assert report['reason'] == 'freeze_foreign'
    assert _calls(fake, 'put_freeze') == []


def test_m1_answering_an_error_under_the_freeze_is_the_steps_error_the_freeze_kept(script):
    fake = FakeStore()
    report = _freeze(script, fake.store(script), DryRuns(READY, {'status': 'error', 'error_code': 'ThrottlingException'}))
    assert (report['status'], report['error_code'], report['under_freeze']['status']) == (
        'error', 'ThrottlingException', 'error')
    kinds = [call[0] for call in fake.calls]
    assert kinds.index('delete_freeze') < kinds.index('release')   # (the name's "kept" is 7.431.00's: now lifted)
    assert fake.calls[-1][0] == 'release'


# ── unfreeze ─────────────────────────────────────────────────────────────────

def _unfreeze(script, store, *, apply=True):
    return script.unfreeze_step(store, apply=apply, holder=HOLDER, now=lambda: NOW)


def test_an_unfreeze_whose_delete_loses_its_condition_refuses_under_the_lock(script):
    fake = FakeStore(freeze=FREEZE_ROW, delete_ok=False)
    report = _unfreeze(script, fake.store(script))
    assert (report['status'], report['reason']) == ('refused', 'freeze_foreign')
    assert ('record', HOLDER, 'freeze_foreign') in fake.calls
    assert fake.calls[-1][0] == 'release'


def test_a_mark_set_before_the_unfreezes_lock_keeps_the_freeze(script):
    fake = FakeStore(freeze=FREEZE_ROW)
    report = _unfreeze(script, _store(script, fake, mark_row=(None, MARK)))
    assert (report['status'], report['reason']) == ('refused', 'marked')
    assert _calls(fake, 'delete_freeze') == []


# ── M1's precondition 7 through run_dry_run ──────────────────────────────────

def test_run_dry_run_gives_its_own_lock_holder_to_precondition_7(script):
    m1 = script.m1
    readers = _readers(m1, lock_holder=lambda: HOLDER)

    def lock_check(**own: Any) -> dict[str, Any]:
        report = m1.run_dry_run(readers, version=VERSION, clean=True, not_yet=[], now=lambda: NOW, **own)
        return next(check for check in report['checks'] if check['name'] == 'migration_lock')

    assert lock_check(own_lock_holder=HOLDER)['passed'] is True
    assert lock_check()['passed'] is False
    assert lock_check(own_lock_holder='migration-m3-another')['passed'] is False


# ── the command line ─────────────────────────────────────────────────────────

def test_the_command_line_refuses_freeze_apply_reading_and_writing_nothing_of_the_store(script):
    fake = FakeStore()
    dry = DryRuns()
    report = script.cli_step('freeze', fake.store(script), dry, apply=True, holder=HOLDER, now=lambda: NOW)
    assert (report['status'], report['reason'], report['step']) == ('refused', 'freeze_runs_with_the_cut_over',
                                                                     'freeze')
    assert fake.calls == []
    assert dry.holders == []


def test_the_command_line_runs_the_freezes_dry_run_and_the_unfreeze(script):
    report = script.cli_step('freeze', FakeStore().store(script), DryRuns(), apply=False, holder=HOLDER,
                             now=lambda: NOW)
    assert report['outcome'] == 'would_freeze'
    fake = FakeStore(freeze=FREEZE_ROW)
    report = script.cli_step('unfreeze', fake.store(script), DryRuns(), apply=True, holder=HOLDER, now=lambda: NOW)
    assert report['outcome'] == 'unfrozen'
    assert len(_calls(fake, 'delete_freeze')) == 1


def test_m1s_drain_is_capped_under_the_freeze_only(script):
    options = argparse.Namespace(wait=3600, prefix='b', region='us-west-2', max_pages=10)
    assert script.capped_options(options, None) is options
    capped = script.capped_options(options, HOLDER)
    assert capped.wait == script.UNDER_FREEZE_MAX_WAIT
    assert (capped.prefix, capped.region, capped.max_pages) == ('b', 'us-west-2', 10)
    assert script.capped_options(argparse.Namespace(wait=60), HOLDER).wait == 60
    assert script.UNDER_FREEZE_MAX_WAIT * 2 <= 3600   # well under the lock's hour


def test_the_arguments_and_the_reports_name_are_m3s(script):
    options = script.parse_args(['freeze', '--prefix', 'b'])
    assert (options.step, options.apply, options.prefix) == ('freeze', False, 'b')
    assert script.parse_args(['unfreeze', '--apply']).apply is True
    path = script.m2.report_path({'step': 'freeze', 'checked_at': NOW.isoformat()}, None, name=script.REPORT_NAME)
    assert path.name.startswith('migrate-cutover-m3-freeze-')
