"""The company persona library in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S3c
part 4).

The library's routes (``/company-personas``, shared/company_personas_routes.py) take the request's scope from the
projects API's middleware (``held_scope``): in a workspace the library is that workspace's own container,
``WS#{ws}#PROJECT#company_personas``; every member reads it, and every write is that workspace's admin's
(``require_library_admin``: ``admin_bypass``, never the deployment's ``admins``, never a delegated credential). Its
avatar regenerate is threaded with the avatars (3h-S6, test_avatar_routes_workspace.py). With the projects' switch
off (the default; on with ``-c workspacesNative=true``, 7.294.00) ``RESOLVE`` is off, so ``X-Workspace-Id`` is
ignored and the library is the deployment's, exactly as before (pinned below). These cases turn ``RESOLVE`` on, in
moto, with test_project_routes_workspace.py's two workspaces, A and B, and the deployment beside them, each with a
library of its own.
"""
from __future__ import annotations

import dataclasses
import os
from contextlib import ExitStack
from typing import Any, Final
from unittest.mock import patch

import pytest
from test_jobs_workspace import NO_WORKSPACE
from test_project_routes_workspace import ADA, BEA, ED, NOW, VI, WS_A, WS_B, World, _rows
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world

import projects_handler
from shared import company_personas_routes, project_request_scope
from shared.test.moto_s3 import create_versioned_bucket

#: test_project_routes_workspace.py's fixture, under the name this file's own ``world`` builds on.
seam_world = core_world

#: A well-formed workspace id that names no workspace.
WS_NONE = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'
#: A real account in no workspace.
OTTO = {'sub': 'sub-otto', 'cognito:username': 'otto', 'cognito:groups': 'users'}

LIBRARY = 'company_personas'
PK_A, PK_B, PK_DEP = f'WS#{WS_A}#PROJECT#{LIBRARY}', f'WS#{WS_B}#PROJECT#{LIBRARY}', f'PROJECT#{LIBRARY}'


def _library_meta(pk: str) -> dict:
    return {'pk': pk, 'sk': 'META', 'project_id': LIBRARY, 'kind': 'company_personas', 'name': 'Company personas',
            'visibility': 'private', 'owner_sub': 'system:company', 'persona_count': 1, 'created_at': NOW,
            'updated_at': NOW}


def _persona(pk: str, persona_id: str, name: str) -> dict:
    return {'pk': pk, 'sk': f'PERSONA#{persona_id}', 'persona_id': persona_id, 'name': name, 'tagline': name,
            'created_at': NOW, 'notes': []}


@pytest.fixture
def world(seam_world: World, monkeypatch) -> World:
    """The two workspaces and the deployment, the projects API over them with the seam ON (the seam-off cases turn it
    off again), and a library in each: A's `ca`, B's `cb`, the deployment's `cd`."""
    monkeypatch.setattr(company_personas_routes, 'projects_table', lambda: seam_world.table)
    # The raw bucket, empty and versioned as the stack's: a persona's delete lists its avatar objects before its row
    # goes (8.00.00, G117).
    create_versioned_bucket(os.environ['RAW_DATA_BUCKET'])
    for pk, persona_id, name in ((PK_A, 'ca', 'alder persona'), (PK_B, 'cb', 'bramble persona'),
                                 (PK_DEP, 'cd', 'deployment persona')):
        seam_world.table.put_item(Item=_library_meta(pk))
        seam_world.table.put_item(Item=_persona(pk, persona_id, name))
    return seam_world


@dataclasses.dataclass
class _Recorded:
    """The job ops a test swaps in (they start Lambda jobs): what each was called with, and the scope at the call."""

    calls: list[tuple[str, tuple, Any]] = dataclasses.field(default_factory=list)

    def op(self, name: str, answer: Any):
        def recorded(*args: Any) -> Any:
            self.calls.append((name, args, company_personas_routes.request_scope().workspace))
            return answer
        return recorded


@pytest.fixture
def jobs(monkeypatch) -> _Recorded:
    """The library's job ops (start a generation or an import, list the jobs, a job's status) recorded, not run."""
    recorded = _Recorded()
    bound = company_personas_routes.ops()
    monkeypatch.setattr(company_personas_routes, '_bound', [dataclasses.replace(
        bound,
        start_generation=recorded.op('start_generation', {'success': True, 'job_id': 'j1'}),
        start_import=recorded.op('start_import', {'success': True, 'job_id': 'j2'}),
        job_list=recorded.op('job_list', {'jobs': [{'job_id': 'j1', 'status': 'running', 'error': 'x',
                                                    'initiated_by': 'sub-ada'}]}),
        job_status=recorded.op('job_status', {'job_id': 'j1', 'status': 'running'}))])
    return recorded


