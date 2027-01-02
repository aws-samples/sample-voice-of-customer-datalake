"""An engineering agent's Run now whose start its lock refused (7.467.01, api/agents_handler.py ``_run_refused``): busy
while another run holds the lock, ``OWNER_FIRST`` when an erasure cleared its owner between the route's read and the
start. Its fixtures are test_agents_engineering_agents.py's (the engineering module on, a set-up connection)."""
from typing import Any
from unittest.mock import patch

from agents_handler_fixtures import call as _call
from test_agents_engineering_agents import Start, _seeded, _set_up, env  # noqa: F401 (env: its autouse fixture)

import agents_handler
from shared import agents_store as store


def _bug(lambda_context: Any) -> dict:
    bug = _seeded(lambda_context)['Bug fixer']
    assert _set_up(lambda_context, bug)[0] == 200
    return bug


def test_a_second_engineering_run_now_is_refused_as_busy(lambda_context: Any) -> None:
    bug = _bug(lambda_context)
    assert _call(lambda_context, 'POST', f"/agents/{bug['agent_id']}/run", body={'issue': 7})[0] == 202

    status, body = _call(lambda_context, 'POST', f"/agents/{bug['agent_id']}/run", body={'issue': 8})

    assert (status, body['error']) == (409, agents_handler.RUN_IN_PROGRESS)


def test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner(lambda_context: Any,
                                                            env: tuple[Any, Start]) -> None:  # noqa: F811
    bug = _bug(lambda_context)
    real_start = store.start_run

    def erased_first(*args: Any, **kwargs: Any) -> Any:
        env[0].agents.update_item(Key=store.agent_key(bug['agent_id'], workspace=None),
                                  UpdateExpression='REMOVE owner_sub, owner_username')
        return real_start(*args, **kwargs)

    with patch.object(store, 'start_run', side_effect=erased_first):
        status, body = _call(lambda_context, 'POST', f"/agents/{bug['agent_id']}/run", body={'issue': 7})

    assert (status, body['code']) == (409, agents_handler.OWNER_FIRST_CODE)


def test_a_busy_run_now_is_read_again_in_the_engineering_scope_never_the_requests_other_rows(
        lambda_context: Any) -> None:
    """(the PR #606 review) The refusal reads the agent where its run and lock are, the engineering scope
    (``engineering_runs_workspace``), never another scope's row: a workspace's busy agent answered 404 when the
    re-read went to the deployment's partition."""
    bug = _bug(lambda_context)
    assert _call(lambda_context, 'POST', f"/agents/{bug['agent_id']}/run", body={'issue': 7})[0] == 202
    real = agents_handler._stored_agent
    reads: list[int] = []

    def route_read_only(*args: Any, **kwargs: Any) -> dict:
        reads.append(1)
        if len(reads) > 1:  # anything after the route's own read is a read in the wrong scope
            raise AssertionError('the refusal must not re-read the agent through the request scope')
        return real(*args, **kwargs)

    with patch.object(agents_handler, '_stored_agent', side_effect=route_read_only):
        status, body = _call(lambda_context, 'POST', f"/agents/{bug['agent_id']}/run", body={'issue': 8})

    assert (status, body['error'], len(reads)) == (409, agents_handler.RUN_IN_PROGRESS, 1)
