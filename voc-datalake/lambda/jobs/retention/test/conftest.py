"""Fixtures for the retention / erasure worker: moto feedback + aggregates tables
and a versioned raw bucket, so deletes (and every object version) are real."""
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from moto import mock_aws

from jobs.retention import exports, handler, item_walk, runs
from shared.briefing_citations import BACKFILL_DONE, BACKFILL_KEY
from shared.digests import sha256_hex
from shared.indexes import FEATURE_REQUESTS_LISTING_INDEX
from shared.retention import ERASURE_JOB_PK
from shared.test.moto_s3 import create_versioned_bucket
from shared.test.moto_tables import (
    create_feedback_table_by_date_and_id,
    create_pk_sk_table,
    create_projects_table_with_type_index,
    create_table_with_gsi1,
    create_workspaces_table_with_listing_index,
    mark_review_registries_backfilled,
)

BUCKET = handler.RAW_DATA_BUCKET or 'test-raw-data-bucket'
RADAR_TABLE = handler.RADAR_TABLE or 'test-radar'
PROJECTS_TABLE = handler.PROJECTS_TABLE or 'test-projects'
FEATURE_REQUESTS_TABLE = handler.FEATURE_REQUESTS_TABLE or 'test-feature-requests'
WORKSPACES_TABLE = handler.WORKSPACES_TABLE or 'test-workspaces'
JOBS_TABLE = handler.JOBS_TABLE or 'test-jobs'


NOBODY_POOL = 'us-east-1_NoAccounts'
#: The briefs' citation index backfill's row, done (the ``aws`` fixture's).
BRIEF_CITATIONS_BACKFILLED = {**BACKFILL_KEY, BACKFILL_DONE: True, 'step_no': 1}


class NobodyDirectory:
    """A user pool in which no address names an account: ``AdminGetUser`` answers as Cognito does for one."""

    def admin_get_user(self, *, UserPoolId: str, Username: str) -> dict[str, Any]:
        del UserPoolId, Username
        raise ClientError({'Error': {'Code': 'UserNotFoundException', 'Message': 'User does not exist.'}},
                          'AdminGetUser')


def days_ago(days: int) -> str:
    return (datetime.now(UTC).date() - timedelta(days=days)).isoformat()


def put_feedback(aws: dict[str, Any], feedback_id: str, source: str = 'web', **extra: Any) -> None:
    """One stored review of ``source``, processed yesterday (its ``source_id`` is its id)."""
    aws['feedback'].put_item(Item={'pk': f'SOURCE#{source}', 'sk': f'FEEDBACK#{feedback_id}',
                                   'feedback_id': feedback_id, 'source_id': feedback_id, 'source_platform': source,
                                   'date': days_ago(1), **extra})


def raw_keys(aws: dict[str, Any]) -> set[str]:
    """Every key in the raw bucket that still has a version holding data."""
    page = aws['s3'].list_object_versions(Bucket=BUCKET)
    return {entry['Key'] for entry in page.get('Versions', [])}


def version_count(aws: dict[str, Any], prefix: str) -> int:
    """How many versions and delete markers the raw bucket holds under ``prefix`` (a key: its own and any longer
    key's)."""
    page = aws['s3'].list_object_versions(Bucket=BUCKET, Prefix=prefix)
    return len(page.get('Versions', [])) + len(page.get('DeleteMarkers', []))


def erasure_job(aws: dict[str, Any], job_id: str, field: str, value: str, **row: Any) -> dict[str, Any]:
    """A queued erasure job row (its ``row`` fields, None left out), and the invoke event that runs it."""
    item = {'pk': ERASURE_JOB_PK, 'sk': job_id, 'job_id': job_id, 'status': 'queued', 'field': field,
            'value_hash': sha256_hex(value)}
    item.update({name: given for name, given in row.items() if given is not None})
    aws['aggregates'].put_item(Item=item)
    return {'mode': 'erase', 'job_id': job_id, 'value': value}


class DeploymentJobs:
    """A suite's deployment erasure jobs (``erasure_job``), each under its ``job_id`` with its legal ``basis``."""

    def __init__(self, job_id: str, basis: str):
        self.job_id, self.basis = job_id, basis

    def __call__(self, aws: dict[str, Any], field: str, value: str, source: str | None = None) -> dict[str, Any]:
        return erasure_job(aws, self.job_id, field, value, legal_basis=self.basis, source=source)


def deployment_job_row(aws: dict[str, Any], job_id: str) -> dict[str, Any]:
    """The deployment's erasure job row ``job_id`` (``JOB#erasure``)."""
    return aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': job_id})['Item']


def erasure_rows(aws: dict[str, Any], job_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """``(job row, the one audit row)`` after a run."""
    job = deployment_job_row(aws, job_id)
    audits = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(runs.AUDIT_PK))['Items']
    assert len(audits) == 1
    return job, audits[0]


