"""The web scraper's robots.txt check (shared/robots_policy.py, RFC 9309).

Each case gives the check a fake read of `/robots.txt` (the `fetch` the ingestor passes is `fetch_public_url`) and a
fresh container cache, and asserts what a page on that site is answered: allowed on a 4xx, disallowed on a 5xx, a
network failure or a URL the URL policy refuses, the rules for the scraper's product token or `*` on a 2xx; and how
often the site is read (once per site within the cache's hour, again after it, the cache bounded).
"""
from collections import OrderedDict
from dataclasses import dataclass, field

import pytest
import requests

from shared import robots_policy
from shared.http_utils import RetryableHTTPError, UnsafeURLError
from shared.robots_policy import (
    CACHE_TTL_SECONDS,
    ROBOTS_MAX_BYTES,
    ROBOTS_TIMEOUT_SECONDS,
    RobotsPolicy,
    product_token,
)

#: The User-Agent the web scraper sends (plugins/webscraper/ingestor/handler.py): its product token is `Mozilla`.
SCRAPER_UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) '
              'Chrome/131.0.0.0 Safari/537.36')
SITE = 'https://shop.example.com'
PAGE = f'{SITE}/reviews?page=2'


@dataclass
class Answer:
    status_code: int
    content: bytes = b''


@dataclass
class Site:
    """A fake `fetch_public_url`: each robots.txt URL's answer (an `Answer`, or the exception it raises), and its
    calls."""

    answers: dict[str, Answer | Exception]
    calls: list[tuple[str, dict]] = field(default_factory=list)

    def fetch(self, url: str, **kwargs: object) -> Answer:
        self.calls.append((url, kwargs))
        answer = self.answers[url]
        if isinstance(answer, Exception):
            raise answer
        return answer

    def reads_of(self, origin: str) -> int:
        return sum(1 for url, _ in self.calls if url == f'{origin}/robots.txt')


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture(autouse=True)
def clock(monkeypatch) -> Clock:
    """A fresh, empty container cache and a clock the test moves."""
    fake = Clock()
    monkeypatch.setattr(robots_policy, '_CACHE', OrderedDict())
    monkeypatch.setattr(robots_policy, '_clock', fake)
    return fake


def policy(site: Site) -> RobotsPolicy:
    return RobotsPolicy(SCRAPER_UA, fetch=site.fetch)


def robots(text: str) -> Answer:
    return Answer(200, text.encode())


class TestProductToken:
    @pytest.mark.parametrize(('user_agent', 'token'), [
        (SCRAPER_UA, 'Mozilla'),
        ('ExampleBot/1.2 (+https://example.com/bot)', 'ExampleBot'),
        ('ExampleBot', 'ExampleBot'),
        ('  ', '*'),
        ('', '*'),
    ])
    def test_the_first_word_before_its_version(self, user_agent, token):
        assert product_token(user_agent) == token


class TestUnavailableAllowsEverything:
    @pytest.mark.parametrize('status', [401, 403, 404, 410])
    def test_a_4xx_allows_every_page(self, status):
        site = Site({f'{SITE}/robots.txt': Answer(status, b'User-agent: *\nDisallow: /\n')})
        assert policy(site).allows(PAGE) is True
        assert policy(site).allows(f'{SITE}/') is True

    def test_the_read_is_the_sites_robots_txt_capped_and_short(self):
        site = Site({f'{SITE}/robots.txt': Answer(404)})
        policy(site).allows(PAGE)
        assert site.calls == [(f'{SITE}/robots.txt', {
            'headers': {'User-Agent': SCRAPER_UA}, 'timeout': ROBOTS_TIMEOUT_SECONDS, 'max_bytes': ROBOTS_MAX_BYTES,
        })]
        assert ROBOTS_MAX_BYTES == 512 * 1024


class TestUnreachableDisallowsEverything:
    @pytest.mark.parametrize('answer', [
        Answer(500), Answer(503), Answer(302),
        RetryableHTTPError('503 Server Error'),
        requests.ConnectionError('refused'),
        requests.Timeout('slow'),
        requests.TooManyRedirects('six hops'),
    ])
    def test_a_5xx_or_a_network_failure_disallows_every_page(self, answer):
        site = Site({f'{SITE}/robots.txt': answer})
        assert policy(site).allows(PAGE) is False

    def test_a_robots_url_the_url_policy_refuses_disallows_every_page(self):
        site = Site({f'{SITE}/robots.txt': UnsafeURLError(f'{SITE}/robots.txt', 'Private address')})
        assert policy(site).allows(PAGE) is False

    def test_an_unreachable_site_is_read_once_per_run_and_again_by_the_next_run(self):
        site = Site({f'{SITE}/robots.txt': requests.ConnectionError('refused')})
        run = policy(site)
        assert (run.allows(PAGE), run.allows(f'{SITE}/other')) == (False, False)
        assert site.reads_of(SITE) == 1
        site.answers[f'{SITE}/robots.txt'] = Answer(404)
        assert policy(site).allows(PAGE) is True
        assert site.reads_of(SITE) == 2

    def test_another_site_of_the_same_run_is_read_on_its_own(self):
        other = 'https://reviews.example.org'
        site = Site({f'{SITE}/robots.txt': Answer(500), f'{other}/robots.txt': Answer(404)})
        run = policy(site)
        assert (run.allows(PAGE), run.allows(f'{other}/reviews')) == (False, True)


