"""8.00.00 (Q5): ``POST /projects/{id}/documents/{document_id}/quote-check`` (api/projects.py ``check_document_text``),
against moto. The assistant's ``update_document`` card is model text a person approves: the card shows this route's
answer, the text with its quotations checked as an autonomous writer's save checks them (shared/document_save_checks.py),
and the person's approved save then stores that exact text (tenet 3: approval is for the exact write)."""
import re
from pathlib import Path
from typing import Any

import pytest
import test_document_save_lineage as save_lineage
from test_document_save_lineage import HIDDEN, INVENTED, MARK, PROJECT, REAL, _prd, _saver

from shared.exceptions import ValidationError

#: The save-lineage suite's moto tables (its fixture), shared so both suites read the same world.
tables = save_lineage.tables


def _check(document_id: str, content: str, **saver: Any) -> dict:
    from projects import check_document_text
    return check_document_text(PROJECT, document_id, {'content': content}, workspace=None,
                               saver=_saver(autonomous=True, **saver))


def _rows(table: Any) -> list[dict]:
    return sorted(table.scan()['Items'], key=lambda row: (row['pk'], row['sk']))


#: A text with a real review's quotation, cited, and an invented one.
TWO_QUOTES = f'Slow [fb:fb_1].\n\nOne said "{REAL}".\n\nAnother: "{INVENTED}".'


def _assert_one_kept_one_marked(answer: dict) -> None:
    """``TWO_QUOTES`` checked: the real quotation kept with its citation, the invented one marked, both counted."""
    assert f'"{REAL}"[fb:fb_1].' in answer['content']
    assert f'"{INVENTED}" {MARK}' in answer['content']
    assert answer['quotes'] == {'checked': 2, 'verbatim': 1, 'illustrative': 1, 'carried': 0}


def test_the_preview_checks_the_quotations_and_writes_nothing(tables):
    v1 = _prd(tables[0], 'Slow [fb:fb_1].', ['fb_1'])
    before = _rows(tables[0])

    answer = _check(v1['document_id'], TWO_QUOTES)

    _assert_one_kept_one_marked(answer)
    assert _rows(tables[0]) == before


def test_a_quotation_of_a_review_hidden_from_the_caller_is_marked(tables):
    v1 = _prd(tables[0], 'Refunds.', ['fb_1', 'fb_hidden'])
    answer = _check(v1['document_id'], f'They wrote "{HIDDEN}".')
    assert f'"{HIDDEN}" {MARK}' in answer['content']
    assert 'fb_hidden' not in answer['content']


def test_the_persons_approved_save_stores_exactly_the_text_the_card_showed(tables):
    from projects import update_document
    v1 = _prd(tables[0], 'Slow [fb:fb_1].', ['fb_1'])
    shown = _check(v1['document_id'], f'Slow [fb:fb_1].\n\nOne said "{REAL}".\n\nAnother: "{INVENTED}".')['content']

    saved = update_document(PROJECT, v1['document_id'], {'content': shown}, workspace=None,
                            saver=_saver())['document']

    assert saved['content'] == shown
    assert 'quotes' not in saved['methodology']


def test_an_unchanged_text_comes_back_as_it_is_and_is_not_counted(tables):
    v1 = _prd(tables[0], f'Voice: "{INVENTED}"', ['fb_1'])
    answer = _check(v1['document_id'], f'Voice: "{INVENTED}"')
    assert answer == {'success': True, 'content': f'Voice: "{INVENTED}"', 'quotes': None}


def test_a_focus_groups_text_keeps_to_its_own_reviews_and_is_not_judged(tables):
    tables[0].put_item(Item={'pk': f'PROJECT#{PROJECT}', 'sk': 'DOC#fg', 'document_id': 'fg',
                             'document_type': 'focus_group', 'content': 'Ada: late [fb:fb_1].',
                             'input_feedback_ids': ['fb_1']})
    answer = _check('fg', f'Ada: late [fb:fb_1] and "{INVENTED}"[fb:fb_seen]')
    assert answer['content'] == f'Ada: late [fb:fb_1] and "{INVENTED}"'
    assert answer['quotes'] is None


@pytest.mark.parametrize('content', ['', 7, 'x' * 200_001])
def test_a_missing_or_oversized_text_is_a_400(tables, content):
    v1 = _prd(tables[0], 'Slow.', ['fb_1'])
    from projects import check_document_text
    with pytest.raises(ValidationError):
        check_document_text(PROJECT, v1['document_id'], {'content': content}, workspace=None,
                            saver=_saver(autonomous=True))


def test_a_prototype_is_refused(tables):
    tables[0].put_item(Item={'pk': f'PROJECT#{PROJECT}', 'sk': 'PROTOTYPE#pt', 'document_id': 'pt',
                             'document_type': 'prototype'})
    with pytest.raises(ValidationError):
        _check('pt', 'new text')


def test_the_text_bound_is_the_assistant_tools():
    """The card's text is at most the tool's ``MAX_CONTENT_CHARS``: a bound below it would refuse a valid card."""
    from projects import MAX_CHECKED_TEXT_CHARS
    source = (Path(__file__).resolve().parents[2] / 'stream' / 'src' / 'assistant' / 'tools' / 'client'
              / 'project.ts').read_text(encoding='utf-8')
    found = re.search(r'const MAX_CONTENT_CHARS = ([\d_]+);', source)
    assert found is not None
    assert int(found.group(1).replace('_', '')) == MAX_CHECKED_TEXT_CHARS


# ── (REVIEW-3 documents-01) A new custom document's text: POST /projects/{id}/documents/quote-check ──────────────

def _check_new(content: object) -> dict:
    from projects import check_new_document_text
    return check_new_document_text(PROJECT, {'content': content}, saver=_saver(autonomous=True))


def test_a_new_documents_text_is_checked_as_the_create_would_store_it_and_nothing_is_written(tables):
    before = _rows(tables[0])

    answer = _check_new(TWO_QUOTES)

    assert answer['project_id'] == PROJECT
    _assert_one_kept_one_marked(answer)
    assert _rows(tables[0]) == before


@pytest.mark.usefixtures('tables')
def test_a_new_documents_citation_of_a_hidden_review_goes_and_its_quotation_is_marked():
    answer = _check_new(f'They wrote "{HIDDEN}"[fb:fb_hidden].')
    assert 'fb_hidden' not in answer['content']
    assert f'"{HIDDEN}" {MARK}' in answer['content']


@pytest.mark.usefixtures('tables')
def test_the_persons_approved_create_stores_exactly_the_text_the_card_showed():
    from projects import create_document
    shown = _check_new(f'Slow [fb:fb_1].\n\nOne said "{REAL}".\n\nAnother: "{INVENTED}".')['content']

    created = create_document(PROJECT, {'title': 'Summary', 'content': shown}, workspace=None,
                              saver=_saver())['document']

    assert created['content'] == shown
    assert created['input_feedback_ids'] == ['fb_1']


@pytest.mark.usefixtures('tables')
@pytest.mark.parametrize('content', ['', 7, 'x' * 200_001])
def test_a_missing_or_oversized_new_text_is_a_400(content):
    with pytest.raises(ValidationError):
        _check_new(content)
