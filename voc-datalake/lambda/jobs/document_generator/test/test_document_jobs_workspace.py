"""The PRD, the PR/FAQ and the product report run in their job's workspace (3h-S8, part 4).

A workspace's job (its event's ``workspace_id`` on the direct path, its state's ``run_scope`` on the Step Functions
path) reads and writes that workspace's rows only: the project's partition, its feedback window and labels, its product
context, its document's allocation and save, and its job row's progress and outcome. Its grounding is the workspace's
own company context, never the deployment's or another workspace's, with no memory recalled (the coordinator's
decision, 2026-12-02; the memory store has no workspace path yet). A workspace with no company context gets none and
the document is still generated. Without a workspace every call names the deployment, memories as before.

The stores are patched on the handler module (each call's ``workspace`` is what is pinned); the grounding runs on real
rows in moto (the deployment's, A's and B's company contexts).
"""
from __future__ import annotations

import json
from collections.abc import Generator, Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from typing import Any, ClassVar, Final
from unittest.mock import MagicMock, patch

import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

from api.test.moto_helpers import pk_sk_table
from jobs.document_generator import handler as H
from jobs.test.workspace_stores import BOARD_REQUEST_LINE, JOB, PROJECT, WS, JobStores, board_requests
from jobs.test.workspace_stores import project_partition as _pk
from jobs.test.workspace_stores import scope_of as _scope
from shared import job_knowledge
from shared.company_context import COMPANY_CONTEXT_PK, put_company_context
from shared.prompt_labels import PromptLabels
from shared.ws_repo import WorkspaceScope

WS_B: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
#: A workspace with no company context of its own.
WS_EMPTY: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'
CONFIG: Final = {'doc_type': 'prd', 'title': 'Faster refunds', 'feature_idea': 'Refund in a day',
                 'data_sources': {'feedback': True, 'personas': True}}
MEMORY: Final = 'Deployment memory: refunds are slow'
SAVED: Final = {'document_id': 'prd_1', 'title': 'Faster refunds'}


@dataclass
class Stores(JobStores):
    """The handler's store calls, recorded."""

    SCOPED: ClassVar[tuple[str, ...]] = ('feedback', 'labels', 'product', 'allocation', 'persist')

    resource: MagicMock
    projects: MagicMock
    feedback: MagicMock = field(default_factory=lambda: MagicMock(return_value=[]))
    labels: MagicMock = field(default_factory=lambda: MagicMock(return_value=PromptLabels()))
    product: MagicMock = field(default_factory=lambda: MagicMock(return_value='PRODUCT CONTEXT'))
    allocation: MagicMock = field(default_factory=lambda: MagicMock(return_value=None))
    persist: MagicMock = field(default_factory=lambda: MagicMock(return_value=dict(SAVED)))
    chain: MagicMock = field(default_factory=lambda: MagicMock(return_value=['problem', 'solution', 'PRD TEXT']))
    puts: dict[str, str] = field(default_factory=dict)


def _put(stores: Stores) -> Any:
    def put(key: str, text: str) -> str:
        stores.puts[key] = text
        return key
    return put


@contextmanager
def _stores() -> Generator[Stores, None, None]:
    projects = MagicMock(name='projects')
    projects.query.return_value = {'Items': [{'pk': 'x', 'sk': 'PERSONA#pe1', 'persona_id': 'pe1', 'name': 'Pat'}]}
    resource = MagicMock()
    resource.Table.side_effect = lambda name: projects if name == H.PROJECTS_TABLE else MagicMock(name=name)
    stores = Stores(resource, projects)
    on_handler = {'get_dynamodb_resource': MagicMock(return_value=resource), 'query_feedback_by_date': stores.feedback,
                  'load_prompt_labels': stores.labels, 'get_versioned_document_by_allocation': stores.allocation,
                  'persist_versioned_document': stores.persist, 'converse_chain': stores.chain,
                  'update_job_status': stores.status, '_put_text': _put(stores)}
    with ExitStack() as stack:
        for name, mock in on_handler.items():
            stack.enter_context(patch.object(H, name, mock))
        stack.enter_context(patch('api.product_context.build_product_context_block', stores.product))
        stack.enter_context(patch('shared.jobs.update_job_status', stores.status))
        stack.enter_context(patch('shared.jobs.notify_project_job', stores.notice))
        yield stores


