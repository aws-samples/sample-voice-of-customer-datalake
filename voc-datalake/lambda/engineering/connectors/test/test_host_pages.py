"""(8.00.00, G248) A map's page shards on the hosts: the history and the pull requests a page at a time, read only.

A ``history/<n>`` shard is page ``n`` of the history (``outputs.HISTORY_PAGE_COMMITS`` commits), a ``pr_pages/<n>``
shard page ``n`` of the pull requests (``outputs.PULL_REQUEST_PAGE``, every state, oldest first), each naming its last
page when the host says it, with a pull requests read token on GitHub; the broker's handler and the harness's client
take the new read kind."""
from __future__ import annotations

import json

import pytest

from engineering.connectors import handler as connector_handler
from engineering.connectors.hosts import InvalidTarget
from engineering.connectors.test.gitlab_fakes import FakeGitLab, P
from engineering.connectors.test.gitlab_fakes import client as gitlab_client
from engineering.connectors.test.test_github import API_HOST, REPO, FakeGitHub, answer, client
from engineering.connectors.transport import MAX_PULL_REQUEST_BODY, last_page
from engineering.knowledge.shards import Budget
from engineering.runtime.harness.broker_client import READ_KINDS
from engineering.runtime.outputs import HISTORY_PAGE_COMMITS, PULL_REQUEST_PAGE

MERGE = 'm' * 40
GITHUB_PULLS = f'{REPO}/pulls?state=all&sort=created&direction=asc&per_page=20&page={{page}}'
GITLAB_MERGE_REQUESTS = f'{P}/merge_requests?state=all&order_by=created_at&sort=asc&per_page=20&page={{page}}'


def test_the_pages_are_the_knowledge_maps_windows():
    # (the shard budget's history window and pull request page: one size for the map and the broker's read)
    assert (HISTORY_PAGE_COMMITS, PULL_REQUEST_PAGE) == (Budget().history_window, Budget().pr_page) == (50, 20)


def test_the_broker_and_the_harness_read_the_pull_requests_kind():
    assert 'pull_requests' in connector_handler._READ_KINDS
    assert 'pull_requests' in READ_KINDS


@pytest.mark.parametrize(('page', 'next_cursor', 'stated', 'expected'), [
    ('3', '4', '9', 9),      # (the host says the last page)
    ('9', None, None, 9),    # (no next page: this one is the last)
    ('3', '4', None, None),  # (more follow and the host does not say how many)
    ('3', '4', 'x', None),   # (a stated last page that is no page number is not taken)
])
def test_the_last_page_is_the_hosts_word_or_this_one_at_the_end(page: str, next_cursor: str | None,
                                                                  stated: str | None, expected: int | None) -> None:
    assert last_page(page, next_cursor, stated) == expected


def _pull(number: int, body: str = 'Adds retries.') -> dict[str, object]:
    return {'number': number, 'title': f'Change {number}', 'state': 'closed', 'draft': False,
            'user': {'login': 'reviewer-a', 'email': 'casey@mail-host.net'}, 'created_at': '2026-11-01T00:00:00Z',
            'merged_at': '2026-11-02T00:00:00Z', 'merge_commit_sha': MERGE,
            'html_url': f'https://github.com/example-org/refund-service/pull/{number}', 'body': body}


def test_github_reads_a_page_of_pull_requests_oldest_first_with_a_pull_requests_read_token() -> None:
    link = (f'<https://{API_HOST}/repositories/1/pulls?page=3>; rel="next", '
            f'<https://{API_HOST}/repositories/1/pulls?page=7>; rel="last"')
    api = FakeGitHub().on('GET', GITHUB_PULLS.format(page=2),
                          answer(200, [_pull(21), _pull(22, 'x' * (MAX_PULL_REQUEST_BODY + 5))], {'link': link}))
    page = client(api).read('c', 'pull_requests', '.', '2')
    content = json.loads(page.content)
    assert (content['page'], content['last_page'], page.next_cursor) == (2, 7, '3')
    first, second = content['pull_requests']
    assert first == {'number': 21, 'title': 'Change 21', 'state': 'closed', 'draft': False, 'author': 'reviewer-a',
                     'created_at': '2026-11-01T00:00:00Z', 'merged_at': '2026-11-02T00:00:00Z',
                     'merge_commit_sha': MERGE, 'url': 'https://github.com/example-org/refund-service/pull/21',
                     'body': 'Adds retries.', 'body_cut': False}
    assert (len(second['body']), second['body_cut']) == (MAX_PULL_REQUEST_BODY, True)
    assert 'casey@' not in page.content   # (no author's address is handed to an agent)
    # Read only: a token for reading pull requests, nothing else.
    assert api.scopes() == [{'repositories': ['refund-service'], 'permissions': {'pull_requests': 'read'}}]
    assert [method for method, _path in api.calls()] == ['GET']


def test_github_names_this_page_the_last_when_no_next_page_follows() -> None:
    api = FakeGitHub().on('GET', GITHUB_PULLS.format(page=1), answer(200, []))
    content = json.loads(client(api).read('c', 'pull_requests', '.', None).content)
    assert content == {'pull_requests': [], 'page': 1, 'last_page': 1}


@pytest.mark.parametrize(('target', 'cursor'), [('src', None), ('42', None), ('.', 'page-2'), ('.', '0')])
def test_the_pull_requests_are_the_whole_repositorys_and_a_cursor_only_a_page_number(target: str,
                                                                                      cursor: str | None) -> None:
    api = FakeGitHub()
    with pytest.raises(InvalidTarget):
        client(api).read('c', 'pull_requests', target, cursor)
    assert api.calls() == []


def test_gitlab_reads_a_page_of_merge_requests_with_its_total_pages() -> None:
    merge_request = {'iid': 5, 'title': 'Retry the refund', 'state': 'merged', 'draft': False,
                     'author': {'username': 'reviewer-b'}, 'created_at': '2026-11-01T00:00:00Z',
                     'merged_at': '2026-11-03T00:00:00Z', 'merge_commit_sha': MERGE,
                     'web_url': 'https://gitlab.com/example-org/payments/refund-service/-/merge_requests/5',
                     'description': 'Retries twice.'}
    api = FakeGitLab().on('GET', GITLAB_MERGE_REQUESTS.format(page=1),
                          answer(200, [merge_request], {'x-next-page': '2', 'x-total-pages': '4'}))
    page = gitlab_client(api).read('conn-1', 'pull_requests', '.', None)
    content = json.loads(page.content)
    assert (content['page'], content['last_page'], page.next_cursor) == (1, 4, '2')
    assert content['pull_requests'] == [{
        'number': 5, 'title': 'Retry the refund', 'state': 'merged', 'draft': False, 'author': 'reviewer-b',
        'created_at': '2026-11-01T00:00:00Z', 'merged_at': '2026-11-03T00:00:00Z', 'merge_commit_sha': MERGE,
        'url': 'https://gitlab.com/example-org/payments/refund-service/-/merge_requests/5', 'body': 'Retries twice.',
        'body_cut': False}]
    assert [sent.method for sent in api.sent] == ['GET']


def test_gitlab_history_names_its_last_page_from_its_total_pages() -> None:
    api = FakeGitLab().on('GET', f'{P}/repository/commits?per_page=50&page=3',
                          answer(200, [], {'x-total-pages': '3'}))
    content = json.loads(gitlab_client(api).read('conn-1', 'history', '.', '3').content)
    assert content == {'commits': [], 'page': 3, 'last_page': 3}
