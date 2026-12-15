"""``scripts/workspaces/migration_rollback_compare.py``, the comparison M4's rollback is given (7.603.00, piece
5c-2): its parts in order, the first refusal named by its part, the notes kept, the rows refusing until voc-lead's
ruling, the hold renewed as the rollback's holder. Each part's own rule is its module's tests'."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from types import ModuleType
from typing import Any

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, answered, loaded_script
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_rollback_compare.py'
DEFAULT, HOLDER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'rollback-holder'
PARTS = ('projects', 'members', 'settings', 'rows')


@pytest.fixture(scope='module')
def compare() -> Iterator[ModuleType]:
    yield from loaded_script('migration_rollback_compare', _SCRIPT,
                             (*LOADED_BY_MIGRATE_COPY, 'migration_rollback_compare', 'migration_last_check',
                              'migration_verify', 'migration_routes', 'migration_people', 'migration_quiet'))


class Held:
    """The held store, as far as the comparison reaches: its renewal, each call logged."""

    def __init__(self, renewals: list[bool]) -> None:
        self.renewals = renewals
        self.renewed: list[str] = []

    def renew_lock(self, holder: str) -> bool:
        self.renewed.append(holder)
        return self.renewals.pop(0) if self.renewals else True


def _stubbed(compare: ModuleType, monkeypatch: pytest.MonkeyPatch, answers: dict[str, dict[str, Any]],
             ran: list[str]) -> Callable[..., Any]:
    """Every part a stub logging its name and answering ``answers[name]`` (ready by default); the rows' stub returned."""
    def stub(name: str) -> Callable[..., Any]:
        def part(_store: Any, ws: str, renew: Callable[[], bool]) -> dict[str, Any]:
            assert (ws, renew()) == (DEFAULT, True)
            ran.append(name)
            return answers.get(name, {'status': 'ready', 'summary': {f'{name}_checked': 1}})
        return part

    monkeypatch.setattr(compare.verify, 'verify_projects', stub('projects'))
    monkeypatch.setattr(compare.last_check, 'last_check_members', stub('members'))
    monkeypatch.setattr(compare.verify, 'verify_settings', stub('settings'))
    return stub('rows')


@pytest.mark.parametrize('stopping', PARTS)
def test_the_first_part_that_refuses_stops_it_named_and_no_later_part_runs(compare, monkeypatch, stopping):
    ran: list[str] = []
    rows = _stubbed(compare, monkeypatch, {stopping: {'status': 'refused', 'reason': f'{stopping}_differ'}}, ran)

    answer = compare.compare(Held([]), HOLDER, DEFAULT, rows=rows)

    assert answer == {'status': 'refused', 'reason': f'{stopping}_differ', 'compare_step': stopping}
    assert ran == list(PARTS[:PARTS.index(stopping) + 1])


def test_every_part_ready_is_ready_with_each_summary_and_the_members_note_kept(compare, monkeypatch):
    ran: list[str] = []
    removed = {'status': 'ready', 'summary': {'members_checked': 3}, 'members_removed_in_default': ['sub-ada']}
    rows = _stubbed(compare, monkeypatch, {'members': removed}, ran)

    answer = compare.compare(Held([]), HOLDER, DEFAULT, rows=rows)

    assert answer == {'status': 'ready', 'summary': {'projects': {'projects_checked': 1},
                                                     'members': {'members_checked': 3},
                                                     'settings': {'settings_checked': 1},
                                                     'rows': {'rows_checked': 1}},
                      'members_removed_in_default': ['sub-ada'], 'members_to_finish': 1}
    assert ran == list(PARTS)


def test_the_rows_part_is_the_two_sided_walk_at_the_runs_time_read_once(compare, monkeypatch):
    _stubbed(compare, monkeypatch, {}, [])
    seen: list[str] = []
    clock = iter(['2026-12-15T16:00:00+00:00', '2026-12-15T17:00:00+00:00'])

    def walked(_store: Any, ws: str, renew: Callable[[], bool], *, at: str) -> dict[str, Any]:
        seen.append(at)
        return {'status': 'ready'} if ws == DEFAULT and renew() else {'status': 'refused'}

    monkeypatch.setattr(compare, 'rollback_rows', walked)

    answer = compare.compare(Held([]), HOLDER, DEFAULT, now=lambda: next(clock))

    assert (answer.get('status'), seen) == ('ready', ['2026-12-15T16:00:00+00:00'])


def test_each_part_renews_the_rollbacks_own_hold(compare, monkeypatch):
    held = Held([])
    rows = _stubbed(compare, monkeypatch, {}, [])

    compare.compare(held, HOLDER, DEFAULT, rows=rows)

    assert held.renewed == [HOLDER] * len(PARTS)


@pytest.mark.parametrize(('fault', 'code'), [('throttle', 'ThrottlingException'), ('connection', 'EndpointConnectionError')])
def test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part(compare, monkeypatch, fault, code):
    from botocore.exceptions import BotoCoreError, ClientError, EndpointConnectionError

    def faulty(_store: Any, _ws: str, _renew: Callable[[], bool]) -> dict[str, Any]:
        if fault == 'throttle':
            raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'Query')
        raise EndpointConnectionError(endpoint_url='https://dynamodb')

    rows = _stubbed(compare, monkeypatch, {}, [])
    monkeypatch.setattr(compare.verify, 'verify_settings', faulty)

    answer = answered(lambda: compare.compare(Held([]), HOLDER, DEFAULT, rows=rows), (ClientError, BotoCoreError),
                      'a faulty part')

    assert answer == {'status': 'error', 'error_code': code, 'compare_step': 'settings'}


def test_a_lost_hold_is_the_parts_own_stop(compare, monkeypatch):
    """A part whose renewal fails answers lock_lost; the comparison names that part."""
    def members(_store: Any, _ws: str, renew: Callable[[], bool]) -> dict[str, Any]:
        return {'status': 'ready'} if renew() else {'status': 'refused', 'reason': 'lock_lost'}

    rows = _stubbed(compare, monkeypatch, {}, [])
    monkeypatch.setattr(compare.last_check, 'last_check_members', members)
    monkeypatch.setattr(compare.verify, 'verify_projects', lambda _s, _w, _r: {'status': 'ready'})

    answer = compare.compare(Held([False]), HOLDER, DEFAULT, rows=rows)

    assert answer == {'status': 'refused', 'reason': 'lock_lost', 'compare_step': 'members'}
