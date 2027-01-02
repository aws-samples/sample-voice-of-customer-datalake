"""voc-retention's half of the erased addresses' record (8.00.00, review retention-04 residual;
shared/erased_addresses.py, jobs/retention/erasure_audit.py ``record_address``): an erasure by email without a source
puts its start and its end under the address's hash, the conductor's check before an approved plan write runs.

In moto, through the handler where the run is the subject.
"""
from __future__ import annotations

import re
from datetime import timedelta
from pathlib import Path
from typing import Any, Final
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key

from jobs.retention import erasure_audit, handler
from jobs.retention.test.conftest import erasure_job
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID
from shared import erased_addresses

ADDRESS: Final = 'Rhea@Example.com'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
INVOKE_SETTINGS: Final = Path(__file__).resolve().parents[3].parent / 'lib' / 'stacks' / 'retention-invoke.ts'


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


def test_a_handed_over_invocation_records_that_the_run_is_alive_before_its_end(aws, worker_context):
    # (REVIEW-3 retention-01) each later invocation's claim: a run killed after it stops counting a bounded time later
    event = {**erasure_job(aws, JOB_ID, 'email', ADDRESS, legal_basis=BASIS),
             'run': {'run_id': 'run_handed', 'started_at': '2026-12-27T12:00:00+00:00', 'generation': 1}}
    result = handler.handle_event(event, worker_context)

    assert result['status'] == 'completed'
    rows = sorted(_record(aws), key=lambda row: row['sk'])
    assert [row['event'] for row in rows] == [erased_addresses.ALIVE, erased_addresses.FINISHED]
    assert {row['run_id'] for row in rows} == {'run_handed'}


def test_the_end_is_recorded_even_when_the_audit_row_cannot_be_written(aws, worker_context):
    # (REVIEW-3 retention-01) write_audit may raise (review_lists.ReviewListsNotRecorded): the end was written after it,
    # so the run counted against every later plan for good
    event = erasure_job(aws, JOB_ID, 'email', ADDRESS, legal_basis=BASIS)
    with patch.object(handler, 'write_audit', side_effect=RuntimeError('audit row refused')), \
            pytest.raises(RuntimeError, match='audit row refused'):
        handler.handle_event(event, worker_context)

    assert sorted(row['event'] for row in _record(aws)) == [erased_addresses.FINISHED, erased_addresses.STARTED]


def test_the_liveness_bound_is_the_workers_timeout_and_event_age_with_a_margin():
    age = re.search(r'RETENTION_MAX_EVENT_AGE_MINUTES = (\d+);', INVOKE_SETTINGS.read_text(encoding='utf-8'))
    assert age is not None
    bound = handler.RUN_DEADLINE + timedelta(minutes=int(age[1]))
    assert bound + timedelta(minutes=5) == erased_addresses.LIVENESS
