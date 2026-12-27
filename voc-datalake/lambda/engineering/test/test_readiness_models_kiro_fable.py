"""(8.00.00, the owner's 2026-12-26 "allow it") Readiness of a role's Fable choice on Kiro: the Kiro check's line names
the Fable model the stored key's listing gives, the one its start and launch run (``model_choice.listed_fable``), or
that the list names none and how to fix it; and ``bedrock_models`` never counts it as a Bedrock model (a Kiro session
is priced per credit, never granted or priced on Bedrock), so it passes while Fable's retention holds it natively."""
from __future__ import annotations

from engineering.readiness_aws import settings_from_environment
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
