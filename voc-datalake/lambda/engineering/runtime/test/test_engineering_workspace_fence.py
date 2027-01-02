"""The engineering writers' fence in the runtime and the start function (8.00.00, W7d; engineering/workspace_fence.py):
once a workspace is no longer active (its hard delete under way), its tick stops its live runs at once, its new work
is refused (answered, never raised, in the runtime; raised in the start function), and every other scope goes on."""
from typing import Any

import pytest

from engineering import workspace_fence
from engineering.runtime import handler
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.runs import RunStore
from engineering.runtime.test.conftest import RUN
from engineering.runtime.test.test_engineering_run_scopes import RUN_A, RUN_B, WS_A, WS_B, _listed, _start, _table
from engineering.test.run_routes import fresh_run_routes
from shared.engineering_scope import SCOPE_FIELD, use_scope

__all__ = ['fresh_run_routes']   # (the fixture, used by name)
pytestmark = pytest.mark.usefixtures('fresh_run_routes')


@pytest.fixture
def a_is_closed(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """``WS_A`` is no longer active, every other workspace is; the statuses read, in order."""
    read: list[str] = []

    def status(ws: str) -> bool:
        read.append(ws)
        return ws != WS_A
    monkeypatch.setattr(workspace_fence, 'STATUS', status)
    return read


def _status(run_id: str, scope: str) -> str:
    with use_scope(scope):
        run = RunStore(_table()).get(run_id)
    return '' if run is None else run.status


def test_the_tick_stops_a_closed_workspaces_live_run_and_ticks_the_others(wired: Any, monkeypatch):
    assert wired is not None
    _start(RUN_A, WS_A)   # (every workspace active: lambda/conftest.py)
    _start(RUN_B, WS_B)
    monkeypatch.setattr(workspace_fence, 'STATUS', lambda ws: ws != WS_A)

    handler.lambda_handler({'action': 'tick'}, None)

    assert (_status(RUN_A, WS_A), _status(RUN_B, WS_B), _status(RUN, 'default')) == ('stopped', 'active', 'active')
    assert (_listed(WS_A), _listed(WS_B)) == ([], [RUN_B])


def test_the_runtime_answers_new_work_in_a_closed_workspace_refused_and_writes_nothing(wired: Any, a_is_closed):
    assert wired is not None
    answer = handler.lambda_handler({'action': 'start_run', 'run_id': RUN_A, 'max_tasks': 5, 'goal': 'fix it',
                                     'repo': 'example/app', 'flow': 'bug-hunt', SCOPE_FIELD: WS_A}, None)

    assert (answer, _status(RUN_A, WS_A), a_is_closed) == (
        {'status': 'refused', 'code': workspace_fence.NOT_ACTIVE_CODE}, '', [WS_A])


def test_a_stop_of_a_closed_workspaces_run_still_ends_it(wired: Any, monkeypatch):
    assert wired is not None
    _start(RUN_A, WS_A)
    monkeypatch.setattr(workspace_fence, 'STATUS', lambda ws: ws != WS_A)

    handler.lambda_handler({'action': 'stop_run', 'run_id': RUN_A, 'actor': 'admin', SCOPE_FIELD: WS_A}, None)

    assert (_status(RUN_A, WS_A), set(handler.ACTIONS) >= handler.FENCE_GOES_ON) == ('stopped', True)


@pytest.mark.usefixtures('a_is_closed')
def test_the_start_function_refuses_a_start_in_a_closed_workspace(wired: Any):
    assert wired is not None
    with pytest.raises(RuntimeRefused, match='not active'):
        handler.start_handler({'action': 'start_run', 'run_id': RUN_A, SCOPE_FIELD: WS_A}, None)
    assert _status(RUN_A, WS_A) == ''


def test_the_deployments_literal_scope_is_never_fenced(a_is_closed):
    assert (workspace_fence.workspace_open('default'), a_is_closed) == (True, [])