#: Each threaded library route (projects_handler.COMPANY_PERSONA_ROUTES), by a short id: its path and a body valid in A.
ROUTES: dict[str, tuple[str, str, dict | None]] = {
    'list': ('GET', '/company-personas', None),
    'generate': ('POST', '/company-personas/generate', {'num_personas': 1}),
    'import': ('POST', '/company-personas/import', {'text': 'A persona'}),
    'jobs': ('GET', '/company-personas/jobs', None),
    'job': ('GET', '/company-personas/jobs/j1', None),
    'update': ('PUT', '/company-personas/ca', {'tagline': 'changed'}),
    'delete': ('DELETE', '/company-personas/ca', None),
    'note': ('POST', '/company-personas/ca/notes', {'text': 'A note'}),
}
TEMPLATES: dict[str, tuple[str, str]] = {
    'list': ('GET', '/company-personas'), 'generate': ('POST', '/company-personas/generate'),
    'import': ('POST', '/company-personas/import'), 'jobs': ('GET', '/company-personas/jobs'),
    'job': ('GET', '/company-personas/jobs/<job_id>'), 'update': ('PUT', '/company-personas/<persona_id>'),
    'delete': ('DELETE', '/company-personas/<persona_id>'), 'note': ('POST', '/company-personas/<persona_id>/notes'),
}
WRITES = ('generate', 'import', 'job', 'update', 'delete', 'note')


def test_every_threaded_library_route_has_its_isolation_case():
    assert set(ROUTES) == set(TEMPLATES)
    assert set(TEMPLATES.values()) == projects_handler.COMPANY_PERSONA_ROUTES
    assert projects_handler.COMPANY_PERSONA_ROUTES.isdisjoint(projects_handler.NOT_YET)


def test_the_librarys_avatar_regenerate_is_threaded_with_the_avatars():
    route = ('POST', '/company-personas/<persona_id>/regenerate-avatar')
    assert (route in projects_handler.AVATAR_ROUTES, route in projects_handler.NOT_YET) == (True, False)


def _no_reads() -> ExitStack:
    """Each of the library's entry points answers a 500 instead (so a case expecting a 404 fails on any of them)."""
    refuse = AssertionError('read before the refusal')
    stack = ExitStack()
    for name in ('company_persona_items', 'ensure_company_personas_meta'):
        stack.enter_context(patch.object(company_personas_routes, name, side_effect=refuse))
    stack.enter_context(patch.object(company_personas_routes, 'ops', side_effect=refuse))
    return stack


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

#: The callers outside A (the copy suite's too): A's editor naming B, an account in no workspace naming A, and the
#: deployment's ``admins`` (in no workspace) naming A.
OUTSIDE_CALLERS: Final = pytest.mark.parametrize(
    ('claims', 'ws'), [(ED, WS_B), (OTTO, WS_A), (DAN, WS_A)],
    ids=['another-workspaces-header', 'a-non-member', 'the-deployments-admin'])


def outside_answers(world: Any, method: str, path: str, claims: dict, ws: str, body: Any = None) -> list:
    """The answers to ``claims`` naming ``ws``, then naming a workspace id that names no workspace (both must be the
    one 404, test_jobs_workspace.py's NO_WORKSPACE)."""
    return [world(method, path, claims, ws=each, body=body) for each in (ws, WS_NONE)]


@pytest.mark.parametrize('name', sorted(ROUTES))
@OUTSIDE_CALLERS
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_before_any_read(world, name, claims, ws):
    """Each outside caller gets exactly the answer of a workspace id that names no workspace, nothing read, nothing
    written."""
    method, path, body = ROUTES[name]
    before = _rows(world.table)
    with _no_reads():
        answers = outside_answers(world, method, path, claims, ws, body)
    assert answers == [NO_WORKSPACE, NO_WORKSPACE]
    assert _rows(world.table) == before


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def _names(answer: dict) -> list[str]:
    return [persona['name'] for persona in answer['personas']]


