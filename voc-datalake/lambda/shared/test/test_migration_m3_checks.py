"""``scripts/workspaces/migration_m3_checks.py`` (7.603.00, piece 5d-1): M3's verify and step 7's last check, each
composed from its parts: the parts in order, the first stop named by its part, the verify's summary merged for the
mark, the last check's carries and notes kept by part, an AWS error the run's own, the hold renewed as the run's
holder, default's id given to every part. Each part's own rule is its module's tests'."""
from __future__ import annotations

import importlib
from collections.abc import Callable, Iterator
from types import ModuleType
from typing import Any

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, answered, loaded_script
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_m3_checks.py'
DEFAULT, HOLDER, AT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'migration-m3-run123', '2026-12-15T18:00:00+00:00'
VERIFY_PARTS = ('rows', 'projects', 'members', 'settings', 'objects_gone', 'objects')
LAST_CHECK_PARTS = ('rows', 'members', 'tokens')


@pytest.fixture(scope='module')
def checks() -> Iterator[ModuleType]:
    yield from loaded_script('migration_m3_checks', _SCRIPT,
                             (*LOADED_BY_MIGRATE_COPY, 'migration_m3_checks', 'migration_last_check',
                              'migration_last_check_tokens', 'migration_readback', 'migration_verify',
                              'migration_routes', 'migration_people', 'migration_quiet'))


class Held:
    """The held store, as far as the checks reach: its renewal, logged."""

    def __init__(self) -> None:
        self.renewed: list[str] = []

    def renew_lock(self, holder: str) -> bool:
        self.renewed.append(holder)
        return True


def _stubs(names: tuple[str, ...], answers: dict[str, dict[str, Any]], ran: list[str]) -> tuple[tuple[str, Any], ...]:
    """A part per name, logging it and answering ``answers[name]`` (ready with a count by default)."""
    def stub(name: str) -> Callable[..., Any]:
        def part(_store: Any, ws: str, renew: Callable[[], bool]) -> dict[str, Any]:
            assert (ws, renew()) == (DEFAULT, True)
            ran.append(name)
            return answers.get(name, {'status': 'ready', 'summary': {f'{name}_verified': 1}})
        return part
    return tuple((name, stub(name)) for name in names)


def test_the_verifys_parts_are_the_verify_modules_in_order(checks):
    parts = checks.verify_parts(at=AT)

    assert [name for name, _part in parts] == list(VERIFY_PARTS)
    assert [getattr(part, 'func', part) for _name, part in parts] == [
        checks.verify.verify_rows, checks.verify.verify_projects, checks.verify.verify_members,
        checks.verify.verify_settings, checks.verify.verify_objects_gone, checks.readback.verify_objects]
    assert [getattr(part, 'keywords', {}).get('at') for name, part in parts if name in ('rows', 'objects')] == [AT, AT]


def test_the_last_checks_parts_are_step_7s_in_order_the_tokens_on_the_routes_store(checks, monkeypatch):
    seen: list[tuple[Any, str, bytes]] = []
    renewals: list[Any] = []
    monkeypatch.setattr(checks.last_tokens, 'last_check_tokens',
                        lambda store, ws, key, renew: seen.append((store, ws, key)) or renewals.append(renew) or {
                            'status': 'ready'})
    routes_store = object()
    parts = checks.last_check_parts(routes_store, lambda ws: b'key-of-' + ws.encode(), at=AT)

    assert [name for name, _part in parts] == list(LAST_CHECK_PARTS)
    assert [getattr(part, 'func', part) for name, part in parts if name != 'tokens'] == [
        checks.last_check.last_check_rows, checks.last_check.last_check_members]
    assert getattr(parts[0][1], 'keywords', {}).get('at') == AT
    held = Held()
    parts[2][1](held, DEFAULT, lambda: held.renew_lock(HOLDER))
    assert seen == [(routes_store, DEFAULT, b'key-of-' + DEFAULT.encode())]
    assert len(renewals) == 1
    assert renewals[0]()
    assert held.renewed == [HOLDER]   # the run's own renewal, passed on


def test_a_parts_count_by_family_is_its_total_and_the_summary_is_the_marks(checks):
    """verify_objects_gone's note of processed copies due to expire is a count by family (migration_verify.py): the
    mark keeps counts only (migrate_mark.py summary_of), so it is the total."""
    summary_of = importlib.import_module('migrate_mark').summary_of   # the mark's own rule, scripts/workspaces/

    answers = {'objects_gone': {'status': 'ready', 'summary': {'objects_expired': {'processed': 2, 'raw': 1}}},
               'members': {'status': 'ready', 'summary': {'members_verified': 3, 'members_admin': 1,
                                                          'accounts_in_neither_group': 0}}}

    answer = checks.verify_all(Held(), HOLDER, DEFAULT, at=AT, parts=_stubs(VERIFY_PARTS, answers, []))

    assert (answer.get('summary') or {}).get('objects_expired') == 3
    assert summary_of(answer.get('summary')) == answer.get('summary')


@pytest.mark.parametrize('bad', [True, -1, None, 'not a count', {'processed': None}],
                         ids=['bool', 'negative', 'none', 'text', 'family-not-counts'])
