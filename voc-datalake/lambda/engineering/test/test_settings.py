"""The administrators' hard cap (engineering/settings.py): off until saved, a change and its history row."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import boto3
import pytest

from engineering.board.test.table import TABLE, engineering_table
from engineering.settings import HardCap, read_hard_cap, save_hard_cap

AT = datetime(2026, 11, 13, 9, 0, tzinfo=UTC)


@pytest.fixture
def table() -> Iterator[Any]:
    """A pk/sk table (moto), as voc-agents is, through the resource the API and the runtime use."""
    with engineering_table():
        yield boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)


def test_the_hard_cap_is_off_until_an_administrator_turns_it_on(table: Any) -> None:
    assert read_hard_cap(table) == HardCap()
    saved = save_hard_cap(table, on=True, by='admin-1', by_sub='sub-admin', at=AT, workspace=None)
    assert read_hard_cap(table) == saved == HardCap(on=True, updated_at=AT.isoformat(), updated_by='admin-1')
    assert saved.view() == {'hard_cap': True, 'updated_at': AT.isoformat(), 'updated_by': 'admin-1'}


def test_each_change_keeps_its_history_row_naming_who_by_their_sub_alone(table: Any) -> None:
    save_hard_cap(table, on=True, by='admin-1', by_sub='sub-1', at=AT, workspace=None)
    # (the same second, no name: still its own row)
    save_hard_cap(table, on=False, by='', by_sub='sub-2', at=AT, workspace=None)
    rows = table.query(KeyConditionExpression='pk = :pk AND begins_with(sk, :log)',
                       ExpressionAttributeValues={':pk': 'AUDIT#engineering#settings#engineering', ':log': 'LOG#'})['Items']
    # (R3A) an audit row no erasure can rewrite: the sub, never the username (which can be an address)
    assert sorted((row['hard_cap'], row['by']) for row in rows) == [(False, 'sub-2'), (True, 'sub-1')]
    assert all(set(row) == {'pk', 'sk', 'hard_cap', 'by', 'at'} for row in rows)
    assert read_hard_cap(table).on is False
    assert read_hard_cap(table).updated_by == 'unknown'   # (the setting row keeps the name it shows)


def test_a_history_row_refuses_a_person_named_any_other_way() -> None:
    from shared.engineering_settings_rows import history_put
    for named in ('by', 'username', 'by_name', 'updated_by', 'email'):
        with pytest.raises(ValueError, match='sub alone'):
            history_put('engineering', None, AT.isoformat(), {'hard_cap': True, named: 'dana@example.com'},
                        by_sub='sub-1')
    assert 'by' not in history_put('engineering', None, AT.isoformat(), {'hard_cap': True}, by_sub='')['Put']['Item']
