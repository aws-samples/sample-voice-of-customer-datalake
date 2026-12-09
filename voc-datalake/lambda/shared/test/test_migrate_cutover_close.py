"""``scripts/workspaces/migrate_cutover.py`` ``close_held`` (M3-5, step 7's close), through ``run_step``'s opening:
default's name for its listing row's key first, then the last check of the deployment's side, then the store's one
transaction (scripts/workspaces/migrate_close.py). Ready, the run reports the freeze lifted; stopped, named (a default
that is no workspace id or has no name, the last check not ready, the transaction's refusal, a store with no writer),
nothing is written and the freeze stays under the mark; with no answer, the freeze as it is read back, or unread."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from botocore.exceptions import ClientError

from shared.test.test_migrate_cutover_mark import VERIFIED, MarkingStore, _run, _verified
from shared.test.test_migrate_cutover_run import (  # noqa: F401  (run_script: a fixture, taken by name)
    HOLDER,
    _m2_store,
    run_script,
)
from shared.test.test_migrate_cutover_script import OURS

READY = {'status': 'ready'}


class ClosingStore(MarkingStore):
    """The cut-over's store with the mark's and the close's writers and default's name: written, the close lifts the
    freeze row (``close_refusal``: the transaction's own refusal instead; ``lost``: the transaction raises with no
    answer, ``'landed'`` having lifted the row first or ``'not_landed'`` not)."""

    def __init__(self, *, close_refusal: str | None = None, name: str | None = 'Default', lost: str | None = None,
                 **given: Any):
        super().__init__(**given)
        self.close_refusal, self.name, self.lost = close_refusal, name, lost

    def write_close(self, default: str, listing, freeze_holder: str, holder: str) -> str | None:
        self.calls.append(('write_close', default, dict(listing), freeze_holder, holder))
        if self.lost is not None:
            if self.lost == 'landed':
                self.freeze = None
            raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'no answer'}}, 'TransactWriteItems')
        if self.close_refusal is None:
            self.freeze = None   # the row lifted in the close's transaction
        return self.close_refusal

    def store(self, script):
        return replace(super().store(script), write_close=self.write_close, listing_name=lambda _ws: self.name)


def _closing(script, store, last_check):
    """The opening as M3-5 ends it: (the routes, the counters and ``open_writes`` come before, not built here) the
    close, given the run's own held store and holder."""
    def opening(held, holder: str, default: str, freeze_holder: str) -> dict[str, Any]:
        return script.close_held(store, held, holder, default, freeze_holder, last_check=last_check)
    return opening


def _closed(script, fake, last_check=lambda _held, _holder: READY, store=None):
    store = store or fake.store(script)
    return _run(script, fake, verify=_verified(VERIFIED), opening=_closing(script, store, last_check), store=store)


def _close_calls(fake) -> list[tuple[Any, ...]]:
    return [call for call in fake.calls if call[0] == 'write_close']


def test_a_ready_close_lifts_the_freeze_in_its_transaction_and_the_run_reports_writes_open(script):
    fake = ClosingStore(timeout=30)
    report = _closed(script, fake)
    assert (report['status'], report.get('freeze_lifted'), report['opening']) == (
        'ready', True, {'status': 'ready', 'freeze_lifted': True})
    assert 'freeze_kept' not in report
    (_kind, default, listing, freeze_holder, holder), = _close_calls(fake)
    # default's listing row by its name and id; the freeze row this run holds; the run's own holder
    assert (default, listing, holder) == (OURS, {'pk': 'WORKSPACES', 'sk': f'default#{OURS}'}, HOLDER)
    assert freeze_holder == report['freeze_holder']
    kinds = [call[0] for call in fake.calls]
    assert kinds.index('write_mark') < kinds.index('write_close')   # the close after the mark, in the one hold


def test_the_last_check_runs_before_the_write_given_the_runs_held_store_and_holder(script):
    fake, seen = ClosingStore(timeout=30), []

    def last_check(held, holder: str) -> dict[str, Any]:
        seen.append((holder, len(_close_calls(fake))))
        held.take_lock(holder)   # inside the run's hold: a renewal, as the delta's steps
        return READY

    _closed(script, fake, last_check)
    assert seen == [(HOLDER, 0)]   # before the close's write


def test_a_last_check_that_finds_a_difference_stops_the_opening_and_keeps_the_freeze(script):
    fake = ClosingStore(timeout=30)
    report = _closed(script, fake, lambda _held, _holder: {'status': 'refused', 'reason': 'digests_differ'})
    assert (report['status'], report['reason']) == ('refused', 'opening_stopped')
    assert (report['opening_reason'], report['opening_stopped_at']) == ('last_check_refused', 'last_check')
    assert (report.get('freeze_lifted'), report.get('freeze_kept')) == (False, 'marked')
    assert _close_calls(fake) == []   # nothing of the close written


def test_a_last_check_that_errs_is_the_runs_error(script):
    fake = ClosingStore(timeout=30)
    report = _closed(script, fake, lambda _held, _holder: {'status': 'error', 'error_code': 'ThrottlingException'})
    assert (report['status'], report['opening_stopped_at']) == ('error', 'last_check')
    assert _close_calls(fake) == []


