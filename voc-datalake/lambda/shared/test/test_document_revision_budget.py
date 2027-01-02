"""Revise from comments within the model's budget (shared/document_revision.py **Budget**, 8.00.00).

A pass's prompt is sized from its parts (the document, the threads, the evidence) with shared/prompt_budget.py, not
cut off at a fixed 60,000 characters: the document and its threads come whole, the oldest resolved threads and then
the evidence reviews are left out when they do not fit (and the prompt says so), and only a document that cannot fit
with its open threads is refused, with the same 400 as before.
"""
from unittest.mock import patch

import pytest

from shared import document_comments as dc
from shared import document_revision as rev
from shared.converse import ConverseResult
from shared.exceptions import ValidationError
from shared.test.revision_fixtures import projects_holding, revision_answer

SERIES_ID = 'ser_' + 'd' * 24
USER = dc.user_author('owner-sub', 'Olive')
#: Today's refusal, word for word up to its reason.
REFUSAL_HEAD = 'This document is too long to revise from comments'
#: A window of 200,000 tokens (Claude's), and one of 32,000 (the smallest a model may have here).
WIDE, NARROW = 200_000, 32_000


def _document(content: str) -> dict:
    return {'pk': 'PROJECT#p1', 'sk': 'PRD#d1', 'document_id': 'd1', 'document_type': 'prd', 'version': 1,
            'title': 'Plan (v1)', 'base_title': 'Plan', 'content': content, 'input_feedback_ids': []}


def _thread(comment_id: str, status: str = dc.STATUS_OPEN, text: str = 'Say what it costs') -> dict:
    return {'comment_id': comment_id, 'status': status, 'author': USER, 'text': text, 'anchor': None,
            'replies': [dc.reply_item(USER, 'Agreed')]}


def _window(tokens: int):
    return patch('shared.prompt_budget.surface_context_window_tokens', return_value=tokens)


def _run(table, document, *, evidence=()):
    prompts = []

    def invoke(prompt, _system):
        prompts.append(prompt)
        return ConverseResult(text=revision_answer(), model_id='global.anthropic.claude-sonnet-5-5')
    result = rev.run_revision(table, project_id='p1', series_id=SERIES_ID, document=document, document_type='prd',
                              wanted=None, outcome=rev.OUTCOME_RECOMMENDATIONS, revise_id='rid1',
                              actor={'sub': 'owner-sub', 'kind': 'user'}, evidence=list(evidence), invoke=invoke,
                              workspace=None)
    return result, prompts


def _put_thread(table, document, text: str, status: str) -> dict:
    item = dc.thread_item(project_id='p1', series_id=SERIES_ID, document=document, author=USER, text=text,
                          anchor=None, extra=None, workspace=None)
    item.update(status=status, replies=[dc.reply_item(USER, 'Agreed')])
    dc.put_thread(table, item, workspace=None)
    return item


def test_a_revision_of_over_60000_characters_that_fits_the_window_is_accepted():
    document = _document('# Plan\n\n' + 'The plan keeps every file in step. ' * 1_715)
    assert len(document['content']) > 60_000
    with projects_holding(document) as table, _window(WIDE):
        _put_thread(table, document, 'Say what it costs', dc.STATUS_RESOLVED)
        rev.require_revisable(document, [_thread('c1')])
        result, prompts = _run(table, document)
    assert len(prompts) == 1
    assert document['content'].strip() in prompts[0]
    assert result['left_out_thread_ids'] == []
    assert 'Left out of this prompt' not in prompts[0]


def test_a_revision_that_cannot_fit_is_refused_with_the_same_error_before_the_model_is_asked():
    document = _document('# Plan\n\n' + 'x' * 40_000)
    with _window(NARROW):
        budget = rev.revision_budget()
        assert budget < 40_000
        with pytest.raises(ValidationError) as refused:
            rev.require_revisable(document, [_thread('c1')])
    assert refused.value.args[0] == rev.TOO_LONG
    assert rev.TOO_LONG.startswith(REFUSAL_HEAD)
    with projects_holding(document) as table, _window(NARROW):
        _put_thread(table, document, 'Say what it costs', dc.STATUS_RESOLVED)
        with pytest.raises(ValidationError, match=REFUSAL_HEAD):
            _run(table, document)


