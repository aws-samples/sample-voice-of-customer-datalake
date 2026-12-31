"""An erasure rewrites a whole-file original without the erased records (8.00.00, G91; jobs/retention/file_rewrite.py).

End to end on moto, a versioned raw bucket: the CSV upload an erased item came from is put again holding only the
other records, every old version gone, the run's ``files_rewritten`` counted and a tombstone recording it (the key,
the records left out, never content); it is no longer in ``files_needing_review``. On the old code the file was only
listed. A file the run cannot rewrite (no record holds the value, a kind it does not read) is listed as before, and a
repeat after a crash between the old versions' delete and the new put finishes from the work copy.
"""
from __future__ import annotations

from typing import Any, Final

from boto3.dynamodb.conditions import Key

from jobs.retention import copies, file_rewrite, handler
from jobs.retention.test.conftest import BUCKET, erasure_job, erasure_rows, put_feedback
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS
from shared.digests import sha256_hex

UPLOAD: Final = 'raw/csv_upload/2026/12/01/job-1.csv'
BODY: Final = b'id,author,text\n1,Pat,Late again\n2,Ann,Fine\n'


def _versions(aws: dict[str, Any], key: str) -> list[dict[str, Any]]:
    page = aws['s3'].list_object_versions(Bucket=BUCKET, Prefix=key)
    return [entry for entry in page.get('Versions', []) if entry['Key'] == key]


def _body(aws: dict[str, Any], key: str) -> bytes:
    return aws['s3'].get_object(Bucket=BUCKET, Key=key)['Body'].read()


def _item(aws: dict[str, Any], key: str = UPLOAD) -> None:
    put_feedback(aws, 'r1', 'csv_reviews', author='Pat', s3_raw_uri=f's3://{BUCKET}/{key}')


def erase_pat(aws: dict[str, Any], context: Any) -> dict[str, Any]:
    """The deployment's erasure by author of ``Pat``, run: its job row."""
    handler.handle_event(erasure_job(aws, JOB_ID, 'author', 'Pat', legal_basis=BASIS), context)
    job, _ = erasure_rows(aws, JOB_ID)
    return job


def _records(aws: dict[str, Any]) -> list[dict[str, Any]]:
    rows = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#csv_reviews'))['Items']
    return [row for row in rows if str(row['sk']).startswith('rewrite#')]


def test_the_upload_is_rewritten_without_the_erased_row_and_every_old_version_goes(aws, worker_context):
    for _ in range(2):
        aws['s3'].put_object(Bucket=BUCKET, Key=UPLOAD, Body=BODY, ContentType='text/csv',
                             Metadata={'source_id': 'csv_reviews'})
    _item(aws)

    job = erase_pat(aws, worker_context)

    assert _body(aws, UPLOAD) == b'id,author,text\n2,Ann,Fine\n'
    assert len(_versions(aws, UPLOAD)) == 1
    head = aws['s3'].head_object(Bucket=BUCKET, Key=UPLOAD)
    assert head['Metadata']['source_id'] == 'csv_reviews'
    assert head['ContentType'] == 'text/csv'
    assert job['files_rewritten'] == 1
    assert 'files_needing_review' not in job
    [record] = _records(aws)
    assert (record['state'], record['rows_removed'], record['key']) == ('rewritten', 1, UPLOAD)
    assert record['legal_basis'] == BASIS
    assert 'Pat' not in str(record)
    assert not _versions(aws, file_rewrite.work_key(UPLOAD, record['run_id']))


def test_a_file_where_no_record_holds_the_value_is_listed_as_before(aws, worker_context):
    aws['s3'].put_object(Bucket=BUCKET, Key=UPLOAD, Body=b'id,text\n1,Late again\n')
    _item(aws)

    job = erase_pat(aws, worker_context)

    assert job['files_needing_review']['keys'] == [UPLOAD]
    assert _body(aws, UPLOAD) == b'id,text\n1,Late again\n'
    assert 'files_rewritten' not in job


