"""Research runs in its run's workspace (3h-S8, the second half of part 5).

Each Step Functions state of a workspace's run carries its ``run_scope`` (lib/utils/run-scope.ts; shared/ws_repo.py
``event_scope``), and every step works in it: the initialize step reads that workspace's feedback and labels and its
project's selected personas and documents, and records its progress there; the model steps record theirs there; the
save step writes the report in that workspace's project (its keys and its counted create), completes the workspace's
job row and sends its notice. The feedback boards' requests (the deployment's one table) are never read in a
workspace, even when the run's config asks, and the grounding recalls no memory there. Without a workspace every call
names the deployment, as before.

The stores are patched on research_step_handler (each call's ``workspace`` is what is pinned); the grounding is the
conftest's recorded ``shared_grounding`` (``no_company_knowledge``), or the real one with a recorded memory recall.
"""
from __future__ import annotations

from collections.abc import Generator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from typing import Any, ClassVar, Final
from unittest.mock import MagicMock, patch

import pytest
import research_step_handler as rsh
from boto3.dynamodb.conditions import Key

from jobs.test.workspace_stores import (
    BOARD_REQUEST,
    JOB,
    PROJECT,
    WS,
    JobStores,
    board_requests,
    recorded_memory_recall,
)
from jobs.test.workspace_stores import project_partition as _pk
from jobs.test.workspace_stores import scope_of as _scope
from shared import job_knowledge
from shared.prompt_labels import PromptLabels
from shared.ws_repo import WorkspaceScope

CONFIG: Final = {'question': 'Why are refunds slow?', 'days': 30, 'selected_persona_ids': ['pe1'],
                 'selected_document_ids': ['d1'], 'use_web_search': True}
REVIEWS: Final = [{'feedback_id': f'fb-{n}', 'source_platform': 'web', 'original_text': f'Refunds are slow {n}',
                   'sentiment_label': 'negative', 'category': 'delivery'} for n in range(2)]
PROJECT_ITEMS: Final = [{'sk': 'PERSONA#pe1', 'persona_id': 'pe1', 'name': 'Pat'},
                        {'sk': 'DOC#d1', 'document_id': 'd1', 'title': 'Notes', 'content': 'c', 'document_type': 'doc'}]
#: Each model step's event fields (beyond the run's ids) and the step's name.
MODEL_STEPS: Final[dict[str, dict]] = {
    'analyze': {'research_config': {}, 'feedback_stats': 'S', 'feedback_context': 'FB'},
    'synthesize': {'analysis': 'A'},
    'validate': {'analysis': 'A', 'synthesis': 'S'},
}
SAVE: Final = {'research_config': {'question': 'Q'}, 'feedback_count': 2, 'analysis': 'A', 'synthesis': 'S',
               'validation': 'V'}


@dataclass(kw_only=True)
class Stores(JobStores):
    """The research steps' store calls, recorded."""

    SCOPED: ClassVar[tuple[str, ...]] = ('feedback', 'labels', 'create')

    projects: MagicMock = field(default_factory=lambda: MagicMock(name='projects'))
    feedback: MagicMock = field(default_factory=lambda: MagicMock(return_value=list(REVIEWS)))
    labels: MagicMock = field(default_factory=lambda: MagicMock(return_value=PromptLabels()))
    create: MagicMock = field(default_factory=MagicMock)
    saved: list[dict] = field(default_factory=list)


@contextmanager
def _stores() -> Generator[Stores, None, None]:
    stores = Stores()
    stores.projects.query.return_value = {'Items': list(PROJECT_ITEMS)}

    def counted(_table: Any, _project_id: str, _kind: str, build: Any, **_scope: Any) -> dict:
        stores.saved.append(build('research_1'))
        return stores.saved[-1]

    stores.create.side_effect = counted
    search = MagicMock(context='WEB', queries=['refund delays'], result_count=1)
    patched: dict[str, Any] = {
        '_get_projects_table': MagicMock(return_value=stores.projects), '_get_feedback_table': MagicMock(),
        '_get_feedback_context': stores.feedback, 'load_prompt_labels': stores.labels,
        'create_counted_project_child': stores.create, 'update_job_status': stores.status,
        'notify_project_job': stores.notice, 'get_s3_client': MagicMock(), 'is_web_search_configured': lambda: True,
        'run_agentic_web_search': MagicMock(return_value=search),
        'invoke_bedrock_with_retry': MagicMock(return_value='MODEL TEXT')}
    with ExitStack() as stack:
        for name, value in patched.items():
            stack.enter_context(patch.object(rsh, name, value))
        yield stores


