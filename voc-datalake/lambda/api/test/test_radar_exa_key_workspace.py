"""A workspace's own Radar Exa key: PUT / DELETE /radar/settings/exa-key and settings.exa_configured inside a workspace
(moto SSM and DynamoDB; shared/radar_exa_routes.py, docs/radar.md → "Exa").

The request's workspace and the caller's role there are given (the resolution, the membership and the platform admin's
entry have their own tests, and test_cross_workspace_routes.py proves one workspace never reaches another's key); what
is tested here is what the route does with them: the key in the workspace's own credentials, its audit row first, its
own Radar version, the gate, and the failures.
"""
import json
import logging
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError
from moto_helpers import pk_sk_table
from radar_exa_fixtures import saved_parameter, stored_parameter
from test_radar_handler import ADMIN, _call, radar_tables

import radar_handler
from shared import aws as shared_aws
from shared import radar_exa_key, radar_exa_routes
from shared.data_version import VERSION_ATTRIBUTE, radar_version_key
from shared.workspace import WorkspaceContext
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
PREFIX = '/voc/ws'
KEY_ARN = 'arn:aws:kms:us-east-1:111111111111:key/k'
NAME = f'{PREFIX}/{WS}/credentials/_radar_exa'
DEPLOYMENT_PARAMETER = '/voc/radar/exa-api-key'
KEY = 'placeholder' + '_1' * 8  # a fake key, built so no scanner reads it as one
#: An MCP token acting for the workspace's admin (a delegated caller).
MCP = {'sub': 'mcp:tok_1', 'cognito:username': 'ada', 'voc:acting_subject': 'sub-admin'}


@pytest.fixture
def world():
    with radar_tables() as tables, patch.dict('os.environ', {
            'RADAR_EXA_PARAMETER': DEPLOYMENT_PARAMETER, 'WORKSPACE_PARAMETER_PREFIX': PREFIX,
            'WORKSPACE_PARAMETER_KEY_ARN': KEY_ARN, 'WORKSPACES_TABLE': 'workspaces'}), \
            patch.object(shared_aws, '_ssm_client', None):
        radar_exa_key._ssm.cache_clear()  # clients of this moto session
        # This session's table (get_workspaces_table caches one per process: another test's session's otherwise).
        workspaces = pk_sk_table('workspaces')
        with patch.object(radar_exa_routes, 'get_workspaces_table', return_value=workspaces):
            yield tables
    radar_exa_key._ssm.cache_clear()


@contextmanager
def _in_workspace(role='admin'):
    """The request names WS and the caller is its ``role`` (for the handler's middleware and the route's gate)."""
    context = WorkspaceContext(ws=WS, role=role, name='Acme', slug='acme', platform_admin=False)
    with patch.object(radar_handler, 'request_workspace', return_value=context), \
            patch.object(radar_exa_routes, 'request_workspace', return_value=context):
        yield


def _call_in(world, lambda_context, method, path, *, role='admin', claims=ADMIN, body=None):
    with _in_workspace(role):
        return _call(world, lambda_context, method, path, claims=claims, body=body)


def _stored(name=NAME):
    return stored_parameter(name)


def _audit():
    rows = boto3.resource('dynamodb').Table('workspaces').scan()['Items']
    return [{key: row[key] for key in ('pk', 'kind', 'action', 'actor', 'failed') if key in row}
            for row in sorted(rows, key=lambda row: str(row['sk']))]


def _version(radar, workspace=None):
    return radar.get_item(Key=radar_version_key(workspace)).get('Item', {}).get(VERSION_ATTRIBUTE)


def test_a_demoted_admin_is_refused_by_a_fresh_read_never_the_warm_cache(world, lambda_context):
    """8.00.00 review (auth-11): the key's gate resolves fresh as the middleware does; the warm cache (which still
    holds ``admin`` here, a fresh read never filling it) is not what decides, so nothing is stored or removed."""
    def membership(role):
        return WorkspaceContext(ws=WS, role=role, name='Acme', slug='acme', platform_admin=False)

    def gate_read(_event, _error, *, fresh=False, **_more):
        return membership('editor' if fresh else 'admin')

    with patch.object(radar_handler, 'request_workspace', return_value=membership('editor')), \
            patch.object(radar_exa_routes, 'request_workspace', side_effect=gate_read):
        for method, body in (('PUT', {'api_key': KEY}), ('DELETE', None)):
            assert _call(world, lambda_context, method, '/radar/settings/exa-key', body=body)[0] == 403
    assert (_stored(), _audit()) == (None, [])


