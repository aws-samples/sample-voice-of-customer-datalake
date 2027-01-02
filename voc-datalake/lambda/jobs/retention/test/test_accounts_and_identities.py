"""Who an erasure by email finds, and the person's accounts (8.00.00, G64, G120, G79; jobs/retention/accounts.py,
directory.py ``with_identities``, shared/identity_rows.py).

- An account the users API remembered for the address (created, or deleted since) is the person's: its ballots are
  erased even once the user pool names no one.
- The deployment's erasure by email ends its people phases with ``accounts``: the job's record, then one call to the
  users API, then the address's remembered accounts forgotten; a workspace's own erasure never runs it.

In moto, through the handler where the run is the subject.
"""
from __future__ import annotations

import io
import json
from types import SimpleNamespace
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from jobs.retention import accounts, handler
from jobs.retention.test.conftest import erasure_job, erasure_rows
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS
from shared import identity_rows

ADDRESS: Final = 'rhea@example.com'
SUB: Final = '00000000-0000-4000-8000-000000000001'


def test_a_deleted_accounts_ballot_is_erased_by_its_remembered_sub(aws, worker_context):
    """The user pool names no one (the account is gone); the address is remembered for its sub."""
    identity_rows.remember(aws['aggregates'], ADDRESS, SUB, 'u-rhea')
    ballot = {'pk': 'PRIORITIZATION', 'sk': f'BALLOT#row_a#user:{SUB}'}
    aws['aggregates'].put_item(Item={**ballot, 'row_id': 'row_a', 'reviewer': f'user:{SUB}', 'impact': 4})

    result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', ADDRESS, legal_basis=BASIS), worker_context)

    assert result['status'] == 'completed'
    assert 'Item' not in aws['aggregates'].get_item(Key=ballot)
    job, _audit = erasure_rows(aws, JOB_ID)
    assert job['board_ballots_erased'] == 1


def _run() -> dict[str, Any]:
    return {'mode': 'erase', 'field': 'email', 'job_id': JOB_ID, 'run_id': 'run_1', 'legal_basis': BASIS}


def test_the_users_api_deletes_the_accounts_and_the_address_is_forgotten(aws):
    aggregates = aws['aggregates']
    identity_rows.remember(aggregates, ADDRESS, SUB, 'u-rhea')
    invoke = MagicMock(return_value={'status': 'done', 'app_deleted': 1, 'app_refused': 1, 'board_deleted': 1})
    run = _run()

    accounts.erase_accounts(run, aggregates, ADDRESS, 'voc-users-api-test', invoke)

    invoke.assert_called_once_with('voc-users-api-test', {identity_rows.ACCOUNTS_EVENT_KEY: {
        'job_id': JOB_ID, 'value': ADDRESS}})
    assert (run['accounts_deleted'], run['accounts_refused']) == (2, 1)
    assert identity_rows.remembered(aggregates, ADDRESS) == []
    [record] = aggregates.query(KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#accounts'))['Items']
    assert record['sk'] == JOB_ID
    assert ADDRESS not in str(record)
    assert SUB not in str(record)


def test_a_refused_request_fails_the_job_and_forgets_nothing(aws):
    aggregates = aws['aggregates']
    identity_rows.remember(aggregates, ADDRESS, SUB, 'u-rhea')

    with pytest.raises(accounts.AccountsRefused):
        accounts.erase_accounts(_run(), aggregates, ADDRESS, 'voc-users-api-test',
                                MagicMock(return_value={'status': 'refused'}))

    assert identity_rows.remembered(aggregates, ADDRESS) == [{'sub': SUB, 'username': 'u-rhea'}]


def test_a_rerun_of_the_phase_keeps_the_jobs_first_record(aws):
    """The record is put only if new: a rerun (the job run again) finds it and goes on to the users API."""
    aggregates = aws['aggregates']
    invoke = MagicMock(return_value={'status': 'done'})
    for _attempt in range(2):
        accounts.erase_accounts(_run(), aggregates, ADDRESS, 'voc-users-api-test', invoke)

    records = aggregates.query(KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#accounts'))['Items']
    assert [record['sk'] for record in records] == [JOB_ID]
    assert invoke.call_count == 2


def test_a_record_that_cannot_be_written_stops_the_phase_before_the_users_api():
    aggregates = MagicMock()
    aggregates.put_item.side_effect = ClientError(
        {'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}}, 'PutItem')
    invoke = MagicMock()
    with pytest.raises(ClientError):
        accounts.erase_accounts(_run(), aggregates, ADDRESS, 'voc-users-api-test', invoke)
    invoke.assert_not_called()


def _lambda_client(payload: bytes, **response: Any) -> MagicMock:
    client = MagicMock()
    client.invoke.return_value = {'Payload': io.BytesIO(payload), **response}
    return client


def test_the_users_api_is_invoked_synchronously_with_the_payload_as_json():
    client = _lambda_client(b'{"status": "done", "app_deleted": 1}')
    payload = {identity_rows.ACCOUNTS_EVENT_KEY: {'job_id': JOB_ID, 'value': ADDRESS}}

    assert accounts.invoke_users(client)('voc-users-api-test', payload) == {'status': 'done', 'app_deleted': 1}
    client.invoke.assert_called_once_with(FunctionName='voc-users-api-test', InvocationType='RequestResponse',
                                          Payload=json.dumps(payload).encode('utf-8'))


def test_an_empty_answer_reads_as_no_status_and_fails_the_job():
    answer = accounts.invoke_users(_lambda_client(b''))('voc-users-api-test', {})
    assert answer == {}
    with pytest.raises(accounts.AccountsRefused):
        accounts.erase_accounts(_run(), MagicMock(), ADDRESS, 'voc-users-api-test', lambda _name, _payload: answer)


@pytest.mark.parametrize(('payload', 'response'), [
    (b'{"errorMessage": "boom"}', {'FunctionError': 'Unhandled'}),   # the function raised
    (b'["done"]', {}),                                                  # not a JSON object
])
def test_a_function_error_or_an_answer_that_is_no_object_is_refused(payload, response):
    with pytest.raises(accounts.AccountsRefused):
        accounts.invoke_users(_lambda_client(payload, **response))('voc-users-api-test', {})


def test_the_phase_is_the_deployments_erasure_by_email_alone():
    tables = {'projects': object()}
    deployment: Any = SimpleNamespace(run={'mode': 'erase', 'field': 'email'}, owed_only=False, tables=tables)
    own: Any = SimpleNamespace(run={'mode': 'erase', 'field': 'email', 'workspace_id': WS}, owed_only=False,
                               tables=tables)
    by_name: Any = SimpleNamespace(run={'mode': 'erase', 'field': 'author'}, owed_only=False, tables=tables)
    with patch.object(handler, 'USERS_FUNCTION', 'voc-users-api-test'):
        phases: list[str] = handler._phases(deployment)
        assert handler.PHASE_ACCOUNTS in phases
        assert phases.index(handler.PHASE_ACCOUNTS) < phases.index(handler.PHASE_EXPORTS)
        assert handler.PHASE_ACCOUNTS not in handler._phases(own)
        assert handler.PHASE_ACCOUNTS not in handler._phases(by_name)
    assert handler.PHASE_ACCOUNTS not in handler._phases(deployment)
