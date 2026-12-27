"""The webscraper's place and its order (7.626.00, voc-lead's yes of 12-21 17:08).

A scraper the run's time stops keeps its place (``scraper_<id>_resume``): its next run reads its first page (the newest
on a listing, 8.00.00: they no longer wait for the pass to end), then on from there to its end, never the pass from page
1 again, so its later pages come in; a pass that ends clears it. The scrapers run the longest waiting
first, so one at the end of the list is never left behind for good. A skipped or re-read page only delays a review: its
ids are content hashes the processor skips.
"""
import json
from unittest.mock import patch

import pytest
from test_webscraper_time_limit import Clock, scraper

from _shared.test.ingestor_fixtures import offline_ingestor_construction
from _shared.test.workspace_fixtures import SCOPE

#: A scraper's place, as the run stores it.
CURSOR = 'scraper_a_resume'


class Runs:
    """Runs of the webscraper over one watermark store, each page taking 20 s of its *seconds*."""

    def __init__(self, configs: list[dict]) -> None:
        self.configs = configs
        self.store: dict[str, str] = {}
        self.rows: dict[str, dict] = {}
        self.logged: list[str] = []

    def run(self, seconds: float = 300, *, execution_id: str | None = None, target: str | None = None) -> list[str]:
        """One run's items (their urls), its rows in ``rows`` and its watermarks in ``store``: a scheduled run with
        every scraper due (``_should_run_scraper``), else a manual one (*execution_id*)."""
        from webscraper.ingestor import handler

        clock = Clock(20.0)
        with offline_ingestor_construction():
            ingestor = handler.WebScraperIngestor(SCOPE, execution_id=execution_id, deadline=seconds,
                                                  target_scraper_id=target)
        ingestor.secrets = {'configs': json.dumps(self.configs)}
        ingestor.scraper_configs = ingestor._load_scraper_configs()
        self.rows = {}
        self.logged = []

        def page(_config, url):
            clock.now += clock.page_seconds
            yield {'id': url, 'text': url}

        def row(scraper_id: str, updates: dict) -> None:
            self.rows.setdefault(scraper_id, {}).update(updates)

        with patch.object(handler, 'time', clock), patch.object(handler, '_clock', clock.monotonic), \
                patch.object(ingestor, '_scrape_page', page), patch.object(ingestor, '_update_run_status', row), \
                patch.object(ingestor, '_should_run_scraper', lambda _config: True), \
                patch.object(ingestor, 'get_watermark', lambda key, default=None: self.store.get(key, default)), \
                patch.object(ingestor, 'set_watermark', self.store.__setitem__), \
                patch.object(handler.logger, 'info', lambda message, *_a, **_k: self.logged.append(message)):
            return [item['id'] for item in ingestor.fetch_new_items()]


def pages_of(urls: list[str]) -> list[int]:
    return [int(url.rsplit('/', 1)[1]) for url in urls]


