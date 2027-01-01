"""A review stored under one of a message's ``alias_ids`` is that review (8.00.00, ingestion-plugins-05 #2): a Web
Reviews target that switches its read method, or a relayed review stored under the key before its text prefix, is
skipped as a duplicate, never stored twice. The stored item keeps its id. Through the real ``record_handler``."""
from processor.test import test_source_updates as issues
from processor.test.test_workspace_path import review


def _delivered(*messages: dict) -> tuple[list[dict], list[str]]:
    """Each message delivered in order: the outcomes and the stored items' source ids."""
    with issues.world([issues.insights()] * len(messages)) as (feedback, _llm):  # (one model answer per review)
        outcomes = [issues.deliver(message) for message in messages]
        ids = sorted(str(item['source_id']) for item in feedback.scan()['Items'])
    return outcomes, ids


def test_a_review_stored_under_an_alias_is_a_duplicate():
    outcomes, ids = _delivered(review(id='web_browser'), review(id='web_relayed', alias_ids=['web_other', 'web_browser']))
    assert (outcomes[1], ids) == ({'status': 'skipped', 'reason': 'duplicate'}, ['web_browser'])


def test_an_alias_nothing_is_stored_under_stores_the_review_under_its_own_id():
    outcomes, ids = _delivered(review(id='web_first'), review(id='web_second', alias_ids=['web_other']))
    assert (outcomes[1]['status'], ids) == ('success', ['web_first', 'web_second'])
