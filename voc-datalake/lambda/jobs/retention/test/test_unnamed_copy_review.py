"""voc-retention lists a raw copy an erased item points at but does not own, wherever it sits (TENETS.md D5).

An item's ``s3_raw_uri`` names its own per-item archive (named after its ``source_id``: ``item_raw_objects``), which
goes with it, or a whole file of its upload. Any other key under the item's own scope's raw root (a copy named after
another item, a versioned copy of another stem, the copy of an item with no ``source_id``) is no archive the per-item
delete takes, so it was neither deleted nor listed: kept silently. It is now listed for review (keys only, nothing new
deleted); a whole-source erasure still sweeps its own ``raw/{source}/`` folder and lists nothing it swept.
"""
from typing import Any

from jobs.retention import handler
from jobs.retention.test.conftest import BUCKET, days_ago, erasure_job, put_feedback, raw_keys
from jobs.retention.test.test_whole_file_review import _put, _uri
from shared import retention

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
JOB_ID = 'er_00000000c0de'
BASIS = 'GDPR art. 17 request #789'
EMAIL = 'jane@example.com'
DAY = '2026/01/01'
DIGEST = '0123456789abcdef'
DEPLOYMENT_JOBS = 'JOB#erasure'


def _review(aws) -> list[str]:
    row = aws['aggregates'].get_item(Key={'pk': DEPLOYMENT_JOBS, 'sk': JOB_ID})['Item']
    return list(row.get('files_needing_review', {}).get('keys', []))


def _erase(aws, worker_context, field: str, value: str, source: str | None = None) -> tuple[int, int]:
    """``(items deleted, raw files deleted)`` of one deployment erasure run."""
    event = erasure_job(aws, JOB_ID, field, value, legal_basis=BASIS, source=source)
    result = handler.handle_event(event, worker_context)
    return result['deleted_items'], result['deleted_objects']


def _after(aws, key: str) -> tuple[bool, list[str]]:
    """``(is key still in the bucket, the keys the job row lists for review)``."""
    return key in raw_keys(aws), _review(aws)


def _ws_item(aws, feedback_id: str, key: str, **extra: Any) -> None:
    aws['feedback'].put_item(Item={
        'pk': f'WS#{WS}#SOURCE#tickets', 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id,
        'source_id': feedback_id, 'source_platform': 'tickets', 'date': days_ago(1), 's3_raw_uri': _uri(key),
        'gsi1pk': f'WS#{WS}#DATE#{days_ago(1)}', **extra})


# Copies the item does not own: kept and listed.

def test_a_copy_named_after_another_item_is_kept_and_listed(aws, worker_context):
    """Named after another item (``r9``), and a versioned copy of that other stem: neither is the item's own."""
    named, versioned = _put(aws, f'raw/tickets/{DAY}/r9.json'), _put(aws, f'raw/tickets/{DAY}/r9/{DIGEST}.json')
    put_feedback(aws, 'r1', 'tickets', s3_raw_uri=_uri(named), metadata={'email': EMAIL})
    put_feedback(aws, 'r2', 'tickets', s3_raw_uri=_uri(versioned), metadata={'email': EMAIL})
    assert _erase(aws, worker_context, 'email', EMAIL) == (2, 0)
    kept, listed = (named in raw_keys(aws), versioned in raw_keys(aws)), sorted(_review(aws))
    assert (kept, listed) == ((True, True), sorted([named, versioned]))


def test_a_workspace_items_unnamed_copy_is_kept_and_listed(aws, worker_context):
    other = _put(aws, f'ws/{WS}/raw/tickets/{DAY}/r9.json')
    _ws_item(aws, 'r1', other, metadata={'email': EMAIL})
    assert _erase(aws, worker_context, 'email', EMAIL) == (1, 0)
    assert _after(aws, other) == (True, [other])


def test_the_copy_of_an_item_with_no_source_id_is_kept_and_listed(aws, worker_context):
    copy = _put(aws, f'raw/tickets/{DAY}/n1.json')
    put_feedback(aws, 'n1', 'tickets', s3_raw_uri=_uri(copy), metadata={'email': EMAIL})
    aws['feedback'].update_item(Key={'pk': 'SOURCE#tickets', 'sk': 'FEEDBACK#n1'}, UpdateExpression='REMOVE source_id')
    assert _erase(aws, worker_context, 'email', EMAIL) == (1, 0)
    assert _after(aws, copy) == (True, [copy])


def test_an_unnamed_copy_is_returned_by_whole_upload_key():
    key = f'raw/tickets/{DAY}/r9.json'
    item = {'pk': 'SOURCE#tickets', 'sk': 'FEEDBACK#r1', 'source_id': 'r1', 's3_raw_uri': _uri(key)}
    assert retention.whole_upload_key(item, BUCKET) == key


# Guards: what the item owns still goes with it; a whole-source erasure's own sweep lists nothing.

def test_the_items_own_named_copy_is_still_deleted_and_not_listed(aws, worker_context):
    own = _put(aws, f'raw/tickets/{DAY}/r1.json')
    put_feedback(aws, 'r1', 'tickets', s3_raw_uri=_uri(own))
    assert _erase(aws, worker_context, 'source_id', 'r1') == (1, 1)
    assert _after(aws, own) == (False, [])


def test_a_whole_source_erasure_sweeps_an_unnamed_copy_and_lists_nothing(aws, worker_context):
    other = _put(aws, f'raw/tickets/{DAY}/r9.json')
    put_feedback(aws, 'r1', 'tickets', s3_raw_uri=_uri(other))
    assert _erase(aws, worker_context, 'source', 'tickets', 'tickets')[0] == 1
    assert _after(aws, other) == (False, [])
