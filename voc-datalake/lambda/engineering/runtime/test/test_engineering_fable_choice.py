"""(7.607.00) The agents' own model and the Kiro-only choices: ``fable`` (Fable 5.2) as a person's choice runs on the
native harness where the deployment grants it (the global inference scope, never eu) and prices it; (8.00.00) for a
role on Kiro it runs the Fable model the Kiro key's listing names, and is refused while the listing names none
(test_engineering_fable_on_kiro.py has the listed path); ``sol``,
``terra`` and ``luna`` (GPT 5.6 through kiro-cli) run only on Kiro, refused on the native harness in their own words,
at the launch, the Registry's save and the run's start."""
from __future__ import annotations

import json

import pytest

from engineering import model_choices
from engineering.runtime import handler, harness_switch
from engineering.runtime.harness import model_choice
from engineering.runtime.harness.kiro_pin import KIRO_CHOICES, kiro_model
from engineering.runtime.harness.skills import HARNESS_ENTRY
from engineering.runtime.interface import RuntimeRefused
from shared.model_config import AGENT_ONLY_MODEL_IDS, ALLOWED_MODEL_IDS, agent_model_ids
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

# (the engineering pickers read the model check's row (engineering/model_choices.py failing_now): the deployment's
# tables under moto, empty, so the read meets no check, never AWS)
pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

FABLE = 'global.anthropic.claude-fable-5-2'
SONNET = 'global.anthropic.claude-sonnet-5-5'
ARGV = (*HARNESS_ENTRY, '--adapter', 'converse', '--model', SONNET)
PARAMETER = '/voc/engineering-kiro/api-key'
PRICED = json.dumps({FABLE: {'input': '8', 'output': '40'}})
KIRO = {'ENGINEERING_HARNESS': 'kiro', 'ENGINEERING_KIRO_KEY_PARAMETER': PARAMETER}
#: (7.614.00) The account's data retention as the retention resource read it back: Fable runs only at aws_review.
RETAINED = {'ENGINEERING_FABLE_RETENTION': 'aws_review'}


def _env(**extra: str) -> dict[str, str]:
    return {'ENGINEERING_KIRO_KEY_PARAMETER': PARAMETER, **extra}


def test_fable_is_the_agents_own_never_on_a_settings_surface_and_granted_only_in_the_global_scope():
    assert {FABLE} == AGENT_ONLY_MODEL_IDS
    assert FABLE not in ALLOWED_MODEL_IDS
    assert FABLE in agent_model_ids('global')
    assert FABLE not in agent_model_ids('eu')
    assert agent_model_ids('eu') == ALLOWED_MODEL_IDS


def test_fable_runs_natively_in_the_global_scope_once_the_retention_is_aws_review():
    # (7.614.00: priced by default, and run only once the account's data retention reads aws_review)
    assert FABLE in harness_switch.native_models(_env(**RETAINED))
    assert FABLE not in harness_switch.native_models(_env(ENGINEERING_MODEL_PRICES=PRICED,
                                                          BEDROCK_INFERENCE_SCOPE='eu', **RETAINED))


def test_the_fable_choice_swaps_the_native_sessions_model_once_the_retention_is_aws_review():
    argv, asked = harness_switch.with_model(ARGV, 'fixer', _env(ENGINEERING_MODEL_PRICES=PRICED, **RETAINED), 'fable')
    assert (argv[-1], asked) == (FABLE, FABLE)
    # (7.614.00: refused by name until the retention reads aws_review; under eu, never granted: not offered)
    with pytest.raises(RuntimeRefused, match="Fable needs this account's Bedrock data retention set to aws_review"):
        harness_switch.with_model(ARGV, 'fixer', _env(), 'fable')
    with pytest.raises(RuntimeRefused, match=r'Fable 5\.2 is not offered under -c inferenceScope=eu'):
        harness_switch.with_model(ARGV, 'fixer', _env(ENGINEERING_MODEL_PRICES=PRICED, BEDROCK_INFERENCE_SCOPE='eu',
                                                      **RETAINED), 'fable')


@pytest.mark.parametrize('choice', ['fable', FABLE, 'claude-fable-5.2', 'us.anthropic.claude-fable-5-2',
                                    'fable-5.2'])
def test_a_persons_fable_on_kiro_is_refused_while_the_listing_names_no_fable(choice):
    """(8.00.00) With no listing (or one naming no Fable model), refused in its words: never a guess at a name."""
    for listed in ((), ('claude-opus-5.5', 'claude-sonnet-5.5')):
        with pytest.raises(RuntimeRefused, match=f"{choice} names Fable, which a role on Kiro runs as the Fable model "
                                                 "its Kiro key's listing names"):
            harness_switch.with_model(ARGV, 'fixer', KIRO, choice, listed)


@pytest.mark.parametrize(('choice', 'kiro'), [('sol', 'gpt-5.6-sol'), ('terra', 'gpt-5.6-terra'),
                                              ('luna', 'gpt-5.6-luna')])
def test_the_gpt_choices_are_kiros_names_on_kiro_and_refused_in_their_own_words_on_native(choice, kiro):
    assert model_choice.KIRO_ONLY[choice] == KIRO_CHOICES[choice] == kiro_model(choice, chosen=True) == kiro
    argv, asked = harness_switch.with_model(ARGV, 'fixer', KIRO, choice)
    assert asked == kiro
    assert argv[argv.index('--kiro-model') + 1] == kiro
    with pytest.raises(RuntimeRefused, match=f'{choice} is a Kiro model \\({kiro}\\): it runs only for a role on the '
                                             'Kiro harness'):
        harness_switch.with_model(ARGV, 'fixer', _env(), choice)


def test_no_name_that_merely_contains_fable_is_taken_for_it():
    assert not model_choice.native_only('vendor.unfable-1')
    assert not model_choice.native_only('claude-fables')
    assert model_choice.native_only('CLAUDE-FABLE-5.2')


def test_the_registry_refuses_an_unlisted_fable_for_a_role_on_kiro_and_a_gpt_choice_for_a_native_one():
    with pytest.raises(model_choice.ModelChoiceError, match="fable names Fable, which a role on Kiro runs as the Fable "
                                                            "model its Kiro key's listing names"):
        model_choices.check('fable', ['fixer'], KIRO)
    with pytest.raises(model_choice.ModelChoiceError, match=r'sol is a Kiro model \(gpt-5\.6-sol\)'):
        model_choices.check('sol', ['fixer'], _env())
    assert model_choices.check('sol', ['fixer'], KIRO) == 'sol'
    assert model_choices.check('fable', ['fixer'], _env(ENGINEERING_MODEL_PRICES=PRICED, **RETAINED)) == 'fable'


def test_a_run_whose_role_on_kiro_would_run_an_unlisted_fable_is_refused_at_its_start(monkeypatch):
    for name, value in KIRO.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(handler, '_kiro_listed', lambda: ['claude-opus-5.5', 'claude-sonnet-5.5'])
    # (no flow read: every role launches, the first in order refused)
    with pytest.raises(RuntimeRefused, match='the builder runs on Kiro: fable names Fable'):
        handler._refuse_native('fable', {}, '')
    with pytest.raises(RuntimeRefused, match='the fixer runs on Kiro: fable names Fable'):
        handler._refuse_native('', {'fixer': 'fable'}, '')
    handler._refuse_native('sol', {}, '')
