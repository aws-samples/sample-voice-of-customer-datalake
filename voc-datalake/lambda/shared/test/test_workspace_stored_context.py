"""shared/workspace.py ``stored_context`` and shared/request_workspace.py ``current_context`` (3h-S9): the context a
person acts in a workspace with when no request names it (an MCP credential's pin that lives in another workspace),
from the stored ``MEMBER#`` row and an active ``META``, read strongly consistent, on a moto voc-workspaces."""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import MagicMock

import pytest
from moto import mock_aws

from shared import request_workspace
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace import WorkspaceContext, membership_of, stored_context
from shared.workspace_ids import ACTIVE, ws_key

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
MEMBER = 'sub-member'
STRANGER = 'sub-stranger'


@pytest.fixture
def table() -> Iterator[MagicMock]:
    with mock_aws():
        workspaces = create_pk_sk_table('voc-workspaces-stored-context-test')
        workspaces.put_item(Item={'pk': ws_key(WS), 'sk': 'META', 'status': ACTIVE, 'name': 'Team', 'slug': 'team'})
        workspaces.put_item(Item={'pk': ws_key(WS), 'sk': f'MEMBER#{MEMBER}', 'role': 'viewer',
                                  'email': 'member@example.com'})
        yield MagicMock(wraps=workspaces)


def test_a_member_of_an_active_workspace_gets_their_stored_role(table):
    context = stored_context(table, WS, MEMBER)
    assert context == WorkspaceContext(ws=WS, role='viewer', name='', slug='', platform_admin=False, sub=MEMBER)
    assert context is not None
    # Whose membership it is goes on to the gate (membership_of), so the gate sees the person, never no one.
    assert (membership_of(context).subject, membership_of(context).role) == (MEMBER, 'viewer')
    # Both reads strongly consistent, the member row first; nothing of the row beyond its role.
    calls = table.get_item.call_args_list
    assert [call.kwargs['Key']['sk'] for call in calls] == [f'MEMBER#{MEMBER}', 'META']
    assert all(call.kwargs['ConsistentRead'] is True for call in calls)
    assert 'email' not in str(calls[0].kwargs['ExpressionAttributeNames'])


def test_a_non_member_gets_none_and_the_workspace_is_not_read(table):
    assert stored_context(table, WS, STRANGER) is None
    assert [call.kwargs['Key']['sk'] for call in table.get_item.call_args_list] == [f'MEMBER#{STRANGER}']


@pytest.mark.parametrize('status', ['deleting', 'migrating'])
def test_a_member_of_a_workspace_that_is_not_active_gets_none(table, status):
    table.put_item(Item={'pk': ws_key(WS), 'sk': 'META', 'status': status})
    assert stored_context(table, WS, MEMBER) is None


def test_current_context_reads_the_configured_workspaces_table(table, monkeypatch):
    monkeypatch.setattr(request_workspace, '_workspaces_table', lambda: table)
    assert request_workspace.current_context(WS, MEMBER) == stored_context(table, WS, MEMBER)
    assert request_workspace.current_context(WS, STRANGER) is None
