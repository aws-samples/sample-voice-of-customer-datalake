"""
robots.txt for the web scraper (RFC 9309): read before every page it fetches (plugins/webscraper/ingestor/handler.py).

For each page the scraper asks ``RobotsPolicy.allows(url)``. The page's site (its scheme and host) has its
``/robots.txt`` read once, through the same outbound URL policy as every scraper fetch (``fetch_public_url``: the URL
and each redirect hop checked by shared/url_policy.py, at most five redirects, the socket pinned to a vetted address),
at most ``ROBOTS_MAX_BYTES`` of it and with a short timeout. Its answer decides, as RFC 9309 section 2.3.1 says:

* a 2xx: the file is parsed (``urllib.robotparser``) and its rules for the scraper's product token (the first word of
  the ``User-Agent`` header it sends) apply, else those of ``*``, else everything is allowed;
* a 4xx ("unavailable", a 404 among them): everything is allowed;
* a 5xx, a 429, a network failure, a timeout, too many redirects, or a robots.txt URL the URL policy refuses
  ("unreachable"): everything on that site is disallowed for the rest of the run (this ``RobotsPolicy``), and asked
  again by the next run.

The parsed and the unavailable answers are kept per site inside the Lambda container (``_CACHE``) for
``CACHE_TTL_SECONDS``, at most ``CACHE_MAX_HOSTS`` sites (the oldest dropped first), so a run of many pages reads a
site's robots.txt once and the runs after it within the hour read it from memory.

A scraper an admin marks ``ignore_robots_txt`` (a site they own or may scrape regardless) never asks: the ingestor's
own check (docs/scrapers.md "robots.txt").
"""

import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final, Protocol
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests

from shared.http_utils import UnsafeURLError, fetch_public_url
from shared.logging import logger

#: The most of a robots.txt that is read (RFC 9309 asks a crawler to parse at least 500 KiB).
ROBOTS_MAX_BYTES: Final = 512 * 1024
#: Seconds per attempt of the robots.txt read (``fetch_public_url`` tries 3 times on a timeout or a 5xx).
ROBOTS_TIMEOUT_SECONDS: Final = 5
#: How long a site's robots.txt answer is kept in the container.
CACHE_TTL_SECONDS: Final = 3600
#: How many sites' answers the container keeps at most.
CACHE_MAX_HOSTS: Final = 256
#: The most skipped page URLs one run row lists (its count says how many there were).
MAX_LISTED_SKIPS: Final = 50
#: The group a robots.txt names for every crawler.
WILDCARD_AGENT: Final = '*'

#: The cache's clock (bound here, so a test that replaces ``time`` elsewhere keeps it).
_clock = time.monotonic


class RobotsResponse(Protocol):
    """What the robots.txt read needs of an answer (a ``requests.Response``)."""

    @property
    def status_code(self) -> int: ...

    @property
    def content(self) -> bytes: ...


#: The read of one URL: ``fetch_public_url``'s signature (url, then ``headers``, ``timeout``, ``max_bytes``).
Fetch = Callable[..., RobotsResponse]


@dataclass(frozen=True)
class _Cached:
    rules: RobotFileParser
    expires_at: float


#: A site's origin (``https://host[:port]``) -> its rules, oldest first (per container).
_CACHE: OrderedDict[str, _Cached] = OrderedDict()


def product_token(user_agent: str) -> str:
    """The product token of a ``User-Agent`` value (RFC 9309 2.2.1: what a robots.txt group names): its first word
    before any ``/``; ``*`` for an empty value."""
    words = user_agent.strip().split('/', 1)[0].split()
    return words[0] if words else WILDCARD_AGENT


def _origin(url: str) -> str | None:
    """The scheme and host (with its port) of a web page *url*, lower-cased, without any userinfo; None for anything
    that is not an http(s) URL with a host."""
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    host = parts.netloc.rpartition('@')[2].lower()
    if scheme not in ('http', 'https') or not host:
        return None
    return f'{scheme}://{host}'


def _allow_all() -> RobotFileParser:
    """Rules that allow every path: an empty robots.txt, as RFC 9309 reads one."""
    rules = RobotFileParser()
    rules.parse([])
    return rules


def _parsed(body: bytes) -> RobotFileParser:
    rules = RobotFileParser()
    rules.parse(body.decode('utf-8', errors='replace').splitlines())
    return rules


def _rules_for(status: int, body: bytes) -> RobotFileParser | None:
    """The rules an answer gives: parsed for a 2xx, allow-all for a 4xx, None (unreachable) for anything else."""
    if 200 <= status < 300:
        return _parsed(body)
    if 400 <= status < 500:
        return _allow_all()
    return None


def _cached(origin: str) -> RobotFileParser | None:
    entry = _CACHE.get(origin)
    if entry is None:
        return None
    if entry.expires_at > _clock():
        return entry.rules
    del _CACHE[origin]
    return None


def _remember(origin: str, rules: RobotFileParser) -> None:
    _CACHE[origin] = _Cached(rules, _clock() + CACHE_TTL_SECONDS)
    _CACHE.move_to_end(origin)
    while len(_CACHE) > CACHE_MAX_HOSTS:
        _CACHE.popitem(last=False)


class RobotsPolicy:
    """One scraper run's robots.txt check for one user agent (the module docstring has the rules)."""

    def __init__(self, user_agent: str, fetch: Fetch = fetch_public_url) -> None:
        self._user_agent = user_agent
        self._token = product_token(user_agent)
        self._fetch = fetch
        #: The sites whose robots.txt this run could not read: every page on them is disallowed until the run ends.
        self._unreachable: set[str] = set()

    def allows(self, url: str) -> bool:
        """Whether the page *url* may be fetched by this run. A URL that is not an http(s) page is allowed here: the
        URL policy refuses it when it is fetched, with its own reason in the run's errors."""
        origin = _origin(url)
        if origin is None:
            return True
        if origin in self._unreachable:
            return False
        rules = _cached(origin)
        if rules is None:
            rules = self._read(origin)
        if rules is None:
            self._unreachable.add(origin)
            return False
        return rules.can_fetch(self._token, url)

    def _read(self, origin: str) -> RobotFileParser | None:
        """The site's rules, read and remembered; None when its robots.txt is unreachable (nothing remembered)."""
        robots_url = f'{origin}/robots.txt'
        try:
            response = self._fetch(robots_url, headers={'User-Agent': self._user_agent},
                                   timeout=ROBOTS_TIMEOUT_SECONDS, max_bytes=ROBOTS_MAX_BYTES)
        except UnsafeURLError as e:
            logger.warning(f'robots.txt of {origin} refused by the URL policy ({e.reason}): its pages are skipped')
            return None
        except requests.RequestException as e:
            logger.warning(f'robots.txt of {origin} unreachable ({type(e).__name__}): its pages are skipped')
            return None
        rules = _rules_for(response.status_code, response.content)
        if rules is None:
            logger.warning(f'robots.txt of {origin} answered {response.status_code}: its pages are skipped')
            return None
        _remember(origin, rules)
        return rules
