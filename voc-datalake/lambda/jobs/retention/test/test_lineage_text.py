"""voc-retention's lineage passes reach a document by the reviews its TEXT cites (8.00.00, Q5; jobs/retention/
lineage_text.py; TENETS.md D1, D4, D5), on moto: a document stored before Q4 may cite a review (``[fb:<id>]``) its
row does not list. The erased citation leaves the text, the id joins no list, and the mark counts it once."""
from __future__ import annotations

from typing import Any, Final

from jobs.retention import lineage, lineage_text, runs
from jobs.retention.test.test_lineage_fields import (
    PROJECT,
    A,
    _deployment_step,
    _register,
    _to_the_end,
    _tombstone,
    _workspace_step,
)
from jobs.retention.test.test_project_erasure import _run
from jobs.retention.test.test_workspace_erasure import WS
from shared.project_keys import project_pk
from shared.ws_repo import WorkspaceScope

OLD_PRD: Final = 'Checkout is slow [fb:f1] and the app crashes [fb:f2].'


def _document(aws, scope: WorkspaceScope | None, **fields: Any) -> dict[str, str]:
    _register(aws, scope)
    key = {'pk': project_pk(PROJECT, workspace=scope), 'sk': 'PRD#doc_old'}
    aws['projects'].put_item(Item={**key, 'document_type': 'prd', **fields})
    return key


def _deployment_pass(aws, sources: tuple[str, ...] = ('web',)) -> dict[str, Any]:
    return _to_the_end(aws, _deployment_step, {**_run(), 'erased_sources': list(sources)}, None)


