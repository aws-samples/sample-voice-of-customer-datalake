"""``scripts/workspaces/migrate_cutover.py`` after a close whose answer is lost (7.525.00, 7.505.00's carry): the
report says exactly what the close's read-back saw (``opening_freeze_state``: ``gone``, ``standing`` or ``unread``),
and the run reports the lift by its own read of the freeze row at its end, whatever the read-back saw: a close that
landed after the read-back is reported lifted, one that never landed keeps the freeze."""
from __future__ import annotations

from dataclasses import replace

from shared.test.test_migrate_cutover_close import ClosingStore, _close_calls, _closed
from shared.test.test_migrate_cutover_mark import VERIFIED, _run, _verified
from shared.test.test_migrate_cutover_run import run_script  # noqa: F401  (run_script: a fixture, taken by name)


def _landing_after_the_read_back(fake):
    """The freeze row's read: standing until the close's write is sent and its read-back has read it once; then the
    close's own transaction is taken to have landed late (the row gone for every later read)."""
    state = {'read_back': False}

    def read():
        if _close_calls(fake) and not state['read_back']:
            state['read_back'] = True
            standing = fake.freeze
            fake.freeze = None   # landed just after the read-back read it
            return standing
        return fake.freeze
    return read


def test_a_close_that_landed_after_its_read_back_is_reported_lifted_its_read_back_said_as_seen(script):
    fake = ClosingStore(timeout=30, lost='not_landed')
    report = _closed(script, fake, store=replace(fake.store(script), freeze_row=_landing_after_the_read_back(fake)))
    assert report['opening_freeze_state'] == 'standing'   # what the read-back saw, exactly
    assert (report.get('freeze_lifted'), 'freeze_kept' in report) == (True, False)   # the run's own end read: gone


def test_a_read_back_that_saw_the_row_gone_says_so(script):
    fake = ClosingStore(timeout=30, lost='landed')
    report = _closed(script, fake)
    assert (report['opening_freeze_state'], report.get('freeze_lifted')) == ('gone', True)


def test_an_injected_steps_reason_reaches_the_runs_report_and_record(script):
    """7.525.00 (the validate's commit review): why the opening's counters or last check stopped, kept as a code."""
    fake = ClosingStore(timeout=30)

    def opening(_held, _holder: str, _default: str, _freeze_holder: str) -> dict[str, object]:
        return {'status': 'refused', 'reason': 'last_check_refused', 'stopped_at': 'last_check',
                'freeze_lifted': False, 'step_reason': 'digests_differ'}

    report = _run(script, fake, verify=_verified(VERIFIED), opening=opening)
    assert (report['opening_reason'], report['opening_step_reason']) == ('last_check_refused', 'digests_differ')
    assert 'opening_step_reason' in script.RUN_FIELDS


def test_a_read_back_that_saw_the_row_standing_keeps_the_freeze_and_says_so(script):
    fake = ClosingStore(timeout=30, lost='not_landed')
    report = _closed(script, fake)
    assert (report['opening_freeze_state'], report.get('freeze_lifted'), report.get('freeze_kept')) == (
        'standing', False, 'marked')
