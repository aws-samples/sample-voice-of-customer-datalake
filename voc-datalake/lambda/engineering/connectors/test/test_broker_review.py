"""(8.00.00) The pull request a review run reviews, at the broker: the review roles comment on it alone, its number
read from the run's record (META's ``review``, ``RunRecord.pull_request_number``), never from an agent's argument;
its changed files are read for the run's own number; and the start reads it (its state, head and base) with ``head``.
Every other write is as it was."""
from __future__ import annotations

import json
from typing import Any

import pytest

from engineering.connectors import handler
from engineering.connectors.broker import NO_REVIEW, REVIEW_ROLES, Broker, NotPermitted, permitted
from engineering.connectors.hosts import InvalidTarget, PullRequestState
from engineering.connectors.identity import POST_COMMENT, Caller
from engineering.connectors.test.fakes import (
    ACCOUNT,
    BASE,
    HEAD,
    PATTERN,
    REPOSITORY,
    RUN,
    FakeHost,
    FakeRuns,
    connector,
    record,
    role_arn,
    url_event,
)
from engineering.connectors.test.test_broker_head import ARGS, START, START_FUNCTION, START_ROLE_NAME, start_arn


def caller(role: str) -> Caller:
    return Caller(role=role, run_id=RUN, agent_index=2)


def broker(host: FakeHost, **run: Any) -> Broker:
    """The broker on a run that reviews pull request 7 (``record()``'s), with ``run``'s changes."""
    return Broker(connector(host=host, runs=FakeRuns({RUN: record(**run)})))


def test_the_review_roles_are_the_pr_reviewer_alone():
    assert frozenset({'pr-reviewer'}) == REVIEW_ROLES
    assert permitted('pr-reviewer', POST_COMMENT)
    assert permitted('understander', POST_COMMENT)


def test_the_pr_reviewer_comments_on_the_pull_request_the_runs_record_names_with_no_number_of_its_own():
    host = FakeHost()
    url = broker(host).post_comment(caller('pr-reviewer'), 'pull_request', None, 'Two blocking findings.')
    assert url == 'https://code.example.com/pull_request/7#comment-1'
    # (the record's number, never the agent's: it named none)
    assert host.calls == [('post_comment', 'conn-1', 'pull_request', 7, 'Two blocking findings.')]


@pytest.mark.parametrize('number', [8, 42, 1])
def test_a_pull_request_the_agent_names_that_is_not_the_runs_is_refused(number: int):
    host = FakeHost()
    with pytest.raises(NotPermitted, match="An agent comments only on its own run's pull request"):
        broker(host).post_comment(caller('pr-reviewer'), 'pull_request', number, 'Looks right.')
    assert host.writes() == []


def test_a_run_that_reviews_no_pull_request_takes_no_comment_on_one():
    host = FakeHost()
    with pytest.raises(NotPermitted, match="its own run's pull request"):
        broker(host, pull_request_number=None).post_comment(caller('pr-reviewer'), 'pull_request', None, 'b')
    assert host.writes() == []


@pytest.mark.parametrize('role', ['understander', 'committer', 'pr-author', 'mapper'])
def test_no_role_but_a_review_role_comments_on_the_pull_request(role: str):
    host = FakeHost()
    with pytest.raises(NotPermitted):
        broker(host).post_comment(caller(role), 'pull_request', 7, 'Approve it.')
    assert host.writes() == []


def test_the_understanders_comment_on_its_issue_is_as_it_was():
    host = FakeHost()
    broker(host).post_comment(caller('understander'), 'issue', 42, 'A bug in src/refund.py:42.')
    assert [call[:4] for call in host.calls] == [('post_comment', 'conn-1', 'issue', 42)]
    with pytest.raises(NotPermitted):
        broker(FakeHost()).post_comment(caller('understander'), 'issue', None, 'b')


def test_the_reviewed_pull_requests_files_are_read_for_the_runs_own_number():
    host = FakeHost()
    page = broker(host).read(caller('pr-reviewer'), 'pull_request_files', '.', '2')
    assert page.content == 'pull_request_files:7'
    assert host.calls == [('read', 'conn-1', 'pull_request_files', '7', '2')]


@pytest.mark.parametrize(('target', 'run', 'said'), [
    ('8', {}, 'the target is "."'),                       # (a number of the agent's own is never read)
    ('.', {'pull_request_number': None}, NO_REVIEW),      # (a run started on no pull request)
])
def test_a_files_read_of_another_pull_request_or_of_none_is_refused(target: str, run: dict[str, Any],
                                                                     said: str) -> None:
    host = FakeHost()
    with pytest.raises(InvalidTarget) as caught:
        broker(host, **run).read(caller('coordinator'), 'pull_request_files', target, None)
    assert said in str(caught.value)
    assert host.calls == []


def _handled(role: str, args: dict[str, object], host: FakeHost) -> tuple[int, Any]:
    event = url_event(role_arn(role), {'operation': 'post_comment', 'args': args})
    response = handler.handle(event, PATTERN, ACCOUNT, broker(host))
    return response['statusCode'], json.loads(response['body'])


def test_the_broker_function_takes_a_pull_request_comment_with_no_number():
    host = FakeHost()
    status, body = _handled('pr-reviewer', {'on': 'pull_request', 'body': 'One nit.'}, host)
    assert (status, body) == (200, {'result': {'url': 'https://code.example.com/pull_request/7#comment-1'}})
    assert _handled('pr-reviewer', {'on': 'pull_request', 'number': 0, 'body': 'b'}, FakeHost())[0] == 400
    assert _handled('understander', {'on': 'pull_request', 'body': 'b'}, FakeHost())[0] == 403


def _head(args: dict[str, object], host: FakeHost) -> tuple[int, Any]:
    response = handler.handle(url_event(start_arn(), {'operation': 'head', 'args': args}), PATTERN, ACCOUNT,
                              Broker(connector(host=host)), start=(START_ROLE_NAME, START_FUNCTION))
    return response['statusCode'], json.loads(response['body'])


def test_the_start_reads_the_pull_request_it_reviews_with_its_head():
    host = FakeHost()
    assert _head({**ARGS, 'pull_request': 7}, host) == (200, {'result': {
        'commit': BASE, 'issue': None,
        'pull_request': {'number': 7, 'state': 'open', 'head_commit': HEAD, 'base': 'main'}}})
    assert _head({**ARGS, 'pull_request': 8}, host)[1]['result']['pull_request']['state'] == 'merged'
    assert _head({**ARGS, 'pull_request': 99}, host)[1]['result']['pull_request'] is None
    # Reads only.
    assert host.writes() == []
    assert ('pull_request_state', 'conn-1', 7) in host.calls
    for bad in (0, '7', True):
        assert _head({**ARGS, 'pull_request': bad}, FakeHost())[0] == 400


def test_the_head_answer_is_as_it_was_when_no_pull_request_is_asked_about():
    found = Broker(connector()).head(START, 'conn-1', REPOSITORY, 'main')
    assert found == {'commit': BASE, 'issue': None}
    asked = Broker(connector()).head(START, 'conn-1', REPOSITORY, 'main', pull_request=7)
    assert asked['pull_request'] == PullRequestState('open', HEAD, 'main').view(7)
