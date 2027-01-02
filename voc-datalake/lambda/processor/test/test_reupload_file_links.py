"""A row seen again in another whole file keeps that file on the stored item (follow-up d, shared/raw_file_links.py):
a re-upload's file through the processor's duplicate path, and a CSV correction's earlier file, join the item's
``also_in_files``, so an erasure of the item lists both (jobs/retention/test/test_linked_files_review.py). Before this,
the re-upload's file was dropped with the skipped record and the correction overwrote the earlier file's URI: either
file was then named by no item, and no erasure listed it. On moto, through the real ``record_handler``."""
import pytest

from processor.test.test_csv_updates import HASH_B, csv_message, deliver, items, world

BUCKET = 'test-raw-data'
DAY = '2026/01/15'
FIRST = f's3://{BUCKET}/raw/csv_upload/{DAY}/up-1.csv'
AGAIN = f's3://{BUCKET}/raw/csv_upload/{DAY}/up-2.csv'


@pytest.fixture(autouse=True)
def _raw_bucket(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)


def test_a_re_upload_of_the_row_links_its_file_to_the_stored_item() -> None:
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=FIRST))
        assert deliver(csv_message(s3_raw_uri=AGAIN)) == {'status': 'skipped', 'reason': 'duplicate'}
        (item,) = items(feedback)
    assert (item['s3_raw_uri'], item.get('also_in_files')) == (FIRST, {AGAIN})


def test_the_same_file_again_links_nothing_and_a_file_is_linked_once() -> None:
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=FIRST))
        deliver(csv_message(s3_raw_uri=FIRST))
        deliver(csv_message(s3_raw_uri=AGAIN))
        deliver(csv_message(s3_raw_uri=AGAIN))
        (item,) = items(feedback)
    assert item.get('also_in_files') == {AGAIN}


def test_another_scopes_file_or_a_non_upload_key_is_never_linked() -> None:
    foreign = f's3://{BUCKET}/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/raw/csv_upload/{DAY}/up-2.csv'
    archive = f's3://{BUCKET}/raw/manual_import/{DAY}/row.json'
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=FIRST))
        deliver(csv_message(s3_raw_uri=foreign))
        deliver(csv_message(s3_raw_uri=archive))
        (item,) = items(feedback)
    assert 'also_in_files' not in item


def test_a_correction_keeps_the_earlier_file_linked() -> None:
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=FIRST))
        deliver(csv_message('the app crashes', HASH_B, replace=True, s3_raw_uri=AGAIN))
        (item,) = items(feedback)
    assert (item['s3_raw_uri'], item.get('also_in_files'), item['original_text']) == (
        AGAIN, {FIRST}, 'the app crashes')
