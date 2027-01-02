"""shared/prioritization_ballots.py: where a board's ballots are while they move to their own partition (8.00.00,
G164; docs/prioritization.md "Storage")."""
from typing import Any, Final

from shared.prioritization_ballots import (
    ballots_moved,
    ballots_pk,
    board_ballots,
    is_ballot,
    is_moved_marker,
    merged_ballot,
    moved_key,
)
from shared.test.table_doubles import RecordedReads
from shared.ws_repo import WorkspaceScope

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OLD, NEW = 'PRIORITIZATION', 'PRIORITIZATION_BALLOTS'


class _Table(RecordedReads):
    """A table that answers one key: the marker when ``moved``; records each read."""

    def __init__(self, moved: bool) -> None:
        super().__init__()
        self.moved = moved

    def answer(self, key: dict[str, Any]) -> dict[str, Any] | None:
        return {'pk': key['pk']} if self.moved else None


def test_the_ballots_partition_is_its_own_in_each_scope():
    assert ballots_pk(None) == NEW
    assert ballots_pk(WorkspaceScope(WS)) == f'WS#{WS}#{NEW}'
    assert moved_key(WorkspaceScope(WS)) == {'pk': f'WS#{WS}#{NEW}', 'sk': 'MOVED'}


def test_the_marker_is_no_ballot_and_a_ballot_is_one():
    marker = {'pk': NEW, 'sk': 'MOVED'}
    assert is_moved_marker(marker)
    assert not is_ballot(marker)
    assert is_ballot({'sk': 'BALLOT#row-1#user:a'})
    for not_a_ballot in ({'sk': 'ROW#row-1'}, {'sk': 'CONFIG'}, {}):
        assert not is_ballot(not_a_ballot)


def test_the_marker_is_read_strongly_by_its_key():
    table = _Table(moved=True)
    assert ballots_moved(table, None) is True
    assert table.reads == [{'Key': {'pk': NEW, 'sk': 'MOVED'}, 'ConsistentRead': True, 'ProjectionExpression': 'pk'}]
    assert ballots_moved(_Table(moved=False), WorkspaceScope(WS)) is False


def test_a_new_copy_lays_its_fields_over_the_old_one():
    old = {'pk': OLD, 'sk': 'BALLOT#r#user:a', 'impact': 4, 'notes': 'kept', 'updated_at': 'then'}
    new = {'pk': NEW, 'sk': 'BALLOT#r#user:a', 'impact': 1, 'updated_at': 'now'}
    assert merged_ballot(old, new) == {'pk': NEW, 'sk': 'BALLOT#r#user:a', 'impact': 1, 'notes': 'kept',
                                       'updated_at': 'now'}
    assert merged_ballot(old, None) == old
    assert merged_ballot(None, new) == new
    assert merged_ballot(None, None) is None


def test_before_the_marker_every_ballot_counts_once():
    old = [{'pk': OLD, 'sk': 'ROW#r'}, {'pk': OLD, 'sk': 'BALLOT#r#user:a', 'impact': 4, 'notes': 'n'},
           {'pk': OLD, 'sk': 'BALLOT#r#user:b', 'impact': 2}]
    new = [{'pk': NEW, 'sk': 'BALLOT#r#user:a', 'impact': 5}, {'pk': NEW, 'sk': 'BALLOT#r#anon:c', 'impact': 3}]
    found = {item['sk']: item for item in board_ballots(old, new, moved=False)}
    assert sorted(found) == ['BALLOT#r#anon:c', 'BALLOT#r#user:a', 'BALLOT#r#user:b']
    assert found['BALLOT#r#user:a'] == {'pk': NEW, 'sk': 'BALLOT#r#user:a', 'impact': 5, 'notes': 'n'}
    assert found['BALLOT#r#user:b']['pk'] == OLD


def test_after_the_marker_only_the_ballots_partition_counts():
    old = [{'pk': OLD, 'sk': 'BALLOT#r#user:b', 'impact': 2}]
    new = [{'pk': NEW, 'sk': 'MOVED'}, {'pk': NEW, 'sk': 'BALLOT#r#user:a', 'impact': 5}]
    assert board_ballots(old, new, moved=True) == [{'pk': NEW, 'sk': 'BALLOT#r#user:a', 'impact': 5}]
