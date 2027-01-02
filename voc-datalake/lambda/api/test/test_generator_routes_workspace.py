"""The PRD, the PR/FAQ, the product report and a decision's Pursue in a workspace, behind the seam
(docs/multi-workspace.md, "3h, the switch"; 3h-S8, part 4).

``POST /projects/{id}/document`` (the PRD and the PR/FAQ), ``POST /projects/{id}/product-report`` and
``POST /projects/{id}/decisions/{document_id}/pursue`` start their document-generator job in the request's scope: the
AI-writing check reads the project's owner there, the methodology forecast reads that project's artifacts, Pursue
reads its decision there and notes the seeded job on it, the job row is the workspace's and the generator's event (or
the state machine's input) names the workspace (api/projects_handler.py ``_job_event``), which the worker reads
(jobs/document_generator/test/test_document_jobs_workspace.py). The report's work, handed that workspace, reads its
product context and sources and saves its document there. Until the flip (3h-S12) ``RESOLVE`` is off, so every job is
the deployment's, exactly as before (pinned below).

The cases build on test_job_work_routes_workspace.py's world (test_jobs_workspace.py's, on
test_product_routes_workspace.py's A, B and the deployment's project, each with a ready product source and a product
context naming its scope, and voc-jobs; then voc-feedback, two reviews in A and one each in B and the deployment), and
add a Pursue decision ``dec1``
in each scope and a persona in A's project only. A PRD or a PR/FAQ with the feedback as its only evidence is refused
in a workspace with no reviews (7.616.00).
"""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any, Final, NamedTuple
from unittest.mock import MagicMock, patch

import pytest
from test_job_work_routes_workspace import world as job_work_world
from test_jobs_workspace import OUTSIDERS, SCOPES, JobWorld
from test_jobs_workspace import world as job_world
from test_product_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_product_routes_workspace import ED, NOW, P_A, P_B, P_DEP, VI, WS_A, WS_B, _pk
from test_product_routes_workspace import world as product_world
from workspace_route_cases import (
    Answer,
    a_job_started_in,
    assert_an_outsider_gets_no_workspace,
    assert_another_workspaces_member_gets_a_missing_projects_404,
    assert_the_deployments_job_started,
    call,
    nothing_changes,
    rows_outside,
    the_one_invoke,
)

import product_context
import projects
import projects_handler
from shared import project_request_scope
from shared.feedback_partitions import date_partition
from shared.ws_repo import WorkspaceScope

#: test_product_routes_workspace.py's world (the seam on), which test_jobs_workspace.py's ``world`` builds on; that
#: world (voc-jobs); and test_job_work_routes_workspace.py's on it (voc-feedback: two reviews in A, one each in B and
#: the deployment), which this file's own ``world`` builds on, as a PRD or a PR/FAQ on the feedback alone reads it.
products = product_world
jobs_world = job_world
feedback_world = job_work_world

PROJECTS: Final = {'A': (WS_A, P_A), 'B': (WS_B, P_B), 'deployment': (None, P_DEP)}


@pytest.fixture
def world(feedback_world: JobWorld) -> JobWorld:
    table = feedback_world.world.projects
    for ws, project_id in PROJECTS.values():
        table.put_item(Item={'pk': _pk(ws, project_id), 'sk': 'DOC#dec1', 'document_id': 'dec1',
                             'document_type': 'decision', 'title': 'Ship the importer', 'content': 'x', 'revision': 1,
                             'created_at': NOW, 'decision': {'verdict': 'pursue', 'rationale': 'Most asked for',
                                                             'history': []}})
    table.put_item(Item={'pk': _pk(WS_A, P_A), 'sk': 'PERSONA#pe1', 'persona_id': 'pe1', 'name': 'Pat'})
    return feedback_world


class Route(NamedTuple):
    """A threaded generator route: its method, template, path after the project, body and the doc_type its job runs."""

    method: str
    template: str
    rest: str
    body: dict
    doc_type: str


