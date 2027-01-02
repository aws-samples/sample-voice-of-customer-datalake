"""A workspace's GitHub Issues source, followed by that workspace's connections (8.00.00: issues_config.py with
``workspace_id``, issues_settings_store.py ``ParameterStore``): a follow, an unfollow and a status read and write the
workspace's own credentials parameter of the plugin (``{prefix}/{ws}/credentials/github_issues``, the plugin's bare
keys), never the deployment's shared secret nor another workspace's parameter, and never turn the deployment's one
schedule rule on; the follow (issues_sync.py ``IssuesFollow``) names the workspace of the request's engineering scope.
Against moto's SSM and KMS."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from moto import mock_aws

from engineering.connectors import issues_config
from engineering.connectors.issues_config import (
    IssuesConfig,
    IssuesConfigRefused,
    IssuesSettingsFull,
    dispatch,
    parse_request,
    request_workspace,
)
from engineering.connectors.issues_settings_store import ParameterStore
from engineering.connectors.issues_sync import IssuesFollow
from engineering.connectors.test.issues_fakes import RULE, FakeEvents, FakeSecrets
from shared.engineering_scope import use_scope
from shared.workspace_ids import credentials_parameter_name

PREFIX = '/voc/ws'
WS_A = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'
WS_B = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0BB'
APP_ID = '4242'
FOLLOW = {'action': 'follow', 'connection_id': 'shop', 'repository': 'example-org/shop', 'app_id': APP_ID}


@pytest.fixture
def aws() -> Iterator[tuple[Any, str]]:
    with mock_aws():
        ssm = boto3.client('ssm', region_name='us-east-1')
        key = boto3.client('kms', region_name='us-east-1').create_key()['KeyMetadata']['Arn']
        yield ssm, key


def _name(ws: str) -> str:
    return credentials_parameter_name(PREFIX, ws, 'github_issues')


def _stored(ssm: Any, ws: str) -> dict[str, Any] | None:
    try:
        return json.loads(ssm.get_parameter(Name=_name(ws), WithDecryption=True)['Parameter']['Value'])
    except ssm.exceptions.ParameterNotFound:
        return None


def _save(ssm: Any, key: str, ws: str, keys: dict[str, Any]) -> None:
    """What the Integrations API's save in the workspace writes: the plugin's bare keys."""
    ssm.put_parameter(Name=_name(ws), Value=json.dumps(keys), Type='SecureString', KeyId=key, Overwrite=True)


def _config(ssm: Any, key: str, ws: str, events: FakeEvents) -> IssuesConfig:
    return IssuesConfig(ParameterStore(PREFIX, ws, lambda: ssm, key), RULE, lambda: events, enables_schedule=False)


def _run(ssm: Any, key: str, request: dict[str, Any], events: FakeEvents | None = None) -> dict[str, Any]:
    events = events or FakeEvents()
    action, arguments = parse_request(request)
    return dispatch(_config(ssm, key, str(request_workspace(request)), events), action, arguments)


def test_a_follow_in_a_workspace_writes_its_own_parameter_with_the_plugins_bare_keys(aws: tuple[Any, str]):
    ssm, key = aws
    _save(ssm, key, WS_A, {'labels': 'bug'})
    answer = _run(ssm, key, {**FOLLOW, 'workspace_id': WS_A})
    assert (answer['repos'], answer['repos_managed'], answer['github_app_id']) == (
        ['example-org/shop'], ['example-org/shop'], APP_ID)
    assert _stored(ssm, WS_A) == {'labels': 'bug', 'repos': 'example-org/shop', 'repos_managed': 'example-org/shop',
                                  'github_app_id': APP_ID}
    assert _stored(ssm, WS_B) is None   # (another workspace's parameter is never made)


def test_a_workspaces_first_follow_makes_its_parameter(aws: tuple[Any, str]):
    ssm, key = aws
    _run(ssm, key, {**FOLLOW, 'workspace_id': WS_A})
    assert _stored(ssm, WS_A) == {'repos': 'example-org/shop', 'repos_managed': 'example-org/shop',
                                  'github_app_id': APP_ID}


def test_a_workspaces_follow_never_turns_the_deployments_schedule_on(aws: tuple[Any, str]):
    ssm, key = aws
    events = FakeEvents(state='DISABLED')
    answer = _run(ssm, key, {**FOLLOW, 'workspace_id': WS_A}, events)
    assert (events.enabled, answer['schedule_enabled']) == ([], False)


def test_a_workspaces_unfollow_and_status_read_its_own_source_only(aws: tuple[Any, str]):
    ssm, key = aws
    _save(ssm, key, WS_B, {'repos': 'example-org/beta', 'repos_managed': 'example-org/beta'})
    _run(ssm, key, {**FOLLOW, 'workspace_id': WS_A})
    assert _run(ssm, key, {'action': 'status', 'workspace_id': WS_A})['repos'] == ['example-org/shop']
    _run(ssm, key, {'action': 'unfollow', 'connection_id': 'shop', 'repositories': ['example-org/shop'],
                    'workspace_id': WS_A})
    assert (_stored(ssm, WS_A) or {}).get('repos') == ''
    assert _stored(ssm, WS_B) == {'repos': 'example-org/beta', 'repos_managed': 'example-org/beta'}


def test_a_save_that_lands_between_the_check_and_the_write_is_kept(aws: tuple[Any, str],
                                                                  monkeypatch: pytest.MonkeyPatch):
    """The parameter's previous version must be the one read: another save in between is applied again on top."""
    ssm, key = aws
    _save(ssm, key, WS_A, {'labels': 'bug'})
    store = ParameterStore(PREFIX, WS_A, lambda: ssm, key)
    real_write = store.write

    def write_after_another(secrets: dict[str, Any]) -> None:
        monkeypatch.setattr(store, 'write', real_write)   # (once)
        _save(ssm, key, WS_A, {'labels': 'bug,ui'})   # (an administrator's save, between the check and the write)
        real_write(secrets)

    monkeypatch.setattr(store, 'write', write_after_another)
    action, arguments = parse_request(FOLLOW)
    dispatch(IssuesConfig(store, RULE, FakeEvents, enables_schedule=False), action, arguments)
    stored = _stored(ssm, WS_A) or {}
    assert (stored.get('labels'), stored.get('repos')) == ('bug,ui', 'example-org/shop')   # (both stand)


