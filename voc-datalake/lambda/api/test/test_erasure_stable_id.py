"""POST /settings/erasure: an erasure's stable id, which a restart reuses (7.538.00;
api/settings_handler.py ``_new_erasure_job``, ``_continued_erasure``).

An erasure that fails partway (a +1 that kept changing, a wait that ran out) tells the admin to start it again: a
new POST, so a new job and a new job id. The job row now also holds ``erasure_id``: a fresh erasure's is its own job
id; a restart's, when the newest job of the same erasure (the same value hash, field and source) in the same scope
failed, is that job's (or, for a row from before 7.538.00, that job's own id), so the boards' re-key, which keys on
the erasure (jobs/retention/boards.py ``erasure_key_id``), keys a restart alike. A completed, queued or running newest
job, another field, another source or another scope gives a new one. The id is a job id: it holds nothing of the
value, and the job's view shows it so an operator can match a restart to its first job.

In moto, through the route, both paths (the deployment's ``JOB#erasure`` and a workspace's own partition).
"""
from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import pytest
import test_erasure_workspace_routes as routes
from test_erasure_workspace_routes import ADMIN_A, BASIS, DEPLOYMENT_ADMIN, WS_A, WS_B, _partition

world, route = routes.world, routes.route   # (the module's fixtures: moto's tables and the route's caller)

EMAIL: Final = {'field': 'email', 'value': 'dana@example.com', 'legal_basis': BASIS}
FAILED_ID: Final = 'er_000000000001'
FIRST_ID: Final = 'er_000000000000'


def _put(aggregates: Any, ws: str | None, job_id: str, status: str, request: dict[str, str], **extra: str) -> None:
    """A job row as the route writes one, older than any the route makes now (its id's time is 1970)."""
    item = {'pk': _partition(ws), 'sk': job_id, 'job_id': job_id, 'status': status, 'field': request['field'],
            'value_hash': hashlib.sha256(request['value'].encode()).hexdigest(), 'legal_basis': BASIS,
            'created_at': '2026-12-09T10:00:00+00:00', **extra}
    if ws is not None:
        item['workspace_id'] = ws
    aggregates.put_item(Item=item)


def _moments_ago() -> str:
    """A row stamp a minute old: a queued or running job that moved within the hour."""
    return (datetime.now(UTC) - timedelta(minutes=1)).isoformat()


def _started(route, ws: str | None, body: dict[str, str]) -> dict[str, Any]:
    claims = DEPLOYMENT_ADMIN if ws is None else ADMIN_A
    status, answer = route('POST', claims=claims, ws=ws, body=body)
    assert status == 202, answer
    return answer['job']


@pytest.mark.parametrize('ws', [None, WS_A], ids=['deployment', 'workspace'])
class TestARestart:
    def test_after_a_failure_carries_the_failed_jobs_erasure_id(self, world, route, ws):
        aggregates, _, _ = world
        _put(aggregates, ws, FAILED_ID, 'failed', EMAIL, erasure_id=FIRST_ID)

        job = _started(route, ws, EMAIL)

        assert job['job_id'] != FAILED_ID
        assert job['erasure_id'] == FIRST_ID
        assert aggregates.get_item(Key={'pk': _partition(ws), 'sk': job['job_id']})['Item']['erasure_id'] == FIRST_ID

    def test_of_a_job_from_before_takes_that_jobs_own_id(self, world, route, ws):
        aggregates, _, _ = world
        _put(aggregates, ws, FAILED_ID, 'failed', EMAIL)

        assert _started(route, ws, EMAIL)['erasure_id'] == FAILED_ID

    @pytest.mark.parametrize('status', ['completed', 'queued', 'running'])
    def test_after_a_job_not_failed_gets_its_own(self, world, route, ws, status):
        aggregates, _, _ = world
        # (8.01.00, G80) a queued or running job that moved within the hour: live, not stalled
        _put(aggregates, ws, FAILED_ID, status, EMAIL, erasure_id=FIRST_ID, created_at=_moments_ago())

        job = _started(route, ws, EMAIL)

        assert job['erasure_id'] == job['job_id']

    @pytest.mark.parametrize('status', ['queued', 'running'])
    def test_after_a_job_that_stopped_moving_carries_its_erasure_id(self, world, route, ws, status):
        """(8.01.00, G80) A queued or running job whose row has not moved for an hour stopped (its hand-over was
        dropped): the view shows it failed, and a restart continues its erasure as after a failure."""
        aggregates, _, _ = world
        _put(aggregates, ws, FAILED_ID, status, EMAIL, erasure_id=FIRST_ID,
             created_at=(datetime.now(UTC) - timedelta(hours=3)).isoformat(),
             progress_at=(datetime.now(UTC) - timedelta(hours=2)).isoformat())

        assert _started(route, ws, EMAIL)['erasure_id'] == FIRST_ID

    def test_only_the_newest_of_the_same_erasure_counts(self, world, route, ws):
        aggregates, _, _ = world
        _put(aggregates, ws, FIRST_ID, 'failed', EMAIL)
        _put(aggregates, ws, FAILED_ID, 'completed', EMAIL, erasure_id=FIRST_ID)

        job = _started(route, ws, EMAIL)

        assert job['erasure_id'] == job['job_id']

    def test_of_another_value_gets_its_own(self, world, route, ws):
        aggregates, _, _ = world
        _put(aggregates, ws, FAILED_ID, 'failed', {**EMAIL, 'value': 'oscar@example.com'}, erasure_id=FIRST_ID)

        job = _started(route, ws, EMAIL)

        assert job['erasure_id'] == job['job_id']

    def test_of_another_field_gets_its_own(self, world, route, ws):
        aggregates, _, _ = world
        _put(aggregates, ws, FAILED_ID, 'failed', {**EMAIL, 'field': 'author'}, erasure_id=FIRST_ID)

        job = _started(route, ws, EMAIL)

        assert job['erasure_id'] == job['job_id']


def test_a_failure_in_another_scope_is_not_carried(world, route):
    aggregates, _, _ = world
    _put(aggregates, None, FAILED_ID, 'failed', EMAIL, erasure_id=FIRST_ID)
    _put(aggregates, WS_B, 'er_000000000002', 'failed', EMAIL, erasure_id=FIRST_ID)

    job = _started(route, WS_A, EMAIL)

    assert job['erasure_id'] == job['job_id']


@pytest.mark.usefixtures('world')
def test_a_fresh_erasures_id_is_its_job_id_and_holds_nothing_of_the_value(route):
    job = _started(route, None, EMAIL)
    value_hash = hashlib.sha256(EMAIL['value'].encode()).hexdigest()

    assert job['erasure_id'] == job['job_id']
    assert EMAIL['value'] not in job['erasure_id']
    assert value_hash not in job['erasure_id']
    assert value_hash[:12] not in job['erasure_id']
