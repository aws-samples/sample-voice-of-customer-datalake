"""`POST /scrapers` is admin-only and writes the shared
API-credentials secret, so what one save may store is bounded — for an admin too.

The bound-by-bound cases (each refusal's exact message, and the accepted side of
every limit) live in `test_scrapers_handler_mutation.py`. What stays here is the
EDITOR's view of those bounds: the payload the frontend sends for a new scraper
is accepted whole, an edit of a scraper is still allowed when the count is already
at the cap (the cap is on creates), and an edit that SHRINKS a `webscraper_configs`
value already over the byte budget is accepted so an oversized secret can be
repaired. The URL policy is stubbed to "allow" so these exercise the bounds alone
(the policy has its own cases in
`test_scrapers_handler.py::TestSaveScraperValidatesEveryUrl`).

Each case asserts the write too: a refusal after the write would satisfy a
status-code-only check.
"""
import json
from unittest.mock import patch

import pytest

import scrapers_handler
from scrapers_handler import (
    MAX_SCRAPER_BYTES,
    MAX_SCRAPERS,
    MAX_WEBSCRAPER_CONFIGS_BYTES,
    lambda_handler,
)

# What the frontend editor sends for a new scraper (DEFAULT_SCRAPER + a URL).
EDITOR_SCRAPER = {
    'id': 'scraper_1760000000000',
    'name': 'New Scraper',
    'enabled': True,
    'base_url': 'https://reviews.example/product',
    'urls': ['https://reviews.example/a'],
    'frequency_minutes': 1440,
    'extraction_method': 'css',
    'container_selector': '.review',
    'text_selector': '.review-text',
    'title_selector': '',
    'rating_selector': '',
    'date_selector': '',
    'author_selector': '',
    'link_selector': 'a',
    'pagination': {'enabled': False, 'param': 'page', 'max_pages': 5, 'start': 1},
}


@pytest.fixture
def save(api_gateway_event, lambda_context):
    """POST one scraper as an admin over `stored`; returns (status, body, put mock)."""
    def _save(scraper, stored=None):
        with (
            patch.object(scrapers_handler, 'validate_url', return_value=(True, '')),
            patch.object(scrapers_handler, 'put_secret_json') as put,
            patch.object(scrapers_handler, 'secretsmanager') as secrets,
        ):
            secrets.get_secret_value.return_value = {
                'SecretString': json.dumps({'webscraper_configs': json.dumps(stored or [])})
            }
            # A stored id is an update, anything else a create, as the web app sends them (`mode` required, 8.00.00).
            known = {config.get('id') for config in stored or [] if isinstance(config, dict)}
            mode = 'update' if isinstance(scraper, dict) and scraper.get('id') in known else 'create'
            response = lambda_handler(
                api_gateway_event(method='POST', path='/scrapers', body={'scraper': scraper, 'mode': mode}),
                lambda_context,
            )
        return response['statusCode'], json.loads(response['body']), put
    return _save


def test_the_control_the_editor_payload_is_accepted(save):
    status, body, put = save(EDITOR_SCRAPER)
    assert status == 200, body
    assert put.call_count == 1


class TestTheWholeSecretIsBounded:
    def test_the_control_an_edit_at_the_count_is_accepted(self, save):
        stored = [{'id': f's{i}'} for i in range(MAX_SCRAPERS - 1)] + [{'id': EDITOR_SCRAPER['id']}]
        status, body, put = save(EDITOR_SCRAPER, stored)
        assert status == 200, body
        assert put.call_count == 1

    def test_the_control_an_edit_that_shrinks_an_oversized_value_is_accepted(self, save):
        """A value already over budget (saved before the cap) can still be repaired."""
        filler = 'x' * (MAX_SCRAPER_BYTES // 2)
        count = MAX_WEBSCRAPER_CONFIGS_BYTES // len(filler) + 2
        stored = [{'id': f's{i}', 'text_config': filler} for i in range(count)]
        status, body, put = save({'id': 's0'}, stored)
        assert status == 200, body
        assert put.call_count == 1


def _stored_scraper(put) -> dict:
    return json.loads(put.call_args.args[2]['webscraper_configs'])[0]


class TestRadarBrand:
    """`radar_brand` (a Radar brand key, docs/radar.md): kept, dropped when blank, a 400 when malformed."""

    def test_a_radar_brand_is_stored_on_the_scraper(self, save):
        status, body, put = save({**EDITOR_SCRAPER, 'radar_brand': ' initech '})
        assert (status, _stored_scraper(put)['radar_brand']) == (200, 'initech'), body

    def test_a_blank_radar_brand_is_an_ordinary_scraper(self, save):
        _, _, put = save({**EDITOR_SCRAPER, 'radar_brand': ''})
        assert 'radar_brand' not in _stored_scraper(put)

    @pytest.mark.parametrize('bad', ['Initech Corp', 'UPPER', '-dash', 7])
    def test_a_malformed_radar_brand_is_a_400_and_nothing_is_written(self, save, bad):
        status, body, put = save({**EDITOR_SCRAPER, 'radar_brand': bad})
        assert (status, put.call_count) == (400, 0)
        assert 'Radar brand key' in json.dumps(body)


class TestIgnoreRobotsTxt:
    """`ignore_robots_txt` (an admin's opt-out of the site's robots.txt, docs/scrapers.md "robots.txt"): true or
    false is stored as sent, absent stays absent (the ingestor then honours robots.txt), anything else is a 400."""

    @pytest.mark.parametrize('flag', [True, False])
    def test_a_boolean_is_stored_on_the_scraper(self, save, flag):
        status, body, put = save({**EDITOR_SCRAPER, 'ignore_robots_txt': flag})
        assert (status, _stored_scraper(put)['ignore_robots_txt']) == (200, flag), body

    def test_absent_is_not_written_in(self, save):
        _, _, put = save(EDITOR_SCRAPER)
        assert 'ignore_robots_txt' not in _stored_scraper(put)

    @pytest.mark.parametrize('bad', ['true', 1, 0, 'yes', [], {}])
    def test_anything_but_a_boolean_is_a_400_and_nothing_is_written(self, save, bad):
        status, body, put = save({**EDITOR_SCRAPER, 'ignore_robots_txt': bad})
        assert (status, put.call_count) == (400, 0)
        assert 'ignore_robots_txt must be true or false' in json.dumps(body)
