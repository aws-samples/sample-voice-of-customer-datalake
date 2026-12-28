"""A connection's own benchmark cases (8.00.00, G251; engineering/benchmark/connection_cases.py), included by
``api/agents_handler.py``:

    GET /agents/engineering/connections/<connection_id>/benchmark-cases
        -> {connection, cases: [{id, version, kind, title, retired, by, at}], max_live}
    PUT /agents/engineering/connections/<connection_id>/benchmark-cases/<case_id>
        {expected_version, case: {record, files}, reason?} | {expected_version, retired: true, reason?}
        -> {connection, case: {id, version, kind, title, retired, by, at}}

A ``voc-bench/1`` case of the connection's own, which a coach's version for that connection is measured on beside the
shipped cases (runtime/benchmark_run.py). ``record`` is the case's ``case.json`` (its ``fixture`` names the folder its
files go in), ``files`` its fixture's files as text by repository path. Every write is a new version, on the version
the screen showed (``expected_version``, 0 for a new case; 409 when it moved), checked before it is stored exactly as
the benchmark session loads it (400 with why otherwise); retiring is a version of its own, never a delete (D1). At most
``max_live`` live cases a connection.

Administrators only, acting for themselves (403 for anyone else, a delegated credential included), in the engineering
scope of the request (the deployment's, or a workspace's own: shared/engineering_workspace.py), as every
``/agents/engineering/*`` route; 404 while the engineering agents are off; 503 when the table cannot be reached.

Kept in ``shared/`` because an API bundle ships ``api/<handler>.py`` and ``shared/`` only; the engineering package
ships beside it only with the module on, so it is imported inside the routes.
"""
from __future__ import annotations

import os
from typing import Any, Final

from aws_lambda_powertools.event_handler.api_gateway import Router
from botocore.exceptions import BotoCoreError, ClientError

from shared.engineering_agents import engineering_agents_on
from shared.engineering_gate import require_engineering_admin
from shared.exceptions import ConflictError, NotFoundError, ServiceUnavailableError, ValidationError
from shared.http_statuses import NOT_FOUND_MESSAGE
from shared.logging import logger, tracer
from shared.request_body import json_object_body

__all__ = ['app']

NOT_FOUND: Final = NOT_FOUND_MESSAGE
UNREACHABLE: Final = "the connection's benchmark cases could not be read or saved: retry"
BODY: Final = '{expected_version, case: {record, files}, reason?} or {expected_version, retired: true, reason?}'
_ERRORS: Final = {'invalid': ValidationError, 'not_found': NotFoundError, 'conflict': ConflictError}

app = Router()


def _store() -> tuple[Any, str]:
    """The cases' store and who calls: 404 while the module is off, then 403 for anyone but an administrator."""
    if not (engineering_agents_on() and os.environ.get('ENGINEERING_TABLE')):
        raise NotFoundError(NOT_FOUND)
    caller = require_engineering_admin(app.current_event.raw_event)
    from engineering.benchmark.connection_cases import CaseStore
    from shared.aws import get_dynamodb_client
    return CaseStore(get_dynamodb_client(), os.environ['ENGINEERING_TABLE']), caller.username or caller.subject


def _call(act: Any) -> Any:
    """``act()``, its refusals answered with their status and a failed call with 503."""
    from engineering.benchmark.cases import BenchmarkError
    from engineering.benchmark.connection_cases import CaseRefused
    try:
        return act()
    except CaseRefused as refused:
        raise _ERRORS.get(refused.kind, ValidationError)(str(refused)) from None
    except BenchmarkError as refused:
        raise ValidationError(str(refused)[:500]) from None
    except (ClientError, BotoCoreError) as exc:
        logger.exception('engineering: a connection\'s benchmark cases call failed')
        raise ServiceUnavailableError(UNREACHABLE) from exc


@app.get('/agents/engineering/connections/<connection_id>/benchmark-cases')
@tracer.capture_method(capture_response=False)
def list_engineering_benchmark_cases(connection_id: str) -> dict[str, Any]:
    """The connection's cases, by id (see the module's doc)."""
    store, _by = _store()
    from engineering.benchmark.connection_cases import MAX_LIVE_CASES
    from engineering.connectors.identity import current_ws
    lines = _call(lambda: store.lines(current_ws(), connection_id))
    return {'connection': connection_id, 'cases': [line.view() for line in lines], 'max_live': MAX_LIVE_CASES}


def _case(case_id: str, raw: object) -> Any:
    """The body's case as a ``ConnectionCase`` (its id the path's)."""
    from engineering.benchmark.exchange import ConnectionCase
    if not isinstance(raw, dict) or set(raw) != {'record', 'files'}:
        raise ValidationError('case is {record, files}')
    return ConnectionCase.from_json({'id': case_id, 'record': raw['record'], 'files': raw['files']})


def _change(body: dict[str, Any]) -> dict[str, Any]:
    """The body when it is one of ``BODY``'s two shapes: a new version (``case``) or a retirement (``retired: true``),
    never both, with ``expected_version`` and an optional text ``reason``."""
    shape = set(body)
    known = not shape - {'expected_version', 'case', 'retired', 'reason'} and 'expected_version' in shape
    one = ('case' in shape) != ('retired' in shape) and body.get('retired', True) is True
    if not (known and one and isinstance(body.get('reason', ''), str)):
        raise ValidationError(f'the body is {BODY}')
    return body


@app.put('/agents/engineering/connections/<connection_id>/benchmark-cases/<case_id>')
@tracer.capture_method(capture_response=False)
def save_engineering_benchmark_case(connection_id: str, case_id: str) -> dict[str, Any]:
    """A new version of the case, or its retirement (see the module's doc)."""
    store, by = _store()
    from engineering.connectors.identity import current_ws
    body = _change(json_object_body(app))
    reason = str(body.get('reason', ''))

    def save() -> Any:
        case = None if 'retired' in body else _case(case_id, body['case'])
        return store.save(current_ws(), connection_id, case_id, expected_version=body['expected_version'], case=case,
                          by=by, reason=reason.strip())

    line = _call(save)
    logger.info('engineering: a connection\'s benchmark case saved',
                extra={'connection_id': connection_id, 'case': case_id, 'version': line.version,
                       'retired': line.retired})
    return {'connection': connection_id, 'case': line.view()}
