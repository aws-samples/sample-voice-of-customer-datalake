"""A born deployment's platform retention row (3h-S12a; lib/stacks/retention-defaults-seed.ts).

On Create, with the switch on, while its own stack is CREATE_IN_PROGRESS on a table no older than it, and when no
source profile holds a window: PLATFORM#retention, empty and stripped, never over a row already there. Else nothing
(the windows move with MOVE). Update and Delete do nothing; a failed read raises.
"""
import logging
import os
from datetime import UTC, datetime

import boto3
from boto3.dynamodb.types import TypeDeserializer

logger = logging.getLogger()
logger.setLevel(logging.INFO)

#: A test holds each to shared/'s.
ROW_KEY = {'pk': 'PLATFORM#retention', 'sk': 'config'}
PROFILES_KEY = {'pk': 'SETTINGS#sources', 'sk': 'config'}
WINDOW_FIELDS = ('retention_days', 'retention_legal_basis')
STATE = 'stripped'
SWITCH = ('PROJECTS_RESOLVE', 'true')
MOVE = 'scripts/retention/move_windows.py'
_REQUIRED = ('TableName', 'Release')

PHYSICAL_ID = 'voc-retention-defaults-born'


def handler(event, _context):
    return seed(event, boto3.client('cloudformation'), boto3.client('dynamodb'), os.environ)


def seed(event, cloudformation, dynamodb, env):
    if event.get('RequestType') != 'Create':
        return _answer('skipped')
    props = event.get('ResourceProperties') or {}
    missing = ', '.join(name for name in _REQUIRED if not props.get(name))
    if missing:
        raise ValueError(f'{", ".join(_REQUIRED)} are required (missing {missing})')
    if env.get(SWITCH[0]) != SWITCH[1]:
        return _answer('switch_off')
    stacks = cloudformation.describe_stacks(StackName=event['StackId']).get('Stacks') or []
    if not stacks:
        raise LookupError(f"DescribeStacks named no stack {event['StackId']}")
    if stacks[0]['StackStatus'] != 'CREATE_IN_PROGRESS':
        logger.info(f'Not a born deployment: no row written, its windows move with {MOVE}')
        return _answer('not_a_new_stack')
    name = props['TableName']
    if dynamodb.describe_table(TableName=name)['Table']['CreationDateTime'] < stacks[0]['CreationTime']:
        logger.info(f'The table predates the stack: no row written, its windows move with {MOVE}')
        return _answer('table_predates_stack')
    if holding := holding_windows(stored_profiles(dynamodb, name)):
        logger.warning(f'Profiles {", ".join(holding)} hold a window: no row written, they move with {MOVE}')
        return _answer('windows_in_profiles')
    outcome = 'written' if put_empty(dynamodb, name, props['Release']) else 'kept'
    logger.info(f'Platform retention row {outcome}')
    return _answer(outcome)


def _key(key):
    return {field: {'S': value} for field, value in key.items()}


def stored_profiles(dynamodb, table_name):
    item = dynamodb.get_item(TableName=table_name, Key=_key(PROFILES_KEY), ConsistentRead=True).get('Item')
    return TypeDeserializer().deserialize({'M': item}) if item else None


def holding_windows(item):
    """The ids of the profiles holding a window field with a value (shared/retention_defaults.py's rule)."""
    sources = (item or {}).get('sources')
    return [str(entry.get('id')) for entry in sources if isinstance(entry, dict)
            and any(entry.get(field) not in (None, '') for field in WINDOW_FIELDS)] if isinstance(sources, list) else []


def put_empty(dynamodb, table_name, release):
    """The row with no window, never over one there (False then)."""
    at, by = {'S': datetime.now(UTC).isoformat()}, {'S': 'deployment'}
    item = {**_key(ROW_KEY), 'windows': {'L': []}, 'state': {'S': STATE}, 'born': {'BOOL': True},
            'born_release': {'S': release}, 'written_at': at, 'written_by': by, 'stripped_at': at,
            'updated_at': at, 'updated_by': by}
    written = True
    try:
        dynamodb.put_item(TableName=table_name, Item=item, ConditionExpression='attribute_not_exists(pk)')
    except dynamodb.exceptions.ConditionalCheckFailedException:
        written = False
    return written


def _answer(outcome):
    return {'Data': {'outcome': outcome}, 'PhysicalResourceId': PHYSICAL_ID}
