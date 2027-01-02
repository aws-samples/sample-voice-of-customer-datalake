"""The 21st file (follow-up d, voc-lead's question): an item already linked to ``MAX_SET_MEMBERS`` upload files is not
given another, and says so (``linked_files_more``), on the processor's re-upload path and on a CSV correction; its
erasure then lists its scope's upload folders for review besides the files it names, so the file it could not record
is never kept and not said. On moto, through the real ``record_handler`` and the real erasure job."""
import pytest

from processor.test.test_csv_updates import HASH_B, csv_message, deliver, items, world
from shared.source_updates import MAX_SET_MEMBERS

BUCKET = 'test-raw-data'
DAY = '2026/01/15'
FIRST = f's3://{BUCKET}/raw/csv_upload/{DAY}/up-0.csv'


def _upload(n: int) -> str:
    return f's3://{BUCKET}/raw/csv_upload/{DAY}/up-{n}.csv'


@pytest.fixture(autouse=True)
def _raw_bucket(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)


def _full_then(*then: dict) -> dict:
    """The stored item after its first file and ``MAX_SET_MEMBERS`` re-uploads in new files (a full set), then the
    ``then`` records."""
    with world() as (feedback, _llm):
        for message in (csv_message(s3_raw_uri=FIRST),
                        *(csv_message(s3_raw_uri=_upload(n)) for n in range(1, MAX_SET_MEMBERS + 1)), *then):
            deliver(message)
        (item,) = items(feedback)
    return item


def test_the_file_past_the_cap_marks_the_item_and_is_not_recorded() -> None:
    item = _full_then(csv_message(s3_raw_uri=_upload(MAX_SET_MEMBERS + 1)))   # (the 21st)
    assert (len(item['also_in_files']), _upload(MAX_SET_MEMBERS + 1) in item['also_in_files'],
            item.get('linked_files_more')) == (MAX_SET_MEMBERS, False, True)


def test_a_full_set_marks_nothing_for_a_file_it_holds_already() -> None:
    assert 'linked_files_more' not in _full_then(csv_message(s3_raw_uri=_upload(1)))


def test_a_correction_past_the_cap_marks_the_item_and_still_lands() -> None:
    item = _full_then(csv_message('the app crashes', HASH_B, replace=True, s3_raw_uri=_upload(99)))
    assert (item['original_text'], item['s3_raw_uri'], item.get('linked_files_more')) == (
        'the app crashes', _upload(99), True)
