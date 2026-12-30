"""A participant erased by id starts the boards erasure of their stored address (8.00.00, G103;
shared/participant_supports.py, shared/participants_routes.py ``erase_person_route``).

The route reads the person's address before it erases them and starts ONE erasure of it, limited to the boards' own
source, under the same legal basis and in the same scope. (Review cdk-02) It starts it through the settings API, as
its caller: one synchronous ``POST /settings/erasure`` with the caller's own claims and the resolved workspace, whose
answer is the route's. The settings route end to end: api/test/test_erasure_participant_origin.py.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest

from shared import participant_supports
from shared.exceptions import (
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    ServiceError,
    ValidationError,
)
from shared.mcp_delegate import DelegationUnavailable, DomainCall, DomainResult
from shared.workspace import WorkspaceContext

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BASIS: Final = 'GDPR art. 17 request #42'
ADDRESS: Final = 'Rhea@Example.com'
CLAIMS: Final = {'sub': 'sub-ada', 'cognito:username': 'ada', 'cognito:groups': 'admins'}
JOB: Final = {'job_id': 'er_0000000000aa', 'status': 'queued'}


@pytest.fixture(autouse=True)
def settings_function(monkeypatch) -> None:
    monkeypatch.setenv(participant_supports.SETTINGS_FUNCTION_ENV, 'voc-settings-api')


def _context() -> WorkspaceContext:
    return WorkspaceContext(ws=WS, role='admin', name='Acme', slug='acme', platform_admin=False, sub='sub-ada')


def _event() -> dict[str, Any]:
    return {'requestContext': {'authorizer': {'claims': {**CLAIMS, 'auth_time': 1700000000}}}}


def _answering(status: int, payload: Any) -> MagicMock:
    return MagicMock(return_value=DomainResult(status_code=status, payload=payload))


def _start(call: Any, context: WorkspaceContext | None = None) -> dict[str, Any]:
    return participant_supports.start_supports_erasure(_event(), ADDRESS, legal_basis=BASIS, context=context,
                                                       call=call)


def test_it_asks_the_settings_api_for_the_boards_erasure_as_its_caller():
    call = _answering(202, {'job': JOB})
    assert _start(call) == JOB
    [domain] = call.call_args.args
    assert domain == DomainCall(function_name='voc-settings-api', method='POST', path='/settings/erasure', body={
        'field': 'email', 'value': 'rhea@example.com', 'source': 'feature_requests', 'legal_basis': BASIS,
        'origin': 'participant'})
    # The caller's own verified claims (text values only), deployment-wide: no workspace header.
    assert call.call_args.kwargs == {'claims': CLAIMS, 'workspace': None}


def test_in_a_workspace_it_names_the_resolved_workspace_never_a_body_field():
    call = _answering(202, {'job': JOB})
    _start(call, _context())
    assert call.call_args.kwargs['workspace'] == WS
    assert 'workspace_id' not in call.call_args.args[0].body


REFUSED: Final = {'success': False, 'error': 'An erasure is running in this workspace', 'running_job': {'job_id': 'x'}}


@pytest.mark.parametrize(('status', 'error'), [
    (409, ConflictError), (403, AuthorizationError), (400, ValidationError), (500, ServiceError),
])
def test_the_settings_answer_is_the_routes(status, error):
    with pytest.raises(error):
        _start(_answering(status, REFUSED))


def test_a_409_keeps_its_message_and_the_running_job():
    with pytest.raises(ConflictError) as refused:
        _start(_answering(409, REFUSED))
    assert (refused.value.message, refused.value.details) == (REFUSED['error'], {'running_job': {'job_id': 'x'}})


def test_an_accepted_answer_without_a_job_is_a_server_error():
    with pytest.raises(ServiceError):
        _start(_answering(202, {'no': 'job'}))


def test_a_settings_api_it_cannot_reach_is_a_server_error():
    with pytest.raises(ServiceError):
        _start(MagicMock(side_effect=DelegationUnavailable('throttled')))


def test_without_the_settings_api_nothing_is_asked(monkeypatch):
    monkeypatch.delenv(participant_supports.SETTINGS_FUNCTION_ENV)
    call = MagicMock()
    with pytest.raises(ConfigurationError):
        _start(call)
    call.assert_not_called()


def test_only_the_boards_erasure_of_an_address_is_a_participants():
    assert participant_supports.is_participant_erasure('email', 'feature_requests') is True
    assert participant_supports.is_participant_erasure('email', 'web') is False
    assert participant_supports.is_participant_erasure('author', 'feature_requests') is False


def test_the_stored_address_is_the_persons_own():
    assert participant_supports.stored_address({'email': 'Rhea@Example.com', 'email_lc': 'rhea@example.com'}) == \
        'rhea@example.com'
    assert participant_supports.stored_address({'email': ' Kai@Example.com '}) == 'kai@example.com'
    assert participant_supports.stored_address({'email': 7}) is None


def _erase_route(start: Any) -> tuple[list[object], Any]:
    from shared import participants_routes

    order: list[str] = []
    scope = MagicMock(workspace=None, context=None)
    with patch.object(participants_routes, 'require_participants_reader', return_value=scope), \
            patch.object(participants_routes, 'json_object_body', return_value={'legal_basis': BASIS}), \
            patch.object(participants_routes, '_event', return_value=_event()), \
            patch.object(participants_routes, '_table', return_value=MagicMock()), \
            patch.object(participants_routes, 'get_person', return_value={'email_lc': 'rhea@example.com'}), \
            patch.object(participants_routes, 'start_supports_erasure', side_effect=start) as started, \
            patch.object(participants_routes, 'erase_person', side_effect=lambda *_a, **_k: order.append('person')), \
            patch.object(participants_routes, 'actor_from_event', return_value={'sub': 'sub-ada', 'kind': 'admin'}):
        try:
            answer = participants_routes.erase_person_route('per_0123456789abcdef')
        except ConflictError:
            answer = 'refused'
    return [*order, answer], started


def test_the_route_starts_it_before_the_person_is_erased():
    order: list[str] = []
    steps, started = _erase_route(lambda *_a, **_k: order.append('boards'))
    assert [*order, *steps] == ['boards', 'person', {'success': True}]
    assert started.call_args.args == (_event(), 'rhea@example.com')
    assert started.call_args.kwargs == {'legal_basis': BASIS, 'context': None}


def test_a_refused_start_leaves_the_person_as_they_are():
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise ConflictError('An erasure is running in this workspace')

    steps, _ = _erase_route(refuse)
    assert steps == ['refused']
