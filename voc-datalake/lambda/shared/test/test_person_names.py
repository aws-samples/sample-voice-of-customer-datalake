"""The knowledge routes' approver names (the KB-1 P3, shared/person_names.py): a person's sub resolved to the name the
pool holds at answer time, never stored; cached per container for a short time; at most ``MAX_NAMES`` people an
answer; a failed or unknown look-up answers no name, so the screen shows the sub, and never fails the answer."""
from __future__ import annotations

from typing import Any

import pytest
from botocore.exceptions import ClientError, NoRegionError

from shared import person_names
from shared.person_names import (
    BUDGET_SECONDS,
    CALL_SECONDS,
    MAX_CACHED,
    MAX_NAMES,
    PAUSE_SECONDS,
    TTL_SECONDS,
    PersonNames,
    cognito_lookup,
)

SUB_A = '11111111-1111-4111-8111-111111111111'
SUB_B = '22222222-2222-4222-8222-222222222222'


class Lookup:
    """A sub's name from ``known``; each call kept; ``fails`` raises a Cognito error."""

    def __init__(self, known: dict[str, str | None], *, fails: bool = False) -> None:
        self.known, self.fails, self.asked = known, fails, []

    def __call__(self, sub: str) -> str | None:
        self.asked.append(sub)
        if self.fails:
            raise ClientError({'Error': {'Code': 'TooManyRequestsException', 'Message': 'slow down'}}, 'ListUsers')
        return self.known.get(sub)


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_a_known_sub_is_named_and_an_unknown_one_is_not() -> None:
    names = PersonNames(Lookup({SUB_A: 'Ada Example'}))
    assert names.names([SUB_A, SUB_B]) == {SUB_A: 'Ada Example'}


def test_a_failed_look_up_names_nobody_and_pauses_the_asking_then_asks_again() -> None:
    lookup, clock = Lookup({SUB_A: 'Ada Example'}, fails=True), Clock()
    names = PersonNames(lookup, clock=clock)
    assert names.names([SUB_A]) == {}
    lookup.fails = False
    clock.now += PAUSE_SECONDS - 1
    assert names.names([SUB_A]) == {}
    assert lookup.asked == [SUB_A]
    clock.now += 1
    assert names.names([SUB_A]) == {SUB_A: 'Ada Example'}
    assert lookup.asked == [SUB_A, SUB_A]


def test_a_name_is_kept_for_the_ttl_then_read_again() -> None:
    lookup, clock = Lookup({SUB_A: 'Ada Example'}), Clock()
    names = PersonNames(lookup, clock=clock)
    names.names([SUB_A])
    clock.now += TTL_SECONDS - 1
    names.names([SUB_A, SUB_A])
    assert lookup.asked == [SUB_A]
    lookup.known[SUB_A] = None  # (the account erased meanwhile)
    clock.now += 1
    assert names.names([SUB_A]) == {}
    assert lookup.asked == [SUB_A, SUB_A]


def test_one_answer_asks_for_at_most_max_names_people() -> None:
    lookup = Lookup({})
    subs = [f'{index:08d}-1111-4111-8111-111111111111' for index in range(MAX_NAMES + 5)]
    PersonNames(lookup).names(subs + subs)
    assert lookup.asked == subs[:MAX_NAMES]


def test_the_cache_holds_at_most_max_cached_people() -> None:
    names = PersonNames(Lookup({}))
    for start in range(0, MAX_CACHED + MAX_NAMES, MAX_NAMES):
        names.names([f'{index:08d}-1111-4111-8111-111111111111' for index in range(start, start + MAX_NAMES)])
    assert len(names.cached) <= MAX_CACHED


def test_an_empty_or_missing_sub_is_never_asked() -> None:
    lookup = Lookup({})
    assert PersonNames(lookup).names(['', None]) == {}
    assert lookup.asked == []


class Cognito:
    def __init__(self, users: list[dict[str, Any]]) -> None:
        self.users, self.filters = users, []

    def list_users(self, **kwargs: Any) -> dict[str, Any]:
        self.filters.append((kwargs['UserPoolId'], kwargs['Filter']))
        return {'Users': self.users}


def _user(**attrs: str) -> dict[str, Any]:
    return {'Attributes': [{'Name': name, 'Value': value} for name, value in {'sub': SUB_A, **attrs}.items()]}


def test_cognito_names_the_person_by_name_else_their_address() -> None:
    named = Cognito([_user(name='Ada Example', email='ada@example.com')])
    assert cognito_lookup(named, 'pool-1')(SUB_A) == 'Ada Example'
    assert named.filters == [('pool-1', f'sub = "{SUB_A}"')]
    assert cognito_lookup(Cognito([_user(email='ada@example.com')]), 'pool-1')(SUB_A) == 'ada@example.com'
    assert cognito_lookup(Cognito([]), 'pool-1')(SUB_A) is None


