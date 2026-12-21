"""A collection its part's time cut short is sent but moves no watermark (7.626.00, voc-lead's 15:14 yes).

``process_app_reviews`` moved ``<app>_last_published_at`` to the newest review it collected, so a collection
cut short (a storefront left, the older pages of one) would have passed the reviews it never read: filtered
out on the next run, lost. A ``StoppedForTime`` collection is sent, none of the app's watermarks move, its
drop check is skipped, the row says so and ``AppReviewsCollectionStopped`` counts it; its next run reads it
again, newest first.
"""
from collections.abc import Iterator
from datetime import timedelta
from unittest.mock import patch

import pytest

from _shared import app_reviews_parts as parts
from _shared.app_reviews_utils import StoppedForTime, process_app_reviews
from _shared.test.test_app_reviews_utils_mutation import (  # (obs: the module's fixture, used by name)
    APP_CONFIG,
    STORED_WATERMARK,
    WATERMARK,
    _format,
    _pipeline,
    obs,  # noqa: F401
)

REVIEWS = [{"id": "newest", "at": WATERMARK + timedelta(days=20)},
           {"id": "newer", "at": WATERMARK + timedelta(days=10)}]


class Counted:
    """``single_metric`` recording each metric's name and dimensions."""

    def __init__(self) -> None:
        self.seen: list[tuple[str, list[str]]] = []

    def __call__(self, **kwargs):
        dimensions: list[str] = []
        self.seen.append((kwargs["name"], dimensions))

        class Metric:
            def __enter__(self):
                return self

            def __exit__(self, *_exc) -> None:
                return None

            def add_dimension(self, name: str, value: str) -> None:
                dimensions.append(f"{name}={value}")

        return Metric()


def stopped_run(obs, counted, warnings: list[str]):  # noqa: F811 (obs: the fixture's value)
    with patch("_shared.app_reviews_utils.single_metric", counted):
        return _pipeline(obs, StoppedForTime(list(REVIEWS), started=2, total=5), stored=STORED_WATERMARK,
                         on_warning=warnings.append)


def test_a_collection_cut_short_is_sent_and_moves_no_watermark(obs):  # noqa: F811
    counted, warnings = Counted(), []
    run = stopped_run(obs, counted, warnings)
    assert ([item["id"] for item in run.items], run.set_wm.call_args_list) == (["newest", "newer"], [])
    assert (warnings, counted.seen) == (
        ["MyApp: collection stopped before the time limit after 2 of 5 storefronts; read again on its next run"],
        [("AppReviewsCollectionStopped", ["app=iOS MyApp"])])


@pytest.mark.usefixtures("obs")
def test_its_next_run_reads_the_same_reviews_again_and_then_moves_the_watermark():
    # (one store for both runs: a stopped run that wrote its last run or its newest date would leave nothing to read)
    store = dict(STORED_WATERMARK)
    runs = []
    for collected in (StoppedForTime(list(REVIEWS), started=1, total=2), list(REVIEWS)):
        with patch("_shared.app_reviews_utils.single_metric", Counted()):
            runs.append([item["id"] for item in process_app_reviews(
                app_config=APP_CONFIG, app_name="MyApp", platform_label="iOS", date_field="at",
                get_watermark_fn=store.get, set_watermark_fn=store.__setitem__, frequency_minutes=60,
                collect_fn=lambda _app, reviews=collected: reviews, format_fn=_format)])
    assert (runs, store["MyApp_last_published_at"]) == (
        [["newest", "newer"], ["newest", "newer"]], (WATERMARK + timedelta(days=20)).isoformat())


def test_a_metric_that_cannot_be_emitted_stops_nothing(obs):  # noqa: F811
    def broken(**_kwargs):
        raise ValueError("no namespace")

    warnings: list[str] = []
    with patch("_shared.app_reviews_utils.single_metric", broken):
        run = _pipeline(obs, StoppedForTime(list(REVIEWS), started=1, total=1), stored=STORED_WATERMARK,
                        on_warning=warnings.append)
    assert (len(run.items), len(warnings), run.set_wm.call_args_list) == (2, 1, [])


def budget_saying(*answers: bool) -> parts.RunBudget:
    """A part whose time checks answer *answers* in turn, then no."""
    told: Iterator[bool] = iter(answers)
    return parts.RunBudget(lambda: 300_000 if next(told, False) else 0)


class TestTheTimeToCollect:
    def test_it_is_left_while_the_reserve_is(self):
        assert [parts.RunBudget(lambda ms=ms: ms).has_time_to_collect() for ms in (120_000, 119_999)] == [True, False]

    def test_each_review_it_may_send_needs_its_share(self):
        # (120 s and 0.05 s for each of 500 reviews: 145 s)
        assert [parts.RunBudget(lambda ms=ms: ms).has_time_to_collect(500) for ms in (145_000, 144_999)] == [
            True, False]

    def test_a_collection_always_starts_its_first_storefront(self):
        # (voc-lead's review: its first check says yes even with no time left; the next asks the part, a no cuts it)
        has_time = parts.RunBudget(lambda: 0).collection_time(500, lambda: 0)
        assert ([has_time(), has_time()], has_time.refused) == ([True, False], True)

    def test_its_reserve_counts_what_it_holds_and_one_page_more_never_the_cap_itself(self):
        # (voc-lead's review: on max_reviews_per_run, 20,000 made it 1,120 s, past a fresh part's 900, and no collection
        # ever ran; on what is held, an app of 20,000 starts with 130 s: 120 s and 200 reviews' 10 s)
        held = [0]
        has_time = parts.RunBudget(lambda: 130_000).collection_time(20_000, lambda: held[0])
        has_time()  # (its first storefront)
        asked = [has_time(), has_time(in_storefront=200)]
        held[0] = 1_000
        assert (asked, has_time(), has_time.refused) == ([True, False], False, True)

    def test_its_reserve_is_at_most_its_caps(self):
        has_time = parts.RunBudget(lambda: 125_000).collection_time(100, lambda: 5_000)
        has_time()
        assert has_time() is True  # (120 s and 100 reviews' 5 s: the cap, not the 5,200 held and due)

    def test_without_a_budget_there_is_always_time(self):
        assert parts.RunBudget(None).has_time_to_collect() is True
