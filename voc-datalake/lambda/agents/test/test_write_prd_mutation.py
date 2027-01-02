"""Mutation hardening for `agents/nodes/write_prd.py`.

No earlier test imported the node at all, so a mutation run found its whole
contribution unobserved: both `'prd'` literals could be replaced (by `'XXprdXX'`,
which `start_document` refuses, or by `None`) and every test stayed green. The
node is two one-line delegations to the shared document writer, so what it owns
is exactly the document type it passes. Pinned here, as literals, the same
contract `test_write_prfaq_mutation.py` pins for the PR/FAQ (its docstring lists
it): the `doc_type: 'prd'` POST and `Writing of the PRD started`, the
`PRD written` result filed under `documents.prd`, and the refusal without a
project. Both suites share the `document_node_fixtures` context and fake.
"""
from __future__ import annotations

import pytest

from agents.nodes import write_prd
from agents.nodes.base import NodeFailure
from agents.test.document_node_fixtures import (
    JOB_FINISHED,
    JOBS_WITHOUT_A_DOCUMENT,
    document_post_body,
    node_ctx,
    projects_fake,
    stubbed_context_blocks,
)
from shared import methodology


@pytest.fixture(autouse=True)
def blocks():
    with stubbed_context_blocks():
        yield


class TestStartWritesAPrd:
    def test_the_document_route_is_asked_for_a_prd(self):
        ctx = node_ctx('prd', documents={'research': 'd_r'})

        write_prd.start(ctx)

        projects_fake(ctx).assert_called_once_with(
            'POST', '/projects/p1/document', body=document_post_body('prd'), path_parameters={'project_id': 'p1'})

    def test_the_prd_reads_the_runs_prfaq(self):
        """8.00.00 live fix: a PRD is written from the run's PR/FAQ (the methodology's order), so the PR/FAQ is among
        its selected documents, once, and its methodology block does not report the PR/FAQ "not selected"."""
        ctx = node_ctx('prd', documents={'research': 'd_r', 'prfaq': 'd_f'})

        write_prd.start(ctx)

        body = projects_fake(ctx).call_args.kwargs['body']
        assert body == {**document_post_body('prd'), 'selected_document_ids': ['d_r', 'd_f']}
        items = [{'sk': 'PERSONA#per_1'}, {'sk': 'PRFAQ#d_f', 'document_id': 'd_f'}]
        assert methodology.for_document_request('prd', items, body)['skipped'] == []

    def test_the_pending_result_names_the_prd(self):
        result = write_prd.start(node_ctx('prd'))

        assert result == {
            'node_id': 'n_prd', 'status': 'pending',
            'summary': 'Writing of the PRD started',
            'pending': {'project_id': 'p1', 'job_id': 'job_9'},
        }

    def test_without_a_project_nothing_is_posted(self):
        ctx = node_ctx('prd', project_id=None)

        with pytest.raises(NodeFailure, match=r'^no project has been chosen for this run yet$'):
            write_prd.start(ctx)

        projects_fake(ctx).assert_not_called()


class TestFinishClaimsThePrd:
    def test_the_done_result_files_the_document_as_the_prd(self):
        ctx = node_ctx('prd', documents={'prfaq': 'd_f'})

        result = write_prd.finish(ctx, JOB_FINISHED)

        assert result == {
            'node_id': 'n_prd', 'status': 'done', 'summary': 'PRD written',
            'artifacts': {'project_id': 'p1', 'document_id': 'doc_7', 'document_type': 'prd'},
            'updates': {'documents': {'prfaq': 'd_f', 'prd': 'doc_7'}},
        }

    def test_a_second_prd_replaces_the_first_in_the_run_context(self):
        result = write_prd.finish(node_ctx('prd', documents={'prd': 'doc_old'}), JOB_FINISHED)

        assert result['updates'] == {'documents': {'prd': 'doc_7'}}

    @pytest.mark.parametrize('job', JOBS_WITHOUT_A_DOCUMENT)
    def test_a_job_without_a_document_is_refused(self, job):
        with pytest.raises(NodeFailure, match=r'^the job finished without a document$'):
            write_prd.finish(node_ctx('prd'), job)
