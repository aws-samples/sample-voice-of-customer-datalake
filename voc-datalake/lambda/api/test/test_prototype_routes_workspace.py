"""A prototype's own reads and its walkthrough save in a workspace, behind the seam (docs/multi-workspace.md, "3h, the
switch"; 3h-S7, part 2).

The outline (``GET …/prototypes/{document_id}/outline``) and the walkthrough (``GET`` and ``PUT …/walkthrough``) take
the request's scope from shared/project_request_scope.py ``project_scope``: the version's row is read in the
workspace's project partition and its HTML under the workspace's prefix (``ws/{ws}/prototypes/…``), and a save is the
next version there, its pin form in the workspace's forms partition under the workspace's own form id
(shared/prototype_pins.py ``scoped_pin_form_id``), which the row stores (``form_id_of``). Until the flip (3h-S12)
``RESOLVE`` is off, so every prototype is the deployment's exactly as before (pinned below). These cases turn
``RESOLVE`` on, in moto, with A, B and the deployment each holding a first version of a prototype.
"""
from __future__ import annotations

import json
from contextlib import ExitStack
from dataclasses import dataclass
from typing import Any, Final
from unittest.mock import patch

import boto3
import pytest
from moto_helpers import object_text, pk_sk_table, rest_event
from test_decision_routes_workspace import OTTO, WS_NONE
from test_decision_routes_workspace import world as decision_world
from test_project_routes_workspace import BEA, ED, P_A, P_B, P_DEP, UNKNOWN, VI, WS_A, WS_B, World
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world

import feedback_form_handler
import projects_handler
from jobs.workspace_export.project_fields import EXCLUDED, EXPORTED
from shared import prototype_pins
from shared.document_versions import persist_versioned_document, versioned_document_id
from shared.prototype_walkthrough import walkthrough_block
from shared.prototypes import prototype_s3_key
from shared.ws_repo import WorkspaceScope

#: test_project_routes_workspace.py's world (the seam on), under the name test_decision_routes_workspace.py's builds on,
#: and that one (Otto on A's project's members map) under the name this file's own ``world`` builds on.
seam_world = core_world
decisions = decision_world

BUCKET: Final = 'raw-data'
API_BASE: Final = 'https://abcdefghij.execute-api.us-east-1.amazonaws.com/v1'
STEP: Final = {'title': 'Start here', 'body': 'Pick a plan', 'selector': '#plan'}
#: Each scope's project and its workspace (None: the deployment's).
SCOPES: Final[dict[str, tuple[str, WorkspaceScope | None]]] = {
    'A': (P_A, WorkspaceScope(WS_A)), 'B': (P_B, WorkspaceScope(WS_B)), 'deployment': (P_DEP, None),
}


def _doc(scope: str) -> str:
    """The first version's document id of ``scope``'s prototype."""
    return versioned_document_id(SCOPES[scope][0], 'prototype', 'job_1')


@dataclass(frozen=True)
class ProtoWorld:
    """The decisions' world (its ``call`` and projects table), the pins' voc-aggregates and the bucket."""

    world: World
    aggregates: Any
    s3: Any

    def __call__(self, method: str, path: str, claims: dict, **options: Any) -> tuple[int, Any]:
        return self.world(method, path, claims, **options)

    def objects(self) -> list[str]:
        return sorted(o['Key'] for o in self.s3.list_objects_v2(Bucket=BUCKET).get('Contents', []))

    def everything(self) -> tuple[list[dict], list[dict], list[str]]:
        def rows(table: Any) -> list[dict]:
            return sorted(table.scan(ConsistentRead=True)['Items'], key=lambda row: (row['pk'], row['sk']))
        return rows(self.world.table), rows(self.aggregates), self.objects()


def _seed(table: Any, s3: Any, scope: str) -> None:
    project_id, workspace = SCOPES[scope]
    doc_id = _doc(scope)
    html = prototype_pins.inject_pin_widget(
        f'<!DOCTYPE html><html><body><h1>{scope} one</h1>{walkthrough_block([STEP])}</body></html>',
        prototype_pins.pin_form_id(doc_id))
    s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(project_id, doc_id, workspace=workspace), Body=html.encode())
    persist_versioned_document(table, project_id, 'prototype', 'Checkout', 'job_1', {
        'content': '', 'prototype_format': 'html', 'created_at': '2026-11-27T09:00:00+00:00', 'job_id': 'job_1',
    }, workspace=workspace)


