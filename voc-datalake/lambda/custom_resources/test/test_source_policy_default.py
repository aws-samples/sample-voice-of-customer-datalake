"""The deploy-time seed of a new deployment's default PII policy (7.117.00; custom_resources/source_policy_default.py,
lib/stacks/source-policy-default-seed.ts).

On the resource's Create, and only while its own stack is ``CREATE_IN_PROGRESS`` (and voc-aggregates is not older
than the stack: a second guard no supported deploy reaches), the deployment's source profiles row gets
``default_pii: redact``, never over a row already there. An
upgrade (``UPDATE_IN_PROGRESS``) writes nothing; Update and Delete do nothing; a failed read raises. DynamoDB in moto
(the condition really evaluated); the stack's answer from a stub (moto cannot hold a stack mid-create). Every test here
was seen failing before the handler existed.
"""
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

# The inline handler, imported by its own name as its Lambda runs it (``index.handler``).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import source_policy_default as seed

from shared.source_profiles import PII_POLICIES, PII_REDACT, SOURCES_SETTINGS_KEY
from shared.test.clock import held_now
from shared.test.moto_tables import create_pk_sk_table

TABLE = 'voc-aggregates-test'
STACK_ID = 'arn:aws:cloudformation:us-east-1:123456789012:stack/VocCoreStack/0f1e2d3c'
RELEASE = '7.117.0'


class Stacks:
    """``cloudformation.describe_stacks`` answering one stack (or raising), and the calls it got."""

    def __init__(self, status: str = 'CREATE_IN_PROGRESS', created: datetime | None = None,
                 error: Exception | None = None):
        self.status, self.created, self.error = status, created, error
        self.calls: list[dict[str, Any]] = []

    def describe_stacks(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return {'Stacks': [{'StackId': STACK_ID, 'StackName': 'VocCoreStack', 'StackStatus': self.status,
                            'CreationTime': self.created or datetime.now(UTC) - timedelta(minutes=5)}]}


@pytest.fixture
def dynamodb():
    with mock_aws():
        create_pk_sk_table(TABLE, boto3.resource('dynamodb', region_name='us-east-1'))
        yield boto3.client('dynamodb', region_name='us-east-1')


def _event(request_type: str = 'Create', **props: Any) -> dict[str, Any]:
    return {'RequestType': request_type, 'StackId': STACK_ID,
            'ResourceProperties': {'TableName': TABLE, 'Release': RELEASE, **props}}


def _row() -> dict[str, Any] | None:
    table = boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)
    return table.get_item(Key=dict(SOURCES_SETTINGS_KEY), ConsistentRead=True).get('Item')


def test_a_new_deployment_redacts_by_default(dynamodb):
    stacks = Stacks()

    with held_now() as now:
        answer = seed.seed(_event(), stacks, dynamodb)

    assert answer == {'PhysicalResourceId': seed.PHYSICAL_ID, 'Data': {'outcome': 'seeded'}}
    row = _row()
    assert row is not None
    updated_at = row.pop('updated_at')
    # The default's own provenance (default_pii_set), which every later save that keeps the default carries.
    assert row == {**SOURCES_SETTINGS_KEY, 'sources': [], 'default_pii': 'redact', 'updated_by': 'deployment',
                   'release': RELEASE,
                   'default_pii_set': {'by': {'kind': 'deployment'}, 'at': updated_at, 'release': RELEASE}}
    assert updated_at == now.isoformat()
    # Its own stack, by the id CloudFormation sends (the one its policy allows).
    assert stacks.calls == [{'StackName': STACK_ID}]


def test_a_table_made_in_the_same_second_as_the_stack_counts_as_new(dynamodb):
    created = dynamodb.describe_table(TableName=TABLE)['Table']['CreationDateTime']
    assert seed.seed(_event(), Stacks(created=created), dynamodb)['Data'] == {'outcome': 'seeded'}


@pytest.mark.parametrize('status', ['UPDATE_IN_PROGRESS', 'UPDATE_ROLLBACK_IN_PROGRESS', 'IMPORT_IN_PROGRESS',
                                    'CREATE_COMPLETE'])
