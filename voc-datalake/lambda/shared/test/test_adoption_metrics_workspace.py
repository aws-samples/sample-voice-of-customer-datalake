"""The leadership view for a credential inside a workspace (8.00.00, shared/adoption_metrics_routes.py
``require_adoption_reader``): a call the MCP Lambda cleared for ``insights_get_adoption`` reads the workspace's view
only while the person it acts for is that workspace's admin now; a credential of no workspace reads the deployment's,
as before."""
from __future__ import annotations

from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from shared import adoption_metrics_routes as routes
from shared.exceptions import AuthorizationError, ServiceError
from shared.project_access import ACTING_SUBJECT_CLAIM, MCP_OP_CLAIM
from shared.workspace import WorkspaceContext

WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: A token Wendy minted, acting for her; the MCP Lambda cleared this call for the view.
CLEARED = {'sub': 'mcp:tok_1', ACTING_SUBJECT_CLAIM: 'sub-wendy', 'cognito:groups': 'users',
           MCP_OP_CLAIM: routes.ADOPTION_OP}
#: The context the request resolved for her credential: capped at editor (shared/workspace.py DELEGATED_ROLE_CAP).
IN_A = WorkspaceContext(ws=WS_A, role='editor', name='A', slug='a', platform_admin=False, sub='sub-wendy')


def _event(claims: dict) -> dict:
    return {'requestContext': {'authorizer': {'claims': claims}}, 'headers': {}}


def _role(role: str | None):
    return patch.object(routes, 'current_role_by_status', return_value=role)


def test_a_cleared_token_reads_its_workspaces_view_while_its_person_is_the_admin():
    with _role('admin') as read:
        routes.require_adoption_reader(_event(CLEARED), IN_A)
    read.assert_called_once_with(WS_A, 'sub-wendy')


@pytest.mark.parametrize('role', ['editor', 'viewer', None], ids=['editor', 'viewer', 'no-longer-a-member'])
def test_a_cleared_token_whose_person_is_no_admin_there_now_is_refused(role):
    with _role(role), pytest.raises(AuthorizationError, match='insights_get_adoption'):
        routes.require_adoption_reader(_event(CLEARED), IN_A)


@pytest.mark.parametrize('op', ['agents_run', 'runs_list', None], ids=['agents-run', 'engineering', 'not-cleared'])
def test_a_call_not_cleared_for_the_view_is_refused_without_a_read(op):
    claims = {key: value for key, value in CLEARED.items() if key != MCP_OP_CLAIM}
    if op:
        claims[MCP_OP_CLAIM] = op
    with _role('admin') as read, pytest.raises(AuthorizationError):
        routes.require_adoption_reader(_event(claims), IN_A)
    read.assert_not_called()


def test_a_cleared_token_of_no_workspace_reads_the_deployments_view_as_before():
    with _role(None) as read:
        routes.require_adoption_reader(_event(CLEARED), None)
    read.assert_not_called()


def test_a_failed_role_read_is_a_service_error_not_a_pass():
    error = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'GetItem')
    with patch.object(routes, 'current_role_by_status', side_effect=error), pytest.raises(ServiceError):
        routes.require_adoption_reader(_event(CLEARED), IN_A)
