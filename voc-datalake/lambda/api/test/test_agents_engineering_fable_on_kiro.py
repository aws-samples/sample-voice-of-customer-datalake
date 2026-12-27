"""(8.00.00, the owner's 2026-12-26 "allow it") A Fable choice for a role on Kiro through the agents API: the Registry's
save (``PUT /agents/engineering/registry/<role>/model``) and a run's model (Run now, Restart run:
``shared/agents_engineering_run_routes.py`` ``requested_model``) take it once the scope's stored Kiro key listing names
a Fable model, and refuse it, saying how to fix it, while it names none; the Registry's cards say the listed Fable
(``kiro.fable``) and every listed Fable name (``kiro.fable_models``); a native role's Fable is as before."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import pytest
from agents_handler_fixtures import call as _call
from engineering_skills_fixtures import engineering_skills
from kiro_listing_fixtures import stored_listing as _listed

REGISTRY = '/agents/engineering/registry'
FABLE = 'global.anthropic.claude-fable-5-2'
KIRO = {'ENGINEERING_HARNESS': 'kiro', 'ENGINEERING_KIRO_KEY_PARAMETER': '/voc/engineering-kiro/api-key'}
RETAINED = {'ENGINEERING_FABLE_RETENTION': 'aws_review',
            'ENGINEERING_MODEL_PRICES': json.dumps({FABLE: {'input': '8', 'output': '40'}})}
LISTED = ['claude-opus-5.5', 'claude-fable-5.2', 'claude-sonnet-5.5']
NONE_LISTED = "fable names Fable, which a role on Kiro runs as the Fable model its Kiro key's listing names"


@pytest.fixture(autouse=True)
def tables(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    with engineering_skills(monkeypatch):
        yield


def _env(monkeypatch: pytest.MonkeyPatch, values: dict[str, str]) -> None:
    for name, value in values.items():
        monkeypatch.setenv(name, value)


def _put(lambda_context: Any, model: Any) -> tuple[int, dict]:
    return _call(lambda_context, 'PUT', f'{REGISTRY}/fixer/model', body={'model': model})


def test_the_registry_saves_a_kiro_roles_fable_once_the_listing_names_one(lambda_context: Any,
                                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    _env(monkeypatch, KIRO)
    status, body = _put(lambda_context, 'fable')
    assert (status, NONE_LISTED in body.get('error', ''), 'Refresh models' in body.get('error', '')) == (400, True, True)
    _listed(['claude-opus-5.5', 'claude-sonnet-5.5'])
    assert _put(lambda_context, 'fable')[0] == 400
    _listed(LISTED)
    status, body = _put(lambda_context, 'fable')
    assert (status, body['model_choice']) == (200, 'fable')


def test_a_runs_fable_on_kiro_is_checked_against_the_listing(monkeypatch: pytest.MonkeyPatch) -> None:
    from shared.agents_engineering_run_routes import requested_model
    from shared.exceptions import ValidationError

    _env(monkeypatch, KIRO)
    with pytest.raises(ValidationError, match='Refresh models'):
        requested_model({'model': 'fable'})
    _listed(LISTED)
    assert requested_model({'model': 'fable'}) == 'fable'


def test_the_registry_cards_say_the_listed_fable(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    _env(monkeypatch, KIRO)

    def fixer_fable() -> Any:
        status, body = _call(lambda_context, 'GET', REGISTRY)
        assert status == 200, body
        return next(card for card in body['cards'] if card['id'] == 'fixer')['kiro']['fable']

    before = fixer_fable()
    _listed(LISTED)
    assert (before, fixer_fable()) == (None, 'claude-fable-5.2')


def test_the_registry_cards_list_every_listed_fable_name_for_a_typed_id(lambda_context: Any,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    # (8.00.00: the Registry's line names a Fable id typed as Kiro lists it, which the launch runs itself)
    _env(monkeypatch, KIRO)
    _listed([*LISTED, 'claude-fable-5.2-1m'])
    status, body = _call(lambda_context, 'GET', REGISTRY)
    kiro = next(card for card in body['cards'] if card['id'] == 'fixer')['kiro']
    assert (status, kiro['fable'], kiro['fable_models']) == (200, 'claude-fable-5.2',
                                                            ['claude-fable-5.2', 'claude-fable-5.2-1m'])


def test_a_native_roles_fable_save_is_unchanged(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """No role on Kiro: the Fable save is the retention's alone, as before (no listing asked for)."""
    _env(monkeypatch, RETAINED)
    assert _put(lambda_context, 'fable')[0] == 200


#: (8.00.00) -c engineeringFableRetention=false on an account left at inherit: the record any reader finds.
SWITCHED_OFF = {'ENGINEERING_FABLE_RETENTION': 'inherit', 'ENGINEERING_FABLE_RETENTION_SWITCH': 'off'}


def test_the_registry_saves_a_kiro_roles_fable_with_the_retention_switched_off(lambda_context: Any,
                                                                               monkeypatch: pytest.MonkeyPatch) -> None:
    """Fable on Kiro runs under Kiro's terms, outside the account's Bedrock retention: the switch never holds it."""
    _env(monkeypatch, {**KIRO, **SWITCHED_OFF})
    _listed(LISTED)
    status, body = _put(lambda_context, 'fable')
    assert (status, body['model_choice']) == (200, 'fable')


def test_a_native_roles_fable_save_is_refused_with_the_retention_switched_off(lambda_context: Any,
                                                                              monkeypatch: pytest.MonkeyPatch) -> None:
    _env(monkeypatch, {**KIRO, 'ENGINEERING_HARNESS': 'kiro:hunter', **SWITCHED_OFF})
    _listed(LISTED)
    status, body = _put(lambda_context, 'fable')
    assert (status, "Fable needs this account's Bedrock data retention" in body.get('error', '')) == (400, True)
