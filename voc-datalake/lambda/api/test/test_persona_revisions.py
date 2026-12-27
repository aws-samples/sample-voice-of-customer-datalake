"""A persona edit keeps the persona it replaces (TENETS.md D1, 8.00.00: shared/persona_history.py), against moto.

Each edit that changes the persona saves it as it was, ``PERSONA_REVISION#{persona_id}#{revision:06d}`` in the
project's version partition, in one transaction with the edit conditioned on the revision read; a research note's
author never reaches a revision; the persona's delete takes its revisions with it; a workspace's persona keeps its
revisions in the workspace's own version partition.
"""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import patch

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

import projects
from shared import persona_history
from shared.exceptions import ConflictError, NotFoundError
from shared.project_keys import persona_revisions_prefix, project_pk, version_partition_key
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

WS = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
PROJECT, PERSONA = 'proj_20260101000000_a1b2c3d4', 'persona_1'
NOTE = {'note_id': 'note_1', 'text': 'Prefers email', 'author': 'ada@example.com', 'created_at': '2026-01-02'}


@pytest.fixture
def table() -> Iterator[object]:
    with mock_aws():
        table = create_pk_sk_table('projects', boto3.resource('dynamodb', region_name='us-east-1'))
        with patch.object(projects, 'projects_table', table):
            yield table


def _seed(table, workspace: WorkspaceScope | None = None) -> None:
    table.put_item(Item={'pk': project_pk(PROJECT, workspace=workspace), 'sk': f'PERSONA#{PERSONA}',
                         'persona_id': PERSONA, 'name': 'Ada', 'tagline': 'First', 'research_notes': [NOTE],
                         'created_at': '2026-01-01', 'updated_at': '2026-01-01'})


def _persona(table, workspace: WorkspaceScope | None = None) -> dict:
    return table.get_item(Key={'pk': project_pk(PROJECT, workspace=workspace), 'sk': f'PERSONA#{PERSONA}'})['Item']


def _revisions(table, workspace: WorkspaceScope | None = None) -> list[dict]:
    return table.query(KeyConditionExpression=Key('pk').eq(version_partition_key(PROJECT, workspace=workspace))
                       & Key('sk').begins_with(persona_revisions_prefix(PERSONA)))['Items']


def test_each_edit_keeps_the_persona_it_replaces(table):
    _seed(table)
    projects.update_persona(PROJECT, PERSONA, {'tagline': 'Second'}, workspace=None)
    projects.update_persona(PROJECT, PERSONA, {'tagline': 'Third', 'name': 'Ada M'}, workspace=None)

    assert (_persona(table)['tagline'], _persona(table)['revision']) == ('Third', 3)
    first, second = _revisions(table)
    assert (first['sk'], first['revision'], first['persona']['tagline']) == (
        f'{persona_revisions_prefix(PERSONA)}000001', 1, 'First')
    assert (second['revision'], second['persona']['tagline'], second['persona']['name']) == (2, 'Second', 'Ada')
    assert first['saved_at'] == '2026-01-01'
    assert 'pk' not in first['persona']
    assert 'sk' not in first['persona']


def test_an_edit_that_changes_nothing_keeps_nothing(table):
    _seed(table)
    projects.update_persona(PROJECT, PERSONA, {'tagline': 'First'}, workspace=None)
    assert _revisions(table) == []
    assert 'revision' not in _persona(table)


def test_a_kept_research_note_holds_its_text_never_its_author(table):
    _seed(table)
    projects.update_persona(PROJECT, PERSONA, {'research_notes': []}, workspace=None)
    [kept] = _revisions(table)
    assert kept['persona']['research_notes'] == [{k: v for k, v in NOTE.items() if k != 'author'}]
    assert 'ada@example.com' not in str(kept)


def test_an_edit_racing_another_is_its_409_and_writes_nothing(table):
    _seed(table)
    stale = _persona(table)
    projects.update_persona(PROJECT, PERSONA, {'tagline': 'Second'}, workspace=None)  # lands between read and write
    with pytest.raises(ConflictError):
        persona_history.replace_persona(table, PROJECT, PERSONA, stale, {'tagline': 'Lost'}, now='2026-01-03',
                                        workspace=None)
    assert _persona(table)['tagline'] == 'Second'
    assert len(_revisions(table)) == 1


def test_an_edit_of_a_persona_deleted_meanwhile_is_its_404(table):
    _seed(table)
    stale = _persona(table)
    table.delete_item(Key={'pk': stale['pk'], 'sk': stale['sk']})
    with pytest.raises(NotFoundError):
        persona_history.replace_persona(table, PROJECT, PERSONA, stale, {'tagline': 'x'}, now='2026-01-03',
                                        workspace=None)
    assert _revisions(table) == []


def test_a_persona_delete_takes_its_revisions(table):
    _seed(table)
    projects.update_persona(PROJECT, PERSONA, {'tagline': 'Second'}, workspace=None)
    assert _revisions(table)
    projects._delete_persona_revisions(PROJECT, [PERSONA], workspace=None)
    assert _revisions(table) == []


def test_a_workspaces_persona_keeps_its_revisions_in_its_own_partition(table):
    _seed(table, WS)
    projects.update_persona(PROJECT, PERSONA, {'tagline': 'Second'}, workspace=WS)
    [kept] = _revisions(table, WS)
    assert kept['pk'] == version_partition_key(PROJECT, workspace=WS)
    assert kept['persona']['tagline'] == 'First'
    assert _revisions(table) == []
    persona_history.delete_revisions(table, PROJECT, PERSONA, workspace=WS)
    assert _revisions(table, WS) == []
