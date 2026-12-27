"""(8.00.00) The pull request a review run reviews, on the hosts: its state for the start (open, closed or merged, its
head commit and base branch) and its changed files a page at a time for a ``pr_files/<n>`` shard
(``outputs.PULL_REQUEST_FILES_PAGE`` files, each diff cut at ``outputs.MAX_FILE_PATCH``), read only, with a pull
requests read token on GitHub; the broker's handler and the harness's client take the new read kind."""
from __future__ import annotations

import json

import pytest

from engineering.connectors import handler as connector_handler
from engineering.connectors.gitlab import merge_request_file
from engineering.connectors.hosts import InvalidTarget, PullRequestState, pull_request_state_of
from engineering.connectors.test.gitlab_fakes import FakeGitLab, P
from engineering.connectors.test.gitlab_fakes import client as gitlab_client
from engineering.connectors.test.scripted_hosts import answer
from engineering.connectors.test.test_github import API_HOST, REPO, FakeGitHub, client
from engineering.runtime.harness.broker_client import READ_KINDS
from engineering.runtime.outputs import MAX_FILE_PATCH, PULL_REQUEST_FILES_PAGE

HEAD = '3f786850e387550fdab836ed7e6dc881de23001b'
GITHUB_FILES = f'{REPO}/pulls/7/files?per_page=10&page={{page}}'
GITLAB_DIFFS = f'{P}/merge_requests/7/diffs?per_page=10&page={{page}}'


def test_the_broker_and_the_harness_read_the_pull_request_files_kind():
    assert 'pull_request_files' in connector_handler._READ_KINDS
    assert 'pull_request_files' in READ_KINDS
    assert (PULL_REQUEST_FILES_PAGE, MAX_FILE_PATCH) == (10, 12_000)


def _github_file(path: str, patch: str = '@@ -1 +1 @@\n-a\n+b') -> dict[str, object]:
    return {'sha': 'f' * 40, 'filename': path, 'status': 'modified', 'additions': 1, 'deletions': 1, 'changes': 2,
            'blob_url': f'https://github.com/example-org/refund-service/blob/{HEAD}/{path}', 'patch': patch}


def test_github_reads_a_page_of_a_pull_requests_changed_files_with_a_pull_requests_read_token() -> None:
    link = (f'<https://{API_HOST}/repositories/1/pulls/7/files?page=3>; rel="next", '
            f'<https://{API_HOST}/repositories/1/pulls/7/files?page=4>; rel="last"')
    renamed = {**_github_file('src/new.py'), 'status': 'renamed', 'previous_filename': 'src/old.py'}
    api = FakeGitHub().on('GET', GITHUB_FILES.format(page=2),
                          answer(200, [renamed, _github_file('src/big.py', 'x' * (MAX_FILE_PATCH + 5))],
                                 {'link': link}))
    page = client(api).read('c', 'pull_request_files', '7', '2')
    content = json.loads(page.content)
    assert (content['pull_request'], content['page'], content['last_page'], page.next_cursor) == (7, 2, 4, '3')
    first, second = content['files']
    # (the path, the earlier path, the status, the counts and the diff: nothing else of GitHub's answer)
    assert first == {'path': 'src/new.py', 'previous_path': 'src/old.py', 'status': 'renamed', 'additions': 1,
                     'deletions': 1, 'patch': '@@ -1 +1 @@\n-a\n+b', 'patch_cut': False}
    assert (len(second['patch']), second['patch_cut'], second['previous_path']) == (MAX_FILE_PATCH, True, None)
    assert api.scopes() == [{'repositories': ['refund-service'], 'permissions': {'pull_requests': 'read'}}]
    assert [method for method, _path in api.calls()] == ['GET']


@pytest.mark.parametrize(('target', 'cursor'), [('.', None), ('src', None), ('7', 'page-2'), ('7', '0')])
def test_a_files_read_names_a_pull_requests_number_and_a_cursor_only_a_page_number(target: str,
                                                                                    cursor: str | None) -> None:
    # (the broker puts the run's own number there: an agent's "." becomes it, connectors/broker.py)
    api = FakeGitHub()
    with pytest.raises(InvalidTarget):
        client(api).read('c', 'pull_request_files', target, cursor)
    assert api.calls() == []


