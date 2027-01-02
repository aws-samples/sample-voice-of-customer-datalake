"""8.00.00 (Q5): an autonomous writer's custom document (an MCP client's ``documents_create`` / ``documents_update``, a
plan step, an agent's ``custom_llm`` node) has its quotations checked as a PR/FAQ's or PRD's save is
(shared/document_save_checks.py, Q4), against moto through the functions the routes call. A custom document stores no
methodology block, so no counts are kept; a person's text is never marked."""
from typing import Any

import test_document_save_lineage as save_lineage
from test_document_save_lineage import INVENTED, MARK, PROJECT, REAL, _edit, _saver

#: The save-lineage suite's moto tables (its fixture).
tables = save_lineage.tables

CITED = 'Late deliveries [fb:fb_1].'
DRAFT = f'{CITED}\n\nOne said "{REAL}".\n\nVoice: "{INVENTED}".'


def _create(content: str, *, autonomous: bool) -> dict:
    from projects import create_document
    return create_document(PROJECT, {'title': 'Notes', 'content': content}, workspace=None,
                           saver=_saver(autonomous=autonomous))['document']


def _custom(table: Any, sk: str, **fields: Any) -> str:
    document_id = sk.split('#', 1)[1]
    table.put_item(Item={'pk': f'PROJECT#{PROJECT}', 'sk': sk, 'document_id': document_id, 'title': 'Notes',
                         'content': CITED, 'input_feedback_ids': ['fb_1'], **fields})
    return document_id


def test_an_autonomous_custom_create_checks_its_quotations(tables):
    created = _create(DRAFT, autonomous=True)
    assert f'"{REAL}"[fb:fb_1].' in created['content']
    assert f'"{INVENTED}" {MARK}' in created['content']
    assert created['input_feedback_ids'] == ['fb_1']
    assert 'methodology' not in created
    stored = tables[0].get_item(Key={'pk': created['pk'], 'sk': created['sk']})['Item']
    assert stored['content'] == created['content']


def test_an_autonomous_custom_edit_checks_its_quotations_and_adds_no_block(tables):
    document_id = _custom(tables[0], 'DOC#c1', document_type='custom')
    saved = _edit(document_id, DRAFT, autonomous=True)
    assert f'"{REAL}"[fb:fb_1].' in saved['content']
    assert f'"{INVENTED}" {MARK}' in saved['content']
    assert 'methodology' not in saved


def test_the_oldest_custom_documents_naming_no_type_are_checked_too(tables):
    document_id = _custom(tables[0], 'DOC#c0')
    assert f'"{INVENTED}" {MARK}' in _edit(document_id, DRAFT, autonomous=True)['content']


def test_a_persons_custom_text_is_never_marked(tables):
    created = _create(DRAFT, autonomous=False)
    assert created['content'] == DRAFT
    document_id = _custom(tables[0], 'DOC#c2', document_type='custom')
    assert _edit(document_id, DRAFT)['content'] == DRAFT


def test_a_research_document_is_not_judged(tables):
    """The check covers the free-text documents the AI-writing gate covers; research is AI-backed by design."""
    document_id = _custom(tables[0], 'RESEARCH#r1', document_type='research')
    assert _edit(document_id, DRAFT, autonomous=True)['content'] == DRAFT
