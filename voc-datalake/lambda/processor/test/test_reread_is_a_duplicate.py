"""A review an ingestor sends again, after a run whose send failed, is a duplicate the processor skips (7.624.00).

A run whose send fails moves no watermark (plugins/_shared/base_ingestor.py), so the next run sends again the reviews
it read, some of which may have reached the queue before the failure: the processor stores each once.
"""
from typing import Any

from processor.test import test_source_updates as issues
from processor.test.test_workspace_path import review


def _delivered_twice(*, idempotent: bool = False) -> tuple[dict[str, Any], dict[str, Any], int, int]:
    """The same review delivered twice: both outcomes, how many items are stored and how many model calls ran."""
    with issues.world(idempotent=idempotent) as (feedback, llm):
        first = issues.deliver(review())
        again = issues.deliver(review())
        items = feedback.scan()['Items']
    return first, again, len(items), llm.call_count


def test_a_review_sent_again_is_stored_once_and_enriched_once():
    first, again, stored, calls = _delivered_twice()
    assert (first['status'], again, stored, calls) == ('success', {'status': 'skipped', 'reason': 'duplicate'}, 1, 1)


def test_within_the_hour_the_idempotency_layer_answers_it_before_the_duplicate_check():
    # (what only a replay shows: the second delivery answers with the first's own outcome, never the duplicate check's
    # skip; one item and one model call would hold whichever layer answered)
    first, again, stored, calls = _delivered_twice(idempotent=True)
    assert (first['status'], 'feedback_id' in first, again, stored, calls) == ('success', True, first, 1, 1)
