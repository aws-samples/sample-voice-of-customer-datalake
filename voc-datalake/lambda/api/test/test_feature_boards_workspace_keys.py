"""The feedback boards' workspace form, B1 (shared/feature_boards_store.py, feature_requests_store.py,
feature_boards_limits.py): a workspace's boards, slug guards, seed marker, requests, +1s and rate counters live under
``WS#{ws}#``, its listings under ``WS#{ws}#BOARDS`` and ``WS#{ws}#FRS``, apart from the deployment's and from every
other workspace's; the deployment's keys are as they were. Against moto (DynamoDB, the table's ``gsi1``). No route
passes a workspace yet (B2), so nothing a person does changes here."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from moto import mock_aws
from moto_helpers import pk_sk_table

from shared import feature_boards_limits as limits
from shared import feature_boards_store as boards
from shared import feature_requests_store as requests
from shared.engagement_identity import BoardViewer
from shared.participants_settings import BOARD_AUDIENCE_KEY
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
POSTER = BoardViewer(email='sam@acme.example', name='Sam', pool='board', is_admin=False, subject='sub-sam')


@pytest.fixture
def tables() -> Iterator[tuple[Any, Any]]:
    """The feature-requests table (with its listing index) and the participants table, inside moto."""
    with mock_aws():
        yield pk_sk_table('requests', gsi1_index='gsi1'), pk_sk_table('participants')


def _pks(table: Any) -> set[str]:
    return {str(item['pk']) for item in table.scan()['Items']}


def _no_requests() -> int:
    return 0


def _found(table: Any, ref: str, scope: WorkspaceScope | None) -> dict[str, Any]:
    """The scope's board with this id or slug (it must be there)."""
    board = boards.find_board(table, ref, workspace=scope)
    assert board is not None
    return board


def _board(table: Any, board_id: str, scope: WorkspaceScope | None) -> dict[str, Any]:
    board = boards.get_board(table, board_id, workspace=scope)
    assert board is not None
    return board


def test_the_deployments_keys_are_as_they_were():
    assert boards.board_key('brd_sales') == {'pk': 'BOARD#brd_sales', 'sk': 'META'}
    assert boards.slug_key('beta') == {'pk': 'SLUG#beta', 'sk': 'BOARD'}
    assert boards.seeded_marker_key() == boards.SEEDED_MARKER_KEY
    assert boards.boards_partition() == 'BOARDS'
    assert requests.request_key('fr_1') == {'pk': 'FR#fr_1', 'sk': 'META'}
    assert requests.support_key('fr_1', 'sup_1') == {'pk': 'FR#fr_1', 'sk': 'SUP#sup_1'}
    assert requests.requests_partition() == 'FRS'
    assert limits.rate_key('brd_1', None, '2026-12-07')['pk'] == 'RATE#brd_1#*#2026-12-07'


def test_each_key_of_a_workspace_is_under_its_own_prefix():
    prefix = f'WS#{A.ws}#'
    keys = [boards.board_key('brd_sales', workspace=A), boards.slug_key('beta', workspace=A),
            boards.seeded_marker_key(workspace=A), requests.request_key('fr_1', workspace=A),
            requests.support_key('fr_1', 'sup_1', workspace=A),
            limits.rate_key('brd_1', 'sam@acme.example', '2026-12-07', workspace=A)]
    assert all(str(key['pk']).startswith(prefix) for key in keys)
    assert boards.boards_partition(workspace=A) == f'{prefix}BOARDS'
    assert requests.requests_partition(workspace=A) == f'{prefix}FRS'


def test_a_workspace_seeds_its_own_board_and_the_deployment_stays_unseeded(tables):
    table, participants = tables
    seeded = boards.seed_if_empty(table, participants, _no_requests, workspace=A)
    assert [board['board_id'] for board in seeded] == [boards.SEEDED_BOARD_ID]
    assert seeded[0]['gsi1pk'] == f'WS#{A.ws}#BOARDS'
    assert _pks(table) == {f'WS#{A.ws}#BOARD#brd_sales', f'WS#{A.ws}#SLUG#{boards.SEEDED_SLUG}',
                           f'WS#{A.ws}#BOARDS#SEEDED'}
    assert boards.list_boards(table) == []
    assert boards.list_boards(table, workspace=B) == []
    assert not boards.was_seeded(table)
    assert _found(table, boards.SEEDED_SLUG, A)['board_id'] == boards.SEEDED_BOARD_ID
    assert boards.find_board(table, boards.SEEDED_SLUG) is None


def test_a_slug_is_unique_within_its_workspace_only(tables):
    table, participants = tables
    values = boards.validate_create({'name': 'Beta', 'template': 'beta', 'slug': 'beta'})
    in_a = boards.create_board(table, participants, values, 'ada', workspace=A)
    in_b = boards.create_board(table, participants, values, 'ada', workspace=B)
    in_deployment = boards.create_board(table, participants, values, 'ada', workspace=None)
    with pytest.raises(boards.ConflictError):
        boards.create_board(table, participants, values, 'ada', workspace=A)
    for scope, board in ((A, in_a), (B, in_b), (None, in_deployment)):
        assert _found(table, 'beta', scope)['board_id'] == board['board_id']
        assert [each['board_id'] for each in boards.list_boards(table, workspace=scope)] == [board['board_id']]


