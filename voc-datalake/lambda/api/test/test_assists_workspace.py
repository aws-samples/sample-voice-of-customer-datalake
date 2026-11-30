"""The three feedback assists in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S8, part 2).

The PR/FAQ autofill (``POST /projects/{id}/prfaq-autofill``), the document brief (``…/documents/suggest-brief``) and the
research questions (``…/research/suggest-questions``) start an assist job in the request's scope: its row is the
workspace's and its event names the workspace (api/projects_handler.py ``_started_assist``). The worker runs the work
there (``assist_jobs.Work(per_workspace=True, in_scope=True)``): the project, its feedback (the workspace's by-date
partitions, shared/feedback.py), its labels and its product context are the workspace's, under the caller's
category scope there. Until the flip (3h-S12) ``RESOLVE`` is off, so every assist is the deployment's, exactly as
before (pinned below).

The cases build on test_product_routes_workspace.py's world (A and B, each with a project and a ready product source
whose text names its scope, the deployment's beside them) and add voc-feedback: one review a day ago in each scope,
whose text names it, so a prompt built from the wrong scope's feedback or context differs from A's.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest
from moto_helpers import pk_sk_table
from test_jobs_workspace import NO_WORKSPACE, OUTSIDERS, WS_NONE, JobWorld
from test_persona_grounding_workspace import SCOPES as GROUNDING_SCOPES
from test_product_routes_workspace import BEA, ED, P_A, P_DEP, UNKNOWN, VI, WS_A, WS_B, World
from test_product_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_product_routes_workspace import world as product_world

import projects
import projects_handler
from shared import assist_jobs, category_access, project_request_scope
from shared.categories_key import CATEGORIES_SETTINGS_KEY
from shared.feedback_partitions import date_partition, feedback_id_partition
from shared.source_profiles import SOURCES_KIND, SOURCES_SETTINGS_KEY
from shared.test.moto_tables import create_feedback_table_by_date_and_id
from shared.workspace_config import put_config_item
from shared.ws_repo import WorkspaceScope

#: test_product_routes_workspace.py's world (the seam on), under the name this file's own ``world`` builds on.
products = product_world

#: Each scope (test_persona_grounding_workspace.py's): its WorkspaceScope (None the deployment's), the word its rows
#: hold, its project.
SCOPES = GROUNDING_SCOPES


def _review(scope: WorkspaceScope | None, word: str) -> dict:
    day = datetime.now(UTC).strftime('%Y-%m-%d')
    prefix = f'WS#{scope.ws}#' if scope is not None else ''
    return {'pk': f'{prefix}SOURCE#web', 'sk': f'FEEDBACK#f-{word}', 'feedback_id': f'f-{word}',
            'gsi4pk': feedback_id_partition(scope, f'f-{word}'), 'gsi1pk': date_partition(scope, day),
            'gsi1sk': f'{day}T09:00:00+00:00#f-{word}', 'date': day, 'source_created_at': f'{day}T08:00:00Z',
            'source_platform': 'web', 'category': 'delivery', 'sentiment_label': 'negative',
            'original_text': f'{word} customers wait too long'}


class AssistWorld(JobWorld):
    """test_jobs_workspace.py's world (the product world, voc-jobs, the recorded invokes; here the assist worker's)
    with voc-feedback and the model's recorded prompts."""

    def __init__(self, world: World, jobs: Any, invoke: MagicMock, prompts: list[str]) -> None:
        super().__init__(world, jobs, invoke)
        self.prompts = prompts


def _answer() -> str:
    """One answer every assist parses."""
    return json.dumps({'answers': ['', '', '', '', ''], 'title': 't', 'feature_idea': 'f',
                       'suggestions': [{'title': 't', 'question': 'q'}]})


