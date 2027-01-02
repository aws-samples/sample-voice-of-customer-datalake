"""A stored app connector the run's checks refuse is named on the run row (_shared/app_reviews_config.py).

Before this a connector whose stored ``app_id`` / ``package_name`` failed ``ios_app_id`` / ``android_package_name``
was skipped with a log line only: its run completed without it, so an admin saw that app silently stop collecting.
Now ``load_app_configs`` hands each skip to ``on_skip`` and a run's first part adds the line to its run warnings (the
``errors`` of its completed row); a later part, which loads the connectors again, does not list it twice.
"""

import json
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any
from unittest.mock import patch

from _shared import app_reviews_parts as parts
from _shared.app_reviews_config import MAX_SKIPPED_LINE, SkippedConnector, skipped_line
from _shared.test.ingestor_fixtures import offline_ingestor_construction
from _shared.test.scoped_secret import scoped_secret
from app_reviews_ios.ingestor.handler import IOSAppReviewsIngestor

BAD_LINE = "iOS app connector Bad skipped: app_id is not a numeric App Store id"
SECRET = {"configs": json.dumps([{"app_name": "Bad", "app_id": "12/../lookup"}, {"app_name": "Good", "app_id": "42"}])}


@contextmanager
def _offline() -> Generator[None]:
    """Construct ingestors with no AWS, reading ``SECRET``."""
    with (
        offline_ingestor_construction(),
        patch("_shared.plugin_secrets.get_secret", return_value=scoped_secret(**SECRET)),
        patch("app_reviews_ios.ingestor.handler.create_session"),
    ):
        yield


def _built() -> IOSAppReviewsIngestor:
    with _offline():
        return IOSAppReviewsIngestor(None)


def test_the_skipped_connector_is_named_once_the_first_part_reports():
    ingestor = _built()
    assert [app.name for app in ingestor.app_configs] == ["Good"]
    assert ingestor.skipped_connectors == [SkippedConnector("12/../lookup", BAD_LINE)]
    ingestor.report_skipped_connectors()
    assert ingestor.run_warnings == [BAD_LINE]


def test_a_later_part_does_not_list_it_again():
    ingestor = _built()
    ingestor.carried = parts.Carried(part=2, apps=(("42", "Good"),))
    ingestor.report_skipped_connectors()
    assert ingestor.run_warnings == []


def test_a_run_reports_them_before_it_runs():
    seen: dict[str, Any] = {}

    def run(self: IOSAppReviewsIngestor) -> dict:
        seen["warnings"] = list(self.run_warnings)
        return {"status": "completed"}

    with _offline(), patch.object(IOSAppReviewsIngestor, "run", run):
        assert IOSAppReviewsIngestor.run_in_scope(None, {}, None) == {"status": "completed"}
    assert seen["warnings"] == [BAD_LINE]


def test_a_run_now_of_one_app_lists_only_that_apps_skipped_connector():
    """(REVIEW-3 ingestion-plugins-01) A Run now of app 42 named connector Bad, which that run never tried."""
    seen: dict[str, list[str]] = {}

    def run(self: IOSAppReviewsIngestor) -> dict:
        seen[self.app_configs[0].app_id if self.app_configs else "none"] = list(self.run_warnings)
        return {"status": "completed"}

    with _offline(), patch.object(IOSAppReviewsIngestor, "run", run):
        IOSAppReviewsIngestor.run_in_scope(None, {"app_id": "42"}, None)
        IOSAppReviewsIngestor.run_in_scope(None, {"app_id": "12/../lookup"}, None)
    assert seen == {"42": [], "none": [BAD_LINE]}


def test_the_line_names_an_unnamed_connector_and_is_cut():
    assert skipped_line("Android", "  ", ValueError("x")) == "Android app connector (unnamed) skipped: x"
    assert len(skipped_line("iOS", "N" * 500, ValueError("x"))) == MAX_SKIPPED_LINE
