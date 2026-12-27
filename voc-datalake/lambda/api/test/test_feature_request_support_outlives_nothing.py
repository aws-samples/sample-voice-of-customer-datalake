"""A +1 never outlives its request (7.508.00, B4c; shared/feature_requests_store.py ``put_support``, ``delete_request``).

A request's listing row is its META, so a +1 left behind by a deleted request is unlisted: a workspace's own erasure,
which walks the listing (7.506.00), would never read it. So a new +1 is written in one transaction with a check that its
request's META stands and is not being deleted, and a request's delete marks its META (``DELETING``) before it reads the
+1s it deletes: a +1 that lands before the mark is read and deleted, one after it is refused (the request's 404). A
delete cut short after its mark leaves the request listed, so its +1s stay reachable, and running it again finishes.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from moto import mock_aws
from moto_helpers import pk_sk_table

from jobs.retention import boards_rekey
from shared import feature_requests_enrich as enrich
from shared import feature_requests_store as requests
from shared.exceptions import ConflictError, NotFoundError
from shared.ws_repo import WorkspaceScope

WS = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
REQUEST = 'fr_00000000000000f1'
PLACES = [None, WS]
PLACE_IDS = ['deployment', 'workspace']


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield pk_sk_table('requests', gsi1_index='gsi1')


def _meta(table: Any, place: WorkspaceScope | None, **extra: Any) -> None:
    table.put_item(Item={**requests.request_key(REQUEST, workspace=place), 'request_id': REQUEST,
                         'board_id': 'brd_sales', 'version': 0, 'gsi1pk': requests.requests_partition(workspace=place),
                         'gsi1sk': f'2026-12-01T00:00:00Z#{REQUEST}', **extra})


def _plus_one(place: WorkspaceScope | None, email: str) -> dict[str, Any]:
    return requests.new_support(REQUEST, {}, email, is_reporter=False, workspace=place)


def _rows(table: Any, place: WorkspaceScope | None) -> list[dict[str, Any]]:
    pk = requests.request_pk(REQUEST, workspace=place)
    return table.query(KeyConditionExpression=Key('pk').eq(pk))['Items']


@pytest.mark.parametrize('place', PLACES, ids=PLACE_IDS)
def test_a_plus_one_is_written_while_its_request_stands_and_only_once(table, place):
    _meta(table, place)

    requests.put_support(table, _plus_one(place, 'kai@example.com'))

    assert [row['email'] for row in requests.supports_of(table, REQUEST, workspace=place)] == ['kai@example.com']
    with pytest.raises(ConflictError):
        requests.put_support(table, _plus_one(place, 'kai@example.com'))


@pytest.mark.parametrize('state', ['gone', 'being-deleted'])
@pytest.mark.parametrize('place', PLACES, ids=PLACE_IDS)
def test_a_plus_one_on_a_request_gone_or_being_deleted_is_refused_and_writes_nothing(table, place, state):
    if state == 'being-deleted':
        _meta(table, place, **dict.fromkeys([requests.DELETING], '2026-12-09T00:00:00Z'))

    with pytest.raises(NotFoundError, match=requests.REQUEST_NOT_FOUND):
        requests.put_support(table, _plus_one(place, 'kai@example.com'))

    assert requests.supports_of(table, REQUEST, workspace=place) == []


def test_a_plus_one_landing_while_its_request_is_deleted_never_outlives_it(table):
    """The race: a +1 lands after the delete has read the request's +1s. It is refused, and the request's partition
    ends empty."""
    _meta(table, WS)
    requests.put_support(table, _plus_one(WS, 'rhea@example.com'))
    real = table.batch_writer
    raced: list[bool] = []

    def batch_writer(*args: Any, **kwargs: Any) -> Any:
        if not raced:
            raced.append(True)
            with pytest.raises(NotFoundError):
                requests.put_support(table, _plus_one(WS, 'kai@example.com'))
        return real(*args, **kwargs)

    with patch.object(table, 'batch_writer', batch_writer):
        requests.delete_request(table, {'request_id': REQUEST, 'board_id': 'brd_sales'}, workspace=WS)

    assert raced == [True]
    assert _rows(table, WS) == []


def test_a_delete_cut_short_after_its_mark_keeps_the_request_listed_and_finishes_when_run_again(table):
    _meta(table, WS)
    requests.put_support(table, _plus_one(WS, 'rhea@example.com'))

    with patch.object(table, 'batch_writer', side_effect=RuntimeError('cut short')), pytest.raises(RuntimeError):
        requests.delete_request(table, {'request_id': REQUEST, 'board_id': 'brd_sales'}, workspace=WS)

    meta = table.get_item(Key=requests.request_key(REQUEST, workspace=WS))['Item']
    assert (requests.DELETING in meta, meta['gsi1pk']) == (True, requests.requests_partition(workspace=WS))
    with pytest.raises(NotFoundError):
        requests.put_support(table, _plus_one(WS, 'kai@example.com'))
    requests.delete_request(table, {'request_id': REQUEST, 'board_id': 'brd_sales'}, workspace=WS)
    assert _rows(table, WS) == []


def _delete(table: Any) -> None:
    requests.delete_request(table, {'request_id': REQUEST, 'board_id': 'brd_sales'}, workspace=WS)


def test_a_request_with_more_plus_ones_than_one_read_holds_is_deleted_whole(table):
    _meta(table, WS)
    for n in range(3):
        requests.put_support(table, _plus_one(WS, f'person{n}@example.com'))

    with patch.object(requests, 'MAX_SUPPORTS', 2):
        _delete(table)

    assert _rows(table, WS) == []


def test_a_re_key_landing_during_the_delete_leaves_nothing_behind(table):
    """An erasure re-keys a +1 (boards_rekey.rekey: its old row's delete and a new row) after the delete read the
    request's rows and before it deletes them: the new row goes too."""
    _meta(table, WS)
    requests.put_support(table, _plus_one(WS, 'rhea@example.com'))
    [old] = requests.supports_of(table, REQUEST, workspace=WS)
    real = table.batch_writer
    moved: list[bool] = []

    def batch_writer(*args: Any, **kwargs: Any) -> Any:
        if not moved:
            moved.append(True)
            assert boards_rekey.rekey(table, old, 'sup_00000000rekeyed1', workspace=WS) == boards_rekey.SUPPORT_REKEYED
        return real(*args, **kwargs)

    with patch.object(table, 'batch_writer', batch_writer):
        _delete(table)

    assert (moved, _rows(table, WS)) == ([True], [])


def test_no_enrichment_is_kept_once_its_request_is_being_deleted(table):
    _meta(table, WS, title='Split invoices', description='Please', **dict.fromkeys([requests.DELETING], 'now'))
    request = table.get_item(Key=requests.request_key(REQUEST, workspace=WS))['Item']
    result = {'status': enrich.STATUS_OK, 'enriched_at': '2026-12-09T00:00:00Z', 'text_sha16': 'a' * 16,
              'problem_summary': 'Invoices split by team'}

    enrich.store_enrichment(table, request, result, workspace=WS)

    assert [row['sk'] for row in _rows(table, WS)] == ['META']
    stored = table.get_item(Key=requests.request_key(REQUEST, workspace=WS))['Item']
    assert 'enrichment' not in stored


def test_a_request_being_deleted_shows_no_mark_in_its_view(table):
    _meta(table, WS, title='Split invoices', **dict.fromkeys([requests.DELETING], 'now'))
    item = table.get_item(Key=requests.request_key(REQUEST, workspace=WS))['Item']

    assert requests.DELETING not in requests.request_view(item, 'sales')


def _cancelled(*codes: str) -> ClientError:
    return ClientError({'Error': {'Code': 'TransactionCanceledException', 'Message': 'cancelled'},
                        'CancellationReasons': [{'Code': code} for code in codes]}, 'TransactWriteItems')


def test_a_plus_one_meeting_a_transaction_conflict_is_tried_again_and_written(table):
    _meta(table, WS)
    real = table.meta.client.transact_write_items
    calls: list[int] = []

    def transact(**kwargs: Any) -> Any:
        calls.append(1)
        if len(calls) == 1:
            raise _cancelled('None', 'TransactionConflict')
        return real(**kwargs)

    with patch.object(table.meta.client, 'transact_write_items', transact), \
            patch.object(requests, '_pause', lambda _attempt: None):
        requests.put_support(table, _plus_one(WS, 'kai@example.com'))

    assert (len(calls), [row['email'] for row in requests.supports_of(table, REQUEST, workspace=WS)]) == (
        2, ['kai@example.com'])


def test_a_plus_one_whose_transaction_keeps_conflicting_is_an_error_never_a_404_or_409(table):
    _meta(table, WS)

    calls: list[int] = []

    def transact(**_kwargs: Any) -> Any:
        calls.append(1)
        raise _cancelled('None', 'TransactionConflict')

    with patch.object(table.meta.client, 'transact_write_items', transact), \
            patch.object(requests, '_pause', lambda _attempt: None), pytest.raises(ClientError) as raised:
        requests.put_support(table, _plus_one(WS, 'kai@example.com'))

    assert (len(calls), raised.value.response.get('Error', {}).get('Code')) == (requests.CONFLICT_TRIES,
                                                                    'TransactionCanceledException')
    assert requests.supports_of(table, REQUEST, workspace=WS) == []


def test_two_re_keys_in_a_row_during_the_delete_leave_nothing_behind(table):
    """Two erasures move the same +1 twice, each between a read of the delete's and its deletes: the delete reads again
    until nothing but the META is left."""
    _meta(table, WS)
    requests.put_support(table, _plus_one(WS, 'rhea@example.com'))
    real = table.batch_writer
    moves = ['sup_00000000rekeyed1', 'sup_00000000rekeyed2']

    def batch_writer(*args: Any, **kwargs: Any) -> Any:
        if moves:
            [current] = requests.supports_of(table, REQUEST, workspace=WS)
            outcome = boards_rekey.rekey(table, current, moves.pop(0), workspace=WS)
            assert outcome == boards_rekey.SUPPORT_REKEYED
        return real(*args, **kwargs)

    with patch.object(table, 'batch_writer', batch_writer):
        _delete(table)

    assert (moves, _rows(table, WS)) == ([], [])


def test_a_re_key_after_the_delete_took_its_row_writes_nothing(table):
    _meta(table, WS)
    requests.put_support(table, _plus_one(WS, 'rhea@example.com'))
    [old] = requests.supports_of(table, REQUEST, workspace=WS)

    _delete(table)

    assert boards_rekey.rekey(table, old, 'sup_00000000rekeyed1', workspace=WS) == boards_rekey.SUPPORT_GONE
    assert _rows(table, WS) == []


def _conflict() -> ClientError:
    return ClientError({'Error': {'Code': 'TransactionConflictException', 'Message': 'in a transaction'}}, 'UpdateItem')


@pytest.mark.parametrize('write', ['totals', 'edit', 'delete-mark'])
def test_a_write_of_the_meta_meeting_a_plus_ones_transaction_is_tried_again(table, write):
    """A +1's transaction holds the META (its check): a write of it at that moment is refused with a conflict, which
    the store tries again (no real wait)."""
    _meta(table, WS, title='Split invoices', totals={'supporters': 0})
    requests.put_support(table, _plus_one(WS, 'kai@example.com'))
    real = table.update_item
    refused: list[int] = []

    def update_item(**kwargs: Any) -> Any:
        if not refused:
            refused.append(1)
            raise _conflict()
        return real(**kwargs)

    with patch.object(table, 'update_item', update_item), patch.object(requests, '_pause', lambda _attempt: None):
        if write == 'totals':
            requests.recompute_totals(table, REQUEST, workspace=WS)
        elif write == 'edit':
            requests.update_request(table, REQUEST, {'title': 'Split invoices by team'}, workspace=WS)
        else:
            _delete(table)

    assert refused == [1]
    if write == 'delete-mark':
        assert _rows(table, WS) == []
    else:
        meta = table.get_item(Key=requests.request_key(REQUEST, workspace=WS))['Item']
        assert meta['title'] == ('Split invoices by team' if write == 'edit' else 'Split invoices')
        if write == 'totals':
            assert int(meta['totals']['supporters']) == 1


def test_a_repeated_plus_one_on_a_request_being_deleted_answers_the_requests_404(table):
    _meta(table, WS)
    requests.put_support(table, _plus_one(WS, 'kai@example.com'))
    table.update_item(Key=requests.request_key(REQUEST, workspace=WS), UpdateExpression='SET #d = :now',
                      ExpressionAttributeNames={'#d': requests.DELETING}, ExpressionAttributeValues={':now': 'now'})

    with pytest.raises(NotFoundError, match=requests.REQUEST_NOT_FOUND):
        requests.put_support(table, _plus_one(WS, 'kai@example.com'))


def test_a_delete_whose_rows_keep_changing_stops_at_its_cap_with_the_request_still_listed(table):
    """Each pass's deletes meet a re-key that moved the +1 again: at the cap the delete stops before the META, the
    request still listed (its row reachable, new +1s refused), and a delete run again finishes."""
    _meta(table, WS)
    requests.put_support(table, _plus_one(WS, 'rhea@example.com'))
    real = table.batch_writer
    moves = iter(['sup_00000000rekeyed1', 'sup_00000000rekeyed2', 'sup_00000000rekeyed3'])

    def batch_writer(*args: Any, **kwargs: Any) -> Any:
        [current] = requests.supports_of(table, REQUEST, workspace=WS)
        boards_rekey.rekey(table, current, next(moves), workspace=WS)
        return real(*args, **kwargs)

    with patch.object(requests, 'MAX_DELETE_PASSES', 2), patch.object(table, 'batch_writer', batch_writer), \
            pytest.raises(RuntimeError):
        _delete(table)

    meta = table.get_item(Key=requests.request_key(REQUEST, workspace=WS))['Item']
    assert meta['gsi1pk'] == requests.requests_partition(workspace=WS)
    assert [row['support_id'] for row in requests.supports_of(table, REQUEST, workspace=WS)] == ['sup_00000000rekeyed1']
    _delete(table)
    assert _rows(table, WS) == []


def test_an_edit_of_a_request_that_is_gone_is_a_404_at_the_first_try(table):
    """A failed condition is never tried again: one write, the 404."""
    real = table.update_item
    calls: list[int] = []

    def update_item(**kwargs: Any) -> Any:
        calls.append(1)
        return real(**kwargs)

    with patch.object(table, 'update_item', update_item), patch.object(requests, '_pause', lambda _attempt: None), \
            pytest.raises(NotFoundError):
        requests.update_request(table, REQUEST, {'title': 'Split invoices by team'}, workspace=WS)

    assert calls == [1]


def test_a_write_of_the_meta_that_keeps_conflicting_is_raised_after_its_tries(table):
    _meta(table, WS, title='Split invoices')
    calls: list[int] = []

    def update_item(**_kwargs: Any) -> Any:
        calls.append(1)
        raise _conflict()

    with patch.object(table, 'update_item', update_item), patch.object(requests, '_pause', lambda _attempt: None), \
            pytest.raises(ClientError) as raised:
        requests.update_request(table, REQUEST, {'title': 'Split invoices by team'}, workspace=WS)

    assert (len(calls), raised.value.response.get('Error', {}).get('Code')) == (requests.CONFLICT_TRIES,
                                                                    'TransactionConflictException')


def test_the_metas_last_delete_meeting_a_plus_ones_transaction_is_tried_again(table):
    """The delete's last write, the META's own delete, met a +1's transaction once: tried again, nothing is left."""
    _meta(table, WS)
    requests.put_support(table, _plus_one(WS, 'kai@example.com'))
    real = table.delete_item
    refused: list[int] = []

    def delete_item(**kwargs: Any) -> Any:
        if kwargs.get('Key', {}).get('sk') == 'META' and not refused:
            refused.append(1)
            raise _conflict()
        return real(**kwargs)

    with patch.object(table, 'delete_item', delete_item), patch.object(requests, '_pause', lambda _attempt: None):
        _delete(table)

    assert (refused, _rows(table, WS)) == ([1], [])
