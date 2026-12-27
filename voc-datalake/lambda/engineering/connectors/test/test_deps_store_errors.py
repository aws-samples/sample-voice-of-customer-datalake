"""The dependency cache's S3 store and its hand-on (connectors/deps_store.py) when AWS answers otherwise than "here it
is": a read or stat refused for another reason, or lost, fails the fill; a stored checksum that is not base64 is no
checksum; a conditional write in flight is tried again after a wait, at most WRITE_TRIES times; a hand-on that cannot
be sent fails it."""
from __future__ import annotations

import io
from typing import Any

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from engineering.connectors.cache import CacheFailed
from engineering.connectors.cache_layout import EntryRefused
from engineering.connectors.deps_store import READ_FAILED, WRITE_FAILED, LambdaHandOn, S3DepsStore, deps_event
from engineering.workspace.store import WRITE_BACKOFF_S, WRITE_TRIES

LOST = EndpointConnectionError(endpoint_url='https://s3.example')


def _error(code: str, operation: str = 'PutObject') -> ClientError:
    return ClientError({'Error': {'Code': code, 'Message': code}}, operation)


class _S3:
    """An S3 client answering each call from its queue: an answer, or an error to raise."""

    def __init__(self, **answers: list[Any]) -> None:
        self.answers = answers
        self.calls: list[str] = []

    def _next(self, name: str) -> Any:
        self.calls.append(name)
        answer = self.answers[name].pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def head_object(self, **_request: Any) -> Any:
        return self._next('head_object')

    def get_object(self, **_request: Any) -> Any:
        return self._next('get_object')

    def put_object(self, **_request: Any) -> Any:
        return self._next('put_object')


def _store(s3: _S3, waits: list[float] | None = None) -> S3DepsStore:
    return S3DepsStore(s3, 'bucket', sleep=(waits if waits is not None else []).append)


@pytest.mark.parametrize('failure', [_error('InternalError', 'HeadObject'), LOST])
def test_a_stat_refused_for_another_reason_or_lost_fails(failure: Exception) -> None:
    with pytest.raises(CacheFailed, match=READ_FAILED):
        _store(_S3(head_object=[failure])).stat('k')


def test_a_stat_of_a_missing_key_is_none_and_a_bad_checksum_is_none_of_it() -> None:
    s3 = _S3(head_object=[_error('404', 'HeadObject'), {'ContentLength': 5, 'ChecksumSHA256': 'not base64!'}])
    assert _store(s3).stat('k') is None
    found = _store(s3).stat('k')
    assert found is not None
    assert (found.path, found.size, found.sha256) == ('k', 5, '')


@pytest.mark.parametrize('failure', [_error('InternalError', 'GetObject'), LOST])
def test_a_read_refused_for_another_reason_or_lost_fails(failure: Exception) -> None:
    with pytest.raises(CacheFailed, match=READ_FAILED):
        _store(_S3(get_object=[failure])).read('k', 10)


def test_a_read_of_a_missing_key_is_none_and_one_over_the_limit_is_refused() -> None:
    s3 = _S3(get_object=[_error('NoSuchKey', 'GetObject'), {'Body': io.BytesIO(b'x' * 11)}])
    assert _store(s3).read('k', 10) is None
    with pytest.raises(EntryRefused, match='stashed lock file'):
        _store(s3).read('k', 10)


def test_a_write_in_flight_is_tried_again_after_a_growing_wait() -> None:
    waits: list[float] = []
    s3 = _S3(put_object=[_error('ConditionalRequestConflict'), _error('409'), {}])
    assert _store(s3, waits).put_bytes('k', b'body') is True
    assert waits == [WRITE_BACKOFF_S, WRITE_BACKOFF_S * 2]


def test_a_write_still_in_flight_after_every_try_fails_and_a_taken_key_is_false() -> None:
    waits: list[float] = []
    s3 = _S3(put_object=[_error('409') for _ in range(WRITE_TRIES)])
    with pytest.raises(CacheFailed, match=WRITE_FAILED):
        _store(s3, waits).put_bytes('k', b'body')
    assert len(s3.calls) == WRITE_TRIES
    assert len(waits) == WRITE_TRIES - 1
    assert _store(_S3(put_object=[_error('PreconditionFailed')])).put_bytes('k', b'body') is False


@pytest.mark.parametrize('failure', [_error('AccessDenied'), LOST, OSError('gone')])
def test_any_other_write_error_fails(failure: Exception) -> None:
    with pytest.raises(CacheFailed, match=WRITE_FAILED):
        _store(_S3(put_object=[failure])).put_bytes('k', b'body')


class _Lambda:
    def __init__(self, failure: Exception | None = None) -> None:
        self.failure = failure
        self.sent: list[dict[str, Any]] = []

    def invoke(self, **request: Any) -> None:
        if self.failure is not None:
            raise self.failure
        self.sent.append(request)


def test_a_fill_is_handed_on_asynchronously_and_a_lost_hand_on_fails() -> None:
    client = _Lambda()
    LambdaHandOn(client, 'voc-fill')(deps_event('conn-1', 'ab' * 32, 2, 'npm', 1))
    [sent] = client.sent
    assert (sent['FunctionName'], sent['InvocationType']) == ('voc-fill', 'Event')
    assert b'"hand_overs": 1' in sent['Payload']
    with pytest.raises(CacheFailed, match='handed on'):
        LambdaHandOn(_Lambda(_error('TooManyRequestsException', 'Invoke')), 'voc-fill')({})
