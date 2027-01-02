"""Builders shared by the moto-backed handler tests.

Call these inside an active ``mock_aws()`` context. The conftest
``api_gateway_event`` fixture serves fixture-injected tests; ``rest_event`` is
the plain-function equivalent for module-level helpers, and additionally carries
the ``requestContext.identity.sourceIp`` the public ballot routes read.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Generator, Iterable
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from unittest.mock import patch

import boto3
from moto import mock_aws

from shared.avatar import AVATAR_OWNER_METADATA_KEY
from shared.indexes import CONVERSATIONS_BY_KIND_INDEX, CONVERSATIONS_BY_SCOPE_KIND_INDEX
from shared.test.moto_tables import create_pk_sk_table, gsi
from shared.test.silver_fixtures import ensure_raw_bucket

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table


def pk_sk_table(name: str, *, gsi1_index: str | None = None) -> Table:
    """A pay-per-request table keyed on (pk, sk), optionally with a gsi1pk/gsi1sk index."""
    if not gsi1_index:
        return create_pk_sk_table(name)
    return create_pk_sk_table(name, index=gsi(gsi1_index, 'gsi1pk', 'gsi1sk'), index_attributes=('gsi1pk', 'gsi1sk'))


def aggregates_with_categories(name: str, categories: list[str]) -> Table:
    """A (pk, sk) aggregates table whose categories config names ``categories``."""
    aggregates = pk_sk_table(name)
    aggregates.put_item(Item={'pk': 'SETTINGS#categories', 'sk': 'config',
                              'categories': [{'name': category} for category in categories]})
    return aggregates


def dated_feedback_table(name: str, rows: Iterable[Any], review: Callable[[str, int, Any], dict]) -> Table:
    """A feedback table with its date index, holding ``review(today, n, row)`` for each of ``rows``."""
    feedback = pk_sk_table(name, gsi1_index='gsi1-by-date')
    today = datetime.now(UTC).strftime('%Y-%m-%d')
    for n, row in enumerate(rows):
        feedback.put_item(Item=review(today, n, row))
    return feedback


def indexed_table(dynamodb: Any, name: str, indexes: dict[str, tuple[str, str | None]]) -> Table:
    """A (pk, sk) table with one all-attributes GSI per ``{index: (hash, range or None)}``."""
    attributes = {'pk', 'sk', *(a for keys in indexes.values() for a in keys if a)}
    kwargs: dict[str, Any] = {}
    if indexes:
        kwargs['GlobalSecondaryIndexes'] = [gsi(index, h, r) for index, (h, r) in indexes.items()]
    return dynamodb.create_table(
        TableName=name, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'} for a in sorted(attributes)], **kwargs)


def conversations_table(name: str) -> Table:
    """A (pk, sk) voc-conversations table with the real indexes (core-stack.ts): ``kind`` / ``updated_at``, and
    (8.00.00) the sparse, keys-only ``scope_kind`` / ``updated_at``."""
    by_kind = gsi(CONVERSATIONS_BY_KIND_INDEX, 'kind', 'updated_at',
                  projection={'ProjectionType': 'INCLUDE', 'NonKeyAttributes': ['message_count']})
    by_scope = gsi(CONVERSATIONS_BY_SCOPE_KIND_INDEX, 'scope_kind', 'updated_at', projection={'ProjectionType': 'KEYS_ONLY'})
    indexes: dict[str, Any] = {'GlobalSecondaryIndexes': [by_kind, by_scope]}   # (gsi's plain dicts, as pk_sk_table)
    return boto3.resource('dynamodb', region_name='us-east-1').create_table(
        TableName=name, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': attribute, 'AttributeType': 'S'}
                              for attribute in ('pk', 'sk', 'kind', 'updated_at', 'scope_kind')], **indexes)


def feedback_by_id_table(name: str = 'feedback') -> Table:
    """A (pk, sk) feedback table with the real ``gsi4-by-feedback-id`` index (keyed on ``gsi4pk``)."""
    return create_pk_sk_table(name, index=gsi('gsi4-by-feedback-id', 'gsi4pk'), index_attributes=('gsi4pk',))


# The admin caller and the seeded feedback row the category-edit suites share.
CATEGORY_EDIT_ADMIN_CLAIMS = {'sub': 'sub-admin', 'cognito:groups': 'admins', 'cognito:username': 'ada'}
CATEGORY_EDIT_ITEM = {
    'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1', 'feedback_id': 'f1', 'gsi4pk': 'FEEDBACK#f1',
    'category': 'delivery', 'subcategory': 'late', 'original_text': 'late parcel',
    'gsi2pk': 'CATEGORY#delivery', 'gsi2sk': '-0.5#2026-01-01T00:00:00Z',
}


def seeded_category_edit_tables(item: dict, categories_config: dict) -> tuple[Table, Table]:
    """(feedback, aggregates) for category-edit tests: ``item`` in feedback (with the
    by-id index) and ``categories_config`` in aggregates, and the raw bucket the edit keeps the review's version in
    (8.00.00: no edit without it). Call inside ``mock_aws()``."""
    feedback, aggregates = feedback_by_id_table(), pk_sk_table('aggregates')
    feedback.put_item(Item=item)
    aggregates.put_item(Item=categories_config)
    ensure_raw_bucket()
    return feedback, aggregates


@contextmanager
def projects_module_world(bucket: str, *, also_shared_jobs: bool = False) -> Generator[tuple[Table, Table, Any], None, None]:
    """``(projects, jobs, s3)`` moto resources with the ``projects`` module wired to them (its table, jobs
    table, S3 client and ``RAW_DATA_BUCKET``); ``also_shared_jobs`` points ``shared.jobs`` at the jobs table too.
    Call inside ``mock_aws()``."""
    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=bucket)
    projects, jobs = pk_sk_table('projects'), pk_sk_table('jobs')
    with ExitStack() as stack:
        stack.enter_context(patch('projects.projects_table', projects))
        stack.enter_context(patch('projects.get_jobs_table', return_value=jobs))
        stack.enter_context(patch('projects.get_s3_client', return_value=s3))
        if also_shared_jobs:
            stack.enter_context(patch('shared.jobs.get_jobs_table', return_value=jobs))
        stack.enter_context(patch.dict('os.environ', {'RAW_DATA_BUCKET': bucket}))
        yield projects, jobs, s3


def put_owned_object(s3: Any, bucket: str, key: str, owner: str | None) -> None:
    """A one-byte object at ``key``, stamped with ``owner`` as its avatar owner when one is given."""
    metadata = {AVATAR_OWNER_METADATA_KEY: owner} if owner else {}
    s3.put_object(Bucket=bucket, Key=key, Body=b'x', Metadata=metadata)


def bucket_keys(s3: Any, bucket: str) -> set[str]:
    """Every key in ``bucket`` (one listing page: these tests hold a handful of objects)."""
    return {entry['Key'] for entry in s3.list_objects_v2(Bucket=bucket).get('Contents', [])}


def rest_event(method, path, *, claims, body=None, path_params=None):
    """An API Gateway REST proxy event for ``method path`` as the caller ``claims``."""
    return {
        'httpMethod': method,
        'path': path,
        'resource': path,
        'headers': {'Content-Type': 'application/json'},
        'requestContext': {
            'authorizer': {'claims': claims},
            'requestId': 'test-request', 'stage': 'test',
            'httpMethod': method, 'path': path,
            'identity': {'sourceIp': '1.2.3.4'},
        },
        'body': json.dumps(body) if body is not None else None,
        'queryStringParameters': None,
        'multiValueQueryStringParameters': None,
        'pathParameters': path_params,
        'stageVariables': None,
        'multiValueHeaders': {},
        'isBase64Encoded': False,
    }


def seed_workspaces(workspaces: Any, members: dict[str, dict[str, str]]) -> None:
    """Each workspace of ``members`` (ws → sub → role) active in a moto voc-workspaces, with its ``MEMBER#`` rows."""
    for ws, roles in members.items():
        workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'name': ws, 'slug': ws, 'status': 'active'})
        for sub, role in roles.items():
            workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': f'MEMBER#{sub}', 'role': role})