#: Each threaded generator route (projects_handler.GENERATOR_ROUTES) by a short id.
ROUTES: Final[dict[str, Route]] = {
    'prd': Route('POST', '/projects/<project_id>/document', '/document',
                 {'doc_type': 'prd', 'title': 'Faster refunds', 'feature_idea': 'Refund in a day'}, 'prd'),
    'prfaq': Route('POST', '/projects/<project_id>/document', '/document',
                   {'doc_type': 'prfaq', 'title': 'Faster refunds', 'feature_idea': 'Refund in a day'}, 'prfaq'),
    'report': Route('POST', '/projects/<project_id>/product-report', '/product-report', {}, 'product_report'),
    'pursue': Route('POST', '/projects/<project_id>/decisions/<document_id>/pursue', '/decisions/dec1/pursue', {},
                    'prfaq'),
}


#: What an outsider's call never reaches: the project gate's read and Pursue's decision read.
GENERATOR_GATE_READS: Final = ((projects_handler.project_gate, 'read_gate_meta'),
                               (projects_handler.decision_records, 'stored_decision'))


def _call(world: JobWorld, name: str, claims: dict, project_id: str, ws: str | None) -> Answer:
    return call(world, ROUTES[name], claims, project_id, ws)


def test_every_threaded_generator_route_has_its_isolation_case():
    assert {(route.method, route.template) for route in ROUTES.values()} == projects_handler.GENERATOR_ROUTES
    assert projects_handler.GENERATOR_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.GENERATOR_ROUTES.isdisjoint(projects_handler.NOT_YET)
    assert projects_handler.THREADED_FAMILIES['test_generator_routes_workspace.py'] == \
        projects_handler.GENERATOR_ROUTES


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_nothing_is_touched(world, name, outsider):
    assert_an_outsider_gets_no_workspace(GENERATOR_GATE_READS, world, ROUTES[name], outsider)


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404(world, name):
    """B's admin, in B, addressing A's project: what a project id that exists nowhere gets, nothing started."""
    assert_another_workspaces_member_gets_a_missing_projects_404(world, ROUTES[name])


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_members_generation_starts_its_job_in_their_workspace(world, name):
    """The job row is A's; the generator's event names A and the doc_type; nothing of B or the deployment changes."""
    others = rows_outside(world, WS_A)
    job_id, row = a_job_started_in(world, 'A', _call(world, name, ED, P_A, WS_A), 'sub-ed')
    assert row['gsi1pk'] == f'WS#{WS_A}#STATUS#pending'
    function, event = the_one_invoke(world)
    assert function == projects_handler.DOCUMENT_GENERATOR_FUNCTION
    assert (event.get('workspace_id'), event['project_id'], event['job_id'], event['doc_config']['doc_type']) == (
        WS_A, P_A, job_id, ROUTES[name].doc_type)
    assert rows_outside(world, WS_A) == others


# ── A document on the feedback alone, in a workspace with no reviews (7.616.00, P3-1's follow-up) ──────────────────

#: The route's 400 (shared/methodology.py DOCUMENT_NO_FEEDBACK_MESSAGE): the import to make, or other evidence to add.
NO_REVIEWS: Final = ('No feedback data found for the given filters: import reviews first, or ground the document in '
                     'personas or documents too')


def _reviews_of(ws: str | None) -> list[dict[str, Any]]:
    """``ws``'s review rows (None: the deployment's)."""
    rows = projects.feedback_table.scan(ConsistentRead=True)['Items']
    return [row for row in rows if (row['pk'].startswith(f'WS#{ws}#') if ws else not row['pk'].startswith('WS#'))]


def _without_reviews(ws: str | None = WS_A) -> None:
    """``ws``'s reviews removed (A's by default; None: the deployment's); the other scopes keep theirs."""
    for row in _reviews_of(ws):
        projects.feedback_table.delete_item(Key={'pk': row['pk'], 'sk': row['sk']})


def _a_reviews_aged(days: int) -> None:
    """A's reviews imported ``days`` ago instead of today (B and the deployment keep theirs)."""
    day = (datetime.now(UTC) - timedelta(days=days)).strftime('%Y-%m-%d')
    for row in _reviews_of(WS_A):
        projects.feedback_table.put_item(Item={
            **row, 'date': day, 'gsi1pk': date_partition(WorkspaceScope(WS_A), day),
            'gsi1sk': f'{day}T09:00:00+00:00#{row["feedback_id"]}', 'source_created_at': f'{day}T08:00:00Z'})


