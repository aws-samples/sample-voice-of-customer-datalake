"""Check installation moves an old workspace App's hook (8.00.00, G219): an App made in a workspace before 8.00.00 has
its hook on the deployment's address, where its deliveries are refused, and the operator had to edit the URL on
GitHub by hand. Now a check in the workspace asks the token function to move it (``move_hook``), and a move is recorded
on the App's row with its audit row."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from moto import mock_aws

from engineering.connectors.connections import Actor, ConnectionRefused
from engineering.connectors.github_apps import APP_ROW_PREFIX
from engineering.connectors.test.connections_aws import connections_aws
from engineering.connectors.test.test_github_apps import (
    ADMIN,
    APP_ID,
    HOOK,
    TABLE,
    WS,
    Env,
    FakeTokens,
    created,
    installed,
)
from shared.engineering_scope import ENGINEERING_SCOPE, use_scope

WORKSPACE_HOOK = f'{HOOK}/{WS}'


@dataclass
class HookTokens(FakeTokens):
    """The token function, answering ``move_hook`` with *moved* (or raising *hook_error*)."""

    moved: bool = True
    hook_error: ConnectionRefused | None = None

    def __call__(self, request: dict[str, Any]) -> dict[str, Any]:
        if request.get('action') != 'move_hook':
            return super().__call__(request)
        self.calls.append(request)
        if self.hook_error is not None:
            raise self.hook_error
        return {'moved': self.moved}


@pytest.fixture
def hooks() -> HookTokens:
    return HookTokens()


@pytest.fixture
def env(hooks: HookTokens) -> Iterator[Env]:
    with mock_aws():
        made = Env(*connections_aws(TABLE))
        made.tokens = hooks
        yield made


def hook_requests(hooks: HookTokens) -> list[dict[str, Any]]:
    return [call for call in hooks.calls if call.get('action') == 'move_hook']


def made_in(env: Env, scope: str) -> None:
    with use_scope(scope):
        installed(env, created(env))


def checked_in(env: Env, scope: str, *, actor: Actor | None = ADMIN, times: int = 1) -> dict[str, Any]:
    with use_scope(scope):
        answers = [env.apps().check(APP_ID, actor) for _ in range(times)]
    return answers[-1]


def test_a_check_in_the_workspace_moves_the_hook_and_records_it(env: Env, hooks: HookTokens) -> None:
    made_in(env, WS)
    checked_in(env, WS)
    [app] = [row for row in env.rows() if row.get('sk') == f'{APP_ROW_PREFIX}{APP_ID}']
    [audit] = [row for row in env.rows() if row.get('action') == 'github_app_hook_moved']
    assert (hook_requests(hooks), app['hook_url'], audit['changes']) == (
        [{'action': 'move_hook', 'app_id': APP_ID, 'url': WORKSPACE_HOOK}], WORKSPACE_HOOK,
        {'hook_url': WORKSPACE_HOOK})


def test_once_recorded_a_check_asks_no_more(env: Env, hooks: HookTokens) -> None:
    made_in(env, WS)
    checked_in(env, WS, times=2)
    assert len(hook_requests(hooks)) == 1


def test_a_hook_already_there_records_nothing(env: Env, hooks: HookTokens) -> None:
    made_in(env, WS)
    hooks.moved = False
    checked_in(env, WS)
    assert (len(hook_requests(hooks)), [row for row in env.rows() if row.get('action') == 'github_app_hook_moved']) == (
        1, [])


def test_a_refused_move_leaves_the_check_as_it_was(env: Env, hooks: HookTokens) -> None:
    made_in(env, WS)
    hooks.hook_error = ConnectionRefused('unavailable', 'GitHub could not be read for the App: try again')
    assert (checked_in(env, WS)['missing'], len(hook_requests(hooks))) == ([], 1)


def test_the_deployments_own_app_asks_nothing(env: Env, hooks: HookTokens) -> None:
    made_in(env, ENGINEERING_SCOPE)
    checked_in(env, ENGINEERING_SCOPE)
    assert hook_requests(hooks) == []


def test_a_check_without_its_administrator_asks_nothing(env: Env, hooks: HookTokens) -> None:
    made_in(env, WS)
    checked_in(env, WS, actor=None)
    assert hook_requests(hooks) == []
