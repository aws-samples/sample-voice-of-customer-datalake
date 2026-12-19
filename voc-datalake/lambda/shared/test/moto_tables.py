"""moto-backed DynamoDB tables in this app's key shapes, for tests that need
DynamoDB to really evaluate a condition expression (a mock cannot refuse a write).

Call these inside an active ``moto.mock_aws()`` context.
"""
from typing import TYPE_CHECKING

import boto3

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.type_defs import ProjectionTypeDef


def create_pk_sk_table(table_name: str, resource=None):
    """Create an on-demand table keyed by ``pk`` (HASH) + ``sk`` (RANGE) — the
    shape of the projects and aggregates tables — and return it."""
    if resource is None:
        resource = boto3.resource('dynamodb', region_name='us-east-1')
    return resource.create_table(
        TableName=table_name,
        KeySchema=[
            {'AttributeName': 'pk', 'KeyType': 'HASH'},
            {'AttributeName': 'sk', 'KeyType': 'RANGE'},
        ],
        AttributeDefinitions=[
            {'AttributeName': 'pk', 'AttributeType': 'S'},
            {'AttributeName': 'sk', 'AttributeType': 'S'},
        ],
        BillingMode='PAY_PER_REQUEST',
    )


def _create_pk_sk_table_with_index(table_name: str, resource, index: str, hash_key: str, range_key: str):
    """A ``pk`` + ``sk`` table with one all-attributes index on ``hash_key`` / ``range_key``."""
    if resource is None:
        resource = boto3.resource('dynamodb', region_name='us-east-1')
    return resource.create_table(
        TableName=table_name, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'}
                              for a in dict.fromkeys(('pk', 'sk', hash_key, range_key))],
        GlobalSecondaryIndexes=[{
            'IndexName': index, 'Projection': {'ProjectionType': 'ALL'},
            'KeySchema': [{'AttributeName': hash_key, 'KeyType': 'HASH'},
                          {'AttributeName': range_key, 'KeyType': 'RANGE'}]}],
    )


def create_table_with_gsi1(resource, table_name: str, index: str):
    """A pk/sk table with one full-projection index on gsi1pk/gsi1sk (voc-feedback's by date, voc-memory's by
    status, shared/indexes.py)."""
    return _create_pk_sk_table_with_index(table_name, resource, index, 'gsi1pk', 'gsi1sk')


def create_feedback_table_by_date_and_id(table_name: str, resource=None):
    """voc-feedback with the two indexes a by-id and by-day read needs (core-stack.ts): ``gsi1-by-date``
    (``gsi1pk`` / ``gsi1sk``) and ``gsi4-by-feedback-id`` (``gsi4pk``), all attributes projected."""
    if resource is None:
        resource = boto3.resource('dynamodb', region_name='us-east-1')
    full: ProjectionTypeDef = {'ProjectionType': 'ALL'}
    return resource.create_table(
        TableName=table_name, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'} for a in ('pk', 'sk', 'gsi1pk', 'gsi1sk', 'gsi4pk')],
        GlobalSecondaryIndexes=[
            {'IndexName': 'gsi1-by-date', 'Projection': full, 'KeySchema': [
                {'AttributeName': 'gsi1pk', 'KeyType': 'HASH'}, {'AttributeName': 'gsi1sk', 'KeyType': 'RANGE'}]},
            {'IndexName': 'gsi4-by-feedback-id', 'Projection': full,
             'KeySchema': [{'AttributeName': 'gsi4pk', 'KeyType': 'HASH'}]},
        ],
    )


def create_projects_table_with_type_index(table_name: str, resource=None):
    """voc-projects as in core-stack.ts: ``pk`` + ``sk`` plus the ``gsi1-by-type`` index (``gsi1pk`` HASH,
    ``gsi1sk`` RANGE, all attributes projected)."""
    return _create_pk_sk_table_with_index(table_name, resource, 'gsi1-by-type', 'gsi1pk', 'gsi1sk')


#: The review registries' complete marker as the backfill writes it (scripts/projects/backfill_review_registries.py):
#: since 7.93.00 (3g-d2) the retention worker's deployment walks require it.
REVIEW_REGISTRIES_MARKER = {'pk': 'DOCSHARE_IDS', 'sk': 'MIGRATION#review-registries',
                            'completed_at': '2026-11-01T00:00:00+00:00', 'links_found': 0, 'series_found': 0,
                            'projects_found': 0, 'release': '7.48.0'}


def mark_review_registries_backfilled(projects_table):
    """voc-projects of a deployment whose review registries' backfill ran: its complete marker put."""
    projects_table.put_item(Item=dict(REVIEW_REGISTRIES_MARKER))
    return projects_table


def create_aggregates_table_with_metric_index(table_name: str, resource=None):
    """voc-aggregates as in core-stack.ts: ``pk`` + ``sk`` plus the ``gsi1-by-metric-type`` index (``metric_type``
    HASH, ``pk`` RANGE, all attributes projected) and (7.616.00) ``gsi2-by-workspace-counter`` (``ws_counter`` HASH,
    ``pk`` RANGE, keys only)."""
    resource = resource or boto3.resource('dynamodb', region_name='us-east-1')
    return resource.create_table(
        TableName=table_name, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': name, 'AttributeType': 'S'}
                              for name in ('pk', 'sk', 'metric_type', 'ws_counter')],
        GlobalSecondaryIndexes=[
            {'IndexName': 'gsi1-by-metric-type', 'Projection': {'ProjectionType': 'ALL'}, 'KeySchema': [
                {'AttributeName': 'metric_type', 'KeyType': 'HASH'}, {'AttributeName': 'pk', 'KeyType': 'RANGE'}]},
            {'IndexName': 'gsi2-by-workspace-counter', 'Projection': {'ProjectionType': 'KEYS_ONLY'}, 'KeySchema': [
                {'AttributeName': 'ws_counter', 'KeyType': 'HASH'}, {'AttributeName': 'pk', 'KeyType': 'RANGE'}]},
        ],
    )


def create_projects_table_with_meta(table_name: str, project_id: str = 'p1'):
    """A projects table holding one project's META row (no documents yet) —
    the starting state of the document-version allocation tests."""
    table = create_pk_sk_table(table_name)
    table.put_item(Item={
        'pk': f'PROJECT#{project_id}', 'sk': 'META', 'project_id': project_id, 'document_count': 0,
    })
    return table