def test_a_workspaces_rename_and_delete_touch_only_its_own_rows(tables):
    table, participants = tables
    values = boards.validate_create({'name': 'Beta', 'template': 'beta', 'slug': 'beta'})
    board = boards.create_board(table, participants, values, 'ada', workspace=A)
    deployment_board = boards.create_board(table, participants, values, 'ada', workspace=None)
    renamed = boards.update_board(table, participants, board, {'slug': 'beta-two'}, workspace=A)
    assert renamed['slug'] == 'beta-two'
    assert boards.find_board(table, 'beta', workspace=A) is None
    assert _found(table, 'beta', None)['board_id'] == deployment_board['board_id']
    boards.delete_board(table, participants, renamed, workspace=A)
    assert boards.list_boards(table, workspace=A) == []
    assert boards.was_seeded(table, workspace=A)
    assert not boards.was_seeded(table)
    assert _found(table, 'beta', None)['board_id'] == deployment_board['board_id']


def test_a_workspaces_boards_write_no_sign_up_row_the_deployments_do(tables):
    """The deployment's sign-up row (voc-participants ``SETTINGS``/``board_audience``) is written by the
    deployment's boards only: a workspace's board writes its own row instead (7.511.00,
    test_feature_boards_workspace_audience.py)."""
    table, participants = tables
    values = boards.validate_create({'name': 'Beta', 'template': 'beta', 'audience': {'mode': 'anyone'}})
    boards.create_board(table, participants, values, 'ada', workspace=A)
    assert 'Item' not in participants.get_item(Key=BOARD_AUDIENCE_KEY)
    boards.create_board(table, participants, values, 'ada', workspace=None)
    assert 'Item' in participants.get_item(Key=BOARD_AUDIENCE_KEY)


def test_a_workspaces_request_and_its_supports_live_in_its_scope(tables):
    table, participants = tables
    board = boards.seed_if_empty(table, participants, _no_requests, workspace=A)[0]
    meta, support = requests.create_request(table, board, {'title': 'Dark mode', 'description': '', 'status': 'new'},
                                            {}, ('sam@acme.example', 'Sam'), workspace=A)
    request_id = str(meta['request_id'])
    assert meta['pk'] == f'WS#{A.ws}#FR#{request_id}'
    assert meta['gsi1pk'] == f'WS#{A.ws}#FRS'
    assert support['pk'] == meta['pk']
    assert _board(table, board['board_id'], A)['request_count'] == 1
    assert [row['request_id'] for row in requests.list_requests(table, workspace=A)] == [request_id]
    assert requests.list_requests(table) == []
    assert requests.list_requests(table, workspace=B) == []
    assert requests.get_request(table, request_id) is None
    assert requests.count_board_requests(table, board['board_id'], workspace=A) == 1
    assert requests.count_board_requests(table, board['board_id']) == 0
    assert requests.has_requests(table, board['board_id'], workspace=A)
    assert not requests.has_requests(table, board['board_id'])
    assert [row['request_id'] for row in requests.requests_of_board(table, board['board_id'], workspace=A)] == [
        request_id]
    assert requests.requests_of_board(table, board['board_id'], workspace=B) == []
    requests.delete_support(table, request_id, str(support['support_id']), workspace=A)
    assert requests.supports_of(table, request_id, workspace=A) == []
    totals = requests.recompute_totals(table, request_id, 'sales', workspace=A)
    assert totals['totals']['supporters'] == 0  # its one +1 removed just above
    requests.delete_request(table, meta, workspace=A)
    assert requests.get_request(table, request_id, workspace=A) is None
    assert _board(table, board['board_id'], A)['request_count'] == 0


def test_a_workspaces_rate_counters_are_its_own(tables):
    table, participants = tables
    values = boards.validate_create({'name': 'Open', 'template': 'beta', 'audience': {'mode': 'anyone'}})
    board = boards.create_board(table, participants, values, 'ada', workspace=A)
    limits.charge_request(table, board, POSTER, workspace=A)
    key = limits.charge_support(table, board, POSTER, workspace=A)
    assert key is not None
    assert str(key['pk']).startswith(f'WS#{A.ws}#RATE#')
    rate_rows = {pk for pk in _pks(table) if 'RATE#' in pk}
    assert rate_rows
    assert all(pk.startswith(f'WS#{A.ws}#RATE#') for pk in rate_rows)


@pytest.mark.parametrize('scope', [None, A], ids=['deployment', 'workspace'])
def test_a_sign_up_row_past_its_limits_refuses_before_any_board_is_written(tables, monkeypatch, scope):
    """The boards' sign-up row is derived (and its union limits checked: a 400) before a create or an edit writes, in
    every scope, so a refused save leaves nothing written."""
    table, participants = tables
    values = boards.validate_create({'name': 'Beta', 'template': 'beta', 'slug': 'beta'})
    board = boards.create_board(table, participants, values, 'ada', workspace=scope)

    def past_its_limits(_boards: Any) -> dict[str, Any]:
        raise boards.ValidationError('All boards together may list at most 1000 domains and 5000 addresses')

    monkeypatch.setattr(boards, 'derived_row', past_its_limits)
    before = _pks(table)
    with pytest.raises(boards.ValidationError):
        boards.create_board(table, participants, {**values, 'slug': 'gamma'}, 'ada', workspace=scope)
    with pytest.raises(boards.ValidationError):
        boards.update_board(table, participants, board, {'slug': 'delta'}, workspace=scope)
    assert _pks(table) == before
    assert _found(table, 'beta', scope)['board_id'] == board['board_id']
