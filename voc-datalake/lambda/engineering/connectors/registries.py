"""The dependency caches' one way to the public package registries (docs/autonomous-engineering.md, "The dependency
caches").

The filler (``deps_fill.py``) downloads each artifact a lock file names by its URL, and reads the little metadata an
offline install needs (PyPI's file list of a pinned version, crates.io's index lines). Every URL is checked here
before any connection is made: https only, on port 443, with no user name, no fragment, and a host on
``REGISTRY_HOSTS`` (the public registries, never one a repository or a deployment names). No redirect is followed
(an answer other than 200 is a refusal or a passing failure, never a hop to another host), the default certificate
checks hold, nothing is decompressed, and an answer is read to its caller's limit and deadline at most. The function
runs outside any VPC, on Lambda's own internet access: no NAT, no endpoint, nothing that costs while idle. Tests
inject a fake (``Fetcher``).
"""
from __future__ import annotations

import hashlib
import http.client
import ssl
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import BinaryIO, Final, NoReturn, Protocol
from urllib.parse import urlsplit

from engineering.connectors.cache_layout import EntryRefused

#: The public registries, and only their hosts the filler needs: npm's (its tarballs), PyPI's (its JSON API, its
#: files), crates.io's (its sparse index, its crate files), the Go module proxy and Maven Central. Only the first three
#: are reached today: the lock files the gate packs install from (``deps_layout.LOCKFILE_KINDS``) are npm's, pip's and
#: Cargo's. Go has no gate pack, and Maven and Gradle resolve in the sandbox through the dependency step's proxy (no
#: lock file of theirs pins every artifact's hash), so no lock file names the last two yet.
REGISTRY_HOSTS: Final = frozenset({
    'registry.npmjs.org',
    'pypi.org', 'files.pythonhosted.org',
    'index.crates.io', 'static.crates.io',
    'proxy.golang.org',
    'repo1.maven.org', 'repo.maven.apache.org',
})
#: One read of an answer (bytes).
CHUNK_BYTES: Final = 1024 * 1024
#: A connection's own timeout (seconds): a registry that stops answering for this long is a passing failure.
SOCKET_TIMEOUT_SECONDS: Final = 30.0
USER_AGENT: Final = 'voc-engineering-cache (dependency cache filler)'
#: The answers a later try may pass: a timeout, a rate limit, the registry's own failure.
PASSING_STATUSES: Final = frozenset({408, 429, 500, 502, 503, 504})


class RegistryBusy(RuntimeError):
    """A registry that could not be reached, timed out or asked to wait: a later try may pass."""


class DeadlinePassed(RuntimeError):
    """The fill's deadline came while an answer was still being read: the download is handed on, not failed."""


@dataclass(frozen=True)
class Digests:
    """A downloaded answer's size and its sha256 and sha512 (lower-case hex)."""

    size: int
    sha256: str
    sha512: str


class Fetcher(Protocol):
    def download(self, url: str, sink: BinaryIO, *, limit: int, deadline: float) -> Digests:
        """``url``'s answer written to ``sink``: ``EntryRefused`` past ``limit`` bytes or for an answer a later try
        would meet again, ``RegistryBusy`` for one it may not, ``DeadlinePassed`` once ``deadline`` (epoch seconds)
        is past."""
        ...


def check_url(url: str) -> tuple[str, str]:
    """``url``'s host and its path (with its query) when it is an https URL on a registry of ``REGISTRY_HOSTS``,
    else ``EntryRefused`` (no connection is made)."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise EntryRefused('an artifact\'s URL does not read as a URL') from None
    host = (parts.hostname or '').lower()
    if parts.scheme != 'https' or parts.username is not None or parts.password is not None or parts.fragment \
            or port not in (None, 443) or host not in REGISTRY_HOSTS or not parts.path.startswith('/'):
        raise EntryRefused(f'an artifact\'s URL is not https on a public registry the cache allows ({host or "none"})')
    if any(ord(character) < 33 or ord(character) == 127 for character in url):
        raise EntryRefused('an artifact\'s URL holds a space or a control character')
    return host, f'{parts.path}?{parts.query}' if parts.query else parts.path


class HttpsFetcher:
    """``Fetcher`` over ``http.client``: one connection per answer, to the URL's host only, its certificate checked."""

    def __init__(self, connect: Callable[..., http.client.HTTPSConnection] = http.client.HTTPSConnection,
                 clock: Callable[[], float] = time.time) -> None:
        self._connect = connect
        self._clock = clock

    def download(self, url: str, sink: BinaryIO, *, limit: int, deadline: float) -> Digests:
        host, path = check_url(url)
        if self._clock() >= deadline:
            raise DeadlinePassed(url)
        connection = self._connect(host, timeout=SOCKET_TIMEOUT_SECONDS, context=ssl.create_default_context())
        try:
            connection.request('GET', path, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
            answer = connection.getresponse()
            if answer.status != 200:
                _refuse(answer.status, host)
            digests = _read(answer, sink, limit, deadline, self._clock)
        except (OSError, http.client.HTTPException):
            raise RegistryBusy(f'{host} could not be reached, or stopped answering') from None
        finally:
            connection.close()
        return digests


def _refuse(status: int, host: str) -> NoReturn:
    if status in PASSING_STATUSES:
        raise RegistryBusy(f'{host} answered {status}: try again later')
    # (a redirect included: none is followed, so an artifact the registry moved is not one the cache takes)
    raise EntryRefused(f'{host} answered {status} for an artifact the lock file names')


def _read(answer: http.client.HTTPResponse, sink: BinaryIO, limit: int, deadline: float,
          clock: Callable[[], float]) -> Digests:
    sha256, sha512, size = hashlib.sha256(), hashlib.sha512(), 0
    while chunk := answer.read(CHUNK_BYTES):
        size += len(chunk)
        if size > limit:
            raise EntryRefused(f'an artifact is over the dependency cache\'s cap of {limit // (1024 * 1024)} MB')
        if clock() >= deadline:
            raise DeadlinePassed('the fill\'s deadline came during a download')
        sha256.update(chunk)
        sha512.update(chunk)
        sink.write(chunk)
    return Digests(size, sha256.hexdigest(), sha512.hexdigest())
