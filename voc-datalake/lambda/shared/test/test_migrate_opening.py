"""``scripts/workspaces/migrate_opening.py`` (M3-5, the opening): ``run_step``'s ``opening``, its steps in order
(default's listing key, the six routes, the counters, step 7's last check, ``open_writes``, the close), each stubbed to
log its call, every stub bound to its real function's signature first (a wrong keyword fails, round 1's S-2). Each stop
ends the opening there, named by its step, nothing after it run: the listing key is read before any write, and the
last check runs before ``open_writes``, so a stop leaves the saved link rows for M4's rollback (7.505.00's carry, round
1's S-1). The close is handed the key and the check's answer, never a second check; every page's guard renews the
run's hold, and a lost hold stops a real route ``lock_lost``."""
from __future__ import annotations

import inspect
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from botocore.exceptions import ClientError

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.repo_paths import repo_root

DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
HOLDER, FREEZE_HOLDER = 'migration-m3-run777', 'migration-m3-run555'   # distinct: a swap shows
LISTING = {'pk': 'WORKSPACES', 'sk': f'default#{DEFAULT}'}
READY = {'status': 'ready'}
NOW = datetime(2026, 12, 7, 19, 30, tzinfo=UTC)
FROZEN_AT = '2026-12-07T19:00:00+00:00'   # the freeze row's, half an hour before NOW
ROUTE_FUNCTIONS = {'tokens': 'route_tokens', 'participant-tokens': 'route_participant_tokens',
                   'voice-sessions': 'route_voice_sessions',
                   'deleted-projects': 'route_deleted_projects', 'forms': 'route_forms', 'plugins': 'route_plugins',
                   'review-links': 'route_review_links'}


@pytest.fixture(scope='module', name='script')
def opening_script() -> Iterator[ModuleType]:
    yield from loaded_script('migrate_opening', repo_root() / 'scripts' / 'workspaces' / 'migrate_opening.py', (
        *LOADED_BY_MIGRATE_COPY, 'migrate_cutover', 'migrate_close', 'migrate_mark', 'migrate_open_writes',
        'migration_routes', 'migration_people', 'migration_quiet', 'migrate_opening'))


class Held:
    """The run's held store as the opening uses it: its hold's renewal (False once ``lost``), each call logged."""

    def __init__(self, log: list[str], *, lost: bool = False) -> None:
        self.log, self.lost = log, lost

    def renew_lock(self, holder: str) -> bool:
        self.log.append(f'renew:{holder}')
        return not self.lost


class CutoverStore:
    """The cut-over's store as the opening reads it: default's name (``name``: a text, None, or an exception), the
    freeze row (``freeze``) and step 7's mark on it (``begun``: its answer), each call logged."""

    def __init__(self, log: list[str], name: object = 'Default') -> None:
        self.log, self.name, self.begun, self.marks = log, name, True, []
        self.freeze: dict[str, Any] | None = {'holder': FREEZE_HOLDER, 'frozen_at': FROZEN_AT}

    def freeze_row(self) -> dict[str, Any] | None:
        return self.freeze

    def mark_opening_begun(self, freeze_holder: str, at: str) -> bool:
        self.log.append('opening-begun')
        self.marks.append((freeze_holder, at))
        return self.begun

    def listing_name(self, ws: str) -> str | None:
        self.log.append('listing-name')
        assert ws == DEFAULT
        if isinstance(self.name, Exception):
            raise self.name
        return self.name if isinstance(self.name, str) else None


