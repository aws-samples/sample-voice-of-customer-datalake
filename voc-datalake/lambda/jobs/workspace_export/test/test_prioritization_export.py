"""voc-workspace-export's ``prioritization`` (8.00.00, jobs/workspace_export/prioritization.py): before, a
workspace's prioritization board (``WS#{ws}#PRIORITIZATION``) was deleted with it but not in its export. Now its
scoring setup, rows and ballots go out, each row kind with only the fields it lists: a signed-in reviewer's ballot by
member id, a room vote's as ``anon`` without its ballot or session id, each score under the setup's metric ids; never
the deployment's board or another workspace's."""
from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from jobs.workspace_export import entities, prioritization
from jobs.workspace_export.test.conftest import OTHER, WS, World, seed
from jobs.workspace_export.test.test_handler import _checkpointed, _jsonl, _unzip
from jobs.workspace_export.test.test_handler import _run as _run_from
from jobs.workspace_export.test.test_memory import _run

BOARD = f'WS#{WS}#PRIORITIZATION'
ROW = 'r_default_p1'
BALLOT_ID = 'c0ffee' * 4
SESSION_ID = 'vs_' + 'd' * 32


def _board_world(world: World) -> None:
    """WS's board: its setup (one custom metric beside the built-ins), a row, a signed-in and a room ballot, the
    legacy scores map, a row of a later kind; the deployment's and OTHER's boards beside it."""
    seed(world)
    axes = [{'id': axis, 'builtin': True, 'label': axis, 'weight': 25, 'direction': 'higher_better',
             'archived': False} for axis in ('impact', 'time_to_market', 'strategic_fit', 'confidence')]
    axes.append({'id': 'reach', 'builtin': False, 'label': 'Reach', 'weight': 0, 'direction': 'higher_better',
                 'archived': True})
    for item in (
        {'pk': BOARD, 'sk': 'CONFIG', 'axes': axes, 'config_version': 2, 'updated_at': '2026-11-01T00:00:00',
         'updated_by': 'Ada Lovelace', 'updated_by_sub': 'sub-ada'},
        {'pk': BOARD, 'sk': f'ROW#{ROW}', 'row_id': ROW, 'project_id': 'p1', 'document_ids': ['d1'],
         'prototype_id': '', 'is_default': True, 'created_at': '2026-11-01T00:00:00', 'first_ballot_at': 't',
         'ballot_writes': Decimal(2),
         'lineage_ack': {'document_ids': ['d1'], 'acknowledged_at': 't', 'acknowledged_by': 'sub-ada'}},
        {'pk': BOARD, 'sk': f'BALLOT#{ROW}#user:sub-ada', 'row_id': ROW, 'reviewer': 'user:sub-ada',
         'updated_at': 't', 'notes': 'Ship it', 'impact': Decimal(5), 'reach': Decimal(3),
         'not_a_metric': Decimal(9)},
        {'pk': BOARD, 'sk': f'BALLOT#{ROW}#anon:{BALLOT_ID}', 'row_id': ROW, 'reviewer': f'anon:{BALLOT_ID}',
         'updated_at': 't', 'voting_session': SESSION_ID, 'display_name': 'Table 3', 'confidence': Decimal(2)},
        {'pk': BOARD, 'sk': 'SCORES', 'scores': {'d0': {'impact': Decimal(4)}}},
        {'pk': BOARD, 'sk': 'LATER#x', 'value': 'never exported'},
        {'pk': 'PRIORITIZATION', 'sk': f'ROW#{ROW}', 'row_id': ROW, 'project_id': 'deployment-only'},
        {'pk': f'WS#{OTHER}#PRIORITIZATION', 'sk': f'ROW#{ROW}', 'row_id': ROW, 'project_id': 'other-only'},
    ):
        world.aggregates.put_item(Item=item)


def _board(world: World) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    _run(world)
    files = _unzip(world)
    return _jsonl(files, 'prioritization'), json.loads(files['manifest.json'])


def test_the_workspaces_board_is_exported_row_by_row_kind(world: World) -> None:
    _board_world(world)
    rows, manifest = _board(world)
    config = next(row for row in rows if row.get('sk') == 'CONFIG')
    row = next(row for row in rows if row.get('sk') == f'ROW#{ROW}')
    assert (sorted(config), sorted(row), manifest['entities']['prioritization']['count']) == (
        ['axes', 'config_version', 'pk', 'sk', 'updated_at', 'updated_by_sub'],
        ['created_at', 'document_ids', 'first_ballot_at', 'is_default', 'lineage_ack', 'pk', 'project_id',
         'prototype_id', 'row_id', 'sk'], 5)