def test_a_close_the_transaction_refuses_is_named_and_keeps_the_freeze(script):
    fake = ClosingStore(timeout=30, close_refusal='lock_lost')
    report = _closed(script, fake)
    assert (report['reason'], report['opening_reason'], report['opening_stopped_at']) == (
        'opening_stopped', 'lock_lost', 'close')
    assert (report.get('freeze_lifted'), report.get('freeze_kept')) == (False, 'marked')


def test_a_default_with_no_name_is_never_closed_nor_checked(script):
    fake, checked = ClosingStore(timeout=30, name=None), []
    report = _closed(script, fake, lambda _held, _holder: (checked.append(True), READY)[1])
    assert (report['opening_reason'], report['opening_stopped_at']) == ('default_name_unread', 'close')
    assert (_close_calls(fake), checked) == ([], [])   # read before the expensive last check: it stops early


def test_a_close_that_landed_with_no_answer_reports_writes_open_never_a_bare_error(script):
    fake = ClosingStore(timeout=30, lost='landed')
    report = _closed(script, fake)
    assert (report['status'], report['opening_reason'], report['opening_stopped_at']) == (
        'error', 'close_unanswered', 'close')
    assert report.get('freeze_lifted') is True   # the freeze row read again: gone, so writes are open
    assert 'freeze_kept' not in report


def test_a_close_with_no_answer_that_did_not_land_keeps_the_freeze(script):
    fake = ClosingStore(timeout=30, lost='not_landed')
    report = _closed(script, fake)
    assert (report['status'], report['opening_reason']) == ('error', 'close_unanswered')
    assert (report.get('freeze_lifted'), report.get('freeze_kept')) == (False, 'marked')


def test_a_store_with_no_close_writer_refuses_named(script):
    fake = ClosingStore(timeout=30)
    unwired = replace(fake.store(script), write_close=script.Store.write_close)
    report = _closed(script, fake, store=unwired)
    assert (report['opening_reason'], report.get('freeze_kept')) == ('close_not_wired', 'marked')


def test_a_read_back_that_fails_too_still_answers_the_close_unanswered(script):
    fake = ClosingStore(lost='not_landed')

    def unreadable():
        raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'no answer'}}, 'GetItem')

    store = replace(fake.store(script), freeze_row=unreadable)
    answer = script.close_held(store, _m2_store(script, []), HOLDER, OURS, 'migration-m3-run1',
                               last_check=lambda _held, _holder: READY)
    # never raises over it; whether writes opened is unknown, said so, never read as the freeze standing
    assert (answer['reason'], answer['freeze_lifted'], answer['freeze_state']) == ('close_unanswered', False, 'unread')


def test_an_unread_freeze_after_a_lost_close_is_kept_in_the_runs_report(script):
    """The close's read-back fails; ``lifted``'s own read after it finds the row standing."""
    fake = ClosingStore(timeout=30, lost='not_landed')
    report = _closed(script, fake, store=replace(fake.store(script), freeze_row=_failing_after_close(fake)))
    assert report['opening'].get('freeze_state') == 'unread'   # kept in the report, a code
    assert report.get('freeze_kept') == 'marked'


def test_a_landed_close_whose_read_back_failed_is_reported_lifted_by_the_runs_own_read(script):
    """The validate's commit review: the close landed with no answer, its read-back failed; ``lifted``'s own read finds
    the row gone under the mark, which only the close deletes: writes are open, and the record keeps the unread state."""
    fake = ClosingStore(timeout=30, lost='landed')
    report = _closed(script, fake, store=replace(fake.store(script), freeze_row=_failing_after_close(fake)))
    assert (report.get('freeze_lifted'), report.get('opening_freeze_state')) == (True, 'unread')
    assert 'freeze_kept' not in report
    assert 'opening_freeze_state' in script.RUN_FIELDS   # kept in the run's stored record


def test_a_name_read_that_fails_is_the_runs_error_named(script):
    fake = ClosingStore()

    def unreadable(_ws):
        raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow'}}, 'GetItem')

    answer = script.close_held(replace(fake.store(script), listing_name=unreadable), _m2_store(script, []), HOLDER,
                               OURS, 'migration-m3-run1', last_check=lambda _held, _holder: READY)
    assert (answer['status'], answer['reason'], answer['error_code']) == ('error', 'default_name_unread',
                                                                         'ThrottlingException')
    assert _close_calls(fake) == []


def _failing_after_close(fake):
    """The freeze row's read: it fails once, the first time after the close's write was sent (its read-back)."""
    state = {'failed': False}

    def read():
        sent = any(call[0] == 'write_close' for call in fake.calls)
        if sent and not state['failed']:
            state['failed'] = True
            raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'no answer'}}, 'GetItem')
        return fake.freeze
    return read


def test_a_default_that_is_no_workspace_id_is_named_so(script):
    fake = ClosingStore()
    answer = script.close_held(fake.store(script), _m2_store(script, []), HOLDER, 'not-a-workspace',
                               'migration-m3-run1', last_check=lambda _held, _holder: READY)
    assert (answer['reason'], answer['stopped_at']) == ('default_not_a_workspace', 'close')
    assert _close_calls(fake) == []


def test_the_close_alone_answers_the_openings_contract(script):
    fake = ClosingStore()
    answer = script.close_held(fake.store(script), _m2_store(script, []), HOLDER, OURS, 'migration-m3-run1',
                               last_check=lambda _held, _holder: READY)
    assert answer == {'status': 'ready', 'outcome': 'writes_open', 'freeze_lifted': True}
