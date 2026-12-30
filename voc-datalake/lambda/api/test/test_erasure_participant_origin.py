"""POST /settings/erasure with ``origin: participant`` (8.00.00, review cdk-02; api/settings_handler.py
``_erasure_request``, shared/participant_supports.py): the boards erasure a participant's erasure by id starts through
this route, as its caller. The route keeps the origin on the job row, takes it only on an erasure by email in
``feature_requests``, and its gate is the caller's own: the engagement API's start reaches it end to end (its 202, its
409 while another erasure runs in the workspace, its 403 for a caller who is no member admin there).
"""
from __future__ import annotations

from typing import Any, Final

import pytest
import test_erasure_workspace_routes as routes
from test_erasure_workspace_routes import ADMIN_A, BASIS, DEPLOYMENT_ADMIN, PLATFORM_ADMIN, WS_A, _partition

from shared import participant_supports
from shared.digests import sha256_hex
from shared.exceptions import AuthorizationError, ConflictError
from shared.mcp_delegate import DomainCall, DomainResult
from shared.workspace import WorkspaceContext

world, route = routes.world, routes.route   # (the module's fixtures: moto's tables and the route's caller)

BOARDS: Final = {'field': 'email', 'value': 'rhea@example.com', 'source': 'feature_requests', 'legal_basis': BASIS,
                 'origin': 'participant'}


def _context(ws: str) -> WorkspaceContext:
    return WorkspaceContext(ws=ws, role='admin', name='A', slug='a', platform_admin=False, sub=ADMIN_A['sub'])


def _through(route: Any) -> Any:
    """``call_domain`` answered by the settings route itself (the engagement API's synchronous invoke)."""
    def call(domain: DomainCall, *, claims: dict[str, str], workspace: str | None = None) -> DomainResult:
        assert (domain.function_name, domain.method, domain.path) == ('voc-settings-api', 'POST', '/settings/erasure')
        status, answer = route('POST', claims=claims, ws=workspace, body=domain.body)
        return DomainResult(status_code=status, payload=answer)
    return call


@pytest.mark.parametrize('ws', [None, WS_A], ids=['deployment', 'workspace'])
def test_the_origin_is_kept_on_the_job_row(world, route, ws):
    aggregates, invoke, _ = world
    status, answer = route('POST', claims=DEPLOYMENT_ADMIN if ws is None else ADMIN_A, ws=ws, body=BOARDS)
    assert status == 202, answer
    row = aggregates.get_item(Key={'pk': _partition(ws), 'sk': answer['job']['job_id']})['Item']
    assert (row['origin'], row['field'], row['source'], row['value_hash']) == (
        'participant', 'email', 'feature_requests', sha256_hex('rhea@example.com'))
    invoke.assert_called_once()


@pytest.mark.parametrize('body', [
    {**BOARDS, 'source': 'web'},
    {**BOARDS, 'field': 'author', 'value': 'Rhea'},
    {**BOARDS, 'origin': 'assistant'},
    {key: value for key, value in BOARDS.items() if key != 'source'},
], ids=['another source', 'another field', 'another origin', 'no source'])
def test_the_origin_is_taken_only_on_the_boards_erasure_of_an_address(world, route, body):
    aggregates, invoke, _ = world
    status, answer = route('POST', claims=DEPLOYMENT_ADMIN, body=body)
    assert (status, answer['success']) == (400, False)
    assert aggregates.scan()['Items'] == []
    invoke.assert_not_called()


@pytest.fixture
def settings_function(monkeypatch) -> None:
    monkeypatch.setenv(participant_supports.SETTINGS_FUNCTION_ENV, 'voc-settings-api')


def _event(claims: dict[str, str]) -> dict[str, Any]:
    return {'requestContext': {'authorizer': {'claims': claims}}}


def _start(route: Any, claims: dict[str, str], ws: str | None) -> dict[str, Any]:
    return participant_supports.start_supports_erasure(
        _event(claims), 'Rhea@Example.com', legal_basis=BASIS, context=_context(ws) if ws else None,
        call=_through(route))


@pytest.mark.usefixtures('world', 'settings_function')
class TestTheEngagementStart:
    def test_starts_one_job_as_its_caller_in_the_workspace(self, world, route):
        aggregates, invoke, _ = world
        job = _start(route, ADMIN_A, WS_A)
        row = aggregates.get_item(Key={'pk': _partition(WS_A), 'sk': job['job_id']})['Item']
        assert (row['origin'], row['workspace_id'], row['started_by_sub']) == ('participant', WS_A, ADMIN_A['sub'])
        assert invoke.call_args.args[1]['value'] == 'rhea@example.com'

    def test_another_erasure_running_there_is_its_409_with_the_running_job(self, route):
        first = _start(route, ADMIN_A, WS_A)
        with pytest.raises(ConflictError) as refused:
            _start(route, ADMIN_A, WS_A)
        running = refused.value.details.get('running_job')
        assert isinstance(running, dict)
        assert running['job_id'] == first['job_id']

    def test_a_platform_admin_who_is_only_an_editor_there_is_refused_and_nothing_is_written(self, world, route):
        """(the module's world: PLATFORM_ADMIN is an editor of WS_A; the erasure gate never elevates)"""
        aggregates, invoke, _ = world
        with pytest.raises(AuthorizationError):
            _start(route, PLATFORM_ADMIN, WS_A)
        assert [row for row in aggregates.scan()['Items'] if str(row['sk']).startswith('er_')] == []
        invoke.assert_not_called()
