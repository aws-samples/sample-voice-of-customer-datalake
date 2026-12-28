"""Every project delete is recorded BEFORE it runs (8.00.00, G115; TENETS.md D4, D5; shared/delete_audit.py).

Before 8.00.00 a document's, a persona's and a replaced persona's delete wrote its ``AUDIT#delete`` row after the
delete, best effort: a failed write left a delete without its record. Now the row goes first (once per artifact, so
the delete's own retry writes no second row), and a row that cannot be written deletes nothing: the route's 503
(``DeleteNotRecorded``). Against moto, the deployment's project ``proj-1`` with one document and one persona; the
table's puts of a delete record refused (as a throttle or a missing grant would) where a case says so.
"""
from __future__ import annotations

import os
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws
from moto_helpers import pk_sk_table

import projects
from shared.delete_audit import DELETE_NOT_RECORDED, DeleteNotRecorded
from shared.test.delete_record_refusals import RefusingDeleteRecords
from shared.test.delete_record_refusals import delete_records as _records
from shared.test.moto_s3 import create_versioned_bucket

PROJECT = 'proj-1'
PK = f'PROJECT#{PROJECT}'
ACTOR = {'sub': 'sub-owner', 'kind': 'user'}


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        made = pk_sk_table('delete-records-first-projects')
        made.put_item(Item={'pk': PK, 'sk': 'META', 'project_id': PROJECT, 'document_count': 1, 'persona_count': 1})
        made.put_item(Item={'pk': PK, 'sk': 'DOC#d1', 'document_id': 'd1', 'document_type': 'custom',
                            'title': 'Notes', 'content': 'x', 'created_at': '2026-12-01T00:00:00+00:00'})
        made.put_item(Item={'pk': PK, 'sk': 'PERSONA#pe1', 'persona_id': 'pe1', 'name': 'Trail runner'})
        # The raw bucket, empty and versioned as the stack's: a persona's delete lists its avatar objects before its
        # row goes (8.00.00, G117).
        create_versioned_bucket(os.environ['RAW_DATA_BUCKET'])
        with patch.object(projects, 'projects_table', made), \
                patch.object(projects, '_sweep_removed_persona_avatars'):
            yield made


@pytest.fixture
def refusing(table: Any) -> Iterator[Any]:
    """The same table, its delete records refused."""
    with patch.object(projects, 'projects_table', RefusingDeleteRecords(table)):
        yield table


def _row(table: Any, sk: str) -> dict | None:
    return table.get_item(Key={'pk': PK, 'sk': sk}).get('Item')


class TestADocumentsDelete:
    def test_is_recorded_once_before_it_runs(self, table):
        assert projects.delete_document(PROJECT, 'd1', workspace=None, actor=ACTOR) == {'success': True}
        assert _row(table, 'DOC#d1') is None
        assert _records(table) == [('document', f'document#{PROJECT}#d1'),
                                   ('document_revisions', f'document_revisions#{PROJECT}#d1')]

    def test_whose_record_cannot_be_written_deletes_nothing(self, refusing):
        with pytest.raises(DeleteNotRecorded) as refused:
            projects.delete_document(PROJECT, 'd1', workspace=None, actor=ACTOR)
        assert (refused.value.status_code, refused.value.message) == (503, DELETE_NOT_RECORDED)
        assert _row(refusing, 'DOC#d1') is not None
        meta = _row(refusing, 'META')
        assert meta is not None
        assert meta['document_count'] == 1
        assert _records(refusing) == []


class TestAPersonasDelete:
    def test_is_recorded_once_before_it_runs(self, table):
        assert projects.delete_persona(PROJECT, 'pe1', workspace=None, actor=ACTOR) == {'success': True}
        assert _row(table, 'PERSONA#pe1') is None
        assert _records(table) == [('persona', f'persona#{PROJECT}#pe1')]

    def test_whose_record_cannot_be_written_deletes_nothing(self, refusing):
        with pytest.raises(DeleteNotRecorded):
            projects.delete_persona(PROJECT, 'pe1', workspace=None, actor=ACTOR)
        assert _row(refusing, 'PERSONA#pe1') is not None
        meta = _row(refusing, 'META')
        assert meta is not None
        assert meta['persona_count'] == 1
        assert _records(refusing) == []


class TestAReplaceRegeneration:
    def test_records_each_persona_before_it_removes_it(self, table):
        projects._clear_existing_personas(PROJECT, ACTOR, workspace=None)
        assert _row(table, 'PERSONA#pe1') is None
        assert _records(table) == [('persona_replaced', f'persona_replaced#{PROJECT}#pe1')]

    def test_keeps_a_persona_whose_record_cannot_be_written(self, refusing):
        """The replace is best effort per persona: one whose record is refused is kept (counted as failed), never
        deleted without its row."""
        projects._clear_existing_personas(PROJECT, ACTOR, workspace=None)
        assert _row(refusing, 'PERSONA#pe1') is not None
        assert _records(refusing) == []
