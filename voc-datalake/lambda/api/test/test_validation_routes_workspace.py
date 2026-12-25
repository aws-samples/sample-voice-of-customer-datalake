"""The Validate step in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S3c, the Validate
step).

The Validation tab's view, the criteria (extracted by a job, or saved by hand), the plan (a job, or a blank one now),
the synthetic run and the report take the request's scope (api/projects_handler.py ``VALIDATION_ROUTES``): the
project's META and its ``validation`` block, its PRDs, personas, prototypes and documents are the workspace's, the four
jobs' rows and events are the workspace's and their works run there (``per_workspace``, ``in_scope``), and the report
carries the caller's category scope in the workspace. The testers' card (``PUT …/validation/form``, since 3h-S7's
card) is saved on the version's own pin form in the workspace's forms partition, and the view reads it there with its
own testers' answers. A prototype's HTML is read in the workspace (the prototype store keeps its
scope since 3h-S7's store, 7.309.00). Until the flip (3h-S12) ``RESOLVE`` is off, so every step is the deployment's, exactly as before.

The cases build on test_product_routes_workspace.py's world (A, B and the deployment, each with a project) and add a
PRD, a persona and a ``validation`` block per project, a PRD and a persona that only B holds, voc-feedback, voc-jobs and
the assist worker's recorded invokes.
"""
from __future__ import annotations

from typing import Any, Final, NamedTuple
from unittest.mock import MagicMock, patch

import pytest
from moto_helpers import pk_sk_table
from test_jobs_workspace import JobWorld
from test_product_routes_workspace import BUCKET, ED, P_A, P_B, P_DEP, VI, WS_A, WS_B, World, _pk
from test_product_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_product_routes_workspace import world as product_world
from workspace_route_cases import (
    Answer,
    assert_an_outsider_gets_no_workspace,
    assert_another_workspaces_member_gets_a_missing_projects_404,
    call,
    rows_outside,
    the_one_invoke,
)

import projects_handler
from shared import assist_jobs, category_access, project_request_scope, prototype_pins, validation_ai
from shared import project_validation as pv
from shared import project_validation_routes as routes
from shared.exceptions import ValidationError
from shared.prototypes import prototype_s3_key
from shared.source_profiles import SOURCES_KIND, SOURCES_SETTINGS_KEY
from shared.test.moto_tables import create_feedback_table_by_date_and_id
from shared.workspace_config import put_config_item
from shared.ws_repo import WorkspaceScope

#: test_product_routes_workspace.py's world (the seam on), under the name this file's own ``world`` builds on.
products = product_world

#: Each scope: its workspace id (None the deployment's), the word its rows hold, its project.
SCOPES: Final[dict[str, tuple[str | None, str, str]]] = {
    'A': (WS_A, 'alderbrook', P_A), 'B': (WS_B, 'bramblewood', P_B), 'deployment': (None, 'deployment', P_DEP)}
#: B's PRD and persona (``_seed``): named by A's editor in A, refused as ids that exist nowhere.
B_PRD: Final = 'prd_bramblewood'
B_PERSONA: Final = 'persona_bramblewood'
ACTOR: Final = {'sub': 'sub-seed', 'kind': 'user'}


class Route(NamedTuple):
    """A threaded Validate route: its method, template, path after the project and body."""

    method: str
    template: str
    rest: str
    body: dict | None


_V = '/projects/<project_id>/validation'
#: The testers' card's body valid inside A (3h-S7's card).
CARD_BODY: Final[dict[str, Any]] = {'tasks': [{'id': 't000001', 'text': 'Find the invoice'}], 'open': True,
                                    'language': 'en'}
