"""Deploy-time seed of a new deployment's default PII policy (7.122.00; lib/stacks/source-policy-default-seed.ts).

On Create, only while its own stack is CREATE_IN_PROGRESS, it puts the deployment's source profiles row with
``default_pii: redact``, never over a row already there. An upgrade adds the resource too, but its stack is
UPDATE_IN_PROGRESS: nothing is written, and the deployment keeps its legacy default (allow) until an admin saves
another. The stack's status does the work; a table older than the stack is also left alone, a second guard no
supported deploy reaches. No audit row: the row's ``default_pii_set`` names the deployment and the release, and every
save that keeps the default carries it. Update and Delete do nothing. A failed read raises: a new deployment that is
not private by default is worse than a failed first deploy.
"""
import logging
from datetime import UTC, datetime

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

#: The row and the policy: a test holds each to shared/source_profiles.py's.
SETTINGS_KEY = {'pk': 'SETTINGS#sources', 'sk': 'config'}
DEFAULT_PII = 'redact'
_REQUIRED = ('TableName', 'Release')

PHYSICAL_ID = 'voc-source-policy-default-seed'


def handler(event, _context):
    """The seed with this Lambda's own clients."""
    return seed(event, boto3.client('cloudformation'), boto3.client('dynamodb'))


def seed(event, cloudformation, dynamodb):
    """On Create of a new deployment, the redact default; else, and on Update and Delete, nothing."""
    if event.get('RequestType') != 'Create':
        return _answer('skipped')
    props = event.get('ResourceProperties', {})
    if missing := [name for name in _REQUIRED if not props.get(name)]:
        raise ValueError(f'{", ".join(_REQUIRED)} are required (missing {", ".join(missing)})')
    stack = own_stack(cloudformation, event['StackId'])
    if stack['StackStatus'] != 'CREATE_IN_PROGRESS':
        logger.info(f"The stack is {stack['StackStatus']}: an existing deployment keeps its default PII policy")
        return _answer('not_a_new_stack')
    table = dynamodb.describe_table(TableName=props['TableName'])['Table']
    if table['CreationDateTime'] < stack['CreationTime']:
        logger.info('The table predates the stack: its default PII policy is kept')
        return _answer('table_predates_stack')
    outcome = 'seeded' if put_default(dynamodb, props['TableName'], props['Release']) else 'kept'
    logger.info(f'A new deployment: default PII policy {outcome}')
    return _answer(outcome)


def own_stack(cloudformation, stack_id):
    """The stack that holds this resource (by its id: the one its policy allows); none is a LookupError."""
    stacks = cloudformation.describe_stacks(StackName=stack_id).get('Stacks') or []
    if not stacks:
        raise LookupError(f'DescribeStacks named no stack {stack_id}')
    return stacks[0]


def put_default(dynamodb, table_name, release):
    """The row with the redact default, unless one is there already (never overwritten); False when it was."""
    at = {'S': datetime.now(UTC).isoformat()}
    item = {
        'pk': {'S': SETTINGS_KEY['pk']}, 'sk': {'S': SETTINGS_KEY['sk']}, 'sources': {'L': []},
        'default_pii': {'S': DEFAULT_PII}, 'updated_at': at,
        'updated_by': {'S': 'deployment'}, 'release': {'S': release},
        'default_pii_set': {'M': {'by': {'M': {'kind': {'S': 'deployment'}}}, 'at': at, 'release': {'S': release}}},
    }
    try:
        dynamodb.put_item(TableName=table_name, Item=item, ConditionExpression='attribute_not_exists(pk)')
    except dynamodb.exceptions.ConditionalCheckFailedException:
        return False
    return True


def _answer(outcome):
    return {'PhysicalResourceId': PHYSICAL_ID, 'Data': {'outcome': outcome}}
