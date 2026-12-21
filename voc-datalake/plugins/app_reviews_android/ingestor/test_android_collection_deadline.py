"""Android's collection stops when its part runs out of time (7.626.00): before a storefront and between its paging
rounds; what it got comes back as ``StoppedForTime``, which moves no watermark (_shared/app_reviews_utils.py)."""
import sys
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from test_app_reviews_android_handler_mutation import ACME, _build, android  # noqa: F401 (android: a fixture)

from _shared import app_reviews_parts as parts
from _shared.app_reviews_utils import StoppedForTime
from _shared.test.test_app_reviews_collection_stopped import budget_saying


def pages(per_page: int, last: int | None = None):
    """``google_play_scraper.reviews``: pages of *per_page* reviews, newest first, one more after each (none after page
    *last*); and its calls."""
    calls: list[int] = []

    def reviews(_package, **kwargs):
        start = len(calls) * per_page
        calls.append(kwargs["count"])
        newest = datetime(2026, 1, 1, tzinfo=UTC)
        page = [{"reviewId": f"r{n}", "content": f"review {n}", "at": newest - timedelta(minutes=n)}
                for n in range(start, start + per_page)]
        return page, SimpleNamespace(token=None if last is not None and len(calls) >= last else f"t{len(calls)}")

    return calls, reviews


def collected(android, budget: parts.RunBudget, *, per_page: int = 200, last: int | None = None,  # noqa: F811
              **app):
    ingestor = _build(android, ACME)
    ingestor.budget = budget
    config = android.AndroidAppConfig(**{**vars(ingestor.app_configs[0]), **app})
    calls, reviews = pages(per_page, last)
    with patch.object(sys.modules["play_client"], "reviews", reviews):
        return ingestor._collect_reviews_for_app(config), calls


def test_out_of_time_between_paging_rounds_it_keeps_what_it_got(android):  # noqa: F811
    # (the storefront's check: always yes; the second round's: yes; the third round's: no)
    result, calls = collected(android, budget_saying(True), max_reviews_per_run=500, lang="ko")
    assert isinstance(result, StoppedForTime)
    assert (len(result), (result.started, result.total), calls) == (400, (1, 1), [200, 200])


def test_out_of_time_before_a_storefront_the_rest_wait(android):  # noqa: F811
    ingestor = _build(android, ACME)
    ingestor.max_countries = 3
    ingestor.budget = budget_saying()  # (the first storefront always starts; the second's check says no)
    config = ingestor.app_configs[0]
    calls, reviews = pages(3)
    with patch.object(sys.modules["play_client"], "reviews", reviews):
        result = ingestor._collect_reviews_for_app(config)
    assert isinstance(result, StoppedForTime)
    assert ((result.started, result.total), len(calls)) == ((1, 3), 1)


@pytest.mark.parametrize("budget", [parts.RunBudget(None), parts.RunBudget(lambda: 900_000)], ids=["none", "time"])
def test_with_time_left_it_is_unchanged(android, budget):  # noqa: F811
    # (its last page reaches the cap: no time is asked for a page more, so a full collection is never called cut)
    result, calls = collected(android, budget, max_reviews_per_run=500, lang="ko")
    assert (type(result), len(result), calls) == (list, 500, [200, 200, 100])


def test_its_send_is_kept_time_for_as_it_collects(android):  # noqa: F811
    # (round 1: on a cap of 200 s, 20,000 reviews could page until 320 s were left and send for 1,000; counted on what
    # is held, a part of 300 s stops when what it holds would no longer send in time)
    result, calls = collected(android, parts.RunBudget(lambda: 300_000), max_reviews_per_run=20_000, lang="ko")
    assert isinstance(result, StoppedForTime)
    # (120 s + 0.05 s each fits 3,600 due: the 18th page is asked with 3,400 held and one page more, 3,600; the 19th,
    # with 3,800 due, is not)
    assert (len(result), len(calls)) == (3_600, 18)


def test_an_app_of_20000_reviews_in_a_fresh_part_collects_and_ends(android):  # noqa: F811
    # (voc-lead's review: its reserve was 1,120 s, past the part's 900, so it collected nothing on every run; now its
    # one storefront is read to its end, and as a whole collection it moves its watermarks)
    result, calls = collected(android, parts.RunBudget(lambda: 900_000), max_reviews_per_run=20_000, lang="ko", last=3)
    assert (type(result), len(result), calls) == (list, 600, [200, 200, 200])
