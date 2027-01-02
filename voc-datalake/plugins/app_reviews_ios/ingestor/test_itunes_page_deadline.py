"""iOS's storefront read stops between its pages when its part runs out of time (7.626.00): a page more is asked of
``has_time`` only when one is wanted, so a storefront that reaches its limit is never called cut."""
from unittest.mock import MagicMock

from app_reviews_ios.ingestor import handler

# (the client the handler reads with: both app plugins ship flat modules of their own)
fetch_reviews_for_country = handler.fetch_reviews_for_country


def entry(n: int) -> dict:
    return {"id": {"label": str(n)}, "updated": {"label": "2024-01-01T00:00:00-07:00"},
            "author": {"name": {"label": "user"}}, "im:rating": {"label": "5"}, "title": {"label": f"title {n}"},
            "content": {"label": f"review {n}"}}


def read(limit: int, answers: list[bool]) -> tuple[int, int, int]:
    """One storefront of pages of 50 reviews, its time checks answering *answers* in turn: (its reviews, the pages
    it asked for, the checks it made)."""
    session = MagicMock()
    session.get_json.side_effect = lambda _path: {"feed": {"entry": [entry(n) for n in range(50)]}}
    asked: list[int] = []

    def has_time(held: int) -> bool:
        asked.append(held)
        return answers[len(asked) - 1]

    fetch = fetch_reviews_for_country("1", "us", session, limit=limit, has_time=has_time)
    return len(fetch.reviews), session.get_json.call_count, len(asked)


def test_out_of_time_between_pages_it_keeps_what_it_got():
    assert read(500, [True, False]) == (100, 2, 2)


def test_a_storefront_that_reaches_its_limit_asks_no_time():
    assert read(50, []) == (50, 1, 0)


def test_each_check_is_told_the_reviews_it_holds():
    asked: list[int] = []
    session = MagicMock()
    session.get_json.side_effect = lambda _path: {"feed": {"entry": [entry(n) for n in range(50)]}}
    fetch_reviews_for_country("1", "us", session, limit=150, has_time=lambda held: asked.append(held) or True)
    assert asked == [50, 100]
