"""(7.616.00) "Use Fable for the judgement seats" through the agents API (shared/agents_engineering_judgement_routes.py):
off by default; a deployment administrator turns it on or off, audited (a failed change too); what turning it on does
for each seat here: Fable natively where the deployment records ``aws_review``, else the reason; on Kiro the listed
Fable name, else why not. A workspace's administrator, a delegated caller and a user are refused."""
from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from agents_handler_fixtures import USER
from agents_handler_fixtures import call as _call
from engineering_skills_fixtures import DELEGATED_ADMIN, engineering_skills, set_env
from kiro_listing_fixtures import stored_listing as _listed

from engineering.judgement_fable import NO_LISTED_FABLE, SEATS, SETTING_SK
from shared import agents_store as store
from shared import engineering_kiro_key as kiro_key
from shared.agents_engineering_judgement_routes import _audit
from shared.engineering_settings_rows import setting_partition
from shared.engineering_settings_view import DEPLOYMENT_AUDIT_PK
from shared.ws_repo import WorkspaceScope

ROUTE = '/agents/engineering/judgement-fable'
FABLE = 'global.anthropic.claude-fable-5-2'
WORKSPACE_ADMIN = {'sub': 'ws-admin-sub', 'cognito:username': 'wendy'}
WORKSPACE_ID = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'
RETAINED = {'ENGINEERING_FABLE_RETENTION': 'aws_review',
            'ENGINEERING_MODEL_PRICES': json.dumps({FABLE: {'input': '8', 'output': '40'}})}


@pytest.fixture(autouse=True)
def tables(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    with engineering_skills(monkeypatch):
        yield


def _audits() -> list[tuple[str, str, str]]:
    rows = store.get_agents_table().query(KeyConditionExpression='pk = :pk',
                                          ExpressionAttributeValues={':pk': DEPLOYMENT_AUDIT_PK})['Items']
    return sorted((row['kind'], row['status'], row['actor']) for row in rows)


def test_it_is_off_by_default(lambda_context: Any) -> None:
    status, body = _call(lambda_context, 'GET', ROUTE)
    assert (status, body['on'], body['by'], sorted(body['seats'])) == (200, False, None, sorted(SEATS))


def test_an_administrator_turns_it_on_and_off_each_audited(lambda_context: Any) -> None:
    on = _call(lambda_context, 'PUT', ROUTE, body={'on': True})
    off = _call(lambda_context, 'PUT', ROUTE, body={'on': False})
    row = store.get_agents_table().get_item(Key={'pk': setting_partition('engineering', None), 'sk': SETTING_SK})['Item']
    # (R3A) the audit rows, which no erasure can rewrite, name the administrator by their sub; the setting shows the name
    assert (on[0], on[1]['on'], on[1]['by'], off[1]['on'], row['on'], _audits()) == (
        200, True, 'alice', False, False,
        [('judgement_fable.off', 'requested', 'admin-sub'), ('judgement_fable.on', 'requested', 'admin-sub')])


def test_a_workspaces_audit_row_lands_in_its_own_audit_partition_never_the_deployments() -> None:
    """(8.00.00 review; the owner's decision #14) A set inside a workspace is audited in ``WS#{ws}#AUDIT#engineering``,
    an audit partition the audit-row guard covers (kept when the workspace is deleted); nothing in its settings
    partition, nothing in ``AUDIT#engineering``."""
    workspace, at = WorkspaceScope(WORKSPACE_ID), datetime(2026, 12, 30, 9, 0, tzinfo=UTC)
    _audit(store.get_agents_table(), 'judgement_fable.on', 'requested', by='ws-admin-sub', at=at, row_id='ab12cd34',
           workspace=workspace)
    rows = store.get_agents_table().query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={
        ':pk': f'WS#{WORKSPACE_ID}#AUDIT#engineering'})['Items']
    settings = store.get_agents_table().query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={
        ':pk': setting_partition('engineering', workspace)})['Items']
    assert ([(row['sk'], row['kind'], row['actor'], row['workspace_id']) for row in rows], settings, _audits()) == (
        [(f'{at.isoformat()}#ab12cd34#requested', 'judgement_fable.on', 'ws-admin-sub', WORKSPACE_ID)], [], [])


def test_a_get_after_turning_it_on_reads_the_stored_row(lambda_context: Any) -> None:
    """voc-eval2's 12-19 10:14: a PUT answers from what it saved, so only a later GET shows the stored row is read
    (``stored_setting``): on, by the administrator who turned it on, and when."""
    assert _call(lambda_context, 'PUT', ROUTE, body={'on': True})[0] == 200
    status, body = _call(lambda_context, 'GET', ROUTE)
    assert (status, body['on'], body['by'], bool(body['at'])) == (200, True, 'alice', True)


