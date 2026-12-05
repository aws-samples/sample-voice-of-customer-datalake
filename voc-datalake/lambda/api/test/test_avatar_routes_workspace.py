"""The avatars in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S6).

``POST /projects/{id}/personas/{persona_id}/regenerate-avatar`` and ``POST
/company-personas/{persona_id}/regenerate-avatar`` (projects_handler.AVATAR_ROUTES) check the persona in the request's
scope and start its assist job there (the job row and its event name the workspace); the worker regenerates in the
job's workspace (``assist_jobs.Work(per_workspace=True, in_scope=True)``): the persona read, the new image under the
workspace's own ``ws/{ws}/avatars/``, the row's update, the superseded images' sweep and the signed URL, which the
``/ws/{one id}/avatars/*`` behaviour serves (lib/stacks/core-cdn.ts). The library's is its admin's
(``require_library_admin``). With the projects' switch off (the default; on with ``-c workspacesNative=true``,
7.294.00) ``RESOLVE`` is off and both are the deployment's, exactly as before (pinned below). These cases turn
``RESOLVE`` on, in moto, with test_persona_copy_routes_workspace.py's world: two workspaces, A and B, each with a
project (persona ``pe1``) and a library (A's ``ca``, B's ``cb``), and the deployment's project (``pd1``) and library
(``cd``) beside them; plus moto S3 for the avatars and voc-jobs for the assist jobs.
"""
from __future__ import annotations

from typing import Any, Final, cast
from unittest.mock import MagicMock, patch

import boto3
import pytest
from moto_helpers import pk_sk_table
from test_company_personas_workspace import outside_answers
from test_jobs_workspace import NO_WORKSPACE, OUTSIDERS, JobWorld
from test_persona_copy_routes_workspace import (
    ADA,
    DAN,
    ED,
    LIB_A,
    LIB_B,
    LIB_DEP,
    P_A,
    P_B,
    P_DEP,
    VI,
    WS_A,
    WS_B,
    World,
    other_workspace_answers,
    seam_world,  # noqa: F401 - the fixture copy_world builds on
)
from test_persona_copy_routes_workspace import world as copy_world

import projects
import projects_handler
from shared import assist_jobs, project_request_scope
from shared.avatar import AVATAR_OWNER_METADATA_KEY, avatar_object_key
from shared.ws_repo import WorkspaceScope

#: test_persona_copy_routes_workspace.py's world, under the name this file's own ``world`` builds on.
personas_world = copy_world

BUCKET: Final = 'avatars-raw'
CDN: Final = 'https://cdn.example'
PK_A, PK_B, PK_DEP = f'WS#{WS_A}#PROJECT#{P_A}', f'WS#{WS_B}#PROJECT#{P_B}', f'PROJECT#{P_DEP}'
#: A persona of each scope but A's (each scope's project's and library's): what an A regenerate must leave as it was.
OTHER_SCOPES: Final = ((PK_B, 'pe1'), (LIB_B, 'cb'), (PK_DEP, 'pd1'), (LIB_DEP, 'cd'))


class AvatarWorld(JobWorld):
    """test_jobs_workspace.py's JobWorld over the persona copy world (voc-jobs, the assist worker's recorded invokes)
    with moto S3, the raw bucket."""

    def __init__(self, world: World, jobs: Any, invoke: MagicMock, s3: Any) -> None:
        super().__init__(cast(Any, world), jobs, invoke)   # (JobWorld names the product world's type; any World calls)
        self.table, self.s3, self.generated = world.table, s3, 0

    def keys(self) -> set[str]:
        contents = self.s3.list_objects_v2(Bucket=BUCKET).get('Contents', ())
        return {item['Key'] for item in contents}

    def nothing_started(self) -> bool:
        """No job row, no worker invoked."""
        return not self.job_rows() and not self.invoke.call_args_list

    def other_scopes(self) -> list[dict]:
        return [self.persona(pk, persona_id) for pk, persona_id in OTHER_SCOPES]

    def put(self, key: str, owner: str) -> str:
        self.s3.put_object(Bucket=BUCKET, Key=key, Body=b'x', Metadata={AVATAR_OWNER_METADATA_KEY: owner})
        return f's3://{BUCKET}/{key}'

    def persona(self, pk: str, persona_id: str) -> dict:
        return self.table.get_item(Key={'pk': pk, 'sk': f'PERSONA#{persona_id}'}, ConsistentRead=True)['Item']

    def name_avatar(self, pk: str, persona_id: str, url: str) -> None:
        self.table.update_item(Key={'pk': pk, 'sk': f'PERSONA#{persona_id}'},
                                     UpdateExpression='SET avatar_url = :u', ExpressionAttributeValues={':u': url})

    def image(self, persona: dict, _s3_bucket: str | None = None, project_id: str | None = None, *,
              workspace: WorkspaceScope | None) -> dict:
        """shared/avatar.py ``generate_persona_avatar`` without the image model: a new image per call, stored and
        stamped as the real one stores it (``avatar_object_key`` of the scope)."""
        self.generated += 1
        key = avatar_object_key(persona['persona_id'], f'image-{self.generated}'.encode(), 'jpeg', workspace=workspace)
        return {'avatar_url': self.put(key, project_id or ''), 'avatar_prompt': f'prompt {self.generated}'}


