"""(7.614.00) Native Fable 5.2 (the design note's section 5, test 8): priced and offered by default, but run only where
this account's Bedrock data retention reads ``aws_review`` (the retention resource's read-back,
``ENGINEERING_FABLE_RETENTION``): any other mode, or none recorded, refuses the choice by name before anything is sent;
a Converse ``ValidationException`` or ``AccessDeniedException`` naming the data retention falls back to Opus 5.5 as a
refusal does, recorded with its own why (the retention changed since the deploy read it); readiness names the mode; under ``-c inferenceScope=eu`` Fable is never offered, and says so in its own words."""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from botocore.exceptions import ClientError

from engineering import model_choices, readiness
from engineering.readiness import REFUSED_FIX, REQUIRED, RETENTION_ADVICE_FIX, RETENTION_FIX, evaluate
from engineering.readiness_aws import settings_from_environment
from engineering.runtime import caps, handler, harness_switch
from engineering.runtime.checkpoints import artifact_prefix
from engineering.runtime.harness import model_choice
from engineering.runtime.harness.converse_loop import ConverseAdapter
from engineering.runtime.harness.skills import HARNESS_ENTRY
from engineering.runtime.harness.transcript import Transcript
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.test.harness_fakes import HARNESS_COMMIT, RUN_ID, FakeBedrock, World, use, world
from engineering.runtime.test.unpriced import UNPRICED, unprice
from engineering.test.test_readiness import CARDS, SETTINGS, SUBJECT, Ports
from shared.model_config import AGENT_ONLY_MODEL_IDS
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

# (the engineering pickers read the model check's row (engineering/model_choices.py failing_now): the deployment's
# tables under moto, empty, so the read meets no check, never AWS)
pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

FABLE = 'global.anthropic.claude-fable-5-2'
OPUS = 'global.anthropic.claude-opus-5-5'
SONNET = 'global.anthropic.claude-sonnet-5-5'
ARGV = (*HARNESS_ENTRY, '--adapter', 'converse', '--model', SONNET)
ON = {'ENGINEERING_FABLE_RETENTION': 'aws_review'}
EU = {'ENGINEERING_FABLE_RETENTION': 'aws_review', 'BEDROCK_INFERENCE_SCOPE': 'eu'}
REREAD_HOW = ('Run your usual full deploy (npm run deploy:infra with the same -c flags, not CDK_DEPLOY_CHANGED=1) with '
              'a new -c modelAgreementRetry=<value> (letters, digits, . _ -; e.g. 20261218); with the switch on, '
              'inherit or default is set to aws_review; add -c engineeringFableRetention=false to only read it.')
REDEPLOY = f'Changed since? {REREAD_HOW}'


def sentence(mode: str) -> str:
    """The refusal, with the mode the deployment recorded."""
    return ("Fable needs this account's Bedrock data retention set to aws_review (Agent orchestration → Automations → "
            'Set up or Change setup… → Before it can run), or choose another model; recorded as '
            f'{mode} at the last deploy. {REDEPLOY}')


#: What the Converse fallback records as its detail (the session's environment has no recorded mode; the re-read is
#: the record's fix, once).
CHANGED = ('Bedrock refused Fable in this session although the deployment recorded aws_review: the account\'s data '
           "retention may have changed since (or a narrower scope's setting applies).")
#: The record of an Update whose put was refused (the SSM record the Agents API reads).
REFUSED_RECORD = 'inherit;put-refused=AccessDeniedException'
#: Readiness's fix then: the deploy notice's words, then how to read it again.
PUT_REFUSED = ("Not set: the put was refused (AccessDeniedException): the role's policy, an SCP or a permissions "
               'boundary denies it; left as found: inherit. Fable stays refused: set it yourself, then re-read; or '
               'deploy with -c engineeringFableRetention=false to stop the attempt.')
CHOOSE = 'Choose another model for the role (Agent orchestration → Registry).'


SENTENCE = sentence('unknown')
NOT_OFFERED = ('Fable 5.2 is not offered under -c inferenceScope=eu: Amazon Bedrock has no eu. inference profile for '
               'it, so this deployment grants it to no role.')
REREAD = f"The mode shown is the one the deployment's retention resource read at the last deploy. {REDEPLOY}"
#: lambda/engineering/runtime/test/ -> voc-datalake/
CDK_ROOT = Path(__file__).resolve().parents[4]


def test_fable_is_priced_by_default_at_the_price_list_read():
    assert caps.DEFAULT_TOKEN_PRICES.get(FABLE) == caps.TokenPrice(Decimal('8.00'), Decimal('40.00'), Decimal('0.20'),
                                                               Decimal('10.00'))


def test_fable_is_offered_by_default_where_the_retention_is_aws_review():
    assert FABLE in harness_switch.native_models(ON)
    argv, asked = harness_switch.with_model(ARGV, 'fixer', ON, 'fable')
    assert (argv[-1], asked) == (FABLE, FABLE)
    assert model_choices.check('fable', ['fixer'], ON) == 'fable'


@pytest.mark.parametrize('mode', [None, '', 'inherit', 'default', 'none', 'provider_data_share', 'a_future_mode',
                                  'AWS_REVIEW', ' aws_review'])
def test_fable_is_not_enabled_unless_the_recorded_mode_is_aws_review(mode):
    env = {} if mode is None else {'ENGINEERING_FABLE_RETENTION': mode}
    assert FABLE not in harness_switch.native_models(env)
    # (the other models never wait on the retention)
    assert {OPUS, SONNET} <= harness_switch.native_models(env)