#: Each threaded Validate route (projects_handler.VALIDATION_ROUTES) by a short id, with a body valid inside A.
ROUTES: Final[dict[str, Route]] = {
    'view': Route('GET', _V, '/validation', None),
    'criteria-extract': Route('POST', f'{_V}/criteria', '/validation/criteria', {'replace': True}),
    'criteria-save': Route('PUT', f'{_V}/criteria', '/validation/criteria',
                           {'criteria': [{'text': 'Paying takes two clicks', 'target': 4}]}),
    'plan': Route('POST', f'{_V}/plan', '/validation/plan', {'mode': 'blank'}),
    'synthetic': Route('POST', f'{_V}/synthetic', '/validation/synthetic', {}),
    'report': Route('POST', f'{_V}/report', '/validation/report', {}),
    'card': Route('PUT', f'{_V}/form', '/validation/form', CARD_BODY),
}
#: What an outsider's call never reaches: the project gate's read and the Validate step's tables.
NEVER_READ: Final = ((projects_handler.project_gate, 'read_gate_meta'), (routes, '_projects'))


def _seed(projects: Any, ws: str | None, project_id: str, word: str) -> None:
    """A PRD and a persona whose ids name the scope (``prd_alderbrook``), so a read in the wrong scope finds another
    id, never the same one; and the project's ``validation`` block."""
    pk = _pk(ws, project_id)
    projects.put_item(Item={'pk': pk, 'sk': f'PRD#prd_{word}', 'document_id': f'prd_{word}', 'document_type': 'prd',
                            'content': f'## Success Metrics\n- {word} customers find an invoice in a minute',
                            'created_at': '2026-11-28T09:00:00+00:00'})
    projects.put_item(Item={'pk': pk, 'sk': f'PERSONA#persona_{word}', 'persona_id': f'persona_{word}',
                            'name': f'{word} persona', 'tagline': f'{word} tagline',
                            'created_at': '2026-11-28T09:00:00+00:00'})
    block = {'criteria': [{'id': 'c000001', 'text': f'{word} criterion', 'target': 4}],
             'tasks': [{'id': 't000001', 'text': f'{word} task'}], 'revision': 1}
    projects.update_item(Key={'pk': pk, 'sk': 'META'}, UpdateExpression='SET #v = :v',
                         ExpressionAttributeNames={'#v': 'validation'}, ExpressionAttributeValues={':v': pv.to_dynamo(block)})


@pytest.fixture
def world(products: World, monkeypatch: pytest.MonkeyPatch) -> JobWorld:
    for ws, word, project_id in SCOPES.values():
        _seed(products.projects, ws, project_id, word)
    feedback = create_feedback_table_by_date_and_id('feedback')
    jobs = pk_sk_table('jobs')
    invoke = MagicMock(name='invoke_lambda_async')
    monkeypatch.setattr(routes, 'get_projects_table', lambda: products.projects)
    monkeypatch.setattr(routes, 'get_aggregates_table', lambda: products.aggregates)
    monkeypatch.setattr(routes, 'get_feedback_table', lambda: feedback)
    monkeypatch.setattr(routes, 'get_s3_client', lambda: products.s3)
    monkeypatch.setattr(assist_jobs, 'get_jobs_table', lambda: jobs)
    monkeypatch.setattr(projects_handler, 'get_jobs_table', lambda: jobs)
    monkeypatch.setattr(assist_jobs, 'invoke_lambda_async', invoke)
    return JobWorld(products, jobs, invoke)


def _call(world: JobWorld, name: str, claims: dict = ED, *, project_id: str = P_A, ws: str | None = WS_A,
          body: dict | None = None) -> Answer:
    """``name`` on ``project_id`` as ``claims`` in ``ws`` (A's editor on A's project by default)."""
    return call(world, ROUTES[name], claims, project_id, ws, body)


def _block(world: JobWorld, ws: str | None, project_id: str) -> dict[str, Any]:
    return pv.block_of(world.world.row(ws, project_id, 'META'))


def _documents(world: JobWorld, ws: str | None, project_id: str) -> list[dict]:
    return [row for row in world.world.rows() if row['pk'] == _pk(ws, project_id) and row['sk'].startswith('DOC#')]


