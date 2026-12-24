"""A born deployment's plans backfill mark (8.00.00; custom_resources/plans_backfill_born.py,
lib/stacks/plans-backfill-seed.ts; docs/multi-workspace.md, "Upgrading").

A deployment born on workspaces holds no plan approved before the agents registry, so its workspace exports and hard
deletes have nothing to say ``plans_backfill_pending`` about: on the resource's Create, while its own stack is
``CREATE_IN_PROGRESS`` on a voc-agents no older than it, the mark the backfill writes is put once, never over one
there. Otherwise nothing is written and the operator's backfill writes it. DynamoDB in moto (the condition really
evaluated); the stack's answer from a stub. Made-up names only.
"""
from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import boto3
import pytest
from moto import mock_aws

from custom_resources.test.stack_fakes import StackDescriptions
from shared import plans_store
from shared.test.clock import held_now
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

TABLE = 'voc-agents-born'
STACK_ID = 'arn:aws:cloudformation:us-east-1:123456789012:stack/VocCoreStack/7c8d9e0f'
RELEASE = '8.0.0'
_HANDLER = repo_root() / 'lambda' / 'custom_resources' / 'plans_backfill_born.py'
# The inline handler, loaded by its path as its Lambda runs it (``index.handler``); None before it existed.
_MODULE = load_module_from_path('plans_backfill_born', _HANDLER) if _HANDLER.is_file() else None


def _born() -> Any:
    assert _MODULE is not None, f"no deploy-time seed writes a born deployment's plans backfill mark ({_HANDLER.name})"
    return _MODULE


class Stacks(StackDescriptions):
    stack_id = STACK_ID


@pytest.fixture
def aws() -> Iterator[dict[str, Any]]:
    with mock_aws():
        table = create_pk_sk_table(TABLE, boto3.resource('dynamodb', region_name='us-east-1'))
        yield {'table': table, 'client': boto3.client('dynamodb', region_name='us-east-1')}


def _seed(aws: dict[str, Any], *, stacks: Stacks | None = None, request_type: str = 'Create',
          **props: Any) -> str:
    event = {'StackId': STACK_ID, 'RequestType': request_type,
             'ResourceProperties': {'TableName': TABLE, 'Release': RELEASE, **props}}
    answer = _born().seed(event, stacks or Stacks(), aws['client'])
    assert answer['PhysicalResourceId'] == _born().PHYSICAL_ID
    return answer['Data']['outcome']


def _mark(aws: dict[str, Any]) -> dict[str, Any] | None:
    return aws['table'].get_item(Key=dict(plans_store.BACKFILL_MARK), ConsistentRead=True).get('Item')


def test_a_born_deployment_gets_the_mark_so_exports_and_deletes_say_nothing_is_pending(aws):
    assert plans_store.backfill_done(aws['table']) is False
    with held_now() as now:
        assert _seed(aws) == 'written'
    assert _mark(aws) == {**plans_store.BACKFILL_MARK, 'at': now.isoformat(), 'born': True, 'born_release': RELEASE}
    assert plans_store.backfill_done(aws['table']) is True


def test_a_mark_already_there_is_kept(aws):
    """The backfill's own mark (or a replaced resource's) is never overwritten."""
    kept = {**plans_store.BACKFILL_MARK, 'at': '2026-11-28T12:00:00+00:00'}
    aws['table'].put_item(Item=kept)
    assert _seed(aws) == 'kept'
    assert _mark(aws) == kept


def _older_table(aws: dict[str, Any]) -> Stacks:
    """A create that adopts a retained voc-agents (``--import-existing-resources``), which may hold older plans."""
    return Stacks(created=aws['client'].describe_table(TableName=TABLE)['Table']['CreationDateTime']
                  + timedelta(seconds=1))


@pytest.mark.parametrize(('stacks', 'outcome'), [
    # An existing deployment gets the resource on an update: its older plans may be in no registry.
    (lambda _aws: Stacks(status='UPDATE_IN_PROGRESS'), 'not_a_new_stack'),
    (lambda _aws: Stacks(status='UPDATE_ROLLBACK_IN_PROGRESS'), 'not_a_new_stack'),
    (lambda _aws: Stacks(status='IMPORT_IN_PROGRESS'), 'not_a_new_stack'),
    (_older_table, 'table_predates_stack'),
])
def test_a_deployment_not_born_writes_nothing_and_leaves_it_to_the_backfill(aws, stacks, outcome):
    assert _seed(aws, stacks=stacks(aws)) == outcome
    assert _mark(aws) is None
    assert plans_store.backfill_done(aws['table']) is False


@pytest.mark.parametrize('request_type', ['Update', 'Delete'])
def test_update_and_delete_read_and_write_nothing(aws, request_type):
    unread = Stacks(error=AssertionError('DescribeStacks on an Update or a Delete'))
    assert _seed(aws, stacks=unread, request_type=request_type) == 'skipped'
    assert _mark(aws) is None


@pytest.mark.parametrize('props', [{'TableName': ''}, {'Release': ''}])
def test_a_missing_property_fails_the_deploy(aws, props):
    with pytest.raises(ValueError, match='required'):
        _seed(aws, **props)
    assert _mark(aws) is None


def test_a_stack_that_describes_to_nothing_fails_the_deploy(aws):
    with pytest.raises(LookupError):
        _seed(aws, stacks=Stacks(missing=True))


def test_its_key_is_the_plans_store_mark():
    assert _born().MARK_KEY == plans_store.BACKFILL_MARK


def test_it_fits_inline():
    """CloudFormation's documented ceiling for an inline ``ZipFile`` is 4096 characters (lib/stacks/core-cdn.ts)."""
    assert len(_HANDLER.read_text(encoding='utf-8')) <= 4096