@pytest.mark.parametrize(('answered', 'expected'), [
    ({'state': 'open', 'merged_at': None, 'head': {'sha': HEAD}, 'base': {'ref': 'main'}},
     PullRequestState('open', HEAD, 'main')),
    ({'state': 'closed', 'merged_at': '2026-11-02T00:00:00Z', 'head': {'sha': HEAD}, 'base': {'ref': 'main'}},
     PullRequestState('merged', HEAD, 'main')),
    ({'state': 'closed', 'merged_at': None, 'head': {'sha': HEAD}, 'base': {'ref': 'main'}},
     PullRequestState('closed', HEAD, 'main')),
    ({'state': 'open', 'head': {'sha': 'not-a-sha'}, 'base': {'ref': 'main'}}, None),   # (off its shape: none)
])
def test_github_reads_a_pull_requests_state_head_and_base(answered: dict[str, object],
                                                          expected: PullRequestState | None) -> None:
    api = FakeGitHub().on('GET', f'{REPO}/pulls/7', answer(200, answered))
    assert client(api).pull_request_state('c', 7) == expected
    assert api.scopes() == [{'repositories': ['refund-service'], 'permissions': {'pull_requests': 'read'}}]


def test_github_answers_no_pull_request_for_a_number_it_has_none_of() -> None:
    api = FakeGitHub().on('GET', f'{REPO}/pulls/42', answer(404, {'message': 'Not Found'}))
    assert client(api).pull_request_state('c', 42) is None


def test_gitlab_reads_a_page_of_a_merge_requests_diffs_named_as_githubs_are() -> None:
    diffs = [{'old_path': 'src/a.py', 'new_path': 'src/a.py', 'diff': '@@ -1 +1 @@', 'new_file': False,
              'renamed_file': False, 'deleted_file': False},
             {'old_path': 'src/old.py', 'new_path': 'src/new.py', 'diff': '', 'new_file': False,
              'renamed_file': True, 'deleted_file': False},
             {'old_path': 'src/gone.py', 'new_path': 'src/gone.py', 'diff': '', 'new_file': False,
              'renamed_file': False, 'deleted_file': True}]
    api = FakeGitLab().on('GET', GITLAB_DIFFS.format(page=1),
                          answer(200, diffs, {'x-next-page': '', 'x-total-pages': '1'}))
    page = gitlab_client(api).read('conn-1', 'pull_request_files', '7', None)
    content = json.loads(page.content)
    assert (content['pull_request'], content['page'], content['last_page'], page.next_cursor) == (7, 1, 1, None)
    assert [(f['path'], f['previous_path'], f['status']) for f in content['files']] == [
        ('src/a.py', None, 'modified'), ('src/new.py', 'src/old.py', 'renamed'), ('src/gone.py', None, 'removed')]
    assert merge_request_file({'new_path': 'n.py', 'new_file': True})['status'] == 'added'
    assert [sent.method for sent in api.sent] == ['GET']


@pytest.mark.parametrize(('state', 'expected'), [
    ('opened', 'open'), ('merged', 'merged'), ('closed', 'closed'), ('locked', 'closed')])
def test_gitlab_reads_a_merge_requests_state_head_and_target_branch(state: str, expected: str) -> None:
    api = FakeGitLab().on('GET', f'{P}/merge_requests/7',
                          answer(200, {'iid': 7, 'state': state, 'sha': HEAD, 'target_branch': 'main'}))
    assert gitlab_client(api).pull_request_state('conn-1', 7) == PullRequestState(expected, HEAD, 'main')


def test_gitlab_answers_no_merge_request_for_a_number_it_has_none_of() -> None:
    api = FakeGitLab().on('GET', f'{P}/merge_requests/42', answer(404, {'message': '404 Not found'}))
    assert gitlab_client(api).pull_request_state('conn-1', 42) is None


@pytest.mark.parametrize(('state', 'head', 'base'), [
    ('draft', HEAD, 'main'), ('open', 'abc', 'main'), ('open', HEAD, ''), ('open', None, 'main'), (None, HEAD, 'main')])
def test_an_answer_off_its_shape_is_no_pull_request(state: object, head: object, base: object) -> None:
    assert pull_request_state_of(state, head, base) is None
