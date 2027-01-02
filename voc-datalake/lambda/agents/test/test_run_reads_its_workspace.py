"""(W1, 7.617.00) A workspace's agent run reads its own workspace, never the deployment's: the company context and the
design system, the categories (and their owners, for a hand-off), and the prototype's object. A hand-off no category
owner takes falls back to the agent's own owner (``''``) in a workspace, never the deployment's one fallback owner, who
need not be one of its members. The deployment's run reads as before. (The prompt labels:
test_aggregate_reviews_paging.py.)"""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import MagicMock, patch

import pytest

from agents import artifacts, context_blocks, store
from agents.nodes import select_or_create_project as handoff
from shared.prototypes import prototype_s3_key
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA')
OWNED = [{'name': 'shipping', 'label': 'Shipping', 'owners': [{'sub': 'sub-cat'}, {'sub': 'sub-editor'}]}]


@pytest.fixture(params=[None, A], ids=['deployment', 'workspace'])
def bound(request: pytest.FixtureRequest) -> Iterator[WorkspaceScope | None]:
    store.bind_scope(request.param)
    yield request.param
    store.bind_scope(None)


def test_the_company_context_and_design_system_are_the_runs_own(bound):
    with patch.object(context_blocks, '_aggregates_table', return_value=MagicMock()), \
            patch.object(context_blocks, '_company_context_block', return_value='c') as company, \
            patch.object(context_blocks, '_design_system_block', return_value='d') as design:
        assert (context_blocks.company_context(), context_blocks.design_system()) == ('c', 'd')
    assert (company.call_args.kwargs['workspace'], design.call_args.kwargs['workspace']) == (bound, bound)


def test_a_handoff_reads_the_runs_own_categories_and_their_owners(bound):
    with patch.object(handoff, 'get_aggregates_table', return_value=MagicMock()), \
            patch.object(handoff, 'read_categories_config', return_value=OWNED) as categories:
        assert handoff.resolve_handoff('shipping') == ('sub-cat', ('sub-editor',))
        assert handoff._category_text('shipping') == 'Shipping'
    assert [call.kwargs['workspace'] for call in categories.call_args_list] == [bound, bound]


def test_with_no_category_owner_a_workspace_run_keeps_its_own_owner_never_the_deployments_fallback(bound):
    table = MagicMock()
    table.get_item.return_value = {'Item': {'sub': 'sub-fallback'}}
    with patch.object(handoff, 'get_aggregates_table', return_value=table), \
            patch.object(handoff, 'read_categories_config', return_value=[]):
        found = handoff.resolve_handoff('shipping')
    assert found == (('sub-fallback', ()) if bound is None else ('', ()))
    if bound is not None:
        table.get_item.assert_not_called()


def test_the_prototype_is_read_at_the_runs_own_key(bound):
    context = {'documents': [{'document_id': 'doc_1', 'document_type': 'prototype', 'sk': 'PROTOTYPE#doc_1'}]}
    s3 = MagicMock()
    s3.get_object.return_value = {'Body': MagicMock(read=MagicMock(return_value=b'<p>Hello</p>'))}
    with patch.object(artifacts.principal, 'chat_context', return_value=context), \
            patch.object(artifacts, 'get_s3_client', return_value=s3):
        assert artifacts.load_text('proj_1', 'doc_1', {}) == ('prototype', 'Hello')
    assert s3.get_object.call_args.kwargs['Key'] == prototype_s3_key('proj_1', 'doc_1', workspace=bound)
