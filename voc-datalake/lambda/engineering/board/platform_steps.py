"""(8.00.00) The board's side of the platform's flow steps (``conductor.PLATFORM_STEPS``: memory, learning loop): as
the run coordinator reads the flow, each ready one is run by voc-engineering-runtime's ``flow_step`` action
(``runtime/flow_steps.py``), invoked and waited for on the board's own grant on that function (the one its launches
use), in the run's engineering scope (``shared/engineering_scope.py`` ``scoped_request``). The board writes nothing of
the step: the runtime records it, then the board reads the plan again."""
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from engineering.flow.conductor import Plan
from shared.engineering_scope import scoped_request
from shared.logging import logger

#: The platform steps one read of the flow runs, at most (a memory step after another, say): the rest wait for the next.
MAX_PER_READ: Final = 4
ACTION: Final = 'flow_step'

#: Runs one platform step of the run: ``(run_id, step, actor)``; raises when it could not be asked.
StepRunner = Callable[[str, str, str], None]


class StepNotRun(RuntimeError):
    """The runtime could not be asked to run the step, or failed: it stays ready for the next read."""


@dataclass(frozen=True)
class LambdaStepRunner:
    """The runtime's ``flow_step`` action, and only it, invoked and waited for."""

    client: Any
    function_name: str

    def __call__(self, run_id: str, step: str, actor: str) -> None:
        request = scoped_request({'action': ACTION, 'run_id': run_id, 'step': step, 'actor': actor})
        try:
            answer = self.client.invoke(FunctionName=self.function_name, InvocationType='RequestResponse',
                                        Payload=json.dumps(request).encode())
        except (ClientError, BotoCoreError) as exc:
            raise StepNotRun(f'the runtime could not be asked to run step {step}') from exc
        if answer.get('FunctionError'):
            raise StepNotRun(f'the runtime failed to run step {step}')


def run_ready(plan: Plan, run_id: str, actor: str, runner: StepRunner, read_again: Callable[[], Plan | None]) -> Plan:
    """``plan`` after its ready platform steps ran (each read again after the one before it, each tried once, at most
    ``MAX_PER_READ``); a step the runtime could not run stays ready, logged, and the plan read so far is answered."""
    tried: set[str] = set()
    for _ in range(MAX_PER_READ):
        step = next((state.step for state in plan.platform_ready() if state.step not in tried), None)
        if step is None:
            break
        tried.add(step)
        try:
            runner(run_id, step, actor)
        except StepNotRun:
            logger.exception('engineering board: a platform step was not run', extra={'run_id': run_id, 'step': step})
            break
        after = read_again()
        if after is None:
            break
        plan = after
    return plan