@pytest.fixture
def world(products: World, monkeypatch: pytest.MonkeyPatch) -> AssistWorld:
    feedback = create_feedback_table_by_date_and_id('feedback')
    for scope, word, _project in SCOPES.values():
        feedback.put_item(Item=_review(scope, word))
    jobs = pk_sk_table('jobs')
    monkeypatch.setenv('AGGREGATES_TABLE', 'aggregates')
    monkeypatch.setattr(projects, 'feedback_table', feedback)
    monkeypatch.setattr(assist_jobs, 'get_jobs_table', lambda: jobs)
    monkeypatch.setattr(projects_handler, 'get_jobs_table', lambda: jobs)
    invoke = MagicMock(name='invoke_lambda_async')
    monkeypatch.setattr(assist_jobs, 'invoke_lambda_async', invoke)
    prompts: list[str] = []

    def model(prompt: str = '', **_options: Any) -> str:
        prompts.append(prompt)
        return _answer()

    monkeypatch.setattr('shared.converse.converse', model)
    return AssistWorld(products, jobs, invoke, prompts)


#: Each threaded assist route (projects_handler.ASSIST_ROUTES) by a short id: its method, template, path after the
#: project, its body and the ``projects`` function its work runs.
ROUTES: Final[dict[str, tuple[str, str, str, dict, str]]] = {
    'autofill': ('POST', '/projects/<project_id>/prfaq-autofill', '/prfaq-autofill', {}, 'autofill_prfaq_questions'),
    'brief': ('POST', '/projects/<project_id>/documents/suggest-brief', '/documents/suggest-brief', {},
              'suggest_document_brief'),
    'questions': ('POST', '/projects/<project_id>/research/suggest-questions', '/research/suggest-questions', {},
                  'suggest_research_questions'),
}


def _call(world: AssistWorld, name: str, claims: dict, project_id: str, ws: str | None) -> tuple[int, Any]:
    method, _, rest, body, _function = ROUTES[name]
    return world(method, f'/projects/{project_id}{rest}', claims, ws=ws, body=body)


def _work(name: str, workspace: WorkspaceScope | None, project_id: str) -> dict:
    """The worker's run of the assist ``name`` on ``project_id`` in ``workspace`` (its registry entry)."""
    job_type = {'autofill': projects_handler.ASSIST_PRFAQ_AUTOFILL, 'brief': projects_handler.ASSIST_DOCUMENT_BRIEF,
                'questions': projects_handler.ASSIST_RESEARCH_QUESTIONS}[name]
    work = projects_handler.ASSIST_WORK[job_type]
    assert (work.per_workspace, work.in_scope) == (True, True)
    return work.run({'project_id': project_id, 'body_json': '{}'}, workspace)


def test_every_threaded_assist_route_has_its_isolation_case():
    assert {(method, template) for method, template, *_ in ROUTES.values()} == projects_handler.ASSIST_ROUTES
    assert projects_handler.ASSIST_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.ASSIST_ROUTES.isdisjoint(projects_handler.NOT_YET)


# ── Isolation: the one 404, before any read (test_jobs_workspace.py's outsiders) ──────────────────────────────────