class Steps:
    """The opening's steps stubbed (``answers``: a step's answer, by its name, else ready), each call bound to the real
    function's signature first and logged; ``real``: steps left as they are."""

    def __init__(self, script: ModuleType, monkeypatch: pytest.MonkeyPatch, *, name: object = 'Default',
                 real: tuple[str, ...] = (), **answers: dict[str, Any]) -> None:
        self.log: list[str] = []
        self.answers, self.close_call = answers, {}
        self.clock: Any = lambda: NOW
        self.during_reread: Any = lambda: None   # what the re-read's walk does meanwhile (a test may read the clock)
        self.store = CutoverStore(self.log, name)
        self.pages: dict[str, Any] = {}   # each route's page cap, as the opening passed it
        self.scan_pages = 100
        self.plugins: Any = ('plugin-a',)   # what the opening reads as default's plugins, when the route runs
        self.handed_plugins: Any = None   # what the plugins route was given
        for route, function in ROUTE_FUNCTIONS.items():
            if route not in real:
                monkeypatch.setattr(script.routes, function, self._route(route, getattr(script.routes, function)))
        monkeypatch.setattr(script.writes, 'open_writes', self._bound(script.writes.open_writes, self._open_writes))
        monkeypatch.setattr(script.cutover, 'close_held', self._bound(script.cutover.close_held, self._close))

    @staticmethod
    def _bound(real, stub):
        signature = inspect.signature(real)

        def call(*args: Any, **kwargs: Any) -> Any:
            signature.bind(*args, **kwargs)   # a wrong or missing argument fails here, as the real call would
            return stub(*args, **kwargs)
        return call

    def _answer(self, name: str) -> dict[str, Any]:
        self.log.append(name)
        return self.answers.get(name.replace('-', '_'), READY)

    def _route(self, name: str, real):
        def route(_store, ws: str, key: bytes, *, apply: bool, guard, **_more: Any) -> dict[str, Any]:
            assert (ws, key, apply) == (DEFAULT, b'key-of-' + DEFAULT.encode(), True)
            self.pages[name] = _more.get('max_pages')
            if name == 'plugins':
                self.handed_plugins = _more.get('plugins')
            guard()   # a page's guard: the hold renewed
            return self._answer(name)
        return self._bound(real, route)

    def _open_writes(self, _store, default: str, *, apply: bool, guard, max_pages: int) -> dict[str, Any]:
        assert (default, apply, max_pages > 0) == (DEFAULT, True, True)
        guard()
        return self._answer('open-writes')

    def _close(self, _store, _held, holder: str, default: str, freeze_holder: str, *, last_check,
               listing=None) -> dict[str, Any]:
        self.close_call = {'holder': holder, 'default': default, 'freeze_holder': freeze_holder, 'listing': listing,
                           'check': last_check(None, holder)}
        return {**self._answer('close'), 'outcome': 'writes_open', 'freeze_lifted': True}

    def opening(self, script: ModuleType):
        return script.opening_for(script.OpeningSteps(
            store=self.store, writes_store=SimpleNamespace(routes=None), key=lambda ws: b'key-of-' + ws.encode(),
            plugins=lambda default: (self.log.append(f'plugins:{default}'), self.plugins)[1],
            now=self.clock, counters=lambda _held, _ws: (self.log.append('counters'), self.answers.get(
                'counters', READY))[1],
            last_check=lambda _held, holder, default: (self.log.append(f'last-check:{holder}:{default}'), self.answers.get(
                'last_check', READY))[1],
            reread=lambda _held, holder, default: (self.log.append(f'reread:{holder}:{default}'), self.during_reread(),
                                                   self.answers.get('reread', READY))[2], scan_pages=self.scan_pages))


def _opened(script: ModuleType, steps: Steps, *, lost: bool = False, default: str = DEFAULT) -> dict[str, Any]:
    return steps.opening(script)(Held(steps.log, lost=lost), HOLDER, default, FREEZE_HOLDER)


def _steps_run(steps: Steps) -> list[str]:
    return [entry for entry in steps.log if not entry.startswith(('renew:', 'plugins:'))]   # the hold, a read


def test_the_opening_runs_its_steps_in_order_and_answers_the_close(script, monkeypatch):
    steps = Steps(script, monkeypatch)
    answer = _opened(script, steps)
    assert answer == {'status': 'ready', 'outcome': 'writes_open', 'freeze_lifted': True, 'reread_seconds': 0.0, 'reread_carried': 0}
    assert _steps_run(steps) == ['listing-name', *ROUTE_FUNCTIONS, 'counters', f'last-check:{HOLDER}:{DEFAULT}',
                                 f'reread:{HOLDER}:{DEFAULT}', 'opening-begun', 'open-writes', 'close']
    assert {name: steps.close_call[name] for name in ('holder', 'default', 'freeze_holder', 'listing')} == {
        'holder': HOLDER, 'default': DEFAULT, 'freeze_holder': FREEZE_HOLDER, 'listing': LISTING}


