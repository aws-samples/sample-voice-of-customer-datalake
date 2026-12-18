"""The engineering agents' Kiro API key (7.615.00; the models note, section 6 and tests 3-5): a deployment
administrator stores, replaces and removes it through the agents API, write-only (``GET`` answers whether one is set
and its last four characters, never the value), as 7.53.00's SSM SecureString under the stack's key (voc-lead's 21:53:
decision 19), each change audited before it (``AUDIT#engineering``) and a failed one too; removing it deletes the
parameter, whoever stored it, and drops the listing. A workspace administrator, a delegated caller and a plain user are refused on every route, and the key
reaches no answer, row or log line: a canary longer than four characters, no five-character run of it anywhere."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from agents_handler_fixtures import USER
from agents_handler_fixtures import call as _call
from engineering_skills_fixtures import DELEGATED_ADMIN, engineering_skills

from engineering.connectors.connections import PARAMETER_KEY_ENV
from engineering.runtime.harness_switch import KEY_PARAMETER_ENV
from shared import agents_engineering_kiro_routes as kiro_routes
from shared import agents_store as store
from shared import engineering_kiro_key as kiro_key
from shared import engineering_kiro_listing as kiro_listing
from shared.exceptions import AuthorizationError

KEY_ROUTE = '/agents/engineering/kiro-key'
STATE_ROUTE = '/agents/engineering/kiro'
PARAMETER = '/test-voc/engineering-kiro/api-key'
CANARY = 'kiro-canary-7Qw2Lp9ZxV4tR8mN3bH6'
OTHER = 'kiro-second-Hy5Jk2Ws8Pd3Nc6Rf9'
#: A workspace's administrator who is not the deployment's (no admins group).
WORKSPACE_ADMIN = {'sub': 'ws-admin-sub', 'cognito:username': 'wendy'}


@pytest.fixture
def stack(monkeypatch: pytest.MonkeyPatch) -> Iterator[dict[str, Any]]:
    """The tables and the module on, with the stack's key and the key's parameter name the API is given."""
    with engineering_skills(monkeypatch):
        cmk = boto3.client('kms', region_name='us-east-1').create_key()['KeyMetadata']['Arn']
        monkeypatch.setenv(KEY_PARAMETER_ENV, PARAMETER)
        monkeypatch.setenv(PARAMETER_KEY_ENV, cmk)
        yield {'cmk': cmk, 'ssm': boto3.client('ssm', region_name='us-east-1')}


def _stored(stack: dict[str, Any]) -> list[dict[str, Any]]:
    """The key's parameter as SSM describes it (its type and key), or none."""
    return stack['ssm'].describe_parameters(
        ParameterFilters=[{'Key': 'Name', 'Option': 'Equals', 'Values': [PARAMETER]}])['Parameters']


def _value(stack: dict[str, Any]) -> str:
    return stack['ssm'].get_parameter(Name=PARAMETER, WithDecryption=True)['Parameter']['Value']


