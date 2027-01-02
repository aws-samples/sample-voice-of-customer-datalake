"""(7.603.00, precondition (j)) The freeze check on the cut-over's side: put just before a new freeze row lands (a run
that cannot put it stops before the row; a resumed row's is lifted), pushed forward from its renewals, and deleted when the freeze is lifted (never when
it is kept under a mark, the case it is for), by unfreeze, and once a hold is recorded (scripts/workspaces/
migrate_cutover.py, migrate_hold_alarm.py; the worker's check: jobs/retention/test/test_migration_freeze_check.py)."""
from __future__ import annotations

import dataclasses
import json
from datetime import timedelta
from typing import Any

import pytest

from shared.source_erasure import STALE_AFTER
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.repo_paths import repo_root
from shared.test.test_migrate_cutover_script import FREEZE_ROW, HOLDER, NOW, DryRuns, FakeStore

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_cutover.py'
DUE = (NOW + timedelta(minutes=105)).isoformat()


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_cutover', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover'))


class Checks:
    """The store's two freeze check callables, recorded."""

    def __init__(self, *, put: bool = True, delete: bool = True) -> None:
        self.put, self.delete, self.calls = put, delete, []

    def schedule(self, freeze_holder: str) -> bool:
        self.calls.append(('schedule', freeze_holder))
        return self.put

    def deleted(self, freeze_holder: str) -> bool:
        self.calls.append(('delete', freeze_holder))
        return self.delete


def _store(script, fake: FakeStore, checks: Checks) -> Any:
    return dataclasses.replace(fake.store(script), schedule_freeze_check=checks.schedule,
                               delete_freeze_check=checks.deleted)


def _freeze(script, fake: FakeStore, checks: Checks) -> dict[str, Any]:
    return script.freeze_step(_store(script, fake, checks), DryRuns(), apply=True, holder=HOLDER, now=lambda: NOW)


def test_an_applied_freeze_puts_its_check_and_deletes_it_with_the_lift(script):
    fake, checks = FakeStore(), Checks()
    answer = _freeze(script, fake, checks)
    assert (answer.get('status'), answer.get('freeze_lifted')) == ('ready', True)
    assert checks.calls == [('schedule', HOLDER), ('delete', HOLDER)]


def test_a_freeze_whose_check_cannot_be_put_stops_named_before_its_row_lands(script):
    fake, checks = FakeStore(), Checks(put=False)
    answer = _freeze(script, fake, checks)
    assert (answer.get('status'), answer.get('reason')) == ('refused', 'freeze_alarm_not_set')
    assert not any(call[0] in ('put_freeze', 'sleep') for call in fake.calls)   # no row, no wait
    resumed, left = FakeStore(freeze=FREEZE_ROW), Checks(put=False)   # a resumed row's: stopped, and lifted
    answer = _freeze(script, resumed, left)
    assert (answer.get('reason'), answer.get('freeze_lifted')) == ('freeze_alarm_not_set', True)


def test_the_check_is_put_before_a_new_row_and_deleted_when_the_put_loses(script):
    order = []
    fake, checks = FakeStore(put_ok=False, delete_ok=False), Checks()   # (another's row: never lifted here)
    store = dataclasses.replace(
        fake.store(script), schedule_freeze_check=lambda h: (order.append('schedule'), checks.schedule(h))[1],
        put_freeze=lambda row: (order.append('put'), fake.put_freeze(row))[1], delete_freeze_check=checks.deleted)
    answer = script.freeze_step(store, DryRuns(), apply=True, holder=HOLDER, now=lambda: NOW)
    assert answer.get('reason') == 'freeze_foreign'
    assert order == ['schedule', 'put']   # a kill between them leaves a check that finds no row
    assert checks.calls == [('schedule', HOLDER), ('delete', HOLDER)]   # deleted as the put lost


def test_a_resumed_freeze_puts_its_check_for_the_rows_own_holder(script):
    fake, checks = FakeStore(freeze=FREEZE_ROW), Checks()
    _freeze(script, fake, checks)
    assert checks.calls[:1] == [('schedule', FREEZE_ROW['holder'])]


