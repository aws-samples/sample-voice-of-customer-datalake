"""(7.616.00) "Use Fable for the judgement seats" (engineering/judgement_fable.py; voc-lead's 2026-12-18 07:25 item 3):
off keeps the interim (Opus natively, the Kiro pick on Kiro); on runs Fable natively only where the deployment runs
Fable at all (7.614.00's ``aws_review``), else keeps Opus with the reason shown; on Kiro only once the key's listing
names a Fable model (the mark, ``KIRO_FABLE``, a seat's alone); a role's own choice and a run's choice win."""
from __future__ import annotations

import json
from typing import Any

import pytest
from botocore.exceptions import ClientError

from engineering import judgement_fable
from engineering.judgement_fable import KIRO_FABLE, SEATS, Setting, applied
from engineering.runtime import egress, handler, harness_switch
from engineering.runtime.harness import model_choice
from engineering.runtime.harness.skills import HARNESS_ENTRY
from engineering.runtime.interface import RuntimeRefused
from shared import engineering_templates
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

# (the engineering pickers read the model check's row (engineering/model_choices.py failing_now): the deployment's
# tables under moto, empty, so the read meets no check, never AWS)
pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

FABLE = 'global.anthropic.claude-fable-5-2'
OPUS = 'global.anthropic.claude-opus-5-5'
ARGV = (*HARNESS_ENTRY, '--adapter', 'converse', '--model', OPUS)
PARAMETER = '/voc/engineering-kiro/api-key'
PRICED = {'ENGINEERING_MODEL_PRICES': json.dumps({FABLE: {'input': '8', 'output': '40'}})}
RETAINED = {'ENGINEERING_FABLE_RETENTION': 'aws_review', **PRICED}
LISTED_FABLE = ['claude-opus-5.5', 'claude-fable-5.2', 'claude-sonnet-5.5']
ON = Setting(on=True, by='alice', at='2026-12-18T11:00:00+00:00')


def _kiro(roles: str = 'kiro', **extra: str) -> dict[str, str]:
    return {'ENGINEERING_HARNESS': roles, 'ENGINEERING_KIRO_KEY_PARAMETER': PARAMETER, **extra}


def test_the_seats_are_the_cards_whose_kiro_main_is_opus() -> None:
    found = {card['id'] for card in engineering_templates.bundle()['agents']
             if (card.get('kiro') or {}).get('main') == 'claude-opus-5.5'}
    assert found == SEATS


def test_off_keeps_the_interim_on_both_harnesses() -> None:
    assert (applied(Setting(), RETAINED, LISTED_FABLE), applied(Setting(), _kiro(**RETAINED), LISTED_FABLE)) == (
        judgement_fable.Applied(), judgement_fable.Applied())


def test_on_with_aws_review_runs_fable_natively_on_every_seat_and_nothing_else() -> None:
    assert applied(ON, RETAINED, []).choices == dict.fromkeys(sorted(SEATS), 'fable')


@pytest.mark.parametrize(('env', 'said'), [
    (PRICED, 'aws_review'),
    ({**PRICED, 'ENGINEERING_FABLE_RETENTION': 'default'}, 'default'),
    ({**RETAINED, 'BEDROCK_INFERENCE_SCOPE': 'eu'}, 'eu'),
], ids=['none-recorded', 'default', 'eu'])
def test_on_without_aws_review_keeps_opus_and_says_why(env: dict[str, str], said: str) -> None:
    found = applied(ON, env, [])
    assert (found.choices, sorted(found.reasons), all(said in reason for reason in found.reasons.values())) == (
        {}, sorted(SEATS), True)


def test_on_kiro_with_a_listed_fable_the_seat_runs_that_name() -> None:
    assert applied(ON, _kiro(), LISTED_FABLE).choices == dict.fromkeys(sorted(SEATS), KIRO_FABLE + 'claude-fable-5.2')


def test_on_kiro_without_a_listed_fable_the_seat_keeps_its_kiro_pick_and_says_why() -> None:
    found = applied(ON, _kiro(), ['claude-opus-5.5', 'claude-sonnet-5.5'])
    assert (found.choices, set(found.reasons.values())) == ({}, {judgement_fable.NO_LISTED_FABLE})


