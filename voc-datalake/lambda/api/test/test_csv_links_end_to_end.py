"""A CSV dataset upload's unchanged rows linked to its file, end to end (7.183.00): the real manual-import handler and
the real processor ``record_handler`` share one moto feedback table (test_csv_dataset_end_to_end.py's ``platform``,
here under a source that keeps its raw file), so the batch the upload queues is the one the processor links from,
keyed as the processor stored the rows. Deployment-wide here; a workspace's batch is
processor/test/test_csv_link_batches.py's."""
from unittest.mock import patch

import pytest
from test_csv_dataset_end_to_end import _drain, _upload, platform

from processor import handler as processor
from processor.test.test_csv_updates import items
from shared.csv_links import CSV_LINKS
from shared.source_profiles import NO_SOURCE_SETTINGS

BUCKET = 'test-raw-data'
FIRST_URI = f's3://{BUCKET}/raw/csv_upload/2026/11/29/job-1.csv'
AGAIN_URI = f's3://{BUCKET}/raw/csv_upload/2026/11/29/job-2.csv'
#: A source that keeps its whole file (allow, no retention period): its uploads are archived, so they link.
ALLOW = {'id': 'manual_import', 'label': 'Manual import', 'pii': 'allow', 'retention_days': None}
CSV = 'id,text\n4711,the app crashes on start\n4712,boarding was quick\n'


@pytest.fixture(autouse=True)
def _raw_bucket_and_no_processor_settings(monkeypatch: pytest.MonkeyPatch):
    """The raw bucket the links are held to, and the processor's settings as its conftest seeds them (no
    dimensions, no source profiles, and, 7.604.00, no erasure tombstone: no voc-aggregates rows in this world),
    restored afterwards."""
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)
    monkeypatch.setattr(processor, '_erased_check', lambda _raw, _item, _scope: processor.NO_TOMBSTONE)
    seeded = {'dimensions': (float('inf'), []), 'sources': (float('inf'), NO_SOURCE_SETTINGS)}
    with patch.dict(processor._settings_cache, seeded, clear=True), patch.dict(processor._failed_settings, clear=True):
        yield


def test_a_re_upload_of_the_same_file_links_its_stored_rows_to_the_new_file(api_gateway_event, lambda_context) -> None:
    with platform() as (feedback, sqs), patch('manual_import_handler.upload_profile', return_value=ALLOW):
        for uri in (FIRST_URI, AGAIN_URI):
            with patch('manual_import_handler._archive_csv_file', return_value=uri):
                assert _upload(api_gateway_event, lambda_context, CSV)[0] == 200
            delivered = _drain(sqs)
        stored = items(feedback)
    assert [list(message) for message in delivered] == [[CSV_LINKS]]
    assert sorted((item['s3_raw_uri'], item.get('also_in_files')) for item in stored) == [(FIRST_URI, {AGAIN_URI})] * 2