def _started(world: JobWorld, answer: Answer, job_type: str) -> dict:
    """The one job ``answer`` started: A's row of ``job_type``, its event naming A; the event."""
    status, body = answer
    assert status == 202, body
    [row] = world.job_rows()
    assert (row['pk'], row['job_type'], row['job_id']) == (_pk(WS_A, P_A), job_type, body['job_id'])
    event = the_one_invoke(world)[1]
    assert event.get('workspace_id') == WS_A
    return event


def _run(event: dict) -> dict:
    return assist_jobs.run(event, projects_handler.ASSIST_WORK)


def _job(world: JobWorld) -> dict:
    [row] = world.job_rows()
    return row


# ── Which routes move ─────────────────────────────────────────────────────────────────────────────────────────────

def test_every_threaded_validate_route_has_its_isolation_case():
    assert {(route.method, route.template) for route in ROUTES.values()} == projects_handler.VALIDATION_ROUTES
    assert projects_handler.VALIDATION_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.VALIDATION_ROUTES.isdisjoint(projects_handler.NOT_YET)
    assert projects_handler.THREADED_FAMILIES['test_validation_routes_workspace.py'] == \
        projects_handler.VALIDATION_ROUTES


@pytest.mark.parametrize('job_type', sorted(routes.ASSIST_WORK))
def test_every_validate_job_runs_in_its_jobs_workspace(job_type):
    work = projects_handler.ASSIST_WORK[job_type]
    assert (work.per_workspace, work.in_scope) == (True, True)


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404(world, name):
    """B's admin, in B, naming A's project at a Validate route: the 404 of a project nowhere, nothing changed."""
    route = ROUTES[name]
    assert_another_workspaces_member_gets_a_missing_projects_404(world, route)


@pytest.mark.parametrize('outsider', ['a-editor-naming-b', 'b-admin-naming-a', 'deployment-admin'])
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_nothing_is_touched(world, name, outsider):
    assert_an_outsider_gets_no_workspace(NEVER_READ, world, ROUTES[name], outsider)


def test_a_prd_only_b_holds_is_refused_in_a_as_one_that_exists_nowhere(world):
    before = world.all_rows()
    refused, nowhere = (_call(world, 'criteria-extract', body={'replace': True, 'prd_document_id': prd})
                        for prd in (B_PRD, 'prd_nowhere'))
    assert (refused[0], refused) == (404, nowhere)
    assert world.all_rows() == before
    world.invoke.assert_not_called()


def test_a_persona_only_b_holds_is_left_out_of_a_synthetic_run_as_one_that_exists_nowhere(world):
    """A has a prototype; naming B's persona, or one nowhere, leaves the run no persona: the same 400, no job."""
    world.world.projects.put_item(Item={'pk': _pk(WS_A, P_A), 'sk': 'PROTOTYPE#proto_1', 'document_id': 'proto_1',
                                        'document_type': 'prototype', 'created_at': '2026-11-28T10:00:00+00:00'})
    before = world.all_rows()
    refused, nowhere = (_call(world, 'synthetic', body={'persona_ids': [persona]})
                        for persona in (B_PERSONA, 'persona_nowhere'))
    assert (refused, refused[0]) == (nowhere, 400)
    assert refused[1]['error'] == routes.NO_PERSONAS
    assert world.all_rows() == before
    world.invoke.assert_not_called()


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def test_the_view_is_the_workspaces_block_and_rows(world):
    """A's block, and the methodology assessed on A's rows only (its PRD, never the deployment's or B's)."""
    with patch.object(routes.methodology, 'assess', wraps=routes.methodology.assess) as assess:
        status, answer = _call(world, 'view')
    assert status == 200, answer
    assert [criterion['text'] for criterion in answer['validation']['criteria']] == ['alderbrook criterion']
    assert (answer['form'], answer['real']) == (None, None)
    [(step, rows)] = [entry.args for entry in assess.call_args_list]
    assert (step, sorted(row['sk'] for row in rows if row['sk'].startswith('PRD#'))) == (
        'validation', ['PRD#prd_alderbrook'])


