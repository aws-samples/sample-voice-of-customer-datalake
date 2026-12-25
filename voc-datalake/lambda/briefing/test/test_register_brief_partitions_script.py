"""scripts/retention/register_brief_partitions.py (8.00.00, W4a), on moto: the one-off finds every deployment brief
partition written before the registry existed and, only with ``--apply``, registers each (``BRIEFINDEX``), so an
erasure reaches them by Query; it writes nothing else, deletes nothing, and leaves a workspace's briefs alone."""
from __future__ import annotations

import sys
from collections.abc import Iterator
from types import ModuleType
from typing import Any

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

from shared import briefing_store as store
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'register_brief_partitions.py'


@pytest.fixture(scope='module')
def script() -> Iterator[ModuleType]:
    module = load_module_from_path('register_brief_partitions', _SCRIPT)
    try:
        yield module
    finally:
        sys.modules.pop(module.__name__, None)


@pytest.fixture
def aggregates() -> Iterator[Any]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        table = resource.create_table(
            TableName='test-aggregates', BillingMode='PAY_PER_REQUEST',
            KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
            AttributeDefinitions=[{'AttributeName': 'pk', 'AttributeType': 'S'},
                                  {'AttributeName': 'sk', 'AttributeType': 'S'}])
        for pk, sk in (('BRIEF#sub-ana', '2026-10-16'), ('BRIEF#sub-ana', '2026-10-17'), ('BRIEF#sub-bo', '2026-10-17'),
                       ('BRIEFORG#0123456789abcdef01234567', '2026-10-17'), ('BRIEFSUB', 'USER#sub-ana'),
                       ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#BRIEF', 'USER#sub-ana#2026-10-17'),
                       ('SETTINGS#brand', 'config')):
            table.put_item(Item={'pk': pk, 'sk': sk, 'cards': []})
        yield table


def _index(table: Any) -> list[str]:
    rows = table.query(KeyConditionExpression=Key('pk').eq(store.INDEX_PK))['Items']
    return sorted(str(row['sk']) for row in rows)


def test_a_dry_run_lists_the_partitions_and_writes_nothing(script, aggregates):
    before = aggregates.scan()['Items']
    report = script.run(aggregates, apply=False)
    assert report.partitions == ['BRIEF#sub-ana', 'BRIEF#sub-bo', 'BRIEFORG#0123456789abcdef01234567']
    assert (report.rows_scanned, report.registered) == (4, 0)
    assert aggregates.scan()['Items'] == before
    assert 'dry run' in report.summary(False)


def test_apply_registers_each_partition_once_and_a_rerun_changes_nothing(script, aggregates):
    assert script.run(aggregates, apply=True).registered == 3
    assert _index(aggregates) == ['BRIEF#sub-ana', 'BRIEF#sub-bo', 'BRIEFORG#0123456789abcdef01234567']
    script.run(aggregates, apply=True)
    assert len(aggregates.scan()['Items']) == 7 + 3


def test_the_partitions_found_are_the_deployments_briefs_only(script):
    keys = [{'pk': 'BRIEFSUB'}, {'pk': 'BRIEF#x'}, {'pk': 'WS#ws_1#BRIEF'}, {'pk': 'BRIEF#x'}, {}]
    assert script.brief_partitions(keys) == ['BRIEF#x']