def test_a_summary_value_that_is_no_count_is_left_for_the_mark_to_refuse_never_a_nought(checks, bad):
    summary_of = importlib.import_module('migrate_mark').summary_of
    answers = {'members': {'status': 'ready', 'summary': {'accounts_in_neither_group': bad}}}

    answer = checks.verify_all(Held(), HOLDER, DEFAULT, at=AT, parts=_stubs(VERIFY_PARTS, answers, []))

    assert (answer.get('summary') or {}).get('accounts_in_neither_group') == bad
    with pytest.raises(ValueError, match='counts and digests only'):
        summary_of(answer.get('summary'))


def test_a_name_two_parts_both_answer_refuses_never_one_count_over_another(checks):
    answers = {'rows': {'status': 'ready', 'summary': {'tables_verified': 2}},
               'objects': {'status': 'ready', 'summary': {'tables_verified': 5}}}

    answer = checks.verify_all(Held(), HOLDER, DEFAULT, at=AT, parts=_stubs(VERIFY_PARTS, answers, []))

    assert answer == {'status': 'refused', 'reason': 'summary_collides', 'verify_step': 'objects'}


def test_a_ready_verify_merges_its_parts_summaries_for_the_mark(checks):
    ran: list[str] = []

    answer = checks.verify_all(Held(), HOLDER, DEFAULT, at=AT, parts=_stubs(VERIFY_PARTS, {}, ran))

    assert answer == {'status': 'ready', 'summary': {f'{name}_verified': 1 for name in VERIFY_PARTS}}
    assert ran == list(VERIFY_PARTS)


@pytest.mark.parametrize('stopping', VERIFY_PARTS)
def test_the_first_verify_part_not_ready_is_the_verifys_answer_named(checks, stopping):
    ran: list[str] = []
    parts = _stubs(VERIFY_PARTS, {stopping: {'status': 'refused', 'reason': f'{stopping}_differ'}}, ran)

    answer = checks.verify_all(Held(), HOLDER, DEFAULT, at=AT, parts=parts)

    assert answer == {'status': 'refused', 'reason': f'{stopping}_differ', 'verify_step': stopping}
    assert ran == list(VERIFY_PARTS[:VERIFY_PARTS.index(stopping) + 1])


def test_a_ready_last_check_keeps_each_parts_summary_and_its_carries_and_notes(checks):
    answers = {'rows': {'status': 'ready', 'summary': {'tables_checked': 3},
                        'carried': [{'kind': 'unsubscribe'}], 'matched_in_default': {'participants': 1}},
               'members': {'status': 'ready', 'summary': {'members_checked': 2},
                           'members_removed_in_default': ['sub-ada']},
               'tokens': {'status': 'ready', 'summary': {'tokens_checked': 4}, 'carried': [{'kind': 'revoke'}]}}

    answer = checks.last_check_all(Held(), HOLDER, DEFAULT, parts=_stubs(LAST_CHECK_PARTS, answers, []))

    assert answer == {'status': 'ready',
                      'summary': {'rows': {'tables_checked': 3}, 'members': {'members_checked': 2},
                                  'tokens': {'tokens_checked': 4}},
                      'rows': {'carried': [{'kind': 'unsubscribe'}], 'matched_in_default': {'participants': 1}},
                      'members': {'members_removed_in_default': ['sub-ada']},
                      'tokens': {'carried': [{'kind': 'revoke'}]}}


@pytest.mark.parametrize('stopping', LAST_CHECK_PARTS)
def test_the_first_last_check_part_not_ready_is_its_answer_named(checks, stopping):
    ran: list[str] = []
    parts = _stubs(LAST_CHECK_PARTS, {stopping: {'status': 'refused', 'reason': f'{stopping}_differ'}}, ran)

    answer = checks.last_check_all(Held(), HOLDER, DEFAULT, parts=parts)

    assert answer == {'status': 'refused', 'reason': f'{stopping}_differ', 'last_check_step': stopping}
    assert ran == list(LAST_CHECK_PARTS[:LAST_CHECK_PARTS.index(stopping) + 1])


@pytest.mark.parametrize(('fault', 'code'), [('throttle', 'ThrottlingException'),
                                             ('connection', 'EndpointConnectionError')])
def test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part(checks, fault, code):
    from botocore.exceptions import BotoCoreError, ClientError, EndpointConnectionError

    def faulty(_store: Any, _ws: str, _renew: Callable[[], bool]) -> dict[str, Any]:
        if fault == 'throttle':
            raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'Scan')
        raise EndpointConnectionError(endpoint_url='https://dynamodb')

    parts = (*_stubs(('rows',), {}, []), ('members', faulty))

    verified = answered(lambda: checks.verify_all(Held(), HOLDER, DEFAULT, at=AT, parts=parts),
                        (ClientError, BotoCoreError), 'a faulty verify part')
    checked = answered(lambda: checks.last_check_all(Held(), HOLDER, DEFAULT, parts=parts),
                       (ClientError, BotoCoreError), 'a faulty last check part')

    assert verified == {'status': 'error', 'error_code': code, 'verify_step': 'members'}
    assert checked == {'status': 'error', 'error_code': code, 'last_check_step': 'members'}


def test_every_part_renews_the_runs_own_hold(checks):
    held = Held()

    checks.verify_all(held, HOLDER, DEFAULT, at=AT, parts=_stubs(VERIFY_PARTS, {}, []))
    checks.last_check_all(held, HOLDER, DEFAULT, parts=_stubs(LAST_CHECK_PARTS, {}, []))

    assert held.renewed == [HOLDER] * (len(VERIFY_PARTS) + len(LAST_CHECK_PARTS))