class TestThePlace:
    def test_a_stopped_scraper_reads_its_first_page_then_on_from_its_place_and_its_pass_then_ends(self):
        runs = Runs([scraper('a', 20)])
        first = runs.run()
        cursor = json.loads(runs.store[CURSOR])
        second = runs.run()
        assert (pages_of(first), cursor['index'], pages_of(second), runs.store[CURSOR]) == (
            list(range(11)), 11, [0, *range(11, 20)], '')

    def test_where_a_pass_resumed_is_logged_and_never_stored_in_its_row(self):
        # (voc-lead 20:26: a key no reader returns is not stored; the run's log says it)
        runs = Runs([scraper('a', 20)])
        runs.run()
        runs.run()
        resumed = [line for line in runs.logged if 'resumes at page' in line]
        assert (resumed, 'resumed_at_page' in runs.rows['a'], runs.rows['a']['status']) == (
            ['Scraper a resumes at page 12 of 20'], False, 'completed')

    def test_a_resumed_pass_the_time_cuts_again_moves_its_place_on(self):
        # (voc-lead's pin: never back to page 1 for the pass; its first page is read again, then on from the place)
        runs = Runs([scraper('a', 40)])
        runs.run()
        second = runs.run()
        assert (pages_of(second), json.loads(runs.store[CURSOR])['index']) == ([0, *range(11, 21)], 21)

    def test_a_pass_resumed_three_times_reads_every_page_once_past_its_first(self):
        # (8.00.00: the first page each run, the rest once; the pass ends on the last page)
        runs = Runs([scraper('a', 30)])
        read = [pages_of(runs.run()) for _ in range(3)]
        assert (read, runs.store[CURSOR]) == ([list(range(11)), [0, *range(11, 21)], [0, *range(21, 30)]], '')

    def test_its_row_says_how_many_pages_are_left_and_where_the_next_run_resumes(self):
        # (a resumed pass cut again: its pages left count from the place, not from this run's start)
        long = Runs([scraper('a', 40)])
        long.run()
        long.run()
        assert long.rows['a']['errors'] == [
            'stopped before the time limit: 19 of its 40 pages left (its next run resumes at page 22)']

    def test_a_scraper_of_one_page_reads_no_place(self):
        runs = Runs([scraper('a', 1)])
        runs.store[CURSOR] = '{"index": 0, "url": "https://example.com/a/0"}'
        assert (pages_of(runs.run()), runs.store[CURSOR]) == ([0], '{"index": 0, "url": "https://example.com/a/0"}')

    @pytest.mark.parametrize('stored', [
        'not json', '[11]', '{"index": "11"}', '{"index": 0, "url": "https://example.com/a/0"}',
        '{"index": 20, "url": "https://example.com/a/20"}', '{"index": 1, "url": "https://example.com/a/changed"}',
    ])
    def test_a_place_that_no_longer_reads_as_one_starts_at_page_1(self, stored):
        runs = Runs([scraper('a', 3)])
        runs.store[CURSOR] = stored
        assert (pages_of(runs.run()), runs.store[CURSOR]) == ([0, 1, 2], '')

    def test_a_manual_run_now_starts_at_page_1_and_its_pass_ends_the_place(self):
        # (voc-lead's review of 7.626.00: Run now resumed at the saved place; a manual run reads from the top)
        runs = Runs([scraper('a', 20)])
        runs.run()  # (a scheduled run: its place stored at page 12)
        manual = runs.run(seconds=900, execution_id='run-1')
        assert (pages_of(manual), runs.store[CURSOR], 'resumed_at_page' in runs.rows['a']) == (
            list(range(20)), '', False)

    def test_a_manual_run_now_the_time_cuts_stores_its_own_place(self):
        runs = Runs([scraper('a', 40)])
        runs.run()
        runs.run(execution_id='run-1')
        assert json.loads(runs.store[CURSOR])['index'] == 11

    def test_a_scraper_with_no_place_writes_none(self):
        runs = Runs([scraper('a', 3)])
        runs.run()
        assert CURSOR not in runs.store


class TestTheOrder:
    def test_the_longest_waiting_run_first(self):
        # (voc-lead's pin: one never run before one run an hour ago)
        runs = Runs([scraper('hour', 1), scraper('never', 1), scraper('two', 1)])
        runs.store.update({'scraper_hour_last_run': '2026-12-21T16:00:00+00:00',
                           'scraper_two_last_run': '2026-12-21T15:00:00+00:00'})
        assert [url.split('/')[3] for url in runs.run()] == ['never', 'two', 'hour']

    def test_two_are_put_in_order_too(self):
        runs = Runs([scraper('hour', 1), scraper('never', 1)])
        runs.store['scraper_hour_last_run'] = '2026-12-21T16:00:00+00:00'
        assert [url.split('/')[3] for url in runs.run()] == ['never', 'hour']

    def test_equal_ones_keep_their_config_order(self):
        runs = Runs([scraper('b', 1), scraper('a', 1), scraper('c', 1)])
        assert [url.split('/')[3] for url in runs.run()] == ['b', 'a', 'c']

    def test_a_manual_run_of_one_scraper_runs_it_alone(self):
        # (voc-lead's pin: a scraper never run does not go before, nor into, a manual run of another)
        runs = Runs([scraper('hour', 1), scraper('never', 1)])
        runs.store['scraper_hour_last_run'] = '2026-12-21T16:00:00+00:00'
        assert [url.split('/')[3] for url in runs.run(execution_id='run-1', target='hour')] == ['hour']
