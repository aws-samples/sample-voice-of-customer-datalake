"""shared.project_gate: request -> caller, META read, and the 404/403 decision.

The policy (who holds which role) is pinned in test_project_access.py; this
pins the gate's own contract: fail closed on a missing subject, never answer
"missing" or "allowed" on a failed read, and refuse with the HTTP contract's
404 (no view) / 403 (view but not the level).
"""
from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from shared import project_access, project_gate
from shared.exceptions import AuthorizationError, NotFoundError, ServiceError
from shared.project_access import Caller

OWNER = 'owner-sub'


def _event(claims):
    return {'requestContext': {'authorizer': {'claims': claims}}}


def _meta(**extra):
    return {
        'pk': 'PROJECT#p1', 'sk': 'META', 'status': 'active', 'visibility': 'private',
        'owner_sub': OWNER, 'members': {'viewer-sub': {'role': 'viewer'}}, **extra,
    }


class TestCallerFromEvent:
    def test_a_plain_user(self):
        caller = project_gate.caller_from_event(_event({'sub': 'u1'}))

        assert caller.subject == 'u1'
        assert not caller.is_admin
        assert not caller.delegated

    def test_admins_group(self):
        caller = project_gate.caller_from_event(_event({'sub': 'u1', 'cognito:groups': '[admins]'}))

        assert caller.is_admin

    def test_a_delegated_token_acts_as_its_minter_and_is_never_admin(self):
        caller = project_gate.caller_from_event(_event({
            'sub': 'mcp:tok', 'cognito:groups': 'admins',
            project_access.ACTING_SUBJECT_CLAIM: OWNER,
        }))

        assert caller.subject == OWNER
        assert caller.delegated
        assert not caller.is_admin

    @pytest.mark.parametrize('event', [
        {}, {'requestContext': None}, _event({}), _event({'sub': '   '}), _event('x'),
    ])
    def test_fails_closed_without_a_subject(self, event):
        with pytest.raises(AuthorizationError, match='Caller identity could not be determined'):
            project_gate.caller_from_event(event)


class TestReadGateMeta:
    def test_reads_the_shared_projection(self):
        table = MagicMock()
        table.get_item.return_value = {'Item': _meta()}

        assert project_gate.read_gate_meta(table, 'p1', workspace=None) == _meta()
        kwargs = table.get_item.call_args.kwargs
        assert kwargs['Key'] == {'pk': 'PROJECT#p1', 'sk': 'META'}
        assert kwargs['ConsistentRead'] is True

    @pytest.mark.parametrize('response', [{}, {'Item': None}, {'Item': 'x'}, None])
    def test_absent_or_malformed_is_none(self, response):
        table = MagicMock()
        table.get_item.return_value = response

        assert project_gate.read_gate_meta(table, 'p1', workspace=None) is None

    @pytest.mark.parametrize('error', [
        ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException',
                               'Message': 'slow down'}}, 'GetItem'),
        EndpointConnectionError(endpoint_url='https://dynamodb.us-east-1.amazonaws.com'),
    ])
    def test_a_failed_read_is_a_service_error_not_a_decision(self, error):
        table = MagicMock()
        table.get_item.side_effect = error

        with pytest.raises(ServiceError, match='Could not verify project access') as raised:
            project_gate.read_gate_meta(table, 'p1', workspace=None)
        assert raised.value.__cause__ is error

    def test_other_exceptions_propagate_unchanged(self):
        table = MagicMock()
        table.get_item.side_effect = RuntimeError('bug')

        with pytest.raises(RuntimeError):
            project_gate.read_gate_meta(table, 'p1', workspace=None)

    def test_the_company_persona_library_reads_as_missing_without_a_read(self):
        table = MagicMock()
        table.get_item.return_value = {'Item': _meta()}

        assert project_gate.read_gate_meta(table, 'company_personas', workspace=None) is None
        table.get_item.assert_not_called()


