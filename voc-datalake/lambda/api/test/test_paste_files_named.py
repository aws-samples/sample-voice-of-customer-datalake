"""A pasted review's paste file is always named by its own item (7.184.00, TENETS.md D5): a confirmed paste queues
each review as ``manual-{job_id}-{n}`` (``_confirmed_review_message``), so the same review pasted twice is two items,
each naming its own paste file (``manual_import/…/{job_id}.json``), and neither is ever skipped as a duplicate of the
other; an erasure of either lists that item's own file (``retention.whole_upload_key``). A redelivered message of one
paste adds no item and no link. This pins it: ids that stop carrying the paste's job would make the second paste a
duplicate, its file named by no item."""
from test_csv_links_end_to_end import BUCKET
from test_csv_links_end_to_end import _raw_bucket_and_no_processor_settings as _settings

import manual_import_handler as h
from processor.test.test_csv_updates import deliver, items, world
from shared import retention

REVIEW = {'text': 'The app crashes on start', 'rating': 2, 'author': 'Ann', 'title': None, 'date': '2026-11-20'}
JOB = {'source_origin': 'app_store', 'source_url': 'https://example.com/reviews'}

#: The raw bucket and the processor's settings (test_csv_links_end_to_end.py's fixture), which each test takes.
raw_bucket_and_no_processor_settings = _settings


def _paste_file(job_id: str) -> str:
    return f's3://{BUCKET}/raw/manual_import/2026/11/29/{job_id}.json'


def _pasted(job_id: str) -> dict:
    """The queue message of the paste's one review, as the confirm sends it (the source policy's stamp added)."""
    return {**h._confirmed_review_message(REVIEW, 0, JOB, job_id, _paste_file(job_id)), 'pii_policy_applied': 'allow'}


def test_the_same_review_pasted_twice_is_two_items_each_naming_its_own_paste_file(
        raw_bucket_and_no_processor_settings: None) -> None:
    del raw_bucket_and_no_processor_settings
    with world() as (feedback, _llm):
        first, again = deliver(_pasted('job-1')), deliver(_pasted('job-2'))
        stored = sorted(items(feedback), key=lambda item: item['s3_raw_uri'])
    assert (first['status'], again['status']) == ('success', 'success')
    assert [item['s3_raw_uri'] for item in stored] == [_paste_file('job-1'), _paste_file('job-2')]
    assert [retention.whole_upload_key(item, BUCKET) for item in stored] == [
        'raw/manual_import/2026/11/29/job-1.json', 'raw/manual_import/2026/11/29/job-2.json']
    assert all('also_in_files' not in item for item in stored)


def test_a_redelivered_paste_adds_no_item_and_no_link(raw_bucket_and_no_processor_settings: None) -> None:
    del raw_bucket_and_no_processor_settings
    with world() as (feedback, _llm):
        deliver(_pasted('job-1'))
        assert deliver(_pasted('job-1')) == {'status': 'skipped', 'reason': 'duplicate'}
        (item,) = items(feedback)
    assert (item['s3_raw_uri'], 'also_in_files' in item) == (_paste_file('job-1'), False)
