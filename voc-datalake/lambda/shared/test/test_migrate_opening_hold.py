"""``scripts/workspaces/migrate_opening.py``'s held and resumed openings (7.533.00, the design's step 6): ``run
--hold``'s runs the listing key and the routes, records the hold's end on the freeze row the run holds and ends,
ready, ``held``, with nothing of step 7 run; ``resume``'s reads the listing key again and runs step 7 alone (the
routes ran in the held run). Each step stubbed as in test_migrate_opening.py, every stub bound to its real
function's signature."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from shared.test.test_migrate_opening import (  # noqa: F401  (script: a fixture, taken by name)
    DEFAULT,
    FREEZE_HOLDER,
    HOLDER,
    NOW,
    ROUTE_FUNCTIONS,
    CutoverStore,
    Held,
    Steps,
    _opened,
    _steps_run,
    opening_script,
)

UNTIL = '2026-12-07T20:30:00+00:00'   # NOW (19:30, when the hold is recorded) plus an hour
HOUR = 3600
STEP_7 = ['counters', f'last-check:{HOLDER}', f'reread:{HOLDER}', 'opening-begun', 'open-writes', 'close']


class HoldingStore(CutoverStore):
    """The cut-over's store recording the hold (``recorded``: its answer), each call logged."""

    def __init__(self, log: list[str], *, recorded: bool = True, scheduled: bool = True) -> None:
        super().__init__(log)
        self.recorded, self.holds, self.scheduled, self.schedules = recorded, [], scheduled, []

    def schedule_hold(self, freeze_holder: str, until: str) -> bool:
        self.log.append('schedule-hold')
        self.schedules.append((freeze_holder, until))
        return self.scheduled

    def record_hold(self, freeze_holder: str, until: str, at: str) -> bool:
        self.log.append('record-hold')
        self.holds.append((freeze_holder, until, at))
        return self.recorded

    def delete_freeze_check(self, freeze_holder: str) -> bool:
        """(7.603.00) The freeze check deleted once the hold is recorded (its own alarm covers it from there)."""
        self.log.append(f'delete-freeze-check:{freeze_holder}')
        return self.freeze_check_deleted

    freeze_check_deleted = True


def _steps(script, monkeypatch, *, recorded: bool = True) -> Steps:
    steps = Steps(script, monkeypatch)
    steps.store = HoldingStore(steps.log, recorded=recorded)
    return steps


def _run(steps: Steps, opening) -> dict[str, Any]:
    return opening(Held(steps.log), HOLDER, DEFAULT, FREEZE_HOLDER)


def _held(script, steps: Steps, seconds: int = HOUR) -> dict[str, Any]:
    return _run(steps, script.held_opening_for(steps_of(script, steps), hold_max_seconds=seconds))


def _holding(steps: Steps) -> HoldingStore:
    store = steps.store
    assert isinstance(store, HoldingStore)
    return store


def losing_after(log: list[str], renewals: int) -> Held:
    """The run's held store whose hold is lost after ``renewals`` renewals (each route's page renews it once)."""
    left = {'count': renewals}

    class Losing(Held):
        def renew_lock(self, holder: str) -> bool:
            self.log.append(f'renew:{holder}')
            left['count'] -= 1
            return left['count'] >= 0

    return Losing(log)


def test_a_held_opening_routes_records_the_hold_and_ends_before_step_7(script, monkeypatch):
    steps = _steps(script, monkeypatch)
    answer = _held(script, steps)
    assert answer == {'status': 'ready', 'outcome': 'held', 'freeze_lifted': False, 'hold_until': UNTIL}
    # the alarm first (7.534.00), then the hold, then (7.603.00) the freeze check deleted; nothing of step 7
    assert _steps_run(steps) == ['listing-name', *ROUTE_FUNCTIONS, 'schedule-hold', 'record-hold',
                                 f'delete-freeze-check:{FREEZE_HOLDER}']
    assert _holding(steps).schedules == [(FREEZE_HOLDER, UNTIL)]   # at the hold's end, for the held run's freeze
    assert _holding(steps).holds == [(FREEZE_HOLDER, UNTIL, NOW.isoformat())]   # on the row the held run holds


def test_a_hold_not_recorded_stops_named_at_the_hold(script, monkeypatch):
    steps = _steps(script, monkeypatch, recorded=False)
    answer = _held(script, steps)
    assert (answer.get('status'), answer.get('reason'), answer.get('stopped_at')) == ('refused', 'hold_not_recorded', 'hold')


