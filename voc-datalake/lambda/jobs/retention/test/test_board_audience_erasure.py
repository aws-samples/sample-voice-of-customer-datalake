"""An erasure by email takes the address off a ``list`` board's audience and its scope's sign-up row (8.00.00, G83;
jobs/retention/board_audiences.py).

Before 8.00.00 a list board's ``audience.emails`` (and the board pool's sign-up row, the union of a scope's list
boards' addresses in voc-participants) kept an erased address in every scope. Now the deployment's erasure by email
reaches every place's board through the boards phase's Scan, and a workspace's own erasure its own boards through their
listing; each change is recorded first.

In moto, through the handler.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key

from jobs.retention import board_audiences, boards, handler
from jobs.retention.test.conftest import erasure_job
from jobs.retention.test.test_named_workspace_erasure import _job
from jobs.retention.test.test_participant_erasure import people
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS
from shared.feature_boards_store import board_key, boards_partition
from shared.participants_settings import board_audience_key
from shared.retention import BOARD_COUNTER
from shared.ws_repo import WorkspaceScope

__all__ = ['people']  # voc-participants (the sign-up rows), the handler pointed at it

ADDRESS: Final = 'rhea@example.com'
OTHER: Final = 'kai@example.com'


def _board(table: Any, place: WorkspaceScope | None, board_id: str, emails: list[str]) -> dict[str, str]:
    key = board_key(board_id, workspace=place)
    table.put_item(Item={**key, 'board_id': board_id, 'name': 'Partners', 'slug': board_id, 'archived': False,
                         'updated_at': '2026-03-04T10:00:00+00:00',
                         'audience': {'mode': 'list', 'domains': ['example.org'], 'emails': emails},
                         'gsi1pk': boards_partition(workspace=place), 'gsi1sk': f'Partners#{board_id}'})
    return key


def _signup(table: Any, place: WorkspaceScope | None, emails: list[str]) -> dict[str, str]:
    key = board_audience_key(workspace=place)
    table.put_item(Item={**key, 'company': False, 'anyone': False, 'domains': ['example.org'], 'emails': emails})
    return key


def _field(table: Any, key: dict[str, str], *path: str) -> Any:
    """The stored row's value at ``path``."""
    item = table.get_item(Key=key)['Item']
    for part in path:
        item = item[part]
    return item


def _records(aws: dict[str, Any]) -> list[dict[str, Any]]:
    rows = aws['aggregates'].query(
        KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#feature_requests'))['Items']
    return [row for row in rows if row.get('field') == 'audience.emails']


def test_the_deployments_erasure_takes_the_address_off_every_places_list_board(aws, people, worker_context):
    table = aws['feature_requests']
    here = WorkspaceScope(WS)
    mine = _board(table, None, 'brd_partners', [OTHER, ADDRESS])
    theirs = _board(table, here, 'brd_vendors', [ADDRESS])
    untouched = _board(table, None, 'brd_other', [OTHER])
    signup = _signup(people, None, [OTHER, ADDRESS])
    ws_signup = _signup(people, here, [ADDRESS])

    result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', 'Rhea@Example.com', legal_basis=BASIS),
                                  worker_context)

    assert result['status'] == 'completed'
    assert _field(table, mine, 'audience', 'emails') == [OTHER]
    assert _field(table, theirs, 'audience', 'emails') == []
    assert _field(table, untouched, 'audience', 'emails') == [OTHER]
    # The domains and the board's own time stay: the board was not edited.
    assert _field(table, mine, 'audience', 'domains') == ['example.org']
    assert _field(table, mine, 'updated_at') == '2026-03-04T10:00:00+00:00'
    assert _field(people, signup, 'emails') == [OTHER]
    assert _field(people, ws_signup, 'emails') == []
    assert int(result[BOARD_COUNTER]) == 2
    records = _records(aws)
    assert sorted((row['board_id'], row.get('workspace_id')) for row in records) == [
        ('brd_partners', None), ('brd_vendors', WS)]
    assert all(ADDRESS not in str(row) for row in records)


def test_a_workspaces_own_erasure_reaches_its_own_boards_only(aws, people, worker_context):
    table = aws['feature_requests']
    here = WorkspaceScope(WS)
    theirs = _board(table, here, 'brd_vendors', [ADDRESS, OTHER])
    deployment = _board(table, None, 'brd_partners', [ADDRESS])
    ws_signup = _signup(people, here, [ADDRESS, OTHER])
    signup = _signup(people, None, [ADDRESS])

    with patch.object(boards, 'scan_page', side_effect=AssertionError('a workspace job read the boards Scan')):
        result = handler.handle_event(_job(aws, 'email', ADDRESS), worker_context)

    assert result['status'] == 'completed'
    assert _field(table, theirs, 'audience', 'emails') == [OTHER]
    assert _field(people, ws_signup, 'emails') == [OTHER]
    assert _field(table, deployment, 'audience', 'emails') == [ADDRESS]
    assert _field(people, signup, 'emails') == [ADDRESS]
    assert int(result[BOARD_COUNTER]) == 1


@pytest.mark.usefixtures('people')
def test_a_board_listing_the_address_by_its_domain_only_is_left(aws, worker_context):
    table = aws['feature_requests']
    key = _board(table, None, 'brd_partners', [OTHER])

    result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', ADDRESS, legal_basis=BASIS), worker_context)

    assert result['status'] == 'completed'
    assert _field(table, key, 'audience', 'emails') == [OTHER]
    assert BOARD_COUNTER not in result
    assert _records(aws) == []


def test_a_board_met_again_by_the_same_job_gets_one_record_and_a_default_copy_its_own(aws):
    """The record is keyed on the board's place, the board and the job, put only if new: a page read again (a
    hand-over, a retry, the workspace job's final listing page) writes no second record, and the migrating default's
    copy of a board (the same id) keeps its own beside the deployment board's."""
    table = aws['feature_requests']
    run = {'mode': 'erase', 'run_id': 'r1', 'job_id': JOB_ID, 'legal_basis': BASIS}
    eraser = board_audiences.AudienceEraser(run, {'aggregates': aws['aggregates']}, table, ADDRESS)
    deployment = table.get_item(Key=_board(table, None, 'brd_partners', [ADDRESS]))['Item']
    copy = table.get_item(Key=_board(table, WorkspaceScope(WS), 'brd_partners', [ADDRESS]))['Item']

    for row in (deployment, copy, deployment, copy):
        eraser.record(row, '2026-12-30T10:00:00+00:00')

    assert sorted(row['sk'] for row in _records(aws)) == [
        f'brd_partners#audience#{JOB_ID}', f'{WS}#brd_partners#audience#{JOB_ID}']