def test_a_freeze_kept_under_a_mark_keeps_its_check_and_a_check_left_at_a_lift_is_said(script):
    kept = Checks()
    store = _store(script, FakeStore(mark={'migrated_to': 'ws'}, freeze=FREEZE_ROW), kept)
    answer = script.lifted(store, HOLDER, lambda: {'status': 'ready', 'freeze_holder': FREEZE_ROW['holder']})
    assert (answer.get('freeze_lifted'), answer.get('freeze_kept')) == (False, script.KEPT_MARKED)
    assert kept.calls == []   # the case the check is for
    left = Checks(delete=False)
    answer = script.lifted(_store(script, FakeStore(), left), HOLDER, lambda: {'status': 'ready'})
    assert (answer.get('freeze_lifted'), answer.get('freeze_check_left')) == (True, True)
    assert left.calls == [('delete', HOLDER)]


def test_the_openings_close_lifting_the_row_deletes_the_check_too(script):
    checks = Checks()
    store = _store(script, FakeStore(mark={'migrated_to': 'ws'}, freeze=None), checks)
    answer = script.lifted(store, HOLDER, lambda: {'status': 'ready', 'freeze_holder': FREEZE_ROW['holder'],
                                                    'opening': {'freeze_lifted': True}})
    assert answer.get('freeze_lifted') is True
    assert checks.calls == [('delete', FREEZE_ROW['holder'])]


def test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale(script):
    """Round 1's blocker: a check due before a dead run's lock goes stale reads the lock live and deletes itself."""
    stale = STALE_AFTER   # the lock's staleness (shared/migration_lock.py takes it from here)
    clock, alarm = [NOW], _Alarm()
    wiring = script.FreezeCheckWiring(lambda: alarm, lambda: clock[0])
    assert wiring.schedule(HOLDER)
    for minute in range(0, 300, 5):   # renewals every five minutes, as the freeze's wait renews
        clock[0] = NOW + timedelta(minutes=minute)
        assert wiring.push()
        assert wiring.due - clock[0] > stale
    assert stale < script.hold_alarm.FREEZE_CHECK_PUSH_WITHIN


def test_unfreeze_deletes_the_check_of_the_run_that_left_the_row(script):
    for delete in (True, False):
        checks = Checks(delete=delete)
        answer = script.unfreeze_step(_store(script, FakeStore(freeze=FREEZE_ROW), checks), apply=True, holder=HOLDER,
                                      now=lambda: NOW)
        assert answer.get('outcome') == 'unfrozen'
        assert checks.calls == [('delete', FREEZE_ROW['holder'])]
        assert answer.get('freeze_check_left', False) is (not delete)


class _Alarm:
    def __init__(self, *, put: bool = True) -> None:
        self.put, self.calls = put, []

    def put_freeze_check(self, freeze_holder: str, due: str) -> bool:
        self.calls.append(('put', freeze_holder, due))
        return self.put

    def delete_freeze_check(self, freeze_holder: str) -> bool:
        self.calls.append(('delete', freeze_holder))
        return True


def test_the_wiring_pushes_the_check_only_once_it_is_due_soon_and_a_failed_push_reads_as_a_lost_hold(script):
    clock = [NOW]
    alarm = _Alarm()
    wiring = script.FreezeCheckWiring(lambda: alarm, lambda: clock[0])
    assert wiring.push() is True   # nothing armed: nothing to push
    assert alarm.calls == []
    assert wiring.schedule(HOLDER) is True
    assert alarm.calls == [('put', HOLDER, DUE)]
    clock[0] = NOW + timedelta(minutes=29)   # due in 76 minutes: not pushed yet
    assert wiring.push() is True
    assert len(alarm.calls) == 1
    clock[0] = NOW + timedelta(minutes=30)   # due in 75: pushed to 105 minutes from now
    assert wiring.push() is True
    assert alarm.calls[-1] == ('put', HOLDER, (clock[0] + timedelta(minutes=105)).isoformat())
    alarm.put = False
    clock[0] += timedelta(minutes=30)   # due in 75: a failed push is tried again, the check still past the staleness
    assert wiring.push() is True
    clock[0] += timedelta(minutes=15)   # due in 60: the check would fire with the lock still live: the run stops
    assert wiring.push() is False
    deleted = wiring.delete(HOLDER)
    assert deleted is True
    assert wiring.push() is True   # deleted: disarmed