@pytest.fixture
def world(personas_world: World, monkeypatch: pytest.MonkeyPatch) -> AvatarWorld:
    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=BUCKET)
    jobs, invoke = pk_sk_table('jobs'), MagicMock(name='invoke_lambda_async')
    for name, value in (('RAW_DATA_BUCKET', BUCKET), ('AVATARS_CDN_URL', f'{CDN}/avatars'),
                        ('ASSIST_WORKER_FUNCTION', 'voc-projects-assist')):
        monkeypatch.setenv(name, value)
    for owner in (assist_jobs, projects_handler):
        monkeypatch.setattr(owner, 'get_jobs_table', lambda: jobs)
    monkeypatch.setattr(assist_jobs, 'invoke_lambda_async', invoke)
    monkeypatch.setattr(projects, 'get_s3_client', lambda: s3)
    monkeypatch.setattr('shared.aws.get_s3_client', lambda: s3)
    monkeypatch.setattr('shared.cloudfront_signing.sign_url', lambda url: f'{url}?Signature=s')
    state = AvatarWorld(personas_world, jobs, invoke, s3)
    monkeypatch.setattr(projects, '_generate_persona_avatar', state.image)
    return state


#: Each threaded route (projects_handler.AVATAR_ROUTES) by a short id: its template, its path in A (A's project's
#: persona, A's library's), its pk there and the caller who may start it there.
ROUTES: Final[dict[str, tuple[str, str, str, dict]]] = {
    'project': ('/projects/<project_id>/personas/<persona_id>/regenerate-avatar',
                f'/projects/{P_A}/personas/pe1/regenerate-avatar', PK_A, ED),
    'library': ('/company-personas/<persona_id>/regenerate-avatar', '/company-personas/ca/regenerate-avatar', LIB_A,
                ADA),
}


def _event(world: AvatarWorld) -> dict:
    [(_function, event)] = [entry.args for entry in world.invoke.call_args_list]
    return event


def test_every_threaded_avatar_route_has_its_isolation_case():
    assert {('POST', template) for template, *_ in ROUTES.values()} == projects_handler.AVATAR_ROUTES
    assert projects_handler.AVATAR_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.AVATAR_ROUTES.isdisjoint(projects_handler.NOT_YET)
    assert '3h-S6' not in set(projects_handler.NOT_YET.values())


def test_the_avatar_work_runs_in_its_jobs_workspace():
    work = projects_handler.ASSIST_WORK[projects_handler.ASSIST_PERSONA_AVATAR]
    assert work.per_workspace
    assert work.in_scope


# ── Outside the workspace: test_jobs_workspace.py's outsiders get the one 404, and nothing starts ─────────────────

@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_no_job_starts(world, name, outsider):
    with patch.object(projects_handler.project_gate, 'read_gate_meta', side_effect=AssertionError('gate read')):
        answers = outside_answers(world, 'POST', ROUTES[name][1], *OUTSIDERS[outsider])
    assert answers == [NO_WORKSPACE, NO_WORKSPACE]
    assert (world.nothing_started(), world.keys()) == (True, set())


def test_another_workspaces_admin_gets_a_missing_projects_404_for_a_project_personas_avatar(world):
    refused, nowhere = other_workspace_answers(world, 'POST', '/personas/pe1/regenerate-avatar')
    assert (refused[0], refused) == (404, nowhere)
    assert world.nothing_started()


