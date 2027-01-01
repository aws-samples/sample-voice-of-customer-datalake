"""A save that read a document before an erasure's lineage pass changed it is refused (REVIEW-3 documents-01;
TENETS.md D1, D5; shared/document_history.py ``_unmarked_since``).

A save writes the ``input_feedback_ids`` of the row it read, and a managed edit makes its version from that row. The
pass (jobs/retention/lineage.py ``mark_artifact``) takes an erased id out of the row's list and text and marks the
row, but changes neither its ``revision`` nor its series' counter, so the save's own conditions held and it wrote the
erased id (and its citation) back. The save is now conditioned on the row's mark as it read it. Against moto, with the
pass's real update run between the save's read and its write.
"""
from collections.abc import Iterator
from typing import Any

import pytest
from moto import mock_aws
from moto_helpers import pk_sk_table

from jobs.retention import lineage
from shared.document_history import ERASED_MARK_FIELD, edit_document, restore_document_version
from shared.document_versions import persist_versioned_document
from shared.exceptions import ConflictError

PROJECT = 'proj-1'
NOW = '2026-05-01T00:00:00+00:00'
TEXT = 'Shipping is slow [fb:fb_1], and the box was torn [fb:fb_2].'
RUN = {'run_id': 'run_erase', 'job_id': 'er_0123456789ab', 'mode': 'erase'}


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        projects_table = pk_sk_table('race-projects')
        projects_table.put_item(Item={'pk': f'PROJECT#{PROJECT}', 'sk': 'META', 'project_id': PROJECT,
                                      'document_count': 0})
        yield projects_table


def _row(table: Any, sk: str) -> dict:
    return table.get_item(Key={'pk': f'PROJECT#{PROJECT}', 'sk': sk}, ConsistentRead=True)['Item']


def _custom(table: Any, **extra: Any) -> dict:
    item = {'pk': f'PROJECT#{PROJECT}', 'sk': 'DOC#doc_1', 'document_id': 'doc_1', 'document_type': 'custom',
            'title': 'Notes', 'content': TEXT, 'created_at': '2026-04-01T00:00:00+00:00',
            'input_feedback_ids': ['fb_1', 'fb_2'], **extra}
    table.put_item(Item=item)
    return _row(table, 'DOC#doc_1')


def _prd(table: Any) -> dict:
    return persist_versioned_document(table, PROJECT, 'prd', 'Launch', 'job_1', {
        'content': TEXT, 'created_at': '2026-04-01T00:00:00+00:00', 'input_feedback_ids': ['fb_1', 'fb_2'],
    }, workspace=None)


def _erase_fb_2(table: Any, row: dict) -> bool:
    """The erasure's lineage pass on the row as it is now (its real update): whether it marked the row."""
    return lineage.mark_artifact(table, _row(table, row['sk']), {'fb_2'}, RUN)


class TestAnUnmanagedSave:
    def test_is_refused_when_the_pass_changed_the_row_after_the_read(self, table):
        read = _custom(table)
        assert _erase_fb_2(table, read)

        with pytest.raises(ConflictError):
            edit_document(table, PROJECT, read, {'content': f'{TEXT} More.'}, now=NOW, workspace=None,
                          lineage=['fb_1', 'fb_2'])

        stored = _row(table, 'DOC#doc_1')
        assert stored['input_feedback_ids'] == ['fb_1']
        assert 'fb_2' not in stored['content']

    def test_a_restore_is_refused_the_same_way(self, table):
        read = _custom(table)
        edit_document(table, PROJECT, read, {'content': 'Second draft.'}, now=NOW, workspace=None)
        read = _row(table, 'DOC#doc_1')
        assert _erase_fb_2(table, read)

        with pytest.raises(ConflictError):
            restore_document_version(table, PROJECT, read, 'r1', {}, now=NOW, workspace=None)

    def test_goes_through_on_a_row_the_pass_marked_before_the_read(self, table):
        assert _erase_fb_2(table, _custom(table))
        read = _row(table, 'DOC#doc_1')

        saved = edit_document(table, PROJECT, read, {'content': 'Shipping is slow [fb:fb_1]. More.'}, now=NOW,
                              workspace=None, lineage=['fb_1'])['document']

        assert saved['revision'] == 2
        assert _row(table, 'DOC#doc_1')['input_feedback_ids'] == ['fb_1']


class TestAManagedSave:
    def test_is_refused_when_the_pass_marked_its_source_after_the_read(self, table):
        read = _prd(table)
        assert _erase_fb_2(table, read)

        with pytest.raises(ConflictError):
            edit_document(table, PROJECT, read, {'content': f'{TEXT} More.', 'edit_id': 'save-1'}, now=NOW,
                          workspace=None, lineage=['fb_1', 'fb_2'])

        assert {item.get('version') for item in table.scan()['Items'] if 'version' in item} == {1}
        assert _row(table, 'META')['document_count'] == 1

    def test_goes_through_on_a_source_the_pass_marked_before_the_read(self, table):
        generated = _prd(table)
        assert _erase_fb_2(table, generated)
        read = _row(table, generated['sk'])

        saved = edit_document(table, PROJECT, read, {'content': 'Shipping is slow [fb:fb_1].', 'edit_id': 'save-2'},
                              now=NOW, workspace=None)['document']

        assert saved['version'] == 2
        assert saved['input_feedback_ids'] == ['fb_1']


def test_the_save_checks_the_mark_the_lineage_pass_sets():
    assert lineage.MARK_FIELD == ERASED_MARK_FIELD