def test_the_wiring_puts_nothing_on_a_deployment_without_the_alarm(script):
    assert script.FreezeCheckWiring(lambda: None, lambda: NOW).schedule(HOLDER) is False
    assert script.FreezeCheckWiring(lambda: _Alarm(put=False), lambda: NOW).schedule(HOLDER) is False
    deleted = script.FreezeCheckWiring(lambda: None, lambda: NOW).delete(HOLDER)
    assert deleted is True   # nothing to delete


class _Scheduler:
    def __init__(self) -> None:
        self.calls = []

    def create_schedule(self, **request: Any) -> None:
        self.calls.append(('create', request))

    def delete_schedule(self, **request: Any) -> None:
        self.calls.append(('delete', request))


def test_the_check_is_its_own_one_time_schedule_in_the_hold_group_naming_its_freeze(script):
    scheduler = _Scheduler()
    alarm = script.hold_alarm.HoldAlarm(scheduler, 'hold-group', 'arn:worker', 'arn:role')
    assert alarm.put_freeze_check(HOLDER, DUE) is True
    assert [kind for kind, _request in scheduler.calls] == ['create']
    request = scheduler.calls[0][1]
    assert (request.get('Name'), request.get('GroupName')) == (f'm3-freeze-{HOLDER}', 'hold-group')
    assert request.get('ScheduleExpression') == 'at(2026-12-07T21:45:00)'
    assert request.get('ActionAfterCompletion') == 'DELETE'
    assert json.loads((request.get('Target') or {}).get('Input') or 'null') == {
        'mode': 'migration_freeze_check', 'freeze_holder': HOLDER}
    assert alarm.delete_freeze_check(HOLDER) is True
    assert scheduler.calls[-1] == ('delete', {'Name': f'm3-freeze-{HOLDER}', 'GroupName': 'hold-group'})


def test_a_renewal_renews_the_lock_then_pushes_the_check_and_fails_when_either_does(script):
    calls = []

    def renew(answer: bool):
        return lambda holder: (calls.append(('renew', holder)), answer)[1]

    def push(answer: bool):
        return lambda: (calls.append(('push',)), answer)[1]

    assert script.renewing(renew(True), push(True))(HOLDER) is True
    assert calls == [('renew', HOLDER), ('push',)]
    assert script.renewing(renew(True), push(False))(HOLDER) is False
    calls.clear()
    assert script.renewing(renew(False), push(True))(HOLDER) is False
    assert calls == [('renew', HOLDER)]   # a hold lost pushes nothing


def test_a_check_left_is_kept_in_the_runs_record(script):
    """(7.603.00) As ``hold_alarm_left`` is: the record says a check was left behind."""
    row = script.m2.run_record(HOLDER, {'step': 'run', 'freeze_check_left': True}, '7.603.0', NOW.isoformat(),
                               script.RUN_FIELDS)
    assert row.get('freeze_check_left') is True


def test_a_push_that_fails_past_the_margin_stops_the_freeze_as_a_lost_hold_and_lifts_it(script):
    """End to end: the wait's renewal fails on the push, the freeze stops ``lock_lost``, its row is lifted and its
    check deleted."""
    fake, checks = FakeStore(), Checks()
    store = dataclasses.replace(_store(script, fake, checks),
                                renew_lock=script.renewing(lambda _holder: True, lambda: False))
    answer = script.freeze_step(store, DryRuns(), apply=True, holder=HOLDER, now=lambda: NOW)
    assert (answer.get('status'), answer.get('reason'), answer.get('freeze_lifted')) == ('refused', 'lock_lost', True)
    assert checks.calls == [('schedule', HOLDER), ('delete', HOLDER)]
