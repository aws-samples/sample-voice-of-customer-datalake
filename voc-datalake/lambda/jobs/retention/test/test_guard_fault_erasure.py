"""``jobs/retention/handler.py`` with ``shared/migration_mark.py`` ``FaultyGuard`` (7.496.00, review round 1's S-1):
under M3's freeze with a mark standing, a deployment erasure that meets a ``default`` slug guard row naming no workspace
ends failed, named, its job row saying to restore the guard and leave the mark alone (removing the mark would bring
back the miss), never completing having missed default's copies."""
from __future__ import annotations

from datetime import UTC, datetime

from jobs.retention import handler
from jobs.retention.test.conftest import erasure_rows
from jobs.retention.test.test_form_tests import JOB_ID, _jane_everywhere, _job, _left, _workspace_job
from jobs.retention.test.test_form_tests_past_the_mark import _active_default
from jobs.retention.test.test_reverse_reach import _job_row
from jobs.retention.test.test_workspace_erasure import WS
from shared import migration_lock
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import FaultyGuard, MalformedMark
from shared.platform_workspaces import DEFAULT_GUARD_KEY


def _stopped_before_any_copy(aws, *scopes: str | None) -> None:
    """Each scope's copy of jane still there (None: the deployment's own), the migration lock free: nothing reported
    erased by half."""
    assert all('jane' in _left(aws, scope) for scope in scopes)
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it(aws, worker_context):
    _jane_everywhere(aws)
    default = _active_default(aws, marked=True)   # the freeze and the mark naming default stand
    aws['workspaces'].put_item(Item={**DEFAULT_GUARD_KEY, 'workspace_id': 'not-a-workspace'})   # the guard's fault
    result = handler.handle_event(_job(aws, 'author', 'Jane Doe'), worker_context)
    assert result['status'] == 'failed'
    job, audit = erasure_rows(aws, JOB_ID)
    assert 'FaultyGuard' in job['error']
    assert FaultyGuard.what_to_do in job['error']   # restore the guard, leave the mark as it is
    assert MalformedMark.what_to_do not in job['error']   # never the mark's text: correcting the mark cannot fix this
    assert audit['status'] == 'failed'
    _stopped_before_any_copy(aws, default)


def _defaults_own_job_under_a_broken_guard_fails(aws, worker_context, *, writes_open: bool) -> None:
    """Default's own erasure by name, the guard gone (a hand delete, a restore) while the mark names default, the
    freeze lifted or not: it ends failed, ``FaultyGuard`` named, nothing erased."""
    _jane_everywhere(aws)
    default = _active_default(aws, marked=True)
    if writes_open:
        aws['workspaces'].delete_item(Key=dict(FREEZE_KEY))   # M3 lifted the freeze
    aws['workspaces'].delete_item(Key=dict(DEFAULT_GUARD_KEY))
    result = handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe', ws=default), worker_context)
    assert result['status'] == 'failed'
    assert 'FaultyGuard' in _job_row(aws, default)['error']
    _stopped_before_any_copy(aws, None, default)   # the deployment's original and default's copy


def test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only(aws, worker_context):
    """The reverse reach (7.469.00's ``_as_the_deployment``): with no guard naming a workspace while the mark names
    default, default's job by name would walk default only and miss the deployment's originals; it stops, named."""
    _defaults_own_job_under_a_broken_guard_fails(aws, worker_context, writes_open=False)


def test_another_workspaces_erasure_by_name_is_not_stopped_by_a_broken_guard(aws, worker_context):
    _jane_everywhere(aws)
    _active_default(aws, marked=True)
    aws['workspaces'].delete_item(Key=dict(DEFAULT_GUARD_KEY))
    result = handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe', ws=WS), worker_context)
    assert result['status'] == 'completed'   # the mark names default, not this workspace
    assert _left(aws, WS) == {'john'}


def test_after_writes_open_defaults_own_erasure_under_a_broken_guard_still_ends_failed(aws, worker_context):
    """The reverse reach runs past the opening (until M4's cleanup) and reads the mark whatever the freeze says."""
    _defaults_own_job_under_a_broken_guard_fails(aws, worker_context, writes_open=True)
