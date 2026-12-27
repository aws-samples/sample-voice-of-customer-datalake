"""An S3 import's item names its original file (8.00.00, G93): an erasure lists that one file, not the folder.

On the old code no item named its file, so every erasure of an S3 import's item listed the whole originals folder of
its scope (``raw/s3_import/``). Since 8.00.00 the ingestor stamps ``import_file_uri`` (and ``import_run_id``) on each
row's item, and copies.py lists exactly that key; an item stored before keeps the folder's listing.
"""
from __future__ import annotations

from typing import Any, Final

from jobs.retention import handler
from jobs.retention.test.conftest import BUCKET, erasure_job, erasure_rows, put_feedback
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS
from shared import retention

ORIGINAL: Final = 'raw/s3_import/2026/12/01/surveys__q4/0123456789abcdef.csv'
NEIGHBOUR: Final = 'raw/s3_import/2026/12/01/surveys__q3/fedcba9876543210.csv'
RUN_ID: Final = '0f1e2d3c-4b5a-4968-8776-655443322110'


def _put(aws: dict[str, Any], key: str) -> None:
    aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=b'id,text\n1,Late again\n')


def _erase(aws: dict[str, Any], context: Any) -> dict[str, Any]:
    handler.handle_event(erasure_job(aws, JOB_ID, 'author', 'Pat', legal_basis=BASIS), context)
    job, _ = erasure_rows(aws, JOB_ID)
    return job


def test_an_item_naming_its_original_lists_that_file_alone(aws, worker_context):
    _put(aws, ORIGINAL)
    _put(aws, NEIGHBOUR)
    put_feedback(aws, 'r1', 'S3 - surveys', author='Pat', import_run_id=RUN_ID,
                 import_file_uri=f's3://{BUCKET}/{ORIGINAL}')

    job = _erase(aws, worker_context)

    assert job['files_needing_review']['keys'] == [ORIGINAL]


def test_an_item_stored_before_lists_the_originals_folder(aws, worker_context):
    _put(aws, ORIGINAL)
    put_feedback(aws, 'r1', 'S3 - surveys', author='Pat')

    job = _erase(aws, worker_context)

    assert job['files_needing_review']['keys'] == ['raw/s3_import/']


def test_a_link_outside_its_scopes_originals_folder_is_not_followed():
    item = {'pk': 'SOURCE#S3 - surveys', 'source_platform': 'S3 - surveys',
            'import_file_uri': f's3://{BUCKET}/raw/csv_upload/2026/12/01/x.csv'}
    assert retention.import_original_key(item, BUCKET) is None
    # (a workspace's item naming the deployment's original: outside its own scope's folder)
    workspace_item = {**item, 'pk': f'WS#{WS}#SOURCE#S3 - surveys',
                      'import_file_uri': f's3://{BUCKET}/{ORIGINAL}'}
    assert retention.import_original_key(workspace_item, BUCKET) is None
