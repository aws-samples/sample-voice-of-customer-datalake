"""The document generator runs the Product tab's extract (7.104.00, ``doc_type`` ``product_extract``): with this
bundle's projects table, the raw bucket and the Bedrock client; an extract that times out ends its job failed with
``error_code`` ``timed_out``."""
from __future__ import annotations

from typing import Final
from unittest.mock import MagicMock, call, patch

import pytest

from jobs.document_generator import handler as H
from shared import product_extract
from shared.exceptions import ServiceError
from shared.ws_repo import WorkspaceScope

EVENT = {'project_id': 'p1', 'job_id': 'job_1', 'doc_config': {'doc_type': 'product_extract', 'lock_id': 'l1'}}


def _resource() -> MagicMock:
    resource = MagicMock()
    resource.Table.side_effect = lambda name: MagicMock(name=name)
    return resource


def test_an_extract_job_runs_the_extract_with_this_bundles_clients():
    with patch.object(H, 'get_dynamodb_resource', return_value=_resource()), \
            patch.object(H, 'get_s3_client', return_value='s3'), patch.object(H, 'get_bedrock_client', return_value='br'), \
            patch.object(product_extract, 'run', return_value={'proposal_id': 'pp_1'}) as run, \
            patch('shared.jobs.update_job_status') as status, patch('shared.jobs.notify_project_job'):
        assert H.handle_job(dict(EVENT)) == {'success': True, 'proposal_id': 'pp_1'}
    ctx, project_id, job_id, doc_config = run.call_args.args
    assert set(run.call_args.kwargs) == {'clients'}
    clients = run.call_args.kwargs['clients']
    assert (project_id, job_id, doc_config) == ('p1', 'job_1', EVENT['doc_config'])
    assert (clients.s3, clients.bedrock, clients.bucket) == ('s3', 'br', H.SCRATCH_BUCKET)
    assert clients.table._mock_name == H.PROJECTS_TABLE
    assert ctx.job_id == 'job_1'
    assert status.call_args == call('p1', 'job_1', 'completed', 100, 'complete', result={'proposal_id': 'pp_1'},
                                    workspace=None)


def test_an_extract_that_timed_out_fails_its_job_with_the_word():
    failed = product_extract.ExtractFailed(product_extract.TIMED_OUT, code='timed_out')
    with patch.object(H, 'get_dynamodb_resource', return_value=_resource()), \
            patch.object(H, 'get_s3_client'), patch.object(H, 'get_bedrock_client'), \
            patch.object(product_extract, 'run', side_effect=failed), \
            patch('shared.jobs.update_job_status') as status, patch('shared.jobs.notify_project_job'):
        result = H.handle_job(dict(EVENT))
    assert result == {'success': False, 'error': f'Document generation failed: {product_extract.TIMED_OUT}',
                      'error_code': 'timed_out'}
    assert status.call_args.kwargs['error_code'] == 'timed_out'


# ── In a workspace (3h-S8, part 1) ──────────────────────────────────────────────────────────────────────────────────

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


def test_a_workspaces_extract_job_runs_in_its_workspace():
    """The event names A (the route's resolved workspace): the extract runs with ``ctx.workspace`` A and its row is
    completed in A."""
    with patch.object(H, 'get_dynamodb_resource', return_value=_resource()), \
            patch.object(H, 'get_s3_client'), patch.object(H, 'get_bedrock_client'), \
            patch.object(product_extract, 'run', return_value={'proposal_id': 'pp_1'}) as run, \
            patch('shared.jobs.update_job_status') as status, patch('shared.jobs.notify_project_job') as notice:
        assert H.handle_job({**EVENT, 'workspace_id': WS}) == {'success': True, 'proposal_id': 'pp_1'}
    assert run.call_args.args[0].workspace == WorkspaceScope(WS)
    assert status.call_args.kwargs['workspace'] == WorkspaceScope(WS)
    assert notice.call_args.kwargs['workspace'] == WorkspaceScope(WS)


def test_the_works_that_take_a_workspace_are_named():
    """The extract (3h-S8 part 1), the PRD, the PR/FAQ and the product report (part 4) take the workspace, a
    prototype's draft (3h-S7's drafts part 2) and its build (3h-S7's build)."""
    taken = {doc_type for doc_type in ('product_extract', 'prd', 'prfaq', 'product_report', 'build_prototype',
                                       'draft_prototype', None) if H._per_workspace_work({'doc_type': doc_type})}
    assert taken == {'product_extract', 'prd', 'prfaq', 'product_report', 'draft_prototype', 'build_prototype'}


def test_a_config_without_a_doc_type_is_a_prd_and_takes_the_workspace():
    """``handle_job`` reads a config with no ``doc_type`` as a PRD (``doc_config.get('doc_type', 'prd')``), so its
    work is per workspace as a PRD's is; a ``doc_type`` of None names no work and is refused."""
    assert (H._per_workspace_work({}), H._per_workspace_work({'title': 'T'})) == (True, True)
    assert H._per_workspace_work({'doc_type': None}) is False


@pytest.mark.parametrize('doc_type', ['a_work_no_release_names'])
def test_every_other_work_of_a_workspaces_job_is_refused_before_it_runs(doc_type):
    """A type no work has does not take a workspace (``_per_workspace_work``; the prototype build does since 3h-S7's
    build): its work fails its own row in A, named, before anything of it runs (its tables are never opened)."""
    resource = _resource()
    event = {'project_id': 'p1', 'job_id': 'job_1', 'doc_config': {'doc_type': doc_type}, 'workspace_id': WS}
    with patch.object(H, 'get_dynamodb_resource', return_value=resource), \
            patch('shared.jobs.update_job_status') as status, patch('shared.jobs.notify_project_job'), \
            pytest.raises(ServiceError):
        H.handle_job(event)
    resource.Table.assert_not_called()
    assert (status.call_args.args[2], status.call_args.kwargs['workspace']) == ('failed', WorkspaceScope(WS))
    assert status.call_args.kwargs['error'] == 'Document generation failed: Project job work is not marked per workspace'
