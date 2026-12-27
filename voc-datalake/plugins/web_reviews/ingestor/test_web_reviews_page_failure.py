"""A page that fails part-way through a read never loses the reviews read before it (7.624.00, priority 0).

Before, the reader marked each page read (the page cache) as it went, before its reviews were queued; a later page
that raised dropped the whole read, so the next incremental read found the first pages unchanged and stopped there:
their reviews never came back. Now a page is marked read only once its reviews are queued, a failed page is a stop the
next run continues from (``failed``), a resumed read whose own page keeps failing gives its place up after
``MAX_FAILED_RUNS`` runs (each one a run of the target: ``last_run``), and a one-page step never touches the browser's
place. The cases are voc-mp-e's, from S2a's passes (C27-1, C28-2, Q30-1, Q31-1), and the two questions it left
(Q31-2, FP31-1).
"""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import timedelta

import pytest
import resume
from botocore.exceptions import ClientError
from cdp_client import BrowserConnectionClosed
from page_cache import PageCache
from page_reader import PageLoadError, PageSnapshot
from resume import ResumeCursor, ResumeStore, next_cursor, parsed_cursor
from target_reader import ReadReview, TargetResult, read_target
from test_web_reviews_auto import AggregatesTable, auto_config, auto_run, bedrock_read, stored_record
from test_web_reviews_backfill import RecordingTab, jsonld_page, web_target
from test_web_reviews_handler import URL, WatermarkTable, ingestor, target_config, wm
from test_web_reviews_pagination import BASE, ScriptedTab, chain, limits, public_dns, review

from shared.converse import BedrockThrottlingError

__all__ = ['public_dns']  # the autouse no-DNS fixture of the pagination suite applies here too

PAGE_2 = f'{URL}?page=2'
KEY = wm('target_t1_resume')
LAST_RUN = wm('target_t1_last_run')
DAY_1, DAY_2 = '2026-10-02', '2026-10-01'
#: The runs in a row a resumed read may fail at its own page before its place is given up (resume.MAX_FAILED_RUNS).
MAX_FAILED_RUNS = 3
#: The reads in a row a resumed read may lose the browser at its own page before its place is given up (7.625.00,
#: resume.MAX_LOST_RUNS).
MAX_LOST_RUNS = 6
#: A model call that cannot be served: a throttle the converse layer gave up on, or a model's own error.
MODEL_FAILURES = [
    pytest.param(BedrockThrottlingError('slow down'), id='a-throttle'),
    pytest.param(ClientError({'Error': {'Code': 'ValidationException', 'Message': 'bad'}}, 'Converse'),
                 id='a-model-error'),
]


def two_pages(*, page_2_by_model: bool = False) -> dict[str, PageSnapshot]:
    """The target's two pages, one review each in their JSON-LD; page 2 read by the model when *page_2_by_model*."""
    second = (jsonld_page(PAGE_2, None) if page_2_by_model else jsonld_page(PAGE_2, None, ('Page two.', DAY_2)))
    return {URL: jsonld_page(URL, PAGE_2, ('Page one.', DAY_1)), PAGE_2: replace(second, text='y' * 4000)}


class Tab(RecordingTab):
    """The pages by URL; *failures* maps a URL to what loading it raises (each one used once, when *once*)."""

    def __init__(self, pages: dict[str, PageSnapshot], failures: dict[str, Exception] | None = None, *,
                 once: bool = False):
        super().__init__(pages)
        self.failures, self.once = dict(failures or {}), once

    def load(self, url: str) -> PageSnapshot:
        failure = self.failures.pop(url, None) if self.once else self.failures.get(url)
        if failure is not None:
            self.visited.append(url)
            raise failure
        return super().load(url)

    fetch = load


def run(table: WatermarkTable, tab: Tab, complete=lambda _p, _s: '', *, config: dict | None = None,
        ) -> tuple[list[str], list[str]]:
    """One run of the target (two pages read at most): the reviews it queued and its run errors."""
    return run_targets(table, tab, [config or target_config(max_pages='2')], complete)


