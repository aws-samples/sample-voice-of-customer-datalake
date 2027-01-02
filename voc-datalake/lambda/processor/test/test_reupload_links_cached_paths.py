"""The other two ways a re-upload ends "skipped, duplicate" link its file too (follow-up d, the commit review's
must-fix): the idempotency layer answering a second copy within its hour from the first copy's ``None``
(``_process_feedback_idempotent``: the duplicate check never runs for it), and a put lost to a concurrent first ingest
(``_after_lost_put``). Before the fix only the duplicate check linked, so a second file uploaded within the hour was
named by no item. On moto, through the real ``record_handler``."""
from contextlib import AbstractContextManager, nullcontext
from typing import Any
from unittest.mock import MagicMock, patch

from processor import handler
from processor.test.test_csv_updates import csv_message, deliver, items, world
from processor.test.test_reupload_file_links import AGAIN, FIRST, _raw_bucket

__all__ = ['_raw_bucket']   # (the autouse fixture: the processor's raw bucket, from the re-upload tests)

SKIPPED = {'status': 'skipped', 'reason': 'duplicate'}


def _second_copy(first: str | None, during: AbstractContextManager[Any]) -> tuple[dict, dict]:
    """``(the second copy's answer, the stored item)``: a first copy in ``first`` (None: stored with no file), then
    a second copy in ``AGAIN`` delivered inside ``during``."""
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=first))
        with during:
            answer = deliver(csv_message(s3_raw_uri=AGAIN))
        (item,) = items(feedback)
    return answer, item


def test_a_copy_the_idempotency_layer_answers_from_its_first_still_links_its_file() -> None:
    # The second copy within the hour: the layer returns the first copy's result (None), never running the check.
    cached = patch.multiple(handler, persistence_layer=MagicMock(), idempotency_config=MagicMock(),
                            _process_feedback_idempotent=MagicMock(return_value=None))
    answer, item = _second_copy(FIRST, cached)
    assert (answer, item.get('also_in_files')) == (SKIPPED, {AGAIN})


def test_an_item_stored_with_no_file_still_gets_its_re_uploads_file() -> None:
    """Its first upload's archive put failed, so the item has no ``s3_raw_uri``: the link's condition still takes."""
    _answer, item = _second_copy(None, nullcontext())
    assert ('s3_raw_uri' in item, item.get('also_in_files')) == (False, {AGAIN})


def test_a_put_lost_to_a_concurrent_first_ingest_still_links_its_file() -> None:
    # The second copy passed the check before the first was written, built its item, and lost the put.
    answer, item = _second_copy(FIRST, patch.object(handler, 'check_duplicate', return_value=False))
    assert (answer, item.get('also_in_files')) == (SKIPPED, {AGAIN})