class TestAnOlderDocumentCitingInItsTextOnly:
    def test_the_deployments_pass_reaches_it_and_takes_the_citation_out(self, aws):
        key = _document(aws, None, content=OLD_PRD)
        _tombstone(aws, 'web', 'f1')

        run = _deployment_pass(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        assert row['content'] == 'Checkout is slow and the app crashes [fb:f2].'
        assert 'input_feedback_ids' not in row
        assert row['erased_evidence']['count'] == 1
        assert run['artifacts_marked'] == 1

    def test_a_workspaces_pass_reaches_it_by_its_own_tombstones(self, aws):
        key = _document(aws, A, content=OLD_PRD)
        _document(aws, None, content=OLD_PRD)   # the deployment's document of the same project id: not this workspace's
        _tombstone(aws, 'web', 'f2', A)
        run = {**_run(), 'erased_sources': ['web'], runs.LINEAGE_WORKSPACES: [WS]}

        run = _to_the_end(aws, _workspace_step, run, None)

        row = aws['projects'].get_item(Key=key)['Item']
        assert (row['content'], row['erased_evidence']['count']) == ('Checkout is slow [fb:f1] and the app crashes.', 1)
        deployment = aws['projects'].get_item(Key={**key, 'pk': project_pk(PROJECT, workspace=None)})['Item']
        assert (deployment['content'], 'erased_evidence' in deployment) == (OLD_PRD, False)
        assert run['artifacts_marked'] == 1

    def test_a_row_citing_only_in_an_analysis_step_is_reached(self, aws):
        """REVIEW-3 retention-01: the filter read ``content`` alone, so a row listing nothing whose only citation is
        in an ``analysis`` step (which ``text_cited_ids`` reads) never reached the pass."""
        key = _document(aws, None, content='Checkout is slow.', analysis={'step1': 'Slow checkout [fb:f1] here.'})
        _tombstone(aws, 'web', 'f1')

        run = _deployment_pass(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        assert (row['analysis'], row['erased_evidence']['count']) == ({'step1': 'Slow checkout here.'}, 1)
        assert run['artifacts_marked'] == 1

    def test_a_text_citing_no_erased_review_is_left_alone(self, aws):
        key = _document(aws, None, content=OLD_PRD)
        _tombstone(aws, 'web', 'f9')

        run = _deployment_pass(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        assert (row['content'], 'erased_evidence' in row, run['artifacts_marked']) == (OLD_PRD, False, 0)

    def test_a_second_run_finds_nothing_more_to_mark(self, aws):
        """The citation is gone, so a later run erasing from the same source does not count the id again."""
        key = _document(aws, None, content=OLD_PRD)
        _tombstone(aws, 'web', 'f1')
        _deployment_pass(aws)

        run = _deployment_pass(aws)

        assert aws['projects'].get_item(Key=key)['Item']['erased_evidence']['count'] == 1
        assert run['artifacts_marked'] == 0


class TestAListedAndCitedReview:
    def test_it_leaves_the_list_and_the_text_and_counts_once(self, aws):
        key = _document(aws, None, content=OLD_PRD, input_feedback_ids=['f1', 'f3'],
                        analysis={'problem': 'Slow [fb:f1].', 'steps': 2})
        _tombstone(aws, 'web', 'f1')

        _deployment_pass(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        assert row['input_feedback_ids'] == ['f3']
        assert row['content'] == 'Checkout is slow and the app crashes [fb:f2].'
        assert row['analysis'] == {'problem': 'Slow.', 'steps': 2}
        assert row['erased_evidence']['count'] == 1


class TestTheErasedReviewsQuotation:
    """(Q6) The quotation an erased review's citation attributes goes with the citation: its words are the erased
    person's."""

    def test_it_is_replaced_and_counted_the_kept_reviews_quote_stays(self, aws):
        text = ('A customer wrote "It crashes every time I open the app" [fb:f1] and another '
                '"Checkout takes far too long for me" [fb:f2].')
        key = _document(aws, None, content=text, input_feedback_ids=['f1', 'f2'])
        _tombstone(aws, 'web', 'f1')

        _deployment_pass(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        assert row['content'] == ('A customer wrote [quote removed: the review was erased] and another '
                                  '"Checkout takes far too long for me" [fb:f2].')
        assert (row['erased_evidence']['count'], row['erased_evidence']['quotes_removed']) == (1, 1)

    def test_a_short_quote_goes_too_and_the_same_words_uncited_elsewhere(self, aws):
        key = _document(aws, None, content='They call it "a nightmare" [fb:f1].\n\n> "a nightmare"',
                        analysis={'problem': 'Users said "a nightmare" [fb:f1].'})
        _tombstone(aws, 'web', 'f1')

        _deployment_pass(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        placeholder = lineage_text.ERASED_QUOTE_MARKERS['en']
        assert row['content'] == f'They call it {placeholder}.\n\n> {placeholder}'
        assert row['analysis'] == {'problem': f'Users said {placeholder}.'}
        # One wording, counted once though it stood in three places.
        assert row['erased_evidence']['quotes_removed'] == 1

    def test_the_same_words_a_kept_review_is_cited_for_stay(self):
        row = {'content': '"too slow to use" [fb:f1] and "too slow to use" [fb:f2]'}

        update = lineage_text.text_update(row, {'f1'})

        assert update.values[':newtc'] == '[quote removed: the review was erased] and "too slow to use" [fb:f2]'

    def test_a_run_of_citations_with_one_erased_removes_the_quote(self):
        update = lineage_text.text_update({'content': 'Said "it never loads" [fb:f2] [fb:f1].'}, {'f1'})

        assert update.values[':newtc'] == 'Said [quote removed: the review was erased] [fb:f2].'

    def test_the_placeholder_follows_the_documents_language(self):
        row = {'content': 'Un cliente: "la app se cierra sola" [fb:f1]. "Otra frase" (cita ilustrativa)'}

        update = lineage_text.text_update(row, {'f1'})

        assert update.values[':newtc'].startswith('Un cliente: [cita eliminada: la reseña fue borrada].')

    def test_a_quote_in_code_is_not_read(self):
        row = {'content': 'Run `echo "a" [fb:f1]` now.'}

        assert lineage_text.text_update(row, {'f1'}).quotes == 0

    def test_a_later_run_adds_to_the_count_and_keeps_the_earlier(self, aws):
        key = _document(aws, None, content='"first quote of the review" [fb:f1] "second one here too" [fb:f3]')
        _tombstone(aws, 'web', 'f1')
        _deployment_pass(aws)
        _tombstone(aws, 'web', 'f3')

        _deployment_pass(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        placeholder = lineage_text.ERASED_QUOTE_MARKERS['en']
        assert row['content'] == f'{placeholder} {placeholder}'
        assert (row['erased_evidence']['count'], row['erased_evidence']['quotes_removed']) == (2, 2)



def _scrubbed(content: str, erased: frozenset[str] = frozenset({'f1'})) -> str:
    """The content a mark would write (the content as read when nothing changes)."""
    return lineage_text.text_update({'content': content}, erased).values.get(':newtc', content)


PLACEHOLDER: Final = lineage_text.ERASED_QUOTE_MARKERS['en']


class TestAnAttributedQuotation:
    """(Q7) A short attribution between the quotation and its citation still attributes it."""

    def test_the_erased_reviews_quote_goes_past_a_short_attribution(self):
        assert _scrubbed('Said "it crashes at checkout", a customer wrote [fb:f1].') == (
            f'Said {PLACEHOLDER}, a customer wrote.')

    def test_a_kept_reviews_attributed_quote_stays(self):
        text = 'Said "it crashes at checkout" said a customer [fb:f2] and slow pages [fb:f1].'

        assert _scrubbed(text) == 'Said "it crashes at checkout" said a customer [fb:f2] and slow pages.'

    def test_a_run_behind_the_attribution_with_one_erased_removes_the_quote(self):
        assert _scrubbed('"it crashes" said a customer [fb:f2] [fb:f1].') == f'{PLACEHOLDER} said a customer [fb:f2].'

    def test_a_gap_longer_than_the_bound_or_past_a_sentence_end_attributes_nothing(self):
        seven = ' '.join(['word'] * (lineage_text.MAX_ATTRIBUTION_WORDS + 1))

        assert _scrubbed(f'"it crashes" {seven} [fb:f1]') == f'"it crashes" {seven}'
        assert _scrubbed('"it crashes". A customer [fb:f1]') == '"it crashes". A customer'


class TestACitedBlockquote:
    """(Q7) A Markdown blockquote its citation ends is that review's words."""

    def test_a_line_ending_with_the_erased_citation_is_replaced(self):
        assert _scrubbed('Intro.\n\n> It crashes every time I pay [fb:f1]\n\nMore.') == (
            f'Intro.\n\n> {PLACEHOLDER}\n\nMore.')

    def test_a_block_the_next_lines_citation_follows_is_replaced_whole(self):
        replaced = _scrubbed('> It crashes every time\n> I try to pay\n[fb:f1]\n\nMore.')

        assert (replaced.startswith(f'> {PLACEHOLDER}\n'), 'crashes' in replaced) == (True, False)

    def test_each_line_is_its_own_quote_and_a_kept_reviews_stays(self):
        assert _scrubbed('> Checkout is slow [fb:f2]\n> It crashes when I pay [fb:f1]') == (
            f'> Checkout is slow [fb:f2]\n> {PLACEHOLDER}')

    def test_a_blockquote_citing_mid_text_or_in_code_is_not_a_quote(self):
        assert _scrubbed('> Slow [fb:f2] and it crashes [fb:f1]') == '> Slow [fb:f2] and it crashes'
        assert _scrubbed('```\n> it crashes [fb:f1]\n```') == '```\n> it crashes\n```'

    def test_its_words_quoted_again_uncited_go_too_and_count_once(self):
        update = lineage_text.text_update(
            {'content': '> It crashes when I pay [fb:f1]\n\nAs they said, "It crashes when I pay".'}, {'f1'})

        assert (update.values[':newtc'], update.quotes) == (
            f'> {PLACEHOLDER}\n\nAs they said, {PLACEHOLDER}.', 1)


class TestTheRewrite:
    def test_a_text_changed_since_it_was_read_is_left_for_the_next_run(self, aws):
        key = _document(aws, None, content=OLD_PRD)
        stale = {**key, 'content': OLD_PRD}
        aws['projects'].update_item(Key=key, UpdateExpression='SET content = :new',
                                    ExpressionAttributeValues={':new': 'Rewritten [fb:f1].'})

        assert lineage.mark_artifact(aws['projects'], stale, {'f1'}, _run()) is False

        assert aws['projects'].get_item(Key=key)['Item']['content'] == 'Rewritten [fb:f1].'

    def test_it_names_only_the_attributes_iam_grants(self):
        assert set(lineage_text.TEXT_FIELDS) <= set(lineage.LINEAGE_UPDATE_ATTRIBUTES)

    def test_text_cited_ids_reads_the_content_then_the_analysis(self):
        row = {'content': 'a [fb:x] b [fb:y]', 'analysis': {'one': '[fb:z] [fb:x]', 'n': 3}}
        assert lineage_text.text_cited_ids(row) == ['x', 'y', 'z']
        assert lineage_text.text_cited_ids({'content': 7, 'analysis': 'no'}) == []
