"""A collection its part's time cut short is sent but moves no watermark (7.626.00, voc-lead's 15:14 yes).

``process_app_reviews`` moved ``<app>_last_published_at`` to the newest review it collected, so a collection
cut short (a storefront left, the older pages of one) would have passed the reviews it never read: filtered
out on the next run, lost. A ``StoppedForTime`` collection is sent, none of the app's watermarks move, its
drop check is skipped, the row says so and ``AppReviewsCollectionStopped`` counts it; its next run reads it
again, newest first.
"""
from collections.abc import Iterator
from datetime import timedelta
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import patch

import pytest

from _shared import app_reviews_parts as parts
from _shared.app_reviews_utils import StoppedForTime, process_app_reviews, process_enabled_apps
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


def test_a_collection_cut_short_is_sent_and_keeps_its_newest_date_back(obs):  # noqa: F811
    # (its part's first app: since 7.627.00 it writes its last run, keeping to its frequency; its newest date stays)
    counted, warnings = Counted(), []
    run = stopped_run(obs, counted, warnings)
    assert ([item["id"] for item in run.items], [c.args[0] for c in run.set_wm.call_args_list]) == (
        ["newest", "newer"], ["MyApp_last_run"])
    assert (warnings, counted.seen) == (
        [("MyApp: collection stopped before the time limit after 2 of 5 storefronts; read again from its newest on "
          "its next due run")], [("AppReviewsCollectionStopped", ["app=iOS MyApp"])])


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
        store["MyApp_last_run"] = "2000-01-01T00:00:00+00:00"  # (its frequency passes: its next due run)
    assert (runs, store["MyApp_last_published_at"]) == (
        [["newest", "newer"], ["newest", "newer"]], (WATERMARK + timedelta(days=20)).isoformat())


def test_a_metric_that_cannot_be_emitted_stops_nothing(obs):  # noqa: F811
    def broken(**_kwargs):
        raise ValueError("no namespace")

    warnings: list[str] = []
    with patch("_shared.app_reviews_utils.single_metric", broken):
        run = _pipeline(obs, StoppedForTime(list(REVIEWS), started=1, total=1), stored=STORED_WATERMARK,
                        on_warning=warnings.append)
    assert (len(run.items), len(warnings), [c.args[0] for c in run.set_wm.call_args_list]) == (
        2, 1, ["MyApp_last_run"])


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


class AppsPart:
    """One part of an app reviews run over apps named *names*: its budget limited (500 s left), the apps in *cut* cut
    short by its time, its watermarks in ``store`` and its row warnings in ``warnings``."""

    def __init__(self, names: list[str], cut: set[str], *, part: int = 1, execution_id: str | None = None,
                 store: dict[str, str] | None = None) -> None:
        self.app_configs = [SimpleNamespace(name=name, enabled=True) for name in names]
        self.budget = parts.RunBudget(lambda: 500_000)
        self.carried = parts.Carried(part=part)
        self.pending_apps: list = []
        self.execution_id = execution_id
        self.store = store if store is not None else {}
        self.warnings: list[str] = []
        self.cut = cut

    def get_watermark(self, key: str, default: str | None = None) -> str | None:
        return self.store.get(key, default)

    def set_watermark(self, key: str, value: str) -> None:
        self.store[key] = value

    def frequency_for(self, _app) -> int:
        return 60

    def record_run_warning(self, text: str) -> None:
        self.warnings.append(text)

    def run(self) -> list[str]:
        def collect(app) -> list[dict]:
            reviews = [{"id": f"{app.name}-1", "at": WATERMARK + timedelta(days=1)}]
            return StoppedForTime(reviews, started=1, total=3) if app.name in self.cut else reviews

        with patch("_shared.app_reviews_utils.single_metric", Counted()):
            return [item["id"] for item in process_enabled_apps(
                cast(Any, self), platform_label="iOS", app_identifier_of=lambda app: app.name, date_field="at",
                collect_fn=collect, format_fn=_format)]

    def written(self, app: str) -> list[str]:
        return sorted(key.removeprefix(f"{app}_") for key in self.store if key.startswith(f"{app}_"))


class TestAnAppCutShortInItsPart:
    """voc-lead's items 1 and 3 of 7.627.00: a cut app that was not its part's first is handed to the next part and
    writes nothing; its part's first writes its last run and keeps its newest date back. At most once a run."""

    @pytest.mark.parametrize("execution_id", [None, "run-1"], ids=["scheduled", "manual"])
    def test_a_later_app_cut_short_is_handed_on_with_the_rest_and_writes_nothing(self, execution_id):
        part = AppsPart(["a", "b", "c"], {"b"}, execution_id=execution_id)
        sent = part.run()
        assert (sent, [app.name for app in part.pending_apps], part.written("b")) == (["a-1", "b-1"], ["b", "c"], [])
        assert part.warnings == [("b: collection stopped before the time limit after 1 of 3 storefronts; continued in "
                                  "part 2")]

    def test_handed_on_and_cut_again_first_in_its_next_part_it_keeps_its_newest_date_back(self):
        # (voc-lead's pin: the reviews past its cut wait one interval and are never skipped)
        part = AppsPart(["b", "c"], {"b"}, part=2)
        sent = part.run()
        assert (sent, part.pending_apps, part.written("b"), part.written("c")) == (
            ["b-1", "c-1"], [], ["last_run"], ["last_count", "last_published_at", "last_run"])

    def test_a_parts_first_app_cut_short_is_not_handed_on(self):
        part = AppsPart(["a", "b"], {"a"})
        assert (part.run(), part.pending_apps, part.written("a")) == (["a-1", "b-1"], [], ["last_run"])
