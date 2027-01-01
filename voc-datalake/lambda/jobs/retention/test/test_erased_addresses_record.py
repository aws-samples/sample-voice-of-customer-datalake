"""voc-retention's half of the erased addresses' record (8.00.00, review retention-04 residual;
shared/erased_addresses.py, jobs/retention/erasure_audit.py ``record_address``): an erasure by email without a source
puts its start and its end under the address's hash, the conductor's check before an approved plan write runs.

In moto, through the handler where the run is the subject.
"""
from __future__ import annotations

from typing import Any, Final

from boto3.dynamodb.conditions import Key

from jobs.retention import erasure_audit, handler
from jobs.retention.test.conftest import erasure_job
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID
from shared import erased_addresses

ADDRESS: Final = 'Rhea@Example.com'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


def _record(aws: dict[str, Any], address: str = ADDRESS) -> list[dict[str, Any]]:
    partition = f'{erased_addresses.PK_PREFIX}{erased_addresses.address_key(address)}'
    return aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(partition))['Items']


def test_an_erasure_by_email_records_its_start_and_its_end_under_the_address(aws, worker_context):
    result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', ADDRESS, legal_basis=BASIS), worker_context)

    assert result['status'] == 'completed'
    rows = _record(aws)
    assert sorted(row['event'] for row in rows) == [erased_addresses.FINISHED, erased_addresses.STARTED]
    assert {row['run_id'] for row in rows} == {result['run_id']}
    # the deployment's job: no workspace, so every plan's check counts it; and never the address itself
    assert all('workspace_id' not in row and ADDRESS.lower() not in str(row).lower() for row in rows)


def test_an_erasure_with_a_source_or_of_another_field_records_nothing(aws):
    run = {'run_id': 'run_1', 'started_at': '2026-12-27T12:00:00+00:00', 'mode': 'erase', 'job_id': JOB_ID,
           erasure_audit.ADDRESS_HASH: erased_addresses.address_key(ADDRESS)}
    erasure_audit.write_started(aws['aggregates'], {**run, 'field': 'email', 'source': 'web'})
    erasure_audit.record_address(aws['aggregates'], {**run, 'field': 'author'}, erased_addresses.FINISHED, 'now')

    assert _record(aws) == []


def test_a_workspace_jobs_rows_name_its_workspace_and_a_repeated_event_is_stored_once(aws):
    run = {'run_id': 'run_1', 'field': 'email', erasure_audit.ADDRESS_HASH: erased_addresses.address_key(ADDRESS),
           'workspace_id': WS}
    erasure_audit.record_address(aws['aggregates'], run, erased_addresses.STARTED, '2026-12-27T12:00:00+00:00')
    erasure_audit.record_address(aws['aggregates'], run, erased_addresses.STARTED, '2026-12-27T12:00:00+00:00')

    [row] = _record(aws)
    assert (row['workspace_id'], row['event'], row['run_id']) == (WS, erased_addresses.STARTED, 'run_1')