class TestRequireProjectLevel:
    def test_an_admin_is_decided_without_roles_but_reads_meta_once_for_its_existence(self):
        """Since 7.198.00 a deployment admin's project must exist: its META is read once, and its roles never
        decide the answer."""
        read = MagicMock(return_value={'pk': 'PROJECT#p1', 'sk': 'META', 'visibility': 'private', 'members': {}})

        access = project_gate.require_project_level(
            read, Caller(subject='a', is_admin=True), project_access.LEVEL_MANAGE, workspace=None, membership=None,
        )

        assert access.role == project_access.ROLE_ADMIN
        read.assert_called_once_with()

    @pytest.mark.parametrize('meta', [None, {'pk': 'PROJECT#p1', 'sk': 'META', 'status': 'deleted'},
                                      {'pk': 'PROJECT#p1', 'sk': 'META', 'deletion_started_at': 'x',
                                       'status': 'deleting'}],
                             ids=['missing', 'deleted', 'being-deleted'])
    def test_an_admins_missing_or_deleted_project_is_the_projects_404(self, meta):
        with pytest.raises(NotFoundError):
            project_gate.require_project_level(lambda: meta, Caller(subject='a', is_admin=True),
                                               project_access.LEVEL_VIEW, workspace=None, membership=None)

    def test_a_clean_up_route_keeps_the_admins_pass_without_a_read(self):
        read = MagicMock(return_value=None)
        access = project_gate.require_project_level(read, Caller(subject='a', is_admin=True),
                                                    project_access.LEVEL_EDIT, workspace=None, membership=None,
                                                    for_cleanup=True)
        assert access.role == project_access.ROLE_ADMIN
        read.assert_not_called()

    @pytest.mark.parametrize('status', ['deleting', 'deleted'])
    def test_the_projects_own_delete_reaches_a_stopped_or_a_finished_delete(self, status):
        """7.199.00: a finished one too, whose retry writes only its lost audit row (api/projects.py)."""
        tombstone = {'pk': 'PROJECT#p1', 'sk': 'META', 'deletion_started_at': 'x', 'status': status}
        admin = Caller(subject='a', is_admin=True)
        try:
            answer: object = project_gate.require_project_level(
                lambda: tombstone, admin, project_access.LEVEL_MANAGE, workspace=None, membership=None,
                reach_a_stopped_delete=True).role
        except NotFoundError as refused:
            answer = refused
        assert answer == project_access.ROLE_ADMIN

    @pytest.mark.parametrize('level', [project_access.LEVEL_VIEW, project_access.LEVEL_EDIT,
                                       project_access.LEVEL_MANAGE])
    def test_a_finished_delete_is_the_404_for_an_admin_on_every_other_caller(self, level):
        """The reach is the project's own DELETE alone: the ballots, the library's links and a pin call without it."""
        finished = {'pk': 'PROJECT#p1', 'sk': 'META', 'deletion_started_at': 'x', 'status': 'deleted'}
        with pytest.raises(NotFoundError):
            project_gate.require_project_level(lambda: finished, Caller(subject='a', is_admin=True), level,
                                               workspace=None, membership=None)

    def test_the_owners_delete_never_reaches_a_finished_delete(self):
        """Only a deployment admin's: the owner's DELETE of their finished project is the 404, the reach given or not."""
        finished = {**_meta(), 'deletion_started_at': 'x', 'status': 'deleted'}
        with pytest.raises(NotFoundError):
            project_gate.require_project_level(lambda: finished, Caller(subject=OWNER), project_access.LEVEL_MANAGE,
                                               workspace=None, membership=None, reach_a_stopped_delete=True)

    def test_the_projects_own_delete_of_a_missing_project_is_the_404(self):
        with pytest.raises(NotFoundError):
            project_gate.require_project_level(lambda: None, Caller(subject='a', is_admin=True),
                                               project_access.LEVEL_MANAGE, workspace=None, membership=None,
                                               reach_a_stopped_delete=True)

    def test_owner_may_manage(self):
        access = project_gate.require_project_level(
            _meta, Caller(subject=OWNER), project_access.LEVEL_MANAGE, workspace=None, membership=None,
        )

        assert access.role == project_access.ROLE_OWNER

    @pytest.mark.parametrize('meta', [None, {}, _meta(status='deleted')])
    def test_missing_or_tombstoned_is_404(self, meta):
        with pytest.raises(NotFoundError, match='Project not found'):
            project_gate.require_project_level(
                lambda: meta, Caller(subject=OWNER), project_access.LEVEL_VIEW, workspace=None, membership=None,
            )

    def test_the_missing_message_is_configurable(self):
        with pytest.raises(NotFoundError, match='Board not found'):
            project_gate.require_project_level(
                lambda: None, Caller(subject=OWNER), project_access.LEVEL_VIEW,
                missing_message='Board not found', workspace=None, membership=None,
            )


@pytest.mark.parametrize(('stored', 'refused'), [
    ({'pk': 'PROJECT#' + 'p' * 26, 'sk': 'META', 'visibility': 'private'}, False),
    ({'pk': 'PROJECT#' + 'p' * 26, 'sk': 'META', 'status': 'deleted'}, True),
    (None, True),
], ids=['live', 'deleted', 'missing'])
def test_an_admins_pin_reads_its_project_once_and_never_names_a_deleted_one(monkeypatch, stored, refused):
    """An MCP credential's pin, for a deployment admin: the gate's one META read decides it (since 7.198.00 a
    deleted project is refused too, not only a missing one), and nothing reads it a second time."""
    read = MagicMock(return_value=stored)
    monkeypatch.setattr(project_gate, 'read_gate_meta', read)
    admin = Caller(subject='a', is_admin=True)
    if refused:
        with pytest.raises(NotFoundError):
            project_gate.require_viewable_pin(object(), 'p' * 26, admin, workspace=None, membership=None)
    else:
        assert project_gate.require_viewable_pin(object(), 'p' * 26, admin, workspace=None, membership=None) == 'p' * 26
    assert read.call_count == 1