def test_an_admin_saves_the_workspaces_own_key_audited_first_and_its_version_bumped(world, lambda_context):
    radar, _ = world
    status, body, _ = _call_in(world, lambda_context, 'PUT', '/radar/settings/exa-key', body={'api_key': f' {KEY} '})

    stored = saved_parameter(status, body, NAME)
    assert (stored['Type'], json.loads(stored['Value'])) == ('SecureString', {'api_key': KEY})
    assert _stored(DEPLOYMENT_PARAMETER) is None
    assert _audit() == [{'pk': f'AUDIT#WS#{WS}', 'kind': 'radar_exa_key', 'action': 'save',
                         'actor': {'sub': 'sub-admin', 'kind': 'admin'}}]
    assert (_version(radar, WorkspaceScope(WS)), _version(radar)) == (1, None)


def test_the_settings_say_whether_the_workspaces_own_key_is_stored_never_the_deployments(world, lambda_context):
    radar_exa_key.put_exa_key('deployment_key_000')  # the deployment's key says nothing of the workspace's
    for path in ('/radar/settings', '/radar'):
        assert _call_in(world, lambda_context, 'GET', path)[1]['settings']['exa_configured'] is False
    _call_in(world, lambda_context, 'PUT', '/radar/settings/exa-key', body={'api_key': KEY})
    radar_exa_key.delete_exa_key()
    for path in ('/radar/settings', '/radar'):
        assert _call_in(world, lambda_context, 'GET', path)[1]['settings']['exa_configured'] is True
    assert _call(world, lambda_context, 'GET', '/radar/settings')[1]['settings']['exa_configured'] is False


def test_the_status_read_never_decrypts(world, lambda_context):
    _call_in(world, lambda_context, 'PUT', '/radar/settings/exa-key', body={'api_key': KEY})
    real = boto3.client('ssm')
    spy = MagicMock(wraps=real)
    with patch.object(shared_aws, '_ssm_client', spy):
        assert _call_in(world, lambda_context, 'GET', '/radar/settings')[1]['settings']['exa_configured'] is True
    assert spy.get_parameter.call_args_list == [((), {'Name': NAME, 'WithDecryption': False})]


def test_an_admin_removes_it_audited_and_removing_again_is_done(world, lambda_context):
    radar, _ = world
    _call_in(world, lambda_context, 'PUT', '/radar/settings/exa-key', body={'api_key': KEY})
    status, body, _ = _call_in(world, lambda_context, 'DELETE', '/radar/settings/exa-key')

    assert (status, body, _stored()) == (200, {'success': True, 'exa_configured': False}, None)
    assert [row['action'] for row in _audit()] == ['save', 'remove']
    assert _version(radar, WorkspaceScope(WS)) == 2
    assert _call_in(world, lambda_context, 'DELETE', '/radar/settings/exa-key')[0] == 200


@pytest.mark.parametrize('role', ['editor', 'viewer'])
@pytest.mark.parametrize(('method', 'body'), [('PUT', {'api_key': KEY}), ('DELETE', None)])
def test_only_the_workspaces_admins_change_it(world, lambda_context, role, method, body):
    _call_in(world, lambda_context, 'PUT', '/radar/settings/exa-key', body={'api_key': 'kept_key_0000'})
    before = _audit()
    status, _, _ = _call_in(world, lambda_context, method, '/radar/settings/exa-key', role=role, body=body)

    kept = _stored()
    assert status == 403
    assert kept is not None
    assert (json.loads(kept['Value']), _audit()) == ({'api_key': 'kept_key_0000'}, before)


@pytest.mark.parametrize(('method', 'body'), [('PUT', {'api_key': KEY}), ('DELETE', None)])
def test_a_delegated_caller_never_changes_it(world, lambda_context, method, body):
    """An MCP token acting for the workspace's admin: refused (require_settings_admin), nothing written."""
    status, answer, _ = _call_in(world, lambda_context, method, '/radar/settings/exa-key', claims=MCP, body=body)

    assert (status, _stored(), _audit()) == (403, None, [])
    assert 'delegated' in answer['error']