def _signed(project_id: str, doc_id: str, *, workspace: WorkspaceScope | None) -> str | None:
    """The deployment's signed URL; a workspace's prototype is not served yet (3h-S7)."""
    return None if workspace is not None else f'https://cdn.example/prototypes/{project_id}/{doc_id}.html?Signature=s'


@pytest.fixture
def world(decisions: World, monkeypatch: pytest.MonkeyPatch) -> ProtoWorld:
    """The decisions' world, and here: a bucket, a voc-aggregates, and a first version of a prototype in A's, B's and
    the deployment's project, each with its object and the steps of one walkthrough."""
    import projects

    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)
    monkeypatch.setenv('PIN_SUBMIT_API_BASE', API_BASE)
    aggregates = pk_sk_table('aggregates')
    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=BUCKET)
    for scope in SCOPES:
        _seed(decisions.table, s3, scope)
    monkeypatch.setattr(projects_handler, 'get_aggregates_table', lambda: aggregates)
    monkeypatch.setattr(projects, 'get_aggregates_table', lambda: aggregates)
    monkeypatch.setattr(projects, 'get_s3_client', lambda: s3)
    monkeypatch.setattr(projects, 'prototype_signed_url', _signed)
    # The core world's voc-workspaces (its memberships), where a workspace pin form's lookup row goes; handed over
    # directly, as shared/tables.py caches a table by its env var across the suite.
    workspaces = boto3.resource('dynamodb', region_name='us-east-1').Table('workspaces')
    monkeypatch.setattr(projects, 'get_workspaces_table', lambda: workspaces)
    monkeypatch.setattr(feedback_form_handler, 'get_workspaces_table', lambda: workspaces)
    return ProtoWorld(decisions, aggregates, s3)


_PROTO = '/projects/<project_id>/prototypes/<document_id>'

#: Each threaded route (projects_handler.PROTOTYPE_ROUTES) by a short id: its method, template, the path after the
#: prototype and a body valid in A.
ROUTES: Final[dict[str, tuple[str, str, str, dict | None]]] = {
    'outline': ('GET', f'{_PROTO}/outline', '/outline', None),
    'walkthrough': ('GET', f'{_PROTO}/walkthrough', '/walkthrough', None),
    'save': ('PUT', f'{_PROTO}/walkthrough', '/walkthrough', {'steps': [STEP, {**STEP, 'title': 'Then pay'}],
                                                               'edit_id': 'save-1'}),
}


def _call(world: ProtoWorld, name: str, claims: dict, project_id: str, ws: str | None, doc_id: str) -> tuple[int, Any]:
    method, _template, rest, body = ROUTES[name]
    return world(method, f'/projects/{project_id}/prototypes/{doc_id}{rest}', claims, ws=ws, body=body)


def test_every_threaded_prototype_route_has_its_isolation_case():
    routes = {(method, template) for method, template, _rest, _body in ROUTES.values()}
    assert routes == projects_handler.PROTOTYPE_ROUTES
    assert projects_handler.THREADED_FAMILIES['test_prototype_routes_workspace.py'] == projects_handler.PROTOTYPE_ROUTES
    assert projects_handler.PROTOTYPE_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.PROTOTYPE_ROUTES.isdisjoint(projects_handler.NOT_YET)


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

def _no_reads() -> ExitStack:
    """The gate's META read and the prototype's row read answer a 500 instead (so a case expecting a 404 fails on
    either)."""
    refuse = AssertionError('read before the refusal')
    stack = ExitStack()
    stack.enter_context(patch.object(projects_handler.project_gate, 'read_gate_meta', side_effect=refuse))
    stack.enter_context(patch.object(projects_handler.projects, 'prototype_document', side_effect=refuse))
    return stack


