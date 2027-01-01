"""A ``refresh_only`` copy travels inline and is archived here only once a stored item takes it (ingestion-plugins-04
/-05, 8.00.00): an issue that never matched its source's Labels filter, or a comment on one, is never kept in the raw
lake, while a stored issue's refresh keeps its raw copy, named on the item (``also_archived_on``) so an erasure deletes
it with the item. Driven through the real ``record_handler`` against moto, as test_refresh_only.py."""
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

from processor.test.test_source_updates import CHANGED, deliver, issue_message, stored, world
from shared.test.raw_lake_fixtures import raw_keys, raw_lake_client
from shared.test.source_profile_fixtures import seeded_source_profiles

PAYLOAD = '{"number": 7, "labels": [{"name": "question"}]}'
#: The source keeps its raw copies (an unreadable or absent policy writes none: shared/raw_fallback.py).
ALLOW = [{'id': 'github_issues', 'label': 'Issues', 'pii': 'allow'}]


def inline_refresh() -> dict:
    """The refresh as the GitHub plugin now sends it: no ``s3_raw_uri``, the copy it would have archived inline."""
    message = issue_message(CHANGED, labels=["question"])
    return {**message, "refresh_only": True, "raw_data": {"raw_content": PAYLOAD, "raw_item": message}}


@contextmanager
def lake() -> Generator[tuple[Any, Any], None, None]:
    """The processor's world with a raw bucket and an allow profile: (the feedback table, the bucket's client)."""
    with world() as (feedback, _llm), raw_lake_client() as s3, seeded_source_profiles(ALLOW):
        yield feedback, s3


def test_a_stored_issues_refresh_is_archived_and_named_on_the_item():
    with lake() as (feedback, s3):
        deliver(issue_message())
        before = raw_keys(s3)
        deliver(inline_refresh())
        # (the refresh's Silver version, silver/…, is the item's own history: test_silver_history.py)
        archived = [key for key in raw_keys(s3) if key not in before and key.startswith("raw/")]
        item = stored(feedback)
    today = datetime.now(UTC).strftime("%Y/%m/%d")
    assert len(archived) == 1
    assert archived[0].startswith(f"raw/github_issues/{today}/")
    assert item["also_archived_on"] == {f"github_issues/{today}"}
    assert item["issue_attributes"]["labels"] == ["question"]


def test_with_no_stored_issue_nothing_is_archived():
    with lake() as (feedback, s3):
        outcome = deliver(inline_refresh())
        keys = raw_keys(s3)
        items = feedback.scan()["Items"]
    assert (outcome["status"], keys, items) == ("skipped", [], [])
