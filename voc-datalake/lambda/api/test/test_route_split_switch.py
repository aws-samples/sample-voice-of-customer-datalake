"""The route split, slice B (7.567.00), as it stands since 8.00.00 (the shared stores split per workspace on every
deployment):

* ``GET /me/workspaces/current`` (api/workspaces_handler.py) no longer says whether a workspace shares the
  deployment's stores (``deployment_shared`` is gone): in every workspace, default or another, the projects' switch on
  or off, before the move into default, after it and when the move cannot be told; the move is never read for it (the
  sharing rule and its refusal are gone);
* the projects seam's backstop with the switch on (a governed write that resolved to no workspace): after the move the
  409 ``workspace_required``, not ``moved_into_default``'s "once projects are switched on".
"""
from __future__ import annotations

from unittest.mock import patch

import pytest
import test_workspaces_handler as workspaces_tests
from botocore.exceptions import ClientError
from test_workspaces_handler import ANA, DEFAULT_WS, OTHER_WS, _get

from shared import deployment_freeze, project_request_scope
from shared.deployment_freeze import (
    MOVED_INTO_DEFAULT_CODE,
    PROJECTS_MOVED_MESSAGE,
    WORKSPACE_REQUIRED_CODE,
    WORKSPACE_REQUIRED_MESSAGE,
    MovedIntoDefault,
    WorkspaceRequired,
)
from shared.project_request_scope import DEPLOYMENT, project_scope
from shared.test import freeze_fixtures

freeze = freeze_fixtures.freeze
table = workspaces_tests.table   # the workspaces API's moto table, taken by name
with_default = workspaces_tests.with_default
#: The workspace the mark names: default's (test_workspaces_handler.py's ``with_default``).
MARKED = DEFAULT_WS
#: Another workspace a request names.
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
UNREADABLE = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
MOVE_IDS = ['moved', 'not-moved', 'unreadable']


def _current(table, lambda_context, ws: str, *, resolve: bool) -> dict:
    with patch.object(project_request_scope, 'RESOLVE', resolve):
        status, body = _get(table, lambda_context, '/me/workspaces/current', ANA, {'x-workspace-id': ws})
    assert status == 200, body
    return body['workspace']


@pytest.mark.parametrize('resolve', [True, False], ids=['switch-on', 'switch-off'])
@pytest.mark.parametrize('ws', [DEFAULT_WS, OTHER_WS], ids=['default', 'another'])
@pytest.mark.parametrize('mark', [MARKED, None, UNREADABLE], ids=MOVE_IDS)
def test_no_workspace_shares_the_deployments_stores_and_the_move_is_not_read(with_default, lambda_context, freeze,
                                                                             mark, ws, resolve):
    reads = freeze(False, mark=mark)
    assert 'deployment_shared' not in _current(with_default, lambda_context, ws, resolve=resolve)
    assert reads.count == 0


def _seam_scope(resolve: bool) -> object:
    """A governed write that named a workspace (the middleware's mark) reaching the seam with no workspace resolved:
    with the switch off, always the deployment's; with it on, a backstop (the resolver answers none). Its scope, or
    the seam's refusal raised."""
    with patch.object(project_request_scope, 'RESOLVE', resolve), \
            patch.object(project_request_scope, 'request_workspace', return_value=None), \
            deployment_freeze.deployment_write_pending():
        return project_scope({'headers': {'X-Workspace-Id': WS}}, fresh=True)


@pytest.mark.parametrize(('resolve', 'refusal', 'code', 'message'), [
    (True, WorkspaceRequired, WORKSPACE_REQUIRED_CODE, WORKSPACE_REQUIRED_MESSAGE),
    (False, MovedIntoDefault, MOVED_INTO_DEFAULT_CODE, PROJECTS_MOVED_MESSAGE),
], ids=['switch-on', 'switch-off'])
def test_after_the_move_the_seams_refusal_says_what_helps(freeze, resolve, refusal, code, message):
    freeze(False, mark=MARKED)
    with pytest.raises(refusal) as raised:
        _seam_scope(resolve)
    assert (raised.value.code, raised.value.message) == (code, message)


@pytest.mark.parametrize('resolve', [True, False], ids=['switch-on', 'switch-off'])
def test_before_the_move_the_seams_backstop_lets_the_write_through(freeze, resolve):
    """Before the move (no freeze, no mark) the write goes on in the deployment's scope, the switch on or off: a
    refusal is this test's failure, said here, never a crash before its assert."""
    freeze(False, mark=None)
    try:
        scope = _seam_scope(resolve)
    except (WorkspaceRequired, MovedIntoDefault, deployment_freeze.DeploymentMoving) as refused:
        pytest.fail(f'the seam refused a write before the move: {refused.code}')
    else:
        assert scope == DEPLOYMENT


def test_with_the_switch_on_a_mark_that_cannot_be_read_is_the_retryable_503(freeze):
    freeze(False, mark=UNREADABLE)
    with pytest.raises(deployment_freeze.DeploymentMoving):
        _seam_scope(True)
