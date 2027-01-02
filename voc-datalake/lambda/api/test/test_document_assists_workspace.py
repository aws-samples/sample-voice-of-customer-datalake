"""A document's two assists in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S8, part 3).

The persona review (``POST /projects/{id}/documents/{document_id}/persona-review``) and "Revise from comments"
(``…/revise-from-comments``) start an assist job in the request's scope: the document, its threads and its reviewers
are read there, the job's row is the workspace's and its event names it (api/projects_handler.py ``_started_assist``).
The worker runs the work there (``assist_jobs.Work(per_workspace=True, in_scope=True)``): the review's personas (the
project's own) and the comments it files, the pass's threads and its evidence (by id on the workspace's
``gsi4-by-feedback-id`` partition) are the workspace's. Until the flip (3h-S12) ``RESOLVE`` is off, so every assist is
the deployment's, exactly as before (pinned below).

The cases build on test_comment_routes_workspace.py's world (in each of A, B and the deployment a PR/FAQ ``pr1`` with
one open thread ``C1`` whose text names its scope) and add, in each scope, a persona ``pe1`` and the review ``f1`` the
PR/FAQ cites, each naming its scope, so a prompt or a write in the wrong scope differs from A's.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest
from moto_helpers import pk_sk_table
from test_comment_routes_workspace import C1, SCOPES, _comments_pk, _series_id, decisions, seam_world
from test_comment_routes_workspace import world as comment_world
from test_jobs_workspace import NO_WORKSPACE, OUTSIDERS, WS_NONE
from test_project_routes_workspace import BEA, ED, P_A, P_DEP, UNKNOWN, VI, WS_A, WS_B, World, _rows

import projects
import projects_handler
from shared import ai_mode, assist_jobs, document_review, document_revision, project_request_scope
from shared import document_comments as comments
from shared.company_personas import COMPANY_PERSONAS_CONTAINER
from shared.converse import ConverseResult
from shared.feedback_partitions import feedback_id_partition
from shared.project_keys import project_pk
from shared.test.moto_tables import create_feedback_table_by_date_and_id

#: The comment routes' world under the name this file's ``world`` builds on (and its own bases under theirs).
threads = comment_world
__all__ = ['decisions', 'seam_world']


@dataclass
class DocumentAssistWorld:
    """The comment routes' world (``threads``, its projects ``table``), voc-jobs, the worker's recorded invokes and
    the model's recorded prompts."""

    threads: World
    table: Any
    jobs: Any
    invoke: MagicMock
    prompts: list[str]

    def job_rows(self) -> list[dict]:
        """voc-jobs' rows, in key order."""
        return sorted(self.jobs.scan(ConsistentRead=True)['Items'], key=lambda item: (item['pk'], item['sk']))

    def __call__(self, method: str, path: str, claims: dict, **options: Any) -> tuple[int, Any]:
        return self.threads(method, path, claims, **options)


def _review_answer(word: str) -> str:
    return json.dumps({'stance': 'mixed', 'verdict': 'Fine.',
                       'comments': [{'quote': f'{word} launch draft', 'comment': 'Say more.'}]})