def test_a_persona_of_another_scope_is_not_found_in_the_workspace(world):
    """B's library persona and the deployment's, asked in A's library; the deployment's project's persona asked in A:
    404s (each exists in its own scope, so a read in the wrong scope would find it), no job."""
    answers = [world('POST', f'/company-personas/{persona_id}/regenerate-avatar', ADA, ws=WS_A)[0]
               for persona_id in ('cb', 'cd')]
    answers.append(world('POST', f'/projects/{P_DEP}/personas/pd1/regenerate-avatar', ED, ws=WS_A)[0])
    assert answers == [404, 404, 404]
    assert world.nothing_started()


@pytest.mark.parametrize(('claims', 'path'), [
    (ED, '/company-personas/ca/regenerate-avatar'), (VI, '/company-personas/ca/regenerate-avatar'),
    (VI, f'/projects/{P_A}/personas/pe1/regenerate-avatar'),
], ids=['library-a-member', 'library-a-viewer-in-admins', 'project-a-viewer'])
def test_who_may_not_regenerate_in_the_workspace_gets_a_403_and_no_job(world, claims, path):
    """A library's avatar is its admin's (A's editor and A's viewer in the deployment's ``admins`` are not); a project
    persona's is the project's editors' (A's viewer reads only)."""
    assert world('POST', path, claims, ws=WS_A)[0] == 403
    assert world.nothing_started()


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_regenerate_starts_its_job_in_the_workspace(world, name):
    _template, path, pk, claims = ROUTES[name]
    status, answer = world('POST', path, claims, ws=WS_A)
    assert status == 202
    [row] = world.job_rows()
    assert (row['pk'], row['sk'], row['job_type']) == (pk, f'JOB#{answer["job_id"]}',
                                                       projects_handler.ASSIST_PERSONA_AVATAR)
    assert _event(world).get('workspace_id') == WS_A


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_started_regenerate_completes_in_the_worker_under_the_workspaces_own_avatars(world, name):
    """The route's event, handed to the worker: the new image is under ``ws/{A}/avatars/``, the row of A's persona
    names it, the job row in A completes, and no other scope's persona or object changes."""
    _template, path, pk, claims = ROUTES[name]
    persona_id = path.split('/')[-2]
    others = world.other_scopes()
    _status, answer = world('POST', path, claims, ws=WS_A)
    assert assist_jobs.run(_event(world), projects_handler.ASSIST_WORK) == {'status': assist_jobs.COMPLETED}
    url = world.persona(pk, persona_id)['avatar_url']
    assert url.startswith(f's3://{BUCKET}/ws/{WS_A}/avatars/{persona_id}/')
    assert world.keys() == {url.removeprefix(f's3://{BUCKET}/')}
    [row] = world.job_rows()
    assert (row['pk'], row['job_id'], row['status']) == (pk, answer['job_id'], 'completed')
    assert world.other_scopes() == others


def test_the_regenerate_answers_the_workspaces_avatar_signed_on_its_own_path(world):
    """The work's answer (what the job's result carries to the browser): ``https://{cdn}/ws/{A}/avatars/…``, signed,
    the path the ``/ws/{one id}/avatars/*`` behaviour serves."""
    answer = projects.regenerate_persona_avatar(P_A, 'pe1', workspace=WorkspaceScope(WS_A))
    key = world.persona(PK_A, 'pe1')['avatar_url'].removeprefix(f's3://{BUCKET}/')
    assert answer['avatar_url'] == f'{CDN}/{key}?Signature=s'
    assert key.startswith(f'ws/{WS_A}/avatars/pe1/')


def test_a_regenerate_sweeps_only_the_workspaces_own_superseded_images(world):
    """A's earlier image goes; B's and the deployment's images of a persona with the same id (ids are not unique
    across scopes) are kept, even when A's row named one of them."""
    mine = world.put(avatar_object_key('pe1', b'old', 'jpeg', workspace=WorkspaceScope(WS_A)), P_A)
    theirs = world.put(avatar_object_key('pe1', b'b', 'jpeg', workspace=WorkspaceScope(WS_B)), P_A)
    deployments = world.put(avatar_object_key('pe1', b'd', 'jpeg', workspace=None), P_A)
    world.name_avatar(PK_A, 'pe1', mine)
    projects.regenerate_persona_avatar(P_A, 'pe1', workspace=WorkspaceScope(WS_A))
    world.name_avatar(PK_A, 'pe1', theirs)
    projects.regenerate_persona_avatar(P_A, 'pe1', workspace=WorkspaceScope(WS_A))
    world.name_avatar(PK_A, 'pe1', deployments)
    projects.regenerate_persona_avatar(P_A, 'pe1', workspace=WorkspaceScope(WS_A))
    newest = world.persona(PK_A, 'pe1')['avatar_url']
    assert world.keys() == {url.removeprefix(f's3://{BUCKET}/') for url in (newest, theirs, deployments)}


