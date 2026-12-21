"""The webscraper stops before its Lambda's time limit (7.625.00, voc-lead's 14:17 gap 4).

Since 7.624.00 a run's watermarks are written only when it completes, so a run the time limit killed wrote none: the
same first scrapers ran again on every tick and the later ones were never reached. Now no page is started with less
than RESERVE_SECONDS left: the run completes, the scrapers done keep their last run, the one it stopped in names its
pages left, and the rest wait for the next run.
"""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from _shared.test.ingestor_fixtures import offline_ingestor_construction
from _shared.test.workspace_fixtures import SCOPE


class Clock:
    """``time`` for the handler: each page takes *page_seconds*, the delay after it nothing."""

    def __init__(self, page_seconds: float) -> None:
        self.now = 0.0
        self.page_seconds = page_seconds

    def monotonic(self) -> float:
        return self.now

    def sleep(self, _seconds: float) -> None:
        return None


def scraper(scraper_id: str, pages: int) -> dict:
    return {'id': scraper_id, 'name': scraper_id, 'enabled': True,
            'urls': [f'https://example.com/{scraper_id}/{n}' for n in range(pages)]}


def fetched(configs: list[dict], *, seconds: float, page_seconds: float = 20.0):
    """The items one run's fetch yields, its scrapers' run rows and its watermarks, with *seconds* left and each page
    taking *page_seconds*."""
    from webscraper.ingestor import handler

    clock = Clock(page_seconds)
    with offline_ingestor_construction():
        ingestor = handler.WebScraperIngestor(SCOPE, execution_id='run-1', deadline=seconds)
    ingestor.scraper_configs = configs
    rows: dict[str, dict] = {}
    marks: dict[str, str] = {}

    def page(_config, url):
        clock.now += clock.page_seconds
        yield {'id': url, 'text': url}

    with patch.object(handler, 'time', clock), patch.object(handler, '_clock', clock.monotonic), \
            patch.object(ingestor, '_scrape_page', page), \
            patch.object(ingestor, '_update_run_status', lambda sid, row: rows.setdefault(sid, {}).update(row)), \
            patch.object(ingestor, 'set_watermark', marks.__setitem__):
        items = [item['id'] for item in ingestor.fetch_new_items()]
    return items, rows, marks


def test_with_time_for_every_page_every_scraper_runs():
    items, rows, marks = fetched([scraper('a', 2), scraper('b', 2)], seconds=300)
    assert (len(items), sorted(marks), rows['b']['status']) == (
        4, ['scraper_a_last_run', 'scraper_b_last_run'], 'completed')


def test_out_of_time_it_stops_before_a_page_and_names_the_pages_not_read():
    # (300 s, 90 kept back: the pages started at 0, 20, ..., 200 s are read, 11 of them; the 12th would start at 220)
    items, rows, marks = fetched([scraper('a', 20), scraper('b', 2)], seconds=300)
    assert (len(items), rows['a']['status'], rows['a']['errors'], sorted(marks), 'b' in rows) == (
        11, 'completed_with_errors',
        [('stopped before the time limit: 9 of 20 pages not read in this run (its next run starts again at its first '
          'page)')], ['scraper_a_last_run'], False)


def test_with_no_time_left_for_a_scraper_it_and_the_rest_wait():
    # (125 s: a's two pages end at 40 s, and b would start with 85 s left, under the 90 kept back)
    items, rows, marks = fetched([scraper('a', 2), scraper('b', 2)], seconds=125)
    assert (items, sorted(marks), sorted(rows)) == (
        ['https://example.com/a/0', 'https://example.com/a/1'], ['scraper_a_last_run'], ['a'])


@pytest.mark.parametrize(('context', 'expected'), [
    (SimpleNamespace(get_remaining_time_in_millis=lambda: 120_000), 120.0),
    (None, None), (MagicMock(), None), (SimpleNamespace(get_remaining_time_in_millis=lambda: True), None),
])
def test_the_deadline_is_read_from_the_lambda_context(context, expected):
    from webscraper.ingestor import handler

    with patch.object(handler, '_clock', lambda: 0.0):
        assert handler.deadline_of(context) == expected
