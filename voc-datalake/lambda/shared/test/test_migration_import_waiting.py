"""``scripts/workspaces/migration_quiet.py`` ``import_files_waiting``: M1's precondition 6, a file waiting in the import
bucket's source folders (docs/multi-workspace.md "Quiescence"). The bucket's trigger leaves an ingested file where it
was put, so a file is told ingested by a completed import-history summary (shared/import_runs.py: ``IMPORT_RUN``,
``method`` ``s3``, ``status`` ``completed``, ``raw_s3_key`` its ``s3://`` key) started at or after the object's last
change; any other file the trigger watches is waiting. Counts only, never a key; a reading past its cap is never a count.
"""
from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from moto import mock_aws

from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_quiet.py'
BUCKET = 'voc-s3-import-111122223333-us-east-1'
WS = 'ws_01HZY5W2X3C4V5B6N7M8K9J0H1'
PUT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)


@pytest.fixture
def quiet():
    """The script loaded by path, and the module table put back as it was."""
    before = sys.modules.get('migration_quiet')
    yield load_module_from_path('migration_quiet', _SCRIPT)
    if before is None:
        sys.modules.pop('migration_quiet', None)
    else:
        sys.modules['migration_quiet'] = before


@pytest.fixture
def history():
    with mock_aws():
        yield create_pk_sk_table('voc-aggregates')


class _Bucket:
    """``list_objects_v2`` over ``objects`` (key, last modified), a page of two keys at a time: with ``Delimiter`` one
    level under ``Prefix`` (its objects and its folders), else every object under ``Prefix``."""

    def __init__(self, objects: dict[str, datetime]):
        self.objects = objects
        self.calls: list[dict[str, Any]] = []

    def list_objects_v2(self, Bucket: str, Prefix: str = '', Delimiter: str | None = None,  # boto3's keywords
                        ContinuationToken: str | None = None, **call: Any) -> dict[str, Any]:
        assert Bucket == BUCKET
        self.calls.append({'Prefix': Prefix, 'Delimiter': Delimiter, 'ContinuationToken': ContinuationToken, **call})
        start = int(ContinuationToken or 0)
        if Delimiter:
            under = {key[len(Prefix):]: at for key, at in self.objects.items() if key.startswith(Prefix)}
            tops = sorted({Prefix + rest.split('/', 1)[0] + '/' for rest in under if '/' in rest})
            entries = sorted([(top, None) for top in tops] + [(Prefix + rest, at) for rest, at in under.items()
                                                                if '/' not in rest])
            page, more = entries[start:start + 2], start + 2 < len(entries)
            return {'CommonPrefixes': [{'Prefix': key} for key, at in page if at is None],
                    'Contents': [{'Key': key, 'LastModified': at} for key, at in page if at is not None],
                    'IsTruncated': more, **({'NextContinuationToken': str(start + 2)} if more else {})}
        found = sorted((key, at) for key, at in self.objects.items() if key.startswith(Prefix))
        more = start + 2 < len(found)
        return {'Contents': [{'Key': key, 'LastModified': at} for key, at in found[start:start + 2]],
                'IsTruncated': more, **({'NextContinuationToken': str(start + 2)} if more else {})}


def _ran(table, key: str, started: datetime, *, method: str = 's3', run: str = 'r1', pk: str = 'IMPORT_RUN',
         status: str = 'completed', errors: int = 0) -> None:
    """An import-history summary as shared/import_runs.py ``_rows`` writes it (the fields this reading uses)."""
    table.put_item(Item={'pk': pk, 'sk': f'{started.isoformat()}#{run}', 'method': method, 'status': status,
                         'error_count': errors, 'started_at': started.isoformat(),
                         'raw_s3_key': f's3://{BUCKET}/{key}', 'run_id': run})


def test_a_newer_run_that_failed_leaves_a_file_an_earlier_run_took_waiting(quiet, history):
    """A reprocess or a second delivery that raised after a clean import: its retry is pending, so the newest run of
    the key decides, not the earlier clean one."""
    _ran(history, 'reviews/a.csv', PUT + timedelta(seconds=3), run='r1')
    _ran(history, 'reviews/a.csv', PUT + timedelta(minutes=10), run='r2', status='failed')
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 1


@pytest.mark.parametrize('order', [('r1', 'r2'), ('r2', 'r1')])
def test_of_two_runs_started_at_once_the_unclean_one_decides(quiet, history, order):
    clean, failed = order
    _ran(history, 'reviews/a.csv', PUT + timedelta(seconds=3), run=clean)
    _ran(history, 'reviews/a.csv', PUT + timedelta(seconds=3), run=failed, status='failed')
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 1


def test_the_one_level_listings_add_up_across_their_pages(quiet, history):
    """The root's and ``ws/``'s own levels come back over several pages too, files and folders both."""
    files = {'a.csv': PUT, 'b.csv': PUT, 'c.json': PUT, 'reviews/d.csv': PUT, 'surveys/e.csv': PUT,
             'ws/f.csv': PUT, 'ws/g.csv': PUT, 'ws/h.csv': PUT, f'ws/{WS}/x.csv': PUT}
    bucket = _Bucket(files)
    assert _waiting(quiet, bucket, history) == 8
    assert {call.get('ContinuationToken') for call in bucket.calls if call['Delimiter']} >= {None, '2', '4'}