def test_the_reread_is_the_last_read_before_the_mark(script, monkeypatch):
    """voc-lead's 17:24 (a): nothing but the hold's renewal comes between the participants' re-read and the mark."""
    steps = Steps(script, monkeypatch)
    _opened(script, steps)
    assert f'reread:{HOLDER}:{DEFAULT}' in steps.log
    reread = steps.log.index(f'reread:{HOLDER}:{DEFAULT}')
    assert reread < steps.log.index('opening-begun')

    assert [entry for entry in steps.log[reread + 1:steps.log.index('opening-begun')]
            if not entry.startswith('renew:')] == []


def test_a_reread_that_stops_stops_before_the_mark_the_rollback_left_open(script, monkeypatch):
    """Any difference but an unsubscribe: the opening's stop by name, no mark of step 7 begun (M4's rollback refuses
    only once it is), nothing of open_writes run."""
    steps = Steps(script, monkeypatch, reread={'status': 'refused', 'reason': 'last_check_differs'})

    answer = _opened(script, steps)

    assert ({name: answer.get(name) for name in ('reason', 'stopped_at', 'step_reason', 'freeze_lifted')} == {
        'reason': 'reread_refused', 'stopped_at': 'reread', 'step_reason': 'last_check_differs', 'freeze_lifted': False})
    assert (steps.store.marks, 'opening-begun' in steps.log, 'open-writes' in steps.log) == ([], False, False)


def test_the_reports_line_is_the_window_from_the_rereads_start_to_the_close_and_its_own_carries(script, monkeypatch):
    """The clock read as the re-read begins, during it, at the mark, and after the close: the window is the first to
    the last; a
    carry the last check made, named again (carried_earlier), is not the re-read's."""
    clock = iter([NOW, NOW + timedelta(seconds=1), NOW + timedelta(seconds=2.5), NOW + timedelta(seconds=4)])
    steps = Steps(script, monkeypatch, reread={'status': 'ready', 'carried': [
        {'kind': 'unsubscribe'}, {'kind': 'unsubscribe', 'carried_earlier': True}]})
    steps.clock = lambda: next(clock)
    steps.during_reread = lambda: next(clock)   # the walk takes a second: inside the window, never before it

    answer = _opened(script, steps)

    assert (answer.get('reread_seconds'), answer.get('reread_carried')) == (4.0, 1)
    assert {name: script.cutover._opening_kept(answer).get(name) for name in ('reread_seconds', 'reread_carried')} == {
        'reread_seconds': 4.0, 'reread_carried': 1}


def test_a_last_check_that_stops_names_its_part(script, monkeypatch):
    steps = Steps(script, monkeypatch, last_check={'status': 'refused', 'reason': 'lock_lost', 'last_check_step': 'tokens'})

    answer = _opened(script, steps)

    assert ({name: answer.get(name) for name in ('reason', 'step_reason', 'step_part')}
            == {'reason': 'last_check_refused', 'step_reason': 'lock_lost', 'step_part': 'tokens'})


def test_a_counters_stop_names_no_last_check_part(script, monkeypatch):
    steps = Steps(script, monkeypatch, counters={'status': 'refused', 'reason': 'totals_differ',
                                                 'last_check_step': 'tokens'})

    answer = _opened(script, steps)

    assert (answer.get('step_reason'), 'step_part' in answer) == ('totals_differ', False)


def test_the_last_check_runs_before_open_writes_and_the_close_is_handed_its_answer(script, monkeypatch):
    """7.505.00's carry: the check before ``open_writes`` deletes the saved links, one check, its answer the close's."""
    steps = Steps(script, monkeypatch, last_check={'status': 'ready', 'summary': 'unchanged'})
    _opened(script, steps)
    run = _steps_run(steps)
    assert f'last-check:{HOLDER}:{DEFAULT}' in run   # given default's id
    assert run.index(f'last-check:{HOLDER}:{DEFAULT}') < run.index('open-writes')
    assert run.count(f'last-check:{HOLDER}:{DEFAULT}') == 1   # never taken again after the delete
    assert steps.close_call['check'] == {'status': 'ready', 'summary': 'unchanged'}