def test_a_sub_that_cannot_be_one_is_never_sent_to_cognito() -> None:
    cognito = Cognito([_user(name='Ada Example')])
    assert cognito_lookup(cognito, 'pool-1')('admin-sub" or email ^= "') is None
    assert cognito.filters == []


def test_without_a_pool_nobody_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('APPROVER_NAMES_USER_POOL_ID', raising=False)
    monkeypatch.setattr(person_names, '_resolver', None)
    assert person_names.resolver().names([SUB_A]) == {}


def test_with_its_pool_the_container_asks_that_pool_once_per_person(monkeypatch: pytest.MonkeyPatch) -> None:
    cognito = Cognito([_user(name='Ada Example')])
    monkeypatch.setenv('APPROVER_NAMES_USER_POOL_ID', 'pool-9')
    monkeypatch.setenv('USER_POOL_ID', 'another-pool')
    monkeypatch.setattr(person_names, '_resolver', None)
    monkeypatch.setattr(person_names, '_client', lambda: cognito)
    assert person_names.resolver().names([SUB_A]) == {SUB_A: 'Ada Example'}
    assert person_names.resolver().names([SUB_A]) == {SUB_A: 'Ada Example'}
    assert cognito.filters == [('pool-9', f'sub = "{SUB_A}"')]


def test_a_client_that_cannot_be_made_names_nobody_and_is_tried_again(monkeypatch: pytest.MonkeyPatch) -> None:
    made: list[str] = []

    def broken() -> Any:
        made.append('tried')
        raise NoRegionError
    monkeypatch.setenv('APPROVER_NAMES_USER_POOL_ID', 'pool-9')
    monkeypatch.setattr(person_names, '_resolver', None)
    monkeypatch.setattr(person_names, '_client', broken)
    assert person_names.resolver().names([SUB_A]) == {}
    assert person_names.resolver().names([SUB_A]) == {}
    assert made == ['tried', 'tried']


def test_the_look_up_client_never_retries_and_one_call_fits_its_timeouts() -> None:
    config = vars(person_names.LOOKUP_CONFIG)
    assert (config['retries'], config['connect_timeout'] + config['read_timeout']) == (
        {'max_attempts': 1, 'mode': 'standard'}, CALL_SECONDS)
    assert CALL_SECONDS <= BUDGET_SECONDS


def test_an_answer_stops_asking_at_its_first_failure() -> None:
    lookup = Lookup({SUB_B: 'Bea Example'}, fails=True)
    assert PersonNames(lookup).names([SUB_A, SUB_B]) == {}
    assert lookup.asked == [SUB_A]


def test_a_call_starts_only_while_it_can_end_within_the_budget() -> None:
    clock, asked = Clock(), []

    def slow(sub: str) -> str | None:
        asked.append(sub)
        clock.now += 1.5   # (each call takes 1.5 s: a second one could end past the budget)
        return {SUB_A: 'Ada Example', SUB_B: 'Bea Example'}[sub]
    names = PersonNames(slow, clock=clock)
    assert names.names([SUB_A, SUB_B]) == {SUB_A: 'Ada Example'}
    assert asked == [SUB_A]


def test_a_kept_name_is_answered_whatever_the_budget_or_the_pause() -> None:
    lookup, clock = Lookup({SUB_A: 'Ada Example'}), Clock()
    names = PersonNames(lookup, clock=clock)
    names.names([SUB_A])
    lookup.fails = True
    assert names.names([SUB_B, SUB_A]) == {SUB_A: 'Ada Example'}   # (SUB_B's look-up fails: the pause starts)
    assert names.names([SUB_A, SUB_B]) == {SUB_A: 'Ada Example'}
    assert lookup.asked == [SUB_A, SUB_B]


def test_any_failed_look_up_pauses_the_asking() -> None:
    clock, asked = Clock(), []

    def odd(sub: str) -> str | None:
        asked.append(sub)
        raise KeyError('Users')
    names = PersonNames(odd, clock=clock)
    assert names.names([SUB_A, SUB_B]) == {}
    clock.now += 1
    assert names.names([SUB_B]) == {}
    assert asked == [SUB_A]


def test_calls_that_each_take_one_second_fit_twice_in_the_budget() -> None:
    clock, asked = Clock(), []

    def steady(sub: str) -> str | None:
        asked.append(sub)
        clock.now += 1.0
        return None
    PersonNames(steady, clock=clock).names([SUB_A, SUB_B, '33333333-3333-4333-8333-333333333333'])
    assert asked == [SUB_A, SUB_B]
