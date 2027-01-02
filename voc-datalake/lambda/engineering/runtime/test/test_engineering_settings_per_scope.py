"""The engineering settings a run reads are its own scope's (8.00.00, every workspace's own engineering agents): the
roles' model choices, the judgement seats' Fable switch and the hard cap of a run started in workspace A are A's
``WS#{A}#SETTINGS#engineering`` rows, never B's nor the deployment's; a workspace that set none reads the code's
defaults; the deployment's own run reads the deployment's ``SETTINGS#engineering`` as before (engineering/settings.py
``scope_settings``)."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import boto3
import pytest

from engineering import judgement_fable
from engineering.runtime import handler
from engineering.runtime.runs import RunStore
from engineering.runtime.test.conftest import TABLE
from engineering.settings import save_hard_cap, save_role_model, scope_settings
from shared.engineering_scope import SCOPE_FIELD, use_scope
from shared.engineering_settings_rows import setting_key, transact_setting
from shared.ws_repo import WorkspaceScope

WS_A = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'
WS_B = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0BB'
RUN_A = '01JD3R4NZXQ7Y2W8K4M6P9T0CA'
RUN_D = '01JD3R4NZXQ7Y2W8K4M6P9T0CD'
AT = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)


def _table() -> Any:
    return boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)


def _choose(role: str, choice: str, ws: str | None) -> None:
    save_role_model(_table(), role=role, choice=choice, by='admin-1', by_sub='sub-admin', at=AT,
                    workspace=None if ws is None else WorkspaceScope(ws))


def _fable(on: bool, ws: str | None) -> None:
    workspace = None if ws is None else WorkspaceScope(ws)
    key = setting_key('engineering', judgement_fable.SETTING_SK, workspace)
    transact_setting(_table(), [{'Put': {'Item': {**key, 'on': on, 'by': 'admin-1', 'at': AT.isoformat()}}}],
                     which='engineering', workspace=workspace, at=AT.isoformat())


def _start(run_id: str, scope: str | None) -> None:
    handler.lambda_handler({'action': 'start_run', 'run_id': run_id, 'max_tasks': 5, 'goal': 'fix it',
                            'repo': 'example/app', 'flow': 'bug-hunt', **({SCOPE_FIELD: scope} if scope else {})},
                           None)


def _run_models(run_id: str, scope: str) -> dict[str, str]:
    with use_scope(scope):
        run = RunStore(_table()).get(run_id)
    assert run is not None
    return dict(run.role_models)


def test_the_settings_of_the_default_scope_are_the_deployments_and_a_workspaces_its_own() -> None:
    assert scope_settings() is None
    with use_scope(WS_A):
        assert scope_settings() == WorkspaceScope(WS_A)


@pytest.mark.usefixtures('wired')
def test_a_run_in_a_workspace_records_its_workspaces_role_models_never_the_deployments_or_another_workspaces():
    _choose('fixer', 'haiku', None)
    _choose('builder', 'sonnet', None)
    _choose('fixer', 'opus', WS_A)
    _choose('fixer', 'sonnet', WS_B)
    _start(RUN_A, WS_A)
    _start(RUN_D, None)
    assert _run_models(RUN_A, WS_A) == {'fixer': 'opus'}
    assert _run_models(RUN_D, 'default') == {'builder': 'sonnet', 'fixer': 'haiku'}


@pytest.mark.usefixtures('wired')
def test_a_workspace_that_chose_no_model_runs_the_defaults_whatever_the_deployment_chose():
    _choose('fixer', 'haiku', None)
    _start(RUN_A, WS_A)
    assert _run_models(RUN_A, WS_A) == {}


@pytest.mark.usefixtures('wired')
def test_the_fable_switch_a_run_reads_is_its_scopes():
    _fable(True, None)
    with use_scope(WS_A):
        assert handler._judgement_fable() == judgement_fable.Setting()   # (A never set it: off)
    _fable(True, WS_A)
    _fable(False, None)
    with use_scope(WS_A):
        assert handler._judgement_fable().on is True
    with use_scope(WS_B):
        assert handler._judgement_fable().on is False
    assert handler._judgement_fable().on is False   # (the deployment's own)


@pytest.mark.usefixtures('wired')
def test_the_hard_cap_a_start_reads_is_its_scopes():
    save_hard_cap(_table(), on=True, by='admin-1', by_sub='sub-admin', at=AT, workspace=None)
    with use_scope(WS_A):
        assert handler._hard_cap_on() is False
    save_hard_cap(_table(), on=True, by='admin-1', by_sub='sub-admin', at=AT, workspace=WorkspaceScope(WS_A))
    save_hard_cap(_table(), on=False, by='admin-1', by_sub='sub-admin', at=AT, workspace=None)
    with use_scope(WS_A):
        assert handler._hard_cap_on() is True
    with use_scope(WS_B):
        assert handler._hard_cap_on() is False
    assert handler._hard_cap_on() is False
