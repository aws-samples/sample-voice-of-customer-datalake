"""An app collection its part's time cut short goes on from where it stopped (8.00.00, G212).

Before 8.00.00 a cut collection was read again from its newest on its next run, so an app whose collection never fit
its part never got its older pages. Now a cut collection that says where it stopped (``StoppedForTime.resume``) leaves
a backfill cursor (_shared/backfill_cursor.py), the app's next scheduled collection goes on from it, and the one that
reads to the end clears it and moves ``last_published_at`` to the newest date the pass's FIRST collection sent, never
to a later part's. The cursor is a watermark of the run's own scope.
"""
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from _shared import backfill_cursor as backfill
from _shared.app_reviews_utils import StoppedForTime, process_app_reviews
from _shared.test.ingestor_fixtures import FakeWatermarks
from _shared.test.test_app_reviews_utils_mutation import (  # (obs: the module's fixture, used by name)
    _App,
    _format,
    _ingestor,
    obs,  # noqa: F401
)
from _shared.test.workspace_fixtures import OTHER_SCOPE, SCOPE, WS
from shared.ws_repo import ws_table

APP = SimpleNamespace(name="MyApp")
WATERMARK = datetime(2026, 4, 1, tzinfo=UTC)
#: The place an iOS collection stops at: two storefronts still to read, the first from its page 4.
PLACE = {"storefronts": ["gb", "jp"], "page": 4}


def reviews(*days: int) -> list[dict]:
    """Reviews dated *days* after the stored watermark, newest first as a store answers them."""
    return [{"id": f"d{day}", "at": WATERMARK + timedelta(days=day)} for day in days]


class Store(dict[str, str]):
    """One app's watermarks over several runs."""

    def run(self, collected: list[dict], *, execution_id: str | None = None) -> list[str]:
        """One due run of the app over *collected*: the ids it sends."""
        self["MyApp_last_run"] = "2000-01-01T00:00:00+00:00"  # (its frequency passed: due)
        with patch("_shared.app_reviews_utils.single_metric"):
            return [item["id"] for item in process_app_reviews(
                app_config=APP, app_name="MyApp", platform_label="iOS", date_field="at",
                get_watermark_fn=self.get, set_watermark_fn=self.__setitem__, frequency_minutes=60,
                collect_fn=lambda _app: collected, format_fn=_format, execution_id=execution_id)]

    def cursor(self) -> dict | None:
        stored = self.get("MyApp_backfill")
        return json.loads(stored) if stored else None


@pytest.fixture
def store() -> Store:
    return Store({"MyApp_last_published_at": WATERMARK.isoformat()})


class TestTheCursor:
    def test_a_saved_cursor_reads_back(self):
        stored: dict[str, str] = {}
        backfill.save_cursor(stored.__setitem__, "MyApp", PLACE, "2026-04-20T00:00:00+00:00")
        assert backfill.load_cursor(stored.get, "MyApp") == backfill.BackfillCursor(PLACE, "2026-04-20T00:00:00+00:00")

    @pytest.mark.parametrize("stored", [
        "", "not json", "[]", '{"at": []}', '{"at": {}, "newest": 7}', '{"newest": null}'])
    def test_anything_else_is_no_cursor(self, stored):
        assert backfill.load_cursor({"MyApp_backfill": stored}.get, "MyApp") is None

    def test_a_cleared_cursor_is_none(self):
        stored = {"MyApp_backfill": json.dumps({"at": PLACE, "newest": None})}
        backfill.clear_cursor(stored.__setitem__, "MyApp")
        assert (stored["MyApp_backfill"], backfill.load_cursor(stored.get, "MyApp")) == ("", None)