def _started_or_refused(world: JobWorld, extra: dict[str, Any]) -> tuple[int, int]:
    """A's PR/FAQ on the feedback alone with ``extra`` in its body: its status and how many reads the check made."""
    route = ROUTES['prfaq']
    with patch.object(projects, 'feedback_exists', wraps=projects.feedback_exists) as probe:
        status, _answer = call(world, route, ED, P_A, WS_A, {**route.body, **extra})
    return status, probe.call_count


@pytest.mark.parametrize(('name', 'extra'), [
    ('prd', {}),
    ('prfaq', {}),
    # Asked for, but none there for the job to read: still the feedback alone.
    ('prfaq', {'data_sources': {'feedback': True, 'personas': True}, 'selected_persona_ids': ['pe_gone']}),
    ('prfaq', {'data_sources': {'feedback': True, 'documents': True}, 'selected_document_ids': ['doc_gone']}),
    # A window as digits: bounded and stored as the job's (thirty days), so read, never skipped.
    ('prfaq', {'days': '30'}),
])
def test_a_document_on_the_feedback_alone_is_refused_in_a_workspace_with_no_reviews(world, name, extra):
    """A's reviews removed (B and the deployment keep theirs): the 400 naming the import, after one read, before any job
    row or work. The job used to write it from no review at all."""
    _without_reviews()
    route = ROUTES[name]
    with nothing_changes(world), patch.object(projects, 'feedback_exists', wraps=projects.feedback_exists) as probe:
        status, answer = call(world, route, ED, P_A, WS_A, {**route.body, **extra})
    assert (status, answer.get('error'), probe.call_count) == (400, NO_REVIEWS, 1)


@pytest.mark.parametrize(('name', 'body'), [
    ('pursue', None),  # its decision (a reference document) and A's persona ground it
    ('prfaq', {'data_sources': {'feedback': True, 'personas': True}}),  # A's persona pe1
    ('prfaq', {'data_sources': {'feedback': True, 'documents': True}}),  # A's decision dec1
    ('prfaq', {'data_sources': {'feedback': False}}),
])
def test_a_document_grounded_otherwise_starts_without_reviews_and_without_the_read(world, name, body):
    _without_reviews()
    route = ROUTES[name]
    with patch.object(projects, 'feedback_exists', wraps=projects.feedback_exists) as probe:
        answer = call(world, route, ED, P_A, WS_A, None if body is None else {**route.body, **body})
    job_id, _row = a_job_started_in(world, 'A', answer, 'sub-ed')
    assert (the_one_invoke(world)[1]['job_id'], probe.call_count) == (job_id, 0)


# The read is the job's own: A's reviews (two, `web`, `delivery`, imported today) outside what the document reads are
# none to it, and inside it they are found (voc-eval's G1-G3).

@pytest.mark.parametrize(('sources', 'status'), [(['app_store'], 400), (['web'], 200)])
def test_the_read_is_of_the_documents_own_sources(world, sources, status):
    assert _started_or_refused(world, {'feedback_sources': sources}) == (status, 1)


@pytest.mark.parametrize(('days', 'status'), [(30, 400), (60, 200)])
def test_the_read_is_of_the_documents_own_window(world, days, status):
    _a_reviews_aged(40)
    assert _started_or_refused(world, {'days': days}) == (status, 1)


@pytest.mark.parametrize(('categories', 'status'), [(['billing'], 400), (['delivery'], 200)])
def test_the_read_is_in_the_callers_own_categories(world, categories, status):
    """A caller whose categories leave A's reviews out finds none, as the job, which reads in the captured scope. (The
    source named keeps the read on the by-date index, which this world's table has; the scope is judged per row.)"""
    scope = {'all': False, 'categories': categories}
    with patch.object(projects_handler, '_caller_category_scope', return_value=scope):
        assert _started_or_refused(world, {'feedback_sources': ['web']}) == (status, 1)