def test_the_sentences_are_the_apps_and_the_deployments():
    assert [model_choice.fable_retention(mode) for mode in ('inherit', '')] == [sentence('inherit'), SENTENCE]
    assert model_choice.FABLE_NOT_OFFERED == NOT_OFFERED
    assert model_choice.RETENTION_REREAD == REREAD
    assert model_choice.fable_retention_changed() == CHANGED
    # (the Registry shows the sentence in its locale, the recorded mode interpolated: the English one is this one)
    en = json.loads((CDK_ROOT / 'frontend' / 'public' / 'locales' / 'en' / 'agents.json').read_text(encoding='utf-8'))
    assert en['modelChoice']['issues']['fableRetention'].replace('{{mode}}', 'inherit') == sentence('inherit')


def test_a_record_of_a_refused_put_is_read_as_its_mode_everywhere_and_the_handler_says_the_same():
    from custom_resources.fable_retention import fable_retention as resource
    env = {'ENGINEERING_FABLE_RETENTION': REFUSED_RECORD}
    assert harness_switch.refusal(FABLE, env) == sentence('inherit')
    assert FABLE not in harness_switch.native_models(env)
    assert model_choices.retention_mode(env) == 'inherit'
    assert _settings(env, {}).fable_retention == REFUSED_RECORD
    assert resource.PUT_REFUSED_MARK == model_choice.PUT_REFUSED_MARK
    assert resource.PUT_REFUSED_NOTICE.format(refusal='the put was refused (AccessDeniedException)', mode='inherit',
                                              cause=resource.PUT_REFUSED_CAUSES['AccessDeniedException']) == PUT_REFUSED
    assert resource.PUT_REFUSED_CAUSES == readiness.PUT_REFUSED_CAUSES
    assert resource.REREAD_HOW == model_choice.REREAD_HOW == REREAD_HOW


def test_a_fable_id_not_granted_and_priced_here_is_said_not_enabled_never_the_retention():
    typed = 'us.anthropic.claude-fable-5-2'
    assert harness_switch.refusal(typed, {}) == (f"{typed} isn't enabled in this deployment. An admin adds it with "
                                                 '-c engineeringModelPrices (docs/deployment.md).')
    assert harness_switch.refusal(FABLE, {}) == SENTENCE
    # (a price setting off its shape: the retention, as before)
    assert harness_switch.refusal(FABLE, {'ENGINEERING_MODEL_PRICES': 'not json'}) == SENTENCE


def test_every_reader_enables_fable_only_on_exactly_aws_review():
    marked = {'ENGINEERING_FABLE_RETENTION': 'aws_review;put-refused=X'}
    assert (model_choice.retention_set('aws_review'), model_choice.retention_set('aws_review;put-refused=X')) == (
        True, False)
    assert FABLE not in harness_switch.native_models(marked)
    assert FABLE in model_choices.refused_models(marked)
    assert _check(_settings(marked, {}), 'fable_retention').status == 'warn'
    assert _check(_settings(marked, {'hunter': 'fable'})).status == 'fail'


def test_after_a_refused_put_the_models_check_gives_the_notices_fix(monkeypatch):
    unprice(monkeypatch)
    check = _check(_settings({'ENGINEERING_FABLE_RETENTION': REFUSED_RECORD}, {'hunter': 'fable'}))
    # (the failing check always says to choose another model: the switch off never makes Fable run)
    assert (check.status, check.fix) == ('fail', f'{PUT_REFUSED} {CHOOSE} {REREAD}')
    # (with another refused model: its fix between, the re-read last)
    both = _check(_settings({'ENGINEERING_FABLE_RETENTION': REFUSED_RECORD}, {'hunter': 'fable', 'fixer': UNPRICED}))
    assert both.fix == f'{PUT_REFUSED} {REFUSED_FIX} {REREAD}'


def test_the_env_name_and_the_model_id_are_the_same_in_the_stack_and_the_code():
    from custom_resources.fable_retention.fable_retention import FABLE_MODEL_ID
    stack = (CDK_ROOT / 'lib' / 'stacks' / 'engineering-fable-retention.ts').read_text(encoding='utf-8')
    assert f"FABLE_RETENTION_ENV = '{harness_switch.FABLE_RETENTION_ENV}'" in stack
    assert f"FABLE_MODEL_ID = '{model_choice.BEDROCK_MODELS['fable']}'" in stack
    assert model_choice.BEDROCK_MODELS['fable'].removeprefix('global.') == FABLE_MODEL_ID


def test_a_native_fable_launch_is_refused_by_name_before_anything_is_sent():
    assert model_choice.not_enabled(FABLE) == SENTENCE
    with pytest.raises(RuntimeRefused) as refused:
        harness_switch.with_model(ARGV, 'fixer', {'ENGINEERING_FABLE_RETENTION': 'inherit'}, 'fable')
    assert str(refused.value) == sentence('inherit')
    with pytest.raises(model_choice.ModelChoiceError) as saved:
        model_choices.check('fable', ['fixer'], {})
    assert str(saved.value) == SENTENCE


def test_a_runs_start_refuses_a_native_fable_by_name(monkeypatch):
    monkeypatch.setenv('ENGINEERING_FABLE_RETENTION', 'inherit')
    for name in ('ENGINEERING_HARNESS', 'BEDROCK_INFERENCE_SCOPE', 'ENGINEERING_MODEL_PRICES'):
        monkeypatch.delenv(name, raising=False)
    # (no flow read: every role launches, the first in order refused)
    with pytest.raises(RuntimeRefused) as refused:
        handler._refuse_native('fable', {}, '')
    assert str(refused.value) == f'the builder runs on the native harness: {sentence("inherit")}'