def run_targets(table: WatermarkTable, tab: Tab, configs: list[dict], complete=lambda _p, _s: '',
                ) -> tuple[list[str], list[str]]:
    """One run of *configs*: the reviews it queued and its run errors."""
    from web_reviews.ingestor import handler

    with ingestor(configs, table=table) as ingesting:
        ingesting._complete = complete
        with pytest.MonkeyPatch.context() as patched:
            patched.setattr(handler, 'BrowserTab', lambda _cdp: tab)
            return [item['text'] for item in ingesting.fetch_new_items()], list(ingesting.run_errors)


def page_one_reread(_prompt, _system) -> str:
    return json.dumps({'text': 'Page two, read at last.', 'date': DAY_2})


def cursor(table: WatermarkTable) -> dict:
    return json.loads(table.values[KEY]) if table.values.get(KEY) else {}


class TestTheReaderKeepsThePagesBeforeAFailedOne:
    """``read_target``: the reviews of the pages before a failed one, and where the next run continues."""

    @pytest.mark.parametrize('cause', [*MODEL_FAILURES, pytest.param(PageLoadError('timed out'), id='a-load')])
    def test_a_later_page_that_fails_stops_the_read_there_keeping_the_pages_before_it(self, cause):
        # C27-1 (a throttle, a model error, a page that did not load)
        failed = f'{BASE}?page=2'
        loads = isinstance(cause, PageLoadError)

        def extract(snapshot):
            if snapshot.url == failed and not loads:
                raise cause
            return [review(f'on {snapshot.url}')]

        result = read_target(Tab(chain(3), {failed: cause} if loads else None), BASE, extract, limits())
        assert ([r.review.text for r in result.reviews], result.stop, result.resume_url, result.resume_page,
                [p.url for p in result.taken_pages], result.failure) == (
            [f'on {BASE}'], 'failed', failed, 1, [BASE], type(cause).__name__)

    def test_the_reader_marks_no_page_read_itself(self):
        # (the root cause, FP31-2: the pages it read are listed, and marked read by the handler once queued)
        result = read_target(ScriptedTab(chain(2)), BASE, lambda s: [review(s.url)], limits(max_pages=2))
        assert (result.stop, [p.url for p in result.taken_pages]) == ('pages', [BASE, f'{BASE}?page=2'])

    def test_a_fresh_reads_first_page_that_fails_is_the_reads_own_failure_as_before(self):
        def extract(_snapshot):
            raise BedrockThrottlingError('slow down')

        with pytest.raises(BedrockThrottlingError):
            read_target(ScriptedTab(chain(2)), BASE, extract, limits())

    def test_a_resumed_reads_own_page_that_fails_stops_it_at_that_page(self):
        # Q30-1: a cursor at page 0 (a first page cut by the run's cap) is a resumed read like any other
        def extract(_snapshot):
            raise BedrockThrottlingError('slow down')

        resumed = replace(limits(), resumed=True, stop_when_nothing_new=False)
        result = read_target(ScriptedTab(chain(2)), BASE, extract, resumed)
        assert (result.reviews, result.stop, result.resume_url, result.resume_page) == ([], 'failed', BASE, 0)

    def test_a_browser_close_on_a_later_page_keeps_the_pages_before_it_and_says_the_session_is_lost(self):
        # C27-1 (a browser close)
        tab = Tab(chain(2), {f'{BASE}?page=2': BrowserConnectionClosed('closed')})
        result = read_target(tab, BASE, lambda s: [review(s.url)], limits())
        assert ([r.review.text for r in result.reviews], result.stop, result.session_lost, result.resume_page) == (
            [BASE], 'failed', True, 1)

    def test_a_browser_close_on_a_fresh_reads_first_page_is_the_sessions_failure_as_before(self):
        with pytest.raises(BrowserConnectionClosed):
            read_target(Tab(chain(2), {BASE: BrowserConnectionClosed('closed')}), BASE, lambda s: [review(s.url)],
                        limits())