def test_with_aws_review_each_native_seat_would_run_fable(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    set_env(monkeypatch, **RETAINED)
    seats = _call(lambda_context, 'GET', ROUTE)[1]['seats']
    assert {seat: (shown['applies'], shown['model'], shown['reason']) for seat, shown in seats.items()} == dict.fromkeys(
        sorted(SEATS), (True, 'fable', None))


def test_without_aws_review_each_seat_says_why_it_keeps_opus(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    set_env(monkeypatch, ENGINEERING_MODEL_PRICES=RETAINED['ENGINEERING_MODEL_PRICES'], ENGINEERING_FABLE_RETENTION='default')
    seats = _call(lambda_context, 'GET', ROUTE)[1]['seats']
    assert ({shown['applies'] for shown in seats.values()},
            all('aws_review' in str(shown['reason']) for shown in seats.values())) == ({False}, True)


RECORD = '/voc/engineering-fable/retention-mode'


def _recorded_in_its_parameter(monkeypatch: pytest.MonkeyPatch, mode: str, *, stale: str | None = None) -> MagicMock:
    """The Agents API as deployed since 7.616.00: it is told the record's parameter and reads it at request time
    (``model_choices.request_env``), the parameter answering ``mode``; ``stale``: the deploy-time token left in its env
    (none by default, as the stack sets it)."""
    from botocore.exceptions import BotoCoreError, ClientError

    from engineering import model_choices
    from engineering.runtime.harness.retention_record import RetentionRecords

    set_env(monkeypatch, ENGINEERING_FABLE_RETENTION_PARAMETER=RECORD,
         ENGINEERING_MODEL_PRICES=RETAINED['ENGINEERING_MODEL_PRICES'])
    if stale is None:
        monkeypatch.delenv('ENGINEERING_FABLE_RETENTION', raising=False)
    else:
        monkeypatch.setenv('ENGINEERING_FABLE_RETENTION', stale)
    ssm = MagicMock()
    ssm.get_parameter.return_value = {'Parameter': {'Name': RECORD, 'Value': mode}}
    monkeypatch.setattr(model_choices, 'RECORDS', RetentionRecords(lambda: ssm, (ClientError, BotoCoreError)))
    return ssm


def _lines(lambda_context: Any, method: str = 'GET') -> dict[str, tuple[bool, str | None, bool]]:
    """Each seat's line as the route answers it: whether it applies, its model, and whether its reason names the
    record's mode ``inherit``."""
    answer = _call(lambda_context, method, ROUTE, body={'on': True} if method == 'PUT' else None)[1]
    return {seat: (shown['applies'], shown['model'], 'recorded as inherit' in str(shown['reason']))
            for seat, shown in answer['seats'].items()}


@pytest.mark.parametrize('method', ['GET', 'PUT'])
def test_a_stack_recording_aws_review_in_its_parameter_shows_each_native_seat_running_fable(
        lambda_context: Any, monkeypatch: pytest.MonkeyPatch, method: str) -> None:
    """voc-lead's 08:06 MUST-FIX: the record comes only from the parameter (no token in the env), read once for the
    request, and what the seats show is what a start would run."""
    ssm = _recorded_in_its_parameter(monkeypatch, 'aws_review')
    assert (_lines(lambda_context, method), ssm.get_parameter.call_count) == (
        dict.fromkeys(sorted(SEATS), (True, 'fable', False)), 1)


@pytest.mark.parametrize(('mode', 'stale', 'shown'), [
    ('inherit', 'aws_review', (False, None, True)),
    ('aws_review', 'default', (True, 'fable', False)),
], ids=['parameter-inherit-token-aws_review', 'parameter-aws_review-token-default'])
def test_the_parameter_wins_over_a_stale_token(lambda_context: Any, monkeypatch: pytest.MonkeyPatch, mode: str,
                                               stale: str, shown: tuple[bool, str | None, bool]) -> None:
    _recorded_in_its_parameter(monkeypatch, mode, stale=stale)
    assert _lines(lambda_context) == dict.fromkeys(sorted(SEATS), shown)


def test_readiness_reads_the_models_the_setting_makes_the_seats_run(lambda_context: Any,
                                                                   monkeypatch: pytest.MonkeyPatch) -> None:
    """voc-lead's 12-19 09:45 should-fix: the settings readiness checks (``agents_handler._readiness_settings``) read
    the stored setting, so with it on and ``aws_review`` recorded each native seat's run model is Fable, the one its
    ``bedrock_models`` check asks Bedrock for; off, the cards' models as before."""
    import agents_handler

    set_env(monkeypatch, **RETAINED)
    off = agents_handler._readiness_settings().run_models()
    assert _call(lambda_context, 'PUT', ROUTE, body={'on': True})[0] == 200
    on = agents_handler._readiness_settings().run_models()
    assert ({seat: on[seat] for seat in SEATS if seat in on}, [seat for seat in SEATS if off.get(seat) == FABLE]) == (
        {seat: FABLE for seat in SEATS if seat in on}, [])


def test_on_kiro_a_seat_shows_the_listed_fable_or_why_not(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    set_env(monkeypatch, ENGINEERING_HARNESS='kiro:hunter', ENGINEERING_KIRO_KEY_PARAMETER='/voc/engineering-kiro/api-key')
    before = _call(lambda_context, 'GET', ROUTE)[1]['seats']['hunter']
    _listed(['claude-opus-5.5', 'claude-fable-5.2'])
    after = _call(lambda_context, 'GET', ROUTE)[1]['seats']['hunter']
    assert (before, after) == ({'applies': False, 'model': None, 'reason': NO_LISTED_FABLE},
                               {'applies': True, 'model': 'claude-fable-5.2', 'reason': None})


def test_readiness_names_the_listed_fable_a_kiro_seat_runs_with_the_setting_on(lambda_context: Any,
                                                                             monkeypatch: pytest.MonkeyPatch) -> None:
    """(7.617.00, voc-lead's 12-19 11:03) Readiness's settings read the stored key's listing where a seat runs on Kiro
    with the setting on, so the Kiro check's line names the listed Fable that seat runs; off, none is read."""
    import agents_handler

    set_env(monkeypatch, ENGINEERING_HARNESS='kiro:hunter', ENGINEERING_KIRO_KEY_PARAMETER='/voc/engineering-kiro/api-key')
    _listed(['claude-opus-5.5', 'claude-fable-5.2'])
    assert agents_handler._readiness_settings().judgement_kiro == {}
    assert _call(lambda_context, 'PUT', ROUTE, body={'on': True})[0] == 200
    assert agents_handler._readiness_settings().judgement_kiro == {'hunter': 'claude-fable-5.2'}


@pytest.mark.parametrize('body', [{}, {'on': 'yes'}, {'on': 1}, {'on': True, 'more': 1}],
                         ids=['none', 'text', 'number', 'extra'])
def test_a_body_off_its_shape_is_a_400_and_changes_nothing(lambda_context: Any, body: dict[str, Any]) -> None:
    status, _answer = _call(lambda_context, 'PUT', ROUTE, body=body)
    assert (status, _audits()) == (400, [])


def test_a_failed_change_is_audited_and_answers_503(lambda_context: Any) -> None:
    refused = boto3.client('dynamodb', region_name='us-east-1').exceptions.ProvisionedThroughputExceededException(
        {'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'no'}}, 'PutItem')
    table = store.get_agents_table()
    real = table.put_item

    def put_item(**kwargs: Any) -> Any:
        if kwargs['Item'].get('sk') == SETTING_SK:
            raise refused
        return real(**kwargs)

    with patch('shared.agents_engineering_judgement_routes._agents_table', return_value=_Proxy(table, put_item)):
        status, _body = _call(lambda_context, 'PUT', ROUTE, body={'on': True})
    assert (status, _audits()) == (503, [('judgement_fable.on', 'failed', 'admin-sub'),
                                         ('judgement_fable.on', 'requested', 'admin-sub')])


def test_a_set_whose_effect_cannot_be_read_is_said_saved(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """voc-eval2's 11:21: saved and audited, the listing's read failing after: 200 with the setting, never 503."""
    set_env(monkeypatch, ENGINEERING_HARNESS='kiro:hunter', ENGINEERING_KIRO_KEY_PARAMETER='/voc/engineering-kiro/api-key')
    refused = boto3.client('dynamodb', region_name='us-east-1').exceptions.ProvisionedThroughputExceededException(
        {'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'no'}}, 'GetItem')
    with patch.object(kiro_key, 'stored_listing', side_effect=refused):
        status, body = _call(lambda_context, 'PUT', ROUTE, body={'on': True})
    assert (status, body['on'], body.get('seats_unread'), _audits()) == (
        200, True, True, [('judgement_fable.on', 'requested', 'admin-sub')])


class _Proxy:
    """The table with its put_item replaced, every other call as it is."""

    def __init__(self, table: Any, put_item: Any) -> None:
        self._table, self.put_item = table, put_item

    def __getattr__(self, name: str) -> Any:
        return getattr(self._table, name)


@pytest.mark.parametrize('claims', [WORKSPACE_ADMIN, DELEGATED_ADMIN, USER], ids=['workspace-admin', 'delegated', 'user'])
def test_only_a_deployment_administrator_reaches_it(lambda_context: Any, claims: dict[str, Any]) -> None:
    answers = [_call(lambda_context, 'GET', ROUTE, claims=claims)[0],
               _call(lambda_context, 'PUT', ROUTE, body={'on': True}, claims=claims)[0]]
    assert (answers, _audits()) == ([403, 403], [])
