"""A document's and a persona's delete in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch";
3h-S4, part 1).

``DELETE /projects/{id}/documents/{document_id}`` and ``DELETE /projects/{id}/personas/{persona_id}`` take the
request's scope from the projects API's middleware and pass its workspace to api/projects.py ``delete_document`` and
``delete_persona``: the row, the project's counter, an unmanaged document's saved revisions, the persona's avatar
objects, the documents that cited what went and the ``AUDIT#delete`` row are the workspace's; a prototype's HTML
object too, under ``ws/{ws}/`` (since 3h-S7's part 2b). Until the flip (3h-S12) ``RESOLVE`` is
off, so every delete is the deployment's, exactly as before (pinned below).

The cases build on test_decision_routes_workspace.py's world: two workspaces, A and B, each with a project holding
the document `d1` and the persona `pe1`, and a deployment project; the same ids are seeded in the deployment's project
too, so a delete that reached another scope would show.
"""
from __future__ import annotations

from contextlib import ExitStack
from typing import Any, Final
from unittest.mock import patch

import boto3
import pytest
from test_board_routes_workspace import NO_WORKSPACE, OUTSIDERS
from test_decision_routes_workspace import WS_NONE
from test_decision_routes_workspace import world as decision_world
from test_project_routes_workspace import BEA, ED, NOW, P_A, P_B, P_DEP, UNKNOWN, VI, WS_A, WS_B, World, _rows
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world

import projects_handler
from shared.avatar import AVATAR_OWNER_METADATA_KEY
from shared.project_keys import document_revision_key

#: test_project_routes_workspace.py's world (the seam on), under the name test_decision_routes_workspace.py's builds on,
#: and that one under the name this file's own ``world`` builds on.
seam_world = core_world
decisions = decision_world

BUCKET: Final = 'test-raw-data-bucket'
PK_A, PK_B, PK_DEP = f'WS#{WS_A}#PROJECT#{P_A}', f'WS#{WS_B}#PROJECT#{P_B}', f'PROJECT#{P_DEP}'


@pytest.fixture
def bucket(decisions: World, monkeypatch: pytest.MonkeyPatch) -> Any:
    """The raw-data bucket (in the decisions' moto) the projects module deletes avatar objects from."""
    import projects

    del decisions  # (only its moto context: the bucket lives in it)
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)
    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=BUCKET)
    monkeypatch.setattr(projects, 'get_s3_client', lambda: s3)
    return s3


@pytest.fixture
def world(decisions: World, bucket: Any) -> World:
    """The decisions' world, and here: each project's persona counted, the deployment's own `d1` and `pe1`, a saved
    revision of `d1` in each scope, an avatar object of `pe1` in each scope's prefix, and a document citing each."""
    table = decisions.table
    for ws, pk, project_id in ((WS_A, PK_A, P_A), (WS_B, PK_B, P_B), (None, PK_DEP, P_DEP)):
        table.update_item(Key={'pk': pk, 'sk': 'META'}, UpdateExpression='SET persona_count = :one',
                          ExpressionAttributeValues={':one': 1})
        if ws is None:
            table.put_item(Item={'pk': pk, 'sk': 'PERSONA#pe1', 'persona_id': 'pe1', 'name': 'deployment persona'})
            table.put_item(Item={'pk': pk, 'sk': 'DOC#d1', 'document_id': 'd1', 'document_type': 'custom',
                                 'title': 'notes', 'content': 'deployment', 'created_at': NOW})
        scope = None if ws is None else _scope(ws)
        table.put_item(Item={**document_revision_key(project_id, 'd1', 1, workspace=scope), 'content': 'earlier'})
        table.put_item(Item={'pk': pk, 'sk': 'DOC#cites', 'document_id': 'cites', 'document_type': 'custom',
                             'title': 'cites', 'content': 'x', 'created_at': NOW,
                             'derivation': {'sources': [{'document_id': 'd1'}], 'persona_ids': ['pe1']}})
        prefix = f'ws/{ws}/' if ws else ''
        bucket.put_object(Bucket=BUCKET, Key=f'{prefix}avatars/pe1/a.png', Body=b'png',
                      Metadata={AVATAR_OWNER_METADATA_KEY: project_id})
    return decisions


def _scope(ws: str) -> Any:
    from shared.ws_repo import WorkspaceScope

    return WorkspaceScope(ws)


#: Each threaded delete route (projects_handler.DELETE_ROUTES) by a short id: method, template and path after A's
#: project.
ROUTES: Final = {
    'document': ('DELETE', '/projects/<project_id>/documents/<document_id>', '/documents/d1'),
    'persona': ('DELETE', '/projects/<project_id>/personas/<persona_id>', '/personas/pe1'),
}


