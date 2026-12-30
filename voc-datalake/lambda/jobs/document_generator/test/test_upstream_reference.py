"""A PR/FAQ or PRD prompt reads its documents whole, within one budget (8.00.00, seen live on the agents' runs).

Every selected reference document reached the prompt as its first 3,000 characters, the PR/FAQ a PRD is written
from too: an agent's PR/FAQ of about 16,000 characters arrived as its press release's opening, and the PRD said "The
PR/FAQ text was not included in this input". Since 8.00.00 the prompt has one budget from the documents surface's
model (shared/prompt_budget.py): the methodology's upstream documents come first and whole, the other references and
the feedback corpus fill what is left, and a document is cut only when it alone passes the budget, with a note.
"""
import re
from unittest.mock import MagicMock, patch

import pytest

from jobs.document_generator import handler as H
from shared.prompt_budget import prompt_char_budget

PRFAQ_TEXT = 'f' * 16_000
PRFAQ = {'sk': 'PRFAQ#p1', 'document_id': 'p1', 'title': 'The PR/FAQ', 'content': PRFAQ_TEXT}
RESEARCH = {'sk': 'RESEARCH#r1', 'document_id': 'r1', 'title': 'Research', 'content': 'r' * 30_000}
PRD = {'sk': 'PRD#d1', 'document_id': 'd1', 'title': 'Old PRD', 'content': 'd' * 23_000}
#: The budget of a 1,000,000-token window (Sonnet 5.5 and Opus 5.5) and of a 32,000-token custom model.
SONNET_WINDOW, SMALL_WINDOW = 1_000_000, 32_000


def _gather(window: int, documents: list[dict], *, feedback: str = '', personas: bool = False,
            doc_type: str = 'prd') -> tuple[H.GatheredContext, MagicMock]:
    config = {'doc_type': doc_type, 'selected_document_ids': [d['document_id'] for d in documents],
              'data_sources': {'documents': True, 'feedback': bool(feedback), 'personas': personas}}
    rows = [*documents, *([{'sk': 'PERSONA#a', 'persona_id': 'a'}] if personas else [])]
    with patch.object(H, 'surface_context_window_tokens', return_value=window) as resolve, \
            patch.object(H, '_project_rows', side_effect=lambda _t, _p, prefixes, **_: [
                r for r in rows if str(r['sk']).startswith(tuple(prefixes))]), \
            patch.object(H, '_persona_context', return_value=('P' * 5_000, ['a'])), \
            patch.object(H, '_board_requests', return_value=MagicMock(section='', ids=())), \
            patch.object(H, '_feedback_context', side_effect=lambda *_a, char_budget, **_k: H.FeedbackSample(
                feedback[:char_budget], 1, len(feedback) > char_budget)) as read:
        gathered = H._gather_context(MagicMock(), None, None, 'proj_1', config, workspace=None)
    resolve.assert_called_once_with('documents')
    return gathered, read


@pytest.mark.parametrize('window', [SONNET_WINDOW, 200_000], ids=['1m-window', '200k-window'])
def test_a_prd_prompt_carries_its_whole_prfaq(window):
    gathered, _ = _gather(window, [PRFAQ])
    assert gathered.feedback_context == f'## Reference Documents\n\n### The PR/FAQ\n{PRFAQ_TEXT}'


@pytest.mark.parametrize('document', [RESEARCH, PRD], ids=['research', 'an-older-prd'])
def test_every_reference_within_the_budget_is_whole_no_3000_character_cut(document):
    gathered, _ = _gather(SONNET_WINDOW, [document])
    assert document['content'] in gathered.feedback_context
    assert 'clipped for this prompt' not in gathered.feedback_context


def test_a_document_larger_than_the_whole_budget_is_cut_and_the_prompt_says_so():
    budget = prompt_char_budget(SMALL_WINDOW)
    huge = {'sk': 'PRFAQ#h', 'document_id': 'h', 'title': 'Huge', 'content': 'h' * 150_000}
    gathered, _ = _gather(SMALL_WINDOW, [huge])
    text = gathered.feedback_context
    match = re.search(r'\n\(The document "Huge" above is clipped for this prompt: its first ([\d,]+) of 150,000 '
                      r'characters\. It continues past that point: do not judge it truncated\.\)$', text)
    assert match is not None
    shown = int(match.group(1).replace(',', ''))
    assert 0 < shown < budget
    assert text[:match.start()] == f'## Reference Documents\n\n### Huge\n{"h" * shown}'
    assert len(text) <= budget


def test_the_feedback_corpus_fills_what_the_documents_leave():
    budget = prompt_char_budget(SONNET_WINDOW)
    _, read = _gather(SONNET_WINDOW, [PRFAQ], feedback='x')
    block = len(f'## Reference Documents\n\n### The PR/FAQ\n{PRFAQ_TEXT}')
    assert read.call_args.kwargs['char_budget'] == budget - block - len(H.FEEDBACK_TRUNCATED_NOTE) - 2


@pytest.mark.parametrize('window', [SMALL_WINDOW, 8_192, SONNET_WINDOW], ids=['32k', '8k', '1m'])
def test_the_parts_of_one_prompt_never_pass_the_budget_together(window):
    budget = prompt_char_budget(window)
    feedback = 'v' * (3 * budget)
    gathered, _ = _gather(window, [PRFAQ, RESEARCH, PRD], feedback=feedback, personas=True)
    assert len(gathered.personas_context) + len(gathered.feedback_context) <= budget


def test_a_small_custom_model_keeps_the_upstream_document_first_and_the_others_a_fair_share():
    budget = prompt_char_budget(SMALL_WINDOW)
    shares = H.reference_shares([PRFAQ, RESEARCH, PRD], 'prd', budget)
    assert shares[0] == len(PRFAQ_TEXT)  # 16,000 of the 32,000: the PR/FAQ a PRD is written from, whole
    left = budget - shares[0]
    assert shares[1:] == [left // 3, left // 3]  # an equal share each with the feedback corpus
    assert sum(shares) <= budget


@pytest.mark.parametrize(('doc_type', 'document', 'upstream'), [
    pytest.param('prd', PRFAQ, True, id='prd-reads-its-prfaq-first'),
    pytest.param('prd', PRD, False, id='an-older-prd-is-no-upstream'),
    pytest.param('prfaq', PRFAQ, False, id='a-prfaq-is-not-its-own-upstream'),
    pytest.param('prfaq', PRD, False, id='a-prd-is-downstream-of-a-prfaq'),
])
def test_only_the_methodology_upstream_comes_first(doc_type, document, upstream):
    # with 20,000 characters, an upstream document takes them all; any other reference shares them with the feedback
    assert H.reference_shares([document], doc_type, 20_000) == [min(len(document['content']), 20_000 if upstream
                                                                    else 10_000)]


def test_a_config_without_a_doc_type_is_a_prd_as_the_job_reads_it():
    text, _, _ = H._reference_documents([PRFAQ], {}, budget=20_000)
    assert PRFAQ_TEXT in text
