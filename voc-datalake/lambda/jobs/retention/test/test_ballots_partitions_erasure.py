"""voc-retention reaches a board's ballots in both partitions while they move (8.00.00, G164;
jobs/retention/board_partitions.py, shared/prioritization_ballots.py): an erasure by email and an erasure by
``ballot_id`` delete the ballot written since 8.00.00 in the ballots' own partition, and the copy written before still in
the board's, until the scope's done marker exists. End to end in moto, as test_board_ballots.py and
test_room_ballot_erasure.py."""
from __future__ import annotations

from typing import Any, Final

import pytest
from boto3.dynamodb.conditions import Key

from jobs.retention import board_partitions, handler
from jobs.retention.test.conftest import erasure_job, erasure_rows
from jobs.retention.test.test_board_ballots import (  # noqa: F401  (pool: a fixture)
    ADDRESS,
    OTHER_ADDRESS,
    ROW_A,
    ROW_B,
    STAMP,
    _account,
    _erase,
    _row,
    pool,
)
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS
from shared.ingest_tables import table_view
from shared.ws_repo import WorkspaceScope

BALLOT_ID: Final = '0123456789abcdef0123456789abcdef'


def _partition(ws: str | None, *, ballots: bool) -> str:
    board = 'PRIORITIZATION_BALLOTS' if ballots else 'PRIORITIZATION'
    return board if ws is None else f'WS#{ws}#{board}'


def _ballot(aws: dict[str, Any], ws: str | None, row_id: str, reviewer: str, *, ballots: bool) -> dict[str, str]:
    key = {'pk': _partition(ws, ballots=ballots), 'sk': f'BALLOT#{row_id}#{reviewer}'}
    aws['aggregates'].put_item(Item={**key, 'row_id': row_id, 'reviewer': reviewer, 'impact': 4,
                                     'notes': 'Ship it', 'updated_at': STAMP})
    return key


def _moved(aws: dict[str, Any], ws: str | None) -> None:
    aws['aggregates'].put_item(Item={'pk': _partition(ws, ballots=True), 'sk': 'MOVED'})


def _exists(aws: dict[str, Any], key: dict[str, str]) -> bool:
    return 'Item' in aws['aggregates'].get_item(Key=key, ConsistentRead=True)


def _ballot_keys(aws: dict[str, Any], ws: str | None, *, ballots: bool) -> list[str]:
    items = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(_partition(ws, ballots=ballots)))['Items']
    return sorted(str(item['sk']) for item in items if str(item['sk']).startswith('BALLOT#'))


class TestAnErasureByEmail:
    def test_the_person_s_ballots_go_from_both_partitions_on_every_board(self, aws, pool, worker_context):  # noqa: F811 (the imported fixture)
        avery, blake = _account(pool, ADDRESS), _account(pool, OTHER_ADDRESS)
        _list_workspace(aws, WS, 'Acme')
        for ws in (None, WS):
            _row(aws, ws, ROW_A)
            _row(aws, ws, ROW_B)
            _ballot(aws, ws, ROW_A, f'user:{avery}', ballots=False)   # written before, not moved yet
            _ballot(aws, ws, ROW_A, f'user:{avery}', ballots=True)    # its copy, a save since the deploy
            _ballot(aws, ws, ROW_B, f'user:{avery}', ballots=True)    # written since
            _ballot(aws, ws, ROW_B, f'user:{blake}', ballots=True)

        assert _erase(aws, worker_context)['status'] == 'completed'

        for ws in (None, WS):
            assert _ballot_keys(aws, ws, ballots=False) == []
            assert _ballot_keys(aws, ws, ballots=True) == [f'BALLOT#{ROW_B}#user:{blake}']
        job, _audit = erasure_rows(aws, JOB_ID)
        assert job['board_ballots_erased'] == 6

    def test_the_rows_and_setup_are_still_walked_once_the_move_is_done(self, aws, pool, worker_context):  # noqa: F811 (the imported fixture)
        """The board's partition holds the rows' acknowledgements and the setup's editor: walked after the marker too."""
        avery = _account(pool, ADDRESS)
        _row(aws, None, ROW_A, lineage_ack={'document_ids': ['doc_1'], 'acknowledged_by': avery,
                                            'acknowledged_at': STAMP})
        _ballot(aws, None, ROW_A, f'user:{avery}', ballots=True)
        _moved(aws, None)

        _erase(aws, worker_context)

        row = aws['aggregates'].get_item(Key={'pk': 'PRIORITIZATION', 'sk': f'ROW#{ROW_A}'})['Item']
        assert 'acknowledged_by' not in row['lineage_ack']
        assert _ballot_keys(aws, None, ballots=True) == []
        assert _exists(aws, {'pk': 'PRIORITIZATION_BALLOTS', 'sk': 'MOVED'}), 'the marker is no ballot'


class TestAnErasureByBallotId:
    def test_the_room_ballot_goes_from_both_partitions_before_the_marker(self, aws, worker_context):
        old = _ballot(aws, None, 'row_a', f'anon:{BALLOT_ID}', ballots=False)
        new = _ballot(aws, None, 'row_a', f'anon:{BALLOT_ID}', ballots=True)

        result = handler.handle_event(erasure_job(aws, JOB_ID, 'ballot_id', BALLOT_ID, legal_basis=BASIS),
                                      worker_context)

        assert result['status'] == 'completed'
        assert (_exists(aws, old), _exists(aws, new)) == (False, False)
        job, _audit = erasure_rows(aws, JOB_ID)
        assert job['board_ballots_erased'] == 2

    def test_once_the_move_is_done_the_walk_starts_in_the_ballots_partition(self, aws):
        _moved(aws, WS)
        scope = WorkspaceScope(WS)
        view = table_view(scope, aws['aggregates'])
        assert board_partitions.start_part(view, scope, {}, 'bad') == {'from': None, 'ballots': True}
        assert board_partitions.start_part(table_view(None, aws['aggregates']), None, {}, 'bad') == {
            'from': None, 'ballots': False}
        # A part already under way is carried as it is, and a part from before 8.00.00 is the board's.
        assert board_partitions.start_part(view, scope, {'from': None, 'ballots': True}, 'bad')['ballots']
        assert board_partitions.board_part({'from': {'pk': 'x', 'sk': 'y'}}, 'bad') == {
            'from': {'pk': 'x', 'sk': 'y'}, 'ballots': False}


class TestTheWalksParts:
    def test_the_board_s_partition_then_the_ballots_own_then_the_end(self):
        board = board_partitions.board_part({}, 'bad')
        assert board_partitions.next_part(board, {'pk': 'a', 'sk': 'b'}) == {'from': {'pk': 'a', 'sk': 'b'},
                                                                              'ballots': False}
        ballots = board_partitions.next_part(board, None)
        assert ballots == {'from': None, 'ballots': True}
        assert ballots is not None
        assert board_partitions.next_part(ballots, None) is None

    @pytest.mark.parametrize('carried', ['not a map', {'ballots': 'yes'}, {'from': 'not a key'}])
    def test_a_part_of_the_wrong_shape_fails_the_job(self, carried):
        with pytest.raises(ValueError, match='a carried'):
            board_partitions.board_part(carried, 'a carried board part is not one')
