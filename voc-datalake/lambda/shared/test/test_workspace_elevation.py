"""A platform admin who is also a member acts as a member until an access needs more (shared/workspace.py,
docs/multi-workspace.md "Roles"): the ``platform_admin_entry`` audit row is written only for an access the member's
own role would not allow, at most once per 30 s cache fill; a platform admin who is not a member is audited at entry,
as before. Before, a live check saw a viewer member's reading written as 15 entry rows in 5 minutes."""
from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import project_access
from shared.exceptions import AuthorizationError, ServiceError
from shared.project_access import Caller, resolve_access
from shared.project_keys import project_pk
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace import (
    WORKSPACE_FAULT,
    MembershipCache,
    WorkspaceContext,
    can_edit,
    is_workspace_admin,
    membership_of,
    require_workspace_admin,
    resolve_workspace,
)
from shared.ws_repo import scope_of

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
PLATFORM_ADMIN = {'sub': 'sub-pat', 'cognito:groups': '[admins, platform-admins]'}
LAMBDA_ROOT = Path(__file__).resolve().parents[2]


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def _event(claims: dict) -> dict:
    return {'headers': {'X-Workspace-Id': WS}, 'requestContext': {'authorizer': {'claims': claims}}}


def _table_with(role: str | None) -> Iterator:
    with mock_aws():
        table = create_pk_sk_table('workspaces')
        table.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'name': 'Acme', 'slug': 'acme', 'status': 'active'})
        if role is not None:
            table.put_item(Item={'pk': f'WS#{WS}', 'sk': 'MEMBER#sub-pat', 'role': role})
        yield table


@pytest.fixture(params=['viewer', 'editor'])
def member_table(request: pytest.FixtureRequest) -> Iterator:
    yield from _table_with(request.param)


@pytest.fixture
def viewer_table() -> Iterator:
    yield from _table_with('viewer')


@pytest.fixture
def editor_table() -> Iterator:
    yield from _table_with('editor')


@pytest.fixture
def stranger_table() -> Iterator:
    yield from _table_with(None)


def _rows(table) -> list[dict]:
    return table.query(KeyConditionExpression='pk = :pk',
                       ExpressionAttributeValues={':pk': f'AUDIT#WS#{WS}'})['Items']


def _resolve(table, cache: MembershipCache | None = None) -> WorkspaceContext:
    return resolve_workspace(table, _event(PLATFORM_ADMIN), cache or MembershipCache(),
                             confirm_platform_admin=lambda _event: True)


# -- a member's own access writes nothing ---------------------------------------------------------------------

def test_a_member_platform_admins_requests_write_no_entry_row(member_table):
    cache = MembershipCache()
    contexts = [_resolve(member_table, cache) for _ in range(15)]
    assert {(context.role, context.platform_admin) for context in contexts} == {('admin', True)}
    assert _rows(member_table) == []


def test_an_editor_members_edit_is_their_own_and_writes_no_row(editor_table):
    assert can_edit(_resolve(editor_table)) is True
    assert _rows(editor_table) == []


def test_every_fresh_resolve_of_a_member_writes_no_row(member_table):
    for _ in range(3):
        _resolve(member_table, MembershipCache())
    assert _rows(member_table) == []


# -- a non-member's entry is the elevation -----------------------------------------------------------------------

def test_a_non_member_platform_admin_still_writes_one_row_at_entry(stranger_table):
    context = _resolve(stranger_table)
    assert (context.role, context.platform_admin) == ('admin', True)
    assert [(row['kind'], row['actor']) for row in _rows(stranger_table)] == [('platform_admin_entry', 'sub-pat')]
    is_workspace_admin(context)
    assert len(_rows(stranger_table)) == 1


# -- an access above the member's role is audited, once a request ------------------------------------------------

def test_an_admin_action_by_a_member_platform_admin_writes_one_row(member_table):
    context = _resolve(member_table)
    assert is_workspace_admin(context) is True
    require_workspace_admin(context)
    assert [(row['kind'], row['actor']) for row in _rows(member_table)] == [('platform_admin_entry', 'sub-pat')]


def test_a_viewers_edit_needs_the_elevation_and_writes_one_row(viewer_table):
    context = _resolve(viewer_table)
    assert can_edit(context) is True
    assert can_edit(context) is True
    assert len(_rows(viewer_table)) == 1


def test_elevated_requests_write_one_row_per_cache_fill_never_more(member_table):
    clock = FakeClock()
    cache = MembershipCache(ttl_seconds=30, clock=clock)
    for _ in range(20):
        assert is_workspace_admin(_resolve(member_table, cache)) is True
    assert len(_rows(member_table)) == 1
    clock.now += 30
    assert is_workspace_admin(_resolve(member_table, cache)) is True
    assert len(_rows(member_table)) == 2


def test_a_fill_that_needs_no_elevation_writes_no_row_however_long_it_lasts(member_table):
    clock = FakeClock()
    cache = MembershipCache(ttl_seconds=30, clock=clock)
    for _ in range(3):
        _resolve(member_table, cache)
        clock.now += 30
    assert _rows(member_table) == []


