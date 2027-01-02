"""The run's issue on a fine-grained connection (8.00.00, G256, the owner's decision): the understander's comment and
triage labels are made with the token, through the broker only, behind the same go as the push and the pull request
(the dial and the token owner's own go, the token unexpired); refused before that go and for an issue that is not the
run's; the token travels only on the issue's comment or labels write, and the look for the run's comment takes only
the token's own login's."""
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import replace

import pytest

from engineering.connectors import handler
from engineering.connectors.broker import (
    HUMAN_DRIVEN_REFUSAL,
    Broker,
    FineGrainedRefused,
    NotPermitted,
    issue_marker,
    issue_write_key,
    token_comment,
)
from engineering.connectors.fine_grained import CANNOT_WRITE_ISSUE, token_request_allowed
from engineering.connectors.github import TokenCannotWrite
from engineering.connectors.gitlab import GitLabHost
from engineering.connectors.hosts import (
    FINE_GRAINED,
    WRITE_DONE,
    WRITE_REFUSED,
    WRITE_UNKNOWN,
    NoConnection,
    WriteClaim,
)
from engineering.connectors.identity import POST_COMMENT, Caller
from engineering.connectors.router import HostRouter
from engineering.connectors.test.app_keys import credential
from engineering.connectors.test.fakes import RUN, FakeWrites
from engineering.connectors.test.gitlab_fakes import FakeGitLab
from engineering.connectors.test.gitlab_fakes import credential as gitlab_credential
from engineering.connectors.test.test_broker_fine_grained import (
    OTHER,
    PAT,
    STORED,
    FakeTokens,
    assert_token_use_kept,
    authorizations,
    fine_grained_broker,
    fine_grained_host,
)
from engineering.connectors.test.test_github import REPO, TOKENS, FakeGitHub, answer
from engineering.connectors.write_policy import WriteRefused

UNDERSTANDER = Caller('understander', RUN, 1)
#: The run's own issue (``fakes.RUN``'s record), and another one of the repository.
ISSUE = 42
NOT_ITS_ISSUE = 43
COMMENT = f'{REPO}/issues/{ISSUE}/comments'
LABELS = f'{REPO}/issues/{ISSUE}/labels'
TRIAGE = ('voc-triage/bug', 'voc-severity/s2')


def issue_api() -> FakeGitHub:
    return (FakeGitHub().on('POST', COMMENT, answer(201, {'html_url': 'https://h/i/42#c1'}))
            .on('POST', LABELS, answer(200, [{'name': label} for label in TRIAGE])))


def writes_sent(api: FakeGitHub) -> list[tuple[str, str]]:
    return [(s.method, s.path) for s in api.sent if s.method != 'GET' and s.path != TOKENS]


def comment(broker: Broker, number: int) -> str:
    return broker.post_comment(UNDERSTANDER, 'issue', number, 'Triage: bug, s2.')


def label(broker: Broker, number: int) -> tuple[str, ...]:
    return broker.label_issue(UNDERSTANDER, number, TRIAGE)


#: The understander's two writes on an issue, each asked with the issue's number.
IssueWrite = Callable[[Broker, int], object]
ISSUE_WRITES: list[IssueWrite] = [comment, label]


# --- after the go: the token's write, and nothing else ---------------------------------------------------------------


def test_the_issue_comment_is_the_token_s_after_its_owner_s_go_and_says_whose_token_posted_it() -> None:
    api = issue_api()
    claims = FakeWrites()
    assert comment(fine_grained_broker(api, writes=claims), ISSUE) == 'https://h/i/42#c1'
    assert {key for key, by in authorizations(api).items() if by == 'pat'} == {('POST', COMMENT)}
    assert writes_sent(api) == [('POST', COMMENT)]
    body = next(s.body for s in api.sent if (s.method, s.path) == ('POST', COMMENT))['body']
    assert body == f"{token_comment('Triage: bug, s2.', 'casey-dev')}\n\n{issue_marker(RUN)}"
    assert "_Posted with casey-dev's fine-grained token, after casey-dev's own go on the run._" in body
    assert_token_use_kept(claims, claims.claims[(RUN, issue_write_key(ISSUE, POST_COMMENT))])
    assert [(operation, target['number']) for _, operation, _, target in claims.audits] == [(POST_COMMENT, ISSUE)]


def test_the_triage_labels_are_the_token_s_after_its_owner_s_go_added_and_none_removed() -> None:
    api = issue_api()
    assert label(fine_grained_broker(api), ISSUE) == TRIAGE
    assert {key for key, by in authorizations(api).items() if by == 'pat'} == {('POST', LABELS)}
    assert writes_sent(api) == [('POST', LABELS)]
    assert next(s.body for s in api.sent if (s.method, s.path) == ('POST', LABELS)) == {'labels': list(TRIAGE)}


