"""``jobs/retention/handler.py`` with ``shared/migration_mark.py`` ``GuardAndMarkFaulty`` (7.496.00, voc-lead's carry
review): the double fault, no guard naming a workspace and a mark naming no workspace id. Nothing tells which
workspace is default, so every reader that meets it stops, named, with the text naming both rows: every workspace's
erasure by a field that stays the deployment's (author, source_id, csv_row_id), the deployment's own erasure, never
a walk that misses default's copies (D5, D8: a delay, never a miss). A workspace's erasure by email keeps its own
walk, which reads neither row."""
from __future__ import annotations

from datetime import UTC, datetime

from jobs.retention import handler
from jobs.retention.test.conftest import erasure_rows
from jobs.retention.test.test_form_tests import JOB_ID, _jane_everywhere, _job, _left, _workspace_job
from jobs.retention.test.test_form_tests_past_the_mark import _active_default
from jobs.retention.test.test_reverse_reach import _job_row
from jobs.retention.test.test_workspace_erasure import WS, WS_TWO
from shared import migration_lock
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO, GuardAndMarkFaulty
from shared.platform_workspaces import DEFAULT_GUARD_KEY


def _the_double_fault(aws) -> str:
    """Jane everywhere, default marked under the freeze, then both rows broken: the guard gone, the mark naming no
    workspace id."""
    _jane_everywhere(aws)
    default = _active_default(aws, marked=True)
    aws['workspaces'].delete_item(Key=dict(DEFAULT_GUARD_KEY))
    aws['workspaces'].put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    return default


def _failed_naming_both(error: str) -> None:
    assert 'GuardAndMarkFaulty' in error
    assert GuardAndMarkFaulty.what_to_do in error   # restore the guard and correct the mark: both rows named


def _each_job_by_name_fails_naming_both(aws, worker_context, *workspaces: str) -> None:
    """Each workspace's erasure by author ends failed, naming both rows, nothing of it erased."""
    for ws in workspaces:
        result = handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe', ws=ws), worker_context)
        assert result['status'] == 'failed', ws
        _failed_naming_both(_job_row(aws, ws)['error'])
        assert 'jane' in _left(aws, ws)   # nothing erased by half


def test_in_the_double_fault_every_workspaces_erasure_by_name_fails_naming_both_rows(aws, worker_context):
    default = _the_double_fault(aws)
    # no workspace can be told apart from default: each one stops
    _each_job_by_name_fails_naming_both(aws, worker_context, WS, WS_TWO, default)
    assert 'jane' in _left(aws)   # the deployment's originals untouched
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def test_after_writes_open_the_double_fault_still_stops_every_erasure_by_name(aws, worker_context):
    """The reverse reach runs past the opening (until M4's cleanup) and reads the mark whatever the freeze says: with
    the freeze lifted, the jobs by name still stop, named; the deployment's own erasure is refused as moved."""
    default = _the_double_fault(aws)
    aws['workspaces'].delete_item(Key=dict(FREEZE_KEY))   # M3 lifted the freeze: writes open
    assert handler.handle_event(_job(aws, 'author', 'Jane Doe'), worker_context)['status'] == 'failed'
    assert 'DeploymentMoved' in erasure_rows(aws, JOB_ID)[0]['error']   # sent to default's job, which names both
    _each_job_by_name_fails_naming_both(aws, worker_context, WS, default)


def test_in_the_double_fault_a_workspaces_erasure_by_email_still_runs(aws, worker_context):
    _the_double_fault(aws)
    result = handler.handle_event(_workspace_job(aws, 'email', 'jane@example.com', ws=WS), worker_context)
    assert result['status'] == 'completed'   # its own walk reads neither row
    assert 'jane' not in _left(aws, WS)


def test_in_the_double_fault_the_deployments_erasure_fails_naming_both_rows(aws, worker_context):
    default = _the_double_fault(aws)
    assert handler.handle_event(_job(aws, 'author', 'Jane Doe'), worker_context)['status'] == 'failed'
    _failed_naming_both(erasure_rows(aws, JOB_ID)[0]['error'])
    assert 'jane' in _left(aws, default)
    assert 'jane' in _left(aws)