@pytest.mark.usefixtures("obs")
class TestAPass:
    def test_a_cut_collection_leaves_its_place_and_its_newest(self, store):
        sent = store.run(StoppedForTime(reviews(20, 10), started=1, total=3, resume=PLACE))
        assert (sent, store.cursor()) == (
            ["d20", "d10"], {"at": PLACE, "newest": (WATERMARK + timedelta(days=20)).isoformat()})
        assert store["MyApp_last_published_at"] == WATERMARK.isoformat()

    def test_its_next_run_goes_on_and_keeps_the_first_collections_newest(self, store):
        store.run(StoppedForTime(reviews(20), started=1, total=3, resume=PLACE))
        # (cut again further on: the place moves, the pass's newest stays the first collection's)
        store.run(StoppedForTime(reviews(30, 5), started=1, total=2, resume={"storefronts": ["jp"], "page": 2}))
        assert store.cursor() == {"at": {"storefronts": ["jp"], "page": 2},
                                  "newest": (WATERMARK + timedelta(days=20)).isoformat()}

    def test_the_collection_that_ends_the_pass_clears_it_and_moves_the_watermark_to_the_passs_newest(self, store):
        store.run(StoppedForTime(reviews(20), started=1, total=3, resume=PLACE))
        sent = store.run(reviews(30, 2))
        # (day 30 was read by a later part: a storefront read on day 1 may have reviews of day 25 still to come)
        assert (sent, store["MyApp_backfill"], store["MyApp_last_published_at"]) == (
            ["d30", "d2"], "", (WATERMARK + timedelta(days=20)).isoformat())

    def test_a_pass_whose_first_collection_sent_nothing_keeps_the_watermark(self, store):
        store.run(StoppedForTime([], started=1, total=3, resume=PLACE))
        store.run(reviews(9))
        assert (store["MyApp_backfill"], store["MyApp_last_published_at"]) == ("", WATERMARK.isoformat())

    def test_a_cut_collection_with_no_place_leaves_no_cursor(self, store):
        store.run(StoppedForTime(reviews(20), started=1, total=3))
        assert "MyApp_backfill" not in store

    def test_a_manual_run_reads_from_the_newest_and_its_end_clears_a_stored_cursor(self, store):
        store.run(StoppedForTime(reviews(20), started=1, total=3, resume=PLACE))
        store.run(reviews(30), execution_id="run-1")
        assert (store["MyApp_backfill"], store["MyApp_last_published_at"]) == (
            "", (WATERMARK + timedelta(days=30)).isoformat())

    def test_a_manual_run_the_time_cuts_starts_a_pass_of_its_own(self, store):
        store.run(StoppedForTime(reviews(20), started=1, total=3, resume=PLACE))
        store.run(StoppedForTime(reviews(40), started=1, total=3, resume={"storefronts": ["us"], "page": 2}),
                  execution_id="run-1")
        assert store.cursor() == {"at": {"storefronts": ["us"], "page": 2},
                                  "newest": (WATERMARK + timedelta(days=40)).isoformat()}

    def test_the_row_says_the_next_run_goes_on(self, store):
        warnings: list[str] = []
        with patch("_shared.app_reviews_utils.single_metric"):
            list(process_app_reviews(
                app_config=APP, app_name="MyApp", platform_label="iOS", date_field="at", get_watermark_fn=store.get,
                set_watermark_fn=store.__setitem__, frequency_minutes=60, format_fn=_format,
                collect_fn=lambda _app: StoppedForTime(reviews(1), started=2, total=5, resume=PLACE),
                on_warning=warnings.append))
        assert warnings == [("MyApp: collection stopped before the time limit after 2 of 5 storefronts; its next due "
                             "run goes on from where it stopped")]


class TestTheScope:
    """The cursor is one of the run's own watermarks: a workspace's is never another's, nor the deployment's."""

    def test_a_workspaces_cursor_is_its_own(self):
        shared = FakeWatermarks()
        here, there = _ingestor(), _ingestor(scope=OTHER_SCOPE)
        for ingestor, scope in ((here, SCOPE), (there, OTHER_SCOPE)):
            ingestor.watermarks_table = ws_table(scope, shared, key="source")
        app = _App("A", True, "id-a")
        backfill.save_cursor(here.set_watermark, "A", PLACE, None)
        assert f"WS#{WS}#test_source#A_backfill" in shared.values
        assert (here.backfill_place(app), there.backfill_place(app)) == (PLACE, None)

    def test_a_manual_run_reads_no_place(self):
        shared = FakeWatermarks()
        manual = _ingestor(execution_id="run-1")
        manual.watermarks_table = ws_table(SCOPE, shared, key="source")
        backfill.save_cursor(manual.set_watermark, "A", PLACE, None)
        assert manual.backfill_place(_App("A", True, "id-a")) is None
