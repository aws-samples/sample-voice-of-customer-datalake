"""A document's, a persona's and a project's delete in a workspace, behind the seam (docs/multi-workspace.md, "3h,
the switch"; 3h-S4, parts 1 and 2).

``DELETE /projects/{id}/documents/{document_id}`` and ``DELETE /projects/{id}/personas/{persona_id}`` take the
request's scope from the projects API's middleware and pass its workspace to api/projects.py ``delete_document`` and
``delete_persona``: the row, the project's counter, an unmanaged document's saved revisions, the persona's avatar
objects, the documents that cited what went and the ``AUDIT#delete`` row are the workspace's; a prototype's HTML
object too, under ``ws/{ws}/`` (since 3h-S7's part 2b). ``DELETE /projects/{id}`` (3h-S4 part 2) passes it to
``delete_project``: the project's META (a tombstone), registry row's mark, partition and voice session rows, version
partition, ``ws/{ws}/`` objects, review links, comment threads and job rows, and its ``AUDIT#delete`` rows, are the
workspace's. Until the flip (3h-S12) ``RESOLVE`` is off, so every delete is the deployment's, exactly as before
(pinned below).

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
from participant_links_stub import no_participant_links  # noqa: F401 (autouse: the delete's voc-participants)
from test_board_routes_workspace import NO_WORKSPACE, OUTSIDERS
from test_decision_routes_workspace import WS_NONE
from test_decision_routes_workspace import world as decision_world
from test_project_routes_workspace import ADA, BEA, ED, NOW, P_A, P_B, P_DEP, UNKNOWN, VI, WS_A, WS_B, World, _rows
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world

import projects_handler
from shared.avatar import AVATAR_OWNER_METADATA_KEY
from shared.project_keys import document_revision_key
from shared.workspace_ids import WORKSPACE_FIELD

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
    'project': ('DELETE', '/projects/<project_id>', ''),
}


def test_every_threaded_delete_route_has_its_isolation_case():
    assert {(method, template) for method, template, _path in ROUTES.values()} == projects_handler.DELETE_ROUTES
    assert projects_handler.DELETE_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.DELETE_ROUTES.isdisjoint(projects_handler.NOT_YET)


def _no_reads() -> ExitStack:
    """The gate's META read and the deletes raise (a case expecting a 404 then gets the handler's 500 and fails)."""
    refuse = AssertionError('read before the refusal')
    stack = ExitStack()
    for owner, name in ((projects_handler.project_gate, 'read_gate_meta'), (projects_handler, 'delete_document'),
                        (projects_handler, 'delete_persona'), (projects_handler, 'delete_project')):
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


# ── The project's delete (3h-S4, part 2) ─────────────────────────────────────────────────────────────────────────

#: A commented series and a review link of it, the same ids in every scope here (A's link is A's alone; the
#: deployment's project of A's id has a link of its own).
SERIES: Final = 'ser_' + 'a' * 24
SHARE_A, SHARE_DEP = 'shr_' + 'a' * 32, 'shr_' + 'd' * 32
#: A link id A's registry names whose routing row names B (a row the delete must not release).
SHARE_B: Final = 'shr_' + 'b' * 32
#: A project of A owned by Ed, A's editor (the gate's cases).
P_ED: Final = 'proj_20261127090000_cccc2222'
#: A's editor Fay (on none of A's projects but where a case puts her).
FAY: Final = {'sub': 'sub-fay', 'cognito:username': 'fay', 'cognito:groups': 'users'}


@pytest.fixture
def jobs(world: World, monkeypatch: pytest.MonkeyPatch) -> Any:
    """voc-jobs (in the world's moto), which the projects module deletes a project's job rows from."""
    from moto_helpers import pk_sk_table

    import projects

    del world  # (only its moto context)
    table = pk_sk_table('jobs')
    monkeypatch.setattr(projects, 'get_jobs_table', lambda: table)
    return table


def _keys(bucket: Any) -> list[str]:
    return sorted(item['Key'] for item in bucket.list_objects_v2(Bucket=BUCKET).get('Contents', []))


def _job_rows(jobs: Any) -> list[tuple[str, str]]:
    return sorted((row['pk'], row['sk']) for row in jobs.scan(ConsistentRead=True)['Items'])


def _seed_the_project_everywhere(world: World, bucket: Any, jobs: Any) -> None:
    """A's project's id in A, in B and in the deployment: in each a document row, a version counter, a thread of
    `SERIES`, its link's pointer, a job row and a prototype and a product document object. In A also the series' row
    among the project's commented ones, its link (the row, its routing row and its registry row), the project's
    registry row and the id's claim; in the deployment its own link and both registries' rows."""
    from shared.document_comments import COMMENT_SK_PREFIX
    from shared.project_keys import (
        comment_series_key,
        comments_pk,
        deployment_link_registry_key,
        deployment_series_item,
        project_pk,
        project_registry_key,
        review_link_key,
        review_link_registry_key,
        version_counter_key,
    )

    table = world.table
    for ws, share in ((WS_A, SHARE_A), (WS_B, None), (None, SHARE_DEP)):
        scope = None if ws is None else _scope(ws)
        pk = project_pk(P_A, workspace=scope)
        if ws != WS_A:
            table.put_item(Item={'pk': pk, 'sk': 'DOC#same', 'document_id': 'same', 'document_type': 'custom',
                                 'title': 'same id', 'content': 'x', 'created_at': NOW})
        table.put_item(Item={**version_counter_key(P_A, 'prd', 'plan', workspace=scope), 'next_version': 2})
        partition = comments_pk(P_A, SERIES, workspace=scope)
        table.put_item(Item={'pk': partition, 'sk': f'{COMMENT_SK_PREFIX}c1', 'text': 'a thread'})
        if share:
            table.put_item(Item={'pk': partition, 'sk': 'SHARE', 'share_id': share})
            table.put_item(Item={**review_link_key(share, workspace=scope), 'share_id': share, 'project_id': P_A,
                                 'series_id': SERIES})
        jobs.put_item(Item={'pk': pk, 'sk': 'JOB#j1', 'status': 'completed'})
        prefix = f'ws/{ws}/' if ws else ''
        for key in (f'prototypes/{P_A}/v1.html', f'projects/{P_A}/product_docs/raw/brief.pdf'):
            bucket.put_object(Bucket=BUCKET, Key=f'{prefix}{key}', Body=b'x')
    a = _scope(WS_A)
    table.put_item(Item={**comment_series_key(P_A, SERIES, workspace=a), 'series_id': SERIES, 'listed_at': NOW})
    table.put_item(Item={'pk': f'DOCSHARE#{SHARE_A}', 'sk': 'META', WORKSPACE_FIELD: WS_A, 'routed_at': NOW})
    table.put_item(Item={**review_link_registry_key(SHARE_A, workspace=a), 'project_id': P_A, 'series_id': SERIES})
    table.put_item(Item={**project_registry_key(P_A, workspace=a), 'created_at': NOW})
    table.put_item(Item={'pk': f'PROJECT_ID#{P_A}', 'sk': 'CLAIM', WORKSPACE_FIELD: WS_A, 'claimed_at': NOW})
    table.put_item(Item=deployment_series_item(P_A, SERIES, NOW))
    table.put_item(Item={**deployment_link_registry_key(SHARE_DEP), 'project_id': P_A, 'series_id': SERIES})


def _in_a(row: dict) -> bool:
    """A row of A's scope, its link's routing row (released with it) or a delete record."""
    return row['pk'].startswith(f'WS#{WS_A}#') or row['pk'] in (f'DOCSHARE#{SHARE_A}', 'AUDIT#delete')


def test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only(
        world, bucket, jobs):
    """A's admin deletes A's project: its META becomes a tombstone; its partition, version partition, ``ws/{A}/``
    objects, review link (its routing row released), thread, series listing and job rows go; the project's registry
    row and the id's claim stay. B's and the deployment's rows, objects and jobs of the same id are untouched."""
    from shared.document_share import ProjectLink
    from shared.project_keys import project_registry_key
    from shared.project_writes import PROJECT_DELETION_ATTRIBUTE

    _seed_the_project_everywhere(world, bucket, jobs)
    others = [row for row in _rows(world.table) if not _in_a(row)]
    other_keys = [key for key in _keys(bucket) if not key.startswith(f'ws/{WS_A}/')]
    other_jobs = [row for row in _job_rows(jobs) if not row[0].startswith(f'WS#{WS_A}#')]
    assert world('DELETE', f'/projects/{P_A}', ADA, ws=WS_A) == (200, {'success': True})
    registry = project_registry_key(P_A, workspace=_scope(WS_A))
    assert sorted((row['pk'], row['sk']) for row in _rows(world.table) if row['pk'].startswith(f'WS#{WS_A}#')) == \
        sorted([(PK_A, 'META'), (registry['pk'], registry['sk'])])
    meta = _item(world, PK_A, 'META')
    assert (meta['status'], 'deleted_at' in meta, 'gsi1pk' in meta) == ('deleted', True, False)
    assert _item(world, f'DOCSHARE#{SHARE_A}', 'META') is None
    assert _item(world, f'PROJECT_ID#{P_A}', 'CLAIM')[WORKSPACE_FIELD] == WS_A
    # The registry row is kept, marked deleted at the fence: the export and the adoption roll-up skip the project.
    assert _item(world, registry['pk'], registry['sk'])['deleted_at'] == meta[PROJECT_DELETION_ATTRIBUTE]
    assert _live_in_registry(world, P_A) == (True, False)
    assert _keys(bucket) == other_keys
    assert _job_rows(jobs) == other_jobs
    assert [row for row in _rows(world.table) if not _in_a(row)] == others
    digest = ProjectLink(SHARE_A, SERIES).digest
    assert sorted((row['sk'], row['target']) for row in _audit_rows(world)) == [
        (f'comment_series#{WS_A}#{P_A}#{SERIES}', {'project_id': P_A, 'series_id': SERIES, 'workspace': WS_A}),
        (f'project#{WS_A}#{P_A}', {'project_id': P_A, 'workspace': WS_A}),
        (f'review_link#{digest}', {'project_id': P_A, 'link_digest': digest, 'workspace': WS_A})]
    assert [row['threads_deleted'] for row in _audit_rows(world) if row['kind'] == 'comment_series'] == [1]


def test_a_workspace_projects_record_never_meets_the_deployments_of_the_same_id(world, jobs):
    """The deployment once deleted a project of A's project's id (its row ``project#{id}``): A's delete still writes
    its own row, keyed and named with A."""
    del jobs
    earlier = {'pk': 'AUDIT#delete', 'sk': f'project#{P_A}', 'kind': 'project', 'target': {'project_id': P_A},
               'actor': {'sub': 'sub-dan', 'kind': 'admin'}, 'deleted_at': NOW}
    world.table.put_item(Item=earlier)
    assert world('DELETE', f'/projects/{P_A}', ADA, ws=WS_A) == (200, {'success': True})
    assert sorted((row['sk'], row['target'].get('workspace')) for row in _audit_rows(world)) == [
        (f'project#{P_A}', None), (f'project#{WS_A}#{P_A}', WS_A)]
    assert _item(world, 'AUDIT#delete', f'project#{P_A}') == earlier


def test_the_retry_of_a_finished_workspace_delete_writes_nothing_and_answers_the_404(world, bucket, jobs):
    """The tombstone answers every member of A the gate's 404 (its retry writes nothing); and the delete closes the
    room votes of A's own board only (7.301.00), once: the deployment's board is never swept for it."""
    _seed_the_project_everywhere(world, bucket, jobs)
    with patch.object(projects_handler, 'close_project_sessions') as close:
        assert world('DELETE', f'/projects/{P_A}', ADA, ws=WS_A) == (200, {'success': True})
        after = (_rows(world.table), _keys(bucket), _job_rows(jobs))
        assert world('DELETE', f'/projects/{P_A}', ADA, ws=WS_A)[0] == 404
    assert (_rows(world.table), _keys(bucket), _job_rows(jobs)) == after
    assert [(c.args[1], c.kwargs) for c in close.call_args_list] == [(P_A, {'workspace': _scope(WS_A)})]


def test_only_the_projects_owner_or_the_workspaces_admin_deletes_it(world, jobs):
    """Ed edits A's project but neither owns it nor is A's admin: 403, nothing deleted (a viewer's 403 and a
    non-member's 404 are the parametrized cases above). A's admin deletes Ed's project, which she does not own: the
    workspace's admin bypass, as a deployment admin deletes any deployment project."""
    from test_project_routes_workspace import _meta

    from shared.project_keys import project_registry_key

    del jobs
    pk = f'WS#{WS_A}#PROJECT#{P_ED}'
    world.table.put_item(Item=_meta(pk, P_ED, f'WS#{WS_A}#TYPE#PROJECT', 'ed plan', 'sub-ed', {}))
    before = _rows(world.table)
    assert world('DELETE', f'/projects/{P_A}', ED, ws=WS_A)[0] == 403
    assert _rows(world.table) == before
    assert world('DELETE', f'/projects/{P_ED}', ADA, ws=WS_A) == (200, {'success': True})
    assert _item(world, pk, 'META')['status'] == 'deleted'
    assert _item(world, PK_A, 'META')['status'] == 'active'
    # Ed's project had no registry row: the mark (``attribute_exists(pk)``) made none.
    registry = project_registry_key(P_ED, workspace=_scope(WS_A))
    assert _item(world, registry['pk'], registry['sk']) is None


def _live_in_registry(world: World, project_id: str) -> tuple[bool, bool]:
    """Whether A's registry lists ``project_id``, and as live, as the export reads it (shared/project_walk.py
    ``registry_page``: its ``live`` leaves out a row carrying ``deleted_at``; the retention worker's lineage walk and
    the hard delete walk every id, a deleted one too, on purpose)."""
    from shared.project_walk import registry_page
    from shared.ws_repo import ws_table

    page = registry_page(ws_table(_scope(WS_A), world.table), _scope(WS_A), None)
    return project_id in page.ids, project_id in page.live


@pytest.mark.parametrize('resumer', ['owner', 'admin'])
def test_a_stopped_workspace_delete_is_resumed_by_its_owner_or_the_workspaces_admin_keeping_its_first_actor(
        world, jobs, resumer):
    """Ed, its owner, deletes his project and the delete stops in its objects' sweep: META says ``deleting`` and the
    registry row is already marked deleted (the export skips it). Fay, an editor of it, gets the 404 every member gets
    for a tombstone, on the delete and on a read; Ed himself or A's admin resumes it through the route (the gate lets
    the project's owner or the workspace's admin reach a stopped delete, never a finished one), it finishes, and its
    one record keeps Ed as who decided it. The finished delete is then the 404 again."""
    from test_project_routes_workspace import _meta

    import projects
    from shared.project_keys import project_registry_key

    del jobs
    pk = f'WS#{WS_A}#PROJECT#{P_ED}'
    world.table.put_item(Item=_meta(pk, P_ED, f'WS#{WS_A}#TYPE#PROJECT', 'ed plan', 'sub-ed', {'sub-fay': 'editor'}))
    world.table.put_item(Item={'pk': pk, 'sk': 'DOC#d1', 'document_id': 'd1', 'document_type': 'custom',
                               'title': 'notes', 'content': 'x', 'created_at': NOW})
    world.table.put_item(Item={**project_registry_key(P_ED, workspace=_scope(WS_A)), 'created_at': NOW})
    assert _live_in_registry(world, P_ED) == (True, True)
    with patch.object(projects, '_sweep_project_objects', side_effect=RuntimeError('S3 down')):
        assert world('DELETE', f'/projects/{P_ED}', ED, ws=WS_A)[0] == 500
    assert (_item(world, pk, 'META')['status'], _item(world, pk, 'DOC#d1') is not None) == ('deleting', True)
    assert _live_in_registry(world, P_ED) == (True, False)
    assert world('DELETE', f'/projects/{P_ED}', FAY, ws=WS_A)[0] == 404
    assert world('GET', f'/projects/{P_ED}', FAY, ws=WS_A)[0] == 404
    assert world('GET', f'/projects/{P_ED}', ED, ws=WS_A)[0] == 404
    assert world('DELETE', f'/projects/{P_ED}', {'owner': ED, 'admin': ADA}[resumer], ws=WS_A) == (
        200, {'success': True})
    # The resume's mark kept the first run's (``if_not_exists``), the delete's start as META keeps it.
    registry = project_registry_key(P_ED, workspace=_scope(WS_A))
    assert _item(world, registry['pk'], registry['sk'])['deleted_at'] == _item(world, pk, 'META')['deletion_started_at']
    assert (_item(world, pk, 'META')['status'], _item(world, pk, 'DOC#d1')) == ('deleted', None)
    assert [(row['sk'], row['actor']['sub'], 'reason' in row) for row in _audit_rows(world)] == [
        (f'project#{WS_A}#{P_ED}', 'sub-ed', False)]
    assert world('DELETE', f'/projects/{P_ED}', ADA, ws=WS_A)[0] == 404


def test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only(world, jobs):
    """A's project's pointers name four session rows (``VOICE#{session}``, one deployment-wide partition family): A's
    own, for A's project (7.295.00: it names its workspace), goes; a deployment row (no workspace), B's and another of
    A's projects' rows are never deleted, whatever a pointer says. Every pointer goes with A's partition."""
    from shared.voice_sessions import SESSION_PREFIX, session_key

    del jobs
    table = world.table
    rows = {name: {**session_key(name), 'session_id': name, **fields} for name, fields in (
        ('vs-a', {'project_id': P_A, WORKSPACE_FIELD: WS_A}), ('vs-dep', {'project_id': P_A}),
        ('vs-b', {'project_id': P_A, WORKSPACE_FIELD: WS_B}),
        ('vs-other', {'project_id': P_ED, WORKSPACE_FIELD: WS_A}))}
    for name, row in rows.items():
        table.put_item(Item={'pk': PK_A, 'sk': f'{SESSION_PREFIX}{name}', 'session_id': name})
        table.put_item(Item=row)
    assert world('DELETE', f'/projects/{P_A}', ADA, ws=WS_A) == (200, {'success': True})
    assert {name: _item(world, row['pk'], row['sk']) for name, row in rows.items()} == {
        'vs-a': None, 'vs-dep': rows['vs-dep'], 'vs-b': rows['vs-b'], 'vs-other': rows['vs-other']}
    assert [_item(world, PK_A, f'{SESSION_PREFIX}{name}') for name in rows] == [None] * 4


def test_a_workspace_delete_never_follows_a_row_that_names_another_scope(world, jobs):
    """Rows of A's project that name something outside it are not followed, and A's own rows go: a series listing not
    shaped like a series id (the comment partition it would name is neither read nor recorded) and a registered link
    whose routing row names B (not released: ``release_share_route`` deletes only a route naming A)."""
    from shared.project_keys import comments_pk, review_link_registry_key

    del jobs
    a, table = _scope(WS_A), world.table
    table.put_item(Item={'pk': PK_A, 'sk': 'COMMENT_SERIES#not-a-series'})
    stray = {'pk': comments_pk(P_A, 'not-a-series', workspace=a), 'sk': 'C#c1', 'text': 'never named'}
    table.put_item(Item=stray)
    routed = {'pk': f'DOCSHARE#{SHARE_B}', 'sk': 'META', WORKSPACE_FIELD: WS_B, 'routed_at': NOW}
    table.put_item(Item=routed)
    registry = review_link_registry_key(SHARE_B, workspace=a)
    table.put_item(Item={**registry, 'project_id': P_A, 'series_id': SERIES})
    assert world('DELETE', f'/projects/{P_A}', ADA, ws=WS_A) == (200, {'success': True})
    assert _item(world, stray['pk'], stray['sk']) == stray
    assert _item(world, routed['pk'], routed['sk']) == routed
    assert _item(world, PK_A, 'COMMENT_SERIES#not-a-series') is None
    assert _item(world, registry['pk'], registry['sk']) is None
    assert sorted(row['kind'] for row in _audit_rows(world)) == ['project', 'review_link']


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


def test_with_the_seam_off_a_project_delete_is_the_deployments_whatever_the_header(world, bucket, jobs, monkeypatch):
    """The deployment's project goes as before 3h-S4 part 2: its rows, its avatar, its record naming no workspace, and
    its room votes closed; A's project and objects are untouched."""
    from shared import project_request_scope

    del jobs
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    a_before = [row for row in _rows(world.table) if row['pk'].startswith(f'WS#{WS_A}#')]
    with patch.object(projects_handler, 'close_project_sessions') as close:
        status, _answer = world('DELETE', f'/projects/{P_DEP}', DAN, ws=WS_A)
    assert status == 200
    assert (_item(world, PK_DEP, 'META')['status'], _item(world, PK_DEP, 'DOC#d1')) == ('deleted', None)
    assert [row for row in _rows(world.table) if row['pk'].startswith(f'WS#{WS_A}#')] == a_before
    assert [(row['sk'], row['target']) for row in _audit_rows(world)] == [(f'project#{P_DEP}', {'project_id': P_DEP})]
    assert (close.call_args.args[1], close.call_args.kwargs) == (P_DEP, {'workspace': None})
    assert _keys(bucket) == [f'ws/{WS_A}/avatars/pe1/a.png', f'ws/{WS_B}/avatars/pe1/a.png']