def _with_the_category_index(monkeypatch: pytest.MonkeyPatch) -> Any:
    """voc-feedback as deployed for this read (by date, by category, by id), holding the world's reviews, each also
    keyed on its category (shared/feedback_partitions.py ``category_partition``); its query spied on."""
    import boto3
    from moto_helpers import indexed_table

    from shared.feedback_partitions import category_partition

    table = indexed_table(boto3.resource('dynamodb', region_name='us-east-1'), 'feedback-by-category', {
        'gsi1-by-date': ('gsi1pk', 'gsi1sk'), 'gsi2-by-category': ('gsi2pk', 'gsi2sk'),
        'gsi4-by-feedback-id': ('gsi4pk', None)})
    for row in projects.feedback_table.scan(ConsistentRead=True)['Items']:
        ws = row['pk'].split('#')[1] if row['pk'].startswith('WS#') else None
        table.put_item(Item={**row, 'gsi2pk': category_partition(WorkspaceScope(ws) if ws else None, row['category']),
                             'gsi2sk': f"-0.5#{row['source_created_at']}"})
    spy = MagicMock(wraps=table.query)
    monkeypatch.setattr(table, 'query', spy)
    monkeypatch.setattr(projects, 'feedback_table', table)
    return spy


@pytest.mark.parametrize(('categories', 'status'), [(['billing'], 400), (['delivery'], 200)])
def test_a_restricted_caller_naming_no_source_is_read_on_the_category_index(world, monkeypatch, categories, status):
    """G3 where it walks: a caller restricted to categories who names no source reads those categories' partitions
    of ``gsi2-by-category`` (shared/feedback.py ``_PoolRequest.by_category``), A's own: A's two `delivery` reviews are
    none to a `billing` caller, and found by a `delivery` one."""
    spy = _with_the_category_index(monkeypatch)
    scope = {'all': False, 'categories': categories}
    with patch.object(projects_handler, '_caller_category_scope', return_value=scope):
        assert _started_or_refused(world, {}) == (status, 1)
    assert {call.kwargs.get('IndexName') for call in spy.call_args_list} == {'gsi2-by-category'}


@pytest.mark.parametrize(('days', 'stored'), [(99999, 9999), ('45', 45), (None, 30)])
def test_the_job_reads_the_window_the_route_stored(world, days, stored):
    """The route stores the bounded window (validate_requested_days, as research's), so the job's event carries the one
    the check read, never the body's."""
    route = ROUTES['prfaq']
    a_job_started_in(world, 'A', call(world, route, ED, P_A, WS_A, {**route.body, 'days': days}), 'sub-ed')
    window = the_one_invoke(world)[1]['doc_config']['days']
    assert (window, type(window)) == (stored, int)  # an int here, never the body's digits


def test_the_deployments_document_asking_for_board_requests_starts_unread_with_no_review(world, monkeypatch):
    """Board requests ground it (only their own read could count them, voc-eval's G4): no read, though the
    deployment holds no review."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    _without_reviews(None)
    with patch.object(projects, 'feedback_exists', wraps=projects.feedback_exists) as probe:
        status, _answer = world('POST', f'/projects/{P_DEP}/document', DAN, ws=WS_A, body=WITH_REQUESTS)
    assert (status, probe.call_count) == (200, 0)


@pytest.mark.parametrize('name', ['prd', 'prfaq', 'pursue'])
def test_the_methodology_forecast_reads_the_workspaces_project(world, name):
    """A's project has a persona and the deployment's id-twin partition none: the forecast does not call it missing."""
    status, answer = _call(world, name, ED, P_A, WS_A)
    assert status in (200, 202)
    missing = [step['step'] for step in answer['methodology']['skipped'] if step['reason'] == 'missing']
    assert 'personas' not in missing


def test_pursue_reads_its_workspaces_decision_and_notes_the_job_there(world):
    status, answer = _call(world, 'pursue', ED, P_A, WS_A)
    assert status == 202
    noted = world.world.row(WS_A, P_A, 'DOC#dec1')
    assert noted is not None
    assert noted['seeded_prfaq_job_id'] == answer['job_id']
    [(_, event)] = [entry.args for entry in world.invoke.call_args_list]
    assert (event['doc_config']['source_decision_id'], event['doc_config']['selected_document_ids'][0]) == (
        'dec1', 'dec1')
    for ws, project_id in (PROJECTS['B'], PROJECTS['deployment']):
        assert 'seeded_prfaq_job_id' not in world.world.row(ws, project_id, 'DOC#dec1')


def test_pursue_of_a_decision_only_in_another_scope_is_not_found_in_the_workspace(world):
    """The deployment's decision of the same id is not A's: A's own removed, Pursue answers 404, nothing started."""
    world.world.projects.delete_item(Key={'pk': _pk(WS_A, P_A), 'sk': 'DOC#dec1'})
    with nothing_changes(world):
        status, answer = _call(world, 'pursue', ED, P_A, WS_A)
    assert (status, answer.get('error')) == (404, 'Decision not found')


