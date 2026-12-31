"""A connection's own cases are bounded so that their list is always whole (8.00.00 review, engineering-03;
engineering/benchmark/connection_cases.py): HEAD rows are never deleted (a retirement is a version), so a new case
id past ``MAX_CASE_IDS`` is refused, and a save reads the case's own HEAD, never a list that may stop short."""
from __future__ import annotations

from collections.abc import Iterator

import boto3
import pytest
from moto import mock_aws

from engineering.benchmark import connection_cases
from engineering.benchmark.connection_cases import CaseRefused, CaseStore
from engineering.benchmark.test.test_benchmark_exchange import own_case

TABLE = 'voc-engineering-test'
WS = 'default'
CONNECTION = 'shop'


@pytest.fixture
def store(monkeypatch: pytest.MonkeyPatch) -> Iterator[CaseStore]:
    monkeypatch.setattr(connection_cases, 'MAX_CASE_IDS', 3)
    with mock_aws():
        client = boto3.client('dynamodb', region_name='us-east-1')
        client.create_table(TableName=TABLE, BillingMode='PAY_PER_REQUEST',
                            AttributeDefinitions=[{'AttributeName': 'pk', 'AttributeType': 'S'},
                                                  {'AttributeName': 'sk', 'AttributeType': 'S'}],
                            KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'},
                                       {'AttributeName': 'sk', 'KeyType': 'RANGE'}])
        yield CaseStore(client, TABLE, now=lambda: '2026-12-01T09:00:00Z')


def _retired(store: CaseStore, case_id: str) -> None:
    store.save(WS, CONNECTION, case_id, expected_version=0, case=own_case(case_id), by='admin')
    store.save(WS, CONNECTION, case_id, expected_version=1, case=None, by='admin', reason='Done.')


def test_a_new_case_past_the_bound_is_refused_and_a_retired_one_takes_a_new_version(store: CaseStore) -> None:
    for case_id in ('own-a', 'own-b', 'own-c'):
        _retired(store, case_id)
    with pytest.raises(CaseRefused, match='at most 3 cases'):
        store.save(WS, CONNECTION, 'own-d', expected_version=0, case=own_case('own-d'), by='admin')
    line = store.save(WS, CONNECTION, 'own-a', expected_version=2, case=own_case('own-a'), by='admin')
    assert (line.version, line.retired) == (3, False)
    assert [found.id for found in store.lines(WS, CONNECTION)] == ['own-a', 'own-b', 'own-c']


def test_a_save_reads_its_cases_own_head_not_the_list(store: CaseStore, monkeypatch: pytest.MonkeyPatch) -> None:
    store.save(WS, CONNECTION, 'own-a', expected_version=0, case=own_case('own-a'), by='admin')
    monkeypatch.setattr(CaseStore, 'lines', lambda *_: [])   # (as a list that stopped before the case)
    line = store.save(WS, CONNECTION, 'own-a', expected_version=1, case=None, by='admin', reason='Done.')
    assert (line.version, line.retired) == (2, True)
