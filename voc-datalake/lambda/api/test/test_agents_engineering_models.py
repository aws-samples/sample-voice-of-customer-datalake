"""A role's model in the Registry (7.58.00, ``PUT /agents/engineering/registry/<role>/model``): every card says its
role's choice and the harness it runs on, an administrator sets or clears it with its history, a choice off its shape
is refused, and on the native harness so is a Bedrock model the deployment does not grant and price; on Kiro any id
is taken (Kiro checks it when the session starts)."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import pytest
from agents_handler_fixtures import USER
from agents_handler_fixtures import call as _call
from engineering_skills_fixtures import DELEGATED_ADMIN, engineering_skills

from engineering.runtime.test.unpriced import UNPRICED, unprice
from engineering.settings import read_role_models
from shared import agents_store as store

REGISTRY = '/agents/engineering/registry'
OPUS, SONNET, HAIKU = ('global.anthropic.claude-opus-5-5', 'global.anthropic.claude-sonnet-5-5',
                       'global.anthropic.claude-haiku-5-5')


@pytest.fixture(autouse=True)
def tables(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    with engineering_skills(monkeypatch):
        yield


def _put(lambda_context: Any, role: str, model: Any, **kwargs: Any) -> tuple[int, dict]:
    return _call(lambda_context, 'PUT', f'{REGISTRY}/{role}/model', body={'model': model}, **kwargs)


def _card(lambda_context: Any, role: str) -> dict[str, Any]:
    status, body = _call(lambda_context, 'GET', f'{REGISTRY}/{role}')
    assert status == 200, body
    return body['card']


def test_every_card_says_its_roles_model_choice_and_harness(lambda_context: Any) -> None:
    status, body = _call(lambda_context, 'GET', REGISTRY)
    assert status == 200, body
    assert {OPUS, SONNET, HAIKU} <= set(body['bedrock_enabled'])
    # (8.00.00: every granted Claude model is priced by default, from the AWS Price List read: runtime/caps.py)
    assert UNPRICED in body['bedrock_enabled']
    fixer = next(card for card in body['cards'] if card['id'] == 'fixer')
    assert {name: fixer[name] for name in ('model_choice', 'model_choice_updated_at', 'model_choice_updated_by',
                                           'runs_on')} == {
        'model_choice': None, 'model_choice_updated_at': None, 'model_choice_updated_by': None, 'runs_on': 'native'}
    # (a card names no model choice: its model.id is its default, so no card answers a template's choice)
    assert not [card['id'] for card in body['cards'] if 'template_model_choice' in card]


def test_an_administrator_sets_a_roles_model_and_clears_it_with_its_history(lambda_context: Any) -> None:
    status, body = _put(lambda_context, 'fixer', 'opus')
    assert status == 200, body
    assert (body['role'], body['model_choice'], body['updated_by']) == ('fixer', 'opus', 'alice')
    card = _card(lambda_context, 'fixer')
    assert (card['model_choice'], card['model_choice_updated_by']) == ('opus', 'alice')
    status, body = _put(lambda_context, 'fixer', None)
    assert (status, body['model_choice']) == (200, None)
    assert _card(lambda_context, 'fixer')['model_choice'] is None
    logs = store.get_agents_table().query(
        KeyConditionExpression='pk = :pk AND begins_with(sk, :log)',
        ExpressionAttributeValues={':pk': 'SETTINGS#engineering', ':log': 'LOG#'})['Items']
    assert sorted(log['role_model']['model'] for log in logs) == ['', 'opus']


@pytest.mark.parametrize('model', ['auto', 'haiku', 'sonnet', OPUS, HAIKU])
def test_a_named_choice_or_an_enabled_bedrock_id_is_taken_on_the_native_harness(lambda_context: Any,
                                                                                  model: str) -> None:
    assert _put(lambda_context, 'hunter', model)[0] == 200


@pytest.mark.parametrize('model', ['claude sonnet', 'https://example.com/model', '', 7, ['opus']])
def test_a_choice_off_its_shape_is_a_400(lambda_context: Any, model: Any) -> None:
    status, body = _put(lambda_context, 'fixer', model)
    if model == '':
        assert status == 200   # ('' is no choice: the role's default, as null)
        return
    assert status == 400
    assert 'a model is auto, opus, sonnet, haiku, fable, sol, terra or luna' in body['error']


def test_a_bedrock_id_the_deployment_does_not_price_is_refused_until_it_is_priced(
        lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    unprice(monkeypatch)   # (granted, its price taken out: every granted model is priced since 8.00.00)
    status, body = _put(lambda_context, 'fixer', UNPRICED)
    assert status == 400
    assert body['error'] == (f"{UNPRICED} isn't enabled in this deployment. An admin adds it with "
                             '-c engineeringModelPrices (docs/deployment.md).')
    monkeypatch.setenv('ENGINEERING_MODEL_PRICES', json.dumps({UNPRICED: {'input': '5', 'output': '25'}}))
    assert _put(lambda_context, 'fixer', UNPRICED)[0] == 200
    status, body = _call(lambda_context, 'GET', REGISTRY)
    assert UNPRICED in body['bedrock_enabled']


FABLE = 'global.anthropic.claude-fable-5-2'
FABLE_RETENTION = ("Fable needs this account's Bedrock data retention set to aws_review (Agent orchestration → "
                   'Automations → Set up or Change setup… → Before it can run), or choose another model; recorded as '
                   'inherit at the last deploy. Changed since? Run your usual full deploy (npm run deploy:infra with '
                   'the same -c flags, not CDK_DEPLOY_CHANGED=1) with a new -c modelAgreementRetry=<value> (letters, '
                   'digits, . _ -; e.g. 20261218); with the switch on, inherit or default is set to aws_review; '
                   'add -c engineeringFableRetention=false to only read it.')


def test_fable_is_listed_greyed_with_why_until_the_retention_is_aws_review(
        lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """(7.614.00) Fable is priced by default: the Registry lists it beside the enabled models, held back with the
    sentence and the recorded mode while the account's data retention (the resource's read-back) is not aws_review."""
    monkeypatch.setenv('ENGINEERING_FABLE_RETENTION', 'inherit')
    for name in ('BEDROCK_INFERENCE_SCOPE', 'ENGINEERING_MODEL_PRICES'):
        monkeypatch.delenv(name, raising=False)
    for path in (REGISTRY, f'{REGISTRY}/fixer'):
        status, body = _call(lambda_context, 'GET', path)
        assert status == 200, body
        assert FABLE not in body['bedrock_enabled']
        assert body.get('bedrock_refused') == {FABLE: FABLE_RETENTION}
        assert body.get('fable_retention_mode') == 'inherit'
    status, body = _put(lambda_context, 'fixer', 'fable')
    assert (status, body['error']) == (400, FABLE_RETENTION)
    monkeypatch.setenv('ENGINEERING_FABLE_RETENTION', 'aws_review')
    status, body = _call(lambda_context, 'GET', REGISTRY)
    assert FABLE in body['bedrock_enabled']
    assert body.get('bedrock_refused') == {}
    assert body.get('fable_retention_mode') == 'aws_review'
    assert _put(lambda_context, 'fixer', 'fable')[0] == 200


def test_with_no_recorded_mode_the_registry_says_unknown(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """(7.614.00) A listing where no mode is recorded (no ENGINEERING_FABLE_RETENTION) names it ``unknown``."""
    monkeypatch.delenv('ENGINEERING_FABLE_RETENTION', raising=False)
    for path in (REGISTRY, f'{REGISTRY}/fixer'):
        status, body = _call(lambda_context, 'GET', path)
        assert status == 200, body
        assert body.get('fable_retention_mode') == 'unknown'


#: (7.616.00) The record's parameter as the Agents API is told it (engineering-fable-retention.ts).
RECORD_PARAMETER = '/voc/engineering-fable/retention-mode'
INHERIT_HELD = FABLE_RETENTION   # (the sentence with the mode `inherit`)


class _RecordSsm:
    """GetParameter of the record alone, answering ``mode``; every call counted."""

    def __init__(self, mode: str) -> None:
        self.mode, self.calls = mode, 0

    def get_parameter(self, *, Name: str) -> dict[str, Any]:
        assert Name == RECORD_PARAMETER
        self.calls += 1
        return {'Parameter': {'Name': Name, 'Value': self.mode}}


def _read_at_request_time(monkeypatch: pytest.MonkeyPatch, *, step: float = 0.0) -> _RecordSsm:
    """The Agents API told the parameter's name, its stale token saying aws_review, and the parameter itself
    ``inherit``; ``step``: how far the clock moves at each look (61 s: every look is past the window)."""
    from botocore.exceptions import BotoCoreError, ClientError

    from engineering import model_choices
    from engineering.runtime.harness.retention_record import RetentionRecords

    monkeypatch.setenv('ENGINEERING_FABLE_RETENTION', 'aws_review')
    monkeypatch.setenv('ENGINEERING_FABLE_RETENTION_PARAMETER', RECORD_PARAMETER)
    for name in ('BEDROCK_INFERENCE_SCOPE', 'ENGINEERING_MODEL_PRICES'):
        monkeypatch.delenv(name, raising=False)
    ssm, now = _RecordSsm('inherit'), [0.0]

    def clock() -> float:
        now[0] += step
        return now[0]

    monkeypatch.setattr(model_choices, 'RECORDS', RetentionRecords(lambda: ssm, (ClientError, BotoCoreError), clock=clock))
    return ssm


def test_the_records_ssm_client_has_short_timeouts_one_attempt_and_is_built_once_on_first_use(
        monkeypatch: pytest.MonkeyPatch) -> None:
    """(7.616.00 round 1, Q2) The record's SSM client: 1 s to connect, 2 s to read, one attempt (a request waits at most
    about 3 s on it); built once, on the first read that needs it, never at import (no call is made here)."""
    import os
    import subprocess
    import sys
    from pathlib import Path

    from engineering import model_choices

    # (a fresh interpreter on lambda/ alone: a suite's sys.path may hold lambda/shared, whose logging.py would shadow the
    # standard library's)
    root = Path(model_choices.__file__).resolve().parents[1]
    imported = subprocess.run(
        [sys.executable, '-c', 'import engineering.model_choices as m; print(m._retention_ssm.cache_info().currsize)'],
        capture_output=True, text=True, check=False, timeout=120, cwd=root,
        env={**os.environ, 'PYTHONPATH': str(root)})
    assert (imported.returncode, imported.stdout.strip()) == (0, '0'), imported.stderr[-2000:]
    monkeypatch.setenv('AWS_DEFAULT_REGION', 'us-east-1')
    model_choices._retention_ssm.cache_clear()
    try:
        client = model_choices._retention_ssm()
        config = client.meta.config
        assert (config.connect_timeout, config.read_timeout, config.retries['total_max_attempts']) == (1, 2, 1)
        assert model_choices._retention_ssm() is client
        assert model_choices.RECORDS._client is model_choices._retention_ssm
    finally:
        model_choices._retention_ssm.cache_clear()


def _registry_says_inherit(lambda_context: Any, path: str) -> None:
    status, body = _call(lambda_context, 'GET', path)
    assert status == 200, body
    assert (FABLE in body['bedrock_enabled'], body.get('bedrock_refused'), body.get('fable_retention_mode')) == (
        False, {FABLE: INHERIT_HELD}, 'inherit')


def _save_is_refused(lambda_context: Any, _: str) -> None:
    status, body = _put(lambda_context, 'fixer', 'fable')
    assert (status, body.get('error')) == (400, INHERIT_HELD)


def _a_run_is_refused(_context: Any, _: str) -> None:
    from shared.agents_engineering_run_routes import requested_model
    from shared.exceptions import ValidationError

    with pytest.raises(ValidationError) as refused:
        requested_model({'model': 'fable'})
    assert str(refused.value) == INHERIT_HELD


def _readiness_reads_inherit(_context: Any, _: str) -> None:
    import agents_handler

    settings = agents_handler._readiness_settings()
    assert (settings.fable_retention, FABLE in (settings.retention_held or ()), FABLE in settings.native_models) == (
        'inherit', True, False)


@pytest.mark.parametrize(('reader', 'path'), [
    (_registry_says_inherit, REGISTRY), (_registry_says_inherit, f'{REGISTRY}/fixer'), (_save_is_refused, ''),
    (_a_run_is_refused, ''), (_readiness_reads_inherit, ''),
], ids=['registry-listing', 'registry-role-card', 'role-model-save', 'run-start-model', 'readiness-settings'])
def test_every_api_reader_takes_the_record_read_at_request_time(
        lambda_context: Any, monkeypatch: pytest.MonkeyPatch, reader: Any, path: str) -> None:
    """(7.616.00) The Agents API reads the record's SSM parameter for the request (model_choices ``request_env``),
    never its stale ``ENGINEERING_FABLE_RETENTION``: the Registry's listing and role card, the role model's save, a
    run's model (Run now, Start a run, a restart) and readiness's settings all see ``inherit``."""
    ssm = _read_at_request_time(monkeypatch)
    reader(lambda_context, path)
    assert ssm.calls == 1


def test_one_request_reads_the_record_once(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """(7.616.00) One request sees one value: with every look past the window (the clock 61 s on at each), a listing
    still makes one GetParameter, its three fields from it."""
    ssm = _read_at_request_time(monkeypatch, step=61.0)
    for path in (REGISTRY, f'{REGISTRY}/fixer'):
        before = ssm.calls
        _registry_says_inherit(lambda_context, path)
        assert ssm.calls == before + 1


def test_on_kiro_any_id_is_taken_and_the_card_says_kiro(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('ENGINEERING_HARNESS', 'kiro:fixer')
    assert _put(lambda_context, 'fixer', 'claude-sonnet-4.5')[0] == 200
    card = _card(lambda_context, 'fixer')
    assert (card['runs_on'], card['model_choice']) == ('kiro', 'claude-sonnet-4.5')
    assert _card(lambda_context, 'hunter')['runs_on'] == 'native'
    assert {role: model.choice for role, model in read_role_models(store.get_agents_table()).items()} == {
        'fixer': 'claude-sonnet-4.5'}


def test_only_a_launchable_role_with_a_model_body_from_an_administrator(lambda_context: Any) -> None:
    assert _put(lambda_context, 'coach', 'opus')[0] == 404
    assert _put(lambda_context, 'nobody', 'opus')[0] == 404
    status, body = _call(lambda_context, 'PUT', f'{REGISTRY}/fixer/model', body={'model': 'opus', 'role': 'x'})
    assert status == 400
    assert body['error'] == 'the body is {model: auto | opus | sonnet | haiku | <a model id> | null}'
    for claims in (USER, DELEGATED_ADMIN):
        assert _put(lambda_context, 'fixer', 'opus', claims=claims)[0] == 403


def test_the_route_is_404_while_the_module_is_off(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('ENGINEERING_AGENTS')
    assert _put(lambda_context, 'fixer', 'opus')[0] == 404
