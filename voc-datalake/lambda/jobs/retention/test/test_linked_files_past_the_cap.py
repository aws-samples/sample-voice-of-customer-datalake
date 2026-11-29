"""An erasure of an item that was in more upload files than it records (``linked_files_more``, follow-up d) lists its
scope's upload folders for review besides the files it names, so the file past the cap is within what the review
covers; an item without the marker lists no folder."""
from jobs.retention import handler
from jobs.retention.test.conftest import erasure_job, put_feedback
from jobs.retention.test.test_linked_files_review import DAY, JOB_ID, _review
from jobs.retention.test.test_whole_file_review import _put, _uri


def _erase_c1(aws, worker_context) -> None:
    event = erasure_job(aws, JOB_ID, 'source_id', 'c1', legal_basis='GDPR art. 17 request #654')
    handler.handle_event(event, worker_context)


def test_an_item_past_the_cap_has_its_upload_folders_listed(aws, worker_context):
    own, past = _put(aws, f'raw/csv_upload/{DAY}/up-1.csv'), _put(aws, f'raw/csv_upload/{DAY}/up-21.csv')
    put_feedback(aws, 'c1', 'tickets', s3_raw_uri=_uri(own), linked_files_more=True)
    _erase_c1(aws, worker_context)
    review = _review(aws)
    assert own in review
    assert 'raw/csv_upload/' in review
    assert past.startswith('raw/csv_upload/')   # (the unrecorded file is under a listed folder)


def test_an_item_within_the_cap_lists_no_folder(aws, worker_context):
    own = _put(aws, f'raw/csv_upload/{DAY}/up-1.csv')
    put_feedback(aws, 'c1', 'tickets', s3_raw_uri=_uri(own))
    _erase_c1(aws, worker_context)
    assert _review(aws) == [own]