def test_under_the_eu_scope_fable_is_said_not_offered_never_the_retention():
    assert model_choice.not_enabled(FABLE, granted=False) == NOT_OFFERED
    assert harness_switch.refusal(FABLE, EU) == NOT_OFFERED
    assert harness_switch.refusal(FABLE, {}) == SENTENCE
    with pytest.raises(RuntimeRefused) as refused:
        harness_switch.with_model(ARGV, 'fixer', EU, 'fable')
    assert str(refused.value) == NOT_OFFERED
    with pytest.raises(model_choice.ModelChoiceError) as saved:
        model_choices.check('fable', ['fixer'], EU)
    assert str(saved.value) == NOT_OFFERED


@pytest.mark.parametrize(('model', 'needs'), [(FABLE, True), ('us.anthropic.claude-fable-5-2', True),
                                              ('fable-5.2', True), ('claude-fables', False), (OPUS, False)])
def test_every_id_naming_fable_waits_on_the_retention(model, needs):
    assert model_choice.needs_retention(model) is needs


def test_the_registry_shows_fable_held_by_the_retention_with_the_sentence():
    assert model_choices.refused_models({'ENGINEERING_FABLE_RETENTION': 'inherit'}) == {FABLE: sentence('inherit')}
    assert model_choices.refused_models({}) == {FABLE: SENTENCE}
    assert model_choices.refused_models(ON) == {}
    # (an eu deployment is never granted Fable: nothing to show greyed for the retention)
    assert model_choices.refused_models(EU) == {}


def test_the_cdk_grants_the_agents_only_models_the_defaults_price():
    source = (CDK_ROOT / 'lib' / 'utils' / 'model-allowlist.ts').read_text(encoding='utf-8')
    block = source.split('export const DEFAULT_PRICED_AGENT_MODEL_IDS')[1].split('];')[0]
    assert set(re.findall(r"'(global\.anthropic\.[^']+)'", block)) == AGENT_ONLY_MODEL_IDS & set(
        caps.DEFAULT_TOKEN_PRICES) == {FABLE}


# -- the Converse loop: a retention refusal ----------------------------------------------------------------------------

#: The ``model_fallback`` event's fields these tests compare (its time left out).
FALLBACK_FIELDS = ('model', 'to', 'turn', 'why', 'stop_reason', 'detail', 'fix')


def _fallbacks_of(w: World) -> Callable[[], list[dict[str, Any]]]:
    """Gives ``w``'s session a transcript; the call returned reads back its ``model_fallback`` events."""
    prefix = artifact_prefix(RUN_ID, 'fixer-1', HARNESS_COMMIT, 1, 'transcripts')
    transcript = Transcript(w.store, prefix)
    w.session.context.transcript = transcript

    def read() -> list[dict[str, Any]]:
        transcript.flush_quietly()
        events = (json.loads(line) for name in transcript.written for line in w.store.objects[name].decode().split('\n')
                  if line)
        return [{field: event[field] for field in FALLBACK_FIELDS if field in event} for event in events
                if event.get('kind') == 'model_fallback']
    return read


class RefusingBedrock(FakeBedrock):
    """``FakeBedrock`` whose first ``times`` calls are refused with ``error`` (a ``ClientError``), a scripted answer
    unspent."""

    def __init__(self, answers: list[list[dict[str, Any]]], error: ClientError, times: int = 1) -> None:
        super().__init__(answers)
        self._error, self._times = error, times

    def converse(self, **request: Any) -> dict[str, Any]:
        if len(self.requests) < self._times:
            self.requests.append(dict(request))
            raise self._error
        return super().converse(**request)


class DecliningOnceBedrock(FakeBedrock):
    """``FakeBedrock`` whose first call stops as a refusal (Converse's ``content_filtered``), a scripted answer unspent."""

    def converse(self, **request: Any) -> dict[str, Any]:
        if not self.requests:
            self.requests.append(dict(request))
            return {'output': {'message': {'role': 'assistant', 'content': [{'text': 'No.'}]}},
                    'stopReason': 'content_filtered', 'usage': {'inputTokens': 10, 'outputTokens': 1}}
        return super().converse(**request)


def _refused(code: str, message: str) -> ClientError:
    return ClientError({'Error': {'Code': code, 'Message': message}}, 'Converse')


@pytest.mark.parametrize(('code', 'message'), [
    ('ValidationException', 'This model requires the account data retention mode aws_review; the mode is inherit.'),
    ('AccessDeniedException', 'Access to this model is denied by the account\'s Data Retention setting.'),
    ('ValidationException', 'The Retention Mode none is not available for this model.'),
])
def test_a_retention_refusal_from_bedrock_is_recorded_as_changed_since_then_opus(tmp_path, code, message):
    # (an agent session's environment has no recorded mode, AgentCore sets none, and the loop reads none)
    w = world(tmp_path)
    fallbacks = _fallbacks_of(w)
    bedrock = RefusingBedrock([[use('finish', 't1', summary='fixed')]], _refused(code, message))
    try:
        ended = ConverseAdapter(bedrock, FABLE).run(w.session)
    except ClientError as error:
        pytest.fail(f'the retention refusal was raised, never fallen back on Opus: {error!r}')
    assert ended == 'done'
    assert [request['modelId'] for request in bedrock.requests] == [FABLE, OPUS]
    # (the re-read once, in the fix; the detail its own field, never taken for why 'refusal')
    assert fallbacks() == [{'model': FABLE, 'to': OPUS, 'turn': 0, 'why': 'retention_mode',
                            'detail': CHANGED, 'fix': REREAD_HOW}]
    first = bedrock.requests[1]['messages'][0]['content'][0]['text']
    # (the model is told only that it goes on: no deploy instructions)
    assert f'{FABLE} cannot run in this account here, so you continue it on {OPUS}' in first
    assert 'modelAgreementRetry' not in first
    assert 'aws_review' not in first


