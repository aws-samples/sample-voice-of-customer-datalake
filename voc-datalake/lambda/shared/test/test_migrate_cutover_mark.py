"""``scripts/workspaces/migrate_cutover.py`` (M3-4 part 2, the mark, step 4): ``run_step`` writes the mark only after
a verify that is ready (none yet: M3-3b's), with an opening to follow it inside the same hold (none yet: M3-4's routes
and M3-5's open), through the store's one transaction; once a mark exists the freeze row is never lifted (a run
refused on ``marked`` included), so writes never open with no routes."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from shared.test.test_migrate_cutover_run import (  # noqa: F401  (run_script: a fixture, taken by name)
    HOLDER,
    NOW,
    Steps,
    _copied,
    _m2_store,
    run_script,
)
from shared.test.test_migrate_cutover_script import FREEZE_ROW, OURS, DryRuns, FakeStore

VERIFIED = {'status': 'ready', 'summary': {'families': 3, 'digest': 'a' * 16}}
OPENED = {'status': 'ready', 'outcome': 'opened'}


class MarkingStore(FakeStore):
    """The cut-over's store with the mark's writer: each write recorded; written, the mark is there (``refusal``:
    the transaction's own refusal instead)."""

    def __init__(self, *, refusal: str | None = None, **given: Any):
        super().__init__(meta={'status': 'migrating', 'created_by': 'migration'}, **given)
        self.refusal, self.written = refusal, []

    def put_freeze(self, row) -> bool:
        put = super().put_freeze(row)
        if put:
            self.freeze = dict(row)   # the row stands, as the store's own read then finds it
        return put

    def write_mark(self, row, freeze_holder: str) -> str | None:
        self.calls.append(('write_mark', freeze_holder))
        if self.refusal is None:
            self.written.append(dict(row))
            self.mark = dict(row)
        return self.refusal

    def store(self, script):
        return replace(super().store(script), write_mark=self.write_mark)


def _verified(answer: dict[str, Any]):
    """A verify answering ``answer``, given default's id (the run's workspace)."""
    return lambda _held, _holder, default: answer if default == OURS else {'status': 'refused', 'reason': 'not_ours'}


def _run(script, fake, *, verify=None, opening=None, store=None, dry=None):
    steps = Steps(runs=[_copied(('source_runs', 0))])
    return script.run_step(store or fake.store(script), _m2_store(script, []), dry or DryRuns(), apply=True,
                           holder=HOLDER, now=lambda: NOW, steps=steps.runs(), verify=verify, opening=opening)


def _opening(fake, answer: dict[str, Any] = OPENED):
    def run(held, holder: str, default: str, freeze_holder: str) -> dict[str, Any]:
        fake.calls.append(('opening', holder, fake.mark is not None, default, freeze_holder))
        held.take_lock(holder)   # inside the run's hold: a renewal, as the delta's steps
        return answer
    return run


def _kinds(fake) -> list[str]:
    return [call[0] for call in fake.calls]


def test_a_verified_run_writes_the_mark_inside_its_hold_opens_and_keeps_the_freeze(script):
    fake = MarkingStore(timeout=30)
    report = _run(script, fake, verify=_verified(VERIFIED), opening=_opening(fake))
    assert (report.get('status'), report.get('outcome')) == ('ready', 'mark_written')
    assert report.get('opening') == {'status': 'ready', 'freeze_lifted': False}   # what the report keeps of it
    [row] = fake.written
    assert (row['migrated_to'], row['holder'], row['summary']) == (OURS, HOLDER, VERIFIED['summary'])
    assert ('write_mark', HOLDER) in fake.calls   # the freeze this run put
    assert ('opening', HOLDER, True, OURS, HOLDER) in fake.calls   # after the mark, same holder, default and freeze
    kinds = _kinds(fake)
    assert 'delete_freeze' not in kinds   # the freeze stands: the opening lifts it, or the rollback
    assert kinds.index('put_freeze') < kinds.index('write_mark') < kinds.index('opening') < kinds.index('release')
    assert (report.get('freeze_lifted'), report.get('freeze_kept')) == (False, 'marked')


def _closing(fake, *, lifts: bool, loses_the_hold: bool = False):
    """An opening whose close answers ready, ``freeze_lifted: true``: lifting the row (``lifts``) or not, and losing
    the run's hold on its way out (``loses_the_hold``)."""
    def run(held, holder: str, _default: str, _freeze_holder: str) -> dict[str, Any]:
        held.take_lock(holder)
        if lifts:
            fake.freeze = None
        if loses_the_hold:
            fake.lock_held = True
        return {'status': 'ready', 'outcome': 'opened', 'freeze_lifted': True}
    return run


def test_an_opening_that_lifted_the_freeze_is_reported_lifted(script):
    fake = MarkingStore(timeout=30)
    report = _run(script, fake, verify=_verified(VERIFIED), opening=_closing(fake, lifts=True))
    assert report.get('freeze_lifted') is True
    assert 'freeze_kept' not in report


def test_an_openings_word_over_a_standing_row_is_never_reported_lifted(script):
    fake = MarkingStore(timeout=30)
    report = _run(script, fake, verify=_verified(VERIFIED), opening=_closing(fake, lifts=False))
    assert (report.get('freeze_lifted'), report.get('freeze_kept')) == (False, 'marked')


def test_a_hold_lost_after_the_mark_still_says_marked(script):
    fake = MarkingStore(timeout=30)
    report = _run(script, fake, verify=_verified(VERIFIED), opening=_closing(fake, lifts=False, loses_the_hold=True))
    assert (report.get('freeze_lifted'), report.get('freeze_kept')) == (False, 'marked')


def test_a_seams_reason_that_is_no_code_is_kept_as_unnamed(script):
    fake = MarkingStore(timeout=30)
    report = _run(script, fake, verify=_verified({'status': 'refused', 'reason': 'jane@example.com did this'}),
                  opening=_opening(fake))
    assert report.get('verify_reason') == 'unnamed'   # never a message in the run's record


class MarkLandsBeforeTheDelete(MarkingStore):
    """A mark whose transaction lands between a read of the mark and the freeze's delete, which its own check of the
    mark then refuses."""

    def delete_freeze(self, holder_prefix: str) -> bool:
        self.mark = {'migrated_to': OURS}
        self.delete_ok = False
        return super().delete_freeze(holder_prefix)


def test_a_delete_refused_by_a_mark_that_landed_after_the_read_is_kept_as_marked(script):
    fake = MarkLandsBeforeTheDelete(timeout=30)
    report = _run(script, fake, verify=_verified({'status': 'refused', 'reason': 'digests_differ'}),
                  opening=_opening(fake))
    assert (report.get('freeze_lifted'), report.get('freeze_kept')) == (False, 'marked')


def test_an_unfreeze_refused_by_a_mark_that_landed_after_its_read_says_marked(script):
    fake = MarkLandsBeforeTheDelete(timeout=30, freeze=FREEZE_ROW)
    report = script.unfreeze_step(fake.store(script), apply=True, holder=HOLDER, now=lambda: NOW)
    assert report.get('reason') == 'marked'


def test_a_verify_with_no_opening_is_refused_before_anything_is_read(script):
    fake = MarkingStore(timeout=30)
    reads: list[str] = []

    def counted(name: str, read):
        return lambda *given: (reads.append(name), read(*given))[1]

    base = fake.store(script)
    store = replace(base, mark_row=counted('mark', base.mark_row), freeze_row=counted('freeze', base.freeze_row),
                    meta=counted('meta', base.meta), default_holder=counted('default', base.default_holder),
                    longest_timeout=counted('timeout', base.longest_timeout))
    dry = DryRuns()
    report = _run(script, fake, verify=_verified(VERIFIED), store=store, dry=dry)
    assert report.get('reason') == 'opening_not_built'
    assert (fake.calls, reads, dry.holders) == ([], [], [])   # no write, no read, no M1: refused first


def test_an_opening_that_stops_is_named_and_keeps_the_freeze(script):
    fake = MarkingStore(timeout=30)
    stopped = {'status': 'stopped', 'reason': 'lock_lost', 'stopped_at': 'turn-agents-on'}
    report = _run(script, fake, verify=_verified(VERIFIED), opening=_opening(fake, stopped))
    assert (report.get('status'), report.get('reason'), report.get('opening')) == ('refused', 'opening_stopped',
                                                                                 {**stopped, 'freeze_lifted': False})
    assert 'delete_freeze' not in _kinds(fake)


def test_the_report_keeps_only_the_openings_codes(script):
    fake = MarkingStore(timeout=30)
    noisy = {'status': 'stopped', 'reason': 'lock_lost', 'stopped_at': 'jane@example.com wrote here',
             'detail': 'a message the opening carried', 'rows': [{'pk': 'WS#x'}]}
    report = _run(script, fake, verify=_verified(VERIFIED), opening=_opening(fake, noisy))
    assert report.get('opening') == {'status': 'stopped', 'reason': 'lock_lost', 'stopped_at': 'unnamed',
                                     'freeze_lifted': False}
    assert report.get('opening_stopped_at') == 'unnamed'   # never free text in the run's record


def test_a_resumed_freeze_is_marked_under_its_own_holder(script):
    fake = MarkingStore(timeout=30, freeze=FREEZE_ROW)
    assert _run(script, fake, verify=_verified(VERIFIED), opening=_opening(fake)).get('outcome') == 'mark_written'
    assert ('write_mark', FREEZE_ROW['holder']) in fake.calls


def test_without_a_verify_the_run_writes_no_mark_and_lifts_as_before(script):
    fake = MarkingStore(timeout=30)
    assert _run(script, fake).get('outcome') == 'delta_unchanged'
    assert 'write_mark' not in _kinds(fake)
    assert 'delete_freeze' in _kinds(fake)


def test_a_verify_that_refuses_writes_no_mark_and_lifts(script):
    fake = MarkingStore(timeout=30)
    report = _run(script, fake, verify=_verified({'status': 'refused', 'reason': 'digests_differ'}),
                  opening=_opening(fake))
    assert (report.get('reason'), report.get('verify_reason')) == ('verify_refused', 'digests_differ')
    assert 'write_mark' not in _kinds(fake)
    assert 'opening' not in _kinds(fake)
    assert 'delete_freeze' in _kinds(fake)


def test_a_verify_that_errs_is_the_runs_error_its_code_kept(script):
    fake = MarkingStore(timeout=30)
    report = _run(script, fake, verify=_verified({'status': 'error', 'error_code': 'ThrottlingException'}),
                  opening=_opening(fake))
    assert (report.get('status'), report.get('reason')) == ('error', 'verify_refused')
    assert report.get('verify_reason') == 'ThrottlingException'


def test_a_verify_that_stops_names_its_part_in_the_report_and_the_record(script):
    refused = {'status': 'refused', 'reason': 'lock_lost', 'verify_step': 'members'}
    report = _run(script, MarkingStore(timeout=30), verify=_verified(refused), opening=_opening(MarkingStore(timeout=30)))
    row = script.m2.run_record(HOLDER, report, '7.476.0', NOW.isoformat(), script.RUN_FIELDS)

    assert (report.get('verify_reason'), report.get('verify_step'), row.get('verify_step')) == (
        'lock_lost', 'members', 'members')


def test_an_opening_stopped_by_a_last_check_part_names_it_in_the_report_and_the_record(script):
    stopped = {'status': 'refused', 'reason': 'last_check_refused', 'stopped_at': 'last-check',
               'step_reason': 'lock_lost', 'step_part': 'tokens', 'freeze_lifted': False}
    report = _run(script, MarkingStore(timeout=30), verify=_verified(VERIFIED), opening=lambda *_given: stopped)
    row = script.m2.run_record(HOLDER, report, '7.476.0', NOW.isoformat(), script.RUN_FIELDS)

    assert (report.get('opening_step_part'), row.get('opening_step_part')) == ('tokens', 'tokens')


def test_the_verify_runs_in_the_hold_given_the_held_store(script):
    fake = MarkingStore(timeout=30)
    renewed_by_the_verify: list[int] = []

    def verify(held, holder: str, default: str) -> dict[str, Any]:
        assert default == OURS   # default's id, the freeze's workspace
        before = _kinds(fake).count('renew')
        held.take_lock(holder)   # a read-back's page: renews M3's hold, takes nothing
        renewed_by_the_verify.append(_kinds(fake).count('renew') - before)
        return VERIFIED

    _run(script, fake, verify=verify, opening=_opening(fake))
    assert renewed_by_the_verify == [1]
    assert _kinds(fake).count('take') == 1   # the run's own take only


def test_a_ready_verify_with_no_summary_writes_no_mark(script):
    fake = MarkingStore(timeout=30)
    report = _run(script, fake, verify=_verified({'status': 'ready'}), opening=_opening(fake))
    assert report.get('reason') == 'summary_invalid'
    assert 'write_mark' not in _kinds(fake)
    assert 'delete_freeze' in _kinds(fake)


def test_a_mark_the_transaction_refuses_is_named_and_the_freeze_lifted(script):
    fake = MarkingStore(timeout=30, refusal='lock_lost')
    report = _run(script, fake, verify=_verified(VERIFIED), opening=_opening(fake))
    assert (report.get('status'), report.get('reason')) == ('refused', 'lock_lost')
    assert 'opening' not in _kinds(fake)
    assert 'delete_freeze' in _kinds(fake)   # no mark was written: nothing holds the freeze


def test_a_store_with_no_mark_writer_refuses_named(script):
    fake = FakeStore(timeout=30)
    assert _run(script, fake, verify=_verified(VERIFIED), opening=_opening(fake)).get('reason') == 'mark_not_wired'


def _mark_held(script, fake, shown: dict[str, Any]):
    return script.mark_held(fake.store(script), script.m2.Reporter('run', True, lambda: NOW), HOLDER, shown,
                            VERIFIED['summary'], lambda: NOW)


def test_a_default_no_longer_migrating_is_never_marked(script):
    fake = MarkingStore(timeout=30)
    fake.meta = {'status': 'active', 'created_by': 'migration'}
    assert _mark_held(script, fake, {'workspace_id': OURS, 'freeze_holder': HOLDER}).get('reason') == \
        'default_not_migrating'
    assert 'write_mark' not in _kinds(fake)


def test_a_default_that_is_no_workspace_id_is_never_marked(script):
    fake = MarkingStore(timeout=30)
    assert _mark_held(script, fake, {'workspace_id': 'not-a-workspace', 'freeze_holder': HOLDER}).get('reason') == \
        'default_not_a_workspace'   # 7.496.00: its own name
    assert 'write_mark' not in _kinds(fake)


def test_the_mark_step_reads_the_mark_again_and_never_writes_a_second(script):
    fake = MarkingStore(timeout=30)
    fake.mark = {'migrated_to': OURS}
    assert _mark_held(script, fake, {'workspace_id': OURS, 'freeze_holder': HOLDER}).get('reason') == 'marked'
    assert 'write_mark' not in _kinds(fake)


def test_a_run_refused_on_a_mark_inside_its_hold_never_lifts_the_freeze(script):
    fake = MarkingStore(timeout=30, freeze=FREEZE_ROW)

    def mark_lands_after_the_opening(own: str | None = None):
        if own is None:   # freeze_opening's M1, after its read of the mark: another run marks meanwhile
            fake.mark = {'migrated_to': OURS}
        return DryRuns()(own)

    report = _run(script, fake, verify=_verified(VERIFIED), opening=_opening(fake), dry=mark_lands_after_the_opening)
    assert report.get('reason') == 'marked'   # freeze_held's read, inside the hold
    assert 'take' in _kinds(fake)
    assert 'delete_freeze' not in _kinds(fake)
    assert report.get('freeze_kept') == 'marked'


def test_a_lift_after_a_mark_landed_mid_run_keeps_the_freeze(script):
    fake = MarkingStore(timeout=30)

    def marked_meanwhile(_held, _holder, _default) -> dict[str, Any]:
        fake.mark = {'migrated_to': OURS}
        return {'status': 'refused', 'reason': 'digests_differ'}

    report = _run(script, fake, verify=marked_meanwhile, opening=_opening(fake))
    assert report.get('freeze_lifted') is False
    assert 'delete_freeze' not in _kinds(fake)


def test_the_runs_record_keeps_when_it_marked_why_a_verify_refused_and_why_the_freeze_stayed(script):
    fake = MarkingStore(timeout=30)
    marked = _run(script, fake, verify=_verified(VERIFIED), opening=_opening(fake))
    row = script.m2.run_record(HOLDER, marked, '7.476.0', NOW.isoformat(), script.RUN_FIELDS)
    assert (row.get('outcome'), row.get('marked_at'), row.get('freeze_kept')) == ('mark_written', NOW.isoformat(),
                                                                                 'marked')
    assert 'summary' not in row   # the summary is the mark's
    assert 'opening' not in row   # the opening's whole report is its own; its stop is named below
    refused = _run(script, MarkingStore(timeout=30), opening=_opening(fake),
                   verify=_verified({'status': 'refused', 'reason': 'digests_differ'}))
    row = script.m2.run_record(HOLDER, refused, '7.476.0', NOW.isoformat(), script.RUN_FIELDS)
    assert (row['reason'], row['verify_reason']) == ('verify_refused', 'digests_differ')
    fake = MarkingStore(timeout=30)
    stopped = _run(script, fake, verify=_verified(VERIFIED), opening=_opening(
        fake, {'status': 'stopped', 'reason': 'lock_lost', 'stopped_at': 'turn-agents-on'}))
    row = script.m2.run_record(HOLDER, stopped, '7.476.0', NOW.isoformat(), script.RUN_FIELDS)
    assert (row['reason'], row['opening_reason'], row['opening_stopped_at']) == ('opening_stopped', 'lock_lost',
                                                                                'turn-agents-on')


def test_a_read_that_fails_before_the_mark_is_sent_lifts_as_any_fault(script):
    fake = MarkingStore(timeout=30)
    store = fake.store(script)
    reads = {'n': 0}

    def mark_row():   # freeze_opening's and freeze_held's reads answer; the third, mark_held's, fails; later ones answer
        reads['n'] += 1
        if reads['n'] == 3:
            raise TimeoutError('the read did not answer')

    verified: list[int] = []

    def verify(_held, _holder, _default):
        verified.append(reads['n'])   # the reads so far when the verify runs: the raise is after it, in mark_held
        return VERIFIED

    with pytest.raises(TimeoutError):
        _run(script, fake, verify=verify, opening=_opening(fake), store=replace(store, mark_row=mark_row))
    assert verified == [2]   # freeze_opening's and freeze_held's reads came first; the third, failing, is mark_held's
    assert 'write_mark' not in _kinds(fake)
    assert 'delete_freeze' in _kinds(fake)   # nothing sent, so not "unanswered": the freeze lifted as on any fault
