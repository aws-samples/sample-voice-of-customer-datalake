"""The audit row of each write the host accepted (8.00.00, TENETS.md D4; broker.py ``_audit``, records.py
``WriteClaims.audit``): a create-only row beside the write's claim, naming the agent, the operation, its target and
when, never a body, a patch or a person. Before 8.00.00 a host write left a log line and a claim row only."""
from __future__ import annotations

import json
import re
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from moto import mock_aws

from engineering.board.test.table import TABLE, create_table
from engineering.connectors.broker import HOST_WRITE_UNAUDITED_METRIC, Broker, NotPermitted
from engineering.connectors.hosts import Unavailable
from engineering.connectors.identity import Caller
from engineering.connectors.records import (
    HOSTWRITE_ATTRIBUTES,
    HOSTWRITE_PREFIX,
    DocsClaims,
    WriteClaims,
    hostwrite_pk,
)
from engineering.connectors.test.fakes import RUN, FakeHost, FakeWrites, connector

PK = f'WS#default#WRITES#{RUN}'
#: (8.00.00, the owner's decision #9) The rows' own audit partition beside the claims'.
AUDIT_PK = f'WS#default#AUDIT#hostwrite#WRITES#{RUN}'
#: The audit row's attributes the broker's grant allows on a put (lib/stacks/engineering-broker.ts).
_GRANT = re.compile(r"const BROKER_HOSTWRITE_ATTRIBUTES = \[([^\]]*)\]")


@pytest.fixture
def client() -> Iterator[Any]:
    with mock_aws():
        yield create_table()


def _audits(client: Any) -> list[dict[str, Any]]:
    rows = client.scan(TableName=TABLE)['Items']
    return [row for row in rows if row['sk']['S'].startswith(HOSTWRITE_PREFIX)]


class TestTheRow:
    def test_it_holds_only_the_attributes_the_brokers_grant_allows_in_the_runs_writes(self, client: Any):
        WriteClaims(client, TABLE, clock=lambda: 1_700_000_000.25).audit(
            RUN, 'push_bundle', {'role': 'committer', 'agent': 'committer-3'},
            {'connection_id': 'conn-1', 'branch': f'voc-agent/{RUN}', 'tree_hash': 'abc'})
        [row] = _audits(client)
        assert set(row) == set(HOSTWRITE_ATTRIBUTES)
        stack = (Path(__file__).parents[4] / 'lib/stacks/engineering-broker.ts').read_text(encoding='utf-8')
        found = _GRANT.search(stack)
        assert found is not None
        assert set(re.findall(r"'([^']+)'", found.group(1))) == set(HOSTWRITE_ATTRIBUTES)
        assert row['pk']['S'] == AUDIT_PK
        assert row['sk']['S'].startswith(f'{HOSTWRITE_PREFIX}1700000000250#push_bundle#')
        assert (row['op']['S'], row['at']['N']) == ('push_bundle', '1700000000')
        assert json.loads(row['actor']['S']) == {'role': 'committer', 'agent': 'committer-3'}
        assert json.loads(row['target']['S'])['tree_hash'] == 'abc'

    def test_a_row_is_never_overwritten(self, client: Any):
        claims = WriteClaims(client, TABLE, clock=lambda: 1_000.0)
        with patch('engineering.connectors.records.secrets.token_hex', return_value='00000000'):
            claims.audit(RUN, 'post_comment', {'role': 'pr-reviewer'}, {'number': 7})
            with pytest.raises(Unavailable):
                claims.audit(RUN, 'post_comment', {'role': 'someone-else'}, {'number': 8})
        [row] = _audits(client)
        assert json.loads(row['actor']['S']) == {'role': 'pr-reviewer'}

    def test_a_docs_write_is_audited_in_its_connections_docs_partition(self, client: Any):
        DocsClaims(client, TABLE, clock=lambda: 1_000.0).audit('conn-1', 'push_bundle', {'role': 'start'},
                                                              {'kind': 'tenets', 'version': 2})
        [row] = _audits(client)
        assert row['pk']['S'] == 'WS#default#AUDIT#hostwrite#DOCS#conn-1'

    def test_the_audit_partition_is_the_claims_own_under_the_scopes_audit_and_never_a_claims_partition(self):
        # (the broker's claim grant names WS#<scope>#WRITES#* and WS#<scope>#DOCS#*, lib/stacks/engineering-broker.ts:
        # an audit partition is neither, so a claim's put can never reach an audit row)
        ws = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
        assert hostwrite_pk(f'WS#{ws}#WRITES#{RUN}') == f'WS#{ws}#AUDIT#hostwrite#WRITES#{RUN}'
        assert hostwrite_pk(PK) == AUDIT_PK
        assert not AUDIT_PK.startswith(('WS#default#WRITES#', 'WS#default#DOCS#'))
        for bad in ('WRITES#x', 'WS#default', 'WS##WRITES#x', 'XS#default#WRITES#x'):
            with pytest.raises(ValueError, match='a claims partition is'):
                hostwrite_pk(bad)


def _caller(role: str = 'pr-reviewer') -> Caller:
    return Caller(role, RUN, 5)


class TestTheBroker:
    def test_each_accepted_write_is_audited_once_with_the_agent_and_its_target_never_the_text(self):
        writes = FakeWrites()
        broker = Broker(connector(writes=writes))
        broker.post_comment(_caller(), 'pull_request', 7, 'The refund total drops the tax.')
        broker.post_comment(_caller(), 'pull_request', 7, 'The refund total drops the tax.')   # (a repeat)
        [(partition, operation, actor, target)] = writes.audits
        assert (partition, operation) == (RUN, 'post_comment')
        assert actor == {'role': 'pr-reviewer', 'agent': 'pr-reviewer-5'}
        assert (target['on'], target['number']) == ('pull_request', 7)
        assert 'refund' not in json.dumps(target)

    def test_a_refused_write_is_not_audited(self):
        writes = FakeWrites()
        broker = Broker(connector(writes=writes))
        with pytest.raises(NotPermitted):   # (an agent comments only on its own run's pull request)
            broker.post_comment(_caller(), 'pull_request', 8, 'Not this run\'s.')
        assert writes.audits == []

    def test_a_row_that_cannot_be_written_never_fails_the_write(self):
        class Unauditable(FakeWrites):
            def audit(self, run_id: str, operation: str, actor: Mapping[str, object],
                      target: Mapping[str, object]) -> None:
                del run_id, operation, actor, target   # (the protocol's signature)
                raise Unavailable('no')

        host = FakeHost()
        counted = MagicMock()
        with patch('engineering.connectors.broker.metrics', counted):
            url = Broker(connector(host=host, writes=Unauditable())).post_comment(_caller(), 'pull_request', 7, 'Nit.')
        assert url
        assert host.writes() == ['post_comment']
        counted.add_metric.assert_called_once_with(name=HOST_WRITE_UNAUDITED_METRIC, unit='Count', value=1)
