"""An item's other date folders go with it (8.00.00, G94; shared/retention.py ``other_archive_folders``).

On the old code a run deleted only the folder the item's ``s3_raw_uri`` names, so a later day's copy of the same review
stayed until a whole-source erasure. Now every folder the item records (``also_archived_on``) goes, every version, in
its own scope only; an item past the record's cap (``archived_more``) has its source's raw folder listed for review.
"""
from __future__ import annotations

from typing import Any, Final

from jobs.retention import handler
from jobs.retention.test.conftest import BUCKET, erasure_job, put_feedback, raw_keys, version_count
from jobs.retention.test.test_file_rewrite import erase_pat
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS

DIGEST: Final = '0123456789abcdef'
FIRST: Final = f'raw/web/2026/12/01/r1/{DIGEST}.json'
LATER: Final = f'raw/web/2026/12/02/r1/{DIGEST}.json'
LEGACY_LATER: Final = 'raw/web/2026/12/03/r1.json'
SOMEONE_ELSE: Final = f'raw/web/2026/12/02/r2/{DIGEST}.json'


def _put(aws: dict[str, Any], *keys: str) -> None:
    for key in keys:
        aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=b'{}')


def test_every_recorded_folder_and_its_legacy_key_go_with_the_item(aws, worker_context):
    _put(aws, FIRST, LATER, LEGACY_LATER, SOMEONE_ELSE)
    put_feedback(aws, 'r1', 'web', author='Pat', s3_raw_uri=f's3://{BUCKET}/{FIRST}',
                 also_archived_on={'web/2026/12/02', 'web/2026/12/03'})

    job = erase_pat(aws, worker_context)

    assert raw_keys(aws) == {SOMEONE_ELSE}
    assert job['deleted_objects'] == 3


def test_an_item_with_no_own_archive_still_takes_its_recorded_folders(aws, worker_context):
    _put(aws, LATER)
    put_feedback(aws, 'r1', 'web', author='Pat', also_archived_on={'web/2026/12/02'})

    erase_pat(aws, worker_context)

    assert raw_keys(aws) == set()


def test_a_workspace_items_folders_are_under_its_own_root_only(aws, worker_context):
    """A workspace's erasure by email: its item's later folder under ``ws/{ws}/raw/`` goes, the deployment's same
    place stays (never another scope's object)."""
    mine = f'ws/{WS}/raw/web/2026/12/02/r1/{DIGEST}.json'
    _put(aws, mine, LATER)
    aws['feedback'].put_item(Item={'pk': f'WS#{WS}#SOURCE#web', 'sk': 'FEEDBACK#r1', 'feedback_id': 'r1',
                                   'source_id': 'r1', 'source_platform': 'web', 'date': '2026-12-01',
                                   'metadata': {'email': 'pat@example.com'}, 'also_archived_on': {'web/2026/12/02'}})

    handler.handle_event(erasure_job(aws, JOB_ID, 'email', 'pat@example.com', legal_basis=BASIS), worker_context)

    assert raw_keys(aws) == {LATER}


def test_an_item_past_the_cap_lists_its_sources_folder(aws, worker_context):
    _put(aws, FIRST, SOMEONE_ELSE)
    put_feedback(aws, 'r1', 'web', author='Pat', s3_raw_uri=f's3://{BUCKET}/{FIRST}', archived_more=True)

    job = erase_pat(aws, worker_context)

    assert job['files_needing_review']['keys'] == ['raw/web/']


ALIAS_COPY: Final = f'raw/web/2026/12/02/r1alias/{DIGEST}.json'


def test_an_alias_copys_folder_goes_with_the_item_every_version(aws, worker_context):
    """(ingestion-plugins-05) A Web Reviews copy skipped because the item is stored under one of its ``alias_ids`` was
    archived under its own stem: recorded as ``also_archived_as``, it goes with the item's field erasure (before, only
    a whole-source erasure reached it)."""
    _put(aws, FIRST, ALIAS_COPY, ALIAS_COPY, SOMEONE_ELSE)   # (two versions of the copy)
    put_feedback(aws, 'r1', 'web', author='Pat', s3_raw_uri=f's3://{BUCKET}/{FIRST}',
                 also_archived_as={'web/2026/12/02/r1alias'})

    job = erase_pat(aws, worker_context)

    assert raw_keys(aws) == {SOMEONE_ELSE}
    assert version_count(aws, 'raw/web/2026/12/02/r1alias/') == 0
    assert job['deleted_objects'] == 2   # (files: the item's own and the copy's)


def test_a_foreign_alias_entry_is_ignored(aws, worker_context):
    """A malformed or whole-file ``also_archived_as`` entry deletes nothing; another workspace's object is never
    reached from a deployment item."""
    upload = 'raw/csv_upload/2026/12/02/r2/up.csv'
    theirs = f'ws/{WS}/raw/web/2026/12/02/r2/{DIGEST}.json'
    _put(aws, FIRST, SOMEONE_ELSE, upload, theirs)
    put_feedback(aws, 'r1', 'web', author='Pat', s3_raw_uri=f's3://{BUCKET}/{FIRST}',
                 also_archived_as={'web/2026/12/02/..', 'csv_upload/2026/12/02/r2', f'ws/{WS}/raw/web/r2',
                                   'web/2026/12/r2', 'web/2026/12/02/r 2'})

    erase_pat(aws, worker_context)

    assert raw_keys(aws) == {SOMEONE_ELSE, upload, theirs}
