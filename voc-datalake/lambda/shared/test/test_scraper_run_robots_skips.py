"""The pages a scraper run skipped by robots.txt, as `GET /scrapers/{id}/status` and `GET /logs/scraper/{id}` answer
them (shared/scraper_run_errors.py `robots_skipped_view`): nothing for a run that skipped none (its answer unchanged),
else the listed URLs, bounded, and their count, read from the row through an allowlist."""
from decimal import Decimal

import pytest

from shared.scraper_run_errors import MAX_RETURNED_ERRORS, MAX_SKIPPED_URL_LENGTH, robots_skipped_view

URL = 'https://shop.example.com/reviews'


def test_a_run_that_skipped_nothing_adds_nothing():
    assert robots_skipped_view({'pk': 'SCRAPER_RUN#s1', 'errors': []}) == {}
    assert robots_skipped_view({'skipped_by_robots': [], 'skipped_by_robots_count': Decimal(0)}) == {}


def test_the_stored_urls_and_count_are_answered_the_count_as_an_int():
    view = robots_skipped_view({'skipped_by_robots': [URL, f'{URL}?page=2'], 'skipped_by_robots_count': Decimal(7)})
    assert view == {'skipped_by_robots': [URL, f'{URL}?page=2'], 'skipped_by_robots_count': 7}
    assert type(view['skipped_by_robots_count']) is int


def test_the_list_is_bounded_and_junk_entries_dropped():
    stored = [URL] * (MAX_RETURNED_ERRORS + 5) + [7, None, '', 'x' * (MAX_SKIPPED_URL_LENGTH + 1)]
    view = robots_skipped_view({'skipped_by_robots': stored, 'skipped_by_robots_count': Decimal(80)})
    assert view == {'skipped_by_robots': [URL] * MAX_RETURNED_ERRORS, 'skipped_by_robots_count': 80}


@pytest.mark.parametrize('count', [None, 'many', True, Decimal(-1), Decimal('1.5'), Decimal('NaN')])
def test_a_malformed_count_falls_back_to_the_listed_urls(count):
    assert robots_skipped_view({'skipped_by_robots': [URL], 'skipped_by_robots_count': count}) == {
        'skipped_by_robots': [URL], 'skipped_by_robots_count': 1,
    }


def test_a_list_that_is_not_a_list_is_read_as_none_listed():
    assert robots_skipped_view({'skipped_by_robots': URL, 'skipped_by_robots_count': Decimal(2)}) == {
        'skipped_by_robots': [], 'skipped_by_robots_count': 2,
    }
