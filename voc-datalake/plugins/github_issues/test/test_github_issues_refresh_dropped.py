"""An issue that leaves the configured Labels filter still refreshes its stored copies (8.00.00, G218).

Before, a changed issue outside the filter was not sent at all, so the issue and the comments stored while it matched
kept their old labels and state for good. Now the poller sends it and its comments as ``refresh_only`` copies: the
processor refreshes a stored item in place and never stores a new one (processor/test/test_refresh_only.py). A
repository's first listing stored nothing yet, so it sends no refresh and fetches no comments for such an issue.
"""
import json
from unittest.mock import patch

from github_fixtures import ISSUES_PATH, REPO, FakeGitHub, comment, issue, ok
from github_ingestor_fixtures import WATERMARK_KEY, WatermarkTable, ingestor_with, sent_items

from _shared.test.workspace_fixtures import WS
from shared.test.source_profile_fixtures import seeded_source_profiles

COMMENTS_PATH = f"/repos/{REPO}/issues/1/comments"
LISTED_BEFORE = {"since": "2026-01-01T00:00:00Z", "boundary": []}
#: The issue as it is now: relabelled from "feedback" to "question", one comment, and one bot comment.
RELABELLED = issue(1, "2026-01-05T00:00:00Z", comments=2, labels=[{"name": "question"}])


def run_with_labels_feedback(watermark: dict | None) -> tuple[list[dict], FakeGitHub, WatermarkTable]:
    github = FakeGitHub({
        ISSUES_PATH: [ok([RELABELLED])],
        COMMENTS_PATH: [ok([comment(10, 1), comment(11, 1, user={"login": "bot", "type": "Bot"})])],
    })
    watermarks = WatermarkTable({WATERMARK_KEY: json.dumps(watermark)} if watermark else None)
    with ingestor_with(github, watermarks, labels="feedback") as ingestor:
        ingestor.run()
    return sent_items(ingestor), github, watermarks


def test_the_issue_and_its_comments_are_sent_as_refreshes_with_their_new_labels():
    sent, _, _ = run_with_labels_feedback(LISTED_BEFORE)
    assert [(item["id"], item.get("refresh_only"), item["issue_attributes"]["labels"]) for item in sent] == [
        ("acme/Kiro#1", True, ["question"]), ("acme/Kiro#1/comment-10", True, ["question"])]


def test_a_matching_issue_is_sent_as_before_with_no_refresh_flag():
    github = FakeGitHub({ISSUES_PATH: [ok([issue(1, "2026-01-05T00:00:00Z", labels=[{"name": "feedback"}])])]})
    watermarks = WatermarkTable({WATERMARK_KEY: json.dumps(LISTED_BEFORE)})
    with ingestor_with(github, watermarks, labels="feedback") as ingestor:
        ingestor.run()
    assert [("refresh_only" in item) for item in sent_items(ingestor)] == [False]


def test_a_first_listing_sends_no_refresh_and_fetches_no_comments():
    sent, github, _ = run_with_labels_feedback(None)
    assert (sent, github.paths()) == ([], [ISSUES_PATH])


def test_the_watermark_moves_past_the_refreshed_issue():
    _, _, watermarks = run_with_labels_feedback(LISTED_BEFORE)
    assert (watermarks.state()["since"], watermarks.state()["boundary"]) == ("2026-01-05T00:00:00Z", [1])


def test_a_refresh_is_sent_inline_and_never_archived_by_the_ingestor():
    # ingestion-plugins-04: an issue outside the filter, and its comments, are archived only by the processor once a
    # stored copy takes them (processor/test/test_refresh_only.py); before, each was written to the raw lake for good.
    github = FakeGitHub({
        ISSUES_PATH: [ok([RELABELLED])],
        COMMENTS_PATH: [ok([comment(10, 1)])],
    })
    watermarks = WatermarkTable({WATERMARK_KEY: json.dumps(LISTED_BEFORE)})
    with patch("_shared.base_ingestor.RAW_DATA_BUCKET", "raw-bucket"), \
            seeded_source_profiles(workspaces={WS: [{"id": "test_source", "pii": "allow"}]}), \
            ingestor_with(github, watermarks, labels="feedback") as ingestor:
        ingestor.run()
    ingestor.s3.put_object.assert_not_called()
    sent = sent_items(ingestor)
    assert [(item["s3_raw_uri"], item["raw_data"]["raw_item"]["id"]) for item in sent] == [
        (None, "acme/Kiro#1"), (None, "acme/Kiro#1/comment-10")]
    assert json.loads(sent[0]["raw_data"]["raw_content"])["number"] == 1
