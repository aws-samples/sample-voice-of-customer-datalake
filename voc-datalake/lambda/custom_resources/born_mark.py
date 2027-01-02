"""A born deployment's backfill mark (8.00.00; lib/stacks/creation-seed-grants.ts createBornMarkSeed).

A backfill of rows stored before a release ends by writing its mark; a deployment born on that release stores no such
row, so nothing to backfill. On Create, while its own stack is CREATE_IN_PROGRESS on a data table (DataTableName, else
TableName) no older than it, this puts the mark MarkPk / MarkSk in TableName, each of Flags true, never over one
there. Else nothing (an existing deployment runs the backfill). Update and Delete do nothing; a failed read raises.
Its seeds: the plans backfill mark (plans-backfill-seed.ts) and the review-date index's (review-index-seed.ts).
"""
import logging
from datetime import UTC, datetime

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

_REQUIRED = ('TableName', 'Release', 'MarkPk', 'MarkSk')
#: Written on every mark; a flag may not name one.
_OWN = ('pk', 'sk', 'at', 'by', 'born', 'born_release')


def handler(event, _context):
    return seed(event, boto3.client('cloudformation'), boto3.client('dynamodb'))


def physical_id(props):
    return f"voc-born-mark-{props.get('MarkPk') or ''}"


def seed(event, cloudformation, dynamodb):
    """The mark on a born deployment's Create; the outcome either way."""
    props = event.get('ResourceProperties') or {}
    if event.get('RequestType') != 'Create':
        return _answer(event.get('PhysicalResourceId') or physical_id(props), 'skipped')
    missing = ', '.join(name for name in _REQUIRED if not props.get(name))
    if missing:
        raise ValueError(f'{", ".join(_REQUIRED)} are required (missing {missing})')
    flags = flag_names(props.get('Flags'))
    data_table = props.get('DataTableName') or props['TableName']
    reason = not_born(cloudformation.describe_stacks(StackName=event['StackId']),
                      dynamodb.describe_table(TableName=data_table))
    if reason:
        logger.info(f"No mark {props['MarkPk']} written ({reason}): the backfill writes it")
    else:
        reason = put_mark(dynamodb, props, flags)
        logger.info(f"Backfill mark {props['MarkPk']} {reason}")
    return _answer(physical_id(props), reason)


def flag_names(flags):
    """The attribute names the mark sets true: a list of names, none of the mark's own."""
    names = flags if flags is not None else []
    if not isinstance(names, list) or not all(isinstance(name, str) and name and name not in _OWN for name in names):
        raise ValueError(f'Flags must be a list of attribute names other than {", ".join(_OWN)}')
    return names


def not_born(stacks, table):
    """Why the stack and the data table are not a born deployment's, or None when they are."""
    stack = next(iter(stacks.get('Stacks') or []), None)
    if stack is None:
        raise LookupError('DescribeStacks named no stack')
    if stack['StackStatus'] != 'CREATE_IN_PROGRESS':
        return 'not_a_new_stack'
    return 'table_predates_stack' if table['Table']['CreationDateTime'] < stack['CreationTime'] else None


def put_mark(dynamodb, props, flags):
    """'written', or 'kept' when a mark is there already (never overwritten)."""
    item = {'pk': {'S': props['MarkPk']}, 'sk': {'S': props['MarkSk']}, 'at': {'S': datetime.now(UTC).isoformat()},
            'by': {'S': 'deployment'}, 'born': {'BOOL': True}, 'born_release': {'S': props['Release']},
            **{name: {'BOOL': True} for name in flags}}
    try:
        dynamodb.put_item(TableName=props['TableName'], Item=item, ConditionExpression='attribute_not_exists(pk)')
    except dynamodb.exceptions.ConditionalCheckFailedException:
        return 'kept'
    return 'written'


def _answer(physical, outcome):
    return {'Data': {'outcome': outcome}, 'PhysicalResourceId': physical}
