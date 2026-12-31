"""``voc-agent-decision-mail`` (VocProcessingStack, only with ``-c emailFrom``): the email to each person a waiting
agent run is for, when they asked for one (G258; docs/autonomous-agents.md "When a run needs a human").

Invoked asynchronously by the conductor when a run enters ``needs_human`` (agents/decision_mail/request.py), with no
retry: ``{agent_id, run_id, workspace_id?}``. For the run's own scope (shared/ws_repo.py ``event_scope``: the
deployment's, or the workspace its event names; another workspace's rows are never read):

1. the run must still wait (``needs_human``) and be its agent's last run, the agent not archived (what Home's card
   shows); else nothing is sent;
2. each opted-in person of the scope (shared/agent_decision_mail.py ``opted_in``) is checked now
   (agents/decision_mail/recipients.py: Cognito, the card's rule);
3. the run's email to them is claimed once (``SENT#{run}#{sub}``: a redrive sends nothing more), then counted against
   their day (at most ``MAX_PER_DAY``), then sent through SES (shared/outbound_mail.py).

Each person's outcome is logged (the run id and the outcome only: no address, no sub) and counted
(``AgentDecisionEmails`` by ``Outcome``). Nothing here raises: a failed read, check or send leaves that person (or the
run) without an email, never fails anything else. The email holds the agent's and the step's names and the link to
the agent's runs: no review, no model output (agents/decision_mail/message.py).
"""
from __future__ import annotations

import os
import sys
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Any, Final

from agents.decision_mail import message, recipients
from shared import agent_decision_mail as mail
from shared import agents_store, outbound_mail
from shared.aws import get_dynamodb_resource
from shared.dynamo_values import mapping_or_empty
from shared.invocation_cost import instrumented_handler
from shared.logging import count_outcome, logger
from shared.member_notice import OUTCOME_FAILED, OUTCOME_OFF, OUTCOME_REPEAT, OUTCOME_SENT
from shared.tables import optional_aggregates_table
from shared.ws_repo import WorkspaceScope, event_scope

METRIC: Final = 'AgentDecisionEmails'
OUTCOME_DAILY_LIMIT: Final = 'daily_limit'
OUTCOME_NOT_RECIPIENT: Final = 'not_recipient'
OUTCOME_UNCHECKED: Final = 'check_failed'
#: The run no longer waits (or its agent moved on or is archived), the event is malformed, or email is off.
OUTCOME_NOT_WAITING: Final = 'not_waiting'
#: Opted-in people left unchecked because the invocation was about to time out (logged and counted, never silent).
OUTCOME_OUT_OF_TIME: Final = 'out_of_time'
#: The time one person's check and send may take (two directory reads, two writes, one SES call) and the margin kept.
TIME_PER_PERSON_MS: Final = 5000


def _meter(outcome: str, count: int = 1) -> None:
    count_outcome(METRIC, outcome, 'Could not count a decision email', count)


def _waiting(agent: Mapping[str, Any] | None, run: Mapping[str, Any] | None, run_id: str) -> bool:
    """What Home's card shows: the run waits for a person and is its live agent's last run."""
    return (agent is not None and run is not None and run.get('status') == agents_store.RUN_NEEDS_HUMAN
            and agent.get('status') != agents_store.AGENT_STATUS_ARCHIVED and agent.get('last_run_id') == run_id)


def _deliver(row: Mapping[str, Any], *, agent: Mapping[str, Any], run_id: str, step: object, aggregates: Any,
             workspace: WorkspaceScope | None, from_address: str, now: datetime) -> str:
    """One opted-in person's outcome (raises on a failed read or send; the caller records it)."""
    person = recipients.recipient(row, agent, workspace=workspace)
    if person is None:
        return OUTCOME_NOT_RECIPIENT
    email = message.decision_email(to=person.email, language=person.language, agent_name=agent.get('name'),
                                   agent_id=str(agent.get('agent_id') or ''), step_title=step,
                                   site_url=person.site_url)
    if not mail.claim_run(aggregates, run_id, person.sub, now=now, workspace=workspace):
        return OUTCOME_REPEAT
    if not mail.count_today(aggregates, person.sub, now=now, workspace=workspace):
        return OUTCOME_DAILY_LIMIT
    outbound_mail.send(email, from_address)
    return OUTCOME_SENT


