"""Category access inside a workspace (3h's category_access family; the owner's 2026-12-07 choice (a),
docs/multi-workspace.md "Category access per workspace"): a workspace's restriction rows are its own,
``WS#{ws}#CATEGORY_ACCESS`` / ``USER#{sub}``, and a workspace never reads the deployment's. So a person the deployment
restricts is not restricted in a workspace until that workspace's admins restrict them; a row of A never applies in
B; and a request that names no workspace reads the deployment's row as before. Against moto."""
from __future__ import annotations

import pytest
from moto import mock_aws

from shared import category_access as ca
from shared import category_gate
from shared.api import clear_categories_cache
from shared.project_access import Caller
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
SUB = 'sub-ren'


@pytest.fixture
def table():
    clear_categories_cache()
    with mock_aws():
        yield create_pk_sk_table('aggregates')
    clear_categories_cache()


def _restrict(table, categories, *, workspace=None):
    table.put_item(Item={**ca.access_key(SUB, workspace=workspace), 'categories': categories})


def _scope(table, workspace):
    return category_gate.scope_for_caller(Caller(subject=SUB), table, workspace=workspace)


def test_a_workspaces_row_is_its_own_partition():
    assert ca.access_key(SUB) == {'pk': 'CATEGORY_ACCESS', 'sk': 'USER#sub-ren'}
    assert ca.access_key(SUB, workspace=A) == {'pk': f'WS#{A.ws}#CATEGORY_ACCESS', 'sk': 'USER#sub-ren'}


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