def test_a_retention_fallback_is_on_the_status_report_as_retention_mode(tmp_path):
    # (7.616.00) the run page words each why itself: the report carries the why, never the detail's or the fix's text
    w = world(tmp_path)
    error = _refused('ValidationException', 'data retention mode is none')
    bedrock = RefusingBedrock([[use('finish', 't1', summary='fixed')]], error)
    assert ConverseAdapter(bedrock, FABLE).run(w.session) == 'done'
    status = json.loads((tmp_path / 'home' / '.voc' / 'status.json').read_text())
    assert status['model_fallback'] == {'from': FABLE, 'to': OPUS, 'why': 'retention_mode', 'turn': 0}


def test_a_refusals_fallback_is_recorded_with_why_refusal_and_its_stop_reason(tmp_path):
    w = world(tmp_path)
    fallbacks = _fallbacks_of(w)
    bedrock = DecliningOnceBedrock([[use('finish', 't1', summary='fixed')]])
    assert ConverseAdapter(bedrock, FABLE).run(w.session) == 'done'
    assert fallbacks() == [{'model': FABLE, 'to': OPUS, 'turn': 0, 'why': 'refusal',
                            'stop_reason': 'content_filtered'}]


def test_a_second_retention_refusal_after_a_fallback_is_raised_never_fallen_back_again(tmp_path, monkeypatch):
    from engineering.runtime.harness import converse_loop
    monkeypatch.setattr(converse_loop, 'FALLBACK', {FABLE: OPUS, OPUS: FABLE})
    w = world(tmp_path)
    error = _refused('ValidationException', 'data retention mode is none')
    bedrock = RefusingBedrock([[use('finish', 't1', summary='fixed')]], error, times=2)
    with pytest.raises(ClientError, match='data retention'):
        ConverseAdapter(bedrock, FABLE).run(w.session)
    assert [request['modelId'] for request in bedrock.requests] == [FABLE, OPUS]


@pytest.mark.parametrize(('code', 'message'), [
    ('ValidationException', 'messages: too many images'),
    ('ValidationException', 'The log retention period is out of range.'),
    ('AccessDeniedException', 'You do not have access to this model.'),
    ('ThrottlingException', 'data retention: slow down'),
])
def test_a_bedrock_error_not_about_the_data_retention_is_raised_as_before(tmp_path, code, message):
    w = world(tmp_path)
    bedrock = RefusingBedrock([[use('finish', 't1', summary='fixed')]], _refused(code, message))
    with pytest.raises(ClientError):
        ConverseAdapter(bedrock, FABLE).run(w.session)
    assert [request['modelId'] for request in bedrock.requests] == [FABLE]


def test_a_retention_refusal_on_a_model_without_a_fallback_is_raised(tmp_path):
    w = world(tmp_path)
    error = _refused('ValidationException', 'data retention mode is none')
    bedrock = RefusingBedrock([[use('finish', 't1', summary='fixed')]], error)
    with pytest.raises(ClientError, match='data retention'):
        ConverseAdapter(bedrock, OPUS).run(w.session)


# -- readiness --------------------------------------------------------------------------------------------------------

def _check(settings: Any, check_id: str = 'bedrock_models') -> Any:
    return {c.id: c for c in evaluate(SUBJECT, Ports(), settings).checks}[check_id]


#: The models check's pass with the hunter on Fable (the default models, every one available).
BEDROCK_PASS = (f'Available: {FABLE}, global.anthropic.claude-haiku-5-5, {OPUS}, {SONNET}. '
                f'Chosen: hunter {FABLE} (enabled).')


#: Where a person reads why the record is unknown.
WHY_UNKNOWN = "Why: VocProcessingStack's FableRetentionNotice output from the last deploy."


def test_readiness_reads_an_unknown_record_with_where_to_find_why():
    check = _check(_settings({'ENGINEERING_FABLE_RETENTION': 'unknown'}, {'hunter': 'fable'}))
    assert check.detail == f'Fable 5.2: data retention is unknown, needs aws_review (for hunter). {WHY_UNKNOWN}'
    assert REREAD in check.fix


def test_a_typed_fable_id_not_granted_and_priced_here_is_said_not_enabled_never_the_retention():
    typed = 'us.anthropic.claude-fable-5-2'
    check = _check(_settings({'ENGINEERING_FABLE_RETENTION': 'inherit'}, {'hunter': typed}))
    not_here = (f"The hunter: {typed} isn't enabled in this deployment. An admin adds it with -c engineeringModelPrices "
                '(docs/deployment.md).')
    assert (check.status, check.detail, check.fix) == ('fail', not_here, REFUSED_FIX)


def refused_here(mode: str) -> str:
    """The advice check's pass where the mode is an owner's choice, or the deployment is switched off (8.00.00: native
    Bedrock Fable's alone, never Fable on Kiro)."""
    return (f'Fable 5.2 on the native harness (Amazon Bedrock) is refused here while the data retention is {mode}; '
            'nothing to do unless a native role should run Fable.')


def _settings(env: dict[str, str], choices: dict[str, str]) -> Any:
    """The Agents API's settings read from ``env``, as the API builds them (settings_from_environment)."""
    return settings_from_environment(CARDS, 'us-west-2', choices, env=env)


