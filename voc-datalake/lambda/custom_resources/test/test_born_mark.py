"""A born deployment's backfill marks (8.00.00; custom_resources/born_mark.py, lib/stacks/creation-seed-grants.ts
createBornMarkSeed): the plans registry's (plans-backfill-seed.ts; docs/multi-workspace.md, "Upgrading") and the
review-date index's (review-index-seed.ts; docs/data-lake-structure.md, "Feedback table indexes").

A deployment born on the release stores no row from before it, so its backfill has nothing to do: on the resource's
Create, while its own stack is ``CREATE_IN_PROGRESS`` on a data table no older than it, the mark the backfill writes
is put once, never over one there. Otherwise nothing is written and the operator's backfill writes it. DynamoDB in
moto (the condition really evaluated); the stack's answer from a stub. Made-up names only.
"""
from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import boto3
import pytest
from moto import mock_aws

from custom_resources.test.stack_fakes import StackDescriptions
from shared import plans_store
from shared import review_date_index as review_index
from shared.test.clock import held_now
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root
from shared.ws_repo import WorkspaceScope

AGENTS, AGGREGATES, FEEDBACK = 'voc-agents-born', 'voc-aggregates-born', 'voc-feedback-born'
STACK_ID = 'arn:aws:cloudformation:us-east-1:123456789012:stack/VocCoreStack/7c8d9e0f'
RELEASE = '8.0.0'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
_HANDLER = repo_root() / 'lambda' / 'custom_resources' / 'born_mark.py'
# The inline handler, loaded by its path as its Lambda runs it (``index.handler``); None before it existed.
_MODULE = load_module_from_path('born_mark', _HANDLER) if _HANDLER.is_file() else None

#: The two seeds' properties as their CDK builders give them (plans-backfill-seed.ts, review-index-seed.ts).
PLANS = {'TableName': AGENTS, 'MarkPk': plans_store.BACKFILL_MARK['pk'], 'MarkSk': plans_store.BACKFILL_MARK['sk']}
REVIEWS = {'TableName': AGGREGATES, 'DataTableName': FEEDBACK, 'MarkPk': review_index.MARK_PARTITION,
           'MarkSk': review_index.MARK_SORT, 'Flags': ['all_scopes']}


def _born() -> Any:
    assert _MODULE is not None, f"no deploy-time seed writes a born deployment's backfill marks ({_HANDLER.name})"
    return _MODULE


class Stacks(StackDescriptions):
    stack_id = STACK_ID


class Recording:
    """The DynamoDB client, recording which tables were described."""

    def __init__(self, client: Any):
        self.client, self.exceptions, self.described = client, client.exceptions, []

    def describe_table(self, **kwargs: Any) -> dict[str, Any]:
        self.described.append(kwargs['TableName'])
        return self.client.describe_table(**kwargs)

    def put_item(self, **kwargs: Any) -> dict[str, Any]:
        return self.client.put_item(**kwargs)


@pytest.fixture
def aws() -> Iterator[dict[str, Any]]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        tables = {name: create_pk_sk_table(name, resource) for name in (AGENTS, AGGREGATES, FEEDBACK)}
        yield {'tables': tables, 'client': Recording(boto3.client('dynamodb', region_name='us-east-1'))}


def _seed(aws: dict[str, Any], props: dict[str, Any], *, stacks: Stacks | None = None, request_type: str = 'Create',
          **changes: Any) -> str:
    event: dict[str, Any] = {'StackId': STACK_ID, 'RequestType': request_type,
                             'ResourceProperties': {'Release': RELEASE, **props, **changes}}
    if request_type != 'Create':
        event['PhysicalResourceId'] = 'voc-born-mark-earlier'
    answer = _born().seed(event, stacks or Stacks(), aws['client'])
    expected = 'voc-born-mark-earlier' if request_type != 'Create' else f"voc-born-mark-{props['MarkPk']}"
    assert answer['PhysicalResourceId'] == expected
    return answer['Data']['outcome']


def _mark(aws: dict[str, Any], props: dict[str, Any]) -> dict[str, Any] | None:
    key = {'pk': props['MarkPk'], 'sk': props['MarkSk']}
    return aws['tables'][props['TableName']].get_item(Key=key, ConsistentRead=True).get('Item')


def test_a_born_deployment_gets_the_plans_mark_so_exports_and_deletes_say_nothing_is_pending(aws):
    agents = aws['tables'][AGENTS]
    assert plans_store.backfill_done(agents) is False
    with held_now() as now:
        assert _seed(aws, PLANS) == 'written'
    assert _mark(aws, PLANS) == {**plans_store.BACKFILL_MARK, 'at': now.isoformat(), 'by': 'deployment', 'born': True,
                                 'born_release': RELEASE}
    assert aws['client'].described == [AGENTS]
    assert plans_store.backfill_done(agents) is True


