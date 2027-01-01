"""REVIEW-3 documents-01, stream R3D (TENETS.md D1, D5): an autonomous writer's save reads the reviews it adds, then
their evidence (up to ``SAVE_EVIDENCE_SECONDS``), then writes. A review an erasure deleted during that read, whose
lineage pass may already have walked the project, was still listed on the new row. The added reviews are read again
once the evidence read is over (shared/document_save_checks.py ``_still_visible``): one gone refuses the save (409
``review_erased``) and nothing is written. Against moto through the functions the routes call (the save-lineage
suite's tables and saver)."""
from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import pytest
import test_document_save_lineage as save_lineage
from test_document_save_lineage import PROJECT, REAL, _saver

from shared.document_save_checks import REVIEW_ERASED
from shared.exceptions import ConflictError

#: The save-lineage suite's moto tables (its fixture).
tables = save_lineage.tables

EARLIER = 'Late deliveries [fb:fb_1].'
#: The writer adds a citation of a review they may see (fb_seen), and quotes the one the document holds.
ADDED = f'{EARLIER} Again late [fb:fb_seen].\n\nOne said "{REAL}".'


def _erasing_saver(feedback: Any, erased: str) -> Any:
    """The autonomous saver whose evidence read deletes ``erased`` first: the erasure's items phase meanwhile."""
    saver = _saver(autonomous=True)
    read = saver.evidence
    if read is None:
        raise ValueError('an autonomous saver reads its evidence')

    def evidence(ids: Sequence[str]) -> list[dict]:
        feedback.delete_item(Key={'pk': 'SOURCE#web', 'sk': f'FEEDBACK#{erased}'})
        return read(ids)

    return replace(saver, evidence=evidence)


def _custom(table: Any) -> dict[str, Any]:
    item = {'pk': f'PROJECT#{PROJECT}', 'sk': 'DOC#c1', 'document_id': 'c1', 'document_type': 'custom',
            'title': 'Notes', 'content': EARLIER, 'input_feedback_ids': ['fb_1'], 'revision': 1}
    table.put_item(Item=item)
    return item


def test_an_edit_adding_a_review_erased_during_its_checks_is_refused_and_writes_nothing(tables):
    from projects import update_document
    projects, feedback = tables
    before = _custom(projects)

    with pytest.raises(ConflictError) as refused:
        update_document(PROJECT, 'c1', {'content': ADDED}, workspace=None, saver=_erasing_saver(feedback, 'fb_seen'))

    assert refused.value.code == REVIEW_ERASED
    assert projects.get_item(Key={'pk': before['pk'], 'sk': before['sk']})['Item'] == before


def test_a_create_adding_a_review_erased_during_its_checks_is_refused(tables):
    from projects import create_document
    projects, feedback = tables

    with pytest.raises(ConflictError) as refused:
        create_document(PROJECT, {'title': 'Notes', 'content': ADDED}, workspace=None,
                        saver=_erasing_saver(feedback, 'fb_seen'))

    assert refused.value.code == REVIEW_ERASED
    rows = projects.query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': f'PROJECT#{PROJECT}'})
    assert [row['sk'] for row in rows['Items']] == ['META']


def test_a_hand_written_prfaq_citing_a_review_erased_during_its_checks_is_refused(tables):
    # (an autonomous writer's PR/FAQ names the reviews it cites, cited_feedback_ids: each read again the same way)
    from projects import create_document
    projects, feedback = tables
    body = {'document_type': 'prfaq', 'title': 'Launch', 'content': ADDED, 'cited_feedback_ids': ['fb_1', 'fb_seen']}

    with pytest.raises(ConflictError) as refused:
        create_document(PROJECT, body, workspace=None, saver=_erasing_saver(feedback, 'fb_seen'))

    assert refused.value.code == REVIEW_ERASED
    rows = projects.query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': f'PROJECT#{PROJECT}'})
    assert [row['sk'] for row in rows['Items']] == ['META']


def test_a_review_the_document_already_listed_is_not_read_again(tables):
    # (only the added reviews are read again: the one it held is the lineage pass's, whatever the read finds)
    from projects import update_document
    projects, feedback = tables
    _custom(projects)

    saved = update_document(PROJECT, 'c1', {'content': ADDED}, workspace=None,
                            saver=_erasing_saver(feedback, 'fb_1'))['document']

    assert saved['input_feedback_ids'] == ['fb_1', 'fb_seen']


def test_a_save_whose_added_reviews_stay_is_stored_with_them(tables):
    from projects import update_document
    projects, _feedback = tables
    _custom(projects)

    saved = update_document(PROJECT, 'c1', {'content': ADDED}, workspace=None,
                            saver=_saver(autonomous=True))['document']

    assert saved['input_feedback_ids'] == ['fb_1', 'fb_seen']
    assert '[fb:fb_seen]' in saved['content']
