"""shared/agent_runs_scope.py: an agent's run is the deployment's, or any workspace's (W1, 7.617.00: a workspace's
product agents run in it, docs/multi-workspace.md 3g3-r); ``runs_in``, the engineering agents' and the plan's wait,
stays the engineering scope's own workspace (default's id, once ``-c engineeringWorkspace`` names it) until W3 and W4."""
from __future__ import annotations

from unittest.mock import patch

import pytest

from shared import agent_runs_scope
from shared.ws_repo import WorkspaceScope

SCOPE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
OTHER_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB'


def test_the_deployments_run_is_allowed_whatever_the_setting():
    assert agent_runs_scope.run_scope(None) is None
    with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', SCOPE_ID):
        assert agent_runs_scope.run_scope(None) is None


@pytest.mark.parametrize('setting', [agent_runs_scope.DEPLOYMENT_SCOPE, SCOPE_ID], ids=['no-setting', 'setting'])
def test_a_run_is_in_its_own_workspace_whichever_workspace_it_is(setting):
    """W1: a workspace's product agents run in its own keys, whatever the engineering scope is; the run's scope is the
    one its event names, never another."""
    with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', setting):
        for ws in (SCOPE_ID, OTHER_ID):
            assert agent_runs_scope.run_scope(WorkspaceScope(ws)) == WorkspaceScope(ws)


def test_without_the_setting_no_workspace_is_the_engineering_agents_or_a_plans_wait():
    """``runs_in`` (the engineering agents' scope, and the plan's ``agent_run`` wait until W3): ``default`` is no
    workspace's id, so no workspace, as before."""
    for ws in (SCOPE_ID, OTHER_ID):
        assert agent_runs_scope.runs_in(WorkspaceScope(ws)) is False


def test_with_the_setting_only_the_scopes_own_workspace_is_the_engineering_agents():
    with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', SCOPE_ID):
        assert agent_runs_scope.runs_in(WorkspaceScope(SCOPE_ID)) is True
        assert agent_runs_scope.runs_in(WorkspaceScope(OTHER_ID)) is False
