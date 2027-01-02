"""A workspace's own Radar Exa key in its credentials (shared/workspace_credentials.py, decision 19; docs/radar.md).

A key saved under another workspace's name gives one team's Exa account to another; a status read that decrypts
moves the key out of SSM for nothing; a hand-edited value read as a key sends garbage to Exa. The SSM double keeps
parameters by name and answers ``ParameterNotFound`` as Parameter Store does.
"""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from hypothesis import given
from hypothesis import strategies as st

from shared.plugin_identity import is_valid_plugin_identifier
from shared.test.ws_properties import PARAMETER_PREFIXES, PLUGIN_IDS, PROPERTY, exactly, two_workspace_ids
from shared.workspace_credentials import (
    MalformedCredentials,
    delete_radar_exa_key,
    list_parameter_names,
    radar_exa_key_stored,
    read_radar_exa_key,
    read_workspace,
    save_credentials,
    save_radar_exa_key,
)
from shared.workspace_ids import RADAR_EXA_NAME, credentials_parameter_name, credentials_path, radar_exa_parameter_name

KEY_ID = 'alias/voc-workspaces'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: Exa keys as the route lets them through (shared/radar_exa_key.py ``validate_exa_key``).
EXA_KEYS = st.text(alphabet=st.sampled_from('abcXYZ019-_'), min_size=8, max_size=40)


def _not_found(operation: str) -> ClientError:
    return ClientError({'Error': {'Code': 'ParameterNotFound', 'Message': ''}}, operation)


