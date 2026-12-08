"""shared/agent_runs_scope.py (3g3-r2a): an agent's run is the deployment's, or the engineering scope's own workspace's
(default's id, once ``-c engineeringWorkspace`` names it); any other workspace is refused, as every one was before."""
from __future__ import annotations

from unittest.mock import patch

import pytest

from shared import agent_runs_scope
from shared.project_keys import NotPerWorkspaceError
from shared.ws_repo import WorkspaceScope

SCOPE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
OTHER_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB'


def test_the_deployments_run_is_allowed_whatever_the_setting():
    assert agent_runs_scope.run_scope(None) is None
    with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', SCOPE_ID):
        assert agent_runs_scope.run_scope(None) is None


def test_without_the_setting_every_workspace_is_refused_as_before():
    """The scope ``default`` is no workspace's id: nothing changes on a deployment that isn't migrating."""
    for ws in (SCOPE_ID, OTHER_ID):
        with pytest.raises(NotPerWorkspaceError, match='Agent runs is not per workspace yet'):
            agent_runs_scope.run_scope(WorkspaceScope(ws))
        assert agent_runs_scope.runs_in(WorkspaceScope(ws)) is False


def test_with_the_setting_only_the_scopes_own_workspace_is_allowed():
    with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', SCOPE_ID):
        assert agent_runs_scope.run_scope(WorkspaceScope(SCOPE_ID)) == WorkspaceScope(SCOPE_ID)
        assert agent_runs_scope.runs_in(WorkspaceScope(SCOPE_ID)) is True
        with pytest.raises(NotPerWorkspaceError, match='Agent runs is not per workspace yet'):
            agent_runs_scope.run_scope(WorkspaceScope(OTHER_ID))
        assert agent_runs_scope.runs_in(WorkspaceScope(OTHER_ID)) is False
