"""shared/agents_on.py (W1, 7.617.00): the registry of workspaces with an agent on, the heartbeat's walk."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from moto import mock_aws

from shared import agents_on
from shared.test.moto_tables import create_pk_sk_table

A = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
B = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB'
C = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PC'


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('agents')


def test_a_marked_workspace_is_listed_once_with_its_latest_since(table):
    agents_on.mark_on(table, B, '2026-12-19T10:00:00+00:00')
    agents_on.mark_on(table, A, '2026-12-19T10:00:00+00:00')
    agents_on.mark_on(table, A, '2026-12-19T11:00:00+00:00')
    assert agents_on.listed(table) == ([(A, '2026-12-19T11:00:00+00:00'), (B, '2026-12-19T10:00:00+00:00')], None)


def test_a_row_naming_no_workspace_or_another_than_its_key_is_left_out(table):
    table.put_item(Item={**agents_on.registry_key(A), 'workspace_id': 'not-a-workspace', 'since': 's'})
    table.put_item(Item={**agents_on.registry_key(B), 'workspace_id': C, 'since': 's'})
    assert agents_on.listed(table) == ([], None)


def test_the_walk_starts_where_the_last_tick_stopped_and_wraps_round(table):
    for ws in (A, B, C):
        agents_on.mark_on(table, ws, 's')
    agents_on.save_cursor(table, B)
    rows, cursor = agents_on.listed(table)
    assert [ws for ws, _since in agents_on.walk_order(rows, cursor)] == [B, C, A]
    agents_on.save_cursor(table, None)
    assert agents_on.listed(table)[1] is None


def test_a_cursor_whose_workspace_left_starts_at_the_next_one():
    rows = [(A, 's'), (C, 's')]
    assert [ws for ws, _since in agents_on.walk_order(rows, B)] == [C, A]
    assert [ws for ws, _since in agents_on.walk_order(rows, 'ws_ZZZZZZZZZZZZZZZZZZZZZZZZZZ')] == [A, C]


def test_a_row_rests_only_while_it_holds_the_since_the_tick_read_and_an_enable_wakes_it(table):
    agents_on.mark_on(table, A, 'first')
    agents_on.mark_on(table, A, 'again')   # an enable after the tick read 'first'
    assert agents_on.rest_if_unchanged(table, A, 'first', 'now') is False
    assert agents_on.listed(table)[0] == [(A, 'again')]
    assert agents_on.rest_if_unchanged(table, A, 'again', 'now') is True
    assert agents_on.listed(table)[0] == []
    agents_on.mark_on(table, A, 'later')
    assert agents_on.listed(table)[0] == [(A, 'later')]


def test_the_heartbeats_calls_never_delete_a_row(table):
    """No memory or agents role may delete (lib/stacks/memory-agents-stack.test.ts): a rest and a cleared cursor are
    updates, so the rows stay for the workspace's hard delete (``release``, its job's alone)."""
    agents_on.mark_on(table, A, 's')
    agents_on.save_cursor(table, A)
    agents_on.rest_if_unchanged(table, A, 's', 'now')
    agents_on.save_cursor(table, None)
    assert len(table.scan()['Items']) == 2


def test_a_hard_delete_releases_its_own_workspaces_row_only(table):
    """W6 (7.617.00, jobs/workspace_delete's ``agents_on`` entry): the row goes only while it names that workspace."""
    agents_on.mark_on(table, A, 's')
    agents_on.mark_on(table, B, 's')
    table.put_item(Item={**agents_on.registry_key(C), 'workspace_id': B, 'since': 's'})   # (a row naming another)
    assert (agents_on.release(table, A), agents_on.release(table, A), agents_on.release(table, C)) == (True, False, False)
    assert sorted(item['sk'] for item in table.scan()['Items']) == [f'WS#{B}', f'WS#{C}']