@pytest.fixture
def world(threads: World, monkeypatch: pytest.MonkeyPatch) -> DocumentAssistWorld:
    table = threads.table
    feedback = create_feedback_table_by_date_and_id('feedback')
    day = datetime.now(UTC).strftime('%Y-%m-%d')
    for scope, word, project_id in SCOPES.values():
        table.put_item(Item={'pk': project_pk(project_id, workspace=scope), 'sk': 'PERSONA#pe1', 'persona_id': 'pe1',
                             'name': f'{word} persona', 'goals': [f'{word} goals']})
        table.update_item(Key={'pk': project_pk(project_id, workspace=scope), 'sk': 'PRFAQ#pr1'},
                          UpdateExpression='SET input_feedback_ids = :ids', ExpressionAttributeValues={':ids': ['f1']})
        prefix = f'WS#{scope.ws}#' if scope is not None else ''
        feedback.put_item(Item={'pk': f'{prefix}SOURCE#web', 'sk': 'FEEDBACK#f1', 'feedback_id': 'f1',
                                'gsi4pk': feedback_id_partition(scope, 'f1'), 'date': day, 'source_platform': 'web',
                                'category': 'delivery', 'original_text': f'{word} evidence'})
    jobs = pk_sk_table('jobs')
    monkeypatch.setenv('ASSIST_WORKER_FUNCTION', 'voc-projects-assist')
    # The caller's category scope and way of working are read from voc-aggregates (empty here: no restriction).
    aggregates = pk_sk_table('aggregates')
    prompts: list[str] = []
    invoke = MagicMock(name='invoke_lambda_async')
    for owner, name, value in ((projects_handler, 'get_aggregates_table', lambda: aggregates),
                               (projects_handler, 'get_projects_table', lambda: table),
                               (projects_handler, 'get_jobs_table', lambda: jobs),
                               (assist_jobs, 'get_jobs_table', lambda: jobs),
                               (assist_jobs, 'invoke_lambda_async', invoke),
                               (projects, 'feedback_table', feedback)):
        monkeypatch.setattr(owner, name, value)

    def review_model(prompt: str = '', system_prompt: str = '', **_options: Any) -> ConverseResult:
        prompts.append(f'{system_prompt}\n{prompt}')
        word = next((w for _s, w, _p in SCOPES.values() if f'{w} launch draft' in prompt), 'none')
        return ConverseResult(text=_review_answer(word), model_id='model-x')

    def revise_model(prompt: str = '', system_prompt: str = '', **_options: Any) -> ConverseResult:
        prompts.append(f'{system_prompt}\n{prompt}')
        word = next((w for _s, w, _p in SCOPES.values() if f'{w} launch draft' in prompt), 'none')
        change = {'before': f'{word} launch draft', 'after': f'{word} launch plan', 'threads': ['T1'],
                  'reason': 'Clearer.'}
        return ConverseResult(text=json.dumps({'recommendations': [{'thread': 'T1', 'text': 'Add a date.'}],
                                               'changes': [change]}), model_id='model-x')

    monkeypatch.setattr(document_review, 'converse_detailed', review_model)
    monkeypatch.setattr(document_revision, 'converse_detailed', revise_model)
    return DocumentAssistWorld(threads, table, jobs, invoke, prompts)


#: Each threaded document assist route (projects_handler.DOC_ASSIST_ROUTES) by a short id: its method, template, path
#: after the project, its body and its job type.
ROUTES: Final[dict[str, tuple[str, str, str, dict, str]]] = {
    'review': ('POST', '/projects/<project_id>/documents/<document_id>/persona-review', '/documents/pr1/persona-review',
               {}, 'assist_persona_review'),
    'revise': ('POST', '/projects/<project_id>/documents/<document_id>/revise-from-comments',
               '/documents/pr1/revise-from-comments', {'thread_ids': [C1]}, document_revision.ASSIST_JOB_TYPE),
}


def _call(world: DocumentAssistWorld, name: str, claims: dict, project_id: str, ws: str | None) -> tuple[int, Any]:
    method, _, rest, body, _job_type = ROUTES[name]
    return world(method, f'/projects/{project_id}{rest}', claims, ws=ws, body=body)


def _run(world: DocumentAssistWorld) -> dict:
    """The worker's run of the one job the route started (the route's own event)."""
    [(_function, event)] = [entry.args for entry in world.invoke.call_args_list]
    return assist_jobs.run(event, projects_handler.ASSIST_WORK)


def test_every_threaded_document_assist_route_has_its_isolation_case():
    assert {(method, template) for method, template, *_ in ROUTES.values()} == projects_handler.DOC_ASSIST_ROUTES
    assert projects_handler.DOC_ASSIST_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.DOC_ASSIST_ROUTES.isdisjoint(projects_handler.NOT_YET)
    for *_rest, job_type in ROUTES.values():
        work = projects_handler.ASSIST_WORK[job_type]
        assert (work.per_workspace, work.in_scope) == (True, True)


# ── Isolation: the one 404, before any read (test_jobs_workspace.py's outsiders) ──────────────────────────────────

@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_reads_nothing(world, name, outsider):
    claims, named = OUTSIDERS[outsider]
    before = _rows(world.table)
    refused = AssertionError('read before the refusal')
    with patch.object(projects_handler.project_gate, 'read_gate_meta', side_effect=refused), \
            patch.object(projects_handler.document_series, 'find_document', side_effect=refused):
        # The workspace the outsider names, and one that names no workspace at all: the same answer.
        answers = {ws: _call(world, name, claims, P_A, ws) for ws in (named, WS_NONE)}
    assert list(answers.values()) == [NO_WORKSPACE] * 2
    assert (_rows(world.table), world.job_rows(), world.invoke.call_args_list) == (before, [], [])


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404_for_its_document_assist(world, name):
    """B's admin, naming B, for A's project: the answer of a project id that exists nowhere, nothing started."""
    answers = {project_id: _call(world, name, BEA, project_id, WS_B) for project_id in (P_A, UNKNOWN)}
    assert answers[P_A][0] == 404
    assert answers[P_A] == answers[UNKNOWN]
    assert not world.job_rows()
    assert not world.invoke.called


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_workspace_viewer_starts_no_document_assist(world, name):
    """Both assists are POSTs the gate holds to EDIT: A's viewer is refused, and nothing starts."""
    status, _answer = _call(world, name, VI, P_A, WS_A)
    assert (status, len(world.job_rows()), world.invoke.call_count) == (403, 0, 0)


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_members_document_assist_starts_its_job_in_their_workspace(world, name):
    """A's editor: one job row in A's project partition, one worker event naming A."""
    status, answer = _call(world, name, ED, P_A, WS_A)
    keys = [(row['pk'], row['sk']) for row in world.job_rows()]
    named = [entry.args[1].get('workspace_id') for entry in world.invoke.call_args_list]
    assert (status, keys, named) == (202, [(f'WS#{WS_A}#PROJECT#{P_A}', f'JOB#{answer["job_id"]}')], [WS_A])


