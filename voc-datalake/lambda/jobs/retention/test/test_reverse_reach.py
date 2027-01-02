"""``jobs/retention/handler.py`` (7.469.00, the reverse reach, the Mac's 08:51 (A)): past M3's mark, a job naming the
marked default runs as the deployment's scope with default as its copy. It reaches the deployment's old keys (the
originals of default's copies, until M4's cleanup) and default's own items; its job row stays default's; it is not
refused past the move. A job naming any other workspace, and default's job before the mark, are unchanged."""
from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import patch

from boto3.dynamodb.conditions import Key

from jobs.retention import form_tests, handler, runs
from jobs.retention.test.test_form_tests import JOB_ID, _jane_everywhere, _left, _row, _workspace_job
from jobs.retention.test.test_form_tests_past_the_mark import _active_default
from jobs.retention.test.test_workspace_erasure import WS
from shared import migration_lock
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY

JOB_PK = 'WS#{ws}#JOB#erasure'


def _job_row(aws, ws: str) -> dict:
    return aws['aggregates'].get_item(Key={'pk': JOB_PK.format(ws=ws), 'sk': JOB_ID})['Item']


def _opened(aws) -> str:
    """Default marked (the mark names it), active, writes open (the freeze lifted)."""
    default = _active_default(aws, marked=True)
    aws['workspaces'].delete_item(Key=dict(FREEZE_KEY))
    return default


def _handed_over_once(aws, worker_context, invoke_mock, default: str, meanwhile=None) -> str:
    """Default's job by name, handed over after its first page (``meanwhile`` run between), then resumed: its status."""
    worker_context.get_remaining_time_in_millis.return_value = 0
    with patch.object(form_tests, 'PAGE_SIZE', 1):
        assert handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe', ws=default),
                                    worker_context)['status'] == 'continued'
        payload = invoke_mock.call_args.args[1]
        if meanwhile is not None:
            meanwhile()
        worker_context.get_remaining_time_in_millis.return_value = 900_000
        return str(handler.handle_event(payload, worker_context)['status'])


def test_past_the_mark_defaults_job_reaches_the_deployments_old_keys_and_defaults_own(aws, worker_context):
    _jane_everywhere(aws)
    default = _opened(aws)
    result = handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe', ws=default), worker_context)
    assert result['status'] == 'completed'
    assert (_left(aws), _left(aws, default)) == ({'john'}, {'john'})   # the deployment's original and default's copy
    assert _left(aws, WS) == {'jane', 'john'}   # no other workspace: a name is not unique
    assert _job_row(aws, default)['status'] == 'completed'   # its row stays default's
    [audit] = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(runs.AUDIT_PK))['Items']
    assert (audit.get('job_workspace_id'), audit.get('as_deployment_of')) == (default, default)   # D4: whose job


def test_past_the_mark_defaults_job_is_not_refused_as_the_deployments_would_be(aws, worker_context):
    default = _opened(aws)
    _defaults_job_completes_beside_the_deployments_jane(aws, worker_context, default)
    assert 'error' not in _job_row(aws, default)
    assert 'deployments' not in _left(aws)   # it ran, and reached the deployment's own row


def test_before_the_mark_defaults_job_walks_default_only(aws, worker_context):
    default = _active_default(aws, marked=False)
    _defaults_job_completes_beside_the_deployments_jane(aws, worker_context, default)
    assert (_left(aws), _left(aws, default)) == ({'deployments'}, {'john'})   # the deployment's untouched


def _defaults_job_completes_beside_the_deployments_jane(aws, worker_context, default: str) -> None:
    """A test response of the deployment's from Jane Doe, then default's own erasure of her name, which completes."""
    _row(aws, 'deployments', submitter_name='Jane Doe')
    result = handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe', ws=default), worker_context)
    assert result['status'] == 'completed'


def test_past_the_mark_another_workspaces_job_walks_that_workspace_only(aws, worker_context):
    _jane_everywhere(aws)
    default = _opened(aws)
    result = handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe', ws=WS), worker_context)
    assert result['status'] == 'completed'
    assert (_left(aws, WS), _left(aws, default)) == ({'john'}, {'jane', 'john'})
    assert 'jane' in _left(aws)   # the deployment's own untouched


def test_a_job_begun_before_the_mark_is_refused_named_when_it_resumes_after(aws, worker_context, invoke_mock):
    default = _active_default(aws, marked=False)
    for n in range(3):
        _row(aws, f'd{n}', ws=default, submitter_name='Jane Doe')
    _row(aws, 'deployments', submitter_name='Jane Doe')
    def mark_lands() -> None:
        aws['workspaces'].put_item(Item={**MARK_KEY, 'migrated_to': default})

    status = _handed_over_once(aws, worker_context, invoke_mock, default, meanwhile=mark_lands)
    assert status == 'failed'   # never completed with a miss
    assert 'DefaultJobBegunBeforeTheMark' in _job_row(aws, default)['error']
    assert 'deployments' in _left(aws)


def test_past_the_mark_defaults_job_handed_over_still_reaches_the_old_keys_and_frees_the_lock(
        aws, worker_context, invoke_mock):
    default = _opened(aws)
    for n in range(3):
        _row(aws, f'r{n}', submitter_name='Jane Doe')   # the deployment's originals, three pages
    assert _handed_over_once(aws, worker_context, invoke_mock, default) == 'completed'
    assert not {'r0', 'r1', 'r2'} & _left(aws)   # every page of the deployment's, after the hand-over too
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def test_past_the_mark_defaults_erasure_by_email_keeps_its_own_walk(aws, worker_context):
    _jane_everywhere(aws)
    default = _opened(aws)
    result = handler.handle_event(_workspace_job(aws, 'email', 'jane@example.com', ws=default), worker_context)
    assert result['status'] == 'completed'
    assert _left(aws, default) == {'john'}
    assert 'jane' in _left(aws, WS)   # never every workspace's: run as the deployment, email would reach them all
