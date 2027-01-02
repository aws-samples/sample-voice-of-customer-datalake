"""A page given up after repeated read failures no longer leaves the pages after it unread (8.00.00, TENETS.md tenet 1).

Before, a resumed read whose own page failed ``MAX_FAILED_RUNS`` times in a row gave its place up and the next read
started at the first page as an incremental read, which stops at the first page with nothing new: the pages after the
given-up page stayed unread unless a later read reached them. Now, on a listing that numbers its pages (``?page=N``),
the backfill goes on at the page after it (``resume._past_given_up``), within the target's pages.
"""
from __future__ import annotations

from page_reader import PageLoadError
from test_web_reviews_backfill import jsonld_page
from test_web_reviews_handler import URL, WatermarkTable, target_config
from test_web_reviews_page_failure import DAY_1, DAY_2, MAX_FAILED_RUNS, PAGE_2, Tab, cursor, run
from test_web_reviews_pagination import public_dns

__all__ = ['public_dns']  # the autouse no-DNS fixture of the pagination suite applies here too

PAGE_3 = f'{URL}?page=3'
THREE_PAGES = target_config(max_pages='3')


def pages():
    """Three numbered pages, one review each; page 2 never loads (below)."""
    return {URL: jsonld_page(URL, PAGE_2, ('Page one.', DAY_1)),
            PAGE_2: jsonld_page(PAGE_2, PAGE_3, ('Page two.', DAY_2)),
            PAGE_3: jsonld_page(PAGE_3, None, ('Page three.', DAY_2))}


def given_up(table: WatermarkTable, failing: Tab) -> list[str]:
    """A fresh read, then ``MAX_FAILED_RUNS`` resumed reads failing at page 2: the last one's run errors."""
    run(table, failing, config=THREE_PAGES)
    errors: list[str] = []
    for _ in range(MAX_FAILED_RUNS):
        _, errors = run(table, failing, config=THREE_PAGES)
    return errors


def test_the_backfill_goes_on_at_the_page_after_the_given_up_one():
    table, failing = WatermarkTable(), Tab(pages(), {PAGE_2: PageLoadError('timed out')})
    errors = given_up(table, failing)
    assert (cursor(table), errors) == ({'url': PAGE_3, 'page': 2, 'reviews': 1}, [
        (f'Trustpilot: page 2 of a resumed read failed {MAX_FAILED_RUNS} times in a row; it is given up, and the next '
         'browser read goes on at page 3')])


def test_the_next_run_reads_the_pages_after_it():
    table, failing = WatermarkTable(), Tab(pages(), {PAGE_2: PageLoadError('timed out')})
    given_up(table, failing)
    items, errors = run(table, failing, config=THREE_PAGES)
    assert (items, cursor(table), errors) == (['Page three.'], {}, [])
