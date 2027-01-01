"""The engineering agents' Kiro API key (7.615.00; included by ``api/agents_handler.py``,
shared/engineering_kiro_key.py: 7.53.00's SSM SecureString, written by the app):

    PUT    /agents/engineering/kiro-key  {key}  -> {set, last4, stored_at, stored_by, removed_at, removed_by, listing}
    DELETE /agents/engineering/kiro-key         -> the same, the key removed (no listing)
    GET    /agents/engineering/kiro             -> the same, plus {listed_at, models, unread, under_way}: never the
                                                   key's value
    POST   /agents/engineering/kiro/refresh {}  -> 202 {listing: {status: 'started'}} (slice D2b-2)

A key's store and Refresh models ask for its models' listing (shared/engineering_kiro_key.py ``ask_listing``: one at
a time, audited), which the start function's ``list_kiro_models`` hands on to the runtime; a store answers how that
went in ``listing`` (``started``, ``under_way``, ``not_started`` and why, ``unreached``), never as a failed store.
(8.00.00) The listing names who asked for it (``started_by``, the verified caller's sub, never a body field): when it
ends, the runtime has the inbox router tell them on their ``runs`` channel (engineering/bus/notices.py), so the Kiro
card re-reads at once (docs/realtime.md).

The engineering gate (shared/engineering_gate.py), as every engineering write: with ``X-Workspace-Id`` that
workspace's admins acting for themselves, by their own membership (the deployment's ``admins`` group grants nothing
there; the one 404 for a caller who is no member); naming no workspace, a deployment administrator acting for
themselves, or 409 ``moved_into_default`` once the deployment's engineering agents moved into default. 403 for a
workspace's editor or viewer, a delegated credential and anyone else. Since 8.00.00 each scope has its own key (the
request's: a workspace's routes read, store, remove and list only that workspace's key, its parameter, state, lock and
audit; a request naming no workspace the deployment's, as before; shared/engineering_kiro_key.py). 404 while the
engineering agents are off; 503 when the key's parameter is not configured, or SSM or a table cannot be reached.
Registered before the ``/agents/engineering/<run_id>`` routes, which would otherwise take ``kiro`` for a run id.
"""
from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from typing import Any

from aws_lambda_powertools.event_handler.api_gateway import Response, Router
from botocore.exceptions import BotoCoreError, ClientError, ConnectTimeoutError, EndpointConnectionError

from shared import engineering_agent_runs as eng_runs
from shared import engineering_kiro_key as kiro_key
from shared import start_outcome
from shared.agents_store import require_agents_table as _agents_table
from shared.api import get_caller_subject
from shared.aws import get_ssm_client
from shared.engineering_agent_runs import start_client as _start_client
from shared.engineering_gate import require_engineering_admin_name
from shared.engineering_parameters import scoped_name
from shared.exceptions import ConflictError, ServiceUnavailableError, ValidationError
from shared.logging import logger, tracer
from shared.request_body import json_object_body

__all__ = ['app']

app = Router()


def _store() -> tuple[Any, str]:
    """SSM (the request-serving client) and the key's parameter name in the request's scope (8.00.00: a workspace's
    own, shared/engineering_parameters.py ``scoped_name``), or 503 when the API is not given it. The name's variable
    is the runtime's own (harness_switch.py ``KEY_PARAMETER_ENV``: the stack sets one name for both)."""
    from engineering.runtime.harness_switch import KEY_PARAMETER_ENV
    name = scoped_name(os.environ.get(KEY_PARAMETER_ENV, ''))
    if not name:
        raise ServiceUnavailableError('the Kiro key\'s store is not configured in this deployment')
    return get_ssm_client(), name


def _stack_key() -> str:
    """The stack's key the parameter is stored under: the connections' own variable (connections.py
    ``PARAMETER_KEY_ENV``), or 503 when the API is not given it."""
    from engineering.connectors.connections import PARAMETER_KEY_ENV
    kms_key = os.environ.get(PARAMETER_KEY_ENV, '')
    if not kms_key:
        raise ServiceUnavailableError('the Kiro key\'s store is not configured in this deployment')
    return kms_key


def _failed(error: BaseException) -> dict[str, str]:
    """A failed call's log fields: its type and AWS's error code, never the message (which can quote a key)."""
    code = error.response.get('Error', {}).get('Code') if isinstance(error, ClientError) else None
    return {'error_type': type(error).__name__, **({'error_code': str(code)} if code else {})}


def _unrecorded(unrecorded: kiro_key.KeyUnrecorded, again: str) -> ServiceUnavailableError:
    """503 saying what is true: the change went through, its record did not; doing it again records it."""
    logger.warning('engineering: the Kiro key changed, its record not written', extra=_failed(unrecorded.__cause__
                                                                                           or unrecorded))
    return ServiceUnavailableError(f'the Kiro key is {unrecorded.done}, but its record could not be written: {again} '
                                   'it again to record it')


def _listing(table: Any) -> dict[str, Any]:
    return kiro_key.stored_listing(table)


def _start(by: str, sub: str) -> Any:
    """The listing's start: the start function's ``list_kiro_models``, asked synchronously (this role invokes no other
    runtime function), which hands it on to the runtime. Its refusal (no role on Kiro, …) is ``StartRefused`` in its
    words; the function unnamed or out of reach, any other failure. ``sub``: who asked (told when it ends)."""
    def start(begun: Any) -> None:
        try:
            eng_runs.ask_start(_start_client(), os.environ[eng_runs.START_FUNCTION_ENV],
                               {'action': 'list_kiro_models', 'actor': by,
                                'listing': {'id': begun.id, 'started_at': begun.started_at, 'started_by': sub}},
                               answers=frozenset({'started'}), failed='the Kiro models listing could not be started',
                               again='refresh the models again')
        except ConflictError as refused:
            raise kiro_key.StartRefused(str(refused)) from None
        except ServiceUnavailableError as unreached:
            # (never sent: the connection failed before the ask went out; anything else may have handed it on)
            if isinstance(unreached.__cause__, (EndpointConnectionError, ConnectTimeoutError)):
                raise kiro_key.StartNotSent(str(unreached)) from unreached
            raise
    return start