# --- before the go, and outside the run's issue: refused, nothing written --------------------------------------------


@pytest.mark.parametrize('write', ISSUE_WRITES, ids=['comment', 'labels'])
@pytest.mark.parametrize('mode', ['ai_driven', 'ai_assisted'])
@pytest.mark.parametrize('by', ['', OTHER], ids=['no-go', 'someone-else-s-go'])
def test_an_issue_write_waits_for_the_token_owner_s_own_go_in_every_way_of_working(
        write: IssueWrite, mode: str, by: str) -> None:
    api = issue_api()
    claims = FakeWrites()
    with pytest.raises(FineGrainedRefused) as caught:
        write(fine_grained_broker(api, by=by, mode=mode, writes=claims), ISSUE)
    assert (caught.value.code, 'casey-dev' in caught.value.reason) == ('token_owner_go', True)
    assert writes_sent(api) == []
    # (refused before any claim: the same write goes once the owner gives the go)
    assert claims.claims == {}
    answered = handler._refusal(caught.value)
    assert (answered['statusCode'], json.loads(answered['body'])['code']) == (409, 'token_owner_go')
    write(fine_grained_broker(api, mode=mode, writes=claims), ISSUE)
    assert len(writes_sent(api)) == 1


@pytest.mark.parametrize('write', ISSUE_WRITES, ids=['comment', 'labels'])
@pytest.mark.parametrize('mode', ['human_driven', '', 'something_else'])
def test_human_driven_or_nothing_stored_writes_nothing_on_the_issue_even_with_the_owner_s_go(
        write: IssueWrite, mode: str) -> None:
    api = issue_api()
    with pytest.raises(WriteRefused) as caught:
        write(fine_grained_broker(api, mode=mode), ISSUE)
    assert caught.value.reason == HUMAN_DRIVEN_REFUSAL
    assert writes_sent(api) == []


@pytest.mark.parametrize('write', ISSUE_WRITES, ids=['comment', 'labels'])
def test_an_issue_that_is_not_the_run_s_is_refused_with_the_owner_s_go_before_the_token_is_read(
        write: IssueWrite) -> None:
    api = issue_api().on('POST', f'{REPO}/issues/{NOT_ITS_ISSUE}/comments', answer(201, {'html_url': 'u'}))
    tokens = FakeTokens()
    with pytest.raises(NotPermitted):
        write(fine_grained_broker(api, tokens=tokens), NOT_ITS_ISSUE)
    assert (writes_sent(api), tokens.asked) == ([], [])


@pytest.mark.parametrize('write', ISSUE_WRITES, ids=['comment', 'labels'])
@pytest.mark.parametrize('expires', ['2026-11-20', '2026-10-01', 'not-a-day'])
def test_an_expired_token_writes_nothing_on_the_issue(write: IssueWrite, expires: str) -> None:
    api = issue_api()
    with pytest.raises(FineGrainedRefused) as caught:
        write(fine_grained_broker(api, tokens=FakeTokens(replace(STORED, expires_at=expires))), ISSUE)
    assert caught.value.code == 'token_expired'
    assert writes_sent(api) == []


@pytest.mark.parametrize('write', ISSUE_WRITES, ids=['comment', 'labels'])
def test_a_token_not_stored_or_no_token_reader_writes_nothing_on_the_issue(write: IssueWrite) -> None:
    with pytest.raises(FineGrainedRefused) as caught:
        write(fine_grained_broker(issue_api(), tokens=FakeTokens(None)), ISSUE)
    assert caught.value.code == 'token_not_set'
    with pytest.raises(NoConnection):
        write(fine_grained_broker(issue_api(), wired=False), ISSUE)


@pytest.mark.parametrize(('write', 'path'), [(comment, COMMENT), (label, LABELS)], ids=['comment', 'labels'])
def test_a_token_without_issues_write_is_refused_by_github_saying_it_needs_issues_write(
        write: IssueWrite, path: str) -> None:
    api = issue_api().on('POST', path, answer(403, {}))
    claims = FakeWrites()
    with pytest.raises(TokenCannotWrite) as caught:
        write(fine_grained_broker(api, writes=claims), ISSUE)
    assert (caught.value.code, caught.value.reason) == ('token_cannot_write', CANNOT_WRITE_ISSUE)
    assert [claim.state for claim in claims.claims.values()] == [WRITE_REFUSED]


# --- what the token still never does ---------------------------------------------------------------------------------