def _admin_check_with_a_failing_audit(context: WorkspaceContext) -> None:
    """``is_workspace_admin`` while the audit row cannot be written: the resolver's fixed fault (nothing is allowed)."""
    failure = ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'x'}}, 'PutItem')
    with patch('shared.workspace.put_new_audit_row', side_effect=failure), \
            pytest.raises(ServiceError, match=f'^{WORKSPACE_FAULT}$'):
        is_workspace_admin(context)


def test_an_elevation_whose_row_cannot_be_written_is_refused(member_table):
    _admin_check_with_a_failing_audit(_resolve(member_table))


def test_a_failed_audit_is_not_counted_the_next_check_tries_again(member_table):
    context = _resolve(member_table)
    _admin_check_with_a_failing_audit(context)
    assert _rows(member_table) == []
    assert is_workspace_admin(context) is True
    assert len(_rows(member_table)) == 1


def test_a_context_no_request_resolved_never_elevates_unaudited():
    context = WorkspaceContext(ws=WS, role='admin', name='', slug='', platform_admin=True, sub='sub-pat',
                               member_role='viewer')
    with pytest.raises(AuthorizationError):
        require_workspace_admin(context)


# -- the project gate: the member's own project access, else the elevation ------------------------------------------

def _project(context: WorkspaceContext, **extra: object) -> dict:
    return {'pk': project_pk('proj_1', workspace=scope_of(context)), 'sk': 'META', 'project_id': 'proj_1',
            'owner_sub': 'sub-owner', 'visibility': 'private', 'members': {}, **extra}


def _access(context: WorkspaceContext, **extra: object):
    caller = Caller(subject='sub-pat', is_admin=False)
    return resolve_access(_project(context, **extra), caller, workspace=scope_of(context),
                          membership=membership_of(context))


def test_a_member_platform_admin_reading_a_project_shared_with_them_writes_no_row(member_table):
    access = _access(_resolve(member_table), members={'sub-pat': {'role': 'viewer'}})
    assert access.can_view is True
    assert _rows(member_table) == []


def test_managing_a_project_through_the_admin_bypass_writes_one_row(member_table):
    access = _access(_resolve(member_table))
    assert access.can_manage is True
    assert len(_rows(member_table)) == 1


def test_the_access_a_view_shows_writes_no_row(member_table):
    context = _resolve(member_table)
    access = _access(context)
    assert access.to_dict()['can_manage'] is True
    caller = Caller(subject='sub-pat', is_admin=False)
    assert project_access.shows_admin_bypass(caller, membership_of(context)) is True
    assert _rows(member_table) == []


def test_the_admin_bypass_itself_audits_a_members_elevation_and_refuses_without_one(member_table):
    caller = Caller(subject='sub-pat', is_admin=False)
    context = _resolve(member_table)
    assert project_access.admin_bypass(caller, membership_of(context)) is True
    assert len(_rows(member_table)) == 1
    unbound = membership_of(replace(context, record_elevation=None))
    assert project_access.admin_bypass(caller, unbound) is False


def test_a_viewer_creating_a_project_is_audited_and_refused_without_an_audit(viewer_table):
    assert project_access.membership_edits(membership_of(_resolve(viewer_table))) is True
    assert len(_rows(viewer_table)) == 1
    unbound = membership_of(replace(_resolve(viewer_table, MembershipCache()), record_elevation=None))
    assert project_access.membership_edits(unbound) is False


def test_an_editor_creating_a_project_is_their_own_write(editor_table):
    assert project_access.membership_edits(membership_of(_resolve(editor_table))) is True
    assert _rows(editor_table) == []


# -- no route decides on a workspace role directly ------------------------------------------------------------------

#: ``context.role ==``, ``ws_context.role in``, ``membership.role not in`` …: any name ending in context / ctx /
#: membership. It reads comparisons only: a role copied into a variable first, or read through getattr, is not seen
#: (none today; a type-level split, the role behind a helper only, would close that, a follow-up).
_DIRECT = re.compile(r'\b\w*(context|ctx|membership)\.role\s*(==|!=|\bin\b|\bnot in\b)')
_HELPERS = {'shared/workspace.py', 'shared/project_access.py'}
#: The engineering agents' harness: its ``ctx.role`` is an agent's playbook role, never a workspace's.
_OTHER_ROLES = ('engineering/runtime/harness/',)


def test_no_route_compares_a_workspace_role_but_through_the_helpers():
    """A route that read ``context.role`` itself would grant a member platform admin the elevated role with no audit
    row: every decision goes through ``is_workspace_admin`` / ``can_edit`` / ``ProjectAccess.allows``."""
    found = []
    for path in sorted(LAMBDA_ROOT.rglob('*.py')):
        relative = path.relative_to(LAMBDA_ROOT).as_posix()
        if relative in _HELPERS or relative.startswith(_OTHER_ROLES) or '/test' in f'/{relative}' \
                or relative.startswith('test_'):
            continue
        source = path.read_text(encoding='utf-8')
        ast.parse(source)  # (a file that does not parse fails here, not silently)
        found.extend(f'{relative}:{n}' for n, line in enumerate(source.splitlines(), 1) if _DIRECT.search(line))
    assert found == []