def test_a_route_that_stops_ends_a_held_opening_before_the_hold_is_recorded(script, monkeypatch):
    steps = _steps(script, monkeypatch)
    steps.answers['forms'] = {'status': 'stopped', 'reason': 'row_changed'}
    answer = _held(script, steps)
    assert (answer.get('reason'), answer.get('stopped_at')) == ('row_changed', 'forms')
    assert 'record-hold' not in _steps_run(steps)


def test_a_resumed_opening_reads_the_key_again_and_runs_step_7_alone(script, monkeypatch):
    steps = _steps(script, monkeypatch)
    answer = _run(steps, script.resumed_opening_for(steps_of(script, steps)))
    assert answer == {'status': 'ready', 'outcome': 'writes_open', 'freeze_lifted': True, 'reread_seconds': 0.0, 'reread_carried': 0}
    assert _steps_run(steps) == ['listing-name', *STEP_7]   # no route run again
    assert steps.close_call['freeze_holder'] == FREEZE_HOLDER


def _begun_steps(script, monkeypatch, *, holder: str = FREEZE_HOLDER) -> Steps:
    """The stubs, the freeze row (held by ``holder``) marking step 7 begun by an earlier run."""
    steps = _steps(script, monkeypatch)
    steps.store.freeze = {'holder': holder, 'opening_begun_at': NOW.isoformat()}
    return steps


def test_a_begun_step_7_resumed_goes_on_from_open_writes_and_takes_no_check_again(script, monkeypatch):
    """8.00.00 review (workspace-09): an earlier run marked step 7 begun and may have dropped the saved links (its
    close then refused or unanswered). A resume runs open_writes again and the close, with the check the earlier run
    passed before the mark: a new check would read the routed review links as gone and refuse, and the rollback
    refuses a begun step 7, so the freeze would never lift."""
    steps = _begun_steps(script, monkeypatch)
    answer = _run(steps, script.resumed_opening_for(steps_of(script, steps)))
    assert (answer.get('status'), answer.get('outcome'), answer.get('freeze_lifted')) == ('ready', 'writes_open', True)
    assert _steps_run(steps) == ['listing-name', 'open-writes', 'close']   # no counters, check, re-read or mark again
    assert steps.close_call['check']['status'] == 'ready'
    assert steps.store.marks == []


def test_another_runs_begun_mark_is_not_this_runs(script, monkeypatch):
    """A mark on a freeze row another run holds is not taken for this run's: step 7 runs whole (its close refuses)."""
    steps = _begun_steps(script, monkeypatch, holder='migration-m3-other')
    _run(steps, script.resumed_opening_for(steps_of(script, steps)))
    assert _steps_run(steps) == ['listing-name', *STEP_7]


def test_a_begun_step_7_whose_open_writes_stops_again_is_named_there(script, monkeypatch):
    steps = _begun_steps(script, monkeypatch)
    steps.answers['open_writes'] = {'status': 'stopped', 'reason': 'lock_lost', 'stopped_at': 'drop-saved-links'}
    answer = _run(steps, script.resumed_opening_for(steps_of(script, steps)))
    assert (answer.get('reason'), answer.get('stopped_at')) == ('lock_lost', 'drop-saved-links')
    assert 'close' not in _steps_run(steps)


def test_a_resumed_opening_with_no_name_stops_before_any_write(script, monkeypatch):
    steps = _steps(script, monkeypatch)
    steps.store.name = None
    answer = _run(steps, script.resumed_opening_for(steps_of(script, steps)))
    assert (answer.get('reason'), answer.get('stopped_at')) == ('default_name_unread', 'listing-key')
    assert _steps_run(steps) == ['listing-name']


def steps_of(script, steps: Steps):
    """The opening's steps over the stubs (``Steps.opening``'s own, with the holding store)."""
    return script.OpeningSteps(
        store=steps.store, writes_store=SimpleNamespace(routes=None), key=lambda ws: b'key-of-' + ws.encode(),
        plugins=lambda _default: ('plugin-a',), now=lambda: NOW,
        counters=lambda _held, _ws: (steps.log.append('counters'),
                                     steps.answers.get('counters', {'status': 'ready'}))[1],
        last_check=lambda _held, holder, _default: (steps.log.append(f'last-check:{holder}'), {'status': 'ready'})[1],
        reread=lambda _held, holder, _default: (steps.log.append(f'reread:{holder}'), {'status': 'ready'})[1])


