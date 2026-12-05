"""``route_inbox`` (E2 on E1's redesigned claim): the claim is read in voc-aggregates, the workspace's status in
voc-workspaces, as a room vote's route. No claim: None (the deployment's mail); a claim naming no workspace id, or a
workspace that is not active: ``Unroutable`` (decided for no one)."""
from __future__ import annotations

from typing import Final
from unittest.mock import MagicMock

import pytest

from shared.workspace_routing import Unroutable, route_inbox

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


def _table(item: dict | None) -> MagicMock:
    table = MagicMock()
    table.get_item.return_value = {'Item': item} if item is not None else {}
    return table


def test_an_active_workspaces_claim_routes_to_it_reading_the_claim_in_the_aggregates():
    aggregates = _table({'pk': 'EMAIL_INBOX#acme', 'sk': 'META', 'workspace_id': WS})
    workspaces = _table({'pk': f'WS#{WS}', 'sk': 'META', 'status': 'active'})
    routed = route_inbox(aggregates, 'acme', workspaces)
    assert routed is not None
    assert routed.ws == WS
    assert aggregates.get_item.call_args.kwargs['Key'] == {'pk': 'EMAIL_INBOX#acme', 'sk': 'META'}
    assert workspaces.get_item.call_args.kwargs['Key'] == {'pk': f'WS#{WS}', 'sk': 'META'}


def test_no_claim_is_the_deployments_and_reads_no_status():
    workspaces = _table(None)
    assert route_inbox(_table(None), 'acme', workspaces) is None
    workspaces.get_item.assert_not_called()


@pytest.mark.parametrize(('claimed', 'status'), [('not-a-workspace', 'active'), (WS, 'deleting'), (WS, None)],
                         ids=['not-a-workspace-id', 'not-active', 'deleted'])
def test_a_claim_that_routes_nowhere_is_unroutable(claimed: str, status: str | None):
    # (deleted: its claim stays, by E1's design, but its META is gone)
    aggregates = _table({'pk': 'EMAIL_INBOX#acme', 'sk': 'META', 'workspace_id': claimed})
    meta = None if status is None else {'pk': f'WS#{WS}', 'sk': 'META', 'status': status}
    with pytest.raises(Unroutable):
        route_inbox(aggregates, 'acme', _table(meta))