def test_a_prd_through_the_state_machine_names_the_workspace_in_its_input(world, monkeypatch):
    client = MagicMock(name='stepfunctions')
    boto = MagicMock(name='boto3')
    boto.client.return_value = client
    monkeypatch.setenv('DOCUMENT_STATE_MACHINE_ARN', 'arn:aws:states:us-east-1:123456789012:stateMachine:docs')
    monkeypatch.setattr(projects_handler, 'boto3', boto)
    status, answer = _call(world, 'prd', ED, P_A, WS_A)
    assert status == 200
    boto.client.assert_called_once_with('stepfunctions')
    started = client.start_execution.call_args.kwargs
    machine_input = json.loads(started['input'])
    assert (started['name'], machine_input.get('workspace_id'), machine_input['doc_config']['doc_type']) == (
        answer['job_id'], WS_A, 'prd')
    world.invoke.assert_not_called()


#: A PRD / PR-FAQ body asking for the feedback boards' requests (``data_sources.feature_requests``).
WITH_REQUESTS: Final = {**ROUTES['prd'].body, 'data_sources': {'feature_requests': True}}


@pytest.mark.parametrize('doc_type', ['prd', 'prfaq'])
def test_a_workspace_document_asking_for_board_requests_starts_in_that_workspace(world, doc_type):
    """8.00.00: a workspace's boards are its own, so its PRD / PR-FAQ may ask for their requests: the job is the
    workspace's and carries the flag (the generator reads that workspace's boards only)."""
    status, answer = world('POST', f'/projects/{P_A}/document', ED, ws=WS_A, body={**WITH_REQUESTS, 'doc_type': doc_type})
    assert status == 200
    [(_, event)] = [entry.args for entry in world.invoke.call_args_list]
    assert (event.get('workspace_id'), event['doc_config']['data_sources']['feature_requests']) == (WS_A, True)
    assert world.jobs.get_item(Key={'pk': SCOPES['A'][0], 'sk': f'JOB#{answer["job_id"]}'}).get('Item')


def test_a_workspace_document_with_board_requests_off_starts(world):
    body = {**WITH_REQUESTS, 'data_sources': {'feature_requests': False}}
    status, answer = world('POST', f'/projects/{P_A}/document', ED, ws=WS_A, body=body)
    assert status == 200
    [(_, event)] = [entry.args for entry in world.invoke.call_args_list]
    assert (event.get('workspace_id'), event['doc_config']['data_sources']['feature_requests']) == (WS_A, False)
    assert world.jobs.get_item(Key={'pk': SCOPES['A'][0], 'sk': f'JOB#{answer["job_id"]}'}).get('Item')


