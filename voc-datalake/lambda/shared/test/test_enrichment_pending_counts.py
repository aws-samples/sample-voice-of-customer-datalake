"""How many reviews wait for their enrichment (8.00.00, G177; shared/enrichment_pending_counts.py), the System
environment's ``pending_enrichment``: the deployment's registry rows and each active workspace's, counted, never the
re-enrich pass's lease, a deleting workspace's or a workspace's name."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from moto import mock_aws

from shared import enrichment_pending_counts
from shared.enrichment_pending import registry_key
from shared.enrichment_pending_counts import pending_counts
from shared.leases import LEASE_SK
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
QUIET = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
GONE = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'


@pytest.fixture
def tables() -> Iterator[dict[str, Any]]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        aggregates = create_pk_sk_table('test-aggregates', resource)
        workspaces = create_pk_sk_table('test-workspaces', resource)
        for ws, status in ((WS, 'active'), (QUIET, 'active'), (GONE, 'deleting')):
            workspaces.put_item(Item={'pk': 'WORKSPACES', 'sk': f'Team#{ws}', 'workspace_id': ws, 'name': 'Team',
                                      'slug': f'team-{ws[-1].lower()}', 'status': status, 'created_at': '2026-12-01'})
        yield {'aggregates': aggregates, 'workspaces': workspaces}


def _pending(table: Any, scope: WorkspaceScope | None, *feedback_ids: str) -> None:
    for feedback_id in feedback_ids:
        table.put_item(Item={**registry_key(scope, feedback_id), 'feedback_id': feedback_id, 'cause': 'NoModelAvailable'})


def test_it_counts_the_deployment_s_and_each_active_workspace_s_rows(tables):
    aggregates = tables['aggregates']
    _pending(aggregates, None, 'a', 'b')
    _pending(aggregates, WorkspaceScope(WS), 'c', 'd', 'e')
    _pending(aggregates, WorkspaceScope(GONE), 'f')  # a deleting workspace: its hard delete sweeps it
    aggregates.put_item(Item={'pk': 'ENRICH_PENDING', 'sk': LEASE_SK, 'token': 't'})  # the pass's lease

    counts = pending_counts(aggregates, tables['workspaces'])

    assert counts == {'total': 5, 'deployment': 2, 'workspaces_with_pending': 1, 'workspaces_truncated': False}
    assert WS not in str(counts)


def test_without_voc_workspaces_it_counts_the_deployment_s_alone(tables):
    _pending(tables['aggregates'], None, 'a')
    _pending(tables['aggregates'], WorkspaceScope(WS), 'b')
    assert pending_counts(tables['aggregates'], None)['total'] == 1


def test_past_its_cap_it_says_so(tables, monkeypatch):
    monkeypatch.setattr(enrichment_pending_counts, 'MAX_WORKSPACES', 1)
    assert pending_counts(tables['aggregates'], tables['workspaces'])['workspaces_truncated'] is True