def test_a_last_check_that_refuses_leaves_the_saved_links_for_the_rollback(script, monkeypatch):
    steps = Steps(script, monkeypatch, last_check={'status': 'refused', 'reason': 'digests_differ'})
    answer = _opened(script, steps)
    assert answer == {'status': 'refused', 'reason': 'last_check_refused', 'stopped_at': 'last_check',
                      'freeze_lifted': False, 'step_reason': 'digests_differ'}   # why, for the operator
    assert 'open-writes' not in _steps_run(steps)   # the links never dropped
    assert 'close' not in _steps_run(steps)


def test_a_last_check_that_errs_is_the_runs_error(script, monkeypatch):
    steps = Steps(script, monkeypatch, last_check={'status': 'error', 'error_code': 'ThrottlingException'})
    answer = _opened(script, steps)
    assert (answer['status'], answer['stopped_at'], answer['step_reason']) == ('error', 'last_check',
                                                                              'ThrottlingException')


def test_a_default_with_no_name_stops_before_any_write(script, monkeypatch):
    """Round 1's S-1: the listing key read first, so a fault there never stops the close after the links' delete."""
    steps = Steps(script, monkeypatch, name=None)
    answer = _opened(script, steps)
    assert (answer['status'], answer['reason'], answer['stopped_at']) == (   # step 0's own step (7.533.00)
        'refused', 'default_name_unread', 'listing-key')
    assert _steps_run(steps) == ['listing-name']   # no route, nothing written


def test_a_name_read_that_fails_is_the_runs_error_before_any_write(script, monkeypatch):
    steps = Steps(script, monkeypatch, name=ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 's'}},
                                                        'GetItem'))
    answer = _opened(script, steps)
    assert (answer['status'], answer['reason'], answer['error_code']) == ('error', 'default_name_unread',
                                                                         'ThrottlingException')
    assert _steps_run(steps) == ['listing-name']


def test_a_default_that_is_no_workspace_id_stops_before_anything_is_read(script, monkeypatch):
    steps = Steps(script, monkeypatch)
    answer = _opened(script, steps, default='not-a-workspace')
    assert (answer['reason'], answer['stopped_at']) == ('default_not_a_workspace', 'listing-key')
    assert _steps_run(steps) == []


def _a_route_stops(script, monkeypatch, route: str) -> None:
    """``route`` stops: the opening ends there, refused, named by it, nothing after it run."""
    answers: Any = {route.replace('-', '_'): {'status': 'stopped', 'reason': 'row_changed'}}
    steps = Steps(script, monkeypatch, **answers)
    answer = _opened(script, steps)
    assert (answer['status'], answer['reason'], answer['stopped_at'], answer['freeze_lifted']) == (
        'refused', 'row_changed', route, False)
    run = _steps_run(steps)
    assert run[-1] == route
    assert 'counters' not in run


def test_the_tokens_route_stopping_ends_the_opening_named(script, monkeypatch):
    _a_route_stops(script, monkeypatch, 'tokens')


def test_the_voice_sessions_route_stopping_ends_the_opening_named(script, monkeypatch):
    _a_route_stops(script, monkeypatch, 'voice-sessions')


def test_the_deleted_projects_route_stopping_ends_the_opening_named(script, monkeypatch):
    _a_route_stops(script, monkeypatch, 'deleted-projects')


def test_the_forms_route_stopping_ends_the_opening_named(script, monkeypatch):
    _a_route_stops(script, monkeypatch, 'forms')


def test_the_plugins_route_stopping_ends_the_opening_named(script, monkeypatch):
    _a_route_stops(script, monkeypatch, 'plugins')


def test_the_review_links_route_stopping_ends_the_opening_named(script, monkeypatch):
    _a_route_stops(script, monkeypatch, 'review-links')


