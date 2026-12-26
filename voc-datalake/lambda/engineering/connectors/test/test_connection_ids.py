"""A connection's id beside the workspace segment of the engineering parameters (8.00.00, W7d): ``ws`` is the segment
every workspace's credentials hang from (shared/engineering_parameters.py ``RESERVED_CONNECTION_IDS``), so a new
connection may not take it (a 400 naming why), a repository named ``ws`` gets ``ws-2``, and a connection stored as
``ws`` before stays removable."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from moto import mock_aws

from engineering.connectors.connections import ConnectionRefused, check_new_connection_id, parse_request
from engineering.connectors.github_apps import connection_id_for
from engineering.connectors.test import test_connections as base
from engineering.connectors.test.connections_aws import connections_aws


@pytest.fixture
def env() -> Iterator[base.Env]:
    with mock_aws():
        yield base.Env(*connections_aws(base.TABLE))


def test_a_new_connection_named_ws_is_refused_with_why_and_nothing_is_stored(env: base.Env) -> None:
    with pytest.raises(ConnectionRefused, match='"ws" is reserved') as refused:
        env.store().save('ws', parse_request(base.body()), base.ADMIN)

    assert (refused.value.kind, env.store().list(), env.ssm.describe_parameters()['Parameters']) == ('invalid', [], [])


@pytest.mark.parametrize(('connection_id', 'allowed'), [('ws', False), ('ws-2', True), ('wss', True), ('w', True)])
def test_only_the_segments_own_name_is_reserved(connection_id: str, allowed: bool) -> None:
    outcome: Any
    try:
        outcome = check_new_connection_id(connection_id)
    except ConnectionRefused as refused:
        outcome = refused.kind
    assert outcome == (connection_id if allowed else 'invalid')


def test_a_repository_named_ws_gets_the_next_free_id() -> None:
    assert (connection_id_for('example-org/ws', set()), connection_id_for('example-org/ws', {'ws-2'})) == ('ws-2', 'ws-3')


def test_a_connection_stored_as_ws_before_the_rule_is_still_updated_and_removed(env: base.Env) -> None:
    env.store().save('refunds', parse_request(base.body()), base.ADMIN)
    stored = env.table.get_item(Key={'pk': 'CONNECTIONS#default', 'sk': 'CONNECTION#refunds'})['Item']
    env.table.put_item(Item={**stored, 'sk': 'CONNECTION#ws', 'connection_id': 'ws'})   # (as an earlier release kept it)

    _, created = env.store().save('ws', parse_request(base.body()), base.ADMIN)
    env.store().remove('ws', base.ADMIN)

    assert (created, [one['connection_id'] for one in env.store().list()]) == (False, ['refunds'])
