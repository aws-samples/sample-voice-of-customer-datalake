"""The persona copy and promote in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S3c
part 5).

``POST /projects/{id}/personas/{persona_id}/promote``, ``GET /projects/{id}/personas/copy-sources`` and ``POST
/projects/{id}/personas/copy`` (shared/persona_copy_routes.py) act in the request's scope: in a workspace the library is
that workspace's own, the source projects are that workspace's projects the caller owns or is a member of, and a copy
never crosses a scope; the promote is the library admin's (``require_library_admin``: the workspace's admin role, never
the deployment's ``admins``). With the projects' switch off (the default; on with ``-c workspacesNative=true``,
7.294.00) ``RESOLVE`` is off and all three are the deployment's, exactly as before (pinned below). These cases turn
``RESOLVE`` on, in moto, with test_project_routes_workspace.py's two workspaces, A and B, each with a project and a
library, a second project of A's that Ed is a member of, and the deployment's project and library beside them.
"""
from __future__ import annotations

from contextlib import ExitStack
from typing import Any
from unittest.mock import patch

import pytest
from test_project_routes_workspace import (
    ADA,
    BEA,
    ED,
    NOW,
    P_A,
    P_B,
    P_DEP,
    UNKNOWN,
    VI,
    WS_A,
    WS_B,
    World,
    _meta,
    _rows,
)
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world

import projects_handler
from shared import company_personas_routes, persona_copy, persona_copy_routes

#: test_project_routes_workspace.py's fixture, under the name this file's own ``world`` builds on.
seam_world = core_world

WS_NONE = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'
OTTO = {'sub': 'sub-otto', 'cognito:username': 'otto', 'cognito:groups': 'users'}
#: A's second project, owned by Ada, Ed an editor: a copy source for Ed in A.
P_A2 = 'proj_20261127090000_aaaa2222'
LIBRARY = 'company_personas'
LIB_A, LIB_B, LIB_DEP = f'WS#{WS_A}#PROJECT#{LIBRARY}', f'WS#{WS_B}#PROJECT#{LIBRARY}', f'PROJECT#{LIBRARY}'
PK_A, PK_A2 = f'WS#{WS_A}#PROJECT#{P_A}', f'WS#{WS_A}#PROJECT#{P_A2}'
#: A's admin promoting on the deployment's project (the deployment's library): no deployment admin, the gate's 403.
ADA_ON_THE_DEPLOYMENTS = 403


def _persona(pk: str, persona_id: str, name: str) -> dict:
    return {'pk': pk, 'sk': f'PERSONA#{persona_id}', 'persona_id': persona_id, 'name': name, 'tagline': name,
            'created_at': NOW}


@pytest.fixture
def world(seam_world: World, monkeypatch) -> World:
    """The core world (each project with persona `pe1`), a library in each scope (A's `ca`, B's `cb`, the
    deployment's `cd`), A's second project with persona `pa2`, and the deployment's project's `pd1`; the seam ON."""
    table = seam_world.table
    monkeypatch.setattr(company_personas_routes, 'projects_table', lambda: table)
    monkeypatch.setattr(persona_copy_routes, '_table', lambda: table)   # (bound at import from the library's)
    for pk, persona_id, name in ((LIB_A, 'ca', 'alder library persona'), (LIB_B, 'cb', 'bramble library persona'),
                                 (LIB_DEP, 'cd', 'deployment library persona')):
        table.put_item(Item={'pk': pk, 'sk': 'META', 'project_id': LIBRARY, 'kind': 'company_personas',
                             'name': 'Company personas', 'visibility': 'private', 'owner_sub': 'system:company',
                             'persona_count': 1, 'created_at': NOW, 'updated_at': NOW})
        table.put_item(Item=_persona(pk, persona_id, name))
    table.put_item(Item={**_meta(PK_A2, P_A2, f'WS#{WS_A}#TYPE#PROJECT', 'alderbrook second', 'sub-ada',
                                 {'sub-ed': 'editor'}), 'persona_count': 1})
    table.put_item(Item=_persona(PK_A2, 'pa2', 'alder second persona'))
    table.put_item(Item=_persona(f'PROJECT#{P_DEP}', 'pd1', 'deployment project persona'))
    return seam_world


