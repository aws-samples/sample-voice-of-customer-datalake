"""(8.00.00, the owner's 2026-12-26 "allow it") Readiness of a role's Fable choice on Kiro: the Kiro check's line names
the Fable model the stored key's listing gives, the one its start and launch run (``model_choice.listed_fable``), or
that the list names none and how to fix it; and ``bedrock_models`` never counts it as a Bedrock model (a Kiro session
is priced per credit, never granted or priced on Bedrock), so it passes while Fable's retention holds it natively."""
from __future__ import annotations

import pytest

from engineering.judgement_fable import Setting
from engineering.readiness import NO_FABLE_ROLE, RETENTION_ADVICE_FIX
from engineering.readiness_aws import settings_from_environment
from engineering.runtime.harness.model_choice import unreadable
from engineering.test.test_readiness import CARDS, checks

FABLE = 'global.anthropic.claude-fable-5-2'
_KIRO_HUNTER = {'ENGINEERING_HARNESS': 'kiro:hunter', 'ENGINEERING_KIRO_KEY_PARAMETER': '/voc/engineering-kiro/api-key'}
_LISTED = ['claude-opus-5.5', 'claude-fable-5.2', 'claude-sonnet-5.5']


def _settings(listed: list[str], choice: str = 'fable', **env: str):
    return settings_from_environment(CARDS, 'us-east-1', {'hunter': choice}, env={**_KIRO_HUNTER, **env}, listed=listed)


def test_a_kiro_roles_fable_line_names_the_listed_fable():
    assert 'Models on Kiro: hunter claude-fable-5.2.' in checks(settings=_settings(_LISTED))['kiro'].detail


def test_a_typed_fable_name_the_listing_holds_is_the_one_named():
    listed = ['claude-fable-5.2', 'claude-fable-5.2-preview']
    detail = checks(settings=_settings(listed, 'claude-fable-5.2-preview'))['kiro'].detail
    assert 'Models on Kiro: hunter claude-fable-5.2-preview.' in detail


def test_with_no_listed_fable_the_line_says_why_and_how_to_fix_it():
    detail = checks(settings=_settings(['claude-opus-5.5', 'claude-sonnet-5.5']))['kiro'].detail
    assert "hunter none (fable names Fable, which a role on Kiro runs as the Fable model its Kiro key's listing" in detail
    assert 'Refresh models' in detail


def test_a_kiro_roles_fable_is_never_a_bedrock_model_of_the_flow():
    """Held natively (no aws_review recorded), a Fable choice for a role on Kiro neither fails ``bedrock_models`` nor is
    asked of Bedrock: the hunter's session there is Kiro's, at its credits."""
    settings = _settings(_LISTED, ENGINEERING_FABLE_RETENTION='inherit')
    assert settings.run_models()['hunter'] == CARDS['hunter']
    check = checks(settings=settings)['bedrock_models']
    assert (check.status, FABLE in check.detail) == ('pass', False)


#: (8.00.00, the owner's "kiro has the model listed so we should allow it to work") What the advice check adds for a
#: flow whose role runs Fable on Kiro: the retention and its switch hold native Bedrock Fable alone.
KIRO_NOT_HELD = ("Fable on Kiro (for hunter) does not depend on this mode or on -c engineeringFableRetention: it runs "
                 "the Fable model the Kiro key's listing names, under Kiro's terms (the kiro check names it).")
#: What the check says, switched off or at an owner's mode: native Bedrock Fable is refused, never "Fable".
NATIVE_REFUSED = ('Fable 5.2 on the native harness (Amazon Bedrock) is refused here while the data retention is '
                  'inherit; nothing to do unless a native role should run Fable.')


@pytest.mark.parametrize(('env', 'status', 'detail'), [
    ({'ENGINEERING_FABLE_RETENTION': 'inherit', 'ENGINEERING_FABLE_RETENTION_SWITCH': 'off'}, 'pass',
     f'{NATIVE_REFUSED} {RETENTION_ADVICE_FIX} {KIRO_NOT_HELD}'),
    ({'ENGINEERING_FABLE_RETENTION': 'inherit'}, 'warn',
     f'Fable 5.2: data retention is inherit, needs aws_review. {KIRO_NOT_HELD}'),
    ({}, 'pass', f'{NO_FABLE_ROLE} {KIRO_NOT_HELD}'),
], ids=['switched-off', 'not-aws-review', 'no-record'])
def test_the_retention_check_never_tells_a_kiro_fable_role_that_fable_is_refused(env, status, detail):
    check = checks(settings=_settings(_LISTED, **env))['fable_retention']
    assert (check.status, check.detail) == (status, detail)
    assert 'Fable 5.2 is refused here' not in check.detail


def test_an_unreadable_record_refuses_native_fable_only_and_says_kiro_does_not_depend_on_it():
    detail = checks(settings=_settings(_LISTED, ENGINEERING_FABLE_RETENTION=unreadable('AccessDeniedException')))[
        'fable_retention'].detail
    assert 'so it refuses Fable choices on the native harness' in detail
    assert detail.endswith(KIRO_NOT_HELD)


def test_a_judgement_seat_on_kiro_with_the_setting_on_is_named_too():
    settings = settings_from_environment(CARDS, 'us-east-1', {}, env={
        **_KIRO_HUNTER, 'ENGINEERING_FABLE_RETENTION': 'inherit', 'ENGINEERING_FABLE_RETENTION_SWITCH': 'off'},
        judgement=Setting(on=True), listed=_LISTED)
    assert settings.judgement_kiro == {'hunter': 'claude-fable-5.2'}
    assert checks(settings=settings)['fable_retention'].detail.endswith(KIRO_NOT_HELD)


def test_a_flow_with_no_fable_on_kiro_says_nothing_of_kiro():
    settings = _settings(_LISTED, 'opus', ENGINEERING_FABLE_RETENTION='inherit')
    detail = checks(settings=settings)['fable_retention'].detail
    assert detail == 'Fable 5.2: data retention is inherit, needs aws_review.'
