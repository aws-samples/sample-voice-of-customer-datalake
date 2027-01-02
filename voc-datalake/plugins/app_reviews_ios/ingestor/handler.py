"""
iOS App Reviews Ingestor - Collects reviews from the Apple App Store.

Uses app-store-web-scraper to fetch reviews across multiple countries,
deduplicates by review ID, and yields to the base ingestor pipeline.
"""

import random
from collections.abc import Mapping
from typing import Any

from countries import IOS_COUNTRIES
from itunes_client import MAX_FEED_PAGES, create_session, fetch_reviews_for_country
from models import IOSAppConfig

from _shared.app_reviews_config import (
    app_entry_fields,
    ios_app_id,
    load_app_configs,
    merge_reviews_by_composite_id,
    newest_first,
    review_created_at,
)
from _shared.app_reviews_utils import AppReviewsIngestor, StoppedForTime
from _shared.base_ingestor import logger, metrics, tracer
from _shared.raw_source import RAW_SOURCE_KEY
from shared.invocation_cost import measure_invocation_cost
from shared.radar_brands import radar_stamp
from shared.ws_repo import WorkspaceScope


class IOSAppReviewsIngestor(AppReviewsIngestor[IOSAppConfig]):
    """Ingestor for Apple App Store reviews."""

    PLATFORM_LABEL = "iOS"
    DATE_FIELD = "date"
    DEFAULT_SORT_BY = "most_recent"

    def __init__(self, scope: WorkspaceScope | None, execution_id: str | None = None):
        super().__init__(scope, execution_id=execution_id)
        self.session = create_session()

    def app_identifier(self, app: IOSAppConfig) -> str:
        return app.app_id

    def _load_app_configs(self) -> list[IOSAppConfig]:
        """Load app configurations from JSON array or legacy flat keys."""
        return load_app_configs(
            self.secrets,
            on_skip=self.skipped_connectors.append,
            platform_label="iOS",
            legacy_id_key="app_id",
            from_entry=lambda cfg: IOSAppConfig(
                **app_entry_fields(cfg),
                app_id=ios_app_id(cfg.get("app_id")),
            ),
            from_legacy=lambda app_name, app_id, max_reviews: IOSAppConfig(
                name=app_name,
                app_id=ios_app_id(app_id),
                enabled=True,
                max_reviews_per_run=max_reviews,
            ),
        )

    def _collect_reviews_for_app(self, app: IOSAppConfig) -> list[dict]:
        """
        Collect reviews across countries for a single app.

        Shuffles countries for fair coverage, deduplicates by review ID,
        and caps at max_reviews_per_run.

        Every storefront in the curated list is fetched: unlike Android, each
        iOS storefront serves its own reviews (500 cap each), so countries add
        unique coverage rather than duplicates.

        Every storefront's outcome is tallied: a failed one (HTTP error, connection
        failure) is logged per storefront and summarised per app, and reaches the
        run row's ``errors``.

        It stops before a storefront when its part runs out of time
        (``RunBudget.has_time_to_collect``): what it got comes back as
        ``StoppedForTime``, which moves none of the app's dated watermarks.

        Since 8.00.00 it says where it stopped (``StoppedForTime.resume``: the
        storefronts not read to their end, in its order, and the page of the
        first), which the app's backfill cursor keeps; the app's next
        collection goes on from there (``backfill_place``), not from the newest.
        """
        countries, start_page = _resumed_order(self.backfill_place(app))

        all_reviews: dict[str, dict] = {}
        tally = self.new_tally(app)

        # (each check of the part's time; refused once one said no: the collection is cut short)
        has_time = self.budget.collection_time(app.max_reviews_per_run, lambda: len(all_reviews))

        started = 0
        resume_page = None
        for country in countries:
            if not has_time():  # (the part's time: the rest wait for the app's next run)
                break
            started += 1
            options: dict[str, Any] = {}
            if self.budget.limited:  # (between its pages too; a part with no deadline has nothing to check)
                options["has_time"] = has_time
            if started == 1 and start_page > 1:  # (a resumed pass's first storefront goes on at its page)
                options["start_page"] = start_page
            fetch = fetch_reviews_for_country(
                app_id=app.app_id,
                country=country,
                session=self.session,
                limit=app.max_reviews_per_run,
                sort_by=self.sort_by_for(app),
                **options,
            )
            tally.record(country, fetch)
            merge_reviews_by_composite_id(
                all_reviews,
                fetch.reviews,
                country=country,
                composite_id_for=lambda review: f"ios_{app.app_id}_{review['id']}",
            )
            if isinstance(fetch.resume, int):
                resume_page = fetch.resume  # (stopped inside this storefront: the rest of it waits)
                break

        self.report_storefronts(tally)
        collected = newest_first(
            all_reviews.values(), date_field="date", cap=app.max_reviews_per_run
        )
        if not has_time.refused:
            return collected
        # (a storefront left, or its pages cut, for time: the app moves no dated watermark, its place is kept)
        left = countries[started - 1:] if resume_page is not None else countries[started:]
        place = {"storefronts": left, "page": resume_page or 1} if left else None
        return StoppedForTime(collected, started=started, total=len(countries), resume=place)

    def _format_review(self, review: dict, app: IOSAppConfig) -> dict:
        """Format a raw review into the VoC pipeline schema."""
        title = review.get("title", "")
        body = review.get("review", "")
        text = f"{title}\n\n{body}" if title else body

        dev_response = review.get("developer_response")

        return {
            "id": review["composite_id"],
            "channel": "app_review_ios",
            "text": text,
            "title": title,
            "rating": review.get("rating"),
            "created_at": review_created_at(review.get("date")),
            "url": f"https://apps.apple.com/app/id{app.app_id}",
            "author": review.get("user_name", "Anonymous"),
            "brand_handles_matched": [self.brand_name] if self.brand_name else [],
            "source_platform_override": f"{app.name}_iOS",
            "app_name": app.name,
            "app_identifier": app.app_id,
            "country": review.get("country", ""),
            "developer_response": dev_response or None,
            **radar_stamp(app.radar_brand),
            # The RSS entry as received: archived with the item, never queued (_shared/raw_source.py).
            RAW_SOURCE_KEY: review.get("rss_entry"),
        }


def _resumed_order(place: Mapping[str, Any] | None) -> tuple[list[str], int]:
    """The storefronts to read, in order, and the RSS page of the first: a backfill cursor's (``{storefronts, page}``,
    only those still offered, in its order) when it names any, else every storefront, shuffled for fair coverage,
    from page 1. A place that does not read as one (a list of storefront codes, a page of the feed) starts anew."""
    stored = place.get("storefronts") if place is not None else None
    page = place.get("page") if place is not None else None
    if isinstance(stored, list) and type(page) is int and 1 <= page <= MAX_FEED_PAGES:
        offered = set(IOS_COUNTRIES)
        resumed = [country for country in stored if isinstance(country, str) and country in offered]
        if resumed:
            # (a first storefront no longer offered: the rest start at their page 1)
            return resumed, page if resumed[0] == stored[0] else 1
    countries = list(IOS_COUNTRIES)
    random.shuffle(countries)
    return countries, 1


@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
@measure_invocation_cost
def lambda_handler(event, context):
    """App Store entry point: one app when event['app_id'] names it, else all of them, in parts that each
    stop with time to spare and start the next (_shared/app_reviews_parts.py)."""
    return IOSAppReviewsIngestor.run_for_event(event, context)