def _a_version_with_its_form(world: JobWorld) -> str:
    """A's first prototype version naming its own pin form (``scoped_pin_form_id``, as a workspace save stores it),
    and that form in A's forms partition; the deployment's formula's form of the same document id beside it, in the
    deployment's partition, with other words. A's form id."""
    scope = WorkspaceScope(WS_A)
    form_id = prototype_pins.scoped_pin_form_id('proto_1', workspace=scope)
    world.world.projects.put_item(Item={'pk': _pk(WS_A, P_A), 'sk': 'PROTOTYPE#proto_1', 'document_id': 'proto_1',
                                        'document_type': 'prototype', 'created_at': '2026-11-28T10:00:00+00:00',
                                        prototype_pins.PIN_FORM_FIELD: form_id})
    for workspace, title in ((scope, 'A pins'), (None, 'deployment pins')):
        world.world.aggregates.put_item(Item=prototype_pins.pin_form_item(
            P_A, 'proto_1', title, '2026-11-28T10:00:00+00:00', workspace=workspace))
    return form_id


def test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace(world):
    """3h-S7's card: A's tasks go on A's version's own form, in A's forms partition (its questions and open), the
    block names that form, and the deployment's form of the same document id is left as it was (red with the
    deployment's formula's id or partition)."""
    form_id = _a_version_with_its_form(world)
    deployment_key = {'pk': prototype_pins.pin_forms_pk(workspace=None),
                      'sk': f"FORM#{prototype_pins.pin_form_id('proto_1')}"}
    deployment_before = world.world.aggregates.get_item(Key=deployment_key)['Item']
    status, answer = _call(world, 'card')
    assert status == 200, answer
    stored = world.world.aggregates.get_item(Key=routes.proto.form_key(form_id, workspace=WorkspaceScope(WS_A)))['Item']
    assert stored.get(routes.proto.OPEN_FIELD) is True
    assert 'Find the invoice' in str(stored)
    assert _block(world, WS_A, P_A).get('form_id') == form_id
    assert world.world.aggregates.get_item(Key=deployment_key)['Item'] == deployment_before
    # The first save of a version-1 form keeps a snapshot of the revision it replaces, in A's partition too.
    snapshot = routes.proto.revision_key(form_id, 1, workspace=WorkspaceScope(WS_A))
    assert world.world.aggregates.get_item(Key=snapshot).get('Item') is not None
    assert world.world.aggregates.get_item(
        Key=routes.proto.revision_key(form_id, 1, workspace=None)).get('Item') is None


def test_a_card_moved_to_a_newer_version_is_closed_on_the_form_it_leaves_in_the_workspace(world):
    """The card moves to A's newer version: its own form gets it, the form it leaves (in A's partition) stops offering
    it, and the deployment's form of the first version's id is left as it was."""
    first = _a_version_with_its_form(world)
    assert _call(world, 'card')[0] == 200
    scope = WorkspaceScope(WS_A)
    second = prototype_pins.scoped_pin_form_id('proto_2', workspace=scope)
    world.world.projects.put_item(Item={'pk': _pk(WS_A, P_A), 'sk': 'PROTOTYPE#proto_2', 'document_id': 'proto_2',
                                        'document_type': 'prototype', 'created_at': '2026-11-29T10:00:00+00:00',
                                        prototype_pins.PIN_FORM_FIELD: second})
    world.world.aggregates.put_item(Item=prototype_pins.pin_form_item(
        P_A, 'proto_2', 'A pins v2', '2026-11-29T10:00:00+00:00', workspace=scope))
    deployment_key = routes.proto.form_key(prototype_pins.pin_form_id('proto_1'), workspace=None)
    deployment_before = world.world.aggregates.get_item(Key=deployment_key)['Item']
    status, answer = _call(world, 'card', body={**CARD_BODY, 'prototype_document_id': 'proto_2',
                                                'expected_revision': _block(world, WS_A, P_A)['revision']})
    assert status == 200, answer
    left = world.world.aggregates.get_item(Key=routes.proto.form_key(first, workspace=scope))['Item']
    assert left.get(routes.proto.OPEN_FIELD) is False
    assert world.world.aggregates.get_item(
        Key=routes.proto.form_key(second, workspace=scope))['Item'].get(routes.proto.OPEN_FIELD) is True
    assert world.world.aggregates.get_item(Key=deployment_key)['Item'] == deployment_before


