"""The deployment's Radar Exa key, deleted with VocProcessingStack under ``-c protectData=false`` (8.00.00;
lib/stacks/radar-exa-key-cleanup.ts, docs/radar.md "Exa").

The key is an SSM SecureString the Radar API writes on an admin's save (``/[<prefix>-]voc/radar/exa-api-key``), so
CloudFormation never owns it and a stack delete left it behind. This resource is always in the stack; its
``DeleteOnStackDelete`` property says whether the deployment deletes its data with the stacks (``protectData`` off).
On Delete, and only then, it deletes the parameter when the property says ``true``: a teardown of a demo leaves no
credential behind, and a protected deployment keeps the key for its redeploy, as it keeps its data. Create and Update
do nothing (so switching ``protectData`` either way never deletes the key: the resource stays, only its property
moves). A key already gone is fine; any other failure raises, so the teardown says what it could not remove.
"""
import logging

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Module-level, as every handler's clients (its region is the Lambda's own); tests replace it with a fake.
ssm = boto3.client('ssm')

PHYSICAL_ID = 'voc-radar-exa-key-cleanup'
_REQUIRED = ('ParameterName', 'DeleteOnStackDelete')


def handler(event, _context):
    """On Delete with ``DeleteOnStackDelete`` ``true``, the parameter deleted; else nothing."""
    props = event.get('ResourceProperties', {})
    if missing := [name for name in _REQUIRED if not props.get(name)]:
        raise ValueError(f'{", ".join(_REQUIRED)} are required (missing {", ".join(missing)})')
    if event.get('RequestType') != 'Delete' or props['DeleteOnStackDelete'] != 'true':
        return {'PhysicalResourceId': PHYSICAL_ID, 'Data': {'outcome': 'kept'}}
    outcome = delete_key(props['ParameterName'])
    logger.info(f'Radar Exa key on stack delete: {outcome}')
    return {'PhysicalResourceId': PHYSICAL_ID, 'Data': {'outcome': outcome}}


def delete_key(name):
    """``deleted``, or ``absent`` when no key was stored (never its value: the call reads nothing)."""
    try:
        ssm.delete_parameter(Name=name)
    except ssm.exceptions.ParameterNotFound:
        return 'absent'
    return 'deleted'
