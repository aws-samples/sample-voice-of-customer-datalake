"""The deployment's Radar Exa key on VocProcessingStack's delete (8.00.00; custom_resources/radar_exa_key_cleanup.py,
lib/stacks/radar-exa-key-cleanup.ts). Only a Delete under ``DeleteOnStackDelete: 'true'`` (``-c protectData=false``)
while its own stack is ``DELETE_IN_PROGRESS`` deletes the parameter (8.00.00 review, cdk-iam-06: a rollback's Delete
keeps it); a key already gone is fine. In moto (the stack's status from stack_fakes, moto cannot hold a stack mid-delete),
one case per test.
"""
import sys
from pathlib import Path
from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

# The inline handler, imported by its own name as its Lambda runs it (``index.handler``).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import radar_exa_key_cleanup as cleanup

from custom_resources.test.stack_fakes import StackDescriptions

NAME = '/voc/radar/exa-api-key'
STACK_ID = 'arn:aws:cloudformation:us-east-1:111111111111:stack/VocProcessingStack/abc'


class Stacks(StackDescriptions):
    stack_id = STACK_ID


@pytest.fixture
def stack(monkeypatch):
    """The cleanup's own stack, being deleted unless a test sets another status."""
    stacks = Stacks('DELETE_IN_PROGRESS')
    monkeypatch.setattr(cleanup, 'cloudformation', stacks)
    return stacks


# Every case runs with its stack (being deleted unless a case sets another status).
pytestmark = pytest.mark.usefixtures('stack')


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
    return {'RequestType': request_type, 'StackId': STACK_ID, 'ResourceProperties': {
        'ServiceToken': 'arn:aws:lambda:us-east-1:111111111111:function:x',
        'ParameterName': NAME, 'DeleteOnStackDelete': delete_on_stack_delete}}


def test_the_stack_delete_of_an_unprotected_deployment_deletes_the_key(ssm, stack):
    _store(ssm)
    answer = cleanup.handler(_event('Delete'), None)
    assert answer == {'PhysicalResourceId': cleanup.PHYSICAL_ID, 'Data': {'outcome': 'deleted'}}
    assert not _stored(ssm)
    assert stack.calls == [{'StackName': STACK_ID}]


@pytest.mark.parametrize('status', ['UPDATE_ROLLBACK_IN_PROGRESS', 'UPDATE_COMPLETE_CLEANUP_IN_PROGRESS',
                                    'ROLLBACK_IN_PROGRESS'])
def test_a_delete_while_the_stack_stays_keeps_the_key(ssm, stack, status):
    """The reviewer's case: the rollback of a failed update that added the resource (or a later release that drops
    it) sends Delete, and the admin's saved key must stay."""
    _store(ssm)
    stack.status = status
    assert cleanup.handler(_event('Delete'), None)['Data'] == {'outcome': 'kept_stack_stays'}
    assert _stored(ssm)


@pytest.mark.parametrize('broken', ['error', 'missing', 'no_stack_id'])
def test_a_stack_status_that_cannot_be_read_keeps_the_key(ssm, stack, broken):
    """A rollback must never fail over a credential: the key stays, a warning says why."""
    _store(ssm)
    event = _event('Delete')
    if broken == 'error':
        stack.error = ClientError({'Error': {'Code': 'Throttling', 'Message': 'slow down'}}, 'DescribeStacks')
    elif broken == 'missing':
        stack.missing = True
    else:
        del event['StackId']
    assert cleanup.handler(event, None)['Data'] == {'outcome': 'kept_stack_stays'}
    assert _stored(ssm)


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