def test_a_workspace_version_without_its_own_form_is_refused_never_read_with_the_deployments_formula(world):
    """A workspace version row naming no form of its own (a row no workspace save writes) is the 404 of no feedback
    form, nothing written: never the deployment's formula's id, whose lookup routes testers to the deployment."""
    world.world.projects.put_item(Item={'pk': _pk(WS_A, P_A), 'sk': 'PROTOTYPE#proto_1', 'document_id': 'proto_1',
                                        'document_type': 'prototype', 'created_at': '2026-11-28T10:00:00+00:00'})
    # A form at the deployment's formula's id in A's partition (as a copy of a deployment form would be): only the
    # refusal stops the card being saved on it.
    formula = prototype_pins.pin_form_id('proto_1')
    world.world.aggregates.put_item(Item={
        **prototype_pins.pin_form_item(P_A, 'proto_1', 'formula form', '2026-11-28T10:00:00+00:00', workspace=None),
        **routes.proto.form_key(formula, workspace=WorkspaceScope(WS_A))})
    before = world.all_rows()
    status, answer = _call(world, 'card')
    assert (status, answer.get('error')) == (404, 'This prototype has no feedback form: build a new version of it first')
    assert world.all_rows() == before


def test_a_members_view_reads_their_card_from_their_workspaces_form(world):
    """After the save the view reads A's card back from A's form (never the deployment's of the same document), and
    its real testers' answers in A's scope (its channel partition: this world's feedback table has no channel index,
    so the read is stood in for and its scope checked)."""
    form_id = _a_version_with_its_form(world)
    assert _call(world, 'card')[0] == 200
    with patch.object(routes.proto, 'real_rows', return_value=[]) as real_rows:
        status, answer = _call(world, 'view')
    assert status == 200, answer
    assert 'Find the invoice' in str(answer)
    assert (real_rows.call_args.args[1], real_rows.call_args.kwargs) == (form_id, {'workspace': WorkspaceScope(WS_A)})


def test_a_members_view_sums_their_answers_over_their_forms_own_revisions(world):
    """The view's results read A's form's earlier revisions in A's forms partition: A's snapshot of revision 1,
    never the deployment's partition's snapshots under the same form id (an other-language twin of revision 1 and a
    revision 2 only it holds; red with ``revisions_of`` read, or called, in the deployment's partition)."""
    form_id = _a_version_with_its_form(world)
    assert _call(world, 'card')[0] == 200
    scope = WorkspaceScope(WS_A)
    mine = world.world.aggregates.get_item(Key=routes.proto.revision_key(form_id, 1, workspace=scope))['Item']
    for number, language in ((1, 'fr'), (2, 'en')):
        world.world.aggregates.put_item(Item={**mine, **routes.proto.revision_key(form_id, number, workspace=None),
                                              'revision': number, 'language': language})
    with patch.object(routes.proto, 'real_rows', return_value=[]), \
            patch.object(routes.proto, 'real_summary', wraps=routes.proto.real_summary) as summary:
        assert _call(world, 'view')[0] == 200
    expected = {1: {name: routes.fv2.plain(mine.get(name)) for name in routes.fv2.DEFINITION_FIELDS}}
    assert summary.call_args.args[2] == expected