def _assert_no_workspace(world: ProtoWorld, name: str, claims: dict, ws: str) -> None:
    before = world.everything()
    with _no_reads():
        refused = _call(world, name, claims, P_A, ws, _doc('A'))
        nowhere = _call(world, name, claims, P_A, WS_NONE, _doc('A'))
    assert refused == nowhere
    assert (refused[0], refused[1].get('error')) == (404, 'Workspace not found')
    assert world.everything() == before


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read(world, name):
    """A's editor naming B (where they are no member)."""
    _assert_no_workspace(world, name, ED, WS_B)


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_non_member_gets_the_404_of_no_workspace_before_any_read(world, name):
    """Otto, on A's project's members map but in no workspace, naming A."""
    _assert_no_workspace(world, name, OTTO, WS_A)


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404_for_a_prototype(world, name):
    """B's admin, in B, addressing A's project: the 404 of a project id that exists nowhere, nothing changed."""
    before = world.everything()
    refused = _call(world, name, BEA, P_A, WS_B, _doc('A'))
    unknown = _call(world, name, BEA, UNKNOWN, WS_B, _doc('A'))
    assert refused == unknown
    assert refused[0] == 404
    assert world.everything() == before


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_the_deployments_admins_get_no_prototype_in_a_workspace(world, name):
    before = world.everything()
    status, answer = _call(world, name, DAN, P_A, WS_A, _doc('A'))
    assert (status, answer.get('error')) == (404, 'Workspace not found')
    assert world.everything() == before


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_prototype_only_another_scope_holds_is_not_found_in_the_workspace(world, name):
    """B's first version, and one the deployment holds under A's very project id, are not A's: 404, nothing
    written."""
    _seed_deployment_twin(world)
    before = world.everything()
    for doc_id in (_doc('B'), _twin_doc()):
        status, answer = _call(world, name, ED, P_A, WS_A, doc_id)
        assert (status, answer.get('error')) == (404, 'Prototype not found'), doc_id
    assert world.everything() == before


def _twin_doc() -> str:
    return versioned_document_id(P_A, 'prototype', 'job_twin')


def _seed_deployment_twin(world: ProtoWorld) -> None:
    """A deployment prototype under A's project id (its partition ``PROJECT#{P_A}``), with its object."""
    doc_id = _twin_doc()
    world.world.table.put_item(Item={'pk': f'PROJECT#{P_A}', 'sk': 'META', 'project_id': P_A, 'name': 'twin',
                                     'status': 'active', 'document_count': 0})
    world.s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(P_A, doc_id, workspace=None),
                        Body=b'<!DOCTYPE html><html><body><h1>twin</h1></body></html>')
    persist_versioned_document(world.world.table, P_A, 'prototype', 'Twin', 'job_twin', {
        'content': '', 'prototype_format': 'html', 'created_at': '2026-11-27T09:00:00+00:00'}, workspace=None)


def test_a_workspace_viewer_reads_and_does_not_save(world):
    """Vi is A's viewer: the outline and the walkthrough are VIEW reads, the save needs EDIT (403, nothing written)."""
    assert _call(world, 'outline', VI, P_A, WS_A, _doc('A'))[0] == 200
    assert _call(world, 'walkthrough', VI, P_A, WS_A, _doc('A')) == (200, {'steps': [STEP]})
    before = world.everything()
    assert _call(world, 'save', VI, P_A, WS_A, _doc('A'))[0] == 403
    assert world.everything() == before


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_members_outline_is_their_workspaces_version(world):
    status, answer = _call(world, 'outline', ED, P_A, WS_A, _doc('A'))
    assert (status, answer.get('document_id'), answer.get('version')) == (200, _doc('A'), 1)
    text = json.dumps(answer)
    assert 'A one' in text
    assert 'deployment one' not in text


def test_a_members_walkthrough_is_read_from_their_workspaces_object(world):
    """A's object alone is read: with it gone, the read is the 404 of a lost object, whatever the deployment holds
    under the same project and document ids' unscoped key."""
    assert _call(world, 'walkthrough', ED, P_A, WS_A, _doc('A')) == (200, {'steps': [STEP]})
    world.s3.delete_object(Bucket=BUCKET, Key=prototype_s3_key(P_A, _doc('A'), workspace=SCOPES['A'][1]))
    world.s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(P_A, _doc('A'), workspace=None), Body=b'<h1>not A</h1>')
    status, answer = _call(world, 'walkthrough', ED, P_A, WS_A, _doc('A'))
    assert (status, answer.get('error')) == (404, "This version's HTML is no longer stored, so it cannot be read")


