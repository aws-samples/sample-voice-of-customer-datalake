"""iOS's backfill (8.00.00, G212): a collection its part's time cut says where it stopped, the storefronts it had not
read to their end and the RSS page of the first, and the app's next collection goes on from there
(_shared/backfill_cursor.py), so an app whose collection never fits its part still gets its older pages."""
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

from _shared import app_reviews_parts as parts
from _shared.app_reviews_health import StorefrontFetch
from _shared.app_reviews_utils import StoppedForTime
from _shared.test.ingestor_fixtures import offline_ingestor_construction
from _shared.test.offline_plugin_imports import import_plugin_client_offline
from _shared.test.test_app_reviews_collection_stopped import budget_saying
from app_reviews_ios.ingestor import handler

itunes_client = import_plugin_client_offline(__file__, "itunes_client")
IOS_COUNTRIES = handler.IOS_COUNTRIES
APP = handler.IOSAppConfig(name="Acme", app_id="123", max_reviews_per_run=500)


def collected(budget: parts.RunBudget, *, place: dict | None = None, stops_in: str | None = None):
    """One collection of ``APP`` from *place* (None: from the newest), the storefront *stops_in* asking the part's time
    for a page more and, refused, stopping before its page 3; the result and each fetch's ``(country, start_page)``."""
    with offline_ingestor_construction():
        ingestor = handler.IOSAppReviewsIngestor(None)
    ingestor.budget = budget
    fetched: list[tuple[str, int]] = []

    def fetch(*, country: str, start_page: int = 1, **kwargs) -> StorefrontFetch:
        fetched.append((country, start_page))
        at = datetime(2026, 1, 1, tzinfo=UTC) - timedelta(minutes=len(fetched))
        stopped = country == stops_in and not kwargs["has_time"](1)
        return StorefrontFetch([{"id": f"{country}-1", "date": at}], resume=3 if stopped else None)

    with patch.object(handler, "fetch_reviews_for_country", fetch), \
            patch.object(ingestor, "backfill_place", lambda _app: place):
        return ingestor._collect_reviews_for_app(APP), fetched


class TestWhereItStops:
    def test_inside_a_storefront_it_keeps_that_storefront_from_its_page(self):
        # (the first storefront always starts; the second's check: yes; its page 3's: no)
        result, fetched = collected(budget_saying(True), stops_in=IOS_COUNTRIES[1],
                                    place={"storefronts": list(IOS_COUNTRIES), "page": 1})
        assert isinstance(result, StoppedForTime)
        assert (fetched, result.resume) == (
            [(IOS_COUNTRIES[0], 1), (IOS_COUNTRIES[1], 1)], {"storefronts": IOS_COUNTRIES[1:], "page": 3})

    def test_before_a_storefront_it_keeps_the_ones_not_started(self):
        # (the first storefront always starts; the second's check: yes; the third's: no)
        result, fetched = collected(budget_saying(True), place={"storefronts": list(IOS_COUNTRIES), "page": 1})
        assert isinstance(result, StoppedForTime)
        assert (len(fetched), result.resume) == (2, {"storefronts": IOS_COUNTRIES[2:], "page": 1})

    def test_read_to_its_end_it_is_a_whole_collection(self):
        result, fetched = collected(parts.RunBudget(None))
        assert (type(result), len(fetched)) == (list, len(IOS_COUNTRIES))


class TestWhereItGoesOn:
    def test_from_the_first_storefront_left_at_its_page_then_the_rest_in_order(self):
        place = {"storefronts": ["jp", "us", "gb"], "page": 4}
        result, fetched = collected(parts.RunBudget(None), place=place)
        assert (type(result), fetched) == (list, [("jp", 4), ("us", 1), ("gb", 1)])

    def test_a_storefront_no_longer_offered_is_left_out(self):
        _, fetched = collected(parts.RunBudget(None), place={"storefronts": ["xx", "us"], "page": 4})
        assert fetched == [("us", 1)]

    def test_a_place_that_does_not_read_as_one_starts_from_the_newest(self):
        for place in ({"storefronts": ["us"], "page": 11}, {"storefronts": ["us"], "page": "4"}, {"storefronts": "us"},
                      {"storefronts": [], "page": 1}):
            _, fetched = collected(parts.RunBudget(None), place=place)
            assert sorted(country for country, _ in fetched) == sorted(IOS_COUNTRIES)
            assert {page for _, page in fetched} == {1}


def _entry(i: int) -> dict:
    return {"id": {"label": str(i)}, "updated": {"label": "2024-01-01T00:00:00-07:00"},
            "author": {"name": {"label": "user"}}, "im:rating": {"label": "5"}, "title": {"label": f"t{i}"},
            "content": {"label": f"r{i}"}}


class TestTheFeedsPage:
    def test_a_fetch_goes_on_at_its_start_page(self):
        session = MagicMock()
        session.get_json.return_value = {"feed": {"entry": [_entry(1)]}}
        itunes_client.fetch_reviews_for_country("1", "us", session, limit=1, start_page=7)
        assert "/page=7/" in session.get_json.call_args.args[0]

    def test_a_fetch_its_time_stops_names_the_page_it_stopped_before(self):
        session = MagicMock()
        session.get_json.return_value = {"feed": {"entry": [_entry(n) for n in range(50)]}}
        fetch = itunes_client.fetch_reviews_for_country("1", "us", session, limit=500, start_page=2,
                                                        has_time=lambda _held: False)
        assert (len(fetch.reviews), fetch.resume) == (50, 3)

    def test_a_fetch_read_to_its_end_names_none(self):
        session = MagicMock()
        session.get_json.return_value = {"feed": {}}
        assert itunes_client.fetch_reviews_for_country("1", "us", session, limit=500).resume is None