def _direct(ws: str | None, config: dict | None = None) -> dict:
    event = {'project_id': PROJECT, 'job_id': JOB, 'doc_config': dict(config or CONFIG)}
    if ws is not None:
        event['workspace_id'] = ws
    return H.handle_job(event)


@pytest.fixture
def state(lambda_context):
    """``state(step, ws, **fields)``: one Step Functions state of the run, its ``run_scope`` naming ``ws``."""
    def run(step: str, ws: str | None, **fields: Any) -> dict:
        event = {'step': step, 'project_id': PROJECT, 'job_id': JOB, **fields}
        if ws is not None:
            event['run_scope'] = {'workspace_id': ws}
        return H.lambda_handler(event, lambda_context)
    return run


# ── The direct path ────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('ws', [WS, None])
def test_a_prd_job_reads_and_writes_its_own_scopes_rows(ws, no_company_knowledge):
    with _stores() as stores:
        assert _direct(ws)['document_id'] == 'prd_1'
    scope = {_scope(ws)}
    assert stores.scopes() == {'feedback': scope, 'labels': scope, 'product': scope, 'allocation': scope,
                               'persist': scope, 'status': scope, 'notice': scope}
    assert stores.status.call_args.args[2] == 'completed'
    stores.projects.query.assert_called_once_with(
        KeyConditionExpression=Key('pk').eq(_pk(ws)) & Key('sk').begins_with('PERSONA#'), ConsistentRead=True)
    assert no_company_knowledge.call_args.kwargs['workspace'] == _scope(ws)
    item_fields = stores.persist.call_args.args[5]
    assert item_fields['gsi1pk'] == f'{_pk(ws)}#DOCUMENTS'


@pytest.mark.usefixtures('no_company_knowledge')
def test_a_workspaces_prfaq_runs_in_its_workspace():
    with _stores() as stores:
        stores.chain.return_value = ['c', 'p', 'cf', 'if']
        assert _direct(WS, {**CONFIG, 'doc_type': 'prfaq'})['document_id'] == 'prd_1'
    scopes = stores.scopes()
    assert (len(scopes), [name for name, used in scopes.items() if used != {WorkspaceScope(WS)}]) == (7, [])
    assert stores.persist.call_args.args[2] == 'prfaq'


@pytest.mark.parametrize('ws', [WS, None])
def test_a_product_report_job_runs_generate_report_in_its_scope(ws):
    report = MagicMock(return_value={'document': {'document_id': 'rep', 'title': 'Report'}})
    with _stores() as stores, patch('api.product_context.generate_report', report):
        assert _direct(ws, {'doc_type': 'product_report', 'title': 'R'}) == {
            'success': True, 'document_id': 'rep', 'title': 'Report'}
    report.assert_called_once_with(PROJECT, {'response_language': None, 'title': 'R'}, workspace=_scope(ws))
    assert stores.status.call_args.kwargs['workspace'] == _scope(ws)


def test_a_workspaces_product_report_through_the_lambdas_entry_reaches_the_report_in_that_workspace(lambda_context):
    """The Lambda's own entry, as the route invokes it (no ``step``: the direct shape): ``job_handler`` lets the
    report's work run in the event's workspace (``PER_WORKSPACE_WORKS``), and ``generate_report`` is handed it; the
    job row completes there and is never marked failed."""
    report = MagicMock(return_value={'document': {'document_id': 'rep', 'title': 'Report'}})
    event = {'project_id': PROJECT, 'job_id': JOB, 'workspace_id': WS_B,
             'doc_config': {'doc_type': 'product_report', 'title': 'R', 'response_language': 'ja'}}
    with _stores() as stores, patch('api.product_context.generate_report', report), \
            patch('shared.jobs.claim_job_execution', return_value=True) as claim:
        assert H.lambda_handler(event, lambda_context) == {'success': True, 'document_id': 'rep', 'title': 'Report'}
    assert claim.call_args.kwargs['workspace'] == WorkspaceScope(WS_B)
    report.assert_called_once_with(PROJECT, {'response_language': 'ja', 'title': 'R'}, workspace=WorkspaceScope(WS_B))
    assert [c.args[2] for c in stores.status.call_args_list][-1] == 'completed'
    assert 'failed' not in [c.args[2] for c in stores.status.call_args_list]
    assert stores.scopes()['status'] == {WorkspaceScope(WS_B)}


