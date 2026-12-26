"""(7.616.00) "Use Fable for the judgement seats" (engineering/judgement_fable.py; voc-lead's 2026-12-18 07:25 item 3):
off keeps the interim (Opus natively, the Kiro pick on Kiro); on runs Fable natively only where the deployment runs
Fable at all (7.614.00's ``aws_review``), else keeps Opus with the reason shown; a role's own choice and a run's choice
win. On Kiro a seat keeps its Kiro pick (8.00.00: Fable native-only by design, the owner's 2026-12-26 decision),
whatever the key's listing names: 7.616.00's listed Fable on Kiro was removed, and its ``kiro-fable:`` mark is refused
on Kiro as any other choice naming Fable."""
from __future__ import annotations

import json
from typing import Any

import pytest
from botocore.exceptions import ClientError

from engineering import judgement_fable
from engineering.judgement_fable import NATIVE_ONLY, SEATS, Setting, applied
from engineering.runtime import handler, harness_switch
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
#: The mark 7.616.00 to 8.00.00 gave a judgement seat's listed Fable on Kiro (a run started before 8.00.00 may hold it).
FORMER_MARK = 'kiro-fable:claude-fable-5.2'
ON = Setting(on=True, by='alice', at='2026-12-18T11:00:00+00:00')


def _kiro(roles: str = 'kiro', **extra: str) -> dict[str, str]:
    return {'ENGINEERING_HARNESS': roles, 'ENGINEERING_KIRO_KEY_PARAMETER': PARAMETER, **extra}


def test_the_seats_are_the_cards_whose_kiro_main_is_opus() -> None:
    found = {card['id'] for card in engineering_templates.bundle()['agents']
             if (card.get('kiro') or {}).get('main') == 'claude-opus-5.5'}
    assert found == SEATS


def test_off_keeps_the_interim_on_both_harnesses() -> None:
    assert (applied(Setting(), RETAINED), applied(Setting(), _kiro(**RETAINED))) == (
        judgement_fable.Applied(), judgement_fable.Applied())


def test_on_with_aws_review_runs_fable_natively_on_every_seat_and_nothing_else() -> None:
    assert applied(ON, RETAINED).choices == dict.fromkeys(sorted(SEATS), 'fable')


@pytest.mark.parametrize(('env', 'said'), [
    (PRICED, 'aws_review'),
    ({**PRICED, 'ENGINEERING_FABLE_RETENTION': 'default'}, 'default'),
    ({**RETAINED, 'BEDROCK_INFERENCE_SCOPE': 'eu'}, 'eu'),
], ids=['none-recorded', 'default', 'eu'])
def test_on_without_aws_review_keeps_opus_and_says_why(env: dict[str, str], said: str) -> None:
    found = applied(ON, env)
    assert (found.choices, sorted(found.reasons), all(said in reason for reason in found.reasons.values())) == (
        {}, sorted(SEATS), True)


def test_on_kiro_every_seat_keeps_its_kiro_pick_and_says_fable_is_native_only() -> None:
    # (even with aws_review recorded: the retention mode holds the native harness's Bedrock calls, never Kiro's)
    found = applied(ON, _kiro(**RETAINED))
    assert (found.choices, found.reasons) == ({}, dict.fromkeys(sorted(SEATS), NATIVE_ONLY))


def test_seats_split_between_the_harnesses_each_take_their_own_rule() -> None:
    found = applied(ON, _kiro('kiro:hunter', **RETAINED))
    assert ('hunter' in found.choices, found.reasons.get('hunter'), found.choices['coordinator']) == (
        False, NATIVE_ONLY, 'fable')


@pytest.mark.parametrize('choice', ['fable', FORMER_MARK], ids=['fable', 'the-former-mark'])
def test_no_fable_ever_runs_on_kiro_for_any_role(choice: str) -> None:
    for role in ('hunter', 'fixer'):
        with pytest.raises(RuntimeRefused, match='runs only on the native harness'):
            harness_switch.with_model(ARGV, role, _kiro(), choice)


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


def test_a_start_on_kiro_with_the_setting_on_gives_no_seat_fable(monkeypatch: pytest.MonkeyPatch) -> None:
    """On, with every seat on Kiro and aws_review recorded: the seats keep their Kiro pick (no choice), and the start
    reads no listing of the key's models."""
    monkeypatch.setattr(handler, '_role_model_choices', dict)
    monkeypatch.setattr(handler, '_judgement_fable', lambda: ON)
    for name, value in _kiro(**RETAINED).items():
        monkeypatch.setenv(name, value)
    assert handler._start_models({}, '') == ('', {})


def test_a_choice_naming_the_former_mark_is_refused_at_a_start_on_kiro(monkeypatch: pytest.MonkeyPatch) -> None:
    """A run's choice (or a stored one, a run started before 8.00.00) naming the former mark names Fable: refused for a
    role on Kiro, as every choice naming Fable is."""
    monkeypatch.setattr(handler, '_role_model_choices', dict)
    monkeypatch.setattr(handler, '_judgement_fable', Setting)
    for name, value in _kiro().items():
        monkeypatch.setenv(name, value)
    with pytest.raises(RuntimeRefused, match='runs on Kiro'):
        handler._start_models({'model_choice': FORMER_MARK}, '')


class _FailingTable:
    def get_item(self, **_kwargs: Any) -> Any:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'no'}}, 'GetItem')


def test_a_setting_read_that_fails_refuses_the_start_in_its_words(monkeypatch: pytest.MonkeyPatch) -> None:
    """voc-eval2's 11:21: the setting's read failing refuses the start (StartReadFailed), never a start as if it were
    off."""
    monkeypatch.setattr(handler, '_role_model_choices', dict)
    monkeypatch.setenv('ENGINEERING_SETTINGS_TABLE', 'voc-agents')
    for name, value in _kiro().items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(handler, '_settings_table', lambda _name: _FailingTable())
    with pytest.raises(handler.StartReadFailed, match="the judgement seats' Fable setting could not be read"):
        handler._start_models({}, '')


def test_the_settings_row_reads_off_when_absent_or_off_its_shape() -> None:
    rows: list[Any] = [None, {}, {'on': 'yes'}, {'on': True, 'by': 'alice', 'at': 'then'}]
    assert [judgement_fable.read_setting(row).on for row in rows] == [False, False, False, True]