@pytest.mark.parametrize(('claims', 'admin'), [(ED, False), (VI, False), (ADA, True)], ids=['editor', 'viewer', 'admin'])
def test_a_member_reads_their_workspaces_library_only(world, claims, admin):
    status, answer = world('GET', '/company-personas', claims, ws=WS_A)
    assert (status, _names(answer), answer['can_edit']) == (200, ['alder persona'], admin)
    assert [p.get('pk') for p in answer['personas']] == [None]   # no storage keys


def test_b_reads_bs_library_and_the_deployment_its_own(world):
    assert _names(world('GET', '/company-personas', BEA, ws=WS_B)[1]) == ['bramble persona']
    # (the deployment's own, with the switch off: with it on a request naming no workspace is refused, 7.308.00)
    with patch.object(project_request_scope, 'RESOLVE', False):
        status, answer = world('GET', '/company-personas', DAN)
    assert (status, _names(answer), answer['can_edit']) == (200, ['deployment persona'], True)


@pytest.mark.parametrize('name', WRITES)
@pytest.mark.parametrize('claims', [ED, VI], ids=['editor', 'viewer-in-the-deployments-admins'])
def test_no_one_but_the_workspaces_admin_writes_its_library(world, jobs, name, claims):
    """A's editor, and Vi (A's viewer, in the deployment's ``admins``): 403 on every write, nothing written or started."""
    method, path, body = ROUTES[name]
    before = _rows(world.table)
    assert world(method, path, claims, ws=WS_A, body=body)[0] == 403
    assert (_rows(world.table), jobs.calls) == (before, [])


def test_the_workspaces_admin_edits_notes_and_deletes_in_its_library_only(world):
    status, _ = world('PUT', '/company-personas/ca', ADA, ws=WS_A, body={'tagline': 'changed'})
    assert status == 200
    assert world.table.get_item(Key={'pk': PK_A, 'sk': 'PERSONA#ca'})['Item']['tagline'] == 'changed'
    status, _ = world('POST', '/company-personas/ca/notes', ADA, ws=WS_A, body={'text': 'A note'})
    assert status in (200, 201)
    assert [note['text'] for note in world.table.get_item(Key={'pk': PK_A, 'sk': 'PERSONA#ca'})['Item']['research_notes']] \
        == ['A note']
    assert world('DELETE', '/company-personas/ca', ADA, ws=WS_A)[0] == 200
    assert 'Item' not in world.table.get_item(Key={'pk': PK_A, 'sk': 'PERSONA#ca'})
    # B's library and the deployment's are untouched.
    assert world.table.get_item(Key={'pk': PK_B, 'sk': 'PERSONA#cb'})['Item']['tagline'] == 'bramble persona'
    assert world.table.get_item(Key={'pk': PK_DEP, 'sk': 'PERSONA#cd'})['Item']['tagline'] == 'deployment persona'


@pytest.mark.parametrize('foreign', ['cb', 'cd'])
def test_another_librarys_persona_is_not_found_in_the_workspace(world, foreign):
    """B's (`cb`) and the deployment's (`cd`) persona ids are not in A's library: a 404, and nothing changes."""
    before = _rows(world.table)
    status, _answer = world('PUT', f'/company-personas/{foreign}', ADA, ws=WS_A, body={'tagline': 'changed'})
    assert status == 404
    assert _rows(world.table) == before


def test_the_workspaces_admin_starts_its_librarys_jobs_in_the_workspace(world, jobs):
    """Generate and import run in A (the ops see A's scope) once A's library container exists; the jobs' reads too."""
    world.table.delete_item(Key={'pk': PK_A, 'sk': 'META'})
    assert world('POST', '/company-personas/generate', ADA, ws=WS_A, body={'num_personas': 1})[0] == 200
    assert world.table.get_item(Key={'pk': PK_A, 'sk': 'META'})['Item']['kind'] == 'company_personas'
    assert world('POST', '/company-personas/import', ADA, ws=WS_A, body={'text': 'A persona'})[0] == 200
    assert world('GET', '/company-personas/jobs/j1', ADA, ws=WS_A)[0] == 200
    assert [(name, workspace.ws) for name, _args, workspace in jobs.calls] == [
        ('start_generation', WS_A), ('start_import', WS_A), ('job_status', WS_A)]
    assert jobs.calls[0][1][1]['keep_existing_personas'] is True   # always additive