def _personas_in(table: Any, pk: str) -> dict[str, dict]:
    return {row['persona_id']: row for row in _rows(table) if row['pk'] == pk and row['sk'].startswith('PERSONA#')}


#: Each threaded route (projects_handler.PERSONA_COPY_ROUTES) by a short id: its method, path after A's project and a
#: body valid in A.
ROUTES: dict[str, tuple[str, str, dict | None]] = {
    'promote': ('POST', '/personas/pe1/promote', None),
    'sources': ('GET', '/personas/copy-sources', None),
    'copy': ('POST', '/personas/copy', {'source': {'scope': 'company'}, 'persona_ids': ['ca']}),
}
TEMPLATES = {'promote': ('POST', '/projects/<project_id>/personas/<persona_id>/promote'),
             'sources': ('GET', '/projects/<project_id>/personas/copy-sources'),
             'copy': ('POST', '/projects/<project_id>/personas/copy')}


def test_every_threaded_copy_route_has_its_isolation_case():
    assert set(ROUTES) == set(TEMPLATES)
    assert set(TEMPLATES.values()) == projects_handler.PERSONA_COPY_ROUTES
    assert projects_handler.PERSONA_COPY_ROUTES.isdisjoint(projects_handler.NOT_YET)
    assert '3h-S3c' not in set(projects_handler.NOT_YET.values())


def _no_reads() -> ExitStack:
    """The project gate's META read and the copy's entry points answer a 500 instead (a 404 expected before any)."""
    refuse = AssertionError('read before the refusal')
    stack = ExitStack()
    for owner, name in ((projects_handler.project_gate, 'read_gate_meta'), (persona_copy, 'copy_personas'),
                        (persona_copy_routes, 'company_persona_items'), (persona_copy_routes, 'iter_query')):
        stack.enter_context(patch.object(owner, name, side_effect=refuse))
    return stack


# ── Isolation ────────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', sorted(ROUTES))
@pytest.mark.parametrize(('claims', 'ws'), [(ED, WS_B), (OTTO, WS_A), (DAN, WS_A)],
                         ids=['another-workspaces-header', 'a-non-member', 'the-deployments-admin'])
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_before_any_read(world, name, claims, ws):
    method, rest, body = ROUTES[name]
    before = _rows(world.table)
    with _no_reads():
        refused = world(method, f'/projects/{P_A}{rest}', claims, ws=ws, body=body)
        nowhere = world(method, f'/projects/{P_A}{rest}', claims, ws=WS_NONE, body=body)
    assert refused == nowhere
    assert (refused[0], refused[1].get('error')) == (404, 'Workspace not found')
    assert _rows(world.table) == before


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404(world, name):
    """B's admin, in B, addressing A's project: the 404 of a project id that exists nowhere, nothing written."""
    method, rest, body = ROUTES[name]
    before = _rows(world.table)
    refused = world(method, f'/projects/{P_A}{rest}', BEA, ws=WS_B, body=body)
    unknown = world(method, f'/projects/{UNKNOWN}{rest}', BEA, ws=WS_B, body=body)
    assert refused == unknown
    assert refused[0] == 404
    assert _rows(world.table) == before


# ── The promote ──────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_workspaces_admin_promotes_into_its_own_library_only(world):
    before_b, before_dep = _personas_in(world.table, LIB_B), _personas_in(world.table, LIB_DEP)
    status, answer = world('POST', f'/projects/{P_A}/personas/pe1/promote', ADA, ws=WS_A)
    assert status == 201
    new_id = answer['persona']['persona_id']
    library = _personas_in(world.table, LIB_A)
    assert set(library) == {'ca', new_id}
    assert (library[new_id]['name'], library[new_id]['copied_from']['project_id']) == ('alderbrook launch persona', P_A)
    assert (_personas_in(world.table, LIB_B), _personas_in(world.table, LIB_DEP)) == (before_b, before_dep)


@pytest.mark.parametrize('claims', [ED, VI], ids=['editor', 'viewer-in-the-deployments-admins'])
def test_no_one_but_the_workspaces_admin_promotes(world, claims):
    """A's editor, and Vi (A's viewer, in the deployment's ``admins``): 403, the library unchanged."""
    before = _rows(world.table)
    assert world('POST', f'/projects/{P_A}/personas/pe1/promote', claims, ws=WS_A)[0] == 403
    assert _rows(world.table) == before


