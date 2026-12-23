"""moto-backed DynamoDB tables in this app's key shapes, for tests that need
DynamoDB to really evaluate a condition expression (a mock cannot refuse a write).

Call these inside an active ``moto.mock_aws()`` context.
"""
from typing import Any

import boto3


def gsi(index_name: str, hash_key: str, range_key: str | None = None, *,
        projection: dict[str, Any] | None = None) -> dict[str, Any]:
    """A global secondary index definition (all attributes projected unless ``projection`` says otherwise)."""
    key_schema = [{'AttributeName': hash_key, 'KeyType': 'HASH'}]
    if range_key:
        key_schema.append({'AttributeName': range_key, 'KeyType': 'RANGE'})
    return {'IndexName': index_name, 'KeySchema': key_schema,
            'Projection': projection or {'ProjectionType': 'ALL'}}


def create_pk_sk_table(table_name: str, resource=None, *, index: dict[str, Any] | None = None,
                       index_attributes: tuple[str, ...] = ()):
    """Create an on-demand table keyed by ``pk`` (HASH) + ``sk`` (RANGE) — the
    shape of the projects and aggregates tables — and return it.

    ``index`` (from ``gsi``) adds one global secondary index; ``index_attributes``
    are its key attributes other than ``pk`` / ``sk`` (all strings)."""
    if resource is None:
        resource = boto3.resource('dynamodb', region_name='us-east-1')
    extra: dict[str, Any] = {'GlobalSecondaryIndexes': [index]} if index else {}
    return resource.create_table(
        TableName=table_name,
        KeySchema=[
            {'AttributeName': 'pk', 'KeyType': 'HASH'},
            {'AttributeName': 'sk', 'KeyType': 'RANGE'},
        ],
        AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'} for a in ('pk', 'sk', *index_attributes)],
        BillingMode='PAY_PER_REQUEST',
        **extra,
    )


def create_aggregates_table_with_metric_index(table_name: str, resource=None):
    """voc-aggregates as in core-stack.ts: ``pk`` + ``sk`` plus the ``gsi1-by-metric-type`` index
    (``metric_type`` HASH, ``pk`` RANGE, all attributes projected)."""
    return create_pk_sk_table(table_name, resource, index=gsi('gsi1-by-metric-type', 'metric_type', 'pk'),
                              index_attributes=('metric_type',))


def create_idempotency_table(table_name: str, client=None) -> None:
    """The Powertools idempotency table (``id`` HASH only), created through ``client``."""
    if client is None:
        client = boto3.client('dynamodb', region_name='us-east-1')
    client.create_table(
        TableName=table_name, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'id', 'KeyType': 'HASH'}],
        AttributeDefinitions=[{'AttributeName': 'id', 'AttributeType': 'S'}],
    )


def create_projects_table_with_meta(table_name: str, project_id: str = 'p1'):
    """A projects table holding one project's META row (no documents yet) —
    the starting state of the document-version allocation tests."""
    table = create_pk_sk_table(table_name)
    table.put_item(Item={
        'pk': f'PROJECT#{project_id}', 'sk': 'META', 'project_id': project_id, 'document_count': 0,
    })
    return table
