"""The web scraper skips a page its site's robots.txt disallows (shared/robots_policy.py, RFC 9309), unless an admin
marked the scraper `ignore_robots_txt`.

The folder's conftest allows every page for the other suites; these restore the real check, with a fake read of each
site's robots.txt, and assert which pages are fetched, what the run row says, and how often a site is read.
"""
from collections import OrderedDict
from dataclasses import dataclass, field
from unittest.mock import patch

import pytest

from _shared.test.ingestor_fixtures import offline_ingestor_construction
from _shared.test.workspace_fixtures import SCOPE
from shared import robots_policy
from shared.robots_policy import MAX_LISTED_SKIPS, RobotsPolicy

#: The real check, read when this module is imported, before the folder's conftest replaces it for a test.
REAL_ALLOWS = RobotsPolicy.allows
SITE = 'https://shop.example.com'
OPEN = f'{SITE}/reviews/open'
PRIVATE = f'{SITE}/reviews/private'
ROBOTS_TXT = b'User-agent: *\nDisallow: /reviews/private\n'


@dataclass
class Answer:
    status_code: int
    content: bytes = b''


@dataclass
class Run:
    """One manual run's outcome: the pages fetched, the scraper's run row, the items, the robots.txt reads."""

    fetched: list[str] = field(default_factory=list)
    row: dict = field(default_factory=dict)
    items: list[str] = field(default_factory=list)
    robots_reads: list[str] = field(default_factory=list)


@pytest.fixture(autouse=True)
def real_robots_check(monkeypatch):
    monkeypatch.setattr(RobotsPolicy, 'allows', REAL_ALLOWS)
    monkeypatch.setattr(robots_policy, '_CACHE', OrderedDict())


def scraper(urls: list[str], **extra: object) -> dict:
    return {'id': 's1', 'name': 'Shop', 'enabled': True, 'urls': urls, **extra}


def run(config: dict, robots: Answer | None = None) -> Run:
    """A manual run of *config*, its sites' robots.txt answered *robots* (by default, `ROBOTS_TXT`)."""
    from webscraper.ingestor import handler

    outcome = Run()
    answer = robots or Answer(200, ROBOTS_TXT)

    def fetch(url: str, **_kwargs: object) -> Answer:
        outcome.robots_reads.append(url)
        return answer

    def page(_config: dict, url: str):
        outcome.fetched.append(url)
        yield {'id': url, 'text': url}

    with offline_ingestor_construction():
        ingestor = handler.WebScraperIngestor(SCOPE, execution_id='run-1')
    ingestor.scraper_configs = [config]
    ingestor._robots = RobotsPolicy(ingestor.headers['User-Agent'], fetch=fetch)
    with patch.object(handler, 'time'), patch.object(ingestor, '_scrape_page', page), \
            patch.object(ingestor, '_update_run_status', lambda _sid, row: outcome.row.update(row)), \
            patch.object(ingestor, 'set_watermark'), patch.object(ingestor, 'get_watermark', return_value=None):
        outcome.items = [item['id'] for item in ingestor.fetch_new_items()]
    return outcome


def test_a_disallowed_page_is_not_fetched_and_the_run_row_lists_it():
    outcome = run(scraper([OPEN, PRIVATE]))
    assert outcome.fetched == [OPEN]
    assert outcome.items == [OPEN]
    assert outcome.row['status'] == 'completed'
    assert outcome.row['pages_scraped'] == 1
    assert (outcome.row['skipped_by_robots'], outcome.row['skipped_by_robots_count']) == ([PRIVATE], 1)


def test_the_site_is_read_once_for_all_its_pages():
    outcome = run(scraper([OPEN, PRIVATE, f'{SITE}/reviews/other']))
    assert outcome.robots_reads == [f'{SITE}/robots.txt']


def test_ignore_robots_txt_fetches_the_disallowed_page_and_reads_no_robots_txt():
    outcome = run(scraper([OPEN, PRIVATE], ignore_robots_txt=True))
    assert outcome.fetched == [OPEN, PRIVATE]
    assert outcome.robots_reads == []
    assert 'skipped_by_robots' not in outcome.row


@pytest.mark.parametrize('flag', ['true', 1, None])
def test_only_a_true_flag_ignores_robots_txt(flag):
    assert run(scraper([PRIVATE], ignore_robots_txt=flag)).fetched == []


def test_an_unreachable_robots_txt_skips_every_page_of_the_site():
    outcome = run(scraper([OPEN, PRIVATE]), robots=Answer(503))
    assert outcome.fetched == []
    assert outcome.row['skipped_by_robots'] == [OPEN, PRIVATE]


def test_a_missing_robots_txt_allows_every_page():
    outcome = run(scraper([OPEN, PRIVATE]), robots=Answer(404))
    assert outcome.fetched == [OPEN, PRIVATE]
    assert 'skipped_by_robots' not in outcome.row


def test_the_row_lists_at_most_its_bound_and_counts_them_all():
    private = [f'{PRIVATE}/{n}' for n in range(MAX_LISTED_SKIPS + 3)]
    outcome = run(scraper(private))
    assert outcome.row['skipped_by_robots'] == private[:MAX_LISTED_SKIPS]
    assert outcome.row['skipped_by_robots_count'] == MAX_LISTED_SKIPS + 3