def test_a_members_ballot_goes_by_member_id_and_a_room_vote_as_anon(world: World) -> None:
    _board_world(world)
    rows, _manifest = _board(world)
    ballots = sorted((row for row in rows if 'reviewer' in row), key=lambda row: row['reviewer'])
    # An archived metric's score stays (a metric is never removed), a name that is no metric does not.
    assert ballots == [
        {'row_id': ROW, 'reviewer': prioritization.ANON_REVIEWER, 'updated_at': 't', 'display_name': 'Table 3',
         'confidence': 2},
        {'row_id': ROW, 'reviewer': 'user:sub-ada', 'updated_at': 't', 'notes': 'Ship it', 'impact': 5, 'reach': 3}]


def test_no_ballot_or_session_id_and_nothing_of_another_board_is_exported(world: World) -> None:
    _board_world(world)
    rows, manifest = _board(world)
    text = json.dumps(rows)
    assert ([value for value in (BALLOT_ID, SESSION_ID, 'Ada Lovelace', 'never exported', 'deployment-only',
                                 'other-only') if value in text],
            manifest['prioritization']['rows_skipped'], manifest['prioritization']['note']) == (
        [], 1, entities.PRIORITIZATION_NOTE)


def test_a_run_resumed_past_the_entities_by_an_earlier_release_says_the_board_is_not_in_it(world: World) -> None:
    _board_world(world)
    _run_from(world, _checkpointed(world, 'objects'))
    manifest = json.loads(_unzip(world)['manifest.json'])
    assert (manifest['entities']['prioritization']['count'], manifest['prioritization']['note'],
            manifest['not_exported'].get('prioritization')) == (0, entities.ENGAGEMENT_NOT_RUN,
                                                                entities.ENGAGEMENT_NOT_RUN)


def test_ballot_shown_reads_a_reviewer_of_no_known_kind_as_anon() -> None:
    shown = prioritization.ballot_shown({'row_id': ROW, 'reviewer': 'sub-ada', 'impact': True},
                                        frozenset({'impact'}))
    # (a flag is no score: only a number is)
    assert shown == {'row_id': ROW, 'reviewer': prioritization.ANON_REVIEWER}


# ── (8.00.00, G164) The ballots' own partition ─────────────────────────────────────────────────────────────────────

BALLOTS = f'WS#{WS}#PRIORITIZATION_BALLOTS'


def _exported_ballots(world: World) -> list[dict[str, Any]]:
    rows, _manifest = _board(world)
    return sorted((row for row in rows if 'reviewer' in row), key=lambda row: (row['reviewer'], row.get('impact', 0)))


def test_a_ballot_of_the_ballots_partition_goes_out_once_over_its_older_copy(world: World) -> None:
    """Before the marker: a ballot in both partitions goes out once, the new copy's fields over the old one's; one in
    the ballots' partition alone goes out too; the marker never does."""
    _board_world(world)
    world.aggregates.put_item(Item={'pk': BALLOTS, 'sk': f'BALLOT#{ROW}#user:sub-ada', 'row_id': ROW,
                                    'reviewer': 'user:sub-ada', 'updated_at': 'u', 'impact': Decimal(1)})
    world.aggregates.put_item(Item={'pk': BALLOTS, 'sk': f'BALLOT#{ROW}#user:sub-bo', 'row_id': ROW,
                                    'reviewer': 'user:sub-bo', 'updated_at': 'u', 'impact': Decimal(2)})
    ballots = _exported_ballots(world)
    assert ballots == [
        {'row_id': ROW, 'reviewer': prioritization.ANON_REVIEWER, 'updated_at': 't', 'display_name': 'Table 3',
         'confidence': 2},
        {'row_id': ROW, 'reviewer': 'user:sub-ada', 'updated_at': 'u', 'notes': 'Ship it', 'impact': 1, 'reach': 3},
        {'row_id': ROW, 'reviewer': 'user:sub-bo', 'updated_at': 'u', 'impact': 2}]


def test_after_the_marker_only_the_ballots_partition_s_ballots_go_out(world: World) -> None:
    _board_world(world)
    world.aggregates.put_item(Item={'pk': BALLOTS, 'sk': 'MOVED', 'moved_at': 'm'})
    world.aggregates.put_item(Item={'pk': BALLOTS, 'sk': f'BALLOT#{ROW}#user:sub-bo', 'row_id': ROW,
                                    'reviewer': 'user:sub-bo', 'updated_at': 'u', 'impact': Decimal(2)})
    rows, manifest = _board(world)
    assert [row['reviewer'] for row in rows if 'reviewer' in row] == ['user:sub-bo']
    assert not any(row.get('sk') == 'MOVED' or 'moved_at' in row for row in rows)
    assert manifest['entities']['prioritization']['count'] == 4  # the setup, the row, the legacy map, the ballot
