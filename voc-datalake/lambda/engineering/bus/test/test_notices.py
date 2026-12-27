"""(8.00.00) The router tells a run's starter that the run changed, and a Kiro listing's starter that it ended, on
their ``runs`` channel (bus/notices.py).

On a moto table with the run's META: a NEW message tells the person in its ``started_by`` once, with ids and the
message's type only; a redelivery, a dropped message, a run nobody (or an erased person) started, a starter that
cannot be read and a deployment without the Event API tell no one. The starter is read once per run.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from engineering.board.test.table import TABLE, engineering_table
from engineering.bus import notices
from engineering.bus import router as router_module
from engineering.bus.router import Router, handler
from engineering.bus.schema import parse
from engineering.bus.test.messages import AGENT_SOURCE, RUN, message
from engineering.conversation.store import ConversationStore
from engineering.runtime.runs import UNATTRIBUTED
from shared import realtime

STARTER = '11111111-2222-3333-4444-555555555555'
META = {'pk': {'S': f'WS#default#RUN#{RUN}'}, 'sk': {'S': 'META'}}


@pytest.fixture
def client() -> Iterator[Any]:
    with engineering_table(run_id=RUN) as dynamo:
        yield dynamo


@pytest.fixture
def published(monkeypatch: pytest.MonkeyPatch) -> Iterator[MagicMock]:
    """The Event API configured, its publish recorded (it accepts every notice)."""
    monkeypatch.setenv(realtime.HTTP_DNS_ENV, 'abc123.appsync-api.us-east-1.amazonaws.com')
    with patch.object(notices.realtime, 'publish', return_value=True) as publish:
        yield publish


def _started_by(client: Any, starter: str) -> None:
    client.update_item(TableName=TABLE, Key=META, UpdateExpression='SET started_by = :s',
                       ExpressionAttributeValues={':s': {'S': starter}})


def _router(client: Any, starters: notices.RunStarters | None = None) -> Router:
    known = starters or notices.RunStarters(client, TABLE)
    return Router(ConversationStore(client, TABLE), deliver=MagicMock(),
                  notify=lambda sent: notices.run_changed(known, sent))


def _send(router: Router, detail: dict[str, Any], source: str = AGENT_SOURCE) -> str:
    return router.route_event(source, detail, detail_type=str(detail['type'])).status


def _question(**changes: Any) -> dict[str, Any]:
    """An agent's question in the run (a NEW message each call: its own event id)."""
    return message(**changes)


def test_a_new_message_tells_the_runs_starter_ids_and_its_type_only(client, published):
    _started_by(client, STARTER)
    assert _send(_router(client), _question()) == 'routed'
    published.assert_called_once_with('runs', STARTER, {
        'type': 'job', 'job_id': RUN, 'job_type': 'engineering_run', 'status': 'msg.question'})


def test_a_redelivered_message_tells_no_one_again(client, published):
    _started_by(client, STARTER)
    router, detail = _router(client), _question()
    assert [_send(router, detail), _send(router, detail)] == ['routed', 'redelivered']
    assert published.call_count == 1


def test_a_dropped_message_tells_no_one(client, published):
    _started_by(client, STARTER)
    assert _send(_router(client), _question(run_id='run-2')) == 'dropped'
    published.assert_not_called()


@pytest.mark.parametrize('starter', ['', UNATTRIBUTED, 'erased:person'],
                         ids=['nobody', 'unattributed', 'an erased person'])
def test_a_run_no_person_started_tells_no_one(client, published, starter):
    _started_by(client, starter)
    assert _send(_router(client), _question()) == 'routed'
    published.assert_not_called()


def test_a_meta_without_a_starter_tells_no_one(client, published):
    assert _send(_router(client), _question()) == 'routed'
    published.assert_not_called()


def test_the_starter_is_read_once_per_run(client, published):
    _started_by(client, STARTER)
    starters = notices.RunStarters(client, TABLE)
    router = _router(client, starters)
    with patch.object(client, 'get_item', wraps=client.get_item) as reads:
        assert [_send(router, _question()), _send(router, _question())] == ['routed', 'routed']
    assert reads.call_args_list[0].kwargs == {'TableName': TABLE, 'Key': META, 'ProjectionExpression': 'started_by'}
    assert (reads.call_count, published.call_count) == (1, 2)


def test_a_starter_that_cannot_be_read_tells_no_one_and_the_message_is_still_routed(client, published):
    starters = MagicMock(spec=notices.RunStarters)
    starters.of.side_effect = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    assert _send(_router(client, starters), _question()) == 'routed'
    published.assert_not_called()


@pytest.mark.usefixtures('client')
def test_without_the_event_api_nothing_is_read_or_sent(monkeypatch):
    monkeypatch.delenv(realtime.HTTP_DNS_ENV, raising=False)
    starters = MagicMock(spec=notices.RunStarters)
    with patch.object(notices.realtime, 'publish') as publish:
        assert notices.run_changed(starters, parse(_question())) is False
    starters.of.assert_not_called()
    publish.assert_not_called()


def test_the_words_for_no_person_are_the_runtimes():
    assert UNATTRIBUTED in notices.NOT_A_PERSON
    assert (notices.NAMESPACE, notices.ENGINEERING_RUN_JOB_TYPE) == ('runs', 'engineering_run')


# --- (8.00.00) a Kiro models listing's end, handed over by the runtime ---------------------------------------------

LISTING = '01KDK3Q8Z6W9R4T2Y7V5N3M1BC'


def test_the_runtimes_invoke_tells_the_listings_starter_its_outcome(published):
    assert handler(notices.kiro_listing_event(LISTING, STARTER, 'listed'), None) == {'status': 'told'}
    published.assert_called_once_with('runs', STARTER, {
        'type': 'job', 'job_id': LISTING, 'job_type': 'kiro_models', 'status': 'listed'})


@pytest.mark.parametrize(('listing', 'starter', 'outcome'), [
    ('not-a-listing', STARTER, 'listed'),
    (LISTING, STARTER, 'handed_on'),
    (LISTING, '', 'listed'),
    (LISTING, 'erased:person', 'failed'),
], ids=['not-a-ulid', 'not-an-end', 'no-starter', 'no-channel'])
def test_an_end_naming_no_listing_outcome_or_person_tells_no_one(published, listing, starter, outcome):
    assert handler(notices.kiro_listing_event(listing, starter, outcome), None) == {'status': 'not_told'}
    published.assert_not_called()


@pytest.mark.usefixtures('published')
def test_a_listings_end_reads_nothing_and_builds_no_router(monkeypatch):
    monkeypatch.setattr(router_module, '_router', None)
    with patch.object(router_module, '_from_environment', side_effect=AssertionError('no clients for a notice')):
        assert handler(notices.kiro_listing_event(LISTING, STARTER, 'capped'), None) == {'status': 'told'}
