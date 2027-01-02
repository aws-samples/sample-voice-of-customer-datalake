"""The member picker pages the directory (8.00.00, api/projects.py ``search_member_candidates``).

Each prefix (username, then email) is read a ``ListUsers`` page of 60 at a time with its ``PaginationToken``, at most
three pages, until more than 20 invitable users are found; ``more`` says when more people match than are listed. In a
workspace only its current members are kept, so a member past the directory's first page is found too."""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import MagicMock, call, patch

import pytest

import projects
from shared.ws_repo import WorkspaceScope

POOL = 'us-east-1_testpool'
SCOPE = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')


def _user(sub: str) -> dict:
    return {'Username': sub, 'Enabled': True, 'Attributes': [{'Name': 'sub', 'Value': sub},
                                                            {'Name': 'email', 'Value': f'{sub}@example.com'}]}


def _page(subs: list[str], token: str | None = None) -> dict:
    return {'Users': [_user(sub) for sub in subs], **({'PaginationToken': token} if token else {})}


@pytest.fixture
def cognito(monkeypatch: pytest.MonkeyPatch) -> Iterator[MagicMock]:
    monkeypatch.setenv('USER_POOL_ID', POOL)
    client = MagicMock()
    with patch.object(projects, '_get_cognito_client', return_value=client), \
            patch.object(projects, 'read_project_meta', return_value={'owner_sub': 'owner', 'members': {}}):
        yield client


def test_a_workspace_member_past_the_first_page_is_found(cognito: MagicMock) -> None:
    outsiders = [f'out{i:02d}' for i in range(60)]
    cognito.list_users.side_effect = [_page(outsiders, 't1'), _page(['fay']), _page([])]
    with patch.object(projects, 'workspace_members', side_effect=lambda _ws, subs: {'fay'} & set(subs)):
        result = projects.search_member_candidates('p1', 'fay', workspace=SCOPE)
    assert (result, cognito.list_users.call_args_list[1]) == (
        {'users': [{'sub': 'fay', 'username': 'fay', 'email': 'fay@example.com', 'name': ''}], 'more': False},
        call(UserPoolId=POOL, Limit=60, Filter='username ^= "fay"', PaginationToken='t1'))


def test_the_walk_stops_at_its_bound_and_says_more(cognito: MagicMock) -> None:
    cognito.list_users.side_effect = [_page([], f't{i}') for i in range(6)]
    with patch.object(projects, 'workspace_members', return_value=set()):
        result = projects.search_member_candidates('p1', 'fay', workspace=SCOPE)
    assert (result, cognito.list_users.call_count) == ({'users': [], 'more': True}, 2 * projects.MAX_CANDIDATE_PAGES)


def test_more_than_the_listed_stops_before_the_email_prefix(cognito: MagicMock) -> None:
    cognito.list_users.side_effect = [_page([f'u{i:02d}' for i in range(15)], 't1'),
                                      _page([f'v{i:02d}' for i in range(15)], 't2')]
    result = projects.search_member_candidates('p1', 'use', workspace=None)
    assert (len(result['users']), result['more'], cognito.list_users.call_count) == (20, True, 2)


def test_a_user_seen_under_both_prefixes_is_judged_once(cognito: MagicMock) -> None:
    cognito.list_users.side_effect = [_page(['fay']), _page(['fay', 'owner'])]
    with patch.object(projects, 'workspace_members', side_effect=lambda _ws, subs: set(subs)) as members:
        result = projects.search_member_candidates('p1', 'fay', workspace=SCOPE)
    assert ([user['sub'] for user in result['users']], members.call_count) == (['fay'], 1)
