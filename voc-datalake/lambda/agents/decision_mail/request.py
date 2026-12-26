"""The conductor's hand-off of a run that just entered ``needs_human`` to the decision mail worker.

Only with ``-c emailFrom``: the CDK then names the worker in ``DECISION_MAIL_FUNCTION`` and lets the conductor invoke
it by name (lib/stacks/agent-runtime.ts); without the flag the variable is unset and nothing is sent or invoked.
One asynchronous invoke per stop, ``{agent_id, run_id}`` and, for a workspace's run, its ``workspace_id`` (the run's
own bound scope: agents/store.py ``bound_scope``). Best effort: nothing here raises, so a failed hand-off never fails
the run (the run's status and its Home card are already written when this runs).
"""
from __future__ import annotations

import os
from typing import Final

from shared.aws import invoke_lambda_async
from shared.logging import logger
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope

FUNCTION_ENV: Final = 'DECISION_MAIL_FUNCTION'


def payload(agent_id: str, run_id: str, workspace: WorkspaceScope | None) -> dict[str, str]:
    """The worker's event: the run's ids and, in a workspace, its id (``event_scope`` reads it back)."""
    event = {'agent_id': agent_id, 'run_id': run_id}
    if workspace is not None:
        event[WORKSPACE_FIELD] = workspace.ws
    return event


def hand_off(agent_id: str, run_id: str, workspace: WorkspaceScope | None) -> bool:
    """Ask the worker to email the people the run waits for; True when the invoke was accepted. Never raises."""
    function = os.environ.get(FUNCTION_ENV, '')
    if not function or not agent_id or not run_id:
        return False
    try:
        invoke_lambda_async(function, payload(agent_id, run_id, workspace))
    except Exception as error:  # noqa: BLE001 - a hand-off never fails the run (an AWS error or any other)
        logger.warning('Decision email not handed off', extra={'run_id': run_id, 'error': type(error).__name__})
        return False
    return True