@pytest.mark.parametrize('marked', ['A', 'deployment'])
def test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object(world, marked):
    """Whether the card is drawn in the prototype (``card_in_prototype``) is read off A's version's own object under
    A's prefix, never the deployment's object under the same ids: only the marked one holds the card widget's marker
    (red with ``_shows_card`` reading the deployment's object)."""
    _a_version_with_its_form(world)
    for workspace in (WorkspaceScope(WS_A), None):
        widget = routes.CARD_WIDGET_MARKER if (workspace is None) == (marked == 'deployment') else ''
        world.world.s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(P_A, 'proto_1', workspace=workspace),
                                  Body=f'<!DOCTYPE html><html><body><script>{widget}</script></body></html>'.encode())
    assert _call(world, 'card')[0] == 200
    assert _block(world, WS_A, P_A).get('card_in_prototype') is (marked == 'A')


def test_criteria_are_extracted_from_the_workspaces_prd_and_saved_in_its_block(world):
    others = rows_outside(world, WS_A)
    event = _started(world, _call(world, 'criteria-extract'), routes.ASSIST_CRITERIA)
    assert _job(world)['config']['prd_document_id'] == 'prd_alderbrook'
    with patch.object(validation_ai, 'extract_criteria',
                      return_value=pv.validated_criteria([{'text': 'Extracted'}])) as extract:
        assert _run(event) == {'status': assist_jobs.COMPLETED}
    assert 'alderbrook customers' in extract.call_args.args[0]
    assert [c['text'] for c in _block(world, WS_A, P_A)['criteria']] == ['Extracted']
    assert rows_outside(world, WS_A)[1] == others[1]


def test_criteria_saved_by_hand_are_the_workspaces(world):
    others = rows_outside(world, WS_A)
    status, answer = _call(world, 'criteria-save')
    assert status == 200, answer
    assert [c['text'] for c in _block(world, WS_A, P_A)['criteria']] == ['Paying takes two clicks']
    assert rows_outside(world, WS_A) == others


def test_a_blank_plan_is_the_workspaces_document(world):
    others = rows_outside(world, WS_A)
    status, answer = _call(world, 'plan')
    assert status == 201, answer
    [document] = _documents(world, WS_A, P_A)
    assert (document['document_type'], document['document_id']) == (pv.PLAN_TYPE, answer['document']['document_id'])
    assert _block(world, WS_A, P_A)['plan_document_id'] == document['document_id']
    assert rows_outside(world, WS_A) == others


def test_an_ai_plan_is_drafted_from_the_workspaces_personas_and_saved_there(world):
    others = rows_outside(world, WS_A)
    event = _started(world, _call(world, 'plan', body={'mode': 'ai'}), routes.ASSIST_PLAN)
    assert _job(world)['config']['persona_ids'] == ['persona_alderbrook']
    plan = {'guide': [], 'tasks': [{'text': 'Try paying'}]}
    with patch.object(validation_ai, 'draft_plan', return_value=plan) as draft:
        assert _run(event) == {'status': assist_jobs.COMPLETED}
    assert [persona['name'] for persona in draft.call_args.kwargs['personas']] == ['alderbrook persona']
    [document] = _documents(world, WS_A, P_A)
    assert document['document_type'] == pv.PLAN_TYPE
    assert rows_outside(world, WS_A)[1] == others[1]


def test_a_synthetic_run_starts_in_the_workspace_with_its_personas(world):
    world.world.projects.put_item(Item={'pk': _pk(WS_A, P_A), 'sk': 'PROTOTYPE#proto_1', 'document_id': 'proto_1',
                                        'document_type': 'prototype', 'created_at': '2026-11-28T10:00:00+00:00'})
    _started(world, _call(world, 'synthetic'), routes.ASSIST_SYNTHETIC)
    assert _job(world)['config']['persona_ids'] == ['persona_alderbrook']