@pytest.fixture
def aws():
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        s3 = create_versioned_bucket(BUCKET)
        # With gsi1-by-date and gsi4-by-feedback-id, as core-stack.ts: a workspace's erasure finds its items by them
        # (7.96.00, item_walk.py); a row without their keys is on neither, as in DynamoDB.
        feedback = create_feedback_table_by_date_and_id(handler.FEEDBACK_TABLE, resource)
        aggregates = create_pk_sk_table(handler.AGGREGATES_TABLE, resource)
        radar = create_pk_sk_table(RADAR_TABLE, resource)
        # With gsi1-by-type, as core-stack.ts (the stores write it; the deployment's walks read PROJECT_IDS, 7.48.00).
        projects = create_projects_table_with_type_index(PROJECTS_TABLE, resource)
        # A backfilled deployment (7.93.00, 3g-d2: the deployment's walks require the marker; a test of the refusal
        # deletes it).
        mark_review_registries_backfilled(projects)
        # And the briefs' citation index backfilled (8.00.00, W7b: brief_backfill.py; the backfill's own tests remove
        # the row), so a run's first phase reads that one row and scans nothing.
        aggregates.put_item(Item={**BRIEF_CITATIONS_BACKFILLED})
        # With its listing index, as core-stack.ts: a workspace's own erasure finds its requests by it (7.506.00).
        feature_requests = create_table_with_gsi1(resource, FEATURE_REQUESTS_TABLE, FEATURE_REQUESTS_LISTING_INDEX)
        # With its listing-by-id index, as core-stack.ts: the walk of every workspace pages it (8.00.00, W7b).
        workspaces = create_workspaces_table_with_listing_index(WORKSPACES_TABLE, resource)
        # voc-jobs (8.00.00, G75): both lineage passes read each project's jobs partition (lineage_jobs.py), so every
        # erasure here walks it, empty unless a test puts a persona job there (test_lineage_fields.py).
        jobs = create_pk_sk_table(JOBS_TABLE, resource)
        with patch.object(handler, 'get_dynamodb_resource', return_value=resource), \
                patch.object(handler, 'get_s3_client', return_value=s3), \
                patch.object(handler, 'RAW_DATA_BUCKET', BUCKET), \
                patch.object(handler, 'RADAR_TABLE', RADAR_TABLE), \
                patch.object(handler, 'PROJECTS_TABLE', PROJECTS_TABLE), \
                patch.object(handler, 'FEATURE_REQUESTS_TABLE', FEATURE_REQUESTS_TABLE), \
                patch.object(handler, 'WORKSPACES_TABLE', WORKSPACES_TABLE), \
                patch.object(handler, 'JOBS_TABLE', JOBS_TABLE), \
                patch.object(handler, 'CONVERSATIONS_TABLE', ''), patch.object(handler, 'MEMORY_TABLE', ''), \
                patch.object(handler, 'AGENTS_TABLE', ''), \
                patch.object(handler, 'USER_POOL_ID', NOBODY_POOL), \
                patch.object(handler, 'get_cognito_idp_client', return_value=NobodyDirectory()):
            # No voc-conversations or voc-memory (lambda/conftest.py names the former for the whole suite): an erasure
            # by email deletes a resolved person's own rows there only in test_person_own_data.py (8.00.00, W7b).
            # No voc-agents either, whatever another suite's conftest set (lambda/agents/test/conftest.py names it at
            # collection, so a whole run imports this handler with it): its walks (the people fields, 8.00.00 G90's
            # run journals) run where a test makes the table and names it (test_agent_people_fields.py, the
            # engineering tests).
            # A user pool that names nobody (7.170.00): every erasure by email walks the prioritization boards'
            # ballots phase (walked, complete, nothing changed). A test that needs accounts names its own pool
            # (test_board_ballots.py's ``pool``, the engineering tests' ``engineering``); one with no pool patches
            # ``USER_POOL_ID`` empty.
            yield {'feedback': feedback, 'aggregates': aggregates, 'radar': radar, 'projects': projects, 's3': s3,
                   'feature_requests': feature_requests, 'workspaces': workspaces, 'jobs': jobs}


@pytest.fixture(autouse=True)
def _no_recheck_settle(monkeypatch):
    """(8.00.00, G96) A workspace walk's re-read waits for the index's replication lag; moto has none."""
    monkeypatch.setattr(item_walk, 'RECHECK_SETTLE_SECONDS', 0)


@pytest.fixture(autouse=True)
def no_late_export_sweep_wait(monkeypatch):
    """(8.00.00, G88) The exports phase's last sweep runs at once in every test (exports.py ``LATE_SWEEP_SECONDS``);
    test_export_erasure.py's late sweep cases set the real wait back."""
    monkeypatch.setattr(exports, 'LATE_SWEEP_SECONDS', 0)


@pytest.fixture
def late_wait(monkeypatch):
    """(8.00.00, G88) The real 16 minutes, and a sleep that records each call and moves the clock (time_machine) instead
    of waiting (test_export_erasure.py, test_export_wait.py)."""
    import time_machine

    monkeypatch.setattr(exports, 'LATE_SWEEP_SECONDS', 16 * 60)
    with time_machine.travel(datetime.now(UTC), tick=True) as traveller:
        slept: list[float] = []

        def sleep(seconds: float) -> None:
            slept.append(seconds)
            traveller.shift(timedelta(seconds=seconds))

        monkeypatch.setattr(exports, '_sleep', sleep)
        yield slept


@pytest.fixture
def invoke_mock():
    mock = MagicMock()
    with patch.object(handler, 'invoke_lambda_async', mock):
        yield mock


@pytest.fixture
def worker_context():
    context = MagicMock()
    context.function_name = 'voc-retention'
    context.get_remaining_time_in_millis.return_value = 900_000
    return context


@pytest.fixture
def three_a_page():
    """Pages of three rows, so a few items make several pages."""
    with patch.object(handler, 'PAGE_SIZE', 3):
        yield