def test_the_chat_context_signs_the_workspaces_own_avatar_for_the_assistant(world):
    """The assistant's personas come from the chat context (its stream keeps a workspace avatar's signature and never
    signs one): in A, A's own avatar is signed on its path; the deployment's key, B's, and a CDN URL typed in (which
    the stream would sign as the deployment's) are None; the deployment's own stays its stored ``s3://`` key, which
    the assistant signs as before."""
    own = world.put(avatar_object_key('pe1', b'a', 'jpeg', workspace=WorkspaceScope(WS_A)), P_A)
    world.name_avatar(PK_A, 'pe1', own)
    deployments = world.put(avatar_object_key('pd1', b'd', 'jpeg', workspace=None), P_DEP)
    world.name_avatar(PK_DEP, 'pd1', deployments)
    [card] = world('POST', f'/projects/{P_A}/chat-context', ED, ws=WS_A, body={})[1]['personas']
    assert card['avatar_url'] == f'{CDN}/{own.removeprefix(f"s3://{BUCKET}/")}?Signature=s'
    theirs = world.put(avatar_object_key('pe1', b'b', 'jpeg', workspace=WorkspaceScope(WS_B)), P_B)
    typed = f'{CDN}/avatars/{deployments.removeprefix(f"s3://{BUCKET}/avatars/")}'
    for other in (deployments, theirs, typed):
        world.name_avatar(PK_A, 'pe1', other)
        [card] = world('POST', f'/projects/{P_A}/chat-context', ED, ws=WS_A, body={})[1]['personas']
        assert card['avatar_url'] is None
    # (the deployment's own, with the switch off: with it on a request naming no workspace is refused, 7.308.00)
    with patch.object(project_request_scope, 'RESOLVE', False):
        [card] = world('POST', f'/projects/{P_DEP}/chat-context', DAN, body={})[1]['personas']
    assert card['avatar_url'] == deployments


def test_a_workspaces_library_lists_its_own_avatar_signed_and_none_from_another_scope(world):
    """A's library read signs ``ca``'s avatar under A's prefix; one naming B's prefix or the deployment's is None."""
    own = world.put(avatar_object_key('ca', b'a', 'jpeg', workspace=WorkspaceScope(WS_A)), 'company_personas')
    world.name_avatar(LIB_A, 'ca', own)
    status, body = world('GET', '/company-personas', ADA, ws=WS_A)
    assert status == 200
    assert [p['avatar_url'] for p in body['personas']] == [f'{CDN}/{own.removeprefix(f"s3://{BUCKET}/")}?Signature=s']
    for other in (avatar_object_key('ca', b'b', 'jpeg', workspace=WorkspaceScope(WS_B)),
                  avatar_object_key('ca', b'd', 'jpeg', workspace=None)):
        world.name_avatar(LIB_A, 'ca', world.put(other, 'company_personas'))
        assert [p['avatar_url'] for p in world('GET', '/company-personas', ADA, ws=WS_A)[1]['personas']] == [None]


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(('path', 'pk'), [(f'/projects/{P_DEP}/personas/pd1/regenerate-avatar', PK_DEP),
                                          ('/company-personas/cd/regenerate-avatar', LIB_DEP)],
                         ids=['project', 'library'])
def test_with_the_seam_off_a_regenerate_is_the_deployments_whatever_the_header(world, monkeypatch, path, pk):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert world('POST', path, DAN, ws=WS_A)[0] == 202
    assert [row['pk'] for row in world.job_rows()] == [pk]
    assert 'workspace_id' not in _event(world)
    assert assist_jobs.run(_event(world), projects_handler.ASSIST_WORK) == {'status': assist_jobs.COMPLETED}
    persona_id = path.split('/')[-2]
    assert world.persona(pk, persona_id)['avatar_url'].startswith(f's3://{BUCKET}/avatars/{persona_id}/')


def test_the_deployments_regenerate_answers_its_avatar_on_the_avatars_path(world):
    answer = projects.regenerate_persona_avatar(P_DEP, 'pd1', workspace=None)
    key = world.persona(PK_DEP, 'pd1')['avatar_url'].removeprefix(f's3://{BUCKET}/')
    assert (key.startswith('avatars/pd1/'), answer['avatar_url']) == (True, f'{CDN}/{key}?Signature=s')