def test_a_workspaces_synthetic_run_reads_its_own_prototype_version(world):
    """Since 3h-S7's store (7.309.00) the run reads A's version and A's object under ``ws/{A}/``, never the
    deployment's object of the same project and document ids; the personas see A's screens. (No persona answers here,
    so the run ends on its own refusal and writes no document.)"""
    world.world.projects.put_item(Item={'pk': _pk(WS_A, P_A), 'sk': 'PROTOTYPE#proto_1', 'document_id': 'proto_1',
                                        'document_type': 'prototype', 'version': 1,
                                        'created_at': '2026-11-28T10:00:00+00:00'})
    for scope, word in ((WorkspaceScope(WS_A), 'alderbrook'), (None, 'deployment')):
        world.world.s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(P_A, 'proto_1', workspace=scope),
                                  Body=f'<!DOCTYPE html><html><body><h1>{word} screens</h1></body></html>'.encode())
    config = {'project_id': P_A, 'prototype_document_id': 'proto_1', 'persona_ids': ['persona_alderbrook'],
              'actor': ACTOR}
    with patch.object(validation_ai, 'run_personas', return_value=[]) as run_personas, \
            pytest.raises(ValidationError, match=routes.NO_VERDICT):
        projects_handler.ASSIST_WORK[routes.ASSIST_SYNTHETIC].run(config, WorkspaceScope(WS_A))
    outline = str(run_personas.call_args.args[3])
    assert 'alderbrook screens' in outline
    assert 'deployment screens' not in outline
    assert _documents(world, WS_A, P_A) == []


def test_a_report_carries_the_callers_category_scope_in_the_workspace_and_is_saved_there(world):
    """A restricts its ``web`` source, the deployment its ``email``: the report's job carries A's restriction; its
    document is A's."""
    for scope, source in ((WorkspaceScope(WS_A), 'web'), (None, 'email')):
        put_config_item(world.world.aggregates, SOURCES_KIND, SOURCES_SETTINGS_KEY, scope,
                        {'sources': [{'id': source, 'restricted': True}]})
    others = rows_outside(world, WS_A)
    event = _started(world, _call(world, 'report'), routes.ASSIST_REPORT)
    assert _job(world)['config'][category_access.SCOPE_CONFIG_KEY]['source_deny'] == ['web']
    with patch.object(validation_ai, 'report_summary', return_value='Summary.'):
        assert _run(event) == {'status': assist_jobs.COMPLETED}
    [document] = _documents(world, WS_A, P_A)
    assert document['document_type'] == pv.REPORT_TYPE
    assert _block(world, WS_A, P_A)['report_document_id'] == document['document_id']
    assert rows_outside(world, WS_A)[1] == others[1]


def test_a_card_in_a_workspace_without_a_prototype_is_refused_and_nothing_is_written(world):
    """A has no prototype (the deployment's and B's are never A's): the 400 of no prototype, nothing written (since
    3h-S7's card the route runs in a workspace; it answered the 409 ``not_per_workspace_yet`` before)."""
    before = world.all_rows()
    status, answer = _call(world, 'card')
    assert (status, answer.get('error')) == (400, routes.NO_PROTOTYPE)
    assert world.all_rows() == before


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_workspace_viewer_reaches_no_validate_route(world, name):
    """Every Validate route needs EDIT, the view too (it quotes what testers typed)."""
    before = world.all_rows()
    assert _call(world, name, VI)[0] == 403
    assert world.all_rows() == before
    world.invoke.assert_not_called()


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_a_validate_job_is_the_deployments_whatever_the_header(world, monkeypatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, answer = _call(world, 'criteria-extract', DAN, project_id=P_DEP, ws=WS_A)
    assert status == 202, answer
    [row] = world.job_rows()
    assert row['pk'] == _pk(None, P_DEP)
    assert 'workspace_id' not in the_one_invoke(world)[1]


def test_with_the_seam_off_a_hand_saved_criterion_is_the_deployments(world, monkeypatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert _call(world, 'criteria-save', DAN, project_id=P_DEP, ws=WS_A)[0] == 200
    assert [c['text'] for c in _block(world, None, P_DEP)['criteria']] == ['Paying takes two clicks']
    assert [c['text'] for c in _block(world, WS_A, P_A)['criteria']] == ['alderbrook criterion']
