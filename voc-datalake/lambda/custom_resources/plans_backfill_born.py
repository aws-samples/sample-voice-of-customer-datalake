"""A born deployment's plans backfill mark (8.00.00; lib/stacks/plans-backfill-seed.ts; docs/multi-workspace.md,
"Upgrading").

A workspace's export and hard delete note plans_backfill_pending until the plans' registry backfill has written its
mark (shared/plans_store.py BACKFILL_MARK). A deployment born on workspaces holds no plan approved before the
registry, so nothing to backfill. On Create, while its own stack is CREATE_IN_PROGRESS on a voc-agents no older than
it, this puts the mark, never over one there. Else nothing (an existing deployment runs the backfill). Update and
Delete do nothing; a failed read raises.
"""
import logging
from datetime import UTC, datetime

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

#: A test holds it to shared/plans_store.py's.
MARK_KEY = {'pk': 'PLAN#registry_backfill', 'sk': 'MARK'}
BACKFILL = 'scripts/workspaces/plans_registry_backfill.py'

PHYSICAL_ID = 'voc-plans-backfill-born'


def handler(event, _context):
    return seed(event, boto3.client('cloudformation'), boto3.client('dynamodb'))


def seed(event, cloudformation, dynamodb):
    """The mark on a born deployment's Create; the outcome either way."""
    if event.get('RequestType') != 'Create':
        return {'Data': {'outcome': 'skipped'}, 'PhysicalResourceId': PHYSICAL_ID}
    props = event.get('ResourceProperties') or {}
    table, release = props.get('TableName'), props.get('Release')
    if not (table and release):
        raise ValueError('TableName and Release are required')
    reason = not_born(cloudformation.describe_stacks(StackName=event['StackId']),
                      dynamodb.describe_table(TableName=table))
    if reason:
        logger.info(f'No mark written ({reason}): {BACKFILL} writes it')
    else:
        reason = put_mark(dynamodb, table, release)
        logger.info(f'Plans backfill mark {reason}')
    return {'Data': {'outcome': reason}, 'PhysicalResourceId': PHYSICAL_ID}


def not_born(stacks, table):
    """Why the stack and voc-agents are not a born deployment's, or None when they are."""
    stack = next(iter(stacks.get('Stacks') or []), None)
    if stack is None:
        raise LookupError('DescribeStacks named no stack')
    if stack['StackStatus'] != 'CREATE_IN_PROGRESS':
        return 'not_a_new_stack'
    return 'table_predates_stack' if table['Table']['CreationDateTime'] < stack['CreationTime'] else None


def put_mark(dynamodb, table, release):
    """'written', or 'kept' when a mark is there already (never overwritten)."""
    item = {'pk': {'S': MARK_KEY['pk']}, 'sk': {'S': MARK_KEY['sk']}, 'at': {'S': datetime.now(UTC).isoformat()},
            'born': {'BOOL': True}, 'born_release': {'S': release}}
    try:
        dynamodb.put_item(TableName=table, Item=item, ConditionExpression='attribute_not_exists(pk)')
    except dynamodb.exceptions.ConditionalCheckFailedException:
        return 'kept'
    return 'written'
