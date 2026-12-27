"""The ballots' own partition (8.01.00, G164; docs/prioritization.md "Storage"): every ballot is written to
``PRIORITIZATION_BALLOTS``, and the board's read and a row's delete reach the board's partition too until the move's
done marker exists (shared/prioritization_ballots.py). Against the ballot suite's fake, which filters by partition and
enforces conditions (test_projects_prioritization_ballots.py ``FakeAggregatesTable``)."""
from test_ballots_handler import BALLOTS_PK, OPEN_SESSION_ID, PRIORITIZATION_PK, open_session
from test_ballots_handler import FakeAggregatesTable as RoomTable
from test_ballots_handler import _submit as _submit_room_ballot
from test_projects_prioritization_ballots import (
    AXES,
    BALLOTS_PARTITION,
    PARTITION,
    FakeAggregatesTable,
    _delete_row,
    _get_scores,
    _patch_scores,
)

ALICE, BOB = 'BALLOT#row-1#user:alice', 'BALLOT#row-1#user:bob'


def _ballot(table: FakeAggregatesTable, partition: str, sort_key: str, **fields) -> None:
    """A stored ballot of ``sort_key`` in ``partition``, with its stamps and ``fields``."""
    row_id, reviewer = sort_key.removeprefix('BALLOT#').rsplit('#', 1)
    table.items[(partition, sort_key)] = {'pk': partition, 'sk': sort_key, 'row_id': row_id, 'reviewer': reviewer,
                                          **fields}


def _old_ballot(table: FakeAggregatesTable, sort_key: str, **fields) -> None:
    """A ballot written before 8.01.00, scored on every axis: in the board's partition, beside the rows."""
    _ballot(table, PARTITION, sort_key, **AXES, **fields)


def _new_ballot(table: FakeAggregatesTable, sort_key: str, **fields) -> None:
    """A ballot written since 8.01.00: in the ballots' own partition."""
    _ballot(table, BALLOTS_PARTITION, sort_key, **fields)


def _moved(table: FakeAggregatesTable) -> FakeAggregatesTable:
    table.items[(BALLOTS_PARTITION, 'MOVED')] = {'pk': BALLOTS_PARTITION, 'sk': 'MOVED'}
    return table


def _board(*row_ids: str) -> FakeAggregatesTable:
    return FakeAggregatesTable().seed_rows(*row_ids, project_id='p1', is_default=False)


class TestTheWriteGoesToTheBallotsOwnPartition:
    def test_a_save_lands_in_the_ballots_partition_and_never_beside_the_rows(self, api_gateway_event,
                                                                             lambda_context):
        table = _board('row-1')

        status, _ = _patch_scores(table, api_gateway_event, lambda_context, {'row-1': AXES}, subject='alice',
                                  seed_rows=False)

        assert status == 200
        assert (BALLOTS_PARTITION, ALICE) in table.items
        assert (PARTITION, ALICE) not in table.items
        # The row's freeze mark and fence stay on the row, in the board's partition.
        assert table.items[(PARTITION, 'ROW#row-1')]['ballot_writes'] == 1

    def test_a_partial_save_over_an_older_ballot_reads_as_the_save_in_place(self, api_gateway_event,
                                                                          lambda_context):
        """The save assigns only what it carries; the read lays it over the ballot written before."""
        table = _board('row-1')
        _old_ballot(table, ALICE, notes='kept')

        _patch_scores(table, api_gateway_event, lambda_context, {'row-1': {'impact': 1}}, subject='alice',
                      seed_rows=False)
        _, body = _get_scores(table, api_gateway_event, lambda_context, subject='alice')

        assert table.items[(PARTITION, ALICE)]['impact'] == AXES['impact'], 'the old ballot is not written'
        assert body['scores']['row-1']['impact'] == 1
        assert body['scores']['row-1']['strategic_fit'] == AXES['strategic_fit']
        assert body['scores']['row-1']['notes'] == 'kept'
        assert body['aggregates']['row-1']['reviewer_count'] == 1


class TestTheReadReachesBothPartitionsUntilTheMarker:
    def test_before_the_marker_an_old_ballot_counts_beside_a_new_one(self, api_gateway_event, lambda_context):
        table = _board('row-1')
        _old_ballot(table, BOB)
        _new_ballot(table, ALICE, **AXES)

        _, body = _get_scores(table, api_gateway_event, lambda_context, subject='alice')

        assert body['aggregates']['row-1']['reviewer_count'] == 2

    def test_a_ballot_in_both_partitions_is_one_ballot(self, api_gateway_event, lambda_context):
        table = _board('row-1')
        _old_ballot(table, ALICE)
        _new_ballot(table, ALICE, **AXES)

        _, body = _get_scores(table, api_gateway_event, lambda_context, subject='alice')

        assert body['aggregates']['row-1']['reviewer_count'] == 1

    def test_after_the_marker_only_the_ballots_partition_counts(self, api_gateway_event, lambda_context):
        table = _moved(_board('row-1'))
        _old_ballot(table, BOB)
        _new_ballot(table, ALICE, **AXES)

        _, body = _get_scores(table, api_gateway_event, lambda_context, subject='alice')

        assert body['aggregates']['row-1']['reviewer_count'] == 1
        assert 'MOVED' not in body['rows']