def test_a_run_longer_than_the_hold_still_holds_the_whole_hold_after_its_routes(script, monkeypatch):
    """The decision of 2026-12-10: the hold starts when it is recorded, so a run whose freeze, drain and delta took
    longer than --hold-max (frozen three hours before) still holds the full --hold-max after its routes."""
    steps = _steps(script, monkeypatch)
    steps.store.freeze = {'holder': FREEZE_HOLDER, 'frozen_at': '2026-12-07T16:30:00+00:00'}
    answer = _held(script, steps, 1800)
    assert (answer.get('status'), answer.get('hold_until')) == ('ready', '2026-12-07T20:00:00+00:00')
    assert _holding(steps).holds == [(FREEZE_HOLDER, '2026-12-07T20:00:00+00:00', NOW.isoformat())]


def test_a_hold_max_the_rule_refuses_stops_before_the_record(script, monkeypatch):
    steps = _steps(script, monkeypatch)
    answer = _held(script, steps, 4 * 3600 + 1)
    assert (answer.get('status'), answer.get('reason'), answer.get('stopped_at')) == ('refused', 'hold_max_too_long', 'hold')
    assert _holding(steps).holds == []


def test_a_freeze_row_gone_or_anothers_stops_at_the_hold(script, monkeypatch):
    for freeze in (None, {'holder': 'migration-m3-other', 'frozen_at': '2026-12-07T19:00:00+00:00'}):
        steps = _steps(script, monkeypatch)
        steps.store.freeze = freeze
        answer = _held(script, steps)
        assert (answer.get('reason'), answer.get('stopped_at')) == ('freeze_foreign', 'hold')
        assert _holding(steps).holds == []


def test_a_hold_lost_before_the_record_stops_named(script, monkeypatch):
    steps = _steps(script, monkeypatch)
    opening = script.held_opening_for(steps_of(script, steps), hold_max_seconds=HOUR)
    answer = opening(losing_after(steps.log, len(ROUTE_FUNCTIONS)), HOLDER, DEFAULT, FREEZE_HOLDER)
    assert (answer.get('reason'), answer.get('stopped_at'), _holding(steps).holds) == ('lock_lost', 'hold', [])


def test_step_7s_start_is_marked_on_the_freeze_row_before_open_writes(script, monkeypatch):
    """Round 1's S-2 (7.533.00): from open_writes on, step 7 is forward-only; the held run's freeze row says so first,
    so a resume that stops after it is resumed whatever the hold's end."""
    steps = Steps(script, monkeypatch)
    _opened(script, steps)
    assert steps.store.marks == [(FREEZE_HOLDER, NOW.isoformat())]


def test_step_7s_start_not_marked_stops_before_open_writes(script, monkeypatch):
    steps = Steps(script, monkeypatch)
    steps.store.begun = False
    answer = _opened(script, steps)
    assert (answer.get('status'), answer.get('reason'), answer.get('stopped_at')) == (
        'refused', 'opening_not_marked', 'opening-begun')
    assert 'open-writes' not in _steps_run(steps)   # the saved links never dropped


def test_a_hold_lost_before_step_7s_mark_stops_named_never_raises(script, monkeypatch):
    """The renewal before the mark (outside any route's page) answers ``lock_lost``, as a page's would."""
    steps = Steps(script, monkeypatch)
    answer = steps.opening(script)(losing_after(steps.log, len(ROUTE_FUNCTIONS)), HOLDER, DEFAULT, FREEZE_HOLDER)
    assert (answer.get('reason'), answer.get('stopped_at')) == ('lock_lost', 'opening-begun')
    assert 'opening-begun' not in _steps_run(steps)


def test_a_hold_whose_alarm_is_not_put_stops_before_it_is_recorded(script, monkeypatch):
    """7.534.00: no hold stands without its alarm at its end."""
    steps = _steps(script, monkeypatch)
    _holding(steps).scheduled = False
    answer = _held(script, steps)
    assert (answer.get('status'), answer.get('reason'), answer.get('stopped_at')) == ('refused', 'hold_alarm_not_set', 'hold')
    assert _holding(steps).holds == []


def test_a_freeze_check_left_after_the_hold_is_said_and_the_hold_still_stands(script, monkeypatch):
    """(7.603.00) A delete that failed leaves the check to fire, find the hold and print nothing: said, not a stop."""
    steps = _steps(script, monkeypatch)
    _holding(steps).freeze_check_deleted = False
    answer = _held(script, steps)
    assert (answer.get('outcome'), answer.get('freeze_check_left')) == ('held', True)