def test_seats_split_between_the_harnesses_each_take_their_own_rule() -> None:
    found = applied(ON, _kiro('kiro:hunter', **RETAINED), LISTED_FABLE)
    assert (found.choices['hunter'], found.choices['coordinator']) == (KIRO_FABLE + 'claude-fable-5.2', 'fable')


def test_a_seats_mark_runs_its_listed_name_on_kiro() -> None:
    argv, model = harness_switch.with_model(ARGV, 'hunter', _kiro(), KIRO_FABLE + 'claude-fable-5.2')
    assert (model, argv[argv.index('--kiro-model') + 1]) == ('claude-fable-5.2', 'claude-fable-5.2')


def test_the_mark_with_no_name_is_refused_on_kiro_even_for_a_seat() -> None:
    """voc-eval2's 11:51: the mark alone names no Kiro model, so a seat would run Kiro's default: refused instead."""
    with pytest.raises(RuntimeRefused, match='only a judgement seat'):
        harness_switch.with_model(ARGV, 'hunter', _kiro(), KIRO_FABLE)


def test_a_persons_fable_on_kiro_with_no_listed_fable_is_refused() -> None:
    """(8.00.00) A person's Fable on Kiro runs the key's listed Fable name: with none listed, refused, never a guess."""
    with pytest.raises(RuntimeRefused, match="this key's models list none"):
        harness_switch.with_model(ARGV, 'hunter', _kiro(), 'fable', ['claude-opus-5.5', 'claude-sonnet-5.5'])


def test_a_seats_kiro_fable_is_never_run_natively() -> None:
    with pytest.raises(RuntimeRefused):
        harness_switch.with_model(ARGV, 'hunter', RETAINED, KIRO_FABLE + 'claude-fable-5.2')


def test_a_start_applies_the_setting_under_the_roles_own_choices(monkeypatch: pytest.MonkeyPatch) -> None:
    """At a first start the seats' Fable joins the roles' choices; a role's own Registry choice wins."""
    monkeypatch.setattr(handler, '_role_model_choices', lambda: {'hunter': 'sonnet'})
    monkeypatch.setattr(handler, '_judgement_fable', lambda: ON)
    for name, value in RETAINED.items():
        monkeypatch.setenv(name, value)
    _choice, roles = handler._start_models({}, '')
    assert (roles['hunter'], roles['coordinator'], 'fixer' in roles) == ('sonnet', 'fable', False)


def test_a_start_with_the_setting_off_is_as_before(monkeypatch: pytest.MonkeyPatch) -> None:
    """Off, where on would give every native seat Fable (`aws_review` recorded): the plain start, no seat's Fable."""
    monkeypatch.setattr(handler, '_role_model_choices', lambda: {'hunter': 'sonnet'})
    monkeypatch.setattr(handler, '_judgement_fable', Setting)
    for name, value in RETAINED.items():
        monkeypatch.setenv(name, value)
    assert handler._start_models({}, '') == ('', {'hunter': 'sonnet'})


