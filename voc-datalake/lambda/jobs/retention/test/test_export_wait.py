"""(8.00.00, FX5) The exports phase waits for its last sweep only when the run marked a live export
(jobs/retention/exports.py step 4; docs/source-policies.md, "Workspace items").

Live, every person erasure in a workspace ran about 960 s: the first close of the workspace's exports set
``MARKED_AT`` whether or not it marked any export, and the last sweep waited 16 minutes from it, while the workspace's
one-live-erasure lock answered 409 to any other erasure. Now ``mark_erased`` counts the queued or running exports it
marks, and only such a close starts the wait: a workspace with no export, or only a completed one, is erased with no
sleep; one with a running export still waits as before, its job row saying so (``phase``, ``waiting_until``) and
clearing it after.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

import pytest

from jobs.retention import exports, handler, runs
from jobs.retention.test.conftest import BUCKET
from jobs.retention.test.test_export_erasure import DONE, RUNNING, _export, _statuses
from jobs.retention.test.test_named_workspace_erasure import _job, _job_row
from jobs.retention.test.test_workspace_erasure import JOB_ID, WS, put_workspace_feedback
from shared import export_jobs
from shared.digests import sha256_hex
from shared.ws_repo import WorkspaceScope, ws_table


@pytest.fixture
def late_wait(monkeypatch):
    """The real 16 minutes, and a sleep that records each call and moves the clock instead of waiting; each call also
    runs ``on_sleep`` hooks (a test reads the job row there)."""
    import time_machine

    monkeypatch.setattr(exports, 'LATE_SWEEP_SECONDS', 16 * 60)
    with time_machine.travel(datetime.now(UTC), tick=True) as traveller:
        slept: list[float] = []
        hooks: list[Any] = []

        def sleep(seconds: float) -> None:
            for hook in hooks:
                hook()
            slept.append(seconds)
            traveller.shift(timedelta(seconds=seconds))

        monkeypatch.setattr(exports, '_sleep', sleep)
        yield slept, hooks


def _active(aws: dict[str, Any]) -> None:
    aws['workspaces'].put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'status': 'active'})


def _export_lock(aws: dict[str, Any]) -> dict[str, Any]:
    """The workspace's export lock row: the erasure took it at its close and frees it once its exports are cleared."""
    return aws['aggregates'].get_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': 'LOCK'})['Item']


def _erase_jane(aws: dict[str, Any], worker_context: Any) -> dict[str, Any]:
    put_workspace_feedback(aws, WS, 'f1', author='Jane Doe')
    return handler.handle_event(_job(aws, 'author', 'Jane Doe'), worker_context)


@pytest.mark.parametrize('seeded', [(), ((DONE, 'completed'),), ((DONE, 'erased'), (RUNNING, 'failed'))],
                         ids=['no export', 'a completed export', 'only finished exports'])
def test_a_workspace_erasure_with_no_live_export_takes_no_sleep(aws, worker_context, late_wait, seeded):
    """The live failure: a person's erasure in a workspace with no queued or running export sleeps not at all and
    ends in one invocation; the export lock it took is freed and its job row says no wait."""
    slept, _hooks = late_wait
    _active(aws)
    for export_id, status in seeded:
        _export(aws, WS, export_id, status)
    result = _erase_jane(aws, worker_context)
    assert result['status'] == 'completed'
    assert slept == []
    row = _job_row(aws)
    assert row['status'] == 'completed'
    assert 'waiting_until' not in row
    assert 'released_at' in _export_lock(aws)
    if seeded[:1] == ((DONE, 'completed'),):
        assert _statuses(aws, WS) == {DONE: 'erased'}   # still closed: no link is signed for it


def test_no_live_export_leaves_marked_at_unset_and_clear_does_not_wait(aws, late_wait):
    """``note_workspace`` on a workspace with only a completed export closes it (marked erased) without ``MARKED_AT``,
    and ``clear`` sweeps once, frees the export lock and sleeps not at all."""
    slept, _hooks = late_wait
    _active(aws)
    _export(aws, WS, DONE, 'completed')
    run = runs.new_run({}, 'erase')
    exports.note_workspace(run, WorkspaceScope(WS), aws['aggregates'])
    assert exports.MARKED_AT not in run
    assert exports.MARKED_COUNT not in run
    assert _statuses(aws, WS) == {DONE: 'erased'}
    assert exports.clear(run, aws['s3'], BUCKET, aws['aggregates'], lambda: True) is True
    assert slept == []
    assert exports.MARKED_AT not in run
    assert 'released_at' in _export_lock(aws)


