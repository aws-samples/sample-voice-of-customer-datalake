"""voc-retention lists every whole file an erased item was also in (follow-up d, TENETS.md D5): its ``s3_raw_uri``'s and
each one its ``also_in_files`` links (a re-upload's, a corrected row's earlier file; shared/raw_file_links.py), kept and
listed, never deleted for it; the deployment's whole-source erasure still deletes its own CSV / JSON uploads."""
from jobs.retention import handler
from jobs.retention.test.conftest import erasure_job, put_feedback, raw_keys
from jobs.retention.test.test_whole_file_review import _put, _uri

JOB_ID = 'er_0000000001d5'
DAY = '2026/01/01'
EMAIL = 'jane@example.com'


def _review(aws) -> list[str]:
    row = aws['aggregates'].get_item(Key={'pk': 'JOB#erasure', 'sk': JOB_ID})['Item']
    return sorted(row.get('files_needing_review', {}).get('keys', []))


def _erase(aws, worker_context, field: str, value: str, source: str | None = None) -> int:
    event = erasure_job(aws, JOB_ID, field, value, legal_basis='GDPR art. 17 request #321', source=source)
    return handler.handle_event(event, worker_context)['deleted_items']


def test_an_erasure_lists_the_items_file_and_each_file_it_was_also_in(aws, worker_context):
    first, again = _put(aws, f'raw/csv_upload/{DAY}/up-1.csv'), _put(aws, f'raw/csv_upload/{DAY}/up-2.csv')
    put_feedback(aws, 'c1', 'tickets', s3_raw_uri=_uri(again), also_in_files={_uri(first)},
                 metadata={'email': EMAIL})
    assert _erase(aws, worker_context, 'email', EMAIL) == 1
    assert ({first, again} <= raw_keys(aws), _review(aws)) == (True, sorted([first, again]))


def test_a_linked_file_of_another_scope_is_listed_never_deleted(aws, worker_context):
    foreign = _put(aws, f'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/raw/csv_upload/{DAY}/up-9.csv')
    own = _put(aws, f'raw/csv_upload/{DAY}/up-1.csv')
    put_feedback(aws, 'c1', 'tickets', s3_raw_uri=_uri(own), also_in_files={_uri(foreign)})
    assert _erase(aws, worker_context, 'source_id', 'c1') == 1
    assert (foreign in raw_keys(aws), _review(aws)) == (True, sorted([own, foreign]))


def test_the_whole_source_erasure_deletes_its_linked_uploads_too(aws, worker_context):
    first, again = _put(aws, f'raw/csv_upload/{DAY}/up-1.csv'), _put(aws, f'raw/csv_upload/{DAY}/up-2.csv')
    put_feedback(aws, 'c1', 'tickets', s3_raw_uri=_uri(again), also_in_files={_uri(first)})
    assert _erase(aws, worker_context, 'source', 'tickets', 'tickets') == 1
    assert ({first, again} & raw_keys(aws), _review(aws)) == (set(), [])
