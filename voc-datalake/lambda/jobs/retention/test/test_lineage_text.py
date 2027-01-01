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
        assert row['content'] == 'Checkout is slow  and the app crashes [fb:f2].'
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
        assert (row['content'], row['erased_evidence']['count']) == ('Checkout is slow [fb:f1] and the app crashes .', 1)
        deployment = aws['projects'].get_item(Key={**key, 'pk': project_pk(PROJECT, workspace=None)})['Item']
        assert (deployment['content'], 'erased_evidence' in deployment) == (OLD_PRD, False)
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
        assert row['content'] == 'Checkout is slow  and the app crashes [fb:f2].'
        assert row['analysis'] == {'problem': 'Slow .', 'steps': 2}
        assert row['erased_evidence']['count'] == 1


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