class TestTheRunKeepsThemAndReadsTheFailedPageNext:
    @pytest.mark.parametrize('cause', MODEL_FAILURES)
    def test_the_pages_before_a_failed_one_are_queued_and_the_next_run_reads_it(self, cause):
        # C27-1: page 2 is read by the model, which cannot serve; page 1's review is queued, the next run reads page 2
        table, pages = WatermarkTable(), two_pages(page_2_by_model=True)

        def failing(_prompt, _system):
            raise cause

        first, errors = run(table, Tab(pages), failing)
        assert (first, cursor(table), errors) == (
            ['Page one.'], {'url': PAGE_2, 'page': 1, 'reviews': 1},
            [(f'Trustpilot: page 2 failed ({type(cause).__name__}); the 1 reviews before it are kept, and the next '
              'browser read starts at it')])
        later, _ = run(table, Tab(pages), page_one_reread)
        assert (later, cursor(table)) == (['Page two, read at last.'], {})

    def test_a_browser_close_on_a_later_page_keeps_the_pages_before_it_and_the_next_run_reads_on(self):
        # C27-1 (a browser close): page 1's review is queued, the next run resumes at page 2
        table = WatermarkTable()
        items, errors = run(table, Tab(two_pages(), {PAGE_2: BrowserConnectionClosed('closed')}, once=True))
        later, _ = run(table, Tab(two_pages()))
        assert (items, cursor(table), errors, later) == (['Page one.'], {}, [
            ('Trustpilot: page 2 failed (BrowserConnectionClosed); the 1 reviews before it are kept, and the next '
             'browser read starts at it')], ['Page two.'])

    def test_a_page_that_closes_the_browser_every_time_is_bounded_and_the_targets_after_it_are_read(self):
        # (the target's own read is over, its place kept; a new session reads the others; its resumed page closing
        # again counts a lost read, never a failed one, and is given up after that bound, 7.625.00)
        other = 'https://www.trustpilot.com/review/other.example'
        pages = {**two_pages(), other: jsonld_page(other, None, ('Another target.', DAY_1))}
        configs = [target_config(max_pages='2'), target_config(id='t2', app_name='Other', url=other)]
        table, closing = WatermarkTable(), Tab(pages, {PAGE_2: BrowserConnectionClosed('closed')})
        first, errors = run_targets(table, closing, configs)
        assert (first, cursor(table)['url'], errors[1:]) == (['Page one.', 'Another target.'], PAGE_2, [])
        for _ in range(MAX_LOST_RUNS):
            _, errors = run_targets(table, closing, configs)
        assert (cursor(table), errors) == ({}, [
            (f'Trustpilot: page 2 of a resumed read lost the browser {MAX_LOST_RUNS} times in a row; its place is '
             'given up, and the next read starts at the first page')])

    def test_a_page_is_marked_read_only_once_its_reviews_are_queued(self):
        # (FP31-2, the root cause: a read whose reviews were not handed on leaves its pages unread)
        from web_reviews.ingestor import handler

        table = WatermarkTable()
        page_key = wm(PageCache('target_t1', table.values.get, lambda _key, _value: None).key(URL))
        with ingestor([target_config(max_pages='2')], table=table) as ingesting, \
                pytest.MonkeyPatch.context() as patched:
            patched.setattr(handler, 'BrowserTab', lambda _cdp: Tab(two_pages()))
            items = ingesting.fetch_new_items()
            first = next(items)
            marked_while_queueing = page_key in table.values
            rest = list(items)
        assert (first['text'], marked_while_queueing, [i['text'] for i in rest], page_key in table.values) == (
            'Page one.', False, ['Page two.'], True)


