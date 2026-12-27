"""The engineering roles' and runs' model pickers under the model check: a Bedrock model the deployment's stored check
fails now leaves the Registry's enabled models and is listed greyed with the refused ones, in the check's words; a
choice of it (the Registry's PUT, Run now's or Restart's model, by its id or its name) is refused (400) in those words;
with no check yet every granted and priced model stays as before; on Kiro the check is not Bedrock's to read."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from agents_handler_fixtures import call as _call
from engineering_skills_fixtures import engineering_skills

from engineering.model_choices import check_refusal
from engineering.runtime.test.unpriced import UNPRICED, unprice

REGISTRY = '/agents/engineering/registry'
OPUS, SONNET = 'global.anthropic.claude-opus-5-5', 'global.anthropic.claude-sonnet-5-5'


@pytest.fixture(autouse=True)
def tables(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    with engineering_skills(monkeypatch):
        yield


def _checked(verdicts: dict[str, bool] | None) -> Any:
    """The deployment's stored check answering ``verdicts`` (None: no check yet)."""
    return patch('shared.model_config.check_verdicts', return_value=verdicts)


def test_a_model_the_check_fails_is_listed_greyed_with_the_checks_words(lambda_context: Any) -> None:
    with _checked({OPUS: False, SONNET: True}):
        status, body = _call(lambda_context, 'GET', REGISTRY)
    assert status == 200, body
    assert (OPUS in body['bedrock_enabled'], SONNET in body['bedrock_enabled'], body['bedrock_refused'].get(OPUS)) == (
        False, True, check_refusal(OPUS))


@pytest.mark.parametrize('choice', ['opus', OPUS])
def test_a_choice_of_a_model_the_check_fails_is_refused_in_its_words(lambda_context: Any, choice: str) -> None:
    with _checked({OPUS: False}):
        status, body = _call(lambda_context, 'PUT', f'{REGISTRY}/fixer/model', body={'model': choice})
    assert (status, body.get('error')) == (400, check_refusal(OPUS))


def test_a_run_naming_a_model_the_check_fails_is_refused_in_its_words() -> None:
    from shared.agents_engineering_run_routes import requested_model
    from shared.exceptions import ValidationError

    with _checked({OPUS: False}), pytest.raises(ValidationError) as refused:
        requested_model({'model': 'opus'})
    assert str(refused.value) == check_refusal(OPUS)


def test_a_model_not_granted_and_priced_is_refused_for_that_first(lambda_context: Any,
                                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    # (the grant's words, never the check's, for a model this deployment does not price)
    unprice(monkeypatch)   # (granted, its price taken out: every granted model is priced since 8.00.00)
    with _checked({UNPRICED: False}):
        status, body = _call(lambda_context, 'PUT', f'{REGISTRY}/fixer/model', body={'model': UNPRICED})
    assert (status, 'check' in body.get('error', '')) == (400, False)


def test_with_no_check_yet_every_granted_and_priced_model_is_taken(lambda_context: Any) -> None:
    with _checked(None):
        status, body = _call(lambda_context, 'GET', REGISTRY)
        put_status, _ = _call(lambda_context, 'PUT', f'{REGISTRY}/fixer/model', body={'model': 'opus'})
    assert (OPUS in body['bedrock_enabled'], OPUS in body.get('bedrock_refused', {}), status, put_status) == (
        True, False, 200, 200)


def test_on_kiro_the_check_refuses_nothing(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('ENGINEERING_HARNESS', 'kiro')   # (every role on Kiro: harness_switch.py)
    with _checked({OPUS: False}):
        status, _ = _call(lambda_context, 'PUT', f'{REGISTRY}/fixer/model', body={'model': OPUS})
    assert status == 200
