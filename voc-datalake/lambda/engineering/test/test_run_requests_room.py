"""The run requests' caps and duplicate check hold under concurrency and past the newest listed (8.00.00 review,
engineering-02; engineering/run_requests.py ``create``): every waiting request of the last day is counted, before the
write and again after it, and a request that a concurrent one made a duplicate or put past a cap withdraws itself."""
from __future__ import annotations

import itertools
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import boto3
import pytest
from moto import mock_aws

from engineering import run_requests
from engineering.bus.publish import change_event_id
from engineering.run_requests import (
    DECLINED,
    MAX_LISTED,
    MAX_PENDING_PER_TOKEN,
    WITHDRAWN_BY,
    NewRequest,
    RequestError,
    RunRequests,
)
from shared.status_words import PENDING

TABLE = 'voc-engineering-test'
NOW = datetime(2026, 12, 1, 9, tzinfo=UTC)
#: The store's clock: each request is asked a second after the one before (its ULID sorts after it).
CLOCK: list[datetime] = [NOW]


@pytest.fixture
def requests() -> Iterator[RunRequests]:
    with mock_aws():
        client = boto3.client('dynamodb', region_name='us-east-1')
        client.create_table(TableName=TABLE, BillingMode='PAY_PER_REQUEST',
                            AttributeDefinitions=[{'AttributeName': 'pk', 'AttributeType': 'S'},
                                                  {'AttributeName': 'sk', 'AttributeType': 'S'}],
                            KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'},
                                       {'AttributeName': 'sk', 'KeyType': 'RANGE'}])
        CLOCK[:] = [NOW]
        yield RunRequests(client, TABLE, now=lambda: CLOCK[0])


_ISSUES = itertools.count(1)


def _wanted(requests: RunRequests, via: str = 'mcp:tok-1', issue: int | None = None) -> NewRequest:
    """A request whose id is a ULID of the store's own clock, as the Agents API mints one (``new_run_id``)."""
    number = next(_ISSUES)
    CLOCK[0] += timedelta(seconds=1)
    return NewRequest(request_id=change_event_id(requests.now(), str(number)), agent_id='ag_1',
                      agent_name='Bug fixer', via=via, requested_for='user-1', issue=number if issue is None else issue)


def _as_if_concurrent(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each create's read before its write sees none of the others (they were asked at the same moment); its read
    after the write is the store's own."""
    read = RunRequests._waiting
    calls = itertools.count()

    def waiting(self: RunRequests) -> list[dict[str, Any]]:
        return [] if next(calls) % 2 == 0 else read(self)
    monkeypatch.setattr(RunRequests, '_waiting', waiting)


def test_two_concurrent_asks_of_the_same_run_now_leave_one_waiting(
        requests: RunRequests, monkeypatch: pytest.MonkeyPatch) -> None:
    first = requests.create(_wanted(requests, issue=7))
    _as_if_concurrent(monkeypatch)
    second = _wanted(requests, issue=7)
    with pytest.raises(RequestError, match='already asked'):
        requests.create(second)
    withdrawn = requests.get(second.request_id)
    assert withdrawn is not None
    assert (withdrawn['status'], withdrawn['decided_by']) == (DECLINED, WITHDRAWN_BY)
    assert 'already asked' in (withdrawn['outcome'] or '')
    assert [row['request_id'] for row in requests.listed() if row['status'] == PENDING] == [first['request_id']]


def test_concurrent_asks_of_one_token_never_pass_its_cap(requests: RunRequests,
                                                         monkeypatch: pytest.MonkeyPatch) -> None:
    for _ in range(MAX_PENDING_PER_TOKEN):
        requests.create(_wanted(requests))
    _as_if_concurrent(monkeypatch)
    with pytest.raises(RequestError, match='this token already has'):
        requests.create(_wanted(requests))
    assert sum(row['status'] == PENDING for row in requests.listed()) == MAX_PENDING_PER_TOKEN


def test_the_caps_count_waiting_requests_past_the_newest_listed(requests: RunRequests) -> None:
    first = requests.create(_wanted(requests, issue=1))
    # (MAX_LISTED requests of other tokens asked since, all decided: the first is no longer among the newest listed)
    for n in range(MAX_LISTED):
        made = requests.create(_wanted(requests, via=f'mcp:tok-{n + 2}'))
        requests.decide(made['request_id'], 'decline', 'admin-1')
    assert first['request_id'] not in {row['request_id'] for row in requests.listed()}
    with pytest.raises(RequestError, match='already asked'):
        requests.create(_wanted(requests, issue=1))


def test_a_request_older_than_the_window_is_not_counted(requests: RunRequests) -> None:
    requests.create(_wanted(requests, issue=3))
    CLOCK[0] += timedelta(hours=run_requests.EXPIRES_HOURS, minutes=1)
    assert requests.create(_wanted(requests, issue=3))['status'] == PENDING