@pytest.mark.parametrize(('mode', 'said'), [('', 'unknown'), ('inherit', 'inherit'), ('none', 'none'),
                                            ('provider_data_share', 'provider_data_share'),
                                            ('a_mode_from_the_future', 'a_mode_from_the_future')])
def test_readiness_fails_a_flow_role_on_fable_naming_the_mode(mode, said):
    check = _check(_settings({'ENGINEERING_FABLE_RETENTION': mode} if mode else {}, {'hunter': 'fable'}))
    assert (check.status, check.detail, check.fix) == (
        'fail', f'Fable 5.2: data retention is {said}, needs aws_review (for hunter).', RETENTION_FIX)


def test_the_fix_says_the_mode_is_the_last_read_and_how_to_read_it_again():
    assert '-c engineeringFableRetention' in RETENTION_FIX
    assert REREAD in RETENTION_FIX
    # (the advice check's, whatever the flow picks: no role to choose another model for)
    advice = RETENTION_FIX.replace('; or choose another model for the role (Agent orchestration → Registry).', '.')
    assert advice == RETENTION_ADVICE_FIX
    assert 'choose another model' not in RETENTION_ADVICE_FIX


def test_readiness_names_the_retention_and_every_other_refused_model_in_one_check(monkeypatch):
    unprice(monkeypatch)
    check = _check(_settings({'ENGINEERING_FABLE_RETENTION': 'inherit'}, {'hunter': 'fable', 'fixer': UNPRICED}))
    assert (check.status, check.detail) == (
        'fail', ('Fable 5.2: data retention is inherit, needs aws_review (for hunter). '
                 f"The fixer: {UNPRICED} isn't enabled in this deployment. An admin adds it with "
                 '-c engineeringModelPrices (docs/deployment.md).'))
    # (one "choose another model", with the page's own labels)
    assert check.fix == RETENTION_FIX.replace(
        '; or choose another model for the role (Agent orchestration → Registry).', f'. {REFUSED_FIX}')
    assert check.fix.count('hoose another model') == 1
    assert REFUSED_FIX == 'Choose another model for the role (Agent orchestration → Registry), or have an admin price it.'


def test_readiness_passes_fable_once_the_mode_is_aws_review():
    check = _check(_settings(ON, {'hunter': 'fable'}))
    assert (check.status, check.detail, check.fix) == ('pass', BEDROCK_PASS, '')


HAIKU = 'global.anthropic.claude-haiku-5-5'
#: (7.616.00) The console fix, with Administration → AI models only where a named model is in ALLOWED_MODEL_IDS
#: (never Fable).
ACCESS = 'In the Bedrock console (Model access), enable each model for this account and region'
ACCESS_PAGE = f"{ACCESS}; Administration → AI models shows each one's access."
#: (7.616.00) What a person does about Fable's agreement: switched on, switched off, and PENDING.
#: The re-run, as the shared re-read says it (its format: a value off its shape is ignored).
RERUN = ('run your usual full deploy (npm run deploy:infra with the same -c flags, not CDK_DEPLOY_CHANGED=1) with a new '
         '-c modelAgreementRetry=<value> (letters, digits, . _ -; e.g. 20261218)')
AGREEMENT = (f"Accept Fable 5.2's model agreement in the Bedrock console (Model access), or {RERUN}: the retention "
             "resource accepts it while the mode reads aws_review (VocProcessingStack's FableRetentionNotice says what "
             'it did).')
AGREEMENT_OFF = ("Accept Fable 5.2's model agreement in the Bedrock console (Model access): with "
                 '-c engineeringFableRetention=false the deployment only reads it.')
PENDING = ("Bedrock has not finished Fable 5.2's model agreement, which may take a few minutes; open this check again "
           '(still PENDING later: Model access in the Bedrock console).')
OFF = {**ON, 'ENGINEERING_FABLE_RETENTION_SWITCH': 'off'}


def _said(model: str, status: str, agreement: str = '') -> str:
    """One missing model as the check names it, for the hunter, with Fable's agreement when it is the reason."""
    return f"{model} ({status}, for hunter: Fable 5.2's model agreement is {agreement})" if agreement else (
        f'{model} ({status}, for hunter)')