def _fits_exactly(markdown, threads, **left_out) -> int:
    return len(rev.user_prompt(markdown, threads, (), **left_out))


def test_the_oldest_resolved_threads_are_left_out_first_and_the_prompt_says_so():
    markdown = '# Plan\n\nThe plan.'
    old = _thread('c_old', dc.STATUS_RESOLVED, 'An old point ' * 40)
    opened = _thread('c_open', dc.STATUS_OPEN, 'Still open')
    newer = _thread('c_new', dc.STATUS_RESOLVED, 'A newer point')
    budget = _fits_exactly(markdown, [opened, newer], threads_left_out=1)
    fitted = rev.fit_prompt(markdown, [old, opened, newer], (), budget)
    assert [t['comment_id'] for t in fitted.threads] == ['c_open', 'c_new']
    assert fitted.left_out_thread_ids == ['c_old']
    assert 'An old point' not in fitted.text
    assert fitted.text.endswith(rev.left_out_note(1, 0))
    assert len(fitted.text) <= budget
    # all of them fit: none left out, no note
    whole = rev.fit_prompt(markdown, [old, opened, newer], (), 10 ** 6)
    assert (whole.left_out_thread_ids, rev.left_out_note(0, 0)) == ([], '')
    assert 'Left out' not in whole.text


def test_an_open_thread_is_never_left_out_and_the_pass_is_refused_instead():
    markdown = '# Plan\n\nThe plan.'
    opened = _thread('c_open', dc.STATUS_OPEN, 'Still open ' * 50)
    resolved = _thread('c_done', dc.STATUS_RESOLVED, 'Done and dusted ' * 30)
    budget = _fits_exactly(markdown, [opened], threads_left_out=1) - 1
    assert _fits_exactly(markdown, [resolved, opened]) > budget
    with pytest.raises(ValidationError) as refused:
        rev.fit_prompt(markdown, [resolved, opened], (), budget)
    assert refused.value.args[0] == rev.TOO_LONG


def test_the_last_thread_is_kept_even_when_resolved_and_refused_when_it_cannot_fit():
    markdown = '# Plan\n\nThe plan.'
    only = _thread('c_done', dc.STATUS_RESOLVED, 'Done')
    with pytest.raises(ValidationError):
        rev.fit_prompt(markdown, [only], (), _fits_exactly(markdown, [only]) - 1)
    assert rev.fit_prompt(markdown, [only], (), _fits_exactly(markdown, [only])).threads == [only]


def test_evidence_reviews_fill_what_is_left_from_the_first_and_the_prompt_counts_the_rest():
    markdown = '# Plan\n\nThe plan.'
    threads = [_thread('c1')]
    evidence = [{'feedback_id': f'fb{n}', 'original_text': f'Review number {n} ' * 20, 'source_platform': 'web'}
                for n in range(3)]
    budget = len(rev.user_prompt(markdown, threads, evidence[:1], reviews_left_out=2))
    fitted = rev.fit_prompt(markdown, threads, evidence, budget)
    assert fitted.reviews_left_out == 2
    assert '[fb0]' in fitted.text
    assert '[fb1]' not in fitted.text
    assert fitted.text.endswith(rev.left_out_note(0, 2))
    assert '2 evidence reviews' in fitted.text


def test_a_pass_that_left_threads_out_names_them_and_considers_only_the_rest():
    document = _document('# Plan\n\nThe plan.')
    with projects_holding(document) as table:
        old = _put_thread(table, document, 'An old point ' * 40, dc.STATUS_RESOLVED)
        newer = _put_thread(table, document, 'A newer point', dc.STATUS_RESOLVED)
        budget = _fits_exactly(document['content'], [newer], threads_left_out=1)
        with patch.object(rev, 'revision_budget', return_value=budget):
            result, prompts = _run(table, document)
    assert result['left_out_thread_ids'] == [old['comment_id']]
    assert 'An old point' not in prompts[0]
    assert 'T2' not in prompts[0]
    assert rev.left_out_note(1, 0) in prompts[0]
