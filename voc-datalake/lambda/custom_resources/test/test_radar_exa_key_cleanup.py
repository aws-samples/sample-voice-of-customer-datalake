"""The deployment's Radar Exa key on VocProcessingStack's delete (8.00.00; custom_resources/radar_exa_key_cleanup.py,
lib/stacks/radar-exa-key-cleanup.ts). Only a Delete under ``DeleteOnStackDelete: 'true'`` (``-c protectData=false``)
deletes the parameter; a key already gone is fine. In moto, one case per test.
"""
import sys
from pathlib import Path
from typing import Any

import boto3
import pytest
from moto import mock_aws

# The inline handler, imported by its own name as its Lambda runs it (``index.handler``).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import radar_exa_key_cleanup as cleanup

NAME = '/voc/radar/exa-api-key'


@pytest.fixture
def ssm(monkeypatch):
    with mock_aws():
        client = boto3.client('ssm', region_name='us-east-1')
        monkeypatch.setattr(cleanup, 'ssm', client)
        yield client


def _store(ssm) -> None:
    ssm.put_parameter(Name=NAME, Value='exa-secret', Type='SecureString')


def _stored(ssm) -> bool:
    return any(p['Name'] == NAME for p in ssm.describe_parameters()['Parameters'])


def _event(request_type: str, delete_on_stack_delete: str = 'true') -> dict[str, Any]:
    return {'RequestType': request_type, 'ResourceProperties': {
        'ServiceToken': 'arn:aws:lambda:us-east-1:111111111111:function:x',
        'ParameterName': NAME, 'DeleteOnStackDelete': delete_on_stack_delete}}


def test_the_stack_delete_of_an_unprotected_deployment_deletes_the_key(ssm):
    _store(ssm)
    answer = cleanup.handler(_event('Delete'), None)
    assert answer == {'PhysicalResourceId': cleanup.PHYSICAL_ID, 'Data': {'outcome': 'deleted'}}
    assert not _stored(ssm)


def test_the_stack_delete_of_a_protected_deployment_keeps_the_key(ssm):
    _store(ssm)
    assert cleanup.handler(_event('Delete', 'false'), None)['Data'] == {'outcome': 'kept'}
    assert _stored(ssm)


@pytest.mark.parametrize('request_type', ['Create', 'Update'])
def test_a_create_or_an_update_never_deletes_the_key(ssm, request_type):
    _store(ssm)
    assert cleanup.handler(_event(request_type), None)['Data'] == {'outcome': 'kept'}
    assert _stored(ssm)


@pytest.mark.usefixtures('ssm')
def test_a_key_never_stored_is_fine():
    assert cleanup.handler(_event('Delete'), None)['Data'] == {'outcome': 'absent'}


@pytest.mark.usefixtures('ssm')
def test_the_physical_id_never_changes_so_no_update_replaces_the_resource():
    ids = {cleanup.handler(_event(kind, flag), None)['PhysicalResourceId']
           for kind in ('Create', 'Update', 'Delete') for flag in ('true', 'false')}
    assert ids == {cleanup.PHYSICAL_ID}


@pytest.mark.parametrize('missing', ['ParameterName', 'DeleteOnStackDelete'])
@pytest.mark.usefixtures('ssm')
def test_a_property_missing_is_refused(missing):
    event = _event('Delete')
    del event['ResourceProperties'][missing]
    with pytest.raises(ValueError, match=missing):
        cleanup.handler(event, None)
