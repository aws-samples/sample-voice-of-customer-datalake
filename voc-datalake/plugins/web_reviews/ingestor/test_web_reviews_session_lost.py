"""A browser close at a resumed read's own page counts toward a bound of its own (7.625.00, voc-lead's 14:17 gap 2):
``lost_runs`` and ``MAX_LOST_RUNS``, never ``MAX_FAILED_RUNS``, so a session lost alone does not give a place up after
three reads; a page that closes the browser on every read is still given up, after six."""
import json

import resume
from cdp_client import BrowserConnectionClosed
from resume import MAX_FAILED_RUNS, ResumeCursor, ResumeStore, next_cursor, parsed_cursor
from target_reader import ReadReview, TargetResult
from test_web_reviews_backfill import web_target
from test_web_reviews_handler import URL, WatermarkTable, target_config
from test_web_reviews_page_failure import Tab, cursor, run_targets, two_pages
from test_web_reviews_pagination import public_dns, review

__all__ = ['public_dns']  # the autouse no-DNS fixture of the pagination suite applies here too

PAGE_2 = f'{URL}?page=2'


def stopped_at_page_2(*, lost: bool) -> TargetResult:
    """A read stopped at a failed PAGE_2 after one page, the browser connection closed (*lost*) or the page failed."""
    return TargetResult(reviews=[ReadReview(review('a'), 1, URL)], pages_read=1, stop='failed', resume_url=PAGE_2,
                        resume_page=1, failure='BrowserConnectionClosed' if lost else 'PageLoadError',
                        session_lost=lost)


def test_the_bound_of_lost_reads_is_six():
    assert getattr(resume, 'MAX_LOST_RUNS', None) == 6


def test_a_lost_read_at_its_own_page_counts_a_lost_read_not_a_failed_one():
    cursor = ResumeCursor(PAGE_2, 1, 3, MAX_FAILED_RUNS - 1)
    assert next_cursor(cursor, stopped_at_page_2(lost=True), target_limit_left=None) == ResumeCursor(
        PAGE_2, 1, 4, MAX_FAILED_RUNS - 1, 1)


def test_a_page_that_closes_the_browser_on_every_read_is_given_up_on_the_sixth():
    cursor = ResumeCursor(PAGE_2, 1, 3, 0, 5)
    assert next_cursor(cursor, stopped_at_page_2(lost=True), target_limit_left=None, page_limit=2) is None


def test_on_the_sixth_a_numbered_listing_goes_on_at_the_page_after_it():
    # (8.00.00: the page is given up, never the pages after it; the read's own review is counted on the cursor)
    cursor = ResumeCursor(PAGE_2, 1, 3, 0, 5)
    assert next_cursor(cursor, stopped_at_page_2(lost=True), target_limit_left=None) == ResumeCursor(
        f'{URL}?page=3', 2, 4)


def test_a_failed_page_after_lost_reads_counts_a_failed_one_and_keeps_the_lost():
    cursor = ResumeCursor(PAGE_2, 1, 3, 0, 2)
    assert next_cursor(cursor, stopped_at_page_2(lost=False), target_limit_left=None) == ResumeCursor(
        PAGE_2, 1, 4, 1, 2)


def test_a_resumed_read_that_loses_the_browser_says_so_and_counts_a_lost_read():
    table, closing = WatermarkTable(), Tab(two_pages(), {PAGE_2: BrowserConnectionClosed('closed')})
    configs = [target_config(max_pages='2')]
    run_targets(table, closing, configs)  # (a fresh read: its place kept at page 2, nothing counted)
    _, errors = run_targets(table, closing, configs)
    assert (errors, cursor(table).get('lost_runs'), cursor(table).get('failed_runs')) == (
        [('Trustpilot: page 2 of a resumed read lost the browser (BrowserConnectionClosed); the next browser read '
          'tries it again (1 of 6 lost reads)')], 1, None)


def saved(cursor: ResumeCursor) -> str:
    """*cursor* as the store writes it."""
    values: dict[str, str] = {}
    ResumeStore(values.get, values.__setitem__).save(web_target(), cursor)
    return values['target_t1_resume']


def test_a_lost_count_is_stored_and_read_back():
    stored = saved(ResumeCursor(PAGE_2, 1, 3, 1, 2))
    assert (json.loads(stored), parsed_cursor(stored, web_target())) == (
        {'url': PAGE_2, 'page': 1, 'reviews': 3, 'failed_runs': 1, 'lost_runs': 2}, ResumeCursor(PAGE_2, 1, 3, 1, 2))


def test_with_no_lost_read_no_lost_count_is_stored():
    assert 'lost_runs' not in json.loads(saved(ResumeCursor(PAGE_2, 1, 3, 1)))