# ── A stopped delete in a workspace (3h-S4 part 2) ────────────────────────────────────────────────────────────

WS_ID = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
EDITOR = 'editor-sub'
STRANGER = 'stranger-sub'


def _stopped(status: str = 'deleting', scope: bool = True) -> dict:
    """A META whose delete began (its fence) and stopped: the workspace's, or with ``scope`` False the deployment's."""
    pk = f'WS#{WS_ID}#PROJECT#p1' if scope else 'PROJECT#p1'
    return {'pk': pk, 'sk': 'META', 'status': status, 'deletion_started_at': '2026-12-04T10:00:00+00:00',
            'visibility': 'private', 'owner_sub': OWNER, 'members': {EDITOR: {'role': 'editor'}}}


def _resume(meta: dict, subject: str, role: str, *, reach: bool = True, **elevation: Any):
    """The project delete's gate (``manage``, ``reach_a_stopped_delete``) in workspace ``WS_ID`` for ``subject``."""
    from shared.project_access import WorkspaceMembership
    from shared.ws_repo import WorkspaceScope

    scope = WorkspaceScope(WS_ID)
    return project_gate.require_project_level(
        lambda: meta, Caller(subject=subject), project_access.LEVEL_MANAGE, workspace=scope,
        membership=WorkspaceMembership(scope=scope, subject=subject, role=role, **elevation),
        reach_a_stopped_delete=reach)


def test_a_deployment_owner_never_reaches_a_stopped_deployment_delete():
    """Only the deployment's admins reach a stopped deployment delete (7.198.00), unchanged: its owner is refused."""
    with pytest.raises(NotFoundError):
        project_gate.require_project_level(lambda: _stopped(scope=False), Caller(subject=OWNER),
                                           project_access.LEVEL_MANAGE, workspace=None, membership=None,
                                           reach_a_stopped_delete=True)


def test_a_stopped_workspace_delete_is_a_404_to_a_route_that_does_not_reach_it():
    with pytest.raises(NotFoundError):
        _resume(_stopped(), OWNER, 'editor', reach=False)


@pytest.mark.parametrize(('subject', 'role', 'expected'), [
    (OWNER, 'editor', project_access.ROLE_OWNER), (STRANGER, 'admin', project_access.ROLE_ADMIN)],
    ids=['owner', 'workspace-admin'])
def test_the_owner_or_the_workspaces_admin_resumes_a_stopped_workspace_delete(subject, role, expected):
    assert _resume(_stopped(), subject, role).role == expected


def test_a_member_below_manage_gets_the_tombstones_404_not_a_403():
    with pytest.raises(NotFoundError, match=r'^Project not found$'):
        _resume(_stopped(), EDITOR, 'editor')


def test_a_finished_workspace_delete_stays_a_404_for_its_admin():
    with pytest.raises(NotFoundError):
        _resume(_stopped('deleted'), STRANGER, 'admin')


def test_an_elevated_platform_admins_resume_records_the_elevation():
    """A platform admin who is A's editor and entered as admin: the resume needs the elevation, which is audited."""
    record = MagicMock()
    access = _resume(_stopped(), STRANGER, 'admin', member_role='editor', record_elevation=record)
    assert access.role == project_access.ROLE_ADMIN
    # (The gate's view check and its manage check each need the elevation, so each asks for its audit.)
    assert record.call_count == 2


# ── A clean-up route in a workspace (8.00.00 review, auth-05) ─────────────────────────────────────────────────────

def _cleanup(subject: str, role: str, **elevation: Any):
    """The board's row delete of a deleted project (``edit``, ``for_cleanup``) in ``WS_ID``; META must not be read."""
    from shared.project_access import WorkspaceMembership
    from shared.ws_repo import WorkspaceScope

    scope = WorkspaceScope(WS_ID)
    read = MagicMock(return_value=_stopped('deleted'))
    access = project_gate.require_project_level(
        read, Caller(subject=subject), project_access.LEVEL_EDIT, workspace=scope,
        membership=WorkspaceMembership(scope=scope, subject=subject, role=role, **elevation), for_cleanup=True)
    return access, read


def test_a_workspaces_admin_tidies_a_deleted_projects_row_without_a_read():
    access, read = _cleanup(STRANGER, 'admin')
    assert (access.role, read.called) == (project_access.ROLE_ADMIN, False)


def test_an_elevated_platform_admins_clean_up_records_the_elevation():
    record = MagicMock()
    access, _ = _cleanup(STRANGER, 'admin', member_role='editor', record_elevation=record)
    assert (access.role, record.call_count) == (project_access.ROLE_ADMIN, 1)


def test_a_clean_up_route_is_still_the_404_for_a_workspace_editor():
    with pytest.raises(NotFoundError):
        _cleanup(EDITOR, 'editor')