@pytest.mark.parametrize(('env', 'access', 'agreements', 'status', 'detail', 'fix'), [
    (ON, {FABLE: 'not_subscribed'}, {FABLE: 'NOT_AVAILABLE'}, 'fail',
     f"Not available: {_said(FABLE, 'not_subscribed', 'NOT_AVAILABLE')}.", AGREEMENT),
    (ON, {FABLE: 'not_subscribed'}, {FABLE: 'ERROR'}, 'fail',
     f"Not available: {_said(FABLE, 'not_subscribed', 'ERROR')}.", AGREEMENT),
    (OFF, {FABLE: 'not_subscribed'}, {FABLE: 'NOT_AVAILABLE'}, 'fail',
     f"Not available: {_said(FABLE, 'not_subscribed', 'NOT_AVAILABLE')}.", AGREEMENT_OFF),
    (ON, {FABLE: 'not_subscribed'}, {FABLE: 'PENDING'}, 'fail',
     f"Not available: {_said(FABLE, 'not_subscribed', 'PENDING')}.", PENDING),
    # (the agreement accepted, the entitlement not: not the agreement's fault; the console, never the Settings page)
    (ON, {FABLE: 'not_subscribed'}, {FABLE: 'AVAILABLE'}, 'fail',
     f"Not available: {_said(FABLE, 'not_subscribed')}.", f'{ACCESS}.'),
    # (another reason first: not in the region, whatever the agreement says)
    (ON, {FABLE: 'not_in_region'}, {FABLE: 'NOT_AVAILABLE'}, 'fail', f"Not available: {_said(FABLE, 'not_in_region')}.",
     f'{ACCESS}.'),
    # (no agreement read: nothing said of it)
    (ON, {FABLE: 'not_subscribed'}, {}, 'fail', f"Not available: {_said(FABLE, 'not_subscribed')}.", f'{ACCESS}.'),
    # (another model's missing agreement keeps the generic fix, its Settings page pointer too)
    (ON, {OPUS: 'not_subscribed'}, {OPUS: 'NOT_AVAILABLE'}, 'fail',
     f"Not available: {OPUS} (not_subscribed, for final-go).", ACCESS_PAGE),
    # (both: the generic fix for the other model, then Fable's agreement)
    (ON, {FABLE: 'not_subscribed', OPUS: 'no_access'}, {FABLE: 'NOT_AVAILABLE'}, 'fail',
     f"Not available: {_said(FABLE, 'not_subscribed', 'NOT_AVAILABLE')}; {OPUS} (no_access, for final-go).",
     f'{ACCESS_PAGE} {AGREEMENT}'),
    # (Fable's agreement accepted, its entitlement missing, beside another model: the Settings page for that model)
    (ON, {FABLE: 'not_subscribed', OPUS: 'no_access'}, {FABLE: 'AVAILABLE'}, 'fail',
     f"Not available: {_said(FABLE, 'not_subscribed')}; {OPUS} (no_access, for final-go).", ACCESS_PAGE),
    # (Fable not read in time: unknown, the console without the Settings page)
    (ON, {FABLE: None}, {}, 'unknown', f'Not read: {FABLE}.', f'{ACCESS}.'),
], ids=['not-available', 'error', 'switched-off', 'pending', 'entitlement', 'region', 'not-read', 'another-model', 'both',
        'entitlement-beside-another', 'fable-unread'])
def test_the_models_check_names_fables_agreement_when_bedrock_says_it_is_not_accepted(env, access, agreements, status,
                                                                                         detail, fix):
    """(7.616.00) Where the record reads aws_review, Bedrock's own answer for Fable (the read the check makes): an
    agreement not AVAILABLE is named with what to do; any other reason, and any other model, keep the console fix."""
    answered = {model: state for model, state in {**dict.fromkeys((FABLE, HAIKU, OPUS, SONNET), 'available'),
                                                  **access}.items() if state is not None}
    ports = Ports(access=answered, agreements=agreements)
    check = {c.id: c for c in evaluate(SUBJECT, ports, _settings(env, {'hunter': 'fable'})).checks}['bedrock_models']
    assert (check.status, check.detail, check.fix, check.required) == (status, detail, fix, True)


def _seats_check(choices: dict[str, str], *, on: bool, fable: str = 'not_subscribed') -> Any:
    """``bedrock_models`` for the bug flow (its seats: the run's coordinator, commit-reviewer, final-go and hunter) with
    ``aws_review`` recorded,
    the roles' own ``choices``, the judgement setting ``on`` or off, and Bedrock answering ``fable`` for Fable (its
    agreement NOT_AVAILABLE) and every other model available."""
    from engineering.judgement_fable import Setting

    answered = {**dict.fromkeys((FABLE, HAIKU, OPUS, SONNET), 'available'), FABLE: fable}
    ports = Ports(access=answered, agreements={FABLE: 'NOT_AVAILABLE'})
    settings = settings_from_environment(CARDS, 'us-west-2', choices, env=ON, judgement=Setting(on=on))
    return {c.id: c for c in evaluate(SUBJECT, ports, settings).checks}['bedrock_models']


def test_with_the_judgement_setting_on_the_models_check_names_fables_agreement_for_the_seats():
    """voc-lead's 12-19 09:45 should-fix: on, with no role picking Fable and ``aws_review`` recorded, the seats run
    Fable at a start (runtime/handler.py ``_start_models``), so readiness reads Fable for them too: its agreement not
    accepted fails Enable, never a pass on the cards' Opus and Sonnet."""
    check = _seats_check({}, on=True)
    assert (check.status, check.fix) == ('fail', AGREEMENT)
    assert check.detail.startswith(f"Not available: {FABLE} (not_subscribed, for ")
    assert all(seat in check.detail for seat in ('commit-reviewer', 'coordinator', 'final-go', 'hunter'))
    assert "Fable 5.2's model agreement is NOT_AVAILABLE" in check.detail


def test_a_roles_own_choice_still_wins_over_the_judgement_setting_in_readiness():
    """As at a start: the setting sits beneath the roles' own choices, so a seat that chose Sonnet asks for Sonnet
    (every seat here, the run's coordinator included)."""
    from engineering.judgement_fable import SEATS

    check = _seats_check(dict.fromkeys(SEATS, 'sonnet'), on=True)
    assert (check.status, FABLE in check.detail) == ('pass', False)


def test_with_the_judgement_setting_off_readiness_reads_the_cards_and_names_no_seat_chosen():
    """Off: the cards' models, as before 7.616.00 (Fable's missing agreement concerns no role); on and available: the
    seats' Fable is not listed as a person's choice (``Chosen:`` names the Registry's choices only)."""
    off = _seats_check({}, on=False)
    on = _seats_check({}, on=True, fable='available')
    assert (off.status, FABLE in off.detail) == ('pass', False)
    assert (on.status, FABLE in on.detail, 'Chosen:' in on.detail) == ('pass', True, False)