def test_a_members_save_is_the_next_version_in_their_workspace_with_a_pin_form_of_its_own(world):
    before_rows, before_pins, before_objects = world.everything()
    status, answer = _call(world, 'save', ED, P_A, WS_A, _doc('A'))
    assert status == 201
    document = answer['document']
    doc_id = document['document_id']
    a = SCOPES['A'][1]
    form_id = prototype_pins.scoped_pin_form_id(doc_id, workspace=a)
    assert form_id != prototype_pins.pin_form_id(doc_id)
    row = world.world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': f'PROTOTYPE#{doc_id}'})['Item']
    assert (row['version'], row['edit_kind'], row[prototype_pins.PIN_FORM_FIELD]) == (2, 'edit', form_id)
    assert prototype_pins.form_id_of(row) == form_id
    assert 'prototype_url' not in document or document['prototype_url'] is None  # not served in a workspace yet
    html = object_text(world.s3, BUCKET, prototype_s3_key(P_A, doc_id, workspace=a))
    assert form_id in html
    assert 'Then pay' in html
    assert 'A one' in html
    form = world.aggregates.get_item(Key={'pk': f'WS#{WS_A}#FEEDBACK_FORM', 'sk': f'FORM#{form_id}'})['Item']
    assert (form['form_type'], form['project_id'], form['document_id']) == ('prototype_pin', P_A, doc_id)
    # Nothing outside A: the deployment's and B's rows, forms and objects are as they were.
    rows, pins, objects = world.everything()
    prefix = f'WS#{WS_A}#'
    assert [r for r in rows if not r['pk'].startswith(prefix)] == [r for r in before_rows if not r['pk'].startswith(prefix)]
    assert [r for r in pins if not r['pk'].startswith(prefix)] == [r for r in before_pins if not r['pk'].startswith(prefix)]
    assert [k for k in objects if not k.startswith(f'ws/{WS_A}/')] == [
        k for k in before_objects if not k.startswith(f'ws/{WS_A}/')]


def _saved_with_two_pins(world: ProtoWorld) -> str:
    """A's saved version, with a pin under its own form and one under the deployment's formula for the same document
    id, both in A's pin partitions: the saved version's id."""
    doc_id = _call(world, 'save', ED, P_A, WS_A, _doc('A'))[1]['document']['document_id']
    a = SCOPES['A'][1]
    for form_id, comment in ((prototype_pins.scoped_pin_form_id(doc_id, workspace=a), 'own form'),
                             (prototype_pins.pin_form_id(doc_id), 'unscoped form')):
        world.aggregates.put_item(Item={**prototype_pins.pin_key(form_id, 'pin_20261127090000000000abc123', workspace=a),
                                        'pin_id': 'pin_20261127090000000000abc123', 'form_id': form_id,
                                        'document_id': doc_id, 'status': 'open', 'flagged': False, 'comment': comment,
                                        'anchor': {'selector': '#pay', 'route': '/'}, 'replies': [],
                                        'created_at': '2026-11-27T09:00:00+00:00'})
    return doc_id


def test_a_saved_versions_pins_are_listed_from_its_own_form_in_the_workspace(world):
    """The pin list (3h-S7 part 1) reads the form the row names, never the deployment's formula for its id."""
    doc_id = _saved_with_two_pins(world)
    status, answer = world('GET', f'/projects/{P_A}/prototypes/{doc_id}/pins', ED, ws=WS_A)
    assert (status, [pin['comment'] for pin in answer['pins']]) == (200, ['own form'])


def test_a_saved_versions_feedback_reads_each_versions_own_form(world):
    """The series' feedback reads each version's form from its row (``_series``): the new version's own form, and the
    first version's (which stores none) by the deployment's formula."""
    doc_id = _saved_with_two_pins(world)
    status, answer = world('GET', f'/projects/{P_A}/prototypes/{doc_id}/feedback', ED, ws=WS_A)
    assert status == 200
    texts = [pin['text'] for group in answer['groups'] for item in group['items'] for pin in item['pins']]
    assert texts == ['own form']


# ── Back to vN and the duplicate (threaded routes; 3h-S7 part 2c) ──────────────────────────────────────────────────

def _outside_a(world: ProtoWorld) -> tuple[list[dict], list[dict], list[str]]:
    """Every row and object of the scopes other than A."""
    rows, pins, objects = world.everything()
    prefix = f'WS#{WS_A}#'
    return ([r for r in rows if not r['pk'].startswith(prefix)], [r for r in pins if not r['pk'].startswith(prefix)],
            [k for k in objects if not k.startswith(f'ws/{WS_A}/')])


