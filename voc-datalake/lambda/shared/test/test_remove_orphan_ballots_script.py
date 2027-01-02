"""``scripts/projects/remove_orphan_ballots.py``: the prioritization ballots no row describes, removed with a delete
record first (8.00.00; docs/prioritization.md "Orphaned ballots"). Against moto; the script is loaded by path
(``scripts/`` is not a package)."""
import os
from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import patch

import pytest

from shared.test.moto_tables import moto_pk_sk_table, partition_items
from shared.test.repo_paths import repo_root, scoped_script
from shared.ws_repo import WorkspaceScope

_SCRIPT = repo_root() / 'scripts' / 'projects' / 'remove_orphan_ballots.py'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OPERATOR: Final = {'sub': 'ops-role', 'kind': 'operator'}


@pytest.fixture(scope='module')
def script():
    yield from scoped_script('remove_orphan_ballots', _SCRIPT)


@pytest.fixture
def table() -> Iterator[Any]:
    yield from moto_pk_sk_table('test-aggregates')


def _board(table: Any, pk: str) -> None:
    """A board with one row (R1, a ballot on it), a legacy document-keyed ballot and a room vote on a gone row."""
    for sk in ('ROW#r1', 'BALLOT#r1#user:sub-a', 'BALLOT#doc_1#user:sub-b', 'BALLOT#gone#anon:b1', 'CONFIG'):
        table.put_item(Item={'pk': pk, 'sk': sk, 'notes': 'a reviewer\'s words'})


def _sks(table: Any, pk: str) -> set[str]:
    return {item['sk'] for item in partition_items(table, pk)}


def _audit(table: Any) -> list[dict]:
    return partition_items(table, 'AUDIT#delete')


def test_the_dry_run_lists_the_ballots_no_row_describes_and_writes_nothing(script, table):
    _board(table, 'PRIORITIZATION')
    sweep = script.find_orphans(table, None)
    assert (sweep.rows, sweep.ballots) == (1, 3)
    assert sorted(orphan.sk for orphan in sweep.orphans) == ['BALLOT#doc_1#user:sub-b', 'BALLOT#gone#anon:b1']
    assert 'sub-b' not in script.summary(sweep, applied=False)  # never who voted, only the ballot's kind
    assert _audit(table) == []
    assert len(_sks(table, 'PRIORITIZATION')) == 5


def test_apply_records_each_delete_first_then_removes_only_the_orphans(script, table):
    _board(table, 'PRIORITIZATION')
    sweep = script.find_orphans(table, None)
    script.remove_orphans(table, None, sweep, OPERATOR)

    assert (sweep.deleted, sweep.kept) == (2, 0)
    assert _sks(table, 'PRIORITIZATION') == {'ROW#r1', 'BALLOT#r1#user:sub-a', 'CONFIG'}
    records = sorted(_audit(table), key=lambda row: row['sk'])
    assert [row['sk'] for row in records] == ['prioritization_ballot#doc_1#user:sub-b',
                                             'prioritization_ballot#gone#anon:b1']
    assert records[0]['target'] == {'row_id': 'doc_1', 'reviewer': 'user:sub-b'}
    assert records[0]['actor'] == OPERATOR
    assert 'notes' not in records[0]
    again = script.find_orphans(table, None)
    assert again.orphans == []


def test_no_ballot_goes_without_its_record(script, table):
    """The record is written before the delete and a failed record stops the run: nothing deleted unrecorded."""
    _board(table, 'PRIORITIZATION')
    sweep = script.find_orphans(table, None)
    with patch.object(script, 'record_delete_once', side_effect=RuntimeError('no audit')), \
            pytest.raises(RuntimeError):
        script.remove_orphans(table, None, sweep, OPERATOR)
    assert len(_sks(table, 'PRIORITIZATION')) == 5


def test_a_row_made_meanwhile_keeps_its_ballot(script, table):
    _board(table, 'PRIORITIZATION')
    sweep = script.find_orphans(table, None)
    table.put_item(Item={'pk': 'PRIORITIZATION', 'sk': 'ROW#doc_1'})
    script.remove_orphans(table, None, sweep, OPERATOR)
    assert (sweep.deleted, sweep.kept) == (1, 1)
    assert 'BALLOT#doc_1#user:sub-b' in _sks(table, 'PRIORITIZATION')