def test_an_existing_stack_writes_nothing(dynamodb, status):
    assert seed.seed(_event(), Stacks(status=status), dynamodb)['Data'] == {'outcome': 'not_a_new_stack'}
    assert _row() is None


def test_a_table_older_than_the_stack_writes_nothing(dynamodb):
    # The second guard (no supported deploy reaches it: a failed first create deletes its table, and an import runs
    # as IMPORT_IN_PROGRESS): a table older than the stack is not a new deployment's.
    created = dynamodb.describe_table(TableName=TABLE)['Table']['CreationDateTime']
    stacks = Stacks(created=created + timedelta(seconds=1))
    assert seed.seed(_event(), stacks, dynamodb)['Data'] == {'outcome': 'table_predates_stack'}
    assert _row() is None


def test_an_existing_row_is_kept(dynamodb):
    table = boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)
    table.put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': [{'id': 'app_reviews_ios', 'pii': 'allow'}],
                         'updated_by': 'admin'})

    assert seed.seed(_event(), Stacks(), dynamodb)['Data'] == {'outcome': 'kept'}
    row = _row() or {}
    assert 'default_pii' not in row
    assert row['updated_by'] == 'admin'


@pytest.mark.parametrize('request_type', ['Update', 'Delete'])
def test_update_and_delete_do_nothing(dynamodb, request_type):
    stacks = Stacks()
    assert seed.seed(_event(request_type), stacks, dynamodb)['Data'] == {'outcome': 'skipped'}
    assert _row() is None
    assert stacks.calls == []


def test_a_failed_stack_read_raises(dynamodb):
    denied = ClientError({'Error': {'Code': 'AccessDenied', 'Message': 'no'}}, 'DescribeStacks')
    with pytest.raises(ClientError):
        seed.seed(_event(), Stacks(error=denied), dynamodb)
    assert _row() is None


def test_a_failed_table_read_raises(dynamodb):
    with pytest.raises(ClientError):
        seed.seed(_event(TableName='voc-aggregates-missing'), Stacks(), dynamodb)
    assert _row() is None


def test_a_stack_answer_without_the_stack_raises(dynamodb):
    class NoStack(Stacks):
        def describe_stacks(self, **_kwargs: Any) -> dict[str, Any]:
            return {'Stacks': []}

    with pytest.raises(LookupError):
        seed.seed(_event(), NoStack(), dynamodb)
    assert _row() is None


@pytest.mark.parametrize('name', ['TableName', 'Release'])
def test_a_missing_property_fails_the_deploy(dynamodb, name):
    with pytest.raises(ValueError, match=f'missing {name}'):
        seed.seed(_event(**{name: ''}), Stacks(), dynamodb)


def test_the_handler_seeds_through_its_own_clients(dynamodb, monkeypatch):
    """The Lambda's entry: a CloudFormation client and a DynamoDB client of its own, nothing else (moto's
    CloudFormation needs packages the test venv does not hold, so that one client is the stub)."""
    stacks = Stacks()
    made: list[str] = []

    def client(service: str) -> Any:
        made.append(service)
        return {'cloudformation': stacks, 'dynamodb': dynamodb}[service]

    monkeypatch.setattr(seed.boto3, 'client', client)

    assert seed.handler(_event(), None)['Data'] == {'outcome': 'seeded'}
    assert sorted(made) == ['cloudformation', 'dynamodb']
    assert (_row() or {})['default_pii'] == 'redact'


def test_its_names_are_the_python_stores():
    assert seed.SETTINGS_KEY == SOURCES_SETTINGS_KEY
    assert seed.DEFAULT_PII == PII_REDACT
    assert seed.DEFAULT_PII in PII_POLICIES


def test_it_fits_inline():
    """CloudFormation's documented ceiling for an inline ``ZipFile`` is 4096 characters (lib/stacks/core-cdn.ts)."""
    assert len(Path(seed.__file__).read_text(encoding='utf-8')) <= 4096