def test_back_to_vn_in_a_workspace_is_its_next_version_with_its_own_form(world):
    """A's v1 restored from A's v2: v3 in A's project, its object under ``ws/{A}/`` with v1's HTML, its pin form in A's
    partition under A's own id, stored on the row; nothing outside A."""
    v2 = _call(world, 'save', ED, P_A, WS_A, _doc('A'))[1]['document']['document_id']
    before = _outside_a(world)
    status, answer = world('POST', f'/projects/{P_A}/documents/{v2}/versions/{_doc("A")}/restore', ED, ws=WS_A,
                           body={'edit_id': 'back-1'})
    assert status == 200, answer
    v3 = answer['document']['document_id']
    row = world.world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': f'PROTOTYPE#{v3}'})['Item']
    own = prototype_pins.scoped_pin_form_id(v3, workspace=SCOPES['A'][1])
    assert (row['version'], row['restored_from_id'], row[prototype_pins.PIN_FORM_FIELD]) == (3, _doc('A'), own)
    html = object_text(world.s3, BUCKET, prototype_s3_key(P_A, v3, workspace=SCOPES['A'][1]))
    assert own in html
    assert 'A one' in html
    assert world.aggregates.get_item(Key={'pk': f'WS#{WS_A}#FEEDBACK_FORM', 'sk': f'FORM#{own}'}).get('Item')
    assert _outside_a(world) == before


def test_a_prototype_duplicated_in_a_workspace_is_copied_under_its_own_keys(world):
    """A's v2 (made in A, so its row names A's own form) copied into A's other project: the copy's row in that
    project's partition, its object under ``ws/{A}/``; the copy names no form (as a deployment copy), while its HTML
    keeps the source's widget (the Open item, both scopes); nothing outside A."""
    v2 = _call(world, 'save', ED, P_A, WS_A, _doc('A'))[1]['document']['document_id']
    source_form = prototype_pins.scoped_pin_form_id(v2, workspace=SCOPES['A'][1])
    target = world('POST', '/projects', ED, ws=WS_A, body={'name': 'Target'})[1]['project']['project_id']
    before = _outside_a(world)
    status, answer = world('POST', f'/projects/{P_A}/documents/{v2}/duplicate', ED, ws=WS_A,
                           body={'target_project_id': target})
    assert status == 200, answer
    copy = answer['document']['document_id']
    row = world.world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{target}', 'sk': f'PROTOTYPE#{copy}'})['Item']
    assert prototype_pins.PIN_FORM_FIELD not in row
    html = object_text(world.s3, BUCKET, prototype_s3_key(target, copy, workspace=SCOPES['A'][1]))
    assert 'A one' in html
    assert source_form in html
    assert _outside_a(world) == before


def test_a_saved_and_a_duplicated_prototypes_rows_hold_only_fields_the_export_classifies(world):
    """7.619.00: a version's row (shared/prototype_versions.py ``version_from_html``) and a copy's (api/projects.py
    ``_copy_prototype_html``'s identity) are built through variables the static check
    (jobs/workspace_export/test/test_project_fields.py) cannot read; their object's identity and pin form reached a
    workspace export as ``unclassified:*``, and so would a copy's ``duplicated_from``. Every field each stored row
    holds is EXPORTED or EXCLUDED."""
    v2 = _call(world, 'save', ED, P_A, WS_A, _doc('A'))[1]['document']['document_id']
    target = world('POST', '/projects', ED, ws=WS_A, body={'name': 'Target'})[1]['project']['project_id']
    status, answer = world('POST', f'/projects/{P_A}/documents/{v2}/duplicate', ED, ws=WS_A,
                           body={'target_project_id': target})
    assert status == 200, answer
    copy = answer['document']['document_id']
    saved = world.world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': f'PROTOTYPE#{v2}'})['Item']
    copied = world.world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{target}', 'sk': f'PROTOTYPE#{copy}'})['Item']
    assert {'prototype_etag', prototype_pins.PIN_FORM_FIELD} <= set(saved)
    assert {'prototype_etag', 'duplicated_from'} <= set(copied)
    assert (sorted(set(saved) - EXPORTED - EXCLUDED), sorted(set(copied) - EXPORTED - EXCLUDED)) == ([], [])


# ── A workspace pin form's public submit (3h-S7's submit part) ─────────────────────────────────────────────────────