def test_the_deployments_document_asking_for_board_requests_starts_as_before(world, monkeypatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, answer = world('POST', f'/projects/{P_DEP}/document', DAN, ws=WS_A, body=WITH_REQUESTS)
    assert status == 200
    [(_, event)] = [entry.args for entry in world.invoke.call_args_list]
    assert ('workspace_id' in event, event['doc_config']['data_sources']['feature_requests']) == (False, True)
    assert world.jobs.get_item(Key={'pk': SCOPES['deployment'][0], 'sk': f'JOB#{answer["job_id"]}'}).get('Item')


def test_pursue_never_asks_for_board_requests():
    """Pursue's seeded PR/FAQ names its data sources itself (``pursue_doc_config``), never the boards', whatever the
    body says, so it needs no refusal of its own."""
    from shared import decision_records
    decision = {'document_id': 'dec1', 'title': 'T', 'decision': {'verdict': 'pursue', 'rationale': 'r'}}
    config = decision_records.pursue_doc_config(decision, {'data_sources': {'feature_requests': True}})
    assert 'feature_requests' not in config['data_sources']


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_workspace_viewer_starts_none(world, name):
    with nothing_changes(world):
        assert _call(world, name, VI, P_A, WS_A)[0] == 403


# ── The report's work in the workspace ───────────────────────────────────────────────────────────────────────────

def test_the_product_reports_work_reads_and_saves_in_its_workspace(world):
    """``generate_report`` handed A reads A's product context and ready source and saves its document in A only."""
    prompts: list[str] = []

    def model(prompt: str = '', **_options: Any) -> str:
        prompts.append(prompt)
        return '# Product description'

    before = rows_outside(world, WS_A)
    with patch('shared.converse.converse', model):
        result = product_context.generate_report(P_A, {}, workspace=WorkspaceScope(WS_A))
    [prompt] = prompts
    assert [word for word in ('alderbrook', 'bramblewood', 'deployment') if word in prompt] == ['alderbrook']
    assert 'alderbrook source text' in prompt
    document_id = result['document']['document_id']
    saved = [row for row in world.world.rows() if row['sk'].startswith('PRODUCT_REPORT#')]
    assert [(row['pk'], row['document_id']) for row in saved] == [(_pk(WS_A, P_A), document_id)]
    assert saved[0]['gsi1pk'] == f'{_pk(WS_A, P_A)}#DOCUMENTS'
    assert rows_outside(world, WS_A)[1] == before[1]


#: A product context the deployment holds under A's project id (its id-twin partition, ``PROJECT#{P_A}``): what a
#: report that read the deployment's context would take its title and its gate from.
TWIN_NAME: Final = 'deployment twin of alderbrook'


def _seed_deployment_twin_context(world: JobWorld) -> None:
    world.world.projects.put_item(Item={'pk': _pk(None, P_A), 'sk': 'PRODUCT_CONTEXT', 'product_name': TWIN_NAME,
                                        'one_liner': 'The twin in one line', 'created_at': NOW, 'updated_at': NOW})


def _report_in_a(body: dict | None = None) -> dict:
    with patch('shared.converse.converse', return_value='# Product description'):
        return product_context.generate_report(P_A, body or {}, workspace=WorkspaceScope(WS_A))


def test_the_reports_own_context_read_is_the_workspaces_not_the_deployments_twin(world):
    """The report's context read (its title, its gate) is A's own: the deployment's context of the same project id is
    never its title."""
    _seed_deployment_twin_context(world)
    saved = _report_in_a()['document']
    assert saved['title'] == 'Product description: alderbrook'
    assert world.world.row(WS_A, P_A, f'PRODUCT_REPORT#{saved["document_id"]}')['title'] == saved['title']


def test_a_workspace_project_with_nothing_to_report_is_refused_whatever_its_deployment_twin_holds(world):
    """A's project emptied (no context, no source): the 400 that says what to add, though the deployment's twin
    partition has fields; nothing is saved."""
    _seed_deployment_twin_context(world)
    for sk in ('PRODUCT_CONTEXT', 'PRODUCT_DOC#d1'):
        world.world.projects.delete_item(Key={'pk': _pk(WS_A, P_A), 'sk': sk})
    before = world.world.rows()
    with pytest.raises(product_context.ValidationError, match=r'^Add at least one product context field'):
        _report_in_a()
    assert world.world.rows() == before


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', sorted(ROUTES))
def test_with_the_seam_off_a_generation_starts_the_deployments_job_whatever_the_header(world, monkeypatch, name):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert_the_deployments_job_started(world, _call(world, name, DAN, P_DEP, WS_A))
    assert [row for row in world.job_rows() if row['pk'].startswith('WS#')] == [
        row for row in world.job_rows() if row['sk'] == 'JOB#job_1' and row['pk'].startswith('WS#')]
