"""A participant erased by id starts the boards erasure of their stored address (8.01.00, G103;
shared/participant_supports.py, shared/participants_routes.py ``erase_person_route``).

The route reads the person's address before it erases them and starts ONE erasure job of it, limited to the boards'
own source, under the same legal basis and in the same scope, as the settings API starts one: voc-retention then
re-keys their +1s, so a later promote has no address to make a participant of again.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

from shared import participant_supports
from shared.digests import sha256_hex
from shared.exceptions import ConfigurationError, ConflictError, ServiceError
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace import WorkspaceContext

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BASIS = 'GDPR art. 17 request #42'
ADDRESS = 'Rhea@Example.com'


@pytest.fixture
def aggregates(monkeypatch) -> Any:
    monkeypatch.setenv(participant_supports.RETENTION_FUNCTION_ENV, 'voc-retention-test')
    with mock_aws():
        yield create_pk_sk_table('test-aggregates')


def _context() -> WorkspaceContext:
    return WorkspaceContext(ws=WS, role='admin', name='Acme', slug='acme', platform_admin=False, sub='sub-admin')


def _start(aggregates: Any, context: WorkspaceContext | None, invoke: Any) -> dict[str, Any]:
    return participant_supports.start_supports_erasure(aggregates, ADDRESS, legal_basis=BASIS, started_by='ada',
                                                       started_by_sub='sub-ada', context=context, invoke=invoke)


def test_the_deployments_person_starts_a_boards_erasure_of_their_address(aggregates):
    invoke = MagicMock()

    job = _start(aggregates, None, invoke)

    [row] = aggregates.query(KeyConditionExpression=Key('pk').eq('JOB#erasure'))['Items']
    assert row['sk'] == job['job_id']
    assert (row['field'], row['source'], row['status'], row['legal_basis']) == (
        'email', 'feature_requests', 'queued', BASIS)
    assert row['value_hash'] == sha256_hex('rhea@example.com')
    assert (row['origin'], row['started_by'], row['started_by_sub']) == ('participant', 'ada', 'sub-ada')
    assert 'workspace_id' not in row
    assert ADDRESS.lower() not in str(row)
    invoke.assert_called_once_with('voc-retention-test',
                                   {'mode': 'erase', 'job_id': job['job_id'], 'value': 'rhea@example.com'})


def test_a_workspaces_person_starts_one_in_its_own_partition_under_its_lock(aggregates):
    invoke = MagicMock()

    job = _start(aggregates, _context(), invoke)

    rows = {row['sk']: row for row in aggregates.query(
        KeyConditionExpression=Key('pk').eq(f'WS#{WS}#JOB#erasure'))['Items']}
    assert rows[job['job_id']]['workspace_id'] == WS
    assert rows['LOCK']['job_id'] == job['job_id']
    assert invoke.call_args.args[1]['workspace_id'] == WS
    # A second erasure in the workspace meanwhile is refused before anything is written.
    with pytest.raises(ConflictError):
        _start(aggregates, _context(), MagicMock())


def test_a_worker_that_cannot_be_started_fails_the_job(aggregates):
    with pytest.raises(ServiceError):
        _start(aggregates, None, MagicMock(side_effect=RuntimeError('throttled')))

    [row] = aggregates.query(KeyConditionExpression=Key('pk').eq('JOB#erasure'))['Items']
    assert row['status'] == 'failed'


def test_without_the_worker_nothing_is_written(aggregates, monkeypatch):
    monkeypatch.delenv(participant_supports.RETENTION_FUNCTION_ENV)
    with pytest.raises(ConfigurationError):
        _start(aggregates, None, MagicMock())
    assert aggregates.scan()['Items'] == []


def test_the_stored_address_is_the_persons_own():
    assert participant_supports.stored_address({'email': 'Rhea@Example.com', 'email_lc': 'rhea@example.com'}) == \
        'rhea@example.com'
    assert participant_supports.stored_address({'email': ' Kai@Example.com '}) == 'kai@example.com'
    assert participant_supports.stored_address({'email': 7}) is None


def test_the_route_starts_it_before_the_person_is_erased():
    from shared import participants_routes

    order: list[str] = []
    scope = MagicMock(workspace=None, context=None)
    with patch.object(participants_routes, 'require_participants_reader', return_value=scope), \
            patch.object(participants_routes, 'json_object_body', return_value={'legal_basis': BASIS}), \
            patch.object(participants_routes, '_event', return_value={}), \
            patch.object(participants_routes, '_table', return_value=MagicMock()), \
            patch.object(participants_routes, 'get_aggregates_table', return_value=MagicMock()), \
            patch.object(participants_routes, 'get_person', return_value={'email_lc': 'rhea@example.com'}), \
            patch.object(participants_routes, 'start_supports_erasure',
                         side_effect=lambda *_a, **_k: order.append('boards')) as started, \
            patch.object(participants_routes, 'erase_person', side_effect=lambda *_a, **_k: order.append('person')), \
            patch.object(participants_routes, 'actor_from_event', return_value={'sub': 'sub-ada', 'kind': 'admin'}), \
            patch.object(participants_routes, '_sub', return_value='sub-ada'):
        assert participants_routes.erase_person_route('per_0123456789abcdef') == {'success': True}

    assert order == ['boards', 'person']
    assert started.call_args.args[1] == 'rhea@example.com'
    assert started.call_args.kwargs['legal_basis'] == BASIS
