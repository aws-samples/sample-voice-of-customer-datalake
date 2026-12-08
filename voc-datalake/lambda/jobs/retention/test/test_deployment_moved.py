"""``jobs/retention/handler.py`` past the opening of writes (7.461.00, M3-4's refusal, the lead's 05:12 decision (a)):
once M3's mark is there and the freeze row is gone, an erasure that names no workspace and stays the deployment's (by
author, ``source_id``, ``csv_row_id``, or a whole source) fails, named, before it reads or deletes anything: it would
miss default's copies and could reach default's own data (D8). Checked at each invocation, so one that started under
the freeze and resumes after the opening is refused too. An erasure by email (it reaches every workspace), a daily
window (the platform's, over every workspace) and a workspace's own erasure run as before."""
from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import patch

from jobs.retention import form_tests, handler
from jobs.retention.test.conftest import days_ago, erasure_rows
from jobs.retention.test.test_form_tests import JOB_ID, _jane_everywhere, _job, _left, _row, _workspace_job
from jobs.retention.test.test_form_tests_past_the_mark import _active_default
from jobs.retention.test.test_handler import _ids, _profiles, _seed
from jobs.retention.test.test_workspace_erasure import WS
from shared import migration_lock
from shared.migration_freeze import FREEZE_KEY


def _moved(aws, *, frozen: bool = False) -> str:
    """The deployment moved into default (M3's mark names it, default ``active``, its copied test responses jane and
    john), its freeze row still there or lifted (writes open)."""
    ws = _active_default(aws, marked=True)   # under the freeze
    if not frozen:
        aws['workspaces'].delete_item(Key=dict(FREEZE_KEY))
    return ws


def test_after_writes_open_an_erasure_by_name_fails_named_deletes_nothing_and_frees_the_lock(aws, worker_context):
    _jane_everywhere(aws)
    default = _moved(aws)
    before = (_left(aws), _left(aws, default), _left(aws, WS))
    result = handler.handle_event(_job(aws, 'author', 'Jane Doe'), worker_context)
    assert result['status'] == 'failed'
    assert (_left(aws), _left(aws, default), _left(aws, WS)) == before
    job, _audit = erasure_rows(aws, JOB_ID)
    assert 'DeploymentMoved' in job['error']
    assert 'naming the default workspace' in job['error']   # the route past the move (7.469.00)
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def test_after_writes_open_a_whole_source_erasure_is_refused_saying_it_has_no_route_yet(aws, worker_context):
    _jane_everywhere(aws)
    default = _moved(aws)
    result = handler.handle_event(_job(aws, 'source', 'feedback_form', source='feedback_form'), worker_context)
    assert (result['status'], _left(aws, default)) == ('failed', {'jane', 'john'})
    job, _audit = erasure_rows(aws, JOB_ID)
    assert 'a whole-source erasure past the move names the default workspace' in job['error']   # 7.475.00


def test_an_erasure_that_started_under_the_freeze_is_refused_when_it_resumes_after_the_opening(
        aws, worker_context, invoke_mock):
    _moved(aws, frozen=True)
    for n in range(3):
        _row(aws, f'r{n}', submitter_name='Jane Doe')
    worker_context.get_remaining_time_in_millis.return_value = 0   # it hands over after its first page
    with patch.object(form_tests, 'PAGE_SIZE', 1):
        assert handler.handle_event(_job(aws, 'author', 'Jane Doe'), worker_context)['status'] == 'continued'
        payload = invoke_mock.call_args.args[1]
        left = _left(aws)
        assert left   # the first invocation stopped part-way: rows were left for the resume
        aws['workspaces'].delete_item(Key=dict(FREEZE_KEY))   # M3 opens writes meanwhile
        worker_context.get_remaining_time_in_millis.return_value = 900_000
        result = handler.handle_event(payload, worker_context)
    assert result['status'] == 'failed'
    assert _left(aws) == left   # the resumed invocation deleted nothing more
    assert 'DeploymentMoved' in erasure_rows(aws, JOB_ID)[0]['error']


def test_under_the_freeze_a_deployment_erasure_still_runs(aws, worker_context):
    default = _moved(aws, frozen=True)
    result = handler.handle_event(_job(aws, 'author', 'Jane Doe'), worker_context)
    assert (result['status'], _left(aws, default)) == ('completed', {'john'})   # the reach up to the opening


def test_after_writes_open_an_erasure_by_email_runs_as_before(aws, worker_context):
    _jane_everywhere(aws)
    default = _moved(aws)
    result = handler.handle_event(_job(aws, 'email', 'jane@example.com'), worker_context)
    assert result['status'] == 'completed'   # one address is one person: it reaches every workspace, default's too
    assert (_left(aws, WS), _left(aws, default)) == ({'john'}, {'john'})


def test_after_writes_open_a_workspaces_own_erasure_runs(aws, worker_context):
    _jane_everywhere(aws)
    _moved(aws)
    result = handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe'), worker_context)
    assert result['status'] == 'completed'
    assert _left(aws, WS) == {'john'}


def test_after_writes_open_the_daily_window_still_enforces_retention(aws, worker_context):
    _moved(aws)
    _profiles(aws, {'id': 'tickets', 'retention_days': 30})
    _seed(aws, 'old', 'tickets', days_ago(31))
    _seed(aws, 'fresh', 'tickets', days_ago(29))
    result = handler.handle_event({'mode': 'retention'}, worker_context)
    assert (result['status'], result['deleted_items']) == ('completed', 1)   # the platform's window, every workspace
    assert _ids(aws) == {'fresh'}