def test_a_workspaces_board_is_swept_alone_and_its_records_name_it(script, table):
    workspace_pk = f'WS#{WS}#PRIORITIZATION'
    _board(table, 'PRIORITIZATION')
    _board(table, workspace_pk)
    scope = WorkspaceScope(WS)
    sweep = script.find_orphans(table, scope)
    script.remove_orphans(table, scope, sweep, OPERATOR)

    assert _sks(table, workspace_pk) == {'ROW#r1', 'BALLOT#r1#user:sub-a', 'CONFIG'}
    assert len(_sks(table, 'PRIORITIZATION')) == 5  # the deployment's board is untouched
    records = _audit(table)
    assert {row['sk'] for row in records} == {f'prioritization_ballot#{WS}#doc_1#user:sub-b',
                                             f'prioritization_ballot#{WS}#gone#anon:b1'}
    assert all(row['target']['workspace'] == WS for row in records)


def test_an_orphan_in_the_ballots_own_partition_is_found_and_removed_there(script, table):
    """(8.00.00, G164) A ballot written since goes to the ballots' own partition: an orphan there is found and removed
    there, beside the board's own until the move's marker; the rows stay in the board's partition."""
    _board(table, 'PRIORITIZATION')
    for sk in ('BALLOT#r1#user:sub-c', 'BALLOT#gone2#user:sub-d'):
        table.put_item(Item={'pk': 'PRIORITIZATION_BALLOTS', 'sk': sk})
    sweep = script.find_orphans(table, None)
    assert sorted((orphan.pk, orphan.sk) for orphan in sweep.orphans) == [
        ('PRIORITIZATION', 'BALLOT#doc_1#user:sub-b'), ('PRIORITIZATION', 'BALLOT#gone#anon:b1'),
        ('PRIORITIZATION_BALLOTS', 'BALLOT#gone2#user:sub-d')]
    script.remove_orphans(table, None, sweep, OPERATOR)
    assert _sks(table, 'PRIORITIZATION_BALLOTS') == {'BALLOT#r1#user:sub-c'}


def test_once_the_move_is_done_the_board_s_partition_holds_no_ballot_it_reads(script, table):
    _board(table, 'PRIORITIZATION')
    table.put_item(Item={'pk': 'PRIORITIZATION_BALLOTS', 'sk': 'MOVED'})
    sweep = script.find_orphans(table, None)
    assert (sweep.rows, sweep.ballots, sweep.orphans) == (1, 0, [])


#: The command lines both ballot scripts refuse before any read (test_move_ballots_script.py adds its own).
REFUSED_ARGVS: list[list[str]] = [
    ['--apply'], ['--apply', '--operator', 'a@example.com'], ['--workspace', 'ws/x'],
    # (tooling-03) a workspace's deletes need voc-workspaces, for their records' copy
    ['--workspace', WS, '--apply', '--operator', 'ops-role']]


def assert_refused_before_any_read(script: Any, argv: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """``argv`` stops the script with exit code 2 (no voc-workspaces named by the environment either)."""
    monkeypatch.delenv('WORKSPACES_TABLE', raising=False)
    with pytest.raises(SystemExit) as stopped:
        script.main(argv)
    assert stopped.value.code == 2


@pytest.mark.parametrize('argv', REFUSED_ARGVS)
def test_the_command_line_refuses_before_any_read(script, argv, monkeypatch):
    assert_refused_before_any_read(script, argv, monkeypatch)


def test_a_named_voc_workspaces_is_where_a_workspaces_records_are_copied(script, monkeypatch):
    """(tooling-03) ``--workspaces-table`` names the table the delete records' workspace copy writes to
    (lambda/shared/delete_audit.py reads WORKSPACES_TABLE), so the board's records reach its own audit."""
    monkeypatch.delenv('WORKSPACES_TABLE', raising=False)
    parser = script.ballots_cli.parser('x', apply_help='y')
    parser.add_argument('--workspace')
    args = parser.parse_args(['--workspace', WS, '--apply', '--operator', 'ops-role', '--workspaces-table', 'voc-ws'])
    workspace, actor = script.ballots_cli.board_and_actor(parser, args)
    assert (workspace, actor) == (WorkspaceScope(WS), OPERATOR)
    assert os.environ['WORKSPACES_TABLE'] == 'voc-ws'
