"""voc-retention and the quarantine (8.00.00, G210; TENETS.md D5; jobs/retention/quarantine.py), on moto.

A redact source's message a plugin ingestor kept before it dropped it (shared/quarantine.py) is a copy of a review,
so every run that deletes reviews reaches it, every version of it: a retention window (by the key's day, in the
deployment's place and every listed workspace's), an erasure by email (wherever it is), by author, source id or CSV
row (the deployment's place, or a named workspace's own), and a whole-source erasure (the job's scope's source only).
A body that cannot be read fails the job, named; a key of no quarantine's shape is left.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from jobs.retention import handler, quarantine
from jobs.retention.test.conftest import BUCKET, erasure_job, erasure_rows
from jobs.retention.test.test_named_workspace_erasure import _job as _named_job
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, WS_TWO
from shared.quarantine import quarantine_message
from shared.raw_versions import Connector
from shared.test.source_profile_fixtures import put_moved_windows
from shared.ws_repo import WorkspaceScope

CONNECTOR: Final = Connector('test_source', '1.0.0')
JANE_EMAIL: Final = 'jane@example.com'
#: A completed export's id, in the shape shared/export_jobs.py ``is_export_id`` reads (any other is skipped).
EXPORT_ID: Final = 'ex_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
OLD: Final = datetime.now(UTC) - timedelta(days=400)
NEW: Final = datetime.now(UTC) - timedelta(days=1)


def _keep(aws, item_id: str, *, ws: str | None = None, source: str = 'web', at: datetime = NEW,
          **fields: Any) -> str:
    """One quarantined message (``fields`` beside its id, source and text) in ``ws``'s place (the deployment's for
    None), kept ``at``; its key."""
    message = {'id': item_id, 'source_platform': source, 'text': 'Late again.', 'created_at': NEW.isoformat(),
               'pii_policy_applied': 'redact', **fields}
    scope = WorkspaceScope(ws) if ws is not None else None
    return quarantine_message(aws['s3'], BUCKET, message, 'InvalidMessageContents', CONNECTOR, scope, now=at)


def _versions(aws, key: str) -> int:
    page = aws['s3'].list_object_versions(Bucket=BUCKET, Prefix=key)
    return len(page.get('Versions', [])) + len(page.get('DeleteMarkers', []))


def _listed(aws, *workspaces: str) -> None:
    for n, ws in enumerate(workspaces):
        _list_workspace(aws, ws, f'Workspace {n}')


class TestARetentionWindow:
    def test_it_deletes_a_retained_sources_old_messages_in_every_place_and_keeps_the_rest(self, aws, worker_context):
        put_moved_windows(aws['aggregates'], [{'id': 'web', 'retention_days': 30, 'retention_legal_basis': BASIS}])
        _listed(aws, WS, WS_TWO)
        gone = [_keep(aws, 'old', at=OLD), _keep(aws, 'old', ws=WS, at=OLD), _keep(aws, 'old', ws=WS_TWO, at=OLD)]
        kept = [_keep(aws, 'new'), _keep(aws, 'new', ws=WS), _keep(aws, 'other_old', source='tickets', at=OLD)]

        result = handler.handle_event({'mode': 'retention'}, worker_context)

        assert result['status'] == 'completed'
        assert [_versions(aws, key) for key in gone] == [0, 0, 0]
        assert [_versions(aws, key) for key in kept] == [1, 1, 1]
        assert result['deleted_objects'] == 3


class TestAnErasureByEmail:
    def test_the_deployments_job_reaches_every_place_every_version(self, aws, worker_context):
        _listed(aws, WS)
        mine = [_keep(aws, 'a', metadata={'email': JANE_EMAIL}), _keep(aws, 'b', ws=WS, metadata={'email': JANE_EMAIL})]
        others = [_keep(aws, 'c', metadata={'email': 'john@example.com'}), _keep(aws, 'd', ws=WS)]
        # A version hidden behind a delete marker is reached too.
        aws['s3'].delete_object(Bucket=BUCKET, Key=mine[0])

        result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', JANE_EMAIL, legal_basis=BASIS),
                                      worker_context)

        assert result['status'] == 'completed'
        assert [_versions(aws, key) for key in mine] == [0, 0]
        assert [_versions(aws, key) for key in others] == [1, 1]
        job, audit = erasure_rows(aws, JOB_ID)
        assert job['deleted_objects'] == audit['deleted_objects'] == 2

    def test_a_workspaces_message_it_deletes_marks_that_workspaces_exports_erased(self, aws, worker_context):
        """An export holds every object under ws/{ws}/: the workspace is noted before its message goes (exports.py)."""
        _listed(aws, WS, WS_TWO)
        for ws in (WS, WS_TWO):
            aws['workspaces'].put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'status': 'active'})
            aws['aggregates'].put_item(Item={'pk': f'WS#{ws}#JOB#export', 'sk': EXPORT_ID, 'export_id': EXPORT_ID,
                                             'status': 'completed', 'workspace_id': ws})
        _keep(aws, 'b', ws=WS, metadata={'email': JANE_EMAIL})

        result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', JANE_EMAIL, legal_basis=BASIS),
                                      worker_context)

        assert result['status'] == 'completed'
        statuses = [aws['aggregates'].get_item(Key={'pk': f'WS#{ws}#JOB#export', 'sk': EXPORT_ID})['Item']['status']
                    for ws in (WS, WS_TWO)]
        assert statuses == ['erased', 'completed']


class TestTheOtherFields:
    def test_an_erasure_by_author_stays_the_deployments(self, aws, worker_context):
        _listed(aws, WS)
        mine = _keep(aws, 'a', author='Jane Doe')
        workspace = _keep(aws, 'a', ws=WS, author='Jane Doe')

        result = handler.handle_event(erasure_job(aws, JOB_ID, 'author', 'Jane Doe', legal_basis=BASIS),
                                      worker_context)

        assert result['status'] == 'completed'
        assert (_versions(aws, mine), _versions(aws, workspace)) == (0, 1)

    def test_an_erasure_by_source_id_is_judged_on_the_key_and_its_source(self, aws, worker_context):
        mine = _keep(aws, '12345', source='tickets')
        kept = [_keep(aws, '12345', source='web'), _keep(aws, '123456', source='tickets')]

        result = handler.handle_event(erasure_job(aws, JOB_ID, 'source_id', '12345', legal_basis=BASIS,
                                                  source='tickets'), worker_context)

        assert result['status'] == 'completed'
        assert _versions(aws, mine) == 0
        assert [_versions(aws, key) for key in kept] == [1, 1]

    def test_a_named_workspaces_erasure_by_csv_row_reaches_its_own_place_only(self, aws, worker_context):
        mine = _keep(aws, 'r1', ws=WS, source='tickets', csv_row_id='row-7')
        kept = [_keep(aws, 'r1', ws=WS_TWO, source='tickets', csv_row_id='row-7'),
                _keep(aws, 'r1', source='tickets', csv_row_id='row-7')]

        result = handler.handle_event(_named_job(aws, 'csv_row_id', 'row-7', source='tickets'), worker_context)

        assert result['status'] == 'completed'
        assert _versions(aws, mine) == 0
        assert [_versions(aws, key) for key in kept] == [1, 1]


class TestAWholeSourceErasure:
    def test_it_deletes_the_sources_messages_of_the_jobs_scope_only(self, aws, worker_context):
        mine = [_keep(aws, 'a', source='tickets'), _keep(aws, 'b', source='tickets', at=OLD)]
        kept = [_keep(aws, 'c', source='web'), _keep(aws, 'a', ws=WS, source='tickets')]

        result = handler.handle_event(erasure_job(aws, JOB_ID, 'source', 'tickets', legal_basis=BASIS,
                                                  source='tickets'), worker_context)

        assert result['status'] == 'completed'
        assert [_versions(aws, key) for key in mine] == [0, 0]
        assert [_versions(aws, key) for key in kept] == [1, 1]


class TestWhatItCannotJudge:
    def test_a_body_that_is_not_a_quarantined_message_fails_the_job_named(self, aws, worker_context):
        key = 'quarantine/web/2026/01/01/x/0123456789abcdef.json'
        aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=json.dumps({'not': 'an envelope'}).encode())

        result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', JANE_EMAIL, legal_basis=BASIS),
                                      worker_context)

        assert result['status'] == 'failed'
        assert erasure_rows(aws, JOB_ID)[0]['error'] == ('Run failed (QuarantineUnreadable): '
                                                         + quarantine.QuarantineUnreadable.what_to_do)
        assert _versions(aws, key) == 1

    def test_a_key_of_no_quarantines_shape_is_left(self, aws, worker_context):
        put_moved_windows(aws['aggregates'], [{'id': 'web', 'retention_days': 30, 'retention_legal_basis': BASIS}])
        key = 'quarantine/web/notes.txt'
        aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=b'by hand')

        assert handler.handle_event({'mode': 'retention'}, worker_context)['status'] == 'completed'
        assert _versions(aws, key) == 1


class TestTheKeys:
    def test_parse_key_reads_what_quarantine_message_writes(self, aws):
        key = _keep(aws, 'a b/c', ws=WS, source='S3 - surveys', at=OLD)
        root = f'ws/{WS}/quarantine/'
        parsed = quarantine.parse_key(key, root)
        assert parsed is not None
        assert parsed.day == OLD.date()
        assert parsed.item_stem.startswith('h.')
        assert parsed.source_stem.startswith('h.')

    def test_the_same_message_dropped_again_writes_nothing_new(self, aws):
        first, again = _keep(aws, 'a'), _keep(aws, 'a')
        assert first == again
        assert _versions(aws, first) == 1