def test_a_completed_run_that_recorded_an_error_leaves_the_file_waiting(quiet, history):
    """A file that raised after a full batch was sent (a CSV field past the csv module's limit) counts no failed row,
    so its record reads ``completed`` with the error, and its retry is pending: only a run with no error took it."""
    _ran(history, 'reviews/a.csv', PUT + timedelta(seconds=3), errors=1)
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 1


@pytest.mark.parametrize('status', ['failed', 'partial'])
def test_a_run_that_did_not_complete_leaves_the_file_waiting(quiet, history, status):
    """The import writes its record in a ``finally``: a run that raised (its retry still pending), or one that
    stopped, recorded it all the same. Only a completed run took the file."""
    _ran(history, 'reviews/a.csv', PUT + timedelta(seconds=3), status=status)
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 1


#: The dry run's time in most cases: a day after the files were put, past the trigger's retry window.
LATER = PUT + timedelta(days=1)


def _waiting(quiet, bucket: _Bucket, table, max_pages: int = 10, now: datetime = LATER) -> int:
    return quiet.import_files_waiting(bucket, BUCKET, table, max_pages, now)


def test_a_file_with_no_import_record_is_waiting(quiet, history):
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 1


def test_a_file_imported_after_its_last_change_is_not_waiting(quiet, history):
    _ran(history, 'reviews/a.csv', PUT + timedelta(seconds=3))
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 0


def test_a_run_started_at_the_files_last_change_took_it(quiet, history):
    _ran(history, 'reviews/a.csv', PUT)
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 0


def test_a_file_put_again_after_its_import_is_waiting(quiet, history):
    """A new upload to the same key is a new file: the record of the earlier one does not cover it."""
    _ran(history, 'reviews/a.csv', PUT - timedelta(hours=1))
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 1


def test_the_newest_record_of_a_key_decides(quiet, history):
    _ran(history, 'reviews/a.csv', PUT - timedelta(hours=1), run='r1')
    _ran(history, 'reviews/a.csv', PUT + timedelta(minutes=1), run='r2')
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 0


@pytest.mark.parametrize('key', ['reviews/a.json', 'reviews/a.jsonl', 'a.csv', 'deep/er/b.csv'])
def test_every_file_the_trigger_watches_counts_the_root_and_nested_folders_too(quiet, history, key):
    assert _waiting(quiet, _Bucket({key: PUT}), history) == 1


@pytest.mark.parametrize('key', ['reviews/notes.txt', 'reviews/a.csv.bak', 'reviews/', 'README'])
def test_a_file_the_trigger_never_watches_is_never_waiting(quiet, history, key):
    """The trigger fires only on its suffixes (plugins/s3_import/manifest.json): such a file is never ingested."""
    assert _waiting(quiet, _Bucket({key: PUT}), history) == 0


def test_the_workspaces_folders_are_never_listed_whole(quiet, history):
    """A workspace's own files (``ws/{ws}/…``) are its runs'; only ``ws/``'s own level is listed, for the deployment's
    two-segment ``ws/<file>`` (the deployment-wide run reads it: handler.py ``_staged_key``)."""
    bucket = _Bucket({f'ws/{WS}/reviews/b.csv': PUT, 'ws/loose.csv': PUT, 'reviews/c.csv': PUT})
    assert _waiting(quiet, bucket, history) == 2
    assert {(call['Prefix'], call['Delimiter']) for call in bucket.calls if call['Prefix'] == 'ws/'} == {('ws/', '/')}


def test_a_file_put_into_the_archive_within_the_triggers_retry_window_is_waiting(quiet, history):
    """The trigger watches suffixes only, so a file put into ``processed/`` is imported too, and its run (or Lambda's
    async retry of it) may still be under way: waiting until a completed record of it, or the window's end."""
    archived = _Bucket({'processed/reviews/a.csv': PUT})
    assert _waiting(quiet, archived, history, now=PUT + timedelta(hours=1)) == 1
    assert _waiting(quiet, archived, history, now=PUT + quiet.IMPORT_RETRY_WINDOW) == 1
    _ran(history, 'processed/reviews/a.csv', PUT + timedelta(seconds=3))
    assert _waiting(quiet, archived, history, now=PUT + timedelta(hours=1)) == 0


def test_an_archived_file_older_than_the_retry_window_is_not_waiting(quiet, history):
    """Its import has ended or been dropped by now, and the archive's old records may have expired (an earlier
    release's ttl): never a refusal on the archive for good."""
    archived = _Bucket({'processed/reviews/a.csv': PUT})
    assert _waiting(quiet, archived, history, now=PUT + quiet.IMPORT_RETRY_WINDOW + timedelta(seconds=1)) == 0


def test_the_retry_window_covers_lambdas_async_retries(quiet):
    """An asynchronous event is kept at most six hours (Lambda's default and its cap): the window is longer."""
    assert quiet.IMPORT_RETRY_WINDOW - timedelta(hours=6) > timedelta(0)


