"""A prototype's drafts in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S7's drafts,
part 1).

The draft routes (projects_handler ``DRAFT_ROUTES``: a draft's start, read, Apply and discard, and the walkthrough's draft,
an assist job run in its job's scope) take the request's scope from shared/project_request_scope.py ``project_scope``: the prototype and its series are read in the
workspace's project partition, the draft's job row in its jobs partition (``WS#{ws}#PROJECT#{id}`` / ``JOB#…`` in
voc-jobs), the draft's object under its prefix (``ws/{ws}/prototypes/{id}/drafts/…``), and Apply writes the next
version through the workspace's prototype store and its marks and replies to the workspace's own pins
(shared/prototype_incorporation.py). A draft's start reads its series, pins and HTML there and records its job there
(part 2: the document generator runs it in its scope). Until the flip (3h-S12) ``RESOLVE`` is off, so every draft is the deployment's
exactly as before (pinned below). These cases turn ``RESOLVE`` on, in moto, over the prototype routes' world (A, B and
the deployment each holding a first version of a prototype), each scope also holding a finished draft ``job_d``.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest
from moto_helpers import object_text, pk_sk_table
from test_project_routes_workspace import BEA, ED, P_A, UNKNOWN, WS_A, WS_B
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_prototype_routes_workspace import BUCKET, SCOPES, ProtoWorld, _doc, decisions, seam_world
from test_prototype_routes_workspace import world as proto_world
from world_parts import each_route_and_outsider

import projects_handler
from shared import assist_jobs, document_versions, prototype_pins
from shared import jobs as job_store
from shared.converse import ConverseResult
from shared.project_keys import project_pk
from shared.prototype_drafts import DRAFT_JOB_TYPE, KIND_FEEDBACK
from shared.prototypes import prototype_draft_s3_key, prototype_s3_key
from shared.ws_repo import WorkspaceScope

__all__ = ['decisions', 'proto_world', 'seam_world']  # the fixtures this file's world builds on

DRAFT_ID: Final = 'job_d'
#: A draft job's ttl, far ahead (a usable draft is one whose ttl has not passed).
TTL: Final = 4_102_444_800
#: Two tester pins on each scope's first version, under the same ids everywhere: one Done, one Not done.
PIN_DONE: Final = 'pin_20261101090000000001a1b2c3'
PIN_NOT_DONE: Final = 'pin_20261101090000000002a1b2c4'


class DraftWorld:
    """The prototype routes' world, voc-jobs and the document generator's recorded invokes."""

    def __init__(self, proto: ProtoWorld, jobs: Any, invoke: MagicMock) -> None:
        self.proto, self.jobs, self.invoke = proto, jobs, invoke

    def __call__(self, method: str, path: str, claims: dict, **options: Any) -> tuple[int, Any]:
        return self.proto(method, path, claims, **options)

    def everything(self) -> tuple[Any, ...]:
        jobs = sorted(self.jobs.scan(ConsistentRead=True)['Items'], key=lambda row: (row['pk'], row['sk']))
        return (*self.proto.everything(), jobs)

    def job(self, scope: str) -> dict | None:
        project_id, workspace = SCOPES[scope]
        return self.jobs.get_item(Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'JOB#{DRAFT_ID}'},
                                  ConsistentRead=True).get('Item')

    def pin(self, scope: str, pin_id: str) -> dict:
        _, workspace = SCOPES[scope]
        key = prototype_pins.pin_key(_form(scope), pin_id, workspace=workspace)
        return self.proto.aggregates.get_item(Key=key, ConsistentRead=True).get('Item', {})


def _form(scope: str) -> str:
    """``scope``'s first version's pin form id as a workspace version has it (``scoped_pin_form_id``: the
    deployment's formula for the deployment), the id a feedback draft's job config carries."""
    return prototype_pins.scoped_pin_form_id(_doc(scope), workspace=SCOPES[scope][1])


def _seed_draft(world: ProtoWorld, jobs: Any, scope: str) -> None:
    """``scope``'s finished feedback draft of its first version (its job row and its object), and the two pins it
    incorporates, on that version's form in ``scope``'s own pin partition."""
    project_id, workspace = SCOPES[scope]
    form_id = _form(scope)
    accepted = [{'pin_id': pin_id, 'form_id': form_id, 'document_id': _doc(scope), 'version': 1}
                for pin_id in (PIN_DONE, PIN_NOT_DONE)]
    jobs.put_item(Item={
        'pk': project_pk(project_id, workspace=workspace), 'sk': f'JOB#{DRAFT_ID}', 'job_id': DRAFT_ID,
        'job_type': DRAFT_JOB_TYPE, 'status': 'completed', 'ttl': TTL, 'completed_at': '2026-11-28T09:00:00+00:00',
        'doc_config': {'base_document_id': _doc(scope), 'kind': KIND_FEEDBACK, 'pins': accepted},
        'draft': {'base_document_id': _doc(scope), 'base_version': 1, 'kind': KIND_FEEDBACK,
                  'instruction': 'Incorporate', 'summary': f'{scope} summary',
                  'outcomes': [{'pin_id': PIN_DONE, 'outcome': 'done', 'note': ''},
                               {'pin_id': PIN_NOT_DONE, 'outcome': 'not_done', 'note': f'{scope} needs data'}]},
    })
    world.s3.put_object(Bucket=BUCKET, Key=prototype_draft_s3_key(project_id, DRAFT_ID, workspace=workspace),
                        Body=f'<!DOCTYPE html><html><body><h1>{scope} draft</h1></body></html>'.encode())
    for pin_id in (PIN_DONE, PIN_NOT_DONE):
        world.aggregates.put_item(Item={
            **prototype_pins.pin_key(form_id, pin_id, workspace=workspace), 'pin_id': pin_id, 'form_id': form_id,
            'document_id': _doc(scope), 'status': prototype_pins.STATUS_OPEN, 'flagged': False,
            'comment': f'{scope} pin', 'replies': [], 'created_at': '2026-11-27T09:00:00+00:00'})


@pytest.fixture
def world(proto_world: ProtoWorld, monkeypatch: pytest.MonkeyPatch) -> DraftWorld:
    jobs = pk_sk_table('jobs')
    for scope in SCOPES:
        _seed_draft(proto_world, jobs, scope)
        project_id, workspace = SCOPES[scope]
        if workspace is not None:  # a workspace version stores its own form id (form_id_of), as a save writes it
            proto_world.world.table.update_item(
                Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'PROTOTYPE#{_doc(scope)}'},
                UpdateExpression='SET #f = :f', ExpressionAttributeNames={'#f': prototype_pins.PIN_FORM_FIELD},
                ExpressionAttributeValues={':f': _form(scope)})
    invoke = MagicMock(name='invoke_lambda_async')
    # The routes' and the jobs store's table, and (the walkthrough's draft) the assists' start through
    # shared/assist_jobs.py, with one recorder of the invokes.
    for module in (projects_handler, job_store, assist_jobs):
        monkeypatch.setattr(module, 'get_jobs_table', lambda: jobs)
    for module in (projects_handler, assist_jobs):
        monkeypatch.setattr(module, 'invoke_lambda_async', invoke)
    monkeypatch.setenv('ASSIST_WORKER_FUNCTION', 'voc-projects-assist')
    monkeypatch.setattr(projects_handler, 'prototype_draft_signed_url',
                        lambda _project_id, _draft_id, *, workspace: f'signed:{workspace.ws if workspace else "-"}')
    return DraftWorld(proto_world, jobs, invoke)


_PROTO = '/projects/<project_id>/prototypes/<document_id>'

#: Each threaded draft route (projects_handler.DRAFT_ROUTES) by a short id: its method, template, the path after the
#: prototype and a body valid in A.
ROUTES: Final[dict[str, tuple[str, str, str, dict | None]]] = {
    'read': ('GET', f'{_PROTO}/drafts/<draft_id>', f'/drafts/{DRAFT_ID}', None),
    'apply': ('POST', f'{_PROTO}/drafts/<draft_id>/apply', f'/drafts/{DRAFT_ID}/apply', {}),
    'discard': ('DELETE', f'{_PROTO}/drafts/<draft_id>', f'/drafts/{DRAFT_ID}', None),
    'start': ('POST', f'{_PROTO}/drafts', '/drafts', {'instruction': 'Make the button blue'}),
    'walkthrough-draft': ('POST', f'{_PROTO}/walkthrough/draft', '/walkthrough/draft', {}),
}


#: Who names a workspace for A's project from outside it: their claims and the workspace they name.
OUTSIDERS: Final[dict[str, tuple[dict, str]]] = {'a-editor-naming-b': (ED, WS_B), 'deployment-admin': (DAN, WS_A)}


def _call(world: DraftWorld, name: str, claims: dict, project_id: str, ws: str | None, doc_id: str) -> tuple[int, Any]:
    route = ROUTES[name]
    path = f'/projects/{project_id}/prototypes/{doc_id}{route[2]}'
    return world(route[0], path, claims, ws=ws, body=route[3])


def _applied_version_two(world: DraftWorld, answer: Any) -> str:
    """The new document Apply answers: its id, after checking it is A's version 2 in A's own partition."""
    new_id = answer.get('document', {}).get('document_id')
    row = world.proto.world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': f'PROTOTYPE#{new_id}'})
    assert row.get('Item', {}).get('version') == 2
    return new_id


def test_every_threaded_draft_route_has_its_isolation_case():
    assert {(method, template) for method, template, _, _ in ROUTES.values()} == projects_handler.DRAFT_ROUTES
    assert projects_handler.THREADED_FAMILIES['test_prototype_drafts_workspace.py'] == projects_handler.DRAFT_ROUTES
    assert projects_handler.DRAFT_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.DRAFT_ROUTES.isdisjoint(projects_handler.NOT_YET)


# ── Isolation: the one 404, nothing touched ──────────────────────────────────────────────────────────────────────

@each_route_and_outsider(ROUTES, OUTSIDERS)
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_nothing_is_touched(world, name, claims, ws):
    before = world.everything()
    status, answer = _call(world, name, claims, P_A, ws, _doc('A'))
    assert (status, answer.get('error')) == (404, 'Workspace not found')
    assert world.everything() == before
    world.invoke.assert_not_called()


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404_for_a_draft(world, name):
    """B's admin, in B, addressing A's project: the 404 of a project id that exists nowhere, nothing changed."""
    before = world.everything()
    refused = _call(world, name, BEA, P_A, WS_B, _doc('A'))
    assert refused == _call(world, name, BEA, UNKNOWN, WS_B, _doc('A'))
    assert refused[0] == 404
    assert world.everything() == before


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_prototype_only_another_scope_holds_has_no_draft_in_the_workspace(world, name):
    """B's prototype (and its draft) named in A's project: the prototype's 404, nothing written, no job started."""
    before = world.everything()
    status, answer = _call(world, name, ED, P_A, WS_A, _doc('B'))
    assert (status, answer.get('error')) == (404, 'Prototype not found')
    assert world.everything() == before
    world.invoke.assert_not_called()


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_members_draft_starts_in_their_workspace_on_their_series(world):
    """3h-S7's drafts part 2: the job row is A's (its partition, its base A's first version) and its event names A,
    so the document generator runs it there (jobs/document_generator/test/test_prototype_draft_workspace.py)."""
    status, answer = _call(world, 'start', ED, P_A, WS_A, _doc('A'))
    assert status == 200, answer
    key = {'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': 'JOB#' + str(answer.get('job_id'))}
    row = world.jobs.get_item(Key=key).get('Item', {})
    config = row.get('doc_config', {})
    assert (row.get('job_type'), config.get('base_document_id')) == (DRAFT_JOB_TYPE, _doc('A'))
    [(_function, event)] = [call.args for call in world.invoke.call_args_list]
    assert event.get('workspace_id') == WS_A


def test_a_members_feedback_draft_takes_their_workspaces_pins(world):
    """``pin_ids`` resolve against A's series' pins only: the accepted set is A's pins on A's form, and a pin id only
    the deployment's partition holds under A's form id is refused (the 400 of an unknown pin), no job started."""
    path = f'/projects/{P_A}/prototypes/{_doc("A")}/drafts'
    status, answer = world('POST', path, ED, ws=WS_A, body={'pin_ids': [PIN_DONE, PIN_NOT_DONE]})
    assert status == 200, answer
    key = {'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': 'JOB#' + str(answer.get('job_id'))}
    accepted = world.jobs.get_item(Key=key).get('Item', {}).get('doc_config', {}).get('pins', [])
    assert [(pin.get('pin_id'), pin.get('form_id')) for pin in accepted] == [
        (PIN_DONE, _form('A')), (PIN_NOT_DONE, _form('A'))]
    other = 'pin_20261101090000000009a1b2c9'
    world.proto.aggregates.put_item(Item={**prototype_pins.pin_key(_form('A'), other, workspace=None),
                                          'pin_id': other, 'form_id': _form('A'), 'document_id': _doc('A'),
                                          'flagged': False})
    world.invoke.reset_mock()
    status, answer = world('POST', path, ED, ws=WS_A, body={'pin_ids': [other]})
    assert (status, answer.get('error')) == (400, '1 of the selected pins are not pins of this prototype')
    world.invoke.assert_not_called()


def test_a_members_draft_is_read_from_their_workspace(world):
    """A's job row (its summary) and A's signed preview, though B and the deployment hold a draft of the same id."""
    status, answer = _call(world, 'read', ED, P_A, WS_A, _doc('A'))
    assert (status, answer.get('summary'), answer.get('preview_url')) == (200, 'A summary', f'signed:{WS_A}')


def test_a_members_apply_is_their_workspaces_next_version_with_their_pins_marked_and_answered(world):
    """The version is A's (its row in A's partition, its HTML A's draft under A's prefix); the Done pin is marked
    addressed by it and the Not done pin gets the AI's reply, A's pins only: B's and the deployment's pins of the
    same ids are left as they were, and so are the pins the deployment's partition holds under A's own scoped form id (where
    an incorporation in the wrong scope would write: red with it in the deployment's scope)."""
    a_form = _form('A')
    table = world.proto.aggregates
    for pin_id in (PIN_DONE, PIN_NOT_DONE):
        table.put_item(Item={**prototype_pins.pin_key(a_form, pin_id, workspace=None), 'pin_id': pin_id,
                             'form_id': a_form, 'status': prototype_pins.STATUS_OPEN, 'replies': []})

    def unscoped_pins() -> list[dict | None]:
        return [table.get_item(Key=prototype_pins.pin_key(a_form, pin_id, workspace=None)).get('Item')
                for pin_id in (PIN_DONE, PIN_NOT_DONE)]

    unscoped = unscoped_pins()
    others = {scope: (world.pin(scope, PIN_DONE), world.pin(scope, PIN_NOT_DONE)) for scope in ('B', 'deployment')}
    status, answer = _call(world, 'apply', ED, P_A, WS_A, _doc('A'))
    assert status == 201, answer
    new_id = _applied_version_two(world, answer)
    assert 'A draft' in object_text(world.proto.s3, BUCKET, prototype_s3_key(P_A, new_id, workspace=SCOPES['A'][1]))
    assert answer.get('incorporation') == {'marked': [PIN_DONE], 'replied': [PIN_NOT_DONE], 'not_written': []}
    assert (world.pin('A', PIN_DONE).get('status'), world.pin('A', PIN_DONE).get('addressed_by')) == (
        prototype_pins.STATUS_ADDRESSED, new_id)
    assert [reply.get('text') for reply in world.pin('A', PIN_NOT_DONE).get('replies', [])] == ['A needs data']
    assert {scope: (world.pin(scope, PIN_DONE), world.pin(scope, PIN_NOT_DONE)) for scope in others} == others
    assert unscoped_pins() == unscoped


def test_a_replayed_apply_answers_the_same_version_and_writes_nothing_twice(world):
    """3h-S7 follow-up (c): a second Apply of the same draft in A finds A's version under its allocation
    (``apply:{draft}``) and answers it: no version 3, the Not done pin's reply written once."""
    first = _call(world, 'apply', ED, P_A, WS_A, _doc('A'))
    assert first[0] == 201, first[1]
    new_id = _applied_version_two(world, first[1])
    replies = world.pin('A', PIN_NOT_DONE).get('replies', [])
    assert len(replies) == 1
    status, answer = _call(world, 'apply', ED, P_A, WS_A, _doc('A'))
    assert status == 200, answer  # an Apply already landed: answered, not created
    assert answer.get('document', {}).get('document_id') == new_id
    versions = [row for row in world.proto.world.table.scan()['Items']
                if row['pk'] == f'WS#{WS_A}#PROJECT#{P_A}' and str(row['sk']).startswith('PROTOTYPE#')]
    assert sorted(int(row.get('version', 0)) for row in versions) == [1, 2]
    assert world.pin('A', PIN_NOT_DONE).get('replies', []) == replies


def test_an_apply_already_landed_in_another_scope_under_the_same_allocation_is_not_this_scopes(world):
    """3h-S7 follow-up (c): Apply's "already applied" read is its scope's. The deployment's project of A's project id
    holding a version under the same allocation (``apply:job_d``, as a deployment Apply of a draft of the same id
    would) is not A's: A's Apply still writes A's own version 2 (red with the allocation read in the deployment's
    scope, which would answer the deployment's version)."""
    world.proto.world.table.put_item(Item={'pk': f'PROJECT#{P_A}', 'sk': 'META', 'project_id': P_A, 'name': 'twin',
                                           'status': 'active', 'document_count': 0})
    document_versions.persist_versioned_document(
        world.proto.world.table, P_A, 'prototype', 'Twin', f'apply:{DRAFT_ID}',
        {'content': '', 'prototype_format': 'html', 'created_at': '2026-11-28T09:00:00+00:00'}, workspace=None)
    status, answer = _call(world, 'apply', ED, P_A, WS_A, _doc('A'))
    assert status == 201, answer
    # A's own version 2, in A's partition (the ids are equal by construction: an id hashes the project, the type and
    # the allocation, so only the partition tells the two apart).
    _applied_version_two(world, answer)


#: Ed's MCP token, acting for A's editor: an autonomous caller, whose Apply first reads the document's type.
MCP_FOR_ED: Final = {'sub': 'mcp:tok_1', 'voc:acting_subject': 'sub-ed'}


def test_an_autonomous_apply_reads_its_prototype_in_the_workspace(world):
    """An agent's or token's Apply reads the prototype's type before the AI-writing gate (a prototype is not gated):
    in the request's scope, so A's draft applies (red with the deployment's scope: A's prototype is not there, 404)."""
    status, answer = _call(world, 'apply', MCP_FOR_ED, P_A, WS_A, _doc('A'))
    assert status == 201, answer
    _applied_version_two(world, answer)


def test_a_members_discard_removes_their_workspaces_draft_only(world):
    status, _answer = _call(world, 'discard', ED, P_A, WS_A, _doc('A'))
    assert status == 200
    assert world.job('A') is None
    assert world.job('B') is not None
    assert world.job('deployment') is not None


def test_a_members_discard_deletes_their_workspaces_draft_object_and_records_it_naming_the_workspace(world):
    """8.00.00: the draft's object (every version, its own key) goes with its job row, and the delete is recorded in
    the projects table's ``AUDIT#delete``, its target naming A (copied into A's own audit, shared/delete_audit.py)."""
    status, _answer = _call(world, 'discard', ED, P_A, WS_A, _doc('A'))
    assert status == 200
    keys = {row['Key'] for row in world.proto.s3.list_object_versions(Bucket=BUCKET).get('Versions', [])}
    held = {scope: prototype_draft_s3_key(SCOPES[scope][0], DRAFT_ID, workspace=SCOPES[scope][1]) in keys
            for scope in SCOPES}
    assert held == {scope: scope != 'A' for scope in SCOPES}
    records = [row for row in world.proto.world.table.scan()['Items'] if row['pk'] == 'AUDIT#delete']
    assert [(row['kind'], row['sk'], row['target']) for row in records] == [
        ('prototype_draft', f'prototype_draft#{WS_A}#{P_A}#{DRAFT_ID}',
         {'project_id': P_A, 'draft_id': DRAFT_ID, 'workspace': WS_A})]


def test_a_members_walkthrough_draft_starts_and_runs_in_their_workspace(world):
    """The assist's start records its job in A (its event naming A), and its work, handed A's scope, drafts from A's
    version and its PRD: the model is shown A's prototype and A's PRD, never the deployment's PRD of the same project
    and PRD ids (red with the deployment's scope: A's version is not there, a 404)."""
    table = world.proto.world.table
    key = {'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': f'PROTOTYPE#{_doc("A")}'}
    table.update_item(Key=key, UpdateExpression='SET source_prd_id = :prd', ExpressionAttributeValues={':prd': 'prd_1'})
    table.put_item(Item={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': 'PRD#prd_1', 'content': 'A plan text'})
    table.put_item(Item={'pk': f'PROJECT#{P_A}', 'sk': 'PRD#prd_1', 'content': 'deployment plan text'})
    status, answer = _call(world, 'walkthrough-draft', ED, P_A, WS_A, _doc('A'))
    assert status == 202, answer
    [(_function, event)] = [call.args for call in world.invoke.call_args_list]
    assert (event.get('workspace_id'), event.get('pk')) == (WS_A, f'WS#{WS_A}#PROJECT#{P_A}')
    row = world.jobs.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': f'JOB#{answer.get("job_id")}'})
    assert row.get('Item', {}).get('job_type') == projects_handler.ASSIST_WALKTHROUGH_DRAFT
    # The worker hands the work its job's scope (shared/assist_jobs.py ``_run_work``): it is registered so.
    work = projects_handler.ASSIST_WORK[projects_handler.ASSIST_WALKTHROUGH_DRAFT]
    assert (work.per_workspace, work.in_scope) == (True, True)
    config = {'project_id': P_A, 'document_id': _doc('A'), 'response_language': None}
    reply = ConverseResult(text='{"steps": [{"title": "Start", "body": "Pick a plan"}]}', model_id='m')
    model = MagicMock(return_value=reply)
    with patch('shared.prototype_walkthrough_draft.converse_detailed', model):
        projects_handler._walkthrough_draft_work(config, WorkspaceScope(WS_A))
    prompt = model.call_args.kwargs['prompt']
    assert ('A one' in prompt, 'A plan text' in prompt) == (True, True)
    assert ('deployment one' in prompt, 'deployment plan text' in prompt) == (False, False)


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_a_draft_is_the_deployments_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, answer = _call(world, 'read', DAN, SCOPES['deployment'][0], WS_A, _doc('deployment'))
    assert (status, answer.get('summary'), answer.get('preview_url')) == (200, 'deployment summary', 'signed:-')