PIN_BODY: Final = {'text': 'The pay button does nothing', 'pin': {'selector': '#pay', 'route': '/checkout'}}


def _submit(world: ProtoWorld, form_id: str) -> tuple[int, Any]:
    """The PUBLIC ``POST /feedback-forms/{form_id}/submit`` of a pin, no caller, over the world's tables."""
    event = rest_event('POST', f'/feedback-forms/{form_id}/submit', claims=None, body=PIN_BODY,
                       path_params={'form_id': form_id})
    with patch.object(feedback_form_handler, 'aggregates_table', world.aggregates), \
            patch.object(feedback_form_handler, 'sqs') as sqs:
        response = feedback_form_handler.lambda_handler(event, world_context())
    assert not sqs.send_message.called  # a pin is never enqueued
    return response['statusCode'], json.loads(response['body'])


def world_context() -> Any:
    from unittest.mock import MagicMock

    return MagicMock(function_name='feedback-forms', aws_request_id='req-1')


def test_a_workspace_versions_pin_form_routes_its_testers_pins_to_the_workspace(world):
    """A save in A makes a form with A's own id and its public lookup row naming A; a tester's pin through the public
    submit lands in A's pin partition, never the deployment's, and A's member lists it."""
    import boto3

    from shared.workspace_routing import lookup_key

    doc_id = _call(world, 'save', ED, P_A, WS_A, _doc('A'))[1]['document']['document_id']
    own = prototype_pins.scoped_pin_form_id(doc_id, workspace=SCOPES['A'][1])
    lookups = boto3.resource('dynamodb', region_name='us-east-1').Table('workspaces')
    assert lookups.get_item(Key=lookup_key(own)).get('Item', {}).get('workspace_id') == WS_A
    status, answer = _submit(world, own)
    assert status == 200, answer
    pin_id = str(answer.get('pin_id', ''))
    stored = world.aggregates.get_item(Key=prototype_pins.pin_key(own, pin_id, workspace=SCOPES['A'][1]))
    assert stored.get('Item', {}).get('comment') == 'The pay button does nothing'
    assert not world.aggregates.get_item(Key=prototype_pins.pin_key(own, pin_id, workspace=None)).get('Item')
    status, listed = world('GET', f'/projects/{P_A}/prototypes/{doc_id}/pins', ED, ws=WS_A)
    assert (status, [pin.get('pin_id') for pin in listed.get('pins', [])]) == (200, [answer.get('pin_id')])


def test_a_deployment_pin_forms_submit_stays_the_deployments(world, monkeypatch):
    """With the seam off, a deployment save makes the deployment's form (no lookup row); its pin is the deployment's."""
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    doc_id = _call(world, 'save', DAN, P_DEP, None, _doc('deployment'))[1]['document']['document_id']
    form_id = prototype_pins.pin_form_id(doc_id)
    status, answer = _submit(world, form_id)
    assert status == 200, answer
    assert world.aggregates.get_item(Key=prototype_pins.pin_key(form_id, answer['pin_id'], workspace=None))['Item']


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_a_save_is_the_deployments_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert _call(world, 'walkthrough', DAN, P_DEP, WS_A, _doc('deployment')) == (200, {'steps': [STEP]})
    status, answer = _call(world, 'save', DAN, P_DEP, WS_A, _doc('deployment'))
    assert status == 201
    doc_id = answer['document']['document_id']
    row = world.world.table.get_item(Key={'pk': f'PROJECT#{P_DEP}', 'sk': f'PROTOTYPE#{doc_id}'})['Item']
    assert prototype_pins.PIN_FORM_FIELD not in row  # a deployment row names no form, as before
    form_id = prototype_pins.pin_form_id(doc_id)
    assert world.aggregates.get_item(Key={'pk': 'FEEDBACK_FORM', 'sk': f'FORM#{form_id}'}).get('Item')
    assert answer['document']['prototype_url'].startswith('https://cdn.example/prototypes/')
    assert form_id in object_text(world.s3, BUCKET, prototype_s3_key(P_DEP, doc_id, workspace=None))
    assert not [key for key in world.objects() if key.startswith('ws/') and doc_id in key]
    # A's prototype is not reachable from the deployment's scope, header or not.
    assert _call(world, 'outline', ED, P_A, WS_A, _doc('A'))[0] == 404
