"""The alarm at M3's hold's end through the cut-over's steps (7.534.00): ``resume`` deletes the hold's schedule once
step 7 has opened writes (a stopped resume keeps it); ``unfreeze`` has none (7.540.00: it lifts before any mark);
an AWS error that leaves it is said in the report (``hold_alarm_left``: it fires, finds the hold lifted and prints
nothing); the store finds the deployment's alarm on first use only, none for a deployment built before it."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from botocore.exceptions import ClientError

from shared.test.test_migrate_cutover_run import (  # noqa: F401  (run_script: a fixture, taken by name)
    HOLDER,
    NOW,
    _m2_store,
    run_script,
)
from shared.test.test_migrate_cutover_script import FREEZE_ROW, FakeStore
from shared.test.test_migrate_hold import FREEZE_HOLDER, READY, HeldStore
from shared.test.test_migrate_hold_alarm import RESOURCES


def _deletes(script, fake, *, left: bool = False):
    deleted: list[str] = []

    def delete(freeze_holder: str) -> bool:
        deleted.append(freeze_holder)
        return not left
    return replace(fake.store(script), delete_hold_schedule=delete), deleted


def _resume(script, store, opening) -> dict[str, Any]:
    return script.resume_step(store, _m2_store(script, []), apply=True, holder=HOLDER, now=lambda: NOW,
                              opening=opening)


def _closing(fake):
    """An opening whose close lifts the freeze row, as step 7's close does in one transaction."""
    def opened(held, holder: str, _default: str, _freeze_holder: str) -> dict[str, Any]:
        held.take_lock(holder)
        fake.freeze = None
        return READY
    return opened


def test_a_resume_that_opened_writes_deletes_the_holds_alarm(script):
    fake = HeldStore()
    store, deleted = _deletes(script, fake)
    report = _resume(script, store, _closing(fake))
    assert (report['outcome'], report['freeze_lifted'], deleted) == ('resumed', True, [FREEZE_HOLDER])
    assert 'hold_alarm_left' not in report


def test_a_resume_that_stops_keeps_the_alarm(script):
    """The hold still stands, its step 7 not done: the alarm still says so at its end."""
    store, deleted = _deletes(script, HeldStore())
    report = _resume(script, store, lambda *_given: {'status': 'refused', 'reason': 'last_check_refused',
                                                     'stopped_at': 'last_check', 'freeze_lifted': False})
    assert (report['reason'], deleted) == ('opening_stopped', [])


def test_an_alarm_an_aws_error_left_is_said_in_the_report(script):
    fake = HeldStore()
    store, _deleted = _deletes(script, fake, left=True)
    assert _resume(script, store, _closing(fake))['hold_alarm_left'] is True
    assert 'hold_alarm_left' in script.RUN_FIELDS


def test_an_unfreeze_deletes_no_alarm(script):
    """7.540.00: unfreeze lifts only before any mark, and a hold (its alarm with it) is put only after one."""
    store, deleted = _deletes(script, FakeStore(freeze=dict(FREEZE_ROW)))
    report = script.unfreeze_step(store, apply=True, holder=HOLDER, now=lambda: NOW)
    assert (report['outcome'], deleted, 'hold_alarm_left' in report) == ('unfrozen', [], False)


def test_an_unfreeze_refused_deletes_nothing(script):
    store, deleted = _deletes(script, FakeStore(freeze={**FREEZE_ROW, 'holder': 'someone-else'}))
    script.unfreeze_step(store, apply=True, holder=HOLDER, now=lambda: NOW)
    assert deleted == []


def test_the_store_finds_the_alarm_on_first_use_and_none_for_an_older_deployment(script):
    calls: list[str] = []

    class Aws:
        @staticmethod
        def client(name: str):
            calls.append(name)
            raise AssertionError('no alarm to reach')

    deployment = script.m1.Deployment(resources=[], tables={}, family_tables={})
    wiring = script._hold_alarm_wiring(Aws(), deployment)
    assert calls == []   # nothing read until the alarm is used
    assert wiring.schedule(FREEZE_HOLDER, '2026-12-07T21:30:00+00:00') is False   # hold_alarm_not_set
    deleted = wiring.delete(FREEZE_HOLDER)
    assert deleted is True   # nothing to delete
    assert calls == []


def test_a_deployment_with_the_alarm_reads_it_on_first_use_only(script):
    calls: list[str] = []

    class Aws:
        @staticmethod
        def client(name: str):
            calls.append(name)
            raise ClientError({'Error': {'Code': 'ExpiredToken'}}, 'GetCallerIdentity')

    deployment = script.m1.Deployment(resources=RESOURCES, tables={}, family_tables={})
    wiring = script._hold_alarm_wiring(Aws(), deployment)
    assert calls == []   # building the store reads nothing: a dry run never reaches the scheduler
    # an AWS error finding it is answered, never raised: not put (hold_alarm_not_set), and left (hold_alarm_left)
    assert wiring.schedule(FREEZE_HOLDER, '2026-12-07T21:30:00+00:00') is False
    assert calls == ['scheduler']
    deleted = wiring.delete(FREEZE_HOLDER)
    assert deleted is False


def test_a_resume_whose_lift_failed_keeps_the_alarm(script):
    """The alarm goes only once the freeze is lifted: an opening that said ready but left the row standing (its
    close not landed) keeps the row, and its alarm with it."""
    store, deleted = _deletes(script, HeldStore())
    report = _resume(script, store, lambda held, holder, *_rest: (held.take_lock(holder), READY)[1])
    assert (report.get('freeze_lifted'), deleted) == (False, [])


def test_the_dry_run_says_the_hold_it_would_take(script):
    answer = {'status': 'ready', 'outcome': 'would_freeze'}
    assert script.held_dry_run(answer, hold=True, hold_max_seconds=1800) == {**answer, 'hold': True,
                                                                             'hold_max_seconds': 1800}
    assert script.held_dry_run(answer, hold=False, hold_max_seconds=3600) == answer   # no --hold: as before
