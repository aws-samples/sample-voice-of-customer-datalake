"""The registry of the deployment's brief partitions (8.00.00, W4a; shared/briefing_store.py ``BRIEFINDEX``): every
partition the worker writes cards to is listed there before the write, so an erasure finds every brief that quotes a
review by Query (jobs/retention/briefs.py). A workspace's brief is one partition already: nothing is registered."""
from __future__ import annotations

from typing import Any

import pytest
from boto3.dynamodb.conditions import Key

from briefing import build
from briefing.test.conftest import NOW
from briefing.test.test_workspace_brief import WS_A, A, _request, org_cards, tables  # noqa: F401  (fixtures)
from shared import briefing_store as store


def _index(aggregates: Any) -> list[str]:
    rows = aggregates.query(KeyConditionExpression=Key('pk').eq(store.INDEX_PK))['Items']
    return sorted(str(row['sk']) for row in rows)


def _brief_partitions(aggregates: Any) -> list[str]:
    rows = aggregates.scan()['Items']
    return sorted({str(row['pk']) for row in rows if str(row['pk']).startswith((store.BRIEF_PK_PREFIX,
                                                                                 store.ORG_PK_PREFIX))})


@pytest.mark.usefixtures('org_cards')
class TestTheRegistry:
    def test_a_deployment_build_registers_its_reader_and_org_partitions(self, tables):  # noqa: F811
        assert build.build_for_user(tables, _request(None), NOW)['outcome'] == 'built'
        assert _index(tables.aggregates) == _brief_partitions(tables.aggregates)
        assert _index(tables.aggregates)[0] == 'BRIEF#sub-ana'
        assert any(sk.startswith(store.ORG_PK_PREFIX) for sk in _index(tables.aggregates))

    def test_a_workspace_build_registers_nothing(self, tables):  # noqa: F811
        assert build.build_for_user(tables, _request(A), NOW)['outcome'] == 'built'
        assert _index(tables.aggregates) == []
        rows = tables.aggregates.query(KeyConditionExpression=Key('pk').eq(f'WS#{WS_A}#BRIEF'))['Items']
        assert rows

    def test_no_brief_is_written_when_its_registry_row_cannot_be(self, tables, monkeypatch):  # noqa: F811
        def refused(*_args: Any, **_kwargs: Any) -> None:
            raise RuntimeError('registry write refused')

        monkeypatch.setattr(store, 'register_partition', refused)
        with pytest.raises(RuntimeError):
            build.build_for_user(tables, _request(None), NOW)
        assert _brief_partitions(tables.aggregates) == []


class TestRegisterPartition:
    def test_only_a_brief_partition_is_registered(self, tables):  # noqa: F811
        with pytest.raises(ValueError, match='only a brief partition'):
            store.register_partition(tables.aggregates, {'pk': 'SETTINGS#brand', 'sk': 'config'}, workspace=None)
        assert _index(tables.aggregates) == []

    def test_registering_twice_keeps_one_row(self, tables):  # noqa: F811
        key = store.brief_key('sub-ana', '2026-10-17', workspace=None)
        store.register_partition(tables.aggregates, key, workspace=None)
        store.register_partition(tables.aggregates, key, workspace=None)
        assert _index(tables.aggregates) == ['BRIEF#sub-ana']