# ── The sources and the copy ─────────────────────────────────────────────────────────────────────────────────────

def test_the_copy_sources_are_the_workspaces_library_and_its_callers_projects(world):
    status, answer = world('GET', f'/projects/{P_A}/personas/copy-sources', ED, ws=WS_A)
    assert status == 200
    assert [persona['name'] for persona in answer['company']] == ['alder library persona']
    assert answer['projects'] == [{'project_id': P_A2, 'name': 'alderbrook second', 'persona_count': 1}]


def test_a_copy_from_the_workspaces_library_lands_in_its_project(world):
    status, answer = world('POST', f'/projects/{P_A}/personas/copy', ED, ws=WS_A,
                           body={'source': {'scope': 'company'}, 'persona_ids': ['ca']})
    assert status == 201
    [copied] = answer['personas']
    assert _personas_in(world.table, PK_A)[copied['persona_id']]['name'] == 'alder library persona'


def test_a_copy_from_another_of_the_workspaces_projects_lands_in_the_project(world):
    status, answer = world('POST', f'/projects/{P_A}/personas/copy', ED, ws=WS_A,
                           body={'source': {'scope': 'project', 'project_id': P_A2}, 'persona_ids': ['pa2']})
    assert status == 201
    [copied] = answer['personas']
    assert _personas_in(world.table, PK_A)[copied['persona_id']]['name'] == 'alder second persona'


@pytest.mark.parametrize('foreign', ['cb', 'cd'])
def test_another_librarys_persona_is_not_copied_into_the_workspace(world, foreign):
    """B's (`cb`) and the deployment's (`cd`) library persona ids are not in A's library: nothing is copied."""
    before = _rows(world.table)
    status, answer = world('POST', f'/projects/{P_A}/personas/copy', ED, ws=WS_A,
                           body={'source': {'scope': 'company'}, 'persona_ids': [foreign]})
    assert (status, answer.get('error')) == (404, persona_copy.PERSONA_NOT_FOUND)
    assert _rows(world.table) == before


@pytest.mark.parametrize('source', [P_B, P_DEP])
def test_a_project_of_another_scope_is_no_copy_source(world, source):
    """B's project and the deployment's are the 404 of a missing project in A: nothing is copied."""
    before = _rows(world.table)
    status, answer = world('POST', f'/projects/{P_A}/personas/copy', ED, ws=WS_A,
                           body={'source': {'scope': 'project', 'project_id': source}, 'persona_ids': ['pe1']})
    assert (status, answer.get('error')) == (404, 'Project not found')
    assert _rows(world.table) == before


# ── The switch off: as before ────────────────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_the_copy_and_promote_are_the_deployments_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, answer = world('GET', f'/projects/{P_DEP}/personas/copy-sources', DAN, ws=WS_A)
    assert (status, [p['name'] for p in answer['company']]) == (200, ['deployment library persona'])
    assert world('POST', f'/projects/{P_DEP}/personas/pd1/promote', ADA, ws=WS_A)[0] == ADA_ON_THE_DEPLOYMENTS
    status, answer = world('POST', f'/projects/{P_DEP}/personas/pd1/promote', DAN, ws=WS_A)
    assert status == 201
    assert answer['persona']['persona_id'] in _personas_in(world.table, LIB_DEP)
    assert set(_personas_in(world.table, LIB_A)) == {'ca'}
    # The copy too: from the deployment's library into the deployment's project, nothing under WS#.
    workspace_rows = [row for row in _rows(world.table) if row['pk'].startswith('WS#')]
    status, answer = world('POST', f'/projects/{P_DEP}/personas/copy', DAN, ws=WS_A,
                           body={'source': {'scope': 'company'}, 'persona_ids': ['cd']})
    assert status == 201
    [copied] = answer['personas']
    assert _personas_in(world.table, f'PROJECT#{P_DEP}')[copied['persona_id']]['name'] == 'deployment library persona'
    assert [row for row in _rows(world.table) if row['pk'].startswith('WS#')] == workspace_rows