class TestParsedRules:
    def test_the_group_of_the_scrapers_token_applies_before_the_wildcard(self):
        site = Site({f'{SITE}/robots.txt': robots(
            'User-agent: Mozilla\nDisallow: /reviews/private\n\nUser-agent: *\nDisallow: /\n')})
        run = policy(site)
        assert run.allows(f'{SITE}/reviews/public') is True
        assert run.allows(f'{SITE}/reviews/private/1') is False

    def test_the_wildcard_group_applies_when_no_group_names_the_scraper(self):
        site = Site({f'{SITE}/robots.txt': robots(
            'User-agent: OtherBot\nDisallow: /\n\nUser-agent: *\nDisallow: /admin\n')})
        run = policy(site)
        assert run.allows(f'{SITE}/reviews') is True
        assert run.allows(f'{SITE}/admin/users') is False

    def test_a_disallowed_path_covers_its_query_strings(self):
        site = Site({f'{SITE}/robots.txt': robots('User-agent: *\nDisallow: /reviews\n')})
        assert policy(site).allows(PAGE) is False

    def test_a_file_with_no_group_for_anyone_allows_every_page(self):
        site = Site({f'{SITE}/robots.txt': robots('<html>not a robots file</html>\nSitemap: /sitemap.xml\n')})
        assert policy(site).allows(PAGE) is True

    def test_the_host_is_matched_without_its_case_or_userinfo(self):
        site = Site({f'{SITE}/robots.txt': robots('User-agent: *\nDisallow: /reviews\n')})
        run = policy(site)
        assert run.allows('https://Shop.Example.com/reviews') is False
        assert run.allows('https://user@shop.example.com/about') is True
        assert site.reads_of(SITE) == 1

    @pytest.mark.parametrize('url', [
        'mailto:someone@example.com', 'not a url', 'ftp://shop.example.com/x', 'https:///x',
    ])
    def test_a_url_that_is_no_web_page_is_left_to_the_url_policy(self, url):
        site = Site({})
        assert policy(site).allows(url) is True
        assert site.calls == []


class TestTheContainerCache:
    def test_one_read_per_site_across_runs_within_the_hour(self, clock):
        site = Site({f'{SITE}/robots.txt': robots('User-agent: *\nDisallow: /admin\n')})
        assert policy(site).allows(PAGE) is True
        clock.now += CACHE_TTL_SECONDS - 1
        assert policy(site).allows(f'{SITE}/admin') is False
        assert site.reads_of(SITE) == 1

    def test_the_site_is_read_again_once_its_hour_is_over(self, clock):
        site = Site({f'{SITE}/robots.txt': robots('User-agent: *\nDisallow: /admin\n')})
        policy(site).allows(PAGE)
        clock.now += CACHE_TTL_SECONDS
        site.answers[f'{SITE}/robots.txt'] = robots('User-agent: *\nDisallow: /reviews\n')
        assert policy(site).allows(PAGE) is False
        assert site.reads_of(SITE) == 2

    def test_an_unavailable_answer_is_kept_too(self):
        site = Site({f'{SITE}/robots.txt': Answer(404)})
        policy(site).allows(PAGE)
        policy(site).allows(PAGE)
        assert site.reads_of(SITE) == 1

    def test_the_cache_keeps_at_most_its_bound_dropping_the_oldest(self, monkeypatch):
        monkeypatch.setattr(robots_policy, 'CACHE_MAX_HOSTS', 2)
        hosts = ['https://a.example.com', 'https://b.example.com', 'https://c.example.com']
        site = Site({f'{host}/robots.txt': Answer(404) for host in hosts})
        run = policy(site)
        for host in hosts:
            run.allows(f'{host}/reviews')
        assert list(robots_policy._CACHE) == hosts[1:]
        run.allows(f'{hosts[0]}/reviews')
        run.allows(f'{hosts[2]}/reviews')
        assert [site.reads_of(host) for host in hosts] == [2, 1, 1]
        assert len(robots_policy._CACHE) == 2