def test_a_workspaces_persona_review_asks_its_own_persona_and_files_in_its_own_series(world):
    others = {name: [r for r in _rows(world.table) if r['pk'] == _comments_pk(name)] for name in ('B', 'deployment')}
    assert _call(world, 'review', ED, P_A, WS_A)[0] == 202
    assert _run(world) == {'status': assist_jobs.COMPLETED}
    [prompt] = world.prompts
    assert ('alderbrook persona' in prompt, 'alderbrook launch draft' in prompt) == (True, True)
    assert [word for word in ('bramblewood', 'deployment') if word in prompt] == []
    filed = [r for r in _rows(world.table) if r['pk'] == _comments_pk('A') and r['sk'] != f'C#{C1}'
             and r['sk'].startswith('C#')]
    # The persona's verdict and its comment, both filed as A's persona in A's series.
    assert filed
    assert {thread['author']['name'] for thread in filed} == {'alderbrook persona'}
    assert {name: [r for r in _rows(world.table) if r['pk'] == _comments_pk(name)]
            for name in ('B', 'deployment')} == others


def test_a_workspaces_revise_pass_reads_its_own_threads_and_evidence(world):
    assert _call(world, 'revise', ED, P_A, WS_A)[0] == 202
    assert _run(world) == {'status': assist_jobs.COMPLETED}
    [prompt] = world.prompts
    assert [word in prompt for word in ('alderbrook launch draft', 'alderbrook thread', 'alderbrook evidence')] == \
        [True, True, True]
    assert [word for word in ('bramblewood', 'deployment') if word in prompt] == []
    [row] = world.job_rows()
    assert [entry['thread_id'] for entry in row['result']['recommendations']] == [C1]


def _scope_rows(world: DocumentAssistWorld, name: str) -> list[dict]:
    """Every row of the scope ``name``'s project and series partitions."""
    scope, _word, project_id = SCOPES[name]
    keys = {project_pk(project_id, workspace=scope), _comments_pk(name)}
    return [row for row in _rows(world.table) if row['pk'] in keys]


def test_a_project_without_personas_is_reviewed_by_its_own_workspaces_company_library(world):
    """A's project has no persona of its own: A's company library reviews it, never the deployment's."""
    table = world.table
    table.delete_item(Key={'pk': project_pk(P_A, workspace=SCOPES['A'][0]), 'sk': 'PERSONA#pe1'})
    for name in ('A', 'deployment'):
        scope, word, _project = SCOPES[name]
        table.put_item(Item={'pk': project_pk(COMPANY_PERSONAS_CONTAINER, workspace=scope), 'sk': 'PERSONA#cp1',
                             'persona_id': 'cp1', 'name': f'{word} company persona',
                             'created_at': '2026-11-01T00:00:00+00:00'})
    assert _call(world, 'review', ED, P_A, WS_A)[0] == 202
    assert _run(world) == {'status': assist_jobs.COMPLETED}
    [prompt] = world.prompts
    assert ('alderbrook company persona' in prompt, 'deployment company persona' in prompt) == (True, False)


def test_a_persona_comment_in_another_scopes_series_does_not_stop_the_workspaces_own(world):
    """The review files a persona's comment once per quote, judged on its own series' threads: the same persona's
    comment on the same quote under A's project and series ids but in the deployment's partition
    (``DCOMMENTS#{P_A}#{series}``, no workspace) is not A's, so A's comment is filed; a review that read the series
    without its workspace would find that one and skip A's."""
    scope = None
    document = {'document_id': 'pr1', 'version': 1, 'document_type': 'prfaq', 'base_title': 'Launch'}
    item = comments.thread_item(project_id=P_A, series_id=_series_id(P_A), document=document,
                                author=comments.persona_author('pe1', 'alderbrook persona'), text='Say more.',
                                anchor={'exact': 'alderbrook launch draft', 'prefix': '', 'suffix': '',
                                        'heading': ''}, workspace=scope)
    comments.put_thread(world.table, item, workspace=scope)
    assert _call(world, 'review', ED, P_A, WS_A)[0] == 202
    assert _run(world) == {'status': assist_jobs.COMPLETED}
    filed = [r for r in _rows(world.table) if r['pk'] == _comments_pk('A') and r['sk'] != f'C#{C1}'
             and r['sk'].startswith('C#') and (r.get('anchor') or {}).get('exact') == 'alderbrook launch draft']
    assert len(filed) == 1


