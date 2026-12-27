"""
Google Play Store review client using google-play-scraper.

Wraps the library with pagination, error handling, and structured output.
"""

import functools
import typing
from collections.abc import Callable

from google_play_scraper import Sort, reviews

from _shared.app_reviews_health import StorefrontFetch, failure_cause
from _shared.base_ingestor import logger

#: The library's continuation token class, as its public ``reviews`` declares its ``continuation_token`` (the class
#: has no public name of its own); a backfill's first page goes on from one of these.
_ContinuationToken = typing.get_type_hints(reviews)["continuation_token"]

SORT_MAP = {
    "newest": Sort.NEWEST,
    "rating": Sort.MOST_RELEVANT,
}

# Per-request page size. The library returns reviews in pages and hands back a
# continuation_token to fetch the next page. 200 is a safe page size; we loop
# until we hit `count` or the token runs out (i.e. all text reviews collected).
_PAGE_SIZE = 200
# Backstop so a runaway token loop can't spin forever (well above any real
# app's text-review count; a large app has a few thousand in one storefront).
_MAX_ROUNDS = 200


def fetch_reviews_for_country(
    package_name: str,
    country: str,
    count: int,
    sort_by: str,
    lang: str,
    has_time: Callable[[int], bool] = lambda _held: True,
    resume_token: str | None = None,
) -> StorefrontFetch:
    """
    Fetch up to `count` reviews for a single app in a single country.

    Paginates with the library's continuation_token until `count` is reached or
    Google Play returns no more reviews. A single reviews() call only returns one
    page (~200), so without this loop large apps were silently truncated. It also
    stops before a page once *has_time*, asked with the reviews it holds, says the run's part is out of time.

    `reviews` holds dicts with keys: reviewId, at, userName, score, content,
    reviewCreatedVersion, replyContent, repliedAt, thumbsUpCount. `failure` is the
    short cause (exception type / HTTP status) when the locale raised before any
    review was collected; a partial result is kept and is not a failure.

    `resume_token` (8.00.00) is where a backfill goes on: the page token the app's cursor kept
    (_shared/backfill_cursor.py), so its first page is the one after the last it read. `resume` is the token of the
    next page when the part's time stopped it, None when it read to its end (or to `count`).
    """
    sort = SORT_MAP.get(sort_by, Sort.NEWEST)
    fetch_page = functools.partial(reviews, package_name, lang=lang, country=country, sort=sort)
    collected: list[dict] = []
    # The library's own token type, or None before the first page (a backfill's first page has the cursor's).
    token = None if resume_token is None else _ContinuationToken(
        resume_token, lang, country, sort.value, min(_PAGE_SIZE, count), None, None)

    try:
        for round_ in range(_MAX_ROUNDS):
            remaining = count - len(collected)
            if remaining <= 0:
                # `continue` here would only idle out the remaining rounds; same result.
                break  # pragma: no mutate
            # (a page more is wanted: only now is the part's time asked, so a full collection is never called cut)
            if round_ and not has_time(len(collected)):
                # (stopped for time: the next page's token is where its backfill goes on)
                return StorefrontFetch(reviews=collected[:count], resume=_next_page_token(token))
            page_size = min(_PAGE_SIZE, remaining)
            # The first page is asked without a token: the library's parameter is typed as its token
            # class with a None default, so None is its first-page value but not a value of its type.
            result, token = (fetch_page(count=page_size) if token is None
                             else fetch_page(count=page_size, continuation_token=token))
            if not result:
                break
            collected.extend(result)
            # No further pages: the library hands back a token whose own `token` is None.
            if token.token is None:
                break
        return StorefrontFetch(reviews=collected[:count])
    except Exception as e:
        # Log text is not behaviour; the mutant that rewrites it is equivalent.
        logger.exception(
            f"Failed to fetch Android reviews for {package_name} in {country}: {e}"  # pragma: no mutate
        )
        # Return whatever we managed to collect before the error rather than
        # dropping a partial-but-useful result.
        return StorefrontFetch(
            reviews=collected[:count], failure=None if collected else failure_cause(e),
        )


def _next_page_token(token: object) -> str | None:
    """The page token a continuation token carries (the library's own ``token`` field), or None when it has none."""
    value = getattr(token, "token", None)
    return value if isinstance(value, str) and value else None
