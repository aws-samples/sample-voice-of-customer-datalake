"""``scripts/projects/move_ballots.py``: each prioritization ballot written before 8.00.00 copied into the ballots' own
partition, the copy read back, the old one's removal recorded first and the old one removed only if unchanged, then
the board marked moved (8.00.00, G164; docs/prioritization.md "Storage"). Against moto; the script is loaded by path
(``scripts/`` is not a package)."""
from collections.abc import Iterator
from decimal import Decimal
from typing import Any, Final
from unittest.mock import patch

import pytest

from shared.test.moto_tables import moto_pk_sk_table, partition_items
from shared.test.repo_paths import repo_root, scoped_script
from shared.ws_repo import WorkspaceScope

_SCRIPT = repo_root() / 'scripts' / 'projects' / 'move_ballots.py'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OPERATOR: Final = {'sub': 'ops-role', 'kind': 'operator'}
OLD, NEW = 'PRIORITIZATION', 'PRIORITIZATION_BALLOTS'
ALICE: Final = 'BALLOT#r1#user:sub-a'
#: The orphan room ballot: the first old ballot in key order, so the first one a run moves.
GONE: Final = 'BALLOT#gone#anon:b1'


@pytest.fixture(scope='module')
def script():
    yield from scoped_script('move_ballots', _SCRIPT)


@pytest.fixture
def table() -> Iterator[Any]:
    yield from moto_pk_sk_table('test-aggregates')


def _board(table: Any, pk: str = OLD) -> None:
    """A board with one row, two ballots on it written before 8.00.00, its setup and an orphan room ballot."""
    table.put_item(Item={'pk': pk, 'sk': 'ROW#r1', 'row_id': 'r1', 'ballot_writes': 2})
    table.put_item(Item={'pk': pk, 'sk': 'CONFIG', 'config_version': 1})
    for sk, impact in ((ALICE, 4), ('BALLOT#r1#user:sub-b', 2), (GONE, 3)):
        table.put_item(Item={'pk': pk, 'sk': sk, 'row_id': sk.split('#')[1], 'impact': impact,
                             'notes': 'a reviewer\'s words', 'updated_at': '2026-11-01T10:00:00+00:00'})


def _items(table: Any, pk: str) -> dict[str, dict]:
    return {item['sk']: item for item in partition_items(table, pk)}


def _audit(table: Any) -> list[dict]:
    return partition_items(table, 'AUDIT#delete')


def test_the_dry_run_counts_the_old_ballots_and_writes_nothing(script, table):
    _board(table)
    move = script.move_board(table, None, None)
    assert (move.ballots, move.with_copy, move.removed, move.marked) == (3, 0, 0, False)
    assert _items(table, NEW) == {}
    assert _audit(table) == []
    assert 'sub-a' not in script.summary([move], applied=False)


def test_apply_copies_verifies_records_then_removes_and_marks_the_board(script, table):
    _board(table)
    before = _items(table, OLD)

    move = script.move_board(table, None, OPERATOR)

    assert (move.copied, move.removed, move.changed, move.mismatched, move.marked) == (3, 3, 0, 0, True)
    old = _items(table, OLD)
    assert sorted(old) == ['CONFIG', 'ROW#r1'], 'only the ballots left the board'
    new = _items(table, NEW)
    assert new[ALICE] == {**before[ALICE], 'pk': NEW}
    assert new['MOVED']['moved_by'] == OPERATOR
    # The copy moved its row's fence (a row delete that listed the ballots before it is cancelled); the orphan, whose
    # row is gone, was copied alone.
    assert old['ROW#r1']['ballot_writes'] == Decimal(4)
    records = {row['sk']: row for row in _audit(table)}
    assert sorted(records) == ['prioritization_ballot#moved#gone#anon:b1', 'prioritization_ballot#moved#r1#user:sub-a',
                               'prioritization_ballot#moved#r1#user:sub-b']
    record = records['prioritization_ballot#moved#r1#user:sub-a']
    assert record['reason'] == 'moved: copy verified'
    assert record['target'] == {'row_id': 'r1', 'reviewer': 'user:sub-a', 'moved_to': NEW}
    assert record['actor'] == OPERATOR
    assert {'notes', 'impact'}.isdisjoint(record)


