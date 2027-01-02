"""iOS's collection stops before a storefront when its part runs out of time (7.626.00); what it got comes back as
``StoppedForTime``, which moves no watermark (_shared/app_reviews_utils.py)."""
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from _shared import app_reviews_parts as parts
from _shared.app_reviews_health import StorefrontFetch
from _shared.app_reviews_utils import StoppedForTime
from _shared.test.ingestor_fixtures import offline_ingestor_construction
from _shared.test.test_app_reviews_collection_stopped import budget_saying
from app_reviews_ios.ingestor import handler

# (from the handler's own names: both app plugins ship flat `models` and `countries` modules)
IOS_COUNTRIES = handler.IOS_COUNTRIES
APP = handler.IOSAppConfig(name="Acme", app_id="123", max_reviews_per_run=500)


def collected(budget: parts.RunBudget):
    with offline_ingestor_construction():
        ingestor = handler.IOSAppReviewsIngestor(None)
    ingestor.budget = budget
    fetched: list[str] = []

    def fetch(*, country: str, **_kwargs) -> StorefrontFetch:
        fetched.append(country)
        at = datetime(2026, 1, 1, tzinfo=UTC) - timedelta(minutes=len(fetched))
        return StorefrontFetch([{"id": f"{country}-1", "date": at}])

    with patch.object(handler, "fetch_reviews_for_country", fetch):
        return ingestor._collect_reviews_for_app(APP), fetched


def test_out_of_time_before_a_storefront_it_keeps_what_it_got():
    # (the first storefront always starts; the second's check: yes; the third's: no)
    result, fetched = collected(budget_saying(True))
    assert isinstance(result, StoppedForTime)
    assert (len(result), (result.started, result.total), len(fetched)) == (2, (2, len(IOS_COUNTRIES)), 2)


def test_with_time_left_it_is_unchanged():
    result, fetched = collected(parts.RunBudget(None))
    assert (type(result), len(fetched)) == (list, len(IOS_COUNTRIES))


def test_an_app_refused_at_once_still_collects_its_first_storefront():
    # (voc-lead's review: an app refused before its first storefront collected nothing and was never handed on)
    result, fetched = collected(parts.RunBudget(lambda: 0))
    assert isinstance(result, StoppedForTime)
    assert ((result.started, result.total), len(fetched), len(result)) == ((1, len(IOS_COUNTRIES)), 1, 1)