@pytest.mark.parametrize(('method', 'pk'), [('csv', 'IMPORT_RUN'), ('s3', f'WS#{WS}#IMPORT_RUN')])
def test_only_the_deployments_s3_import_records_count(quiet, history, method, pk):
    """A manual import's record, or a workspace's, never says a deployment's file was ingested."""
    _ran(history, 'reviews/a.csv', PUT + timedelta(seconds=3), method=method, pk=pk)
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 1


@pytest.mark.parametrize('started', ['2026-12-04T09:00:03', 'not a time', ''])
def test_a_record_whose_start_is_not_a_zoned_time_does_not_count(quiet, history, started):
    """Never a crash, never a pass: a start the reading cannot compare reads as no record."""
    history.put_item(Item={'pk': 'IMPORT_RUN', 'sk': f'{PUT.isoformat()}#r8', 'method': 's3', 'run_id': 'r8',
                           'status': 'completed', 'error_count': 0,
                           'started_at': started, 'raw_s3_key': f's3://{BUCKET}/reviews/a.csv'})
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 1


def test_a_record_of_another_buckets_file_does_not_count(quiet, history):
    history.put_item(Item={'pk': 'IMPORT_RUN', 'sk': f'{PUT.isoformat()}#r9', 'method': 's3', 'run_id': 'r9',
                           'status': 'completed', 'error_count': 0,
                           'started_at': (PUT + timedelta(seconds=3)).isoformat(),
                           'raw_s3_key': 's3://another-bucket/reviews/a.csv'})
    assert _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), history) == 1


def test_files_add_up_across_pages_and_folders(quiet, history):
    files = {f'reviews/{n}.csv': PUT for n in range(5)} | {'surveys/s.json': PUT}
    _ran(history, 'reviews/0.csv', PUT + timedelta(seconds=1))
    assert _waiting(quiet, _Bucket(files), history) == 5


def test_a_listing_past_its_cap_is_never_a_count(quiet, history):
    files = {f'reviews/{n}.csv': PUT for n in range(5)}
    with pytest.raises(quiet.CapReached):
        _waiting(quiet, _Bucket(files), history, max_pages=2)


class _Records:
    """An import-history table whose every Query page says more follow, holding one record that covers the file."""

    def __init__(self):
        self.queries: list[dict[str, Any]] = []

    def query(self, **call: Any) -> dict[str, Any]:
        self.queries.append(call)
        return {'Items': [{'raw_s3_key': f's3://{BUCKET}/reviews/a.csv', 'started_at': (PUT + timedelta(1)).isoformat()}],
                'LastEvaluatedKey': {'pk': 'IMPORT_RUN', 'sk': 'x'}}


def test_a_record_query_past_its_cap_is_never_a_count(quiet):
    """A part of the records could cover the file: never a pass on it."""
    with pytest.raises(quiet.CapReached):
        _waiting(quiet, _Bucket({'reviews/a.csv': PUT}), _Records(), max_pages=1)


def test_the_records_are_not_read_when_no_watched_file_is_listed(quiet):
    records = _Records()
    assert _waiting(quiet, _Bucket({'reviews/notes.txt': PUT, 'processed/r/a.csv': PUT}), records) == 0
    assert records.queries == []


def test_only_the_runs_started_since_the_oldest_listed_file_are_read(quiet):
    """A summary's sort key starts with its ``started_at``: a run before every listed file covers none of them."""
    from boto3.dynamodb.conditions import ConditionExpressionBuilder

    records = _Records()
    with pytest.raises(quiet.CapReached):
        _waiting(quiet, _Bucket({'reviews/a.csv': PUT, 'reviews/b.csv': PUT + timedelta(days=2)}), records, max_pages=1)
    built = ConditionExpressionBuilder().build_expression(records.queries[0]['KeyConditionExpression'],
                                                          is_key_condition=True)
    assert set(built.attribute_value_placeholders.values()) == {'IMPORT_RUN', PUT.isoformat()}


def test_waiting_import_files_are_a_kind_of_work_that_refuses(quiet):
    assert 'import_files' in quiet.WORK
    zeros = dict.fromkeys(quiet.WORK, 0)
    assert quiet.work_verdict({**zeros, 'import_files': 2}) == (False, 'running: import_files: 2')


def test_the_reading_names_what_the_code_writes(quiet):
    import json

    from shared import import_runs

    manifest = json.loads((repo_root() / 'plugins' / 's3_import' / 'manifest.json').read_text('utf-8'))
    assert tuple(manifest['infrastructure']['s3Trigger']['suffixes']) == quiet.IMPORT_SUFFIXES
    assert quiet.S3_IMPORT_METHOD in import_runs.METHODS
    assert set(quiet.IMPORT_PREFIXES) == {'processed/', 'ws/'}
    assert (quiet.IMPORT_PREFIXES[quiet.ARCHIVE_PREFIX], quiet.IMPORT_PREFIXES[quiet.WORKSPACES_PREFIX]) == (
        quiet.MOVES, quiet.WORKSPACES)