def test_an_applied_pass_writes_its_version_and_its_marks_in_its_own_workspace(world):
    """ED works AI-driven (the default): A's pass applies its grounded change as A's next version and marks A's
    thread addressed; B's and the deployment's rows are untouched."""
    others = {name: _scope_rows(world, name) for name in ('B', 'deployment')}
    assert _call(world, 'revise', ED, P_A, WS_A)[0] == 202
    assert _run(world) == {'status': assist_jobs.COMPLETED}
    [row] = world.job_rows()
    assert row['result']['outcome'] == document_revision.OUTCOME_APPLIED
    versions = [r for r in _scope_rows(world, 'A') if r.get('content') == 'alderbrook launch plan']
    assert [r['version'] for r in versions] == [2]
    [thread] = [r for r in _scope_rows(world, 'A') if r.get('sk') == f'C#{C1}']
    assert thread['addressed']['version'] == 2
    assert {name: _scope_rows(world, name) for name in ('B', 'deployment')} == others


def test_a_proposal_pass_saved_in_its_workspace_is_recorded_as_that_revise(world):
    """ED works AI-assisted: A's pass proposes; saving the proposal through the document's edit in A records the new
    version as that pass's revise."""
    # The api suites' conftest answers every way-of-working read with the default (AI-driven); a nested patch wins.
    assisted = ai_mode.AiMode(mode=ai_mode.MODE_AI_ASSISTED, saved=True)
    with patch('shared.ai_mode.get_ai_mode', return_value=assisted):
        _status, started = _call(world, 'revise', ED, P_A, WS_A)
    assert _run(world) == {'status': assist_jobs.COMPLETED}
    [row] = world.job_rows()
    assert row['result']['outcome'] == document_revision.OUTCOME_PROPOSAL
    status, answer = world('PUT', f'/projects/{P_A}/documents/pr1', ED, ws=WS_A,
                           body={'content': 'alderbrook launch plan', 'revise_job_id': started['job_id']})
    assert status == 200, answer
    [saved] = [r for r in _scope_rows(world, 'A') if r.get('content') == 'alderbrook launch plan']
    assert (saved.get('edit_kind'), saved.get('revise_job_id')) == ('revise', started['job_id'])


def test_a_proposals_save_reads_the_pass_in_its_own_workspace(world):
    """Saving a pass's proposal (``PUT …/documents/{id}`` with ``revise_job_id``) reads the pass's job row in the
    request's workspace: a completed proposal pass that exists only in the deployment's partition is not found in A,
    and nothing is saved."""
    job = {'pk': f'PROJECT#{P_A}', 'sk': 'JOB#job_dep_pass', 'job_id': 'job_dep_pass', 'project_id': P_A,
           'job_type': document_revision.ASSIST_JOB_TYPE, 'status': 'completed',
           'result': {'outcome': document_revision.OUTCOME_PROPOSAL, 'changes': []}}
    world.jobs.put_item(Item=job)
    before = _rows(world.table)
    status, answer = world('PUT', f'/projects/{P_A}/documents/pr1', ED, ws=WS_A,
                           body={'content': 'alderbrook launch draft, revised', 'revise_job_id': 'job_dep_pass'})
    assert (status, answer.get('error')) == (400, document_revision.REVISION_NOT_FOUND)
    assert _rows(world.table) == before


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', sorted(ROUTES))
def test_with_the_seam_off_a_document_assist_is_the_deployments_whatever_the_header(world, monkeypatch, name):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
    status, _answer = _call(world, name, DAN, P_DEP, WS_A)
    events = [entry.args[1] for entry in world.invoke.call_args_list]
    assert (status, [row['pk'] for row in world.job_rows()]) == (202, [f'PROJECT#{P_DEP}'])
    assert [event.get('workspace_id') for event in events] == [None]
    assert _run(world) == {'status': assist_jobs.COMPLETED}
    [prompt] = world.prompts
    assert 'deployment launch draft' in prompt
    assert [word for word in ('alderbrook', 'bramblewood') if word in prompt] == []

