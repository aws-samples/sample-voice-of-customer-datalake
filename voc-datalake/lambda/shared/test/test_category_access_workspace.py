"""Category access inside a workspace (3h's category_access family; the owner's 2026-12-07 choice (a),
docs/multi-workspace.md "Category access per workspace"): a workspace's restriction rows are its own,
``WS#{ws}#CATEGORY_ACCESS`` / ``USER#{sub}``, and a workspace never reads the deployment's. So a person the deployment
restricts is not restricted in a workspace until that workspace's admins restrict them; a row of A never applies in
B; and a request that names no workspace reads the deployment's row as before. Against moto."""
from __future__ import annotations

from typing import Any

import pytest

from shared import category_access as ca
from shared import category_gate
from shared.api import clear_categories_cache
from shared.project_access import Caller
from shared.test.moto_tables import moto_pk_sk_table
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
SUB = 'sub-ren'


@pytest.fixture
def table():
    clear_categories_cache()
    yield from moto_pk_sk_table('aggregates')
    clear_categories_cache()


def _restrict(table, categories, *, workspace=None):
    table.put_item(Item={**ca.access_key(SUB, workspace=workspace), 'categories': categories})


def _scope(table, workspace):
    return category_gate.scope_for_caller(Caller(subject=SUB), table, workspace=workspace, workspace_admin=False)


def test_a_workspaces_row_is_its_own_partition():
    assert ca.access_key(SUB, workspace=None) == {'pk': 'CATEGORY_ACCESS', 'sk': 'USER#sub-ren'}
    assert ca.access_key(SUB, workspace=A) == {'pk': f'WS#{A.ws}#CATEGORY_ACCESS', 'sk': 'USER#sub-ren'}


def test_a_key_names_its_scope_or_is_refused():
    """8.00.00 review (auth-10): ``workspace`` has no default, so a caller that forgets it fails instead of reading or
    writing the deployment's row (D8); the same for a document's board requests (auth-09)."""
    from shared import feature_request_context as frc

    nothing: dict[str, Any] = {}   # (no keyword at all, without a type checker's suppression)
    with pytest.raises(TypeError, match='workspace'):
        ca.access_key(SUB, **nothing)
    with pytest.raises(TypeError, match='workspace'):
        frc.document_context({}, **nothing)


def test_the_deployments_restriction_does_not_reach_a_workspace(table):
    """The twin row: the deployment restricts the person to one category, A has no row for them: in A they see
    every category (choice (a)), while a request naming no workspace still sees the deployment's restriction."""
    _restrict(table, ['billing'])
    assert _scope(table, A) == ca.UNRESTRICTED
    deployment = _scope(table, None)
    assert (deployment.categories_all, deployment.categories) == (False, frozenset({'billing'}))


def test_a_workspaces_row_applies_there_and_never_in_another(table):
    _restrict(table, ['delivery'], workspace=A)
    in_a = _scope(table, A)
    assert (in_a.categories_all, in_a.categories) == (False, frozenset({'delivery'}))
    assert _scope(table, B) == ca.UNRESTRICTED
    assert _scope(table, None) == ca.UNRESTRICTED  # nor on the deployment's rows


def _context(workspace, role):
    """A membership a request resolved: ``role`` in ``workspace``, the member's own (no platform-admin entry)."""
    from shared.workspace import WorkspaceContext

    return WorkspaceContext(ws=workspace.ws, role=role, name='Team', slug='team', platform_admin=False, sub=SUB,
                            member_role=role)


def test_the_deployments_admins_group_grants_nothing_inside_a_workspace(table):
    """W7e (tenet 6): a deployment ``admins`` member whom A's admins restrict sees only A's grant inside A, while
    deployment-wide (no workspace) the group still sees every category, and B (no row) restricts nothing."""
    _restrict(table, ['delivery'], workspace=A)
    admin = Caller(subject=SUB, is_admin=True)
    in_a = category_gate.scope_in(admin, table, _context(A, 'viewer'))
    assert (in_a.categories_all, in_a.categories) == (False, frozenset({'delivery'}))
    assert category_gate.scope_in(admin, table, _context(B, 'viewer')) == ca.UNRESTRICTED
    assert category_gate.scope_in(admin, table, None) == ca.UNRESTRICTED


def test_a_workspaces_admin_sees_every_category_there_and_only_there(table):
    """The workspace's admin role decides inside it: A's admin sees everything in A whatever A's row says, without
    reading it; the same person is held to B's row as B's editor, and to the deployment's row outside a workspace."""
    _restrict(table, ['delivery'], workspace=A)
    _restrict(table, ['billing'], workspace=B)
    _restrict(table, ['returns'])
    person = Caller(subject=SUB)
    assert category_gate.scope_in(person, table, _context(A, 'admin')) == ca.UNRESTRICTED
    in_b = category_gate.scope_in(person, table, _context(B, 'editor'))
    assert (in_b.categories_all, in_b.categories) == (False, frozenset({'billing'}))
    deployment = category_gate.scope_in(person, table, None)
    assert (deployment.categories_all, deployment.categories) == (False, frozenset({'returns'}))


def test_a_delegated_caller_acts_as_its_persons_row_even_for_a_workspace_admin(table):
    """An MCP credential, an agent or a plan step never sees everything: it reads its person's row in the workspace."""
    _restrict(table, ['delivery'], workspace=A)
    delegated = Caller(subject=SUB, is_admin=True, delegated=True)
    in_a = category_gate.scope_in(delegated, table, _context(A, 'admin'))
    assert (in_a.categories_all, in_a.categories) == (False, frozenset({'delivery'}))


def test_a_worker_names_the_role_it_read(table):
    """``scope_for_caller`` (a worker's: the brief) takes the role as read; outside a workspace it is ignored."""
    _restrict(table, ['delivery'], workspace=A)
    _restrict(table, ['returns'])
    person = Caller(subject=SUB)
    assert category_gate.scope_for_caller(person, table, workspace=A, workspace_admin=True) == ca.UNRESTRICTED
    assert category_gate.scope_for_caller(person, table, workspace=A, workspace_admin=False).categories == \
        frozenset({'delivery'})
    assert category_gate.scope_for_caller(person, table, workspace=None, workspace_admin=True).categories == \
        frozenset({'returns'})


def test_outside_a_workspace_the_deployments_admin_sees_every_category_whatever_their_own_row(table):
    """The resolved problems' former admin shortcut (settings_handler.py ``_resolved_in_scope``) now lives here alone:
    a deployment ``admins`` member acting as themselves sees every category on the deployment's rows even when a
    deployment access row restricts them, while the same person through a delegated credential gets the row."""
    _restrict(table, ['billing'])
    assert category_gate.scope_in(Caller(subject=SUB, is_admin=True), table, None) == ca.UNRESTRICTED
    delegated = category_gate.scope_in(Caller(subject=SUB, is_admin=True, delegated=True), table, None)
    assert (delegated.categories_all, delegated.categories) == (False, frozenset({'billing'}))