class TestAResumedReadThatFailsAtItsOwnPage:
    def resumed_at(self, page: int, url: str, failed_runs: int = 0) -> WatermarkTable:
        stored = {'url': url, 'page': page, 'reviews': 3, **({'failed_runs': failed_runs} if failed_runs else {})}
        return WatermarkTable({KEY: json.dumps(stored)})

    def test_a_cursor_at_the_first_page_whose_page_fails_to_load_is_counted_as_a_resumed_read(self):
        # Q30-1: a cursor at page 0 (the run's cap cut the first page) whose page then does not load
        table = self.resumed_at(0, URL)
        items, errors = run(table, Tab(two_pages(), {URL: PageLoadError('timed out')}))
        assert (items, cursor(table), errors) == (
            [], {'url': URL, 'page': 0, 'reviews': 3, 'failed_runs': 1},
            [(f'Trustpilot: page 1 of a resumed read failed (PageLoadError); the next browser read tries it again (1 '
              f'of {MAX_FAILED_RUNS} failed reads)')])

    def test_it_writes_the_targets_last_run_so_the_bound_counts_its_runs(self):
        # Q31-1: each failed run is a run of the target (its schedule waits for the next), not a 15-minute tick
        table = self.resumed_at(1, PAGE_2)
        run(table, Tab(two_pages(), {PAGE_2: PageLoadError('timed out')}))
        assert LAST_RUN in table.values

    def test_its_place_is_given_up_after_the_bound_and_never_taken_again_without_new_reviews(self):
        # (the bound, and Q31-2: the next read is a fresh one, which stops at the first page it read before; the failed
        # page's place comes back only after new reviews before it were read)
        table = WatermarkTable()
        failing = Tab(two_pages(), {PAGE_2: PageLoadError('timed out')})
        run(table, failing)  # (a fresh read: page 1 queued, page 2 failed: its place kept)
        errors: list[str] = []
        for _ in range(MAX_FAILED_RUNS):
            _, errors = run(table, failing)
        assert (cursor(table), errors) == ({}, [
            (f'Trustpilot: page 2 of a resumed read failed {MAX_FAILED_RUNS} times in a row; its place is given up, '
             'and the next read starts at the first page')])
        items, errors = run(table, failing)
        assert (items, cursor(table), errors) == ([], {}, [])

    def test_a_resumed_read_that_moves_on_before_failing_starts_the_count_again(self):
        three = {**two_pages(), PAGE_2: jsonld_page(PAGE_2, f'{URL}?page=3', ('Page two.', DAY_2)),
                 f'{URL}?page=3': jsonld_page(f'{URL}?page=3', None)}
        table = self.resumed_at(1, PAGE_2, failed_runs=MAX_FAILED_RUNS - 1)
        items, _ = run(table, Tab(three, {f'{URL}?page=3': PageLoadError('timed out')}),
                       config=target_config(max_pages='3'))
        assert (items, cursor(table)) == (['Page two.'], {'url': f'{URL}?page=3', 'page': 2, 'reviews': 4})


class TestAOnePageStepLeavesTheBrowsersPlace:
    """FP31-1: Bedrock web search and the snippets read the page's newest reviews; the cursor is the browser's backfill
    of the older pages, so they never clear it."""

    @staticmethod
    def browser_place_on_page_two() -> WatermarkTable:
        """The browser's kept place: page two, one review read there."""
        return WatermarkTable({KEY: json.dumps({'url': PAGE_2, 'page': 1, 'reviews': 1})})

    def plan_with_web_search_first(self) -> AggregatesTable:
        return AggregatesTable([stored_record('bedrock_web_search', steps={
            'bedrock_web_search': ('readable', timedelta(days=1)),
            'browser': ('blocked:Cloudflare', timedelta(days=10))})])

    def test_web_search_reading_no_review_leaves_the_place_the_browser_then_resumes(self):
        # C28-2: plan (bedrock_web_search, browser, snippets) with a kept browser place (it held on b737a8ada, where a
        # step before the browser never cleared the cursor; this keeps it so)
        watermarks = self.browser_place_on_page_two()
        with auto_run([auto_config(max_pages='2')], two_pages(), table=self.plan_with_web_search_first(),
                      bedrock=bedrock_read(), watermarks=watermarks) as (ingesting, _t, _s, _sn, _):
            items = [(i['text'], i['metadata']['method_used']) for i in ingesting.fetch_new_items()]
        assert (items, cursor(watermarks)) == ([('Page two.', 'browser')], {})

    def test_web_search_after_a_browser_read_that_kept_its_place_leaves_it(self):
        # (the default plan: the browser resumes at its place, whose page fails, so its place is kept and counted;
        # Bedrock web search then reads the page's newest reviews and leaves the place to the next browser read)
        from web_reviews.ingestor import handler

        watermarks = self.browser_place_on_page_two()
        with auto_run([auto_config(max_pages='2')], two_pages(),
                      bedrock=bedrock_read('A review read from the web search cache, long enough.'),
                      watermarks=watermarks) as (ingesting, _t, _s, _sn, _), pytest.MonkeyPatch.context() as patched:
            patched.setattr(handler, 'BrowserTab', lambda _cdp: Tab(two_pages(), {PAGE_2: PageLoadError('timed out')}))
            items = [i['metadata']['method_used'] for i in ingesting.fetch_new_items()]
        assert (items, cursor(watermarks)) == (
            ['bedrock_web_search'], {'url': PAGE_2, 'page': 1, 'reviews': 1, 'failed_runs': 1})