def _safely(row: Mapping[str, Any], run_id: str, **context: Any) -> str:
    try:
        return _deliver(row, run_id=run_id, **context)
    except recipients.DirectoryUnavailable as error:
        logger.warning('Decision email: a person could not be checked', extra={'run_id': run_id, 'code': str(error)})
        return OUTCOME_UNCHECKED
    except Exception as error:  # noqa: BLE001 - one person's failure never stops the others or fails the run
        logger.warning('Decision email not sent', extra={'run_id': run_id, 'error': type(error).__name__})
        return OUTCOME_FAILED


def send_for_run(event: Mapping[str, Any], *, now: datetime, env: Mapping[str, str] | None = None,
                 remaining_ms: Callable[[], int] | None = None) -> dict[str, int]:
    """Email each person the run waits for; ``{outcome: count}``. Never raises. ``remaining_ms``: the invocation's
    time left; once it is below ``TIME_PER_PERSON_MS`` the people not yet checked are counted ``out_of_time`` and
    logged, never dropped silently by a timeout."""
    environ = os.environ if env is None else env
    from_address = (environ.get('EMAIL_FROM') or '').strip()
    agent_id, run_id = str(event.get('agent_id') or ''), str(event.get('run_id') or '')
    if not from_address:
        return {OUTCOME_OFF: 1}
    if not agents_store.is_agent_id(agent_id) or not agents_store.is_run_id(run_id):
        return {OUTCOME_NOT_WAITING: 1}
    try:
        workspace = event_scope(event)
        agents, aggregates = agents_store.get_agents_table(), optional_aggregates_table(get_dynamodb_resource)
        if agents is None or aggregates is None:
            return {OUTCOME_OFF: 1}
        agent = agents_store.get_agent(agents, agent_id, workspace=workspace)
        run = agents_store.get_run(agents, agent_id, run_id, workspace=workspace)
        if not _waiting(agent, run, run_id):
            return {OUTCOME_NOT_WAITING: 1}
        step = mapping_or_empty((run or {}).get('needs_human')).get('node_title')
        outcomes: dict[str, int] = {}
        for row in mail.opted_in(aggregates, workspace=workspace):
            late = outcomes.get(OUTCOME_OUT_OF_TIME, 0) > 0 or (
                remaining_ms is not None and remaining_ms() < TIME_PER_PERSON_MS)
            outcome = OUTCOME_OUT_OF_TIME if late else _safely(
                row, run_id, agent=agent, step=step, aggregates=aggregates, workspace=workspace,
                from_address=from_address, now=now)
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
        if outcomes.get(OUTCOME_OUT_OF_TIME):
            logger.warning('Decision emails: out of time, people left unchecked',
                           extra={'run_id': run_id, 'left': outcomes[OUTCOME_OUT_OF_TIME]})
    except Exception as error:  # noqa: BLE001 - the run is already waiting; nothing here may fail it
        logger.warning('Decision emails not sent', extra={'run_id': run_id, 'error': type(error).__name__})
        return {OUTCOME_FAILED: 1}
    return outcomes


def _remaining_ms(context: object) -> Callable[[], int] | None:
    """The invocation's time left in milliseconds, read from the Lambda context; None without one. A reading that is
    not a whole number counts as no limit (the timeout's guard never stops a run on a context it cannot read)."""
    remaining = getattr(context, 'get_remaining_time_in_millis', None)
    if not callable(remaining):
        return None

    def left() -> int:
        value = remaining()
        return value if isinstance(value, int) and not isinstance(value, bool) else sys.maxsize
    return left


@instrumented_handler
def lambda_handler(event: object, context: Any) -> dict[str, Any]:
    outcomes = send_for_run(event if isinstance(event, dict) else {}, now=datetime.now(UTC),
                            remaining_ms=_remaining_ms(context))
    for outcome, count in outcomes.items():
        _meter(outcome, count)
    run_id = event.get('run_id') if isinstance(event, dict) else None
    logger.info('Decision emails', extra={'run_id': run_id if isinstance(run_id, str) else '', 'outcomes': outcomes})
    return {'outcomes': outcomes}
