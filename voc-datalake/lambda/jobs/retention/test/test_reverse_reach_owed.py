"""``jobs/retention/handler.py`` (7.469.00, review round 3's commit review): what a default's job run as the
deployment's scope owes besides its deletes. Both data versions move (the deployment's, whose originals went, and
default's, whose copies went); it waits for the migration lock with its own one-erasure lock renewed; and it owes the
engineering lineage as the deployment's run does (its own file: the reverse reach's tests keep their digests)."""
from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import patch

from jobs.retention import engineering_lineage, handler, migration_hold
from jobs.retention.runs import AS_DEPLOYMENT_OF, JOB_WORKSPACE_FIELD, MODE_ERASE
from jobs.retention.test.conftest import put_feedback
from jobs.retention.test.test_form_tests import JOB_ID, _jane_everywhere, _workspace_job
from jobs.retention.test.test_reverse_reach import _opened
from jobs.retention.test.test_workspace_erasure import WS, put_workspace_feedback
from shared import migration_lock
from shared.erasure_jobs import acquire_workspace_lock
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope

LONG_AGO = datetime(2026, 1, 1, tzinfo=UTC)


def _versions(aws) -> dict[str, int]:
    return {row['pk']: row['v'] for row in aws['aggregates'].scan()['Items'] if row['sk'] == 'data_version'}


def test_past_the_mark_defaults_job_moves_both_data_versions(aws, worker_context):
    _jane_everywhere(aws)
    default = _opened(aws)
    put_feedback(aws, 'f1', author='Jane Doe')   # the deployment's original review
    put_workspace_feedback(aws, default, 'f1', author='Jane Doe')   # default's copy of it
    result = handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe', ws=default), worker_context)
    assert result['status'] == 'completed'
    versions = _versions(aws)
    assert versions.get(f'WS#{default}#METRIC#meta') == 1   # default's copies went: its readers' caches move on
    assert versions.get('METRIC#meta', 0) >= 1   # the deployment's originals went too
    assert f'WS#{WS}#METRIC#meta' not in versions   # another workspace's untouched


def test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock(
        aws, worker_context, invoke_mock):
    default = _opened(aws)
    acquire_workspace_lock(aws['aggregates'], WorkspaceScope(default), JOB_ID, LONG_AGO)
    migration_lock.take(aws['aggregates'], 'another-run', datetime.now(UTC))   # M3's run, say, holds it
    with patch.object(migration_hold.time, 'sleep'):
        result = handler.handle_event(_workspace_job(aws, 'author', 'Jane Doe', ws=default), worker_context)
    assert result['status'] == 'waiting'
    lock = aws['aggregates'].get_item(Key={'pk': f'WS#{default}#JOB#erasure', 'sk': 'LOCK'})['Item']
    assert lock['locked_at'] > LONG_AGO.isoformat()   # renewed while it waits, not left to go stale
    assert 'released_at' not in lock
    assert invoke_mock.called   # handed over to wait again


def test_a_defaults_job_run_as_the_deployments_owes_the_engineering_lineage():
    flipped = {'mode': MODE_ERASE, JOB_WORKSPACE_FIELD: WS, AS_DEPLOYMENT_OF: WS}
    assert engineering_lineage.has_work(flipped)   # it deletes the deployment's reviews, which engineering runs cite
    # (8.00.00 per workspace) a workspace's own erasure has the work in its own engineering scope, never another's
    own = {'mode': MODE_ERASE, WORKSPACE_FIELD: WS}
    assert engineering_lineage.has_work(own)
    assert engineering_lineage.fixed_scopes(own) == (WS,)
    assert engineering_lineage.fixed_scopes(flipped) == engineering_lineage.walked_scopes()