def seed_members(workspaces: Any, members: Iterable[tuple[str, dict, str]]) -> None:
    """Each workspace ``members`` names (``(ws, claims, role)``) active, its slug the id's last six characters, and
    each member's ``MEMBER#`` row."""
    members = list(members)
    for ws in dict.fromkeys(ws for ws, _claims, _role in members):
        workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'status': 'active', 'name': ws, 'slug': ws[-6:]})
    for ws, claims, role in members:
        workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': f"MEMBER#{claims['sub']}", 'role': role})


def sorted_rows(table: Any) -> list[dict]:
    """Every row of ``table`` (a strongly consistent scan), by key."""
    return sorted(table.scan(ConsistentRead=True)['Items'], key=lambda row: (row['pk'], row['sk']))


def workspace_event(method: str, path: str, *, claims: dict, ws: str | None, body: Any = None,
                    path_params: dict | None = None, query: dict | None = None) -> dict:
    """``rest_event`` with ``query`` as its query string and, when ``ws`` is given, its ``X-Workspace-Id``."""
    event = rest_event(method, path, claims=claims, body=body, path_params=path_params)
    event['queryStringParameters'] = query
    if ws is not None:
        event['headers']['X-Workspace-Id'] = ws
    return event


def workspace_route_call(handler: Any, lambda_context: Any, method: str, path: str, *, claims: dict, ws: str | None,
                         body: Any = None, path_params: dict | None = None,
                         query: dict | None = None) -> tuple[int, Any]:
    """``method path`` through ``handler.lambda_handler`` as ``claims``, in workspace ``ws`` when given (its
    ``X-Workspace-Id``), with ``query`` as its query string; ``(status, decoded body)``."""
    event = workspace_event(method, path, claims=claims, ws=ws, body=body, path_params=path_params, query=query)
    response = handler.lambda_handler(event, lambda_context)
    return response['statusCode'], json.loads(response['body'])