def test_a_pull_request_comment_and_the_upstream_pull_request_stay_out_of_the_token_s_scope() -> None:
    api = FakeGitHub()
    broker = fine_grained_broker(api)
    for attempt in (lambda: broker.post_comment(Caller('pr-reviewer', RUN, 2), 'pull_request', 7, 'Looks good'),
                    lambda: broker.open_upstream_pr(Caller('pr-author', RUN, 4), 'voc-agent/fix')):
        with pytest.raises(FineGrainedRefused) as caught:
            attempt()
        assert caught.value.code == 'token_scope'
    assert writes_sent(api) == []


@pytest.mark.parametrize(('method', 'path', 'allowed'), [
    ('POST', f'{REPO}/issues/42/comments', True),
    ('POST', f'{REPO}/issues/42/labels', True),
    ('PUT', f'{REPO}/issues/42/labels', False),        # (replacing the issue's labels)
    ('PATCH', f'{REPO}/issues/42', False),             # (the issue itself: title, state)
    ('PATCH', f'{REPO}/issues/comments/1', False),     # (someone's comment edited)
    ('POST', f'{REPO}/issues/0/comments', False),
    ('POST', f'{REPO}/issues/42/assignees', False),
    ('POST', f'{REPO}/issues/42/comments?x=1', False),
    ('POST', '/repos/other-org/x/issues/42/comments', False),
])
def test_the_token_s_pin_takes_an_issue_s_comment_and_labels_added_alone(method: str, path: str,
                                                                         allowed: bool) -> None:
    assert token_request_allowed('example-org/refund-service', method, path) is allowed


# --- the look for the run's comment: the token's own login's alone ---------------------------------------------------

MARKER = issue_marker(RUN)
BY_TOKEN = {'user': {'login': 'Casey-Dev', 'type': 'User'}}


@pytest.mark.parametrize(('found', 'url'), [
    ({**BY_TOKEN, 'body': f'Triage\n\n{MARKER}'}, 'https://h/i/42#c3'),
    ({**BY_TOKEN, 'body': f'Quoting {MARKER} here.'}, None),   # (the marker inside, not at the end)
    ({'user': {'login': 'someone', 'type': 'User'}, 'body': f'Triage\n\n{MARKER}'}, None),
    ({**BY_TOKEN, 'performed_via_github_app': {'id': 1, 'slug': 'x'}, 'body': f'Triage\n\n{MARKER}'}, None),
    ({'user': {'login': 'casey-dev', 'type': 'Bot'}, 'body': f'Triage\n\n{MARKER}'}, None),
], ids=['the-token-s', 'inside', 'another-person', 'through-an-app', 'a-bot'])
def test_the_look_for_the_run_s_comment_takes_only_the_token_login_s_own(found: dict[str, object],
                                                                          url: str | None) -> None:
    api = FakeGitHub().on('GET', f'{COMMENT}?per_page=100&page=1',
                          answer(200, [{**found, 'html_url': 'https://h/i/42#c3'}]))
    assert fine_grained_host(api).issue_comment_by('c', ISSUE, MARKER, 'casey-dev') == url


def test_a_comment_whose_call_never_answered_is_found_on_the_host_and_never_posted_twice() -> None:
    api = issue_api().on('GET', f'{COMMENT}?per_page=100&page=1',
                         answer(200, [{**BY_TOKEN, 'body': f'Triage\n\n{MARKER}', 'html_url': 'https://h/i/42#c3'}]))
    claims = FakeWrites()
    key = (RUN, issue_write_key(ISSUE, POST_COMMENT))
    claims.claims[key] = WriteClaim(WRITE_UNKNOWN, at=claims.now - 3600)
    assert comment(fine_grained_broker(api, writes=claims), ISSUE) == 'https://h/i/42#c3'
    assert writes_sent(api) == []
    assert claims.claims[key].state == WRITE_DONE


def test_the_router_hands_the_token_s_issue_writes_to_github_and_refuses_them_on_a_gitlab_credential() -> None:
    stored = {'gh': replace(credential(), kind=FINE_GRAINED), 'gl': gitlab_credential()}
    api = issue_api()
    router = HostRouter(stored.__getitem__, fine_grained_host(api), GitLabHost(lambda _c: gitlab_credential(),
                                                                                FakeGitLab()))
    assert router.post_issue_comment_as('gh', ISSUE, 'Hi', PAT) == 'https://h/i/42#c1'
    assert router.label_issue_as('gh', ISSUE, TRIAGE, PAT) == TRIAGE
    assert {key for key, by in authorizations(api).items() if by == 'pat'} == {('POST', COMMENT), ('POST', LABELS)}
    for write in (lambda: router.post_issue_comment_as('gl', ISSUE, 'Hi', PAT),
                  lambda: router.label_issue_as('gl', ISSUE, TRIAGE, PAT),
                  lambda: router.issue_comment_by('gl', ISSUE, MARKER, 'casey-dev')):
        with pytest.raises(NoConnection):
            write()
