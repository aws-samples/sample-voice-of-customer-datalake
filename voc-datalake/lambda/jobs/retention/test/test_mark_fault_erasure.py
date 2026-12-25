"""``jobs/retention/handler.py`` with ``shared/migration_mark.py`` ``MalformedMark`` (7.483.00, review round 1's F-2,
F-3, S-2): under M3's freeze, a deployment erasure that meets a cut-over mark naming another workspace than the slug
guard's default ends failed, named, its job row saying what to do, rather than as an unexpected fault that leaves the
row unfinished. It never completes having missed default's copies."""
from __future__ import annotations

from datetime import UTC, datetime

from jobs.retention import handler
from jobs.retention.test.conftest import erasure_rows
from jobs.retention.test.test_form_tests import JOB_ID, _jane_everywhere, _job, _left, _workspace_job
from jobs.retention.test.test_form_tests_past_the_mark import _active_default
from jobs.retention.test.test_reverse_reach import _job_row
from jobs.retention.test.test_workspace_erasure import WS
from shared import migration_lock
from shared.migration_mark import MARK_KEY, MIGRATED_TO, MalformedMark
from shared.platform_workspaces import new_workspace_id


def _a_mark_naming_another_workspace(aws) -> str:
    default = _active_default(aws, marked=True)   # under the freeze, the mark naming default
    aws['workspaces'].put_item(Item={**MARK_KEY, MIGRATED_TO: new_workspace_id()})   # now another workspace
    return default


def test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do(aws, worker_context):
    _jane_everywhere(aws)
    default = _a_mark_naming_another_workspace(aws)
    result = handler.handle_event(_job(aws, 'author', 'Jane Doe'), worker_context)
    assert result['status'] == 'failed'
    job, audit = erasure_rows(aws, JOB_ID)
    assert job['status'] == 'failed'
    assert 'MalformedMark' in job['error']
    assert MalformedMark.what_to_do in job['error']   # the fixed text: ask the operator to correct the mark, then run it again
    assert audit['status'] == 'failed'   # the run is recorded (its one audit row), as any failed run
    assert 'jane' in _left(aws, default)   # the failed run never reached default's copy: nothing reported erased
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None   # the lock released


def test_defaults_erasure_by_name_meeting_a_malformed_mark_ends_failed_never_walking_default_only(aws, worker_context):
    """The reverse reach (7.469.00's ``_as_the_deployment``) reads the mark strictly: a malformed mark is a fault, never
    read as no mark, which would run default's own walk and miss the deployment's originals of its copies."""
    _jane_everywhere(aws)
    default = _active_default(aws, marked=True)
    aws['workspaces'].put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    result = handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe', ws=default), worker_context)
    assert result['status'] == 'failed'
    assert 'MalformedMark' in _job_row(aws, default)['error']   # named, with the fix, in default's own job row
    assert 'jane' in _left(aws)   # the deployment's original untouched: nothing reported erased by half
    assert 'jane' in _left(aws, default)
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def test_a_carried_defaults_run_meeting_a_malformed_mark_ends_failed_named(aws, worker_context):
    _jane_everywhere(aws)
    default = _active_default(aws, marked=True)
    aws['workspaces'].put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    event = {**_workspace_job(aws, 'author', 'Jane Doe', ws=default),
             'run': {'generation': 1, 'run_id': 'r1', 'started_at': '2026-12-08T09:00:00+00:00',
                     'as_deployment_of': default}}   # handed over as the deployment's run before the fault
    assert handler.handle_event(event, worker_context)['status'] == 'failed'
    assert 'MalformedMark' in _job_row(aws, default)['error']   # not the carried-scope ValueError
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def _another_workspaces_erasure_under_a_mark_naming(aws, worker_context, named: str) -> str:
    """WS's erasure by name (WS is not the guard's default), with M3's mark naming ``named``: its status."""
    _jane_everywhere(aws)
    _active_default(aws, marked=True)
    aws['workspaces'].put_item(Item={**MARK_KEY, MIGRATED_TO: named})
    return str(handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe', ws=WS), worker_context)['status'])


def test_another_workspaces_erasure_by_name_is_not_stopped_by_a_malformed_mark(aws, worker_context):
    status = _another_workspaces_erasure_under_a_mark_naming(aws, worker_context, 'not-a-workspace')
    assert status == 'completed'   # the mark concerns the guard's default only
    assert _left(aws, WS) == {'john'}


def test_a_mark_naming_a_workspace_that_is_not_the_guards_never_lets_it_reach_the_deployment(aws, worker_context):
    status = _another_workspaces_erasure_under_a_mark_naming(aws, worker_context, WS)   # well formed, not the guard's
    assert status == 'completed'
    assert _left(aws, WS) == {'john'}   # its own walk
    assert 'jane' in _left(aws)   # the deployment's own items never reached at another workspace's request


def test_an_erasure_by_email_meeting_it_ends_failed_too(aws, worker_context):
    _jane_everywhere(aws)
    _a_mark_naming_another_workspace(aws)
    result = handler.handle_event(_job(aws, 'email', 'jane@example.com'), worker_context)
    assert result['status'] == 'failed'
    assert 'MalformedMark' in erasure_rows(aws, JOB_ID)[0]['error']