# ── The Step Functions path ────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('ws', [WS, None])
def test_the_gather_step_reads_its_runs_scope(ws, state, no_company_knowledge):
    with _stores() as stores:
        result = state('gather', ws, doc_config=dict(CONFIG))
    assert (result['num_steps'], result['replayed']) == (3, False)
    scope = {_scope(ws)}
    assert stores.scopes() == {'feedback': scope, 'labels': scope, 'product': scope, 'allocation': scope,
                               'status': scope}
    stores.projects.query.assert_called_once_with(
        KeyConditionExpression=Key('pk').eq(_pk(ws)) & Key('sk').begins_with('PERSONA#'), ConsistentRead=True)
    assert no_company_knowledge.call_args.kwargs['workspace'] == _scope(ws)


@pytest.mark.usefixtures('no_company_knowledge')
def test_a_replayed_gather_completes_its_runs_own_job_row(state):
    with _stores() as stores:
        stores.allocation.return_value = dict(SAVED)
        assert state('gather', WS, doc_config=dict(CONFIG))['replayed'] is True
    assert stores.scopes() == {'allocation': {WorkspaceScope(WS)}, 'status': {WorkspaceScope(WS)}}
    assert stores.status.call_args.args[2] == 'completed'


@pytest.mark.parametrize('ws', [WS, None])
def test_the_run_step_reports_progress_on_its_runs_row(ws, state):
    steps = json.dumps([{'user': 'u', 'system': 's'}])
    with _stores() as stores, patch.object(H, '_get_text', side_effect=lambda key: steps if 'steps' in key else '{}'), \
            patch.object(H, 'converse', return_value='OUT'):
        assert state('run_step', ws, index=0) == {'index': 0}
    assert stores.scopes() == {'status': {_scope(ws)}}


@pytest.mark.parametrize('ws', [WS, None])
def test_the_save_step_saves_and_completes_in_its_runs_scope(ws, state):
    with _stores() as stores, patch.object(H, '_get_text', side_effect=lambda key: '{}' if 'result_' not in key
                                           else 'TEXT'), patch.object(H, '_s3'):
        result = state('save', ws, doc_type='prd', title='T', feature_idea='i', num_steps=3)
    assert result['document_id'] == 'prd_1'
    scope = {_scope(ws)}
    assert stores.scopes() == {'allocation': scope, 'persist': scope, 'status': scope}
    assert stores.status.call_args.args[2] == 'completed'
    assert stores.persist.call_args.args[5]['gsi1pk'] == f'{_pk(ws)}#DOCUMENTS'


def test_a_replayed_save_completes_its_runs_own_job_row(state):
    with _stores() as stores:
        stores.allocation.return_value = dict(SAVED)
        assert state('save', WS, doc_type='prd', title='T', feature_idea='i', num_steps=3) == SAVED
    assert stores.scopes() == {'allocation': {WorkspaceScope(WS)}, 'status': {WorkspaceScope(WS)}}


# ── The grounding: the workspace's own company context, no memory ──────────────────────────────────────────────────

@pytest.fixture
def knowledge(monkeypatch) -> Iterator[MagicMock]:
    """Real company contexts in moto (the deployment's, A's, B's; none in ``WS_EMPTY``), the real shared grounding,
    and a memory recall that answers the deployment's memory (recorded)."""
    with mock_aws():
        aggregates = pk_sk_table('aggregates')
        aggregates.put_item(Item={'pk': COMPANY_CONTEXT_PK, 'sk': 'config', 'vision': 'Deployment vision.',
                                  'objectives': []})
        for ws, word in ((WS, 'Alderbrook'), (WS_B, 'Bramblewood')):
            put_company_context(aggregates, {'vision': f'{word} vision.', 'objectives': []},
                                updated_at='2026-12-02T09:00:00+00:00', updated_by_username=None,
                                workspace=WorkspaceScope(ws))
        retrieve = MagicMock(return_value=[{'memory_id': 'mem_1', 'statement': MEMORY, 'scope': 'company',
                                            'kind': 'product'}])
        monkeypatch.setattr(job_knowledge, 'get_aggregates_table', lambda: aggregates)
        monkeypatch.setattr(job_knowledge.memory_store, 'get_memory_table', lambda: MagicMock(name='memory'))
        monkeypatch.setattr('shared.grounding.memory_store.retrieve', retrieve)
        # The real grounding over the conftest's stub (no_company_knowledge, a ``patch``) by a ``patch`` that ends
        # here, never ``monkeypatch``: its undo runs after the conftest's teardown and would put the stub back for
        # every later test of the worker.
        with patch.object(H, 'shared_grounding', job_knowledge.shared_grounding):
            yield retrieve