def _rows(prefix: str) -> list[dict[str, Any]]:
    return store.get_agents_table().query(
        KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': prefix})['Items']


def _no_run_of(key: str, *texts: Any) -> list[str]:
    """Each five-character run of ``key`` found in ``texts`` (as JSON): none may be there (last4 at most)."""
    blob = json.dumps(texts, default=str)
    return sorted({key[start:start + 5] for start in range(len(key) - 4) if key[start:start + 5] in blob})


def test_an_administrator_stores_the_key_write_only_and_get_answers_its_last_four_only(lambda_context: Any,
                                                                                       stack: dict[str, Any]) -> None:
    status, stored = _call(lambda_context, 'PUT', KEY_ROUTE, body={'key': CANARY})
    [described] = _stored(stack)
    shown = _call(lambda_context, 'GET', STATE_ROUTE)
    assert (status, stored['set'], stored['last4'], _value(stack), described['Type'], described['KeyId'],
            described['Tier'], shown[0], shown[1]['set'], shown[1]['last4'], shown[1]['stored_by']) == (
        200, True, CANARY[-4:], CANARY, 'SecureString', stack['cmk'], 'Standard', 200, True, CANARY[-4:], 'alice')


def test_replacing_the_key_overwrites_it_and_audits_set_then_replace(lambda_context: Any,
                                                                          stack: dict[str, Any]) -> None:
    _call(lambda_context, 'PUT', KEY_ROUTE, body={'key': CANARY})
    status, body = _call(lambda_context, 'PUT', KEY_ROUTE, body={'key': OTHER})
    kinds = sorted((row['kind'], row['status']) for row in _rows(kiro_key.AUDIT_PK))
    assert (status, body['last4'], _value(stack), kinds) == (
        200, OTHER[-4:], OTHER, [('kiro_key.replace', 'requested'), ('kiro_key.set', 'requested')])


def test_removing_the_key_deletes_the_parameter_and_drops_the_listing(lambda_context: Any,
                                                                                    stack: dict[str, Any]) -> None:
    _call(lambda_context, 'PUT', KEY_ROUTE, body={'key': CANARY})
    store.get_agents_table().put_item(Item={'pk': kiro_key.SETTINGS_PK, 'sk': kiro_listing.MODELS_SK, 'models': ['m']})
    status, body = _call(lambda_context, 'DELETE', KEY_ROUTE)
    marker = store.get_agents_table().get_item(Key={'pk': kiro_key.SETTINGS_PK, 'sk': kiro_key.KEY_SK})['Item']
    listing = store.get_agents_table().get_item(Key={'pk': kiro_key.SETTINGS_PK, 'sk': kiro_listing.MODELS_SK})['Item']
    shown = _call(lambda_context, 'GET', STATE_ROUTE)[1]
    # (7.615.00's commit review: the listing's row is left as it was, its lock included; nothing of it is shown)
    assert (status, body['set'], marker['set'], marker['removed_by'], 'removed_at' in marker, listing['models'],
            shown['models'], _stored(stack)) == (200, False, False, 'alice', True, ['m'], [], [])


def test_removing_deletes_a_key_an_operator_stored_by_hand_before_7_615(lambda_context: Any,
                                                                        stack: dict[str, Any]) -> None:
    stack['ssm'].put_parameter(Name=PARAMETER, Value=CANARY, Type='SecureString', KeyId=stack['cmk'])
    status, body = _call(lambda_context, 'DELETE', KEY_ROUTE)
    assert (status, body['set'], _stored(stack)) == (200, False, [])


def test_a_failed_store_writes_its_failed_row_and_answers_503_storing_nothing(lambda_context: Any,
                                                                              stack: dict[str, Any]) -> None:
    del stack
    refused = boto3.client('ssm', region_name='us-east-1').exceptions.InternalServerError(
        {'Error': {'Code': 'InternalServerError', 'Message': 'quotes nothing'}}, 'PutParameter')
    with patch.object(kiro_key, '_put_parameter', side_effect=refused):
        status, _body = _call(lambda_context, 'PUT', KEY_ROUTE, body={'key': CANARY})
    rows = sorted((row['kind'], row['status']) for row in _rows(kiro_key.AUDIT_PK))
    state = store.get_agents_table().get_item(Key={'pk': kiro_key.SETTINGS_PK, 'sk': kiro_key.KEY_SK}).get('Item')
    assert (status, rows, state) == (503, [('kiro_key.set', 'failed'), ('kiro_key.set', 'requested')], None)


def _state_unwritable() -> Any:
    """The state row's write refused (the table throttled), every other call as it is."""
    refused = boto3.client('dynamodb', region_name='us-east-1').exceptions.ProvisionedThroughputExceededException(
        {'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'quotes nothing'}}, 'PutItem')
    return patch.object(kiro_key, '_put_state', create=True, side_effect=refused)


def test_a_key_stored_whose_record_fails_is_said_stored_and_audited_so(lambda_context: Any,
                                                                       stack: dict[str, Any]) -> None:
    """voc-eval's should-fix (23:47): the parameter put, its state row refused. The person is never told it failed:
    the answer says it is stored and asks to store it again to record it, and the audit says so."""
    with _state_unwritable():
        status, body = _call(lambda_context, 'PUT', KEY_ROUTE, body={'key': CANARY})
    rows = sorted(row['status'] for row in _rows(kiro_key.AUDIT_PK))
    assert (status, 'is stored' in str(body), _value(stack), rows) == (
        503, True, CANARY, ['requested', 'stored_unrecorded'])


def test_a_key_removed_whose_record_fails_is_said_removed_and_audited_so(lambda_context: Any,
                                                                         stack: dict[str, Any]) -> None:
    """The same on removal: the parameter deleted, its state row refused."""
    _call(lambda_context, 'PUT', KEY_ROUTE, body={'key': CANARY})
    with _state_unwritable():
        status, body = _call(lambda_context, 'DELETE', KEY_ROUTE)
    rows = sorted((row['kind'], row['status']) for row in _rows(kiro_key.AUDIT_PK) if row['kind'] == 'kiro_key.remove')
    assert (status, 'is removed' in str(body), _stored(stack), rows) == (
        503, True, [], [('kiro_key.remove', 'removed_unrecorded'), ('kiro_key.remove', 'requested')])


@pytest.mark.parametrize('claims', [WORKSPACE_ADMIN, DELEGATED_ADMIN, USER], ids=['workspace-admin', 'delegated', 'user'])
def test_only_a_deployment_administrator_acting_for_themselves_reaches_the_routes(lambda_context: Any,
                                                                                stack: dict[str, Any],
                                                                                claims: dict[str, Any]) -> None:
    answers = [_call(lambda_context, method, path, body=body, claims=claims)[0] for method, path, body in (
        ('PUT', KEY_ROUTE, {'key': CANARY}), ('DELETE', KEY_ROUTE, None), ('GET', STATE_ROUTE, None))]
    assert (answers, _stored(stack), _rows(kiro_key.AUDIT_PK)) == ([403] * 3, [], [])


def test_every_route_goes_through_the_engineering_gate_as_every_engineering_write(lambda_context: Any,
                                                                                 stack: dict[str, Any]) -> None:
    """The engineering gate, never the directory's group alone (default's admins once the agents are its; the roles'
    models' round-2 security finding): it refuses, so each route answers 403 and writes nothing."""
    with patch.object(kiro_routes, 'require_engineering_admin', create=True,
                      side_effect=AuthorizationError('not an engineering admin')) as gate:
        answers = [_call(lambda_context, method, path, body=body)[0] for method, path, body in (
            ('PUT', KEY_ROUTE, {'key': CANARY}), ('DELETE', KEY_ROUTE, None), ('GET', STATE_ROUTE, None))]
    assert (answers, gate.call_count, _stored(stack), _rows(kiro_key.AUDIT_PK)) == ([403] * 3, 3, [], [])


@pytest.mark.parametrize('body', [{'key': ''}, {'key': 'short'}, {'key': 'k' * 15}, {'key': 'has a space in it ok'},
                                  {'key': 7}, {'key': CANARY, 'more': 1}, {}],
                         ids=['empty', 'short', 'fifteen', 'space', 'number', 'extra', 'none'])
def test_a_key_off_its_shape_is_a_400_and_stores_nothing(lambda_context: Any, stack: dict[str, Any],
                                                        body: dict[str, Any]) -> None:
    status, _answer = _call(lambda_context, 'PUT', KEY_ROUTE, body=body)
    assert (status, _stored(stack), _rows(kiro_key.AUDIT_PK)) == (400, [], [])


def test_a_key_of_sixteen_characters_the_floor_is_stored(lambda_context: Any, stack: dict[str, Any]) -> None:
    status, body = _call(lambda_context, 'PUT', KEY_ROUTE, body={'key': 'k' * 16})
    assert (status, body['last4'], _value(stack)) == (200, 'kkkk', 'k' * 16)


def test_the_key_reaches_no_answer_row_or_log_line(lambda_context: Any, stack: dict[str, Any]) -> None:
    del stack
    with patch.object(kiro_key.logger, 'info') as info, patch.object(kiro_key.logger, 'warning') as warning:
        answers = [_call(lambda_context, 'PUT', KEY_ROUTE, body={'key': CANARY}),
                   _call(lambda_context, 'GET', STATE_ROUTE)]
        # The rows as the store left them (the DELETE overwrites the state row: voc-eval2's 01:46), then after it.
        stored_rows = store.get_agents_table().scan()['Items']
        answers.append(_call(lambda_context, 'DELETE', KEY_ROUTE))
    rows = [*stored_rows, *store.get_agents_table().scan()['Items']]
    logged = [call.args + tuple(call.kwargs.values()) for call in info.call_args_list + warning.call_args_list]
    assert _no_run_of(CANARY[:-4], answers, rows, logged) == []
