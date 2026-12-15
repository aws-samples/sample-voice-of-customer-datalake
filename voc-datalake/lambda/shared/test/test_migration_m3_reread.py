"""(7.603.00, piece 5d-2; voc-lead's 17:24 of 12-15, (a)) scripts/workspaces/migration_m3_checks.py
``reread_participants``: the participants read again right before step 7 marks itself begun. After M2's step, the
delta pass and step 7's last check, against moto through the store's real wiring: an unsubscribe since the last
check is carried and named (default's copy re-copied); any other difference stops, writing nothing; an AWS error is
the run's own."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import ModuleType, SimpleNamespace
from typing import Any, Final

import pytest

from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    answered,
    copy_deployment,
    loaded_script,
    rows_by_key,
    run_copy_step,
)
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_m3_checks.py'
HOLDER: Final = 'migration-m3-reread1'
FREEZE: Final = '2026-12-08T09:00:00+00:00'
AT: Final = '2027-01-02T00:00:00+00:00'
PERSON: Final = {'pk': 'PERSON#per_1', 'sk': 'META', 'email': 'pat@example.com', 'status': 'active',
                 'gsi1pk': 'PEOPLE', 'gsi1sk': 'pat@example.com', 'updated_at': '2026-12-01T00:00:00+00:00'}
LIST: Final = {'pk': 'LIST#lst_1', 'sk': 'META', 'name': 'Beta testers', 'gsi1pk': 'LISTS', 'gsi1sk': 'beta testers'}


@pytest.fixture(scope='module')
def checks() -> Iterator[ModuleType]:
    yield from loaded_script('migration_m3_checks', _SCRIPT,
                             (*LOADED_BY_MIGRATE_COPY, 'migration_m3_checks', 'migration_last_check',
                              'migration_last_check_tokens', 'migration_readback', 'migration_verify',
                              'migration_routes', 'migration_people', 'migration_quiet'))


class Held:
    """The held M2 store, its renewal the run's (logged)."""

    def __init__(self, store: Any) -> None:
        self.store, self.renewed = store, []

    def __getattr__(self, name: str) -> Any:
        return getattr(self.store, name)

    def renew_lock(self, holder: str) -> bool:
        self.renewed.append(holder)
        return True


@pytest.fixture
def world(checks) -> Iterator[SimpleNamespace]:
    """M2's participants step, the delta pass, then step 7's last check (nothing changed: nothing carried)."""
    m2 = checks.m2
    for found in copy_deployment(m2, (), tables={'voc-participants': [dict(PERSON), dict(LIST)]}):
        assert run_copy_step(m2, 'participants', found.store, HOLDER).get('status') == 'ready'
        delta = dataclasses.replace(found.store, delta=FREEZE)
        assert run_copy_step(m2, 'participants', delta, HOLDER).get('status') == 'ready'
        checked = checks.last_check.last_check_rows(delta, found.ws, lambda: True, at=AT,
                                                    steps={'participants': m2.COPY_STEPS['participants']})
        assert checked.get('status') == 'ready', checked
        yield SimpleNamespace(store=delta, ws=found.ws, participants=found.tables['voc-participants'],
                              workspaces=found.workspaces)


def _reread(checks: ModuleType, world: Any) -> dict[str, Any]:
    return checks.reread_participants(Held(world.store), HOLDER, world.ws, at=AT)


def test_an_unsubscribe_after_the_last_check_is_carried_and_named(checks, world):
    world.participants.put_item(Item={**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-12-08T10:00:00+00:00',
                                      'updated_at': '2026-12-08T10:00:00+00:00'})

    answer = _reread(checks, world)

    assert (answer.get('status'), answer.get('carried')) == ('ready', [
        {'kind': 'unsubscribe', 'table': 'voc-participants', 'key': {'pk': 'PERSON#per_1', 'sk': 'META'},
         'recopied': True}])
    copy = world.participants.get_item(Key={'pk': f'WS#{world.ws}#PERSON#per_1', 'sk': 'META'}, ConsistentRead=True)
    assert copy.get('Item', {}).get('status') == 'unsubscribed'


def test_any_other_difference_stops_writing_nothing_an_unsubscribe_beside_it_not_carried(checks, world):
    """Judged whole first: an unsubscribe beside a rename is no carry, its copy and its record never written."""
    world.participants.put_item(Item={**LIST, 'name': 'Renamed by hand'})
    world.participants.put_item(Item={**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-12-08T10:00:00+00:00',
                                      'updated_at': '2026-12-08T10:00:00+00:00'})
    before = (rows_by_key(world.participants), rows_by_key(world.workspaces))

    answer = _reread(checks, world)

    assert answer.get('reason') == 'last_check_differs'
    assert (rows_by_key(world.participants), rows_by_key(world.workspaces)) == before


def test_an_unsubscribe_the_last_check_carried_is_named_again_carried_earlier(checks, world):
    """Carried by the last check, then read again: named, carried_earlier, nothing re-copied."""
    world.participants.put_item(Item={**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-12-08T10:00:00+00:00',
                                      'updated_at': '2026-12-08T10:00:00+00:00'})
    checked = checks.last_check.last_check_rows(world.store, world.ws, lambda: True, at=AT,
                                                steps={'participants': checks.m2.COPY_STEPS['participants']})
    assert [carry.get('carried_earlier') for carry in checked.get('carried') or ()] == [None]

    answer = _reread(checks, world)

    assert [carry.get('carried_earlier') for carry in answer.get('carried') or ()] == [True]


def test_the_reread_renews_the_runs_own_hold(checks, world):
    held = Held(world.store)

    assert checks.reread_participants(held, HOLDER, world.ws, at=AT).get('status') == 'ready'
    assert held.renewed
    assert set(held.renewed) == {HOLDER}


def test_an_aws_error_in_the_reread_is_the_runs_own(checks, world, monkeypatch):
    from botocore.exceptions import ClientError

    def throttled(*_args: Any, **_kwargs: Any) -> Any:
        raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'Scan')

    monkeypatch.setattr(checks.last_check, 'last_check_rows', throttled)

    assert answered(lambda: _reread(checks, world), ClientError, 'a throttled reread') == {
        'status': 'error', 'error_code': 'ThrottlingException'}