def _prompts(stores: Stores) -> str:
    steps = stores.chain.call_args.args[0]
    return '\n'.join(f"{step.get('system', '')}\n{step.get('user', '')}" for step in steps)


def _visions(text: str) -> list[str]:
    return [word for word in ('Deployment', 'Alderbrook', 'Bramblewood') if f'{word} vision.' in text]


def test_a_workspaces_prd_prompt_holds_its_own_company_context_and_no_memory(knowledge):
    with _stores() as stores:
        _direct(WS)
    text = _prompts(stores)
    assert _visions(text) == ['Alderbrook']
    assert MEMORY not in text
    knowledge.assert_not_called()
    derivation = stores.persist.call_args.args[5]['derivation']
    assert (derivation.get('company_context_included'), derivation.get('memory_ids')) == (True, None)


def test_a_workspace_without_company_context_gets_none_and_the_document_is_still_generated(knowledge):
    with _stores() as stores:
        assert _direct(WS_EMPTY)['document_id'] == 'prd_1'
    text = _prompts(stores)
    assert (_visions(text), MEMORY in text, '<company_context>' in text) == ([], False, False)
    knowledge.assert_not_called()
    assert 'company_context_included' not in stores.persist.call_args.args[5]['derivation']


def test_the_gather_steps_prompts_hold_the_runs_workspaces_company_context_only(knowledge, state):
    with _stores() as stores:
        state('gather', WS_B, doc_config=dict(CONFIG))
    text = stores.puts[H._scratch_key(JOB, 'steps')]
    assert (_visions(text), MEMORY in text) == (['Bramblewood'], False)
    knowledge.assert_not_called()


def test_the_deployments_prd_is_grounded_as_before(knowledge):
    with _stores() as stores:
        _direct(None)
    text = _prompts(stores)
    assert (_visions(text), MEMORY in text) == (['Deployment'], True)
    knowledge.assert_called_once()
    assert stores.persist.call_args.args[5]['derivation']['memory_ids'] == ['mem_1']


# ── The feedback boards' requests: the deployment's table, never read in a workspace ──────────────────────────────

#: A document asking for the boards' requests (``data_sources.feature_requests``), as the route stores it.
WITH_REQUESTS: Final = {**CONFIG, 'data_sources': {**CONFIG['data_sources'], 'feature_requests': True}}


def test_a_workspaces_document_never_reads_the_boards_even_when_asked():
    """The route refuses the flag in a workspace (test_generator_routes_workspace.py); a job that carries it anyway is
    generated without the requests: the one voc-feature-requests table is the deployment's."""
    with _stores() as stores, board_requests(read=False) as loader:
        assert _direct(WS, WITH_REQUESTS)['document_id'] == 'prd_1'
    loader.assert_not_called()
    assert 'FR:' not in _prompts(stores)
    assert 'input_feature_request_ids' not in stores.persist.call_args.args[5]['derivation']


def test_a_workspaces_gather_step_never_reads_the_boards_even_when_asked(state):
    with _stores() as stores, board_requests(read=False) as loader:
        assert state('gather', WS, doc_config=dict(WITH_REQUESTS))['num_steps'] == 3
    loader.assert_not_called()
    assert 'FR:' not in stores.puts[H._scratch_key(JOB, 'steps')]


def test_the_deployments_document_reads_the_boards_as_before():
    with _stores() as stores, board_requests(read=True) as loader:
        _direct(None, WITH_REQUESTS)
    loader.assert_called_once()
    assert BOARD_REQUEST_LINE in _prompts(stores)
    assert stores.persist.call_args.args[5]['derivation']['input_feature_request_ids'] == ['fr_dep1']