def _ask(table: Any, kind: str, by: str) -> dict[str, str]:
    """A listing asked for (``kind``), its answer for the route; 503 when the table is out of reach. A deployment that
    names no start function runs no engineering agent: nothing is asked (no lock, no audit row)."""
    if not os.environ.get(eng_runs.START_FUNCTION_ENV, ''):
        return {'status': start_outcome.NOT_STARTED, 'reason': 'this deployment names no engineering start function'}
    sub = get_caller_subject(app.current_event.raw_event)
    try:
        return kiro_key.ask_listing(table, kind=kind, by=by, by_sub=sub, at=datetime.now(UTC), start=_start(by, sub),
                                    listing_id=eng_runs.new_run_id())
    except (ClientError, BotoCoreError) as error:
        logger.warning('engineering: the Kiro models listing could not be asked for', extra=_failed(error))
        raise ServiceUnavailableError('the Kiro models listing could not be asked for: retry') from None


@app.put('/agents/engineering/kiro-key')
@tracer.capture_method(capture_response=False)
def put_engineering_kiro_key():
    """``{key}`` → the key's state: stored (or replaced), audited; 400 for a key off its shape (nothing stored)."""
    by = require_engineering_admin_name(app.current_event.raw_event)
    body = json_object_body(app)
    if set(body) != {'key'}:
        raise ValidationError('the body is {key: <the Kiro API key>}')
    try:
        key = kiro_key.check_key(body['key'])
    except kiro_key.KiroKeyError as refused:
        raise ValidationError(str(refused)) from None
    ssm, name = _store()
    kms_key = _stack_key()
    table = _agents_table()
    try:
        state = kiro_key.store_key(ssm=ssm, table=table, name=name, kms_key=kms_key, key=key, by=by,
                                   by_sub=get_caller_subject(app.current_event.raw_event), at=datetime.now(UTC))
    except kiro_key.KeyUnrecorded as unrecorded:
        raise _unrecorded(unrecorded, 'store') from None
    except (ClientError, BotoCoreError) as error:
        logger.warning('engineering: the Kiro key could not be stored', extra=_failed(error))
        raise ServiceUnavailableError('the Kiro key could not be stored: retry') from None
    # (the key is stored: a listing that cannot be asked for is said in the answer, never a failed store)
    try:
        asked = _ask(table, 'kiro_models.store', by)
    except ServiceUnavailableError as unasked:
        asked = {'status': kiro_key.UNREACHED, 'reason': str(unasked)}
    return {**state.view(), 'listing': asked}


@app.post('/agents/engineering/kiro/refresh')
@tracer.capture_method(capture_response=False)
def refresh_engineering_kiro_models():
    """``{}`` → 202 ``{listing: {status: 'started'}}``: the stored key's models listed again, in a Kiro session of the
    runtime's, audited; 409 while a listing is under way, with no key stored, or when the runtime refuses it (its
    reason); 503 when the runtime or the table is out of reach (the lock given back), or when the start's answer did
    not come back in time (the listing may be under way: its lock kept until it ends or its cap)."""
    by = require_engineering_admin_name(app.current_event.raw_event)
    if json_object_body(app):
        raise ValidationError('the body is {}')
    asked = _ask(_agents_table(), 'kiro_models.refresh', by)
    if asked['status'] == start_outcome.STARTED:
        return Response(status_code=202, content_type='application/json', body=json.dumps({'listing': asked}))
    if asked['status'] == kiro_key.UNREACHED:
        raise ServiceUnavailableError(f"The models were not listed: {asked['reason']}.")
    if asked['status'] == kiro_key.UNKNOWN:
        raise ServiceUnavailableError(f"The runtime didn't answer in time, so {asked['reason']}.")
    raise ConflictError(f"The models were not listed: {asked['reason']}.")


@app.delete('/agents/engineering/kiro-key')
@tracer.capture_method(capture_response=False)
def delete_engineering_kiro_key():
    """→ the key's state, removed: the parameter deleted (whoever stored it), its listing no longer shown (one under
    way keeps its lock), audited."""
    by = require_engineering_admin_name(app.current_event.raw_event)
    ssm, name = _store()
    try:
        state = kiro_key.remove_key(ssm=ssm, table=_agents_table(), name=name, by=by,
                                    by_sub=get_caller_subject(app.current_event.raw_event), at=datetime.now(UTC))
    except kiro_key.KeyUnrecorded as unrecorded:
        raise _unrecorded(unrecorded, 'remove') from None
    except (ClientError, BotoCoreError) as error:
        logger.warning('engineering: the Kiro key could not be removed', extra=_failed(error))
        raise ServiceUnavailableError('the Kiro key could not be removed: retry') from None
    return state.view()


@app.get('/agents/engineering/kiro')
@tracer.capture_method(capture_response=False)
def get_engineering_kiro():
    """→ the key's state and its models' listing (``listed_at``, ``models``), never the key's value."""
    require_engineering_admin_name(app.current_event.raw_event)
    table = _agents_table()
    try:
        return {**kiro_key.read_state(table).view(), **_listing(table)}
    except (ClientError, BotoCoreError) as error:
        logger.warning('engineering: the Kiro key\'s state could not be read', extra=_failed(error))
        raise ServiceUnavailableError('the Kiro key\'s state could not be read: retry') from None