class Parameters:
    """The SSM double: SecureStrings by name, each read recording whether it asked for decryption."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def get_parameter(self, **request: Any) -> dict[str, Any]:
        self.calls.append(('get', request))
        if request['Name'] not in self.values:
            raise _not_found('GetParameter')
        value = self.values[request['Name']] if request['WithDecryption'] else 'AQICAHencrypted'
        return {'Parameter': {'Name': request['Name'], 'Type': 'SecureString', 'Value': value}}

    def put_parameter(self, **request: Any) -> None:
        self.calls.append(('put', request))
        self.values[request['Name']] = request['Value']

    def delete_parameter(self, **request: Any) -> None:
        self.calls.append(('delete', request))
        if self.values.pop(request['Name'], None) is None:
            raise _not_found('DeleteParameter')

    def get_paginator(self, _operation: str) -> Parameters:
        return self

    def paginate(self, **request: Any) -> list[dict[str, Any]]:
        path = request['Path']
        found = [{'Name': name, 'Value': value} for name, value in sorted(self.values.items())
                 if name.startswith(f'{path}/') and '/' not in name[len(path) + 1:]]
        return [{'Parameters': found}]


# A workspace's key is saved as one SecureString under its own name only (the deployment's key, standard tier,
# overwritten whole), read back decrypted for the scan, said stored without decryption for the settings, and removed
# by name; another workspace's name is never read, written or removed.
@PROPERTY
@given(PARAMETER_PREFIXES, two_workspace_ids(), EXA_KEYS, EXA_KEYS)
def test_a_workspaces_key_is_its_own(prefix, pair, first, second):
    mine, theirs = pair
    ssm = Parameters()
    assert (read_radar_exa_key(ssm, prefix, mine), radar_exa_key_stored(ssm, prefix, mine)) == (None, False)
    save_radar_exa_key(ssm, prefix, mine, first, key_id=KEY_ID)
    save_radar_exa_key(ssm, prefix, mine, second, key_id=KEY_ID)
    name = radar_exa_parameter_name(prefix, mine)
    puts = [request for kind, request in ssm.calls if kind == 'put']
    assert puts == [{'Name': name, 'Value': json.dumps({'api_key': key}), 'Type': 'SecureString', 'KeyId': KEY_ID,
                     'Overwrite': True, 'Tier': 'Standard'} for key in (first, second)]
    assert (read_radar_exa_key(ssm, prefix, mine), radar_exa_key_stored(ssm, prefix, mine)) == (second, True)
    assert (read_radar_exa_key(ssm, prefix, theirs), radar_exa_key_stored(ssm, prefix, theirs)) == (None, False)
    delete_radar_exa_key(ssm, prefix, mine)
    assert (read_radar_exa_key(ssm, prefix, mine), ssm.values) == (None, {})
    assert {request['Name'] for _kind, request in ssm.calls} == {name, radar_exa_parameter_name(prefix, theirs)}


def test_the_status_read_never_decrypts():
    ssm = Parameters()
    save_radar_exa_key(ssm, '/voc/ws', WS, 'exa-key-0123', key_id=KEY_ID)
    ssm.calls.clear()
    assert radar_exa_key_stored(ssm, '/voc/ws', WS) is True
    assert [request['WithDecryption'] for _kind, request in ssm.calls] == [False]


def test_the_scans_read_decrypts():
    ssm = Parameters()
    save_radar_exa_key(ssm, '/voc/ws', WS, 'exa-key-0123', key_id=KEY_ID)
    ssm.calls.clear()
    assert read_radar_exa_key(ssm, '/voc/ws', WS) == 'exa-key-0123'
    assert [request['WithDecryption'] for _kind, request in ssm.calls] == [True]


def test_removing_a_key_that_is_not_there_is_done():
    ssm = Parameters()
    delete_radar_exa_key(ssm, '/voc/ws', WS)
    assert [kind for kind, _request in ssm.calls] == ['delete']


# A stored value that is not ``{"api_key": "<text>"}`` (a hand-edited parameter) is never handed to Exa.
@pytest.mark.parametrize('stored', ['exa-key-0123', 'not json', '[1]', '{}', '{"api_key": 7}', '{"api_key": ""}',
                                    '{"token": "exa-key-0123"}'])
def test_a_malformed_value_is_refused_by_name(stored):
    ssm = Parameters()
    ssm.values[radar_exa_parameter_name('/voc/ws', WS)] = stored
    with pytest.raises(MalformedCredentials, match=exactly('the Radar Exa key parameter is not {"api_key": text}')):
        read_radar_exa_key(ssm, '/voc/ws', WS)


# Anything but "not found" fails as boto3 failed: an access refusal is never read as "no key".
@pytest.mark.parametrize('code', ['AccessDeniedException', 'ThrottlingException', 'InternalServerError'])
@pytest.mark.parametrize('call', [read_radar_exa_key, radar_exa_key_stored, delete_radar_exa_key])
def test_only_a_missing_parameter_reads_as_no_key(call, code):
    ssm = MagicMock()
    ssm.get_parameter.side_effect = ssm.delete_parameter.side_effect = ClientError(
        {'Error': {'Code': code, 'Message': ''}}, 'Call')
    with pytest.raises(ClientError) as raised:
        call(ssm, '/voc/ws', WS)
    assert raised.value.response.get('Error', {}).get('Code') == code


# The name sits under the workspace's credentials path, is no plugin id (so no plugin's name reaches it and the plugins'
# listing leaves it out) and is not the design-tool tokens'; the hard delete's listing takes it.
@PROPERTY
@given(PARAMETER_PREFIXES, PLUGIN_IDS)
def test_the_key_is_beside_the_plugins_and_never_one(prefix, plugin):
    name = radar_exa_parameter_name(prefix, WS)
    assert name == f'{credentials_path(prefix, WS)}/_radar_exa'
    assert not is_valid_plugin_identifier(RADAR_EXA_NAME)
    assert name != credentials_parameter_name(prefix, WS, plugin)
    ssm = Parameters()
    save_credentials(ssm, prefix, WS, plugin, stored={}, values={'api_key': 'k'}, key_id=KEY_ID)
    save_radar_exa_key(ssm, prefix, WS, 'exa-key-0123', key_id=KEY_ID)
    assert read_workspace(ssm, prefix, WS) == {plugin: {'api_key': 'k'}}


def test_the_hard_deletes_listing_takes_the_key_too():
    ssm = MagicMock()
    name = radar_exa_parameter_name('/voc/ws', WS)
    ssm.get_parameters_by_path.return_value = {'Parameters': [{'Name': name}]}
    assert list_parameter_names(ssm, '/voc/ws', WS) == [name]


def test_a_malformed_workspace_id_or_prefix_is_refused_before_any_call():
    ssm = MagicMock()
    for ws, prefix in (('ws_x', '/voc/ws'), (WS, 'voc/ws'), (WS, '/voc/../ws')):
        with pytest.raises(ValueError, match=r'not a workspace id|no parameter prefix'):
            save_radar_exa_key(ssm, prefix, ws, 'exa-key-0123', key_id=KEY_ID)
    assert ssm.method_calls == []