def test_fables_agreement_is_named_only_where_the_record_reads_aws_review():
    """(7.616.00) Under the eu scope with the prices not known (``native_models`` empty: nothing refuses Fable before the
    models' read) and no record, an agreement Bedrock says is not accepted is not named: the retention resource that
    would accept it is not there, so neither the status nor ``AGREEMENT_FIX`` is said."""
    settings = replace(_settings({'BEDROCK_INFERENCE_SCOPE': 'eu'}, {'hunter': 'fable'}), native_models=frozenset())
    answered = {**dict.fromkeys((FABLE, HAIKU, OPUS, SONNET), 'available'), FABLE: 'not_subscribed'}
    ports = Ports(access=answered, agreements={FABLE: 'NOT_AVAILABLE'})
    check = {c.id: c for c in evaluate(SUBJECT, ports, settings).checks}['bedrock_models']
    assert (check.status, check.detail, check.fix) == (
        'fail', f"Not available: {_said(FABLE, 'not_subscribed')}.", f'{ACCESS}.')


def test_the_agreements_re_run_is_said_as_the_shared_re_read_says_it():
    """(7.616.00) The agreement fix's re-run is ``REREAD_HOW``'s own clause: the deploy mode and the value's format (a
    value off its shape is ignored, so a fix without it could send a deploy that re-runs nothing)."""
    assert model_choice.REREAD_HOW.startswith(f'{readiness.RERUN[0].upper()}{readiness.RERUN[1:]};')
    assert readiness.AGREEMENT_FIX == AGREEMENT


def test_readiness_under_the_eu_scope_says_fable_is_not_offered():
    check = _check(_settings({'BEDROCK_INFERENCE_SCOPE': 'eu'}, {'hunter': 'fable'}))
    # (Fable alone refused: no price to set, so only another model)
    assert (check.status, check.detail, check.fix) == ('fail', f'The hunter: {NOT_OFFERED}', CHOOSE)


def test_under_the_eu_scope_with_the_held_models_unknown_fable_is_not_offered_never_the_retention():
    # (retention_held None: the prices could not be read, so every Fable id counts as held; eu still says not offered)
    from dataclasses import replace

    settings = replace(_settings({'BEDROCK_INFERENCE_SCOPE': 'eu', 'ENGINEERING_FABLE_RETENTION': 'inherit'},
                                 {'hunter': 'fable'}), retention_held=None)
    assert (settings.retention_held, settings.inference_scope) == (None, 'eu')
    check = _check(settings)
    assert (check.status, check.detail, check.fix) == ('fail', f'The hunter: {NOT_OFFERED}', CHOOSE)
    assert 'data retention is' not in check.detail


@pytest.mark.parametrize(('env', 'status', 'detail', 'fix'), [
    ({'ENGINEERING_FABLE_RETENTION': 'inherit'}, 'warn', 'Fable 5.2: data retention is inherit, needs aws_review.',
     RETENTION_ADVICE_FIX),
    ({'ENGINEERING_FABLE_RETENTION': 'default'}, 'warn', 'Fable 5.2: data retention is default, needs aws_review.',
     RETENTION_ADVICE_FIX),
    ({'ENGINEERING_FABLE_RETENTION': 'unknown'}, 'warn',
     f'Fable 5.2: data retention is unknown, needs aws_review. {WHY_UNKNOWN}', RETENTION_ADVICE_FIX),
    # (an owner's choice, or a deployment switched off: nothing to warn of; a pass's how-to in its detail, which the
    # page shows, as it shows a fix only on a check that does not pass)
    ({'ENGINEERING_FABLE_RETENTION': 'none'}, 'pass', f'{refused_here("none")} {RETENTION_ADVICE_FIX}', ''),
    ({'ENGINEERING_FABLE_RETENTION': 'provider_data_share'}, 'pass',
     f'{refused_here("provider_data_share")} {RETENTION_ADVICE_FIX}', ''),
    ({'ENGINEERING_FABLE_RETENTION': 'inherit', 'ENGINEERING_FABLE_RETENTION_SWITCH': 'off'}, 'pass',
     f'{refused_here("inherit")} {RETENTION_ADVICE_FIX}', ''),
    ({'ENGINEERING_FABLE_RETENTION': 'unknown', 'ENGINEERING_FABLE_RETENTION_SWITCH': 'off'}, 'pass',
     f'{refused_here("unknown")} {WHY_UNKNOWN} {RETENTION_ADVICE_FIX}', ''),
    ({'ENGINEERING_FABLE_RETENTION': 'a_mode_from_the_future'}, 'warn',
     'Fable 5.2: data retention is a_mode_from_the_future, needs aws_review.', RETENTION_ADVICE_FIX),
    ({'ENGINEERING_FABLE_RETENTION': 'aws_review'}, 'pass',
     f'Fable 5.2: data retention recorded as aws_review at the last deploy. {REREAD}', ''),
    ({'ENGINEERING_FABLE_RETENTION': REFUSED_RECORD}, 'warn', 'Fable 5.2: data retention is inherit, needs aws_review.',
     f'{PUT_REFUSED} {REREAD}'),
    ({'BEDROCK_INFERENCE_SCOPE': 'eu'}, 'pass', NOT_OFFERED, ''),
    ({}, 'pass', 'No role here runs Fable 5.2 on the native harness, so this deployment reads no data retention mode.',
     ''),
])
def test_the_fable_retention_check_names_the_recorded_mode_whatever_the_flow_picks(env, status, detail, fix):
    check = _check(_settings(env, {}), 'fable_retention')
    assert (check.status, check.detail, check.fix, check.required) == (status, detail, fix, False)