def test_a_kind_it_does_not_read_is_listed_as_before(aws, worker_context):
    original = 'raw/feedback_form/import/form-1/run-1.xlsx'
    aws['s3'].put_object(Bucket=BUCKET, Key=original, Body=b'PK\x03\x04 Pat')
    _item(aws, original)

    job = erase_pat(aws, worker_context)

    assert original in job['files_needing_review']['keys']


def test_a_repeat_after_the_old_versions_went_finishes_from_the_work_copy(aws):
    """A crash between steps 2 and 3: the file gone, the work copy and the ``rewriting`` record there."""
    _item(aws)
    run_id = 'abcdef012345'
    aws['s3'].put_object(Bucket=BUCKET, Key=file_rewrite.work_key(UPLOAD, run_id),
                         Body=b'id,author,text\n2,Ann,Fine\n', ContentType='text/csv')
    # the run's own record of step 1, as file_rewrite.py keys it (built here from the run id and the key)
    record = copies.tombstone_key('csv_reviews', f'rewrite#{run_id}#{sha256_hex(UPLOAD)[:32]}')
    aws['aggregates'].put_item(Item={**record, 'state': file_rewrite.REWRITING, 'rows_removed': 1, 'key': UPLOAD,
                                     'run_id': run_id})
    rewriter = file_rewrite.FileRewriter({'mode': 'erase', 'field': 'author', 'run_id': run_id, 'job_id': JOB_ID,
                                          'legal_basis': BASIS}, aws['s3'], BUCKET, aws['aggregates'], 'Pat')

    assert rewriter.rewrite(UPLOAD, 'csv_reviews') is True

    assert _body(aws, UPLOAD) == b'id,author,text\n2,Ann,Fine\n'
    assert not _versions(aws, file_rewrite.work_key(UPLOAD, run_id))
    assert [record['state'] for record in _records(aws)] == ['rewritten']


def test_a_repeat_after_the_new_version_was_put_finishes_its_last_step(aws):
    """8.00.00 review (retention-02): a crash between steps 3 and 4: the file is the run's rewritten version (its
    metadata names the run), the work copy still there, the record ``rewriting``. The repeat deletes the work copy,
    records ``rewritten`` with the records it left out, and counts it: never listed for review."""
    _item(aws)
    run_id = 'abcdef012345'
    rewritten = b'id,author,text\n2,Ann,Fine\n'
    meta = {file_rewrite.REWRITE_RUN_META: run_id}
    for key in (file_rewrite.work_key(UPLOAD, run_id), UPLOAD):
        aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=rewritten, ContentType='text/csv', Metadata=meta)
    record = copies.tombstone_key('csv_reviews', f'rewrite#{run_id}#{sha256_hex(UPLOAD)[:32]}')
    aws['aggregates'].put_item(Item={**record, 'state': file_rewrite.REWRITING, 'rows_removed': 1, 'key': UPLOAD,
                                     'run_id': run_id})
    run = {'mode': 'erase', 'field': 'author', 'run_id': run_id, 'job_id': JOB_ID, 'legal_basis': BASIS}
    rewriter = file_rewrite.FileRewriter(run, aws['s3'], BUCKET, aws['aggregates'], 'Pat')

    assert rewriter.rewrite(UPLOAD, 'csv_reviews') is True

    assert _body(aws, UPLOAD) == rewritten
    assert not _versions(aws, file_rewrite.work_key(UPLOAD, run_id))
    assert [(r['state'], r['rows_removed']) for r in _records(aws)] == [('rewritten', 1)]
    assert run[file_rewrite.FILES_REWRITTEN_COUNTER] == 1


def test_a_retention_windows_run_never_rewrites(aws):
    aws['s3'].put_object(Bucket=BUCKET, Key=UPLOAD, Body=BODY)
    rewriter = file_rewrite.FileRewriter({'mode': 'retention', 'run_id': 'r'}, aws['s3'], BUCKET, aws['aggregates'],
                                         'Pat')
    assert rewriter.rewrite(UPLOAD, 'csv_reviews') is False
    assert _body(aws, UPLOAD) == BODY


