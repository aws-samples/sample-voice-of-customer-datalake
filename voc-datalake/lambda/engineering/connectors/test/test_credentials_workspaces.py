"""A connection's and a GitHub App's credentials per workspace (8.00.00, W5b; D8: no workspace reads or changes
another's credentials): the writer (connections.py ConnectionStore) and the broker's reader (credentials.py) name each
parameter in the running scope (shared/engineering_parameters.py), a workspace's under its own segment, the
deployment's as before; a warm reader keeps each scope's answer apart; there is no fallback across scopes."""
from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from engineering.connectors.connections import Actor, ConnectionStore, app_key_parameter, parse_request
from engineering.connectors.credentials import AppKeys, ParameterStoreCredentials
from engineering.connectors.hosts import NoConnection
from engineering.connectors.test.app_keys import APP_ID, connection_body, parameter_value, pem
from engineering.connectors.test.connections_aws import connections_aws
from shared.engineering_scope import use_scope

PREFIX = '/voc/engineering/'
WS_A = 'ws_01JDA7K3M9Q2R5T8V0W4X6Y1A1'
WS_B = 'ws_01JDA7K3M9Q2R5T8V0W4X6Y1B2'
ADMIN = Actor(subject='admin-sub', name='alice')
WHEN = datetime(2026, 11, 14, 9, 30, tzinfo=UTC)


@pytest.fixture
def aws() -> Iterator[tuple[Any, Any, str]]:
    with mock_aws():
        yield connections_aws('voc-agents-test')


def _store(aws: tuple[Any, Any, str]) -> ConnectionStore:
    table, ssm, key_id = aws
    return ConnectionStore(table, lambda: ssm, PREFIX, key_id, lambda _connection: [], clock=lambda: WHEN)


def _save(aws: tuple[Any, Any, str], scope: str, repository: str) -> None:
    with use_scope(scope):
        _store(aws).save('refunds', parse_request(connection_body(repository=repository)), ADMIN)


def _value(ssm: Any, name: str) -> dict[str, Any]:
    return json.loads(ssm.get_parameter(Name=name, WithDecryption=True)['Parameter']['Value'])


def _connected_in_three_scopes(aws: tuple[Any, Any, str]) -> Any:
    """``refunds`` connected in A, in B and in the deployment's own scope, each to its own repository; the SSM
    client."""
    _save(aws, WS_A, 'example-org/alpha')
    _save(aws, WS_B, 'example-org/beta')
    _save(aws, 'default', 'example-org/deploy')
    return aws[1]


def test_two_workspaces_connecting_one_id_keep_two_parameters_and_the_deployments_keeps_its_name(aws: Any) -> None:
    ssm = _connected_in_three_scopes(aws)
    assert _value(ssm, f'{PREFIX}ws/{WS_A}/refunds')['repository'] == 'example-org/alpha'
    assert _value(ssm, f'{PREFIX}ws/{WS_B}/refunds')['repository'] == 'example-org/beta'
    assert _value(ssm, f'{PREFIX}refunds')['repository'] == 'example-org/deploy'   # (the name of before)


def test_one_workspaces_removal_leaves_the_others_credential(aws: Any) -> None:
    ssm = _connected_in_three_scopes(aws)
    with use_scope(WS_A):
        _store(aws).remove('refunds', ADMIN)
    with pytest.raises(ClientError, match='ParameterNotFound'):
        ssm.get_parameter(Name=f'{PREFIX}ws/{WS_A}/refunds')
    assert _value(ssm, f'{PREFIX}ws/{WS_B}/refunds')['repository'] == 'example-org/beta'
    assert _value(ssm, f'{PREFIX}refunds')['repository'] == 'example-org/deploy'


def test_the_brokers_reader_reads_the_runs_scope_and_keeps_each_scopes_answer_apart(aws: Any) -> None:
    _, ssm, _ = aws
    _save(aws, WS_A, 'example-org/alpha')
    _save(aws, WS_B, 'example-org/beta')
    reader = ParameterStoreCredentials(PREFIX, client=lambda: ssm)
    with use_scope(WS_A):
        assert reader.get('refunds').repository == 'alpha'
    with use_scope(WS_B):   # (the same warm reader: A's cached answer is never B's)
        assert reader.get('refunds').repository == 'beta'


def test_a_scope_with_no_credential_of_its_own_has_none(aws: Any) -> None:
    _, ssm, _ = aws
    _save(aws, 'default', 'example-org/deploy')
    _save(aws, WS_A, 'example-org/alpha')
    reader = ParameterStoreCredentials(PREFIX, client=lambda: ssm)
    with use_scope(WS_B), pytest.raises(NoConnection):
        reader.get('refunds')   # (never the deployment's or A's)
    with use_scope(WS_A):
        assert reader.get('refunds').repository == 'alpha'


def test_an_apps_key_is_read_from_its_own_scope_only(aws: Any) -> None:
    _, ssm, _ = aws
    with use_scope(WS_A):
        name = app_key_parameter(PREFIX, APP_ID)
    assert name == f'{PREFIX}ws/{WS_A}/_github-app/{APP_ID}/key'
    ssm.put_parameter(Name=name, Type='SecureString',
                      Value=json.dumps({'app_id': APP_ID, 'slug': 'voc-agents-a', 'private_key': pem()}))
    keys = AppKeys(PREFIX, client=lambda: ssm)
    with use_scope(WS_A):
        assert keys.get(APP_ID) is not None
    for scope in (WS_B, 'default'):
        with use_scope(scope), pytest.raises(NoConnection):
            keys.get(APP_ID)


def test_a_connection_naming_its_apps_key_resolves_it_in_the_same_scope(aws: Any) -> None:
    _, ssm, _ = aws
    reference = {**json.loads(parameter_value()), 'key': 'app'}
    del reference['private_key']
    ssm.put_parameter(Name=f'{PREFIX}ws/{WS_A}/refunds', Type='SecureString', Value=json.dumps(reference))
    ssm.put_parameter(Name=f'{PREFIX}ws/{WS_A}/_github-app/{APP_ID}/key', Type='SecureString',
                      Value=json.dumps({'app_id': APP_ID, 'slug': 'voc-agents-a', 'private_key': pem()}))
    with use_scope(WS_A):
        assert ParameterStoreCredentials(PREFIX, client=lambda: ssm).get('refunds').app_id == APP_ID
    with use_scope(WS_B), pytest.raises(NoConnection):   # (B's same id names no parameter: nothing of A's is read)
        ParameterStoreCredentials(PREFIX, client=lambda: ssm).get('refunds')
