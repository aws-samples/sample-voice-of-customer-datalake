"""A ``refresh_only`` copy (8.00.00, G218: a GitHub issue that left its source's Labels filter) refreshes the stored item
in place and never stores a new one. Driven through the real ``record_handler`` against moto tables, as the in-place
refreshes are (test_source_updates.py)."""
from processor.test.test_source_updates import CHANGED, deliver, issue_message, non_github_issue_copy, stored, world


def refresh(message: dict) -> dict:
    return {**message, "refresh_only": True}


def test_a_stored_issue_takes_the_refresh_its_new_labels_and_state():
    with world() as (feedback, llm):
        deliver(issue_message())
        deliver(refresh(issue_message(CHANGED, labels=["question"], state="closed")))
        item = stored(feedback)
    assert (item["issue_attributes"]["labels"], item["issue_attributes"]["state"], llm.call_count) == (
        ["question"], "closed", 1)


def test_with_no_stored_issue_nothing_is_stored_and_no_model_is_called():
    with world() as (feedback, llm):
        outcome = deliver(refresh(issue_message(CHANGED)))
        items = feedback.scan()["Items"]
    assert (outcome["status"], items, llm.call_count) == ("skipped", [], 0)


def test_a_source_that_is_not_update_capable_never_stores_one_either():
    with world() as (feedback, llm):
        outcome = deliver(refresh(non_github_issue_copy()))
        items = feedback.scan()["Items"]
    assert (outcome["status"], items, llm.call_count) == ("skipped", [], 0)


def test_the_flag_is_not_kept_on_the_stored_item():
    with world() as (feedback, _llm):
        deliver(issue_message())
        deliver(refresh(issue_message(CHANGED, labels=["question"])))
        item = stored(feedback)
    assert "refresh_only" not in item