def _state(step: str, ws: str | None, lambda_context: Any, **fields: Any) -> dict:
    """One state of the run, its ``run_scope`` naming ``ws`` (``{}``, the deployment's, for None)."""
    event = {'step': step, 'project_id': PROJECT, 'job_id': JOB, 'run_scope': {} if ws is None else
             {'workspace_id': ws}, **fields}
    return rsh.lambda_handler(event, lambda_context)


# ── Each step in its run's scope ────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('ws', [WS, None])
def test_the_initialize_step_reads_its_runs_scope(ws, lambda_context, no_company_knowledge):
    with _stores() as stores:
        result = _state('initialize', ws, lambda_context, research_config=dict(CONFIG))
    assert (result['feedback_count'], result['web_context']) == (len(REVIEWS), 'WEB')
    scope = {_scope(ws)}
    assert stores.scopes() == {'feedback': scope, 'labels': scope, 'status': scope}
    # The selected personas' read, the selected documents' read and (8.00.00) the board-requests flag's inheritance
    # from what they read (a config naming no flag): each of the run's own project partition.
    assert [c.kwargs for c in stores.projects.query.call_args_list] == [
        {'KeyConditionExpression': Key('pk').eq(_pk(ws))}] * 3
    assert no_company_knowledge.call_args.kwargs['workspace'] == _scope(ws)


@pytest.mark.parametrize('ws', [WS, None])
@pytest.mark.parametrize('step', sorted(MODEL_STEPS))
def test_a_model_step_records_its_progress_on_its_runs_job_row(step, ws, lambda_context):
    with _stores() as stores:
        result = _state(step, ws, lambda_context, **MODEL_STEPS[step])
    assert list(result.values()) == ['MODEL TEXT']
    assert stores.scopes() == {'status': {_scope(ws)}}


@pytest.mark.parametrize('ws', [WS, None])
def test_the_save_step_writes_the_report_and_completes_in_its_runs_scope(ws, lambda_context):
    with _stores() as stores:
        assert _state('save', ws, lambda_context, **SAVE)['document_id'] == 'research_1'
    scope = {_scope(ws)}
    assert stores.scopes() == {'create': scope, 'status': scope, 'notice': scope}
    [saved] = stores.saved
    assert (saved['pk'], saved['sk'].startswith('RESEARCH#'), saved['gsi1pk']) == (_pk(ws), True,
                                                                                  f'{_pk(ws)}#DOCUMENTS')
    assert stores.status.call_args.args[2] == 'completed'


@pytest.mark.parametrize('step', ['initialize', 'analyze', 'synthesize', 'validate', 'save'])
def test_a_workspace_runs_state_hands_its_step_the_runs_workspace(step, lambda_context):
    """No step refuses a workspace's run any more: each gets the run's scope."""
    with patch.object(rsh, f'step_{step}', return_value={'ok': step}) as work:
        assert _state(step, WS, lambda_context) == {'ok': step}
    assert work.call_args.kwargs == {'workspace': WorkspaceScope(WS)}


# ── The feedback boards' requests: the deployment's table, never read in a workspace ──────────────────────────────

WITH_REQUESTS: Final = {**CONFIG, 'include_feature_requests': True}


def test_a_workspaces_research_reads_that_workspaces_boards_when_asked(lambda_context):
    """8.00.00: a workspace's boards are its own: asked, its research reads that workspace's requests (the loader in its
    scope, never the deployment's) and records them on the derivation."""
    with _stores(), board_requests(read=True) as loader:
        result = _state('initialize', WS, lambda_context, research_config=dict(WITH_REQUESTS))
    assert loader.call_args.kwargs['workspace'].ws == WS
    assert result['derivation']['input_feature_request_ids'] == [BOARD_REQUEST['request_id']]


def test_the_deployments_research_reads_the_boards_as_before(lambda_context):
    with _stores(), board_requests(read=True) as loader:
        result = _state('initialize', None, lambda_context, research_config=dict(WITH_REQUESTS))
    loader.assert_called_once()
    assert result['derivation']['input_feature_request_ids'] == [BOARD_REQUEST['request_id']]


# ── The grounding: no memory in a workspace ───────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('ws', [WS, None])
def test_the_research_grounding_recalls_memories_for_the_deployment_only(ws, monkeypatch):
    retrieve = recorded_memory_recall(monkeypatch)
    monkeypatch.setattr(rsh, 'shared_grounding', job_knowledge.shared_grounding)
    rsh._research_grounding(JOB, {'question': 'Why are refunds slow?'}, workspace=_scope(ws))
    assert retrieve.called is (ws is None)
