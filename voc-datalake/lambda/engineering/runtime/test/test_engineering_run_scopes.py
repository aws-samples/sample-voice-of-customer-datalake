"""A run's scope by its id alone, and the supervisor's walk of every scope's runs (8.00.00, W4): a run started in
workspace A is listed, ticked and released in A, never in B; the deployment's own scope keeps working as before."""
from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError

from engineering.runtime import handler
from engineering.runtime.runs import RunCaps, RunStore
from engineering.runtime.test.conftest import RUN, SCHEDULE, TABLE
from shared import engineering_run_scopes as run_scopes
from shared.engineering_scope import SCOPE_FIELD, use_scope

WS_A = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'
WS_B = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0BB'
RUN_A = '01JD3R4NZXQ7Y2W8K4M6P9T0CA'
RUN_B = '01JD3R4NZXQ7Y2W8K4M6P9T0CB'


@pytest.fixture(autouse=True)
def _fresh_cache() -> Any:
    run_scopes._cache.clear()  # the warm container's routing rows: a fresh start
    yield
    run_scopes._cache.clear()  # the warm container's routing rows: a fresh start


def _table() -> Any:
    return boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)


def _client() -> Any:
    return boto3.client('dynamodb', region_name='us-east-1')


def _start(run_id: str, scope: str) -> None:
    handler.lambda_handler({'action': 'start_run', 'run_id': run_id, 'max_tasks': 5, 'goal': 'fix it',
                            'repo': 'example/app', 'flow': 'bug-hunt', SCOPE_FIELD: scope}, None)


def _listed(scope: str) -> list[str]:
    with use_scope(scope):
        return RunStore(_table()).listed()


def _end(run_id: str, scope: str, now: int = 10) -> None:
    with use_scope(scope):
        RunStore(_table()).end(run_id, 'done', now=now)


def _active_rows() -> list[str]:
    return sorted(item['sk'] for item in _table().query(
        KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': run_scopes.ACTIVE_PK})['Items'])


def test_a_run_started_in_a_workspace_is_routed_and_listed_in_that_workspace_only(wired: Any):
    assert wired is not None
    _start(RUN_A, WS_A)
    route = _table().get_item(Key=run_scopes.route_key(RUN_A))['Item']
    assert (route['scope'], route['run_id']) == (WS_A, RUN_A)
    assert (_listed(WS_A), _listed(WS_B), _listed('default')) == ([RUN_A], [], [RUN])
    assert _active_rows() == [f'{WS_A}#RUN#{RUN_A}']
    # Its META is under A's keys, never the deployment's or B's.
    assert _table().get_item(Key={'pk': f'WS#{WS_A}#RUN#{RUN_A}', 'sk': 'META'}).get('Item') is not None
    for other in ('default', WS_B):
        assert _table().get_item(Key={'pk': f'WS#{other}#RUN#{RUN_A}', 'sk': 'META'}).get('Item') is None


def test_the_scope_of_a_run_is_read_from_its_routing_row(wired: Any):
    assert wired is not None
    _start(RUN_A, WS_A)
    _start(RUN_B, WS_B)
    assert run_scopes.scope_of_run(_client(), TABLE, RUN_A) == WS_A
    assert run_scopes.scope_of_run(_client(), TABLE, RUN_B) == WS_B
    # The deployment's own run has no routing row: it is the deployment's.
    assert run_scopes.scope_of_run(_client(), TABLE, RUN) == 'default'


def test_a_routing_row_naming_no_scope_of_the_right_shape_is_refused(wired: Any):
    assert wired is not None
    _table().put_item(Item={**run_scopes.route_key(RUN_A), 'scope': 'WS#other'})
    with pytest.raises(run_scopes.RunScopeError):
        run_scopes.scope_of_run(_client(), TABLE, RUN_A)


def test_a_second_start_of_the_same_run_id_in_another_workspace_writes_nothing(wired: Any):
    assert wired is not None
    _start(RUN_A, WS_A)
    with pytest.raises(ClientError, match='TransactionCanceled'):   # (the routing row's create-only put)
        _start(RUN_A, WS_B)
    assert run_scopes.scope_of_run(_client(), TABLE, RUN_A) == WS_A
    assert _listed(WS_B) == []


def test_the_tick_releases_an_ended_workspace_run_in_its_own_scope_and_keeps_the_others(wired: Any):
    assert wired is not None
    _start(RUN_A, WS_A)
    _start(RUN_B, WS_B)
    _end(RUN_A, WS_A)
    assert run_scopes.scopes_with_runs(_client(), TABLE) == ['default', WS_A, WS_B]
    handler.lambda_handler({'action': 'tick'}, None)
    # A's ended run is no longer watched; B's live run and the deployment's are, each in its own scope.
    assert (_listed(WS_A), _listed(WS_B), _listed('default')) == ([], [RUN_B], [RUN])
    assert _active_rows() == [f'{WS_B}#RUN#{RUN_B}']
    assert run_scopes.scopes_with_runs(_client(), TABLE) == ['default', WS_B]
    # The routing row stays: the run's reports, board and conversation still find their workspace.
    assert run_scopes.scope_of_run(_client(), TABLE, RUN_A) == WS_A
    assert wired.describe_rule(Name=SCHEDULE)['State'] == 'ENABLED'


def test_the_rule_is_switched_off_only_once_no_scope_lists_a_run(wired: Any):
    wired.enable_rule(Name=SCHEDULE)
    _start(RUN_A, WS_A)
    _end(RUN, 'default')   # (the deployment's own run ends: A's still runs)
    handler.lambda_handler({'action': 'tick'}, None)
    assert (_listed('default'), _listed(WS_A)) == ([], [RUN_A])
    assert wired.describe_rule(Name=SCHEDULE)['State'] == 'ENABLED'
    _end(RUN_A, WS_A, now=20)
    handler.lambda_handler({'action': 'tick'}, None)
    assert (_listed('default'), _listed(WS_A), _active_rows()) == ([], [], [])
    assert wired.describe_rule(Name=SCHEDULE)['State'] == 'DISABLED'


def test_a_tick_that_fails_in_one_scope_still_ticks_the_others_then_fails(wired: Any,
                                                                         monkeypatch: pytest.MonkeyPatch):
    assert wired is not None
    _start(RUN_A, WS_A)
    _start(RUN_B, WS_B)
    _end(RUN_A, WS_A)
    _end(RUN_B, WS_B)
    real = handler._finish_stops

    def failing_in_a(now: int) -> None:
        from shared.engineering_scope import current_scope
        if current_scope() == WS_A:
            raise RuntimeError('A\'s read failed')
        real(now)

    monkeypatch.setattr(handler, '_finish_stops', failing_in_a)
    with pytest.raises(RuntimeError, match='A\'s read failed'):
        handler.lambda_handler({'action': 'tick'}, None)
    assert (_listed(WS_A), _listed(WS_B)) == ([RUN_A], [])


def test_a_run_started_in_the_deployments_scope_is_as_before(wired: Any):
    assert wired is not None
    # (the fixture's run, started with no scope in its event)
    assert _listed('default') == [RUN]
    with use_scope('default'):
        RunStore(_table()).start(RUN_B, caps=RunCaps(max_tasks=1), now=0)
    # Neither a routing row nor a row in every scope's list: the deployment's keys are those of before.
    assert _table().get_item(Key=run_scopes.route_key(RUN)).get('Item') is None
    assert (_active_rows(), run_scopes.scope_of_run(_client(), TABLE, RUN_B)) == ([], 'default')
    with use_scope('default'):
        RunStore(_table()).release(RUN_B)
    assert _listed('default') == [RUN]