def test_a_workspace_erasure_with_a_running_export_still_waits_and_says_so(aws, worker_context, late_wait):
    """A running export at the close: the wait runs as before (16 minutes from the close, in steps of at most 30 s),
    the job row reads ``phase`` exports and ``waiting_until`` while it sleeps, and loses ``waiting_until`` after.

    The live job er_01a2c65237b4 read ``support_audit_ids`` for 17 minutes: the last phase that recorded progress
    before ``exports``, whose wait wrote nothing to the row until it ended. Here the row's phase is set to that stale
    label first: from the wait's first sleep on it says ``exports``."""
    slept, hooks = late_wait
    _active(aws)
    _export(aws, WS, RUNNING, 'running')
    seen: list[dict[str, Any]] = []
    hooks.append(lambda: seen.append(dict(_job_row(aws))))
    real_clear = exports.clear

    def clear_after_a_stale_phase(run: dict[str, Any], *args: Any, **kwargs: Any) -> bool:
        aws['aggregates'].update_item(Key={'pk': f'WS#{WS}#JOB#erasure', 'sk': JOB_ID},
                                      UpdateExpression='SET phase = :stale',
                                      ExpressionAttributeValues={':stale': 'support_audit_ids'})
        return real_clear(run, *args, **kwargs)

    with patch.object(handler.exports, 'clear', clear_after_a_stale_phase):
        result = _erase_jane(aws, worker_context)
    assert result['status'] == 'completed'
    assert slept
    assert max(slept) <= 30
    assert 15.5 * 60 <= sum(slept) <= 16 * 60 + 1
    assert seen[0]['phase'] == 'exports'
    until = datetime.fromisoformat(str(seen[0]['waiting_until']))
    assert timedelta(minutes=15) < until - datetime.fromisoformat(str(seen[0]['started_at'])) < timedelta(minutes=17)
    assert 'waiting_until' not in _job_row(aws)
    assert _statuses(aws, WS) == {RUNNING: 'erased'}


def test_mark_erased_counts_the_queued_and_running_exports_it_marked(aws):
    """``mark_erased`` answers how many queued or running exports it marked; completed ones are marked, not counted;
    a second call finds nothing left to mark."""
    _active(aws)
    queued = 'ex_01JC3Q8ZK6V7W9X2Y4A5B6C7D3'
    for export_id, status in ((DONE, 'completed'), (RUNNING, 'running'), (queued, 'queued')):
        _export(aws, WS, export_id, status)
    view = ws_table(WorkspaceScope(WS), aws['aggregates'])
    assert export_jobs.mark_erased(view, datetime.now(UTC)) == 2
    assert _statuses(aws, WS) == {DONE: 'erased', RUNNING: 'erased', queued: 'erased'}
    assert export_jobs.mark_erased(view, datetime.now(UTC)) == 0


def test_a_live_export_found_only_at_the_phase_s_own_close_starts_the_wait(aws, late_wait):
    """An export that started after the first close (its lock gone stale) and is marked by the phase's own close
    (step 1) sets ``MARKED_AT`` then: it is waited for too."""
    slept, _hooks = late_wait
    _active(aws)
    run = runs.new_run({}, 'erase')
    exports.note_workspace(run, WorkspaceScope(WS), aws['aggregates'])
    assert exports.MARKED_AT not in run
    _export(aws, WS, RUNNING, 'running')
    assert exports.clear(run, aws['s3'], BUCKET, aws['aggregates'], lambda: True) is True
    assert run[exports.MARKED_COUNT] == 1
    assert 15.5 * 60 <= sum(slept) <= 16 * 60 + 1


def test_the_live_count_is_carried_across_a_hand_over():
    carried = runs.new_run({'run': runs.carried_state({**runs.new_run({}, 'erase'), exports.MARKED_COUNT: 2})},
                           'erase')
    assert carried[exports.MARKED_COUNT] == 2
    for value in (0, -1, True, '2', None):
        assert exports.MARKED_COUNT not in runs.new_run({'run': {'run_id': 'r1', exports.MARKED_COUNT: value}},
                                                        'erase')


def test_each_phase_start_is_logged_without_the_value(aws, worker_context, caplog):
    """One ``retention_phase`` INFO line per phase start, with the phase, the job id and the time since the start;
    never the erased value or its hash."""
    _active(aws)
    with caplog.at_level('INFO'):
        assert _erase_jane(aws, worker_context)['status'] == 'completed'
    lines = [record for record in caplog.records if record.getMessage() == 'retention_phase']
    assert lines
    phases = [getattr(record, 'phase', None) for record in lines]
    assert 'exports' in phases
    assert {getattr(record, 'job_id', None) for record in lines} == {JOB_ID}
    assert all(isinstance(getattr(record, 'elapsed_ms', None), int) for record in lines)
    text = ' '.join(f'{record.__dict__}' for record in lines)
    assert 'Jane Doe' not in text
    assert sha256_hex('Jane Doe') not in text
