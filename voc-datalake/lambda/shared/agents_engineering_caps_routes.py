"""A live engineering run's caps raised by a person (8.00.00, G204; included by ``api/agents_handler.py``).

    POST /agents/engineering/<run_id>/caps  {max_cost_usd?, max_tokens?, reason}  -> {run_id, status, caps, was, ceiling}

A run past its token or cost cap holds every agent at the ``budget`` decision point and a Resume is refused while it is
past. Here an administrator raises the cap (then resumes the run, from its monitor): up only, never past the
deployment's own caps (``-c engineeringRunCapUsd``, ``-c engineeringRunTokenCap``: shared/engineering_agent_runs.py
``run_caps``, checked here, 400 with the ceiling), and with the administrators' hard cap on never past what the run's
flow has left this month (checked by voc-engineering-start's ``raise_caps``, engineering/runtime/run_caps_raise.py,
which records the raise with its reason on the run's ``RUNLOG#`` rows and changes META's caps conditionally). A reason
is required (1-500 characters).

Administrators of the request's scope only, acting for themselves (the engineering gate), 404 while the engineering
agents are off and for a run that is not the scope's; recorded in the scope's engineering audit
(shared/engineering_audit.py: the run and the new caps' kinds, never the reason); 409 in the start function's words
when it refuses (an ended run, a cap not above the run's, the hard cap's month, a raise racing another); 503 when it
cannot be reached.
"""
from __future__ import annotations

import math
import os
from collections.abc import Mapping
from typing import Any, Final

from aws_lambda_powertools.event_handler.api_gateway import Router
from botocore.exceptions import BotoCoreError, ClientError

from shared import engineering_agent_runs as eng_runs
from shared.agents_store import require_agents_table
from shared.engineering_agent_runs import start_client as _start_client
from shared.engineering_agents import engineering_client_and_table, require_engineering_on
from shared.engineering_audit import audited
from shared.engineering_gate import require_engineering_admin
from shared.exceptions import ConflictError, NotFoundError, ServiceUnavailableError, ValidationError
from shared.logging import logger, tracer
from shared.request_body import json_object_body

__all__ = ['MAX_REASON', 'app', 'parse_raise']

MAX_REASON: Final = 500
RUN_NOT_FOUND: Final = 'No such engineering run'

app = Router()


def parse_raise(body: Mapping[str, Any], ceiling: Mapping[str, Any]) -> dict[str, Any]:
    """The body as the start function's event fields, each cap held to the deployment's (``ceiling``: ``run_caps``)."""
    if set(body) - {'max_cost_usd', 'max_tokens', 'reason'} or 'reason' not in body:
        raise ValidationError('the body is {max_cost_usd?, max_tokens?, reason}')
    reason, cost, tokens = body['reason'], body.get('max_cost_usd'), body.get('max_tokens')
    if not isinstance(reason, str) or not reason.strip() or len(reason) > MAX_REASON:
        raise ValidationError(f'a raise says why: reason is text of 1-{MAX_REASON} characters')
    if cost is None and tokens is None:
        raise ValidationError('a raise names max_cost_usd, max_tokens or both')
    if cost is not None and (isinstance(cost, bool) or not isinstance(cost, int | float) or not math.isfinite(cost)
                             or not 0 < cost <= ceiling['max_cost_usd']):
        raise ValidationError(f'max_cost_usd is a positive amount, at most the deployment\'s '
                              f'${ceiling["max_cost_usd"]:,.2f} (-c engineeringRunCapUsd)')
    if tokens is not None and (isinstance(tokens, bool) or not isinstance(tokens, int)
                               or not 0 < tokens <= ceiling['max_tokens']):
        raise ValidationError(f'max_tokens is a positive whole number, at most the deployment\'s '
                              f'{ceiling["max_tokens"]:,} (-c engineeringRunTokenCap)')
    fields: dict[str, Any] = {'reason': reason.strip()}
    if cost is not None:
        fields['max_cost_usd'] = float(cost)
    if tokens is not None:
        fields['max_tokens'] = tokens
    return fields


def _scope_run(run_id: str) -> None:
    """404 for a run id off its shape or a run the scope does not hold (its META read, as the run's other routes)."""
    from engineering.bus.schema import ULID
    from engineering.runtime.runs import meta_key
    if not ULID.fullmatch(run_id):
        raise NotFoundError(RUN_NOT_FOUND)
    client, table = engineering_client_and_table()
    key = meta_key(run_id)
    try:
        found = client.get_item(TableName=table, Key={name: {'S': value} for name, value in key.items()},
                                ProjectionExpression='pk', ConsistentRead=True).get('Item')
    except (ClientError, BotoCoreError) as exc:
        raise ServiceUnavailableError('the run could not be read: retry') from exc
    if found is None:
        raise NotFoundError(RUN_NOT_FOUND)


@app.post('/agents/engineering/<run_id>/caps')
@tracer.capture_method(capture_response=False)
def raise_engineering_run_caps(run_id: str):
    """``{max_cost_usd?, max_tokens?, reason}`` → the run's caps as raised (the module's doc)."""
    require_engineering_on()
    caller = require_engineering_admin(app.current_event.raw_event)
    ceiling = eng_runs.run_caps()
    fields = parse_raise(json_object_body(app), ceiling)
    _scope_run(run_id)
    function = os.environ.get(eng_runs.START_FUNCTION_ENV, '')
    if not function:
        raise ServiceUnavailableError('a run\'s caps cannot be raised from here: the deployment names no start function')
    ids = {'run_id': run_id, 'caps': '+'.join(name for name in ('max_cost_usd', 'max_tokens') if name in fields)}
    event = {'action': 'raise_caps', 'run_id': run_id, 'actor': caller.subject, **fields}
    answer = audited(require_agents_table(), 'run.caps_raised', by=caller.subject, ids=ids,
                     write=lambda: eng_runs.ask_start(_start_client(), function, event, answers=frozenset({'raised'}),
                                                      failed='the run\'s caps could not be raised',
                                                      again='read the run again to see whether they were'),
                     refusals=(ConflictError,))
    logger.info('engineering: a run\'s caps raised by a person', extra={'run_id': run_id})
    return {'run_id': run_id, 'status': 'raised', 'caps': answer.get('caps'), 'was': answer.get('was'),
            'ceiling': {'max_cost_usd': ceiling['max_cost_usd'], 'max_tokens': ceiling['max_tokens']}}
