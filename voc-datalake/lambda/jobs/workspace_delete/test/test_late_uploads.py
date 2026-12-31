"""A late upload's event (8.00.00, G108; jobs/workspace_delete/late_uploads.py): an upload that lands in a workspace
after its delete passed the ``import_objects`` sweep is removed by the delete, and recorded.

Before this, the file stayed in the import bucket until its 90-day expiry: the trigger only refused to ingest it.
"""
from __future__ import annotations

from typing import Any, Final

import pytest

from jobs.workspace_delete import handler
from jobs.workspace_delete.late_uploads import LATE_UPLOADS_REMOVED, claim_late_sweep
from jobs.workspace_delete.test.conftest import (
    IMPORT_BUCKET,
    OTHER,
    WS,
    Budget,
    World,
    job_row,
    request_job,
    run_to_the_end,
    scanned_rows,
    seed_requested_delete,
)
from shared.late_uploads import late_upload_event

LATE: Final = 's3_import/late-export.csv'


def _late_file(world: World, ws: str = WS, name: str = LATE) -> None:
    world.s3.put_object(Bucket=IMPORT_BUCKET, Key=f'ws/{ws}/{name}', Body=b'text\nLate review\n')


def _keys(world: World, ws: str) -> list[str]:
    listed = world.s3.list_object_versions(Bucket=IMPORT_BUCKET, Prefix=f'ws/{ws}/')
    return sorted(entry['Key'] for part in ('Versions', 'DeleteMarkers') for entry in listed.get(part) or [])


def _audit_rows(world: World) -> list[dict[str, Any]]:
    return [row for row in scanned_rows(world.workspaces)
            if row['pk'] == 'AUDIT#workspace-deletes' and row.get('kind') == LATE_UPLOADS_REMOVED]


def _job(world: World, *, status: str, phase: str, **fields: Any) -> None:
    request_job(world, status=status, phase=phase, generation=7, **fields)


class TestALateUploadIsRemoved:
    @pytest.mark.parametrize(('status', 'phase'), [
        ('completed', 'complete'), ('running', 'import_objects'), ('running', 'verify'), ('failed', 'projects'),
    ])
    def test_a_delete_past_its_import_sweep_removes_every_version_and_records_it(self, world, status, phase):
        _job(world, status=status, phase=phase)
        _late_file(world)
        _late_file(world)  # a second version of the same key
        _late_file(world, OTHER)

        outcome = handler.handle_event(late_upload_event(WS, 1), Budget())

        assert outcome == {'status': 'swept', 'workspace_id': WS, 'objects_deleted': 2, 'uploads_aborted': 0,
                           'complete': True}
        assert _keys(world, WS) == []
        assert _keys(world, OTHER) == [f'ws/{OTHER}/{LATE}']  # another workspace's file is never touched (D8)
        row = job_row(world)
        assert (row['late_upload_sweeps'], row['late_objects_deleted'], row['late_uploads_aborted']) == (1, 2, 0)
        assert (row['status'], row['phase'], row['generation']) == (status, phase, 7)  # no generation claimed
        [audit] = _audit_rows(world)
        assert (audit['workspace_id'], audit['objects_deleted'], audit['complete']) == (WS, 2, True)
        assert LATE not in repr(audit)  # counts, never a key
        world.invoke.assert_not_called()

    def test_an_open_upload_is_aborted(self, world):
        _job(world, status='completed', phase='complete')
        world.s3.create_multipart_upload(Bucket=IMPORT_BUCKET, Key=f'ws/{WS}/{LATE}')

        outcome = handler.handle_event(late_upload_event(WS, 1), Budget())

        assert outcome['uploads_aborted'] == 1
        assert world.s3.list_multipart_uploads(Bucket=IMPORT_BUCKET).get('Uploads') in (None, [])

    def test_a_second_late_event_adds_to_the_counts(self, world):
        _job(world, status='completed', phase='complete')
        _late_file(world)
        handler.handle_event(late_upload_event(WS, 1), Budget())
        _late_file(world, name='s3_import/later.csv')

        handler.handle_event(late_upload_event(WS, 1), Budget())

        row = job_row(world)
        assert (row['late_upload_sweeps'], row['late_objects_deleted']) == (2, 2)
        assert len(_audit_rows(world)) == 2

    def test_a_sweep_out_of_time_says_it_left_objects(self, world):
        _job(world, status='completed', phase='complete')
        _late_file(world)

        outcome = handler.handle_event(late_upload_event(WS, 1), Budget(0))

        assert (outcome['status'], outcome['complete'], outcome['objects_deleted']) == ('swept', False, 0)
        assert _keys(world, WS) == [f'ws/{WS}/{LATE}']
        [audit] = _audit_rows(world)
        assert audit['complete'] is False


