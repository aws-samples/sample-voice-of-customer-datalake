"""The repository connections' audit rows in an audit partition of their own (8.00.00, stream A2; TENETS.md D4).

The connections' partition (``CONNECTIONS#<ws>``) holds rows that change (a connection, a GitHub App, an Issues switch),
so the audit-row guard cannot deny it. Each change's create-only audit row goes instead to ``AUDIT#engineering#connections``
(the deployment's engineering scope) or ``WS#<ws>#AUDIT#engineering#connections`` (a workspace's), audit partitions the
guard covers in voc-agents (lib/utils/audit-row-guard.ts, pinned on that side by audit-row-guard.test.ts). The key is
the one the workspace's export reads (shared/engineering_agents_partitions.py ``connections_audit_pk``)."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
from moto import mock_aws

from engineering.connectors.connections import (
    AUDIT_PARTITION,
    LOG_PREFIX,
    Actor,
    ConnectionStore,
    audit_partition,
    audit_row,
    parse_request,
    partition,
)
from engineering.connectors.test.app_keys import connection_body
from engineering.connectors.test.connections_aws import connections_aws
from shared.engineering_agents_partitions import connections_audit_pk
from shared.engineering_scope import use_scope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
TABLE = 'voc-agents-audit-test'
ADMIN = Actor(subject='admin-sub', name='alice')
WHEN = datetime(2026, 11, 14, 9, 30, tzinfo=UTC)


def test_the_partition_is_the_deployments_or_the_workspaces_audit_partition() -> None:
    assert audit_partition() == AUDIT_PARTITION == 'AUDIT#engineering#connections'
    with use_scope(WS):
        assert audit_partition() == f'WS#{WS}#AUDIT#engineering#connections' == connections_audit_pk(WS)
        assert audit_partition() != partition()


def test_an_audit_row_is_keyed_in_the_audit_partition_never_the_connections() -> None:
    with use_scope(WS):
        row = audit_row({'connection_id': 'refunds'}, 'created', {}, ADMIN, WHEN.isoformat(), 1)
    assert row['pk'] == connections_audit_pk(WS)
    assert str(row['sk']).startswith(f'{LOG_PREFIX}{WHEN.isoformat()}#')


@pytest.fixture
def aws() -> Iterator[tuple[Any, Any, str]]:
    with mock_aws():
        yield connections_aws(TABLE)


@pytest.mark.parametrize('scope', ['default', WS], ids=['deployment', 'workspace'])
def test_a_save_and_a_removal_put_their_audit_rows_in_the_audit_partition(aws: tuple[Any, Any, str],
                                                                           scope: str) -> None:
    table, ssm, key_id = aws
    with use_scope(scope):
        store = ConnectionStore(table, lambda: ssm, '/voc/engineering/', key_id, lambda _connection: [],
                                clock=lambda: WHEN)
        store.save('refunds', parse_request(connection_body()), ADMIN)
        store.remove('refunds', ADMIN)
        audit, connections = audit_partition(), partition()
    rows = table.scan()['Items']
    assert sorted(row['action'] for row in rows if row['pk'] == audit) == ['created', 'removed']
    # the connections' partition keeps the connection's row, and no audit row any more
    assert [row['sk'] for row in rows if row['pk'] == connections] == ['CONNECTION#refunds']
    assert {row['pk'] for row in rows} == {audit, connections}
