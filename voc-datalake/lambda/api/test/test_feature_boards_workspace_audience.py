"""A workspace's boards keep their own sign-up audience (7.511.00, B3a; D2: shared/feature_boards_audience.py
``write_derived_row``, shared/feature_boards_access.py ``scope_for``).

A workspace's board save, archive or delete rewrites that workspace's own row, voc-participants
``WS#{ws}#SETTINGS`` / ``board_audience``, the union over its own non-archived boards, never the deployment's row or
another workspace's. A board whose audience is ``company`` in a workspace is judged by that workspace's own company
domains, not the deployment's.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws
from moto_helpers import pk_sk_table

from shared import engagement_config
from shared import feature_boards_access as access
from shared import feature_boards_store as boards
from shared.engagement_identity import POOL_BOARD, BoardViewer
from shared.participants_settings import BOARD_AUDIENCE_KEY, board_audience_key, settings_key
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')


@pytest.fixture
def tables() -> Iterator[tuple[Any, Any]]:
    with mock_aws():
        yield pk_sk_table('requests', gsi1_index='gsi1'), pk_sk_table('participants')


def _row(participants: Any, place: WorkspaceScope | None) -> dict[str, Any]:
    return participants.get_item(Key=board_audience_key(workspace=place)).get('Item') or {}


def test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments(tables):
    table, participants = tables
    anyone = boards.validate_create({'name': 'Beta', 'template': 'beta', 'audience': {'mode': 'anyone'}})
    partners = boards.validate_create({'name': 'Partners', 'template': 'beta',
                                       'audience': {'mode': 'list', 'domains': ['partner.example']}})

    boards.create_board(table, participants, anyone, 'ada', workspace=A)
    boards.create_board(table, participants, partners, 'ada', workspace=B)

    assert (_row(participants, A).get('anyone'), _row(participants, A).get('domains')) == (True, [])
    assert (_row(participants, B).get('anyone'), _row(participants, B).get('domains')) == (False, ['partner.example'])
    assert 'Item' not in participants.get_item(Key=BOARD_AUDIENCE_KEY)


def test_archiving_a_workspaces_only_open_board_takes_it_out_of_its_row(tables):
    table, participants = tables
    values = boards.validate_create({'name': 'Beta', 'template': 'beta', 'audience': {'mode': 'anyone'}})
    board = boards.create_board(table, participants, values, 'ada', workspace=A)

    boards.update_board(table, participants, board, {'archived': True}, workspace=A)

    assert _row(participants, A).get('anyone') is False


def test_deleting_a_workspaces_board_rewrites_its_row_without_it_and_leaves_the_deployments(tables):
    table, participants = tables
    anyone = boards.create_board(table, participants, boards.validate_create(
        {'name': 'Beta', 'template': 'beta', 'audience': {'mode': 'anyone'}}), 'ada', workspace=A)
    boards.create_board(table, participants, boards.validate_create(
        {'name': 'Partners', 'template': 'beta', 'audience': {'mode': 'list', 'domains': ['partner.example']}}),
        'ada', workspace=A)

    boards.delete_board(table, participants, anyone, workspace=A)

    assert (_row(participants, A).get('anyone'), _row(participants, A).get('domains')) == (False, ['partner.example'])
    assert 'Item' not in participants.get_item(Key=BOARD_AUDIENCE_KEY)


@pytest.mark.parametrize(('email', 'admitted'), [('sam@acme.example', True), ('sam@deployment.example', False)])
def test_a_company_board_in_a_workspace_reads_its_own_company_domains(tables, email, admitted):
    table, participants = tables
    participants.put_item(Item={**settings_key(workspace=None), 'company_domains': ['deployment.example']})
    participants.put_item(Item={**settings_key(workspace=A), 'company_domains': ['acme.example']})
    viewer = BoardViewer(email=email, name='Sam', pool=POOL_BOARD, is_admin=False, subject='sub-sam')
    board = {'board_id': 'brd_x', 'audience': {'mode': 'company'}}

    with patch.object(engagement_config, 'feature_requests_table', return_value=table), \
            patch.object(engagement_config, 'participants_table', return_value=participants):
        assert access.scope_for(viewer, A).visible(board) is admitted
