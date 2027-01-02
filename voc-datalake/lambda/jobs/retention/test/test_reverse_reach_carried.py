"""``jobs/retention/handler.py`` (7.469.00, review round 2): a carried ``as_deployment_of`` selects nothing on its own.
On a deployment's job, on an erasure by email, or naming another workspace than the job's, the run fails before it
reads or deletes anything; a retention window drops it (its own file: the reverse reach's tests keep their digests)."""
from __future__ import annotations

from datetime import UTC, datetime

from jobs.retention import handler
from jobs.retention.test.test_form_tests import _jane_everywhere, _job, _left, _workspace_job
from jobs.retention.test.test_reverse_reach import _opened
from jobs.retention.test.test_workspace_erasure import WS
from shared import migration_lock
from shared.migration_mark import MARK_KEY


def _carried(event: dict, ws: str) -> dict:
    return {**event, 'run': {'generation': 1, 'run_id': 'r1', 'started_at': '2026-12-08T09:00:00+00:00',
                             'as_deployment_of': ws}}


def test_a_deployments_job_carried_as_a_defaults_fails_and_deletes_nothing(aws, worker_context):
    _jane_everywhere(aws)
    default = _opened(aws)
    before = (_left(aws), _left(aws, default), _left(aws, WS))
    result = handler.handle_event(_carried(_job(aws, 'author', 'Jane Doe'), WS), worker_context)
    assert result['status'] == 'failed'
    assert (_left(aws), _left(aws, default), _left(aws, WS)) == before


def test_an_erasure_by_email_carried_as_the_deployment_fails(aws, worker_context):
    _jane_everywhere(aws)
    default = _opened(aws)
    event = _carried(_workspace_job(aws, 'email', 'jane@example.com', ws=default), default)
    assert handler.handle_event(event, worker_context)['status'] == 'failed'
    assert 'jane' in _left(aws, WS)


def test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock(aws, worker_context):
    default = _opened(aws)
    migration_lock.take(aws['aggregates'], 'erasure-r1', datetime.now(UTC))   # held since its last hand-over
    aws['workspaces'].delete_item(Key=dict(MARK_KEY))   # the mark gone meanwhile: the setup fails, named
    event = {**_carried(_workspace_job(aws, 'author', 'Jane Doe', ws=default), default)}
    event['run']['run_id'] = 'r1'
    assert handler.handle_event(event, worker_context)['status'] == 'failed'
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None   # released as the deployment's run


def test_a_carried_scope_naming_another_workspace_than_the_job_fails(aws, worker_context):
    _jane_everywhere(aws)
    default = _opened(aws)
    event = _carried(_workspace_job(aws, 'author', 'Jane Doe', ws=default), WS)
    assert handler.handle_event(event, worker_context)['status'] == 'failed'
    assert _left(aws, WS) == {'jane', 'john'}
