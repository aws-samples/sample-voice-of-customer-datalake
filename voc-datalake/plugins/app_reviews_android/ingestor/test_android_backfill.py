"""Android's backfill (8.00.00, G212): a collection its part's time stopped between its pages says where (its locale,
the next page's continuation token and the reviews still due), and the app's next collection goes on from that page
(_shared/backfill_cursor.py), so an app whose collection never fits its part still gets its older pages."""
import sys
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

from test_app_reviews_android_handler_mutation import ACME, _build, android  # noqa: F401 (android: a fixture)

from _shared import app_reviews_parts as parts
from _shared.app_reviews_utils import StoppedForTime
from _shared.test.offline_plugin_imports import import_plugin_client_offline
from _shared.test.test_app_reviews_collection_stopped import budget_saying

play_client = import_plugin_client_offline(__file__, "play_client")


def store(per_page: int = 200):
    """``google_play_scraper.reviews``: pages of *per_page* reviews, each with a next page's token; and the
    continuation tokens it was asked with (None for a first page)."""
    asked: list[Any] = []   # (the library's own token type, or None for a first page)

    def reviews(_package, **kwargs):
        asked.append(kwargs.get("continuation_token"))
        newest = datetime(2026, 1, 1, tzinfo=UTC)
        start = (len(asked) - 1) * per_page
        page = [{"reviewId": f"r{n}", "content": f"review {n}", "at": newest - timedelta(minutes=n)}
                for n in range(start, start + per_page)]
        return page, SimpleNamespace(token=f"t{len(asked)}")

    return asked, reviews


class TestTheClient:
    def test_a_fetch_stopped_for_time_names_the_next_pages_token(self):
        asked, reviews = store()
        answers = iter([True])
        with patch.object(play_client, "reviews", reviews):
            fetch = play_client.fetch_reviews_for_country("com.x", country="kr", count=1000, sort_by="newest",
                                                          lang="ko", has_time=lambda _held: next(answers, False))
        assert (len(fetch.reviews), fetch.resume, len(asked)) == (400, "t2", 2)

    def test_a_fetch_goes_on_from_a_kept_token(self):
        asked, reviews = store()
        with patch.object(play_client, "reviews", reviews):
            fetch = play_client.fetch_reviews_for_country("com.x", country="kr", count=200, sort_by="newest",
                                                          lang="ko", resume_token="kept")
        token = asked[0]
        assert isinstance(token, play_client._ContinuationToken)
        assert (token.token, token.lang, token.country, token.sort, len(fetch.reviews), fetch.resume) == (
            "kept", "ko", "kr", play_client.Sort.NEWEST.value, 200, None)

    def test_a_fetch_read_to_its_count_names_none(self):
        _, reviews = store()
        with patch.object(play_client, "reviews", reviews):
            fetch = play_client.fetch_reviews_for_country("com.x", country="kr", count=400, sort_by="newest", lang="ko")
        assert (len(fetch.reviews), fetch.resume) == (400, None)


def collected(android, budget: parts.RunBudget, *, place: dict | None = None, **app):  # noqa: F811
    ingestor = _build(android, ACME)
    ingestor.budget = budget
    config = android.AndroidAppConfig(**{**vars(ingestor.app_configs[0]), **app})
    asked, reviews = store()
    with patch.object(sys.modules["play_client"], "reviews", reviews), \
            patch.object(ingestor, "backfill_place", lambda _app: place):
        return ingestor._collect_reviews_for_app(config), asked


class TestTheCollection:
    def test_stopped_between_its_pages_it_keeps_its_locale_token_and_the_reviews_due(self, android):  # noqa: F811
        # (the storefront's check: always yes; the second round's: yes; the third round's: no)
        result, _ = collected(android, budget_saying(True), max_reviews_per_run=1000, lang="ko", country="kr")
        assert isinstance(result, StoppedForTime)
        assert (len(result), result.resume) == (400, {"locale": ["ko", "kr"], "token": "t2", "remaining": 600})

    def test_it_goes_on_from_the_kept_page_for_the_reviews_still_due(self, android):  # noqa: F811
        place = {"locale": ["ko", "kr"], "token": "t2", "remaining": 300}
        result, asked = collected(android, parts.RunBudget(None), place=place, max_reviews_per_run=1000)
        first = asked[0]
        assert isinstance(first, sys.modules["play_client"]._ContinuationToken)
        assert (type(result), len(result), first.token, first.lang, first.country) == (list, 300, "t2", "ko", "kr")

    def test_a_place_that_does_not_read_as_one_reads_from_the_newest(self, android):  # noqa: F811
        for place in ({"locale": ["ko"], "token": "t2", "remaining": 3}, {"locale": ["ko", "kr"], "token": "",
                      "remaining": 3}, {"locale": ["ko", "kr"], "token": "t2", "remaining": 0}):
            _, asked = collected(android, parts.RunBudget(None), place=place, lang="ko")
            assert asked[0] is None