def test_the_fable_retention_check_never_holds_enable():
    report = evaluate(SUBJECT, Ports(), replace(SETTINGS, fable_retention='inherit'))
    assert 'fable_retention' not in REQUIRED
    assert {c.id: c.status for c in report.checks}['fable_retention'] == 'warn'
    assert report.ready


#: (7.616.00 round 1, P-T1) The record the Agents API's reader gives when it could not read the parameter.
UNREADABLE = 'unreadable;code=AccessDeniedException'
#: What readiness says of it, and what a person checks (never "set the mode and redeploy", which cannot fix it).
#: (7.616.00 round 2, F1: what refuses, and what does not) What readiness says of it.
UNREADABLE_SAID = ("the Agents API could not read the data retention record (AccessDeniedException), so it refuses Fable "
                   "choices on the native harness (a role's model, a run's model, Enable of a flow whose role picks "
                   'Fable) until it can; flows already enabled run on the record the runtime got at its last deploy. '
                   'It reads the record again within a minute.')
#: The record's parameter as the Agents API is told it.
RECORD_NAME = '/b-voc/engineering-fable/retention-mode'


def unreadable_fix(parameter: str) -> str:
    """(7.616.00 round 2, F2 and T2-3) What a person checks, naming the deployment's own parameter when known."""
    return (f'Check that the parameter {parameter} exists (VocProcessingStack writes it; with every role moved to Kiro, '
            'or under -c inferenceScope=eu, it is gone: deploy VocApiStack, which then stops reading it), that the '
            "Agents API's role has AgentsApiEngineeringPolicy (VocCoreStack), or, after a throttle, a timeout or a "
            'malformed answer, wait a minute: it reads again within a minute.')


#: Its fix where the parameter's name is not known (no ENGINEERING_FABLE_RETENTION_PARAMETER).
UNREADABLE_FIX = unreadable_fix('/[<prefix>-]voc/engineering-fable/retention-mode')


@pytest.mark.parametrize(('env', 'fix'), [
    ({'ENGINEERING_FABLE_RETENTION': UNREADABLE}, UNREADABLE_FIX),
    ({'ENGINEERING_FABLE_RETENTION': UNREADABLE, 'ENGINEERING_FABLE_RETENTION_SWITCH': 'off'}, UNREADABLE_FIX),
    ({'ENGINEERING_FABLE_RETENTION': UNREADABLE, 'ENGINEERING_FABLE_RETENTION_PARAMETER': RECORD_NAME},
     unreadable_fix(RECORD_NAME)),
], ids=['on', 'switched-off', 'its-own-parameter'])
def test_the_fable_retention_check_warns_of_an_unreadable_record_never_no_fable_role(env, fix):
    """(7.616.00 round 1, P-T1) An unreadable record is never "no role runs Fable", nor a mode to set."""
    check = _check(_settings(env, {}), 'fable_retention')
    assert (check.status, check.detail, check.fix, check.required) == (
        'warn', f'Fable 5.2: {UNREADABLE_SAID}', fix, False)


@pytest.mark.parametrize(('choices', 'named', 'fix'), [
    ({'hunter': 'fable'}, {}, f'{UNREADABLE_FIX} {CHOOSE}'),
    ({'hunter': 'fable', 'fixer': UNPRICED}, {}, f'{UNREADABLE_FIX} {REFUSED_FIX}'),
    ({'hunter': 'fable'}, {'ENGINEERING_FABLE_RETENTION_PARAMETER': RECORD_NAME}, f'{unreadable_fix(RECORD_NAME)} {CHOOSE}'),
], ids=['fable-alone', 'with-an-unpriced-model', 'its-own-parameter'])
def test_the_models_check_names_an_unreadable_record_as_the_cause(monkeypatch, choices, named, fix):
    """(7.616.00 round 1, P-T1) A flow's role on Fable while the record is unreadable: the cause and what to check,
    and another model; never the re-read, which cannot fix a denial."""
    unprice(monkeypatch)
    check = _check(_settings({'ENGINEERING_FABLE_RETENTION': UNREADABLE, **named}, choices))
    assert (check.status, check.fix) == ('fail', fix)
    assert check.detail.startswith(f'Fable 5.2 (for hunter): {UNREADABLE_SAID}')
    assert REREAD not in check.fix
    assert '-c engineeringFableRetention' not in check.fix


def test_an_unreadable_record_holds_fable_and_the_registry_says_unknown():
    """(7.616.00 round 1, P-T1) The Registry's listing: Fable held, its mode ``unknown`` (the locale's "recorded as
    <mode> at the last deploy" cannot name an unreadable record: a Known gap)."""
    env = {'ENGINEERING_FABLE_RETENTION': UNREADABLE}
    assert FABLE not in model_choices.enabled_models(env)
    assert model_choices.refused_models(env) == {FABLE: SENTENCE}
    assert model_choices.retention_mode(env) == 'unknown'


def test_the_agents_apis_settings_read_one_environment():
    settings = _settings({'ENGINEERING_FABLE_RETENTION': 'inherit'}, {'hunter': 'fable'})
    assert (settings.fable_retention, settings.inference_scope) == ('inherit', 'global')
    assert FABLE not in settings.native_models
    assert OPUS in settings.native_models
    eu = _settings({'BEDROCK_INFERENCE_SCOPE': 'eu'}, {})
    assert (eu.fable_retention, eu.inference_scope) == ('', 'eu')
    # (the models the retention holds: the granted and priced Fable id; not known for a price setting off its shape)
    assert settings.retention_held == frozenset({FABLE})
    assert _settings({'ENGINEERING_MODEL_PRICES': 'not json'}, {}).retention_held is None