@pytest.mark.parametrize('body', [{'api_key': 'short'}, {'api_key': 'has spaces in it'}, {}, None])
def test_a_malformed_key_is_a_400_and_nothing_is_written(world, lambda_context, body):
    status, answer, _ = _call_in(world, lambda_context, 'PUT', '/radar/settings/exa-key', body=body)

    assert (status, _stored(), _audit()) == (400, None, [])
    assert 'has spaces' not in str(answer)


@pytest.mark.parametrize('missing', ['WORKSPACE_PARAMETER_PREFIX', 'WORKSPACE_PARAMETER_KEY_ARN'])
def test_without_its_configuration_a_save_is_a_500_before_anything_is_written(world, lambda_context, missing):
    with patch.dict('os.environ', {missing: ''}):
        status, _, _ = _call_in(world, lambda_context, 'PUT', '/radar/settings/exa-key', body={'api_key': KEY})

    assert (status, _stored(), _audit()) == (500, None, [])


@pytest.mark.parametrize(('method', 'body', 'said', 'asked'), [
    ('PUT', {'api_key': KEY}, 'The Exa key could not be saved', 'save'),
    ('DELETE', None, 'The Exa key could not be removed', 'remove'),
])
def test_an_aws_refusal_is_a_500_that_never_carries_the_key(world, lambda_context, caplog, method, body, said,
                                                            asked):
    radar, _ = world
    refusing = MagicMock()
    refusing.put_parameter.side_effect = refusing.delete_parameter.side_effect = ClientError(
        {'Error': {'Code': 'AccessDeniedException', 'Message': 'denied'}}, 'Call')  # AWS never echoes a value
    with caplog.at_level(logging.INFO), patch.object(shared_aws, '_ssm_client', refusing):
        status, answer, _ = _call_in(world, lambda_context, method, '/radar/settings/exa-key', body=body)

    assert (status, answer['error']) == (500, said)
    assert KEY not in str(answer)
    assert KEY not in caplog.text
    # The asked change's row first (no change is ever without one), then a second saying it failed.
    assert [(row['action'], row.get('failed', False)) for row in _audit()] == [(asked, False), (asked, True)]
    assert _version(radar, WorkspaceScope(WS)) is None


def test_an_unreadable_status_reads_as_not_stored_and_the_settings_still_open(world, lambda_context, caplog):
    refusing = MagicMock()
    refusing.get_parameter.side_effect = ClientError({'Error': {'Code': 'ThrottlingException', 'Message': ''}}, 'Get')
    with caplog.at_level(logging.WARNING), patch.object(shared_aws, '_ssm_client', refusing):
        status, body, _ = _call_in(world, lambda_context, 'GET', '/radar/settings')

    assert (status, body['settings']['exa_configured']) == (200, False)
    assert "a workspace's Exa key status could not be read" in caplog.text


def test_the_key_is_never_in_a_response_or_a_log(world, lambda_context, caplog):
    with caplog.at_level(logging.INFO):
        answers = [_call_in(world, lambda_context, method, path, body=body)[1] for method, path, body in (
            ('PUT', '/radar/settings/exa-key', {'api_key': KEY}), ('GET', '/radar/settings', None),
            ('GET', '/radar', None), ('DELETE', '/radar/settings/exa-key', None))]
    assert all(KEY not in str(answer) for answer in answers)
    assert KEY not in caplog.text
    assert KEY not in str(boto3.resource('dynamodb').Table('workspaces').scan()['Items'])


@pytest.mark.parametrize('prefix', ['voc/ws', '/voc/../ws'])
@pytest.mark.parametrize(('method', 'body'), [('PUT', {'api_key': KEY}), ('DELETE', None)])
def test_a_malformed_prefix_is_a_500_before_anything_is_written(world, lambda_context, prefix, method, body):
    with patch.dict('os.environ', {'WORKSPACE_PARAMETER_PREFIX': prefix}):
        status, _, _ = _call_in(world, lambda_context, method, '/radar/settings/exa-key', body=body)

    assert (status, _audit()) == (500, [])


@pytest.mark.parametrize('prefix', ['', 'voc/ws'])
def test_a_missing_or_malformed_prefix_reads_as_not_stored_and_the_settings_still_open(world, lambda_context, prefix):
    with patch.dict('os.environ', {'WORKSPACE_PARAMETER_PREFIX': prefix}):
        status, body, _ = _call_in(world, lambda_context, 'GET', '/radar/settings')

    assert (status, body['settings']['exa_configured']) == (200, False)