class TestTheCursorOfAFailedRead:
    def test_the_bound_is_three_runs(self):
        assert getattr(resume, 'MAX_FAILED_RUNS', None) == MAX_FAILED_RUNS

    def failed(self, page: int, *texts: str) -> TargetResult:
        """A read stopped at a failed PAGE_2, *page* pages before it, holding a review per text."""
        return TargetResult(reviews=[ReadReview(review(text), page, URL) for text in texts], pages_read=page,
                            stop='failed', resume_url=PAGE_2, resume_page=page, failure='PageLoadError')

    def test_a_fresh_read_continues_at_the_failed_page(self):
        assert next_cursor(None, self.failed(1, 'a'), target_limit_left=None) == ResumeCursor(PAGE_2, 1, 1)

    @pytest.mark.parametrize(('runs', 'kept'), [(0, 1), (MAX_FAILED_RUNS - 2, MAX_FAILED_RUNS - 1)])
    def test_a_resumed_read_failing_at_its_own_page_counts_one_more_failed_run(self, runs, kept):
        assert next_cursor(ResumeCursor(PAGE_2, 1, 3, runs), self.failed(1), target_limit_left=None) == ResumeCursor(
            PAGE_2, 1, 3, kept)

    def test_the_last_failed_run_steps_over_the_page_of_a_numbered_listing(self):
        # (8.00.00: the pages after a page that always fails are still read; its reviews are not taken again)
        assert next_cursor(ResumeCursor(PAGE_2, 1, 3, MAX_FAILED_RUNS - 1), self.failed(1),
                           target_limit_left=None) == ResumeCursor(f'{URL}?page=3', 2, 3)

    def test_the_last_failed_run_gives_the_place_up_when_the_next_page_is_past_the_targets_pages(self):
        assert next_cursor(ResumeCursor(PAGE_2, 1, 3, MAX_FAILED_RUNS - 1), self.failed(1),
                           target_limit_left=None, page_limit=2) is None

    def test_the_last_failed_run_gives_the_place_up_when_the_listing_only_links_its_next_page(self):
        linked = replace(self.failed(1), resume_url=f'{URL}/next-reviews')
        assert next_cursor(ResumeCursor(f'{URL}/next-reviews', 1, 3, MAX_FAILED_RUNS - 1), linked,
                           target_limit_left=None) is None

    def test_the_count_is_stored_only_above_zero_and_read_back(self):
        values: dict[str, str] = {}
        store = ResumeStore(values.get, values.__setitem__)
        store.save(web_target(), ResumeCursor(PAGE_2, 1, 3))
        plain = values['target_t1_resume']
        store.save(web_target(), ResumeCursor(PAGE_2, 1, 3, 2))
        assert ('failed_runs' in plain, parsed_cursor(values['target_t1_resume'], web_target())) == (
            False, ResumeCursor(PAGE_2, 1, 3, 2))