def test_every_threaded_delete_route_has_its_isolation_case():
    assert {(method, template) for method, template, _path in ROUTES.values()} == projects_handler.DELETE_ROUTES
    assert projects_handler.DELETE_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.DELETE_ROUTES.isdisjoint(projects_handler.NOT_YET)


def _no_reads() -> ExitStack:
    """The gate's META read and both deletes raise (a case expecting a 404 then gets the handler's 500 and fails)."""
    refuse = AssertionError('read before the refusal')
    stack = ExitStack()
    for owner, name in ((projects_handler.project_gate, 'read_gate_meta'), (projects_handler, 'delete_document'),
                        (projects_handler, 'delete_persona')):
        stack.enter_context(patch.object(owner, name, side_effect=refuse))
    return stack


@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_before_any_read(world, name, outsider):
    claims, ws = OUTSIDERS[outsider]
    method, _template, rest = ROUTES[name]
    before = _rows(world.table)
    with _no_reads():
        refused = [world(method, f'/projects/{P_A}{rest}', claims, ws=each) for each in (ws, WS_NONE)]
    assert refused == [NO_WORKSPACE, NO_WORKSPACE]
    assert _rows(world.table) == before


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404_for_a_delete(world, name):
    """B's admin, in B, deleting from A's project: the 404 of a project id that exists nowhere, nothing deleted."""
    method, _template, rest = ROUTES[name]
    before = _rows(world.table)
    refused = world(method, f'/projects/{P_A}{rest}', BEA, ws=WS_B)
    assert refused == world(method, f'/projects/{UNKNOWN}{rest}', BEA, ws=WS_B)
    assert refused[0] == 404
    assert _rows(world.table) == before


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_workspace_viewer_deletes_nothing(world, name):
    """Vi is an editor on A's project's members map but A's viewer: the workspace's role caps it (403)."""
    method, _template, rest = ROUTES[name]
    before = _rows(world.table)
    assert world(method, f'/projects/{P_A}{rest}', VI, ws=WS_A)[0] == 403
    assert _rows(world.table) == before


def _audit_rows(world: World) -> list[dict]:
    return [row for row in _rows(world.table) if row['pk'] == 'AUDIT#delete']


def _item(world: World, pk: str, sk: str) -> Any:
    return world.table.get_item(Key={'pk': pk, 'sk': sk}).get('Item')


def test_a_members_document_delete_removes_their_workspaces_document_only(world):
    """`d1` is in A, B and the deployment: A's goes, with its saved revision, A's counter moves and the document
    citing it in A is marked; the others' are untouched."""
    others = [_item(world, pk, sk) for pk in (PK_B, PK_DEP) for sk in ('DOC#d1', 'DOC#cites')]
    status, answer = world('DELETE', f'/projects/{P_A}/documents/d1', ED, ws=WS_A)
    assert (status, answer) == (200, {'success': True})
    assert _item(world, PK_A, 'DOC#d1') is None
    assert _item(world, PK_A, 'META')['document_count'] == 1
    assert world.table.get_item(Key=document_revision_key(P_A, 'd1', 1, workspace=_scope(WS_A))).get('Item') is None
    assert world.table.get_item(Key=document_revision_key(P_DEP, 'd1', 1, workspace=None)).get('Item')
    assert world.table.get_item(Key=document_revision_key(P_B, 'd1', 1, workspace=_scope(WS_B))).get('Item')
    assert [(entry['kind'], entry['id']) for entry in _item(world, PK_A, 'DOC#cites')['deleted_sources']] == [
        ('document', 'd1')]
    assert [_item(world, pk, sk) for pk in (PK_B, PK_DEP) for sk in ('DOC#d1', 'DOC#cites')] == others


def test_a_workspace_deletes_record_names_its_workspace(world):
    world('DELETE', f'/projects/{P_A}/documents/d1', ED, ws=WS_A)
    world('DELETE', f'/projects/{P_A}/personas/pe1', ED, ws=WS_A)
    targets = sorted((row['kind'], row['target'].get('workspace')) for row in _audit_rows(world))
    assert targets == [('document', WS_A), ('document_revisions', WS_A), ('persona', WS_A)]