@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_no_job_starts(world, name, outsider):
    claims, ws = OUTSIDERS[outsider]
    with patch.object(projects_handler.project_gate, 'read_gate_meta', side_effect=AssertionError('gate read')):
        answers = [_call(world, name, claims, P_A, each) for each in (ws, WS_NONE)]
    assert answers == [NO_WORKSPACE, NO_WORKSPACE]
    assert (world.job_rows(), world.invoke.call_args_list) == ([], [])


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404_for_its_assist(world, name):
    refused, nowhere = (_call(world, name, BEA, project_id, WS_B) for project_id in (P_A, UNKNOWN))
    assert (refused[0], refused) == (404, nowhere)
    assert (world.job_rows(), world.invoke.call_args_list) == ([], [])


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_members_assist_starts_its_job_in_their_workspace(world, name):
    status, answer = _call(world, name, ED, P_A, WS_A)
    assert status == 202
    [row] = world.job_rows()
    assert (row['pk'], row['sk']) == (f'WS#{WS_A}#PROJECT#{P_A}', f'JOB#{answer["job_id"]}')
    [(_function, event)] = [entry.args for entry in world.invoke.call_args_list]
    assert event.get('workspace_id') == WS_A


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_workspaces_assist_prompts_with_its_own_feedback_and_product_context_only(world, name):
    """The worker's run in A: the model is asked with A's review and A's product source, never B's or the
    deployment's."""
    _work(name, SCOPES['A'][0], P_A)
    [prompt] = world.prompts
    assert ('alderbrook customers wait too long' in prompt, 'alderbrook source text' in prompt) == (True, True)
    assert [word for word in ('bramblewood', 'deployment customers', 'deployment source') if word in prompt] == []


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_started_assist_completes_in_the_worker_in_its_workspace(world, name):
    """The route's event, handed to the worker (shared/assist_jobs.py ``run``): its model calls are counted to A, it
    prompts with A's feedback and its outcome lands on A's row."""
    _status, answer = _call(world, name, ED, P_A, WS_A)
    [(_function, event)] = [entry.args for entry in world.invoke.call_args_list]
    with patch.object(assist_jobs, 'message_scope', wraps=assist_jobs.message_scope) as counted:
        assert assist_jobs.run(event, projects_handler.ASSIST_WORK) == {'status': assist_jobs.COMPLETED}
    assert [call.args[0].get('workspace_id') for call in counted.call_args_list] == [WS_A]
    [row] = world.job_rows()
    assert (row['pk'], row['job_id'], row['status']) == (f'WS#{WS_A}#PROJECT#{P_A}', answer['job_id'], 'completed')
    [prompt] = world.prompts
    assert 'alderbrook customers wait too long' in prompt


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_workspaces_assist_names_categories_by_its_own_labels(world, name):
    """``delivery`` is labelled in each scope's own categories configuration: A's prompt names it by A's label."""
    for scope, word, _project in SCOPES.values():
        put_config_item(world.world.aggregates, 'categories', CATEGORIES_SETTINGS_KEY, scope,
                        {'categories': [{'name': 'delivery', 'description': f'{word.title()} Deliveries'}]})
    _work(name, SCOPES['A'][0], P_A)
    [prompt] = world.prompts
    assert [label for label in ('Alderbrook', 'Bramblewood', 'Deployment') if f'{label} Deliveries' in prompt] == \
        ['Alderbrook']


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_members_assist_carries_their_category_scope_in_their_workspace(world, name):
    """A restricts its ``web`` source, the deployment its ``email``: A's editor (no grant of their own) starts the
    assist with A's restriction in its job's config, never the deployment's, and the worker applies it: A's one
    review, from ``web``, never reaches the prompt."""
    for scope, source in ((SCOPES['A'][0], 'web'), (None, 'email')):
        put_config_item(world.world.aggregates, SOURCES_KIND, SOURCES_SETTINGS_KEY, scope,
                        {'sources': [{'id': source, 'restricted': True}]})
    assert _call(world, name, ED, P_A, WS_A)[0] == 202
    [row] = world.job_rows()
    assert row['config'][category_access.SCOPE_CONFIG_KEY]['source_deny'] == ['web']
    [(_function, event)] = [entry.args for entry in world.invoke.call_args_list]
    assist_jobs.run(event, projects_handler.ASSIST_WORK)
    assert [prompt for prompt in world.prompts if 'alderbrook customers' in prompt] == []


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_workspace_viewer_starts_no_assist(world, name):
    """An assist is a POST the gate holds to EDIT; a viewer of A reads only: refused, no job, no invoke."""
    assert _call(world, name, VI, P_A, WS_A)[0] == 403
    assert (world.job_rows(), world.invoke.call_args_list) == ([], [])


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', sorted(ROUTES))
def test_with_the_seam_off_an_assist_is_the_deployments_whatever_the_header(world, monkeypatch, name):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert _call(world, name, DAN, P_DEP, WS_A)[0] == 202
    assert [row['pk'] for row in world.job_rows()] == [f'PROJECT#{P_DEP}']
    [(_function, event)] = [entry.args for entry in world.invoke.call_args_list]
    assert 'workspace_id' not in event


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_the_deployments_assist_prompts_with_the_deployments_feedback_and_context(world, name):
    _work(name, None, P_DEP)
    [prompt] = world.prompts
    assert ('deployment customers wait too long' in prompt, 'deployment source text' in prompt) == (True, True)
    assert [word for word in ('alderbrook', 'bramblewood') if word in prompt] == []