def test_counters_that_refuse_stop_before_the_last_check(script, monkeypatch):
    steps = Steps(script, monkeypatch, counters={'status': 'refused', 'reason': 'counts_differ'})
    answer = _opened(script, steps)
    assert (answer['reason'], answer['stopped_at'], answer['step_reason']) == ('counters_refused', 'counters',
                                                                              'counts_differ')
    assert f'last-check:{HOLDER}:{DEFAULT}' not in _steps_run(steps)


def test_counters_that_err_are_the_runs_error(script, monkeypatch):
    steps = Steps(script, monkeypatch, counters={'status': 'error', 'error_code': 'ThrottlingException'})
    assert _opened(script, steps)['status'] == 'error'


def test_open_writes_that_stops_ends_the_opening_at_its_step_before_the_close(script, monkeypatch):
    steps = Steps(script, monkeypatch, open_writes={'status': 'stopped', 'reason': 'lock_lost',
                                                    'stopped_at': 'clear-pending'})
    answer = _opened(script, steps)
    assert (answer['reason'], answer['stopped_at']) == ('lock_lost', 'clear-pending')
    assert 'close' not in _steps_run(steps)


def test_every_page_renews_the_runs_hold(script, monkeypatch):
    steps = Steps(script, monkeypatch)
    _opened(script, steps)
    # each route's page, step 7's mark and open_writes'
    assert steps.log.count(f'renew:{HOLDER}') == len(ROUTE_FUNCTIONS) + 2


def test_a_lost_hold_stops_the_real_tokens_route_lock_lost(script, monkeypatch):
    """The real ``route_tokens`` (its ``run_route`` answers a guard's stop): refused ``lock_lost`` at ``tokens``,
    nothing after it, its first page never read."""
    steps = Steps(script, monkeypatch, real=('tokens',))
    answer = _opened(script, steps, lost=True)
    assert (answer['status'], answer['reason'], answer['stopped_at']) == ('refused', 'lock_lost', 'tokens')
    assert _steps_run(steps) == ['listing-name']



def test_the_participant_tokens_route_takes_its_own_page_cap_and_every_other_route_the_runs(script, monkeypatch):
    """(7.603.00, 5d-3a) The participant tokens' Scan counts every row of voc-participants: its own cap, sized from the
    table (migration_wiring.py ``scan_pages``); the other routes keep M1's."""
    steps = Steps(script, monkeypatch)
    steps.scan_pages = 7

    _opened(script, steps)

    assert steps.pages == {**dict.fromkeys(ROUTE_FUNCTIONS, 100), 'participant-tokens': 7}


def test_the_plugins_past_their_page_cap_stop_the_route_by_that_name_not_as_unrecorded(script, monkeypatch):
    """(7.610.00, the owner's follow-up 11) Default's run records past ``enabled_plugins``' page cap are not a
    missing list: the route stops ``plugins_past_page_cap``, nothing after it run."""
    steps = Steps(script, monkeypatch)
    steps.plugins = 'plugins_past_page_cap'

    answer = _opened(script, steps)

    assert (answer.get('reason'), answer.get('stopped_at')) == ('plugins_past_page_cap', 'plugins')
    assert 'review-links' not in [entry for entry in steps.log if not entry.startswith('renew:')]


def test_the_plugins_are_read_when_their_route_runs_and_none_stops_it_named(script, monkeypatch):
    """(7.603.00, 5d-3a) Read after this run's delta (it may enable one), at the plugins route; none recorded: that
    route's stop, nothing after it run."""
    steps = Steps(script, monkeypatch)
    steps.plugins = None

    answer = _opened(script, steps)

    assert (answer.get('reason'), answer.get('stopped_at')) == ('plugins_not_recorded', 'plugins')
    run = [entry for entry in steps.log if not entry.startswith('renew:')]
    assert run.index(f'plugins:{DEFAULT}') == run.index('forms') + 1   # read as its route runs
    assert 'plugins' not in run
    assert 'review-links' not in run


def test_the_plugins_route_is_handed_the_list_read_for_default(script, monkeypatch):
    steps = Steps(script, monkeypatch)

    _opened(script, steps)

    assert steps.handed_plugins == ('plugin-a',)