def test_a_members_persona_delete_removes_their_workspaces_persona_and_avatar_only(world, bucket):
    """`pe1` is in A, B and the deployment: A's goes, with its avatar under ws/{A}/, A's counter moves and the document
    written from it in A is marked; the others' rows and avatars are untouched."""
    others = [_item(world, pk, sk) for pk in (PK_B, PK_DEP) for sk in ('PERSONA#pe1', 'DOC#cites', 'META')]
    status, answer = world('DELETE', f'/projects/{P_A}/personas/pe1', ED, ws=WS_A)
    assert (status, answer) == (200, {'success': True})
    assert _item(world, PK_A, 'PERSONA#pe1') is None
    assert _item(world, PK_A, 'META')['persona_count'] == 0
    assert [(entry['kind'], entry['id']) for entry in _item(world, PK_A, 'DOC#cites')['deleted_sources']] == [
        ('persona', 'pe1')]
    keys = sorted(item['Key'] for item in bucket.list_objects_v2(Bucket=BUCKET).get('Contents', []))
    assert keys == ['avatars/pe1/a.png', f'ws/{WS_B}/avatars/pe1/a.png']
    assert [_item(world, pk, sk) for pk in (PK_B, PK_DEP) for sk in ('PERSONA#pe1', 'DOC#cites', 'META')] == others


def test_a_prototypes_delete_in_a_workspace_removes_its_row_and_its_own_object_only(world, bucket):
    """3h-S7 part 2b: A's prototype and its HTML under ``ws/{A}/`` go, and the delete's record names A; A's other
    prototype and its object, and the deployment's prototype of the same ids (its row under A's project id and its
    unscoped object), stay."""
    for pk, prefix in ((PK_A, f'ws/{WS_A}/'), (f'PROJECT#{P_A}', '')):
        world.table.put_item(Item={'pk': pk, 'sk': 'PROTOTYPE#pr1', 'document_id': 'pr1', 'document_type': 'prototype',
                                   'title': 'Proto v1', 'base_title': 'Proto', 'version': 1})
        bucket.put_object(Bucket=BUCKET, Key=f'{prefix}prototypes/{P_A}/pr1.html', Body=b'<html></html>')
    world.table.put_item(Item={'pk': PK_A, 'sk': 'PROTOTYPE#pr0', 'document_id': 'pr0', 'document_type': 'prototype',
                               'title': 'Other v1', 'base_title': 'Other', 'version': 1})
    bucket.put_object(Bucket=BUCKET, Key=f'ws/{WS_A}/prototypes/{P_A}/pr0.html', Body=b'<html></html>')
    status, _answer = world('DELETE', f'/projects/{P_A}/documents/pr1', ED, ws=WS_A)
    assert status == 200
    assert _item(world, PK_A, 'PROTOTYPE#pr1') is None
    assert _item(world, PK_A, 'PROTOTYPE#pr0') is not None
    assert _item(world, f'PROJECT#{P_A}', 'PROTOTYPE#pr1') is not None
    keys = [o['Key'] for o in bucket.list_objects_v2(Bucket=BUCKET).get('Contents', [])]
    assert f'ws/{WS_A}/prototypes/{P_A}/pr1.html' not in keys
    assert f'ws/{WS_A}/prototypes/{P_A}/pr0.html' in keys
    assert f'prototypes/{P_A}/pr1.html' in keys
    assert [(row['kind'], row['target'].get('workspace'), row['target'].get('document_id'))
            for row in _audit_rows(world)] == [('document', WS_A, 'pr1')]


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_a_document_delete_is_the_deployments_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    a_before = [_item(world, PK_A, sk) for sk in ('DOC#d1', 'DOC#cites', 'META')]
    status, _answer = world('DELETE', f'/projects/{P_DEP}/documents/d1', DAN, ws=WS_A)
    assert status == 200
    assert _item(world, PK_DEP, 'DOC#d1') is None
    assert world.table.get_item(Key=document_revision_key(P_DEP, 'd1', 1, workspace=None)).get('Item') is None
    assert [_item(world, PK_A, sk) for sk in ('DOC#d1', 'DOC#cites', 'META')] == a_before
    assert [row['target'].get('workspace') for row in _audit_rows(world)] == [None, None]


def test_with_the_seam_off_a_persona_delete_is_the_deployments_whatever_the_header(world, bucket, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, _answer = world('DELETE', f'/projects/{P_DEP}/personas/pe1', DAN, ws=WS_A)
    assert status == 200
    assert _item(world, PK_DEP, 'PERSONA#pe1') is None
    assert _item(world, PK_A, 'PERSONA#pe1')
    keys = sorted(item['Key'] for item in bucket.list_objects_v2(Bucket=BUCKET).get('Contents', []))
    assert keys == [f'ws/{WS_A}/avatars/pe1/a.png', f'ws/{WS_B}/avatars/pe1/a.png']
    assert [entry['id'] for entry in _item(world, PK_DEP, 'DOC#cites')['deleted_sources']] == ['pe1']
    assert [(row['kind'], row['target'].get('workspace')) for row in _audit_rows(world)] == [('persona', None)]
