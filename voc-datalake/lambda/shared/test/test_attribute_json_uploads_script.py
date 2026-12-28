"""Tests for `scripts/retention/attribute_json_uploads.py` (8.00.00, G92): a JSON upload of before 8.00.00 whose head
names no source gets the record a whole-source erasure judges it by (jobs/retention/orphan_uploads.py), told by its
import run's row, else by the one source of its items; an ambiguous or unknown file and a named one get none; a dry
run writes nothing; a re-run writes nothing twice; a workspace's files are walked in their own folder. On moto."""
from collections.abc import Iterator
from typing import Any, Final

import boto3
import pytest
from moto import mock_aws

from jobs.retention.orphan_uploads import LEDGER_PK
from shared.test.moto_tables import create_pk_sk_table, sorted_keys
from shared.test.repo_paths import repo_root, scoped_script

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'attribute_json_uploads.py'
BUCKET: Final = 'voc-raw'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
DAY: Final = 'raw/json_upload/2026/01/02'
BY_RUN, BY_ITEMS, MIXED, UNKNOWN, NAMED = (f'{DAY}/{name}.json' for name in ('run-1', 'run-2', 'run-3', 'run-4', 'run-5'))
WS_FILE: Final = f'ws/{WS}/{DAY}/run-6.json'


@pytest.fixture(scope='module')
def sweep():
    yield from scoped_script('attribute_json_uploads', _SCRIPT)


def _uri(key: str) -> str:
    return f's3://{BUCKET}/{key}'


@pytest.fixture
def world() -> Iterator[dict[str, Any]]:
    with mock_aws():
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        for key in (BY_RUN, BY_ITEMS, MIXED, UNKNOWN, WS_FILE):
            s3.put_object(Bucket=BUCKET, Key=key, Body=b'{}')
        s3.put_object(Bucket=BUCKET, Key=NAMED, Body=b'{}', Metadata={'source_id': 'tickets'})
        s3.put_object(Bucket=BUCKET, Key='ws/not-a-workspace/raw/json_upload/x.json', Body=b'{}')
        aggregates, feedback = create_pk_sk_table('voc-aggregates'), create_pk_sk_table('voc-feedback')
        aggregates.put_item(Item={'pk': 'IMPORT_RUN#run-1', 'sk': 'RUN', 'source_id': 'tickets', 'raw_s3_key': _uri(BY_RUN)})
        aggregates.put_item(Item={'pk': f'WS#{WS}#IMPORT_RUN#run-6', 'sk': 'RUN', 'source_id': 'surveys',
                                  'raw_s3_key': _uri(WS_FILE)})
        # (a run row naming another file tells nothing about run-4)
        aggregates.put_item(Item={'pk': 'IMPORT_RUN#run-4', 'sk': 'RUN', 'source_id': 'tickets', 'raw_s3_key': _uri(NAMED)})
        for n, (key, source) in enumerate(((BY_ITEMS, 'surveys'), (BY_ITEMS, 'surveys'), (MIXED, 'surveys'),
                                           (MIXED, 'tickets'))):
            feedback.put_item(Item={'pk': f'SOURCE#{source}', 'sk': f'FEEDBACK#{n}', 'source_platform': source,
                                    'ingestion_method': 'json_upload', 's3_raw_uri': _uri(key)})
        feedback.put_item(Item={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#9', 'source_platform': 'web',
                                'ingestion_method': 'csv_upload', 's3_raw_uri': _uri(UNKNOWN)})
        yield {'s3': s3, 'aggregates': aggregates, 'feedback': feedback}


def _records(aggregates: Any) -> dict[str, tuple[str, str]]:
    rows = aggregates.query(KeyConditionExpression='pk = :p', ExpressionAttributeValues={':p': LEDGER_PK})['Items']
    return {row['sk']: (row['source_id'], row['basis']) for row in rows}


def _run(sweep, world: dict[str, Any], *, apply: bool):
    return sweep.Sweep(world['s3'], BUCKET, world['aggregates'], world['feedback'], apply).run()


def test_a_dry_run_counts_and_writes_nothing(sweep, world):
    before = sorted_keys(world['aggregates'])
    report = _run(sweep, world, apply=False)
    assert ((report.listed, report.named, report.recorded, report.ambiguous, report.unknown, report.other_folders),
            sorted_keys(world['aggregates'])) == ((6, 1, {'import_run': 2, 'items': 1}, 1, 1, 1), before)


def test_the_sweep_records_each_file_it_can_tell_and_no_other(sweep, world):
    report = _run(sweep, world, apply=True)
    assert (_records(world['aggregates']), report.skipped) == ({
        BY_RUN: ('tickets', 'import_run'), BY_ITEMS: ('surveys', 'items'), WS_FILE: ('surveys', 'import_run')}, 0)


def test_a_rerun_writes_nothing_twice(sweep, world):
    _run(sweep, world, apply=True)
    again = _run(sweep, world, apply=True)
    assert (again.already, again.recorded, len(_records(world['aggregates']))) == (3, {}, 3)


def test_a_record_written_meanwhile_is_kept_and_counted(sweep, world):
    run = sweep.Sweep(world['s3'], BUCKET, world['aggregates'], world['feedback'], True)
    run._record({'pk': LEDGER_PK, 'sk': BY_RUN, 'source_id': 'other', 'basis': 'items', 'recorded_at': 't'})
    run._record({'pk': LEDGER_PK, 'sk': BY_RUN, 'source_id': 'tickets', 'basis': 'import_run', 'recorded_at': 't'})
    assert (run.report.skipped, _records(world['aggregates'])) == (1, {BY_RUN: ('other', 'items')})
