"""An erased review's sentence hashes leave an engineering run's META with its id (8.00.00; jobs/retention/
engineering_lineage.py ``_run_update``, shared/review_sentences.py): they are a copy derived from the review (D5)."""
from jobs.retention.engineering_lineage import _run_update

RUN = {'job_id': 'er_1', 'mode': 'erase'}
HASH_A, HASH_B = '12:' + 'a' * 32, '9:' + 'b' * 32


def test_the_erased_reviews_hashes_go_and_the_others_stay():
    meta = {'feedback': {'ids': ['fb_gone', 'fb_kept'], 'count': 5, 'category': 'checkout',
                         'review_hashes': {'fb_gone': [HASH_A], 'fb_kept': [HASH_B]}}}
    update = _run_update(meta, {'fb_gone'}, RUN)
    assert update is not None
    new = update['ExpressionAttributeValues'][':new']
    assert new == {'ids': ['fb_kept'], 'count': 5, 'category': 'checkout', 'review_hashes': {'fb_kept': [HASH_B]}}
    # (conditional on the whole feedback read, as before)
    assert update['ExpressionAttributeValues'][':old'] == meta['feedback']


def test_a_run_started_before_8_00_is_marked_as_before():
    meta = {'feedback': {'ids': ['fb_gone', 'fb_kept'], 'count': 5, 'category': 'checkout'}}
    update = _run_update(meta, {'fb_gone'}, RUN)
    assert update is not None
    assert update['ExpressionAttributeValues'][':new'] == {'ids': ['fb_kept'], 'count': 5, 'category': 'checkout'}