IMPORT_ORIGINAL: Final = f'ws/{WS}/raw/s3_import/2026/12/01/surveys/0123456789abcdef.csv'
ERASE_PAT: Final = {'mode': 'erase', 'field': 'author', 'run_id': 'abcdef012345', 'job_id': JOB_ID,
                    'legal_basis': BASIS}


class _Recording:
    """An S3 client that records the keys of the calls made through it (``Bucket`` and ``Key`` / ``Prefix``)."""

    def __init__(self, client: Any) -> None:
        self._client, self.keys = client, []

    def __getattr__(self, name: str) -> Any:
        method = getattr(self._client, name)

        def call(*args: Any, **kwargs: Any) -> Any:
            if name == 'get_paginator':
                return _RecordingPaginator(method(*args), self.keys)
            self.keys.append(kwargs.get('Key') or kwargs.get('Prefix'))
            return method(*args, **kwargs)
        return call


class _RecordingPaginator:
    """A paginator whose ``paginate`` calls record their ``Prefix`` into the client's keys (a version listing)."""

    def __init__(self, paginator: Any, keys: list[Any]) -> None:
        self._paginator, self._keys = paginator, keys

    def paginate(self, **kwargs: Any) -> Any:
        self._keys.append(kwargs.get('Prefix'))
        return self._paginator.paginate(**kwargs)


def test_a_workspaces_import_original_is_rewritten_through_the_rewrite_role_alone(aws):
    """The owner's answer of 2026-12-28 (G91): the worker's own role may not delete a workspace's S3 import originals
    (``DenyWorkspaceImportOriginalDeletes``), so every call of their rewrite goes through the rewrite role's client.
    On the old code the file was kept and listed, whatever the role."""
    aws['s3'].put_object(Bucket=BUCKET, Key=IMPORT_ORIGINAL, Body=BODY, ContentType='text/csv')
    worker, rewrite_role = _Recording(aws['s3']), _Recording(aws['s3'])
    asked: list[str] = []

    def originals(run_id: str) -> Any:
        asked.append(run_id)
        return rewrite_role

    rewriter = file_rewrite.FileRewriter(ERASE_PAT, worker, BUCKET, aws['aggregates'], 'Pat', originals)

    assert rewriter.rewrite(IMPORT_ORIGINAL, 'S3 - surveys') is True
    assert rewriter.rewrite(f'ws/{WS}/raw/s3_import/other.csv', 'S3 - surveys') is False   # no such file
    assert _body(aws, IMPORT_ORIGINAL) == b'id,author,text\n2,Ann,Fine\n'
    assert len(_versions(aws, IMPORT_ORIGINAL)) == 1
    assert asked == ['abcdef012345']   # one session for the invocation
    assert worker.keys == []
    assert IMPORT_ORIGINAL in rewrite_role.keys
    assert file_rewrite.work_key(IMPORT_ORIGINAL, 'abcdef012345') in rewrite_role.keys


def test_without_a_rewrite_role_a_workspaces_import_original_stays_listed(aws, monkeypatch):
    monkeypatch.delenv(file_rewrite.REWRITE_ROLE_ENV, raising=False)
    aws['s3'].put_object(Bucket=BUCKET, Key=IMPORT_ORIGINAL, Body=BODY)
    worker = _Recording(aws['s3'])
    rewriter = file_rewrite.FileRewriter(ERASE_PAT, worker, BUCKET, aws['aggregates'], 'Pat')

    assert rewriter.rewrite(IMPORT_ORIGINAL, 'S3 - surveys') is False
    assert _body(aws, IMPORT_ORIGINAL) == BODY
    assert worker.keys == []


def test_the_rewrite_role_session_is_assumed_from_the_environment_for_the_run(aws, monkeypatch):
    monkeypatch.setenv(file_rewrite.REWRITE_ROLE_ENV, 'arn:aws:iam::123456789012:role/rewrite')   # moto: any ARN
    aws['s3'].put_object(Bucket=BUCKET, Key=IMPORT_ORIGINAL, Body=BODY)

    client = file_rewrite.rewrite_role_s3('abcdef012345')

    assert client is not None
    assert client.get_object(Bucket=BUCKET, Key=IMPORT_ORIGINAL)['Body'].read() == BODY
