"""A stored link outside the item's own scope is listed, never deleted, even by a whole-source erasure (7.181.00): the
rule that deletes (``retention.is_deletable_upload``, the deployment's own CSV / JSON uploads only, through
jobs/retention/copies.py ``_one_upload``) is what keeps it. A deployment item whose ``also_in_files`` holds a
workspace's upload file (a link ``linkable`` never writes, but a stored one is data) keeps that file through the
erasure of its source, which deletes the source's own upload, and the file is on the review list. A link under the
source's own folder is swept with it and so is not listed as kept."""
from jobs.retention import handler
from jobs.retention.test.conftest import erasure_job, put_feedback, raw_keys
from jobs.retention.test.test_linked_files_review import DAY, JOB_ID, _review
from jobs.retention.test.test_whole_file_review import _put, _uri

OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


def test_a_whole_source_erasure_lists_a_foreign_link_and_never_deletes_it(aws, worker_context):
    own = _put(aws, f'raw/csv_upload/{DAY}/up-1.csv')
    foreign = _put(aws, f'ws/{OTHER_WS}/raw/csv_upload/{DAY}/up-9.csv')
    put_feedback(aws, 'c1', 'tickets', s3_raw_uri=_uri(own), also_in_files={_uri(foreign)})
    event = erasure_job(aws, JOB_ID, 'source', 'tickets', legal_basis='GDPR art. 17 request #987', source='tickets')
    assert handler.handle_event(event, worker_context)['deleted_items'] == 1
    assert (own in raw_keys(aws), foreign in raw_keys(aws), foreign in _review(aws)) == (False, True, True)


def test_a_link_under_the_sources_own_folder_is_swept_and_not_listed(aws, worker_context):
    """A stored link that is no upload file but sits under the erased source's own folder (``raw/{source}/``): the
    whole-source erasure's sweep deletes it, so it is not listed as kept for review (7.181.00: 7.179.00 listed it)."""
    own = _put(aws, f'raw/csv_upload/{DAY}/up-1.csv')
    swept = _put(aws, f'raw/tickets/{DAY}/x9.json')
    put_feedback(aws, 'c1', 'tickets', s3_raw_uri=_uri(own), also_in_files={_uri(swept)})
    event = erasure_job(aws, JOB_ID, 'source', 'tickets', legal_basis='GDPR art. 17 request #988', source='tickets')
    assert handler.handle_event(event, worker_context)['deleted_items'] == 1
    assert (swept in raw_keys(aws), swept in _review(aws)) == (False, False)