def object_text(s3, bucket: str, key: str) -> str:
    """The text of one stored object (a prototype's HTML)."""
    return s3.get_object(Bucket=bucket, Key=key)['Body'].read().decode()


def project_route_call(api_gateway_event, context, claims, method, path, body=None):
    """``method path`` through ``projects_handler.lambda_handler`` as ``claims``; returns (status, body).

    ``api_gateway_event`` is the conftest factory; the path's project id is passed as its path parameter.
    """
    import projects_handler

    event = api_gateway_event(method=method, path=path, body=body, claims=claims,
                              path_params={'project_id': path.split('/')[2]})
    response = projects_handler.lambda_handler(event, context)
    return response['statusCode'], json.loads(response['body'])


def invoke(handler_module, event, context, **tables):
    """Run ``handler_module.lambda_handler`` with each ``get_<name>_table`` patched.

    ``invoke(projects_handler, event, ctx, aggregates=a, projects=p)`` patches
    ``get_aggregates_table`` and ``get_projects_table``; returns (status, body).
    """
    with ExitStack() as stack:
        for name, table in tables.items():
            stack.enter_context(
                patch.object(handler_module, f'get_{name}_table', return_value=table))
        response = handler_module.lambda_handler(event, context)
    return response['statusCode'], json.loads(response['body'])


def seed_project_personas(table: Table, project_id: str, personas: dict[str, dict[str, Any]]) -> None:
    """A project's META plus one persona row per ``{persona_id: attributes}`` (each gets a tagline from its name)."""
    table.put_item(Item={'pk': f'PROJECT#{project_id}', 'sk': 'META', 'project_id': project_id})
    for persona_id, attributes in personas.items():
        name = attributes['name']
        table.put_item(Item={'pk': f'PROJECT#{project_id}', 'sk': f'PERSONA#{persona_id}', 'persona_id': persona_id,
                             'tagline': f'The reviewed {name}', **attributes})


def project_personas(table: Table, project_id: str) -> dict[str, dict]:
    """The project's persona rows by persona id."""
    rows = table.query(
        KeyConditionExpression='pk = :pk AND begins_with(sk, :p)',
        ExpressionAttributeValues={':pk': f'PROJECT#{project_id}', ':p': 'PERSONA#'},
    )['Items']
    return {str(row['persona_id']): row for row in rows}


@dataclass
class PersonaWorld:
    """One project's personas in a mocked projects table (the persona generation suites)."""

    projects: Table
    project_id: str

    def personas(self) -> dict[str, dict]:
        return project_personas(self.projects, self.project_id)


@contextmanager
def mocked_projects_table(bucket: str) -> Generator[Table, None, None]:
    """The projects module wired to mocked tables and ``bucket``; yields the projects table."""
    with mock_aws(), projects_module_world(bucket) as (projects_table, _jobs, _s3):
        yield projects_table



@contextmanager
def project_documents_table(name: str, project_id: str) -> Generator[Table, None, None]:
    """Inside moto: a projects table ``name`` holding project ``project_id``'s META with no documents yet, patched in as
    the projects module's table; yields it."""
    with mock_aws():
        table = pk_sk_table(name)
        table.put_item(Item={'pk': f'PROJECT#{project_id}', 'sk': 'META', 'project_id': project_id, 'document_count': 0})
        with patch('projects.projects_table', table):
            yield table
