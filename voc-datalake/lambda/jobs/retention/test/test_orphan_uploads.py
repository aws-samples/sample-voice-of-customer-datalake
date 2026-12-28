"""A whole-source erasure reaches the source's uploads no item points at (8.00.00, G92; jobs/retention/orphan_uploads.py).

On the old code a CSV / JSON upload no item pointed at (its rows all refused, its links expired, a confirm sent twice)
stayed under ``csv_upload/`` / ``json_upload/`` after its source's whole-source erasure. Now the ``orphan_uploads``
phase deletes each one whose S3 metadata names the erased source, every version; leaves another source's; and judges a
JSON upload whose head names no source (one of before 8.00.00) by the legacy sweep's record, listing it without one.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import patch

import pytest

from jobs.retention import handler, orphan_uploads
from jobs.retention.test.conftest import BUCKET, erasure_job, erasure_rows, raw_keys
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS

DAY: Final = '2026/12/01'
MINE: Final = f'raw/csv_upload/{DAY}/job-1.csv'
THEIRS: Final = f'raw/csv_upload/{DAY}/job-2.csv'
HEADLESS_JSON: Final = f'raw/json_upload/{DAY}/job-3.json'
NAMED_JSON: Final = f'raw/json_upload/{DAY}/job-4.json'


def _put(aws: dict[str, Any], key: str, source: str | None, versions: int = 1) -> None:
    for _ in range(versions):
        aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=b'x',
                             Metadata={'source_id': source} if source else {})


def _run(**extra: Any) -> dict[str, Any]:
    """A whole-source run of ``tickets`` as the handler hands it to the phase."""
    return {'mode': 'erase', 'field': 'source', 'source': 'tickets', 'deleted_objects': 0, 'review_files': [],
            'review_files_more': False, **extra}


def test_the_sources_unlinked_uploads_go_and_anothers_stay(aws, worker_context):
    _put(aws, MINE, 'tickets', versions=2)
    _put(aws, NAMED_JSON, 'tickets')
    _put(aws, THEIRS, 'surveys')
    _put(aws, HEADLESS_JSON, None)

    handler.handle_event(erasure_job(aws, JOB_ID, 'source', 'tickets', legal_basis=BASIS, source='tickets'),
                         worker_context)

    job, _ = erasure_rows(aws, JOB_ID)
    assert raw_keys(aws) == {THEIRS, HEADLESS_JSON}
    assert job['files_needing_review']['keys'] == [HEADLESS_JSON]
    assert job['deleted_objects'] == 2


def test_a_workspaces_own_job_walks_its_own_folders_only(aws):
    ws_mine = f'ws/{WS}/raw/csv_upload/{DAY}/job-1.csv'
    _put(aws, ws_mine, 'tickets')
    _put(aws, MINE, 'tickets')
    run = _run(workspace_id=WS)
    walker = orphan_uploads.OrphanUploads(run, aws['s3'], BUCKET, None)

    cursor = walker.step(None)
    while cursor is not None:
        cursor = walker.step(cursor)

    assert raw_keys(aws) == {MINE}
    assert run['deleted_objects'] == 1


def test_a_page_hands_over_after_its_last_key(aws):
    for n in range(3):
        _put(aws, f'raw/csv_upload/{DAY}/job-{n}.csv', 'surveys')
    run = _run()
    walker = orphan_uploads.OrphanUploads(run, aws['s3'], BUCKET, None)
    with patch.object(orphan_uploads, '_PAGE', 1):
        first = walker.step(None)
        second = walker.step(first)
    assert first == {'folder': 0, 'after': f'raw/csv_upload/{DAY}/job-0.csv'}
    assert second == {'folder': 0, 'after': f'raw/csv_upload/{DAY}/job-1.csv'}


def test_only_a_whole_source_erasure_walks_it():
    assert orphan_uploads.applies({'mode': 'erase', 'field': 'source', 'source': 'tickets'})
    assert not orphan_uploads.applies({'mode': 'erase', 'field': 'email', 'source': 'tickets'})
    assert not orphan_uploads.applies({'mode': 'retention'})


def test_a_headless_json_upload_the_sweep_recorded_as_the_sources_goes_and_anothers_stays(aws, worker_context):
    """(G92) The legacy sweep's record (scripts/retention/attribute_json_uploads.py) decides a headless JSON upload:
    on the old code both stayed listed for review."""
    others = f'raw/json_upload/{DAY}/job-5.json'
    _put(aws, HEADLESS_JSON, None, versions=2)
    _put(aws, others, None)
    for key, source in ((HEADLESS_JSON, 'tickets'), (others, 'surveys')):
        aws['aggregates'].put_item(Item=orphan_uploads.ledger_row(key, source, 'import_run', '2026-12-28T00:00:00Z'))

    handler.handle_event(erasure_job(aws, JOB_ID, 'source', 'tickets', legal_basis=BASIS, source='tickets'),
                         worker_context)

    job, _ = erasure_rows(aws, JOB_ID)
    assert (raw_keys(aws), 'files_needing_review' in job, job['deleted_objects']) == ({others}, False, 1)


def test_a_record_never_decides_a_file_whose_head_names_a_source(aws):
    """The head wins: a record naming the erased source does not delete another source's named file."""
    _put(aws, NAMED_JSON, 'surveys')
    aws['aggregates'].put_item(Item=orphan_uploads.ledger_row(NAMED_JSON, 'tickets', 'items', '2026-12-28T00:00:00Z'))
    run = _run()
    walker = orphan_uploads.OrphanUploads(run, aws['s3'], BUCKET, None, aws['aggregates'])

    cursor = walker.step(None)
    while cursor is not None:
        cursor = walker.step(cursor)

    assert (raw_keys(aws), run['deleted_objects']) == ({NAMED_JSON}, 0)


def test_a_ledger_row_takes_only_a_known_basis_and_a_source():
    assert orphan_uploads.ledger_row('k', 's', 'items', 't') == {
        'pk': 'UPLOAD_SOURCE', 'sk': 'k', 'source_id': 's', 'basis': 'items', 'recorded_at': 't'}
    for bad in (('k', 's', 'guess'), ('k', '', 'items'), ('', 's', 'items')):
        with pytest.raises(ValueError, match='not a ledger row'):
            orphan_uploads.ledger_row(*bad, 't')