class TestALateUploadIsLeftToTheDelete:
    @pytest.mark.parametrize(('status', 'phase'), [
        ('waiting', 'fence'),          # a cancel may still win: the file is then the active workspace's again
        ('failed', 'fence'),           # failed in its fence: cancellable, nothing deleted
        ('cancelled', 'fence'),
        ('running', 'feedback'),       # before its import sweep, which takes the file itself
    ])
    def test_a_delete_that_has_not_reached_its_import_sweep_deletes_nothing(self, world, status, phase):
        _job(world, status=status, phase=phase)
        _late_file(world)

        outcome = handler.handle_event(late_upload_event(WS, 1), Budget())

        assert outcome == {'status': 'not_begun', 'workspace_id': WS}
        assert _keys(world, WS) == [f'ws/{WS}/{LATE}']
        assert 'late_upload_sweeps' not in job_row(world)
        assert _audit_rows(world) == []

    @pytest.mark.parametrize('job', [
        {'status': 'running', 'phase': 'verify', 'discard': True},  # a discard keeps its own sweep
        None,                                                        # no delete job
    ], ids=['a_discard_keeps_its_own_sweep', 'no_delete_job'])
    def test_a_discard_or_no_delete_job_deletes_nothing(self, world, job):
        if job is not None:
            _job(world, **job)
        _late_file(world)

        assert handler.handle_event(late_upload_event(WS, 1), Budget())['status'] == 'not_begun'
        assert _keys(world, WS) == [f'ws/{WS}/{LATE}']

    def test_a_row_naming_another_workspace_is_not_claimed(self, world):
        _job(world, status='completed', phase='complete', workspace_id=OTHER)

        assert claim_late_sweep(world.workspaces, WS, handler.LATE_SWEPT_PHASES) is False


class TestADeleteInOneInvocation:
    def test_a_late_upload_after_its_import_sweep_is_claimed_before_the_delete_ends(self, world, monkeypatch):
        """8.00.00 review (workspace-01): the row's phase was written only by a hand-over or the end, so a delete
        that swept and verified in one invocation read ``credentials`` throughout, and a late upload landing after
        its import sweep was refused (``not_begun``) and left behind (D5). The run now records the phase as it
        reaches the import sweep."""
        event = seed_requested_delete(world)
        claims: list[bool] = []
        real = handler.DeleteRun._verify

        def verify_with_a_late_upload(run: handler.DeleteRun) -> None:
            if not claims:  # the first verify pass: past the import sweep, before the end
                claims.append(claim_late_sweep(world.workspaces, WS, handler.LATE_SWEPT_PHASES))
            real(run)

        monkeypatch.setattr(handler.DeleteRun, '_verify', verify_with_a_late_upload)
        outcomes = run_to_the_end(world, event)

        assert outcomes[-1] == {'status': 'completed', 'workspace_id': WS}
        assert claims == [True]


class TestTheEvent:
    @pytest.mark.parametrize('count', [0, -1, True, '1', 1001, None])
    def test_a_malformed_count_is_ignored(self, world, count):
        _job(world, status='completed', phase='complete')
        _late_file(world)

        outcome = handler.handle_event({'workspace_id': WS, 'late_uploads': count}, Budget())

        assert outcome == {'status': 'ignored'}
        assert _keys(world, WS) == [f'ws/{WS}/{LATE}']

    def test_the_hard_delete_off_refuses_it(self, world, monkeypatch):
        monkeypatch.setenv('WORKSPACE_HARD_DELETE', 'false')
        _job(world, status='completed', phase='complete')
        _late_file(world)

        assert handler.handle_event(late_upload_event(WS, 1), Budget()) == {'status': 'disabled'}
        assert _keys(world, WS) == [f'ws/{WS}/{LATE}']

    def test_the_swept_phases_start_at_the_import_sweep(self):
        assert handler.LATE_SWEPT_PHASES[0] == 'import_objects'
        assert handler.LATE_SWEPT_PHASES[-1] == handler.COMPLETE
        assert 'objects' not in handler.LATE_SWEPT_PHASES  # the raw bucket's sweep comes before it
