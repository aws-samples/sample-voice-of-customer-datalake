"""(8.00.00) The run monitor's push notice: the inbox router tells a run's starter that the run changed.

Every change the run monitor shows from the run's own records passes the router: each board change, signal, steer,
answer, gate result, outcome and run event is a bus message it writes to the run's conversation. So the router, once a
NEW message is written (never a redelivery: it changed nothing), sends the person who started the run (its META's
``started_by``, the agents API's verified caller) on their ``runs`` channel

    {type: 'job', job_id: <run id>, job_type: 'engineering_run', status: <the message's type>}

and the monitor re-reads the run's overview, board and conversation at once instead of on its next poll (the SPA's
``realtime/jobRefresh.ts``; docs/realtime.md). The notice is the job shape the job views already read: a run has no
agent id for the conductor's ``run`` notice. Like every notice it carries ids and a type only, never the message: the
monitor re-reads through the agents API, which applies the caller's access.

The router publishes, not the runtime: the runtime's functions (voc-engineering-runtime, -start, -delivery) hold
environments near Lambda's 4 KB that the deployment's context grows without a bound, so they take no Event API host.

Best effort: nothing here raises. With no Event API configured nothing is read; a run started by nobody (an
automation's ``''``, ``unattributed``) or by an erased person (``erased:person``, not a channel) tells no one. The
starter is read once per run per warm container (it never changes while the run lives; an erasure rewrites only an
ended run, which sends no more messages), an eventually consistent GetItem of that one attribute, in the run's own
workspace (the message's ``ws``, which the router has already checked is its run's).
"""
from __future__ import annotations

from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from engineering.bus.schema import Message
from engineering.rows import run_pk
from shared import realtime
from shared.logging import logger

#: The notice's job type (the SPA's run monitor matches it, with the run's id).
ENGINEERING_RUN_JOB_TYPE: Final = 'engineering_run'
#: The namespace: a run's (the agent conductor's run notices are there too).
NAMESPACE: Final = 'runs'
#: A META ``started_by`` that names no person (runtime/runs.py ``UNATTRIBUTED``, held equal by a test).
NOT_A_PERSON: Final = frozenset({'', 'unattributed'})
#: The most runs one warm container remembers the starter of (a busy deployment's live runs fit many times over).
MAX_REMEMBERED: Final = 1024


class RunStarters:
    """Who started each run, read from its META once per warm container (a low-level DynamoDB client's GetItem)."""

    def __init__(self, client: Any, table: str) -> None:
        self.client = client
        self.table = table
        self._known: dict[tuple[str, str], str] = {}

    def of(self, ws: str, run_id: str) -> str:
        """The run's ``started_by`` (``''`` when it has none); raises the client's error when it cannot be read."""
        key = (ws, run_id)
        if key not in self._known:
            meta = {'pk': {'S': run_pk(ws, run_id)}, 'sk': {'S': 'META'}}
            answer = self.client.get_item(TableName=self.table, Key=meta, ProjectionExpression='started_by')
            item = answer.get('Item') or {}
            if len(self._known) >= MAX_REMEMBERED:
                self._known.clear()
            self._known[key] = str(item.get('started_by', {}).get('S', ''))
        return self._known[key]


def run_changed(starters: RunStarters, message: Message) -> bool:
    """Tell the run's starter that ``message`` changed their run → whether AppSync accepted the notice. Never raises."""
    if not realtime.configured():
        return False
    try:
        starter = starters.of(message.ws, message.run_id)
    except (BotoCoreError, ClientError) as exc:
        logger.info("engineering bus: run notice skipped, the run's starter was not readable",
                    extra={'run_id': message.run_id, 'error': type(exc).__name__})
        return False
    # (no person, or a value no channel takes: an erased person's marker)
    if starter in NOT_A_PERSON or realtime.channel(NAMESPACE, starter) is None:
        return False
    return realtime.publish(NAMESPACE, starter, {'type': 'job', 'job_id': message.run_id,
                                                 'job_type': ENGINEERING_RUN_JOB_TYPE, 'status': message.type})