class TestARowsDeleteReachesBothPartitionsUntilTheMarker:
    def test_before_the_marker_both_copies_go_and_the_ballot_counts_once(self, api_gateway_event,
                                                                        lambda_context):
        table = _board('row-1', 'row-sibling')
        _old_ballot(table, ALICE)
        _new_ballot(table, ALICE, **AXES)
        _old_ballot(table, BOB)
        _new_ballot(table, 'BALLOT#row-sibling#user:carol', **AXES)

        status, body = _delete_row(table, api_gateway_event, lambda_context, 'row-1')

        assert status == 200
        assert body['ballots_deleted'] == 2, 'alice once, bob once'
        assert table.ballot_keys == ['BALLOT#row-sibling#user:carol']
        assert table.row_keys == ['ROW#row-sibling']

    def test_after_the_marker_the_delete_reads_the_ballots_partition_only(self, api_gateway_event,
                                                                         lambda_context):
        table = _moved(_board('row-1'))
        _new_ballot(table, ALICE, **AXES)

        status, body = _delete_row(table, api_gateway_event, lambda_context, 'row-1')

        assert (status, body['ballots_deleted']) == (200, 1)
        ballot_reads = [call for call in table.query_calls if call.get('ProjectionExpression') == 'sk']
        assert len(ballot_reads) == 1, 'one partition enumerated: the ballots\' own'
        assert (BALLOTS_PARTITION, 'MOVED') in table.items, 'the marker is no ballot of the row'


class TestARoomBallotGoesToTheBallotsOwnPartition:
    """api/ballots_handler.py: a phone's ballot is written to the ballots' own partition, and a correction finds a
    ballot cast before 8.01.00 in the board's partition until the move's marker exists."""

    BALLOT_ID = 'ab' * 16
    KEY = f'BALLOT#row_proj_20260817_default#anon:{"ab" * 16}'

    def _table(self, *, moved: bool) -> RoomTable:
        table = RoomTable([open_session()])
        table.items[(PRIORITIZATION_PK, self.KEY)] = {
            'pk': PRIORITIZATION_PK, 'sk': self.KEY, 'row_id': 'row_proj_20260817_default',
            'reviewer': f'anon:{self.BALLOT_ID}', 'voting_session': OPEN_SESSION_ID, **AXES}
        if moved:
            table.items[(BALLOTS_PK, 'MOVED')] = {'pk': BALLOTS_PK, 'sk': 'MOVED'}
        return table

    def test_a_first_ballot_lands_in_the_ballots_partition(self, api_gateway_event, lambda_context):
        table = RoomTable([open_session()])
        status, body = _submit_room_ballot(table, api_gateway_event, lambda_context)
        assert status == 200
        key = f'BALLOT#row_proj_20260817_default#anon:{body["ballot_id"]}'
        assert (BALLOTS_PK, key) in table.items
        assert (PRIORITIZATION_PK, key) not in table.items

    def test_before_the_marker_an_older_ballot_is_corrected_in_the_ballots_partition(self, api_gateway_event,
                                                                                     lambda_context):
        table = self._table(moved=False)
        status, body = _submit_room_ballot(table, api_gateway_event, lambda_context,
                                           body={'impact': 1, 'ballot_id': self.BALLOT_ID})
        assert (status, body['corrected'], body['ballot_id']) == (200, True, self.BALLOT_ID)
        assert table.items[(BALLOTS_PK, self.KEY)]['impact'] == 1
        assert table.items[(PRIORITIZATION_PK, self.KEY)]['impact'] == AXES['impact'], 'the old copy is not written'
        assert table.ballot(self.KEY)['strategic_fit'] == AXES['strategic_fit']
        assert table.session()['ballot_count'] == 0, 'a correction takes no slot'

    def test_after_the_marker_a_ballot_left_in_the_board_is_no_correction(self, api_gateway_event, lambda_context):
        table = self._table(moved=True)
        status, body = _submit_room_ballot(table, api_gateway_event, lambda_context,
                                           body={'impact': 1, 'ballot_id': self.BALLOT_ID})
        assert (status, body['corrected']) == (200, False)
        assert body['ballot_id'] != self.BALLOT_ID