@pytest.mark.parametrize(('claims', 'admin_fields'), [(ED, False), (ADA, True)], ids=['reader', 'admin'])
def test_a_reader_of_the_jobs_list_gets_no_admin_fields(world, jobs, claims, admin_fields):
    status, answer = world('GET', '/company-personas/jobs', claims, ws=WS_A)
    assert status == 200
    assert ('error' in answer['jobs'][0], 'initiated_by' in answer['jobs'][0]) == (admin_fields, admin_fields)
    assert [workspace.ws for _name, _args, workspace in jobs.calls] == [WS_A]


def test_the_librarys_avatars_are_signed_in_the_requests_scope(world, monkeypatch):
    """The bound ``sign_avatars`` reads the request's scope at call time: A's reader signs with A's workspace (the
    deployment's key it names is not A's, so None), the deployment's with none."""
    import projects

    signed: list[Any] = []
    real = projects.with_signed_avatars

    def recording(personas: list[dict], *, workspace: Any) -> list[dict]:
        signed.append(None if workspace is None else workspace.ws)
        return real(personas, workspace=workspace)

    monkeypatch.setattr(projects, 'with_signed_avatars', recording)
    world.table.update_item(Key={'pk': PK_A, 'sk': 'PERSONA#ca'}, UpdateExpression='SET avatar_url = :url',
                            ExpressionAttributeValues={':url': 's3://raw-bucket/avatars/cd/x.png'})
    status, answer = world('GET', '/company-personas', ED, ws=WS_A)
    assert (status, answer['personas'][0]['avatar_url']) == (200, None)
    with patch.object(project_request_scope, 'RESOLVE', False):
        assert world('GET', '/company-personas', DAN)[0] == 200
    assert signed == [WS_A, None]


def test_the_admins_view_is_shown_without_the_elevations_audit(monkeypatch):
    """``_shows_admin`` in a workspace is ``shows_admin_bypass`` (no audit: a read only shows the controls), never
    ``admin_bypass``, which audits a platform admin's elevation (the writes' gate, pinned in test_route_admin_gates.py)."""
    from types import SimpleNamespace

    from shared import project_access

    membership = SimpleNamespace(role='viewer')
    monkeypatch.setattr(company_personas_routes, 'request_scope',
                        lambda: SimpleNamespace(workspace=SimpleNamespace(ws=WS_A), membership=membership))
    monkeypatch.setattr(project_access, 'admin_bypass', lambda *_: (_ for _ in ()).throw(AssertionError('audited')))
    shown: list[Any] = []
    monkeypatch.setattr(project_access, 'shows_admin_bypass', lambda _caller, member: shown.append(member) or True)
    caller: Any = SimpleNamespace(delegated=False)   # (a Caller of the two fields the check reads)
    delegated: Any = SimpleNamespace(delegated=True)
    assert company_personas_routes._shows_admin(caller) is True
    assert shown == [membership]
    assert company_personas_routes._shows_admin(delegated) is False


def test_a_delegated_credential_is_never_the_librarys_admin(world):
    """An MCP credential minted by A's admin acts as an editor at most in a workspace: no library write."""
    delegated = {'sub': 'mcp:tok-1', 'voc:acting_subject': 'sub-ada', 'cognito:groups': 'users'}
    before = _rows(world.table)
    status, _ = world('PUT', '/company-personas/ca', delegated, ws=WS_A, body={'tagline': 'changed'})
    assert status == 403
    assert _rows(world.table) == before


# ── The switch off: the library as before ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_the_library_is_the_deployments_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert world('GET', '/company-personas', ED, ws=WS_A) == world('GET', '/company-personas', ED)
    assert _names(world('GET', '/company-personas', ED, ws=WS_A)[1]) == ['deployment persona']
    # A's admin is no deployment admin: the deployment's library's writes stay the ``admins`` group's.
    assert world('PUT', '/company-personas/cd', ADA, ws=WS_A, body={'tagline': 'changed'})[0] == 403
    status, _ = world('PUT', '/company-personas/cd', DAN, ws=WS_A, body={'tagline': 'changed'})
    assert status == 200
    assert world.table.get_item(Key={'pk': PK_DEP, 'sk': 'PERSONA#cd'})['Item']['tagline'] == 'changed'
    assert world.table.get_item(Key={'pk': PK_A, 'sk': 'PERSONA#ca'})['Item']['tagline'] == 'alder persona'