def test_a_born_deployment_gets_the_review_index_mark_so_every_scope_reads_the_index(aws):
    """No review there is unkeyed: the deployment and every workspace, later ones too, read their own days."""
    aggregates = aws['tables'][AGGREGATES]
    scope = WorkspaceScope(WS)
    assert (review_index.index_ready(None, table=aggregates), review_index.index_ready(scope, table=aggregates)) \
        == (False, False)
    review_index._ready.clear()
    with held_now() as now:
        assert _seed(aws, REVIEWS) == 'written'
    assert _mark(aws, REVIEWS) == {**review_index.mark_key(None), 'at': now.isoformat(), 'by': 'deployment',
                                   'born': True, 'born_release': RELEASE, 'all_scopes': True}
    # Born is told by voc-feedback, the table holding the reviews; the mark goes to voc-aggregates.
    assert aws['client'].described == [FEEDBACK]
    assert (review_index.index_ready(None, table=aggregates), review_index.index_ready(scope, table=aggregates)) \
        == (True, True)


@pytest.mark.parametrize('props', [PLANS, REVIEWS])
def test_a_mark_already_there_is_kept(aws, props):
    """The backfill's own mark (or a replaced resource's) is never overwritten."""
    kept = {'pk': props['MarkPk'], 'sk': props['MarkSk'], 'at': '2026-11-28T12:00:00+00:00'}
    aws['tables'][props['TableName']].put_item(Item=kept)
    assert _seed(aws, props) == 'kept'
    assert _mark(aws, props) == kept


@pytest.mark.parametrize('props', [PLANS, REVIEWS])
@pytest.mark.parametrize('status', ['UPDATE_IN_PROGRESS', 'UPDATE_ROLLBACK_IN_PROGRESS', 'IMPORT_IN_PROGRESS'])
def test_an_existing_deployment_writes_nothing_and_leaves_it_to_the_backfill(aws, props, status):
    """It gets the resource on an update: its older rows may be unkeyed."""
    assert _seed(aws, props, stacks=Stacks(status=status)) == 'not_a_new_stack'
    assert _mark(aws, props) is None


@pytest.mark.parametrize(('props', 'data_table'), [(PLANS, AGENTS), (REVIEWS, FEEDBACK)])
def test_a_create_over_an_older_data_table_writes_nothing(aws, props, data_table):
    """A create that adopts a retained data table (``--import-existing-resources``), which may hold older rows."""
    created = aws['client'].client.describe_table(TableName=data_table)['Table']['CreationDateTime']
    assert _seed(aws, props, stacks=Stacks(created=created + timedelta(seconds=1))) == 'table_predates_stack'
    assert _mark(aws, props) is None
    assert aws['client'].described == [data_table]


@pytest.mark.parametrize('props', [PLANS, REVIEWS])
@pytest.mark.parametrize('request_type', ['Update', 'Delete'])
def test_update_and_delete_read_and_write_nothing_and_keep_their_physical_id(aws, props, request_type):
    unread = Stacks(error=AssertionError('DescribeStacks on an Update or a Delete'))
    assert _seed(aws, props, stacks=unread, request_type=request_type) == 'skipped'
    assert _mark(aws, props) is None
    assert aws['client'].described == []


@pytest.mark.parametrize('change', [{'TableName': ''}, {'Release': ''}, {'MarkPk': ''}, {'MarkSk': ''}])
def test_a_missing_property_fails_the_deploy(aws, change):
    with pytest.raises(ValueError, match='required'):
        _seed(aws, REVIEWS, **change)
    assert _mark(aws, REVIEWS) is None


@pytest.mark.parametrize('flags', ['all_scopes', [''], [7], ['born'], ['pk']])
def test_a_flag_that_is_not_an_attribute_of_its_own_fails_the_deploy(aws, flags):
    with pytest.raises(ValueError, match='Flags'):
        _seed(aws, REVIEWS, Flags=flags)
    assert _mark(aws, REVIEWS) is None


def test_a_stack_that_describes_to_nothing_fails_the_deploy(aws):
    with pytest.raises(LookupError):
        _seed(aws, PLANS, stacks=Stacks(missing=True))


def test_the_marks_are_the_ones_their_readers_read():
    """The CDK builders' keys (held to these by plans-backfill-seed.test.ts and review-index-seed.test.ts)."""
    assert plans_store.BACKFILL_MARK == {'pk': 'PLAN#registry_backfill', 'sk': 'MARK'}
    assert review_index.mark_key(None) == {'pk': 'REVIEW_INDEX', 'sk': 'MARK'}


def test_it_fits_inline():
    """CloudFormation's documented ceiling for an inline ``ZipFile`` is 4096 characters (lib/stacks/core-cdn.ts)."""
    assert len(_HANDLER.read_text(encoding='utf-8')) <= 4096