def test_settings_over_a_parameters_limit_are_refused_before_anything_is_written(aws: tuple[Any, str]):
    ssm, key = aws
    _save(ssm, key, WS_A, {'labels': 'x' * 4000})
    with pytest.raises(IssuesSettingsFull, match="this workspace's GitHub Issues settings are full"):
        _run(ssm, key, {**FOLLOW, 'workspace_id': WS_A})
    assert _stored(ssm, WS_A) == {'labels': 'x' * 4000}


@pytest.mark.parametrize('ws', ['default', 'ws_short', '', 42, None])
def test_a_request_naming_anything_but_a_workspace_id_is_refused_before_anything_is_read(ws: object):
    with pytest.raises(IssuesConfigRefused, match='workspace_id is a workspace id'):
        parse_request({**FOLLOW, 'workspace_id': ws})


def test_the_handler_builds_the_workspaces_store_from_its_environment(monkeypatch: pytest.MonkeyPatch):
    for name, value in {'ISSUES_SCHEDULE_RULE': RULE, 'ISSUES_SETTINGS_ARN': 'arn:secret',
                        'WORKSPACE_PARAMETER_PREFIX': PREFIX, 'WORKSPACE_PARAMETER_KEY_ARN': 'arn:key'}.items():
        monkeypatch.setenv(name, value)
    config = issues_config.issues_config(WS_A)
    assert isinstance(config._store, ParameterStore)
    assert config._store._name == _name(WS_A)
    monkeypatch.delenv('WORKSPACE_PARAMETER_KEY_ARN')
    with pytest.raises(issues_config.IssuesSettingsUnavailable):
        issues_config.issues_config(WS_A)


def test_the_follow_names_the_workspace_of_the_requests_engineering_scope_and_none_for_the_deployment():
    sent: list[dict[str, Any]] = []
    secrets = FakeSecrets({})

    def config(request: dict[str, Any]) -> dict[str, Any]:
        sent.append(request)
        return issues_config.answer(secrets.value, None)

    follow = IssuesFollow(config, table=None, tokens=lambda _request: {})
    follow.status()
    with use_scope(WS_A):
        follow.status()
    assert sent == [{'action': 'status'}, {'action': 'status', 'workspace_id': WS_A}]
