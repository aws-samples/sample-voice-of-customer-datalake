"""The deployment's Radar Exa key, deleted with VocProcessingStack under ``-c protectData=false`` (8.00.00;
lib/stacks/radar-exa-key-cleanup.ts, docs/radar.md "Exa").

The key is an SSM SecureString the Radar API writes on an admin's save (``/[<prefix>-]voc/radar/exa-api-key``), so
CloudFormation never owns it and a stack delete left it behind. This resource is always in the stack; its
``DeleteOnStackDelete`` property says whether the deployment deletes its data with the stacks (``protectData`` off).
On Delete, and only then, it deletes the parameter when the property says ``true`` and its own stack is
``DELETE_IN_PROGRESS`` (8.00.00 review, cdk-iam-06): a teardown of a demo leaves no credential behind, and a protected
deployment keeps the key for its redeploy, as it keeps its data. CloudFormation also sends Delete when the stack stays
(the rollback of a failed update that added this resource, a later release that renames or drops it): the key is
kept then, and when the stack's status cannot be read (a rollback must never fail over a credential; the warning
says so). Create and Update do nothing (so switching ``protectData`` either way never deletes the key: the resource
stays, only its property moves). A key already gone is fine; any other failure of the delete raises, so the teardown
says what it could not remove.
"""
import logging

import boto3
from botocore.exceptions import BotoCoreError, ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Module-level, as every handler's clients (its region is the Lambda's own); tests replace it with a fake.
ssm = boto3.client('ssm')
cloudformation = boto3.client('cloudformation')

PHYSICAL_ID = 'voc-radar-exa-key-cleanup'
_REQUIRED = ('ParameterName', 'DeleteOnStackDelete')


def handler(event, _context):
    """On Delete with ``DeleteOnStackDelete`` ``true``, the parameter deleted; else nothing."""
    props = event.get('ResourceProperties', {})
    if missing := [name for name in _REQUIRED if not props.get(name)]:
        raise ValueError(f'{", ".join(_REQUIRED)} are required (missing {", ".join(missing)})')
    if event.get('RequestType') != 'Delete' or props['DeleteOnStackDelete'] != 'true':
        return {'PhysicalResourceId': PHYSICAL_ID, 'Data': {'outcome': 'kept'}}
    if not stack_is_deleting(event.get('StackId')):
        return {'PhysicalResourceId': PHYSICAL_ID, 'Data': {'outcome': 'kept_stack_stays'}}
    outcome = delete_key(props['ParameterName'])
    logger.info(f'Radar Exa key on stack delete: {outcome}')
    return {'PhysicalResourceId': PHYSICAL_ID, 'Data': {'outcome': outcome}}


def stack_is_deleting(stack_id):
    """True only while the stack holding this resource is ``DELETE_IN_PROGRESS`` (by its id, the one its policy
    allows); a stack that stays, or a status that cannot be read, is False."""
    if not stack_id:
        logger.warning('Radar Exa key kept: the event names no stack')
        return False
    try:
        stacks = cloudformation.describe_stacks(StackName=stack_id).get('Stacks') or []
    except (ClientError, BotoCoreError) as error:
        logger.warning(f'Radar Exa key kept: the stack status could not be read ({type(error).__name__})')
        return False
    status = stacks[0].get('StackStatus') if stacks else None
    if status != 'DELETE_IN_PROGRESS':
        logger.info(f'Radar Exa key kept: the stack is {status}, not being deleted')
    return status == 'DELETE_IN_PROGRESS'


def delete_key(name):
    """``deleted``, or ``absent`` when no key was stored (never its value: the call reads nothing)."""
    try:
        ssm.delete_parameter(Name=name)
    except ssm.exceptions.ParameterNotFound:
        return 'absent'
    return 'deleted'
