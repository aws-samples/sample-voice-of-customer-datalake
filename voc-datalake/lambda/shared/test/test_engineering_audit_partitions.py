"""The engineering audit's partitions (8.00.00, the owner's decision #14; the PR #606 review, engineering-19):
shared/engineering_audit.py ``audited`` and shared/engineering_settings_view.py ``put_audit`` write the deployment's
rows in ``AUDIT#engineering`` and a workspace's in its own ``WS#{ws}#AUDIT#engineering``, both audit partitions the
audit-row guard covers in voc-agents (lib/utils/audit-row-guard.ts), never a settings partition; a workspace's audit
registers nothing (the hard delete keeps it); each row is put only if new."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.engineering_audit import audited
from shared.engineering_scope import use_scope
from shared.engineering_settings_view import DEPLOYMENT_AUDIT_PK, engineering_audit_pk, settings_view
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JDA7K3M9Q2R5T8V0W4X6Y1A1'
WHEN = datetime(2026, 12, 18, 9, 30, tzinfo=UTC)


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('voc-agents-test', boto3.resource('dynamodb', region_name='us-east-1'))


def _partitions(table: Any) -> set[str]:
    return {row['pk'] for row in table.scan()['Items']}


def test_the_audit_partitions_are_the_deployments_and_each_workspaces_own_audit_partition() -> None:
    assert engineering_audit_pk(None) == DEPLOYMENT_AUDIT_PK == 'AUDIT#engineering'
    assert engineering_audit_pk(WorkspaceScope(WS)) == f'WS#{WS}#AUDIT#engineering'


@pytest.mark.parametrize(('scope', 'partition'), [('default', 'AUDIT#engineering'),
                                                  (WS, f'WS#{WS}#AUDIT#engineering')], ids=['deployment', 'workspace'])
def test_an_audited_write_is_recorded_in_its_scopes_audit_partition_alone(table: Any, scope: str,
                                                                        partition: str) -> None:
    with use_scope(scope):
        assert audited(table, 'skill.promote', by='sub-ada', ids={'role': 'fixer', 'version': 3},
                       write=lambda: 'written', clock=lambda: WHEN) == 'written'
    # (no registry row, no settings partition: the audit is listed nowhere and kept for good)
    assert _partitions(table) == {partition}
    [row] = table.scan()['Items']
    assert (row['kind'], row['status'], row['actor'], row['role'], row['version']) == (
        'skill.promote', 'done', 'sub-ada', 'fixer', '3')
    assert row['sk'].startswith(f'{WHEN.isoformat()}#')
    assert ('workspace_id' in row) is (scope == WS)


def test_a_workspaces_audit_row_is_never_replaced(table: Any) -> None:
    view = settings_view(table, WS)
    view.put_audit('kiro_key.store', 'requested', by='sub-ada', at=WHEN, row_id='a1b2c3d4')
    view.put_audit('kiro_key.store', 'requested', by='sub-ada', at=WHEN, row_id='a1b2c3d4')   # (a retry: passes)
    with pytest.raises(ClientError):
        view.put_audit('kiro_key.store', 'requested', by='sub-eve', at=WHEN, row_id='a1b2c3d4')
    [row] = table.scan()['Items']
    assert (row['pk'], row['actor']) == (f'WS#{WS}#AUDIT#engineering', 'sub-ada')
