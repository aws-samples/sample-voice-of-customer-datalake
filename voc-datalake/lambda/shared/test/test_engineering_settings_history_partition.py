"""(8.00.00, stream A3) The engineering settings' history rows in audit partitions of their own.

A change of the hard cap, a role's model or the setup guide wrote its create-only history row (``LOG#<at>#<n>``) in
the setting's partition, beside the rows it changes, so the audit-row guard could not cover it (TENETS.md D4). Since
8.00.00 it goes to ``AUDIT#engineering#settings#{which}`` (a workspace's ``WS#{ws}#AUDIT#engineering#settings#{which}``),
in the save's transaction, and nothing of the history stays in the setting's partition."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

from engineering.board.test.table import TABLE, create_table
from engineering.settings import save_hard_cap, save_role_model
from shared.agents_engineering_setup_routes import save_setup
from shared.engineering_settings_rows import history_partition, setting_partition
from shared.ws_repo import WorkspaceScope, engineering_settings_history_pk

WS = 'ws_01JDA7K3M9Q2R5T8V0W4X6Y1A3'
AT = datetime(2026, 12, 4, 15, tzinfo=UTC)


@pytest.fixture
def table() -> Iterator[Any]:
    """A pk/sk table (moto), as voc-agents is, through the resource the API and the runtime use (as test_settings.py)."""
    with mock_aws():
        create_table()
        yield boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)


def _logs(table: Any, partition: str) -> list[dict[str, Any]]:
    return table.query(KeyConditionExpression=Key('pk').eq(partition) & Key('sk').begins_with('LOG#'))['Items']


def test_the_history_partitions_of_each_scope() -> None:
    assert history_partition('engineering', None) == 'AUDIT#engineering#settings#engineering'
    assert history_partition('engineering_setup', None) == 'AUDIT#engineering#settings#engineering_setup'
    scope = WorkspaceScope(WS)
    assert history_partition('engineering', scope) == engineering_settings_history_pk(scope, 'engineering') == (
        f'WS#{WS}#AUDIT#engineering#settings#engineering')
    for which in ('categories', ''):
        with pytest.raises(ValueError, match='engineering settings'):
            history_partition(which, None)
        with pytest.raises(ValueError, match='engineering settings'):
            engineering_settings_history_pk(scope, which)


@pytest.mark.parametrize('scope', [None, WorkspaceScope(WS)], ids=['deployment', 'workspace'])
def test_every_save_writes_its_history_in_the_settings_audit_partition_only(table: Any,
                                                                            scope: WorkspaceScope | None) -> None:
    save_hard_cap(table, on=True, by='alice', by_sub='sub-admin', at=AT, workspace=scope)
    save_role_model(table, role='hunter', choice='opus', by='alice', by_sub='sub-admin', at=AT, workspace=scope)
    save_setup(table, revision=0, steps={'triage': 'done'}, intro='started', by='alice', by_sub='sub-admin', at=AT,
               workspace=scope)
    # (R3A) audit rows no erasure can rewrite: who by their sub alone, never the username the setting rows show
    cap = _logs(table, history_partition('engineering', scope))
    assert sorted(('hard_cap' in row, 'role_model' in row, row['by']) for row in cap) == [
        (False, True, 'sub-admin'), (True, False, 'sub-admin')]
    [setup] = _logs(table, history_partition('engineering_setup', scope))
    assert (setup['revision'], setup['steps'], setup['by']) == (1, {'triage': 'done'}, 'sub-admin')
    assert 'alice' not in repr([*cap, setup])
    for which in ('engineering', 'engineering_setup'):
        assert _logs(table, setting_partition(which, scope)) == []