def test_a_start_with_the_setting_off_reads_no_kiro_listing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Off, with every seat on Kiro: the start never reads the key's listing, so one that cannot be read refuses
    nothing, and the seats keep their Kiro pick."""
    def unread() -> list[str]:
        raise handler.StartReadFailed("the Kiro key's models could not be read: start the run again")

    monkeypatch.setattr(handler, '_role_model_choices', dict)
    monkeypatch.setattr(handler, '_judgement_fable', Setting)
    monkeypatch.setattr(handler, '_kiro_listed', unread)
    for name, value in _kiro().items():
        monkeypatch.setenv(name, value)
    assert handler._start_models({}, '') == ('', {})


def test_a_start_on_kiro_with_a_listed_fable_passes_its_own_check(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(handler, '_role_model_choices', dict)
    monkeypatch.setattr(handler, '_judgement_fable', lambda: ON)
    monkeypatch.setattr(handler, '_kiro_listed', lambda: LISTED_FABLE)
    for name, value in _kiro().items():
        monkeypatch.setenv(name, value)
    _choice, roles = handler._start_models({}, '')
    assert roles == dict.fromkeys(sorted(SEATS), KIRO_FABLE + 'claude-fable-5.2')


def test_a_key_of_another_kiro_region_runs_the_fable_name_its_listing_gives(monkeypatch: pytest.MonkeyPatch) -> None:
    """8.00.00 (-c engineeringKiroRegion): a key of another Kiro region lists its models there (the listing's VM and
    the session both reach that region's hosts); the seat's start choice and its launch's --kiro-model are the name
    that listing gives, as it spells it, never a name of us-east-1's."""
    listed_fable = 'Claude-Fable-5.2-Preview'
    listed = ['claude-opus-5.5', listed_fable, 'claude-sonnet-5.5']
    monkeypatch.setattr(handler, '_role_model_choices', dict)
    monkeypatch.setattr(handler, '_judgement_fable', lambda: ON)
    monkeypatch.setattr(handler, '_kiro_listed', lambda: listed)
    for name, value in _kiro(ENGINEERING_KIRO_REGION='eu-central-1').items():
        monkeypatch.setenv(name, value)
    _choice, roles = handler._start_models({}, '')
    assert roles == dict.fromkeys(sorted(SEATS), KIRO_FABLE + listed_fable)
    argv, model = harness_switch.with_model(ARGV, 'hunter', _kiro(), roles['hunter'])
    assert (model, argv[argv.index('--kiro-model') + 1]) == (listed_fable, listed_fable)
    assert egress.kiro_service_hosts(handler._kiro_region()) == ('management.eu-central-1.kiro.dev',
                                                                 'runtime.eu-central-1.kiro.dev')


def test_the_mark_is_never_a_persons_choice(monkeypatch: pytest.MonkeyPatch) -> None:
    """voc-eval2's 11:21: a run's choice (or a stored one) naming the mark is refused at the start, setting or not."""
    monkeypatch.setattr(handler, '_role_model_choices', dict)
    monkeypatch.setattr(handler, '_judgement_fable', Setting)
    for name, value in _kiro().items():
        monkeypatch.setenv(name, value)
    with pytest.raises(RuntimeRefused):
        handler._start_models({'model_choice': KIRO_FABLE + 'claude-fable-5.2'}, '')
    with pytest.raises(model_choice.ModelChoiceError):
        model_choice.checked(KIRO_FABLE + 'claude-fable-5.2')


def test_the_mark_for_a_role_that_is_no_judgement_seat_is_refused_on_kiro() -> None:
    with pytest.raises(RuntimeRefused, match='only a judgement seat'):
        harness_switch.with_model(ARGV, 'fixer', _kiro(), KIRO_FABLE + 'claude-fable-5.2')


class _FailingTable:
    def get_item(self, **_kwargs: Any) -> Any:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'no'}}, 'GetItem')


@pytest.mark.parametrize('failing', ['setting', 'listing'])
def test_a_read_that_fails_refuses_the_start_in_its_words(monkeypatch: pytest.MonkeyPatch, failing: str) -> None:
    """voc-eval2's 11:21: the setting's read, and the listing's (a seat on Kiro with the setting on), each failing,
    refuse the start (StartReadFailed), never a start as if it were off or nothing were listed."""
    monkeypatch.setattr(handler, '_role_model_choices', dict)
    monkeypatch.setenv('ENGINEERING_SETTINGS_TABLE', 'voc-agents')
    for name, value in _kiro().items():
        monkeypatch.setenv(name, value)
    if failing == 'setting':
        monkeypatch.setattr(handler, '_settings_table', lambda _name: _FailingTable())
        said = "the judgement seats' Fable setting could not be read"
    else:
        monkeypatch.setattr(handler, '_judgement_fable', lambda: ON)
        monkeypatch.setattr(handler, '_settings_table', lambda _name: _FailingTable())
        said = "the Kiro key's models could not be read"
    with pytest.raises(handler.StartReadFailed, match=said):
        handler._start_models({}, '')


def test_the_settings_row_reads_off_when_absent_or_off_its_shape() -> None:
    rows: list[Any] = [None, {}, {'on': 'yes'}, {'on': True, 'by': 'alice', 'at': 'then'}]
    assert [judgement_fable.read_setting(row).on for row in rows] == [False, False, False, True]
