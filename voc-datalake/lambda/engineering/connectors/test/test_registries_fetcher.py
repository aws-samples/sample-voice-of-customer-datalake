"""The dependency caches' registry fetcher (connectors/registries.py ``HttpsFetcher``), over a fake connection: one
GET to the URL's own host with its certificate checked, the answer's size and digests, and every other answer named:
a non-200 a refusal or a passing failure, a lost connection a passing failure, past the cap a refusal, past the
fill's deadline a hand-on (before connecting, or while reading)."""
from __future__ import annotations

import hashlib
import http.client
import io
import ssl
from collections.abc import Callable
from typing import Any, cast

import pytest

from engineering.connectors.cache_layout import EntryRefused
from engineering.connectors.registries import (
    SOCKET_TIMEOUT_SECONDS,
    USER_AGENT,
    DeadlinePassed,
    HttpsFetcher,
    RegistryBusy,
)

URL = 'https://registry.npmjs.org/left-pad/-/left-pad-1.3.0.tgz?x=1'
BODY = b'tarball bytes'


class _Answer:
    def __init__(self, status: int, body: bytes) -> None:
        self.status = status
        self._body = io.BytesIO(body)

    def read(self, size: int) -> bytes:
        return self._body.read(size)


class _Connection:
    def __init__(self, answer: _Answer | None = None, failure: Exception | None = None) -> None:
        self.answer, self.failure = answer, failure
        self.opened: tuple[str, dict[str, Any]] | None = None
        self.requests: list[tuple[str, str, dict[str, str]]] = []
        self.closed = False

    def __call__(self, host: str, **options: Any) -> _Connection:
        self.opened = (host, options)
        return self

    def request(self, method: str, path: str, headers: dict[str, str]) -> None:
        if self.failure is not None:
            raise self.failure
        self.requests.append((method, path, headers))

    def getresponse(self) -> _Answer:
        assert self.answer is not None
        return self.answer

    def close(self) -> None:
        self.closed = True


def _download(connection: _Connection, *, url: str = URL, limit: int = 1024, clock: Any = None,
              sink: io.BytesIO | None = None) -> Any:
    fetcher = HttpsFetcher(connect=cast('Callable[..., http.client.HTTPSConnection]', connection),
                           clock=clock or (lambda: 0.0))
    return fetcher.download(url, sink if sink is not None else io.BytesIO(), limit=limit, deadline=100.0)


def test_an_answer_is_read_whole_from_the_urls_own_host_with_its_digests() -> None:
    connection = _Connection(_Answer(200, BODY))
    sink = io.BytesIO()
    digests = _download(connection, sink=sink)
    assert sink.getvalue() == BODY
    assert (digests.size, digests.sha256, digests.sha512) == (
        len(BODY), hashlib.sha256(BODY).hexdigest(), hashlib.sha512(BODY).hexdigest())
    assert connection.opened is not None
    host, options = connection.opened
    assert (host, options['timeout']) == ('registry.npmjs.org', SOCKET_TIMEOUT_SECONDS)
    assert isinstance(options['context'], ssl.SSLContext)
    assert connection.requests == [('GET', '/left-pad/-/left-pad-1.3.0.tgz?x=1',
                                    {'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})]
    assert connection.closed


@pytest.mark.parametrize(('status', 'raised'), [(503, RegistryBusy), (429, RegistryBusy), (302, EntryRefused),
                                                (404, EntryRefused)])
def test_an_answer_other_than_200_is_a_passing_failure_or_a_refusal(status: int, raised: type[Exception]) -> None:
    connection = _Connection(_Answer(status, b''))
    with pytest.raises(raised, match=str(status)):
        _download(connection)
    assert connection.closed


@pytest.mark.parametrize('failure', [OSError('reset'), http.client.RemoteDisconnected('gone')])
def test_a_lost_connection_is_a_passing_failure(failure: Exception) -> None:
    connection = _Connection(failure=failure)
    with pytest.raises(RegistryBusy, match='could not be reached'):
        _download(connection)
    assert connection.closed


def test_an_answer_past_the_cap_is_refused() -> None:
    with pytest.raises(EntryRefused, match='over the dependency cache'):
        _download(_Connection(_Answer(200, BODY)), limit=len(BODY) - 1)


def test_past_the_deadline_nothing_connects_and_a_read_under_way_is_handed_on() -> None:
    connection = _Connection(_Answer(200, BODY))
    with pytest.raises(DeadlinePassed):
        _download(connection, clock=lambda: 100.0)
    assert connection.opened is None
    times = iter((0.0, 100.0))
    with pytest.raises(DeadlinePassed, match='during a download'):
        _download(_Connection(_Answer(200, BODY)), clock=lambda: next(times))


@pytest.mark.parametrize('url', ['http://registry.npmjs.org/a.tgz', 'https://evil.example/a.tgz',
                                 'https://user@registry.npmjs.org/a.tgz', 'https://registry.npmjs.org:8443/a.tgz',
                                 'https://registry.npmjs.org/a.tgz#x', 'https://registry.npmjs.org:bad/a.tgz',
                                 'https://registry.npmjs.org/a b.tgz'])
def test_a_url_off_the_public_registries_is_refused_before_any_connection(url: str) -> None:
    connection = _Connection(_Answer(200, BODY))
    with pytest.raises(EntryRefused):
        _download(connection, url=url)
    assert connection.opened is None