def test_a_save_already_in_the_new_partition_is_kept_over_the_old_fields(script, table):
    _board(table)
    table.put_item(Item={'pk': NEW, 'sk': ALICE, 'row_id': 'r1', 'impact': 1,
                         'updated_at': '2026-12-28T09:00:00+00:00'})

    move = script.move_board(table, None, OPERATOR)

    assert move.with_copy == 1
    copy = _items(table, NEW)[ALICE]
    assert (copy['impact'], copy['notes'], copy['updated_at']) == (Decimal(1), 'a reviewer\'s words',
                                                                    '2026-12-28T09:00:00+00:00')


def test_a_run_stopped_after_its_copy_is_finished_by_the_next_without_a_second_record(script, table):
    _board(table)
    with patch.object(script, 'record_delete_once', side_effect=RuntimeError('stopped')), \
            pytest.raises(RuntimeError):
        script.move_board(table, None, OPERATOR)
    assert GONE in _items(table, NEW), 'the first copy landed'
    assert GONE in _items(table, OLD), 'nothing removed without its record'

    move = script.move_board(table, None, OPERATOR)

    assert (move.removed, move.marked) == (3, True)
    assert move.copied == 2, 'the copy already verified is not written again'
    assert len(_audit(table)) == 3
    again = script.move_board(table, None, OPERATOR)
    assert again.already_moved is True


def test_a_ballot_changed_before_its_delete_is_kept_and_the_board_is_not_marked(script, table):
    _board(table)
    real = script.record_delete_once

    def changed_meanwhile(*args: Any, **kwargs: Any) -> bool:
        if kwargs['record_id'] == 'moved#r1#user:sub-a':   # a save lands on alice's old ballot after its read
            table.update_item(Key={'pk': OLD, 'sk': ALICE}, UpdateExpression='SET #u = :u',
                              ExpressionAttributeNames={'#u': 'updated_at'}, ExpressionAttributeValues={':u': 'later'})
        return real(*args, **kwargs)

    with patch.object(script, 'record_delete_once', side_effect=changed_meanwhile):
        move = script.move_board(table, None, OPERATOR)

    assert (move.removed, move.changed, move.marked) == (2, 1, False)
    assert _items(table, OLD)[ALICE]['updated_at'] == 'later', 'kept as it now is'
    assert 'MOVED' not in _items(table, NEW)


def test_a_workspaces_board_is_moved_alone_and_its_records_name_it(script, table):
    _board(table)
    _board(table, f'WS#{WS}#{OLD}')

    move = script.move_board(table, WorkspaceScope(WS), OPERATOR)

    assert move.marked is True
    assert sorted(_items(table, f'WS#{WS}#{OLD}')) == ['CONFIG', 'ROW#r1']
    assert ALICE in _items(table, f'WS#{WS}#{NEW}')
    assert len([sk for sk in _items(table, OLD) if sk.startswith('BALLOT#')]) == 3, 'the deployment\'s untouched'
    assert all(row['target']['workspace'] == WS for row in _audit(table))
    assert all(row['sk'].startswith(f'prioritization_ballot#{WS}#moved#') for row in _audit(table))


@pytest.mark.parametrize('argv', [['--apply'], ['--apply', '--operator', 'a@example.com'], ['--workspace', 'ws/x'],
                                  ['--all'], ['--all', '--workspace', WS, '--workspaces-table', 't'],
                                  # (tooling-03) a workspace's deletes need voc-workspaces, for their records' copy
                                  ['--workspace', WS, '--apply', '--operator', 'ops-role']])
def test_the_command_line_refuses_before_any_read(script, argv, monkeypatch):
    monkeypatch.delenv('WORKSPACES_TABLE', raising=False)
    with pytest.raises(SystemExit) as stopped:
        script.main(argv)
    assert stopped.value.code == 2
