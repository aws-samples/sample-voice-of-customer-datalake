"""Who a brief is built for (identity.py): re-checked in Cognito on every build.

A gone, disabled or mismatched account gets no brief; the reader's admin standing comes from their current
groups and their curator standing also from the memory-reviewer flag; a directory fault is
``DirectoryUnavailable`` (the queue retries), and a missing user pool is one too.
"""
from __future__ import annotations

from typing import Any

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from briefing import identity
from briefing.identity import DirectoryUnavailable, lookup_reader
from briefing.todos import Reader

POOL = 'us-east-1_examplepool'


def _attributes(**values: str) -> list[dict[str, str]]:
    return [{'Name': name, 'Value': value} for name, value in values.items()]


def _not_found(operation: str) -> ClientError:
    return ClientError({'Error': {'Code': 'UserNotFoundException', 'Message': 'User does not exist.'}}, operation)


class FakeDirectory:
    """The two Cognito calls identity.py makes, answered from fixed data; each call is recorded."""

    def __init__(self, user: dict | None = None, groups: tuple[str, ...] = (), *,
                 get_error: Exception | None = None, groups_gone: bool = False) -> None:
        self.user = user
        self.groups = groups
        self.get_error = get_error
        self.groups_gone = groups_gone
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def admin_get_user(self, **kwargs: Any) -> dict:
        self.calls.append(('admin_get_user', kwargs))
        if self.get_error is not None:
            raise self.get_error
        if self.user is None:
            raise _not_found('AdminGetUser')
        return self.user

    def admin_list_groups_for_user(self, **kwargs: Any) -> dict:
        self.calls.append(('admin_list_groups_for_user', kwargs))
        if self.groups_gone:
            raise _not_found('AdminListGroupsForUser')
        # One malformed entry beside the real ones: identity.py reads only dict entries.
        return {'Groups': [*({'GroupName': name} for name in self.groups), 'not a group']}


class FlagsTable:
    """The aggregates table's ``USERFLAGS#{sub}`` row, as user_flags.py reads it."""

    def __init__(self, memory_reviewers: tuple[str, ...] = ()) -> None:
        self.memory_reviewers = memory_reviewers

    def get_item(self, **kwargs: Any) -> dict:
        sub = kwargs['Key']['pk'].removeprefix('USERFLAGS#')
        return {'Item': {'memory_reviewer': True}} if sub in self.memory_reviewers else {}


def _user(sub: str = 'sub-dana', enabled: bool = True, **names: str) -> dict:
    return {'Username': 'dana', 'Enabled': enabled, 'UserAttributes': [*_attributes(sub=sub, **names), 'junk']}


@pytest.fixture
def directory(monkeypatch):
    """Installs a FakeDirectory as the module's Cognito client, with the user pool configured."""
    monkeypatch.setenv('USER_POOL_ID', POOL)

    def install(fake: FakeDirectory) -> FakeDirectory:
        monkeypatch.setitem(identity._client, 'cognito', fake)
        return fake

    return install


@pytest.mark.parametrize(('username', 'sub'), [('', 'sub-dana'), ('dana', '')])
def test_a_request_without_a_username_or_sub_reads_nobody(directory, username, sub):
    fake = directory(FakeDirectory(_user()))
    assert lookup_reader(username, sub, FlagsTable()) is None
    assert fake.calls == []


def test_an_admin_reads_as_admin_and_curator(directory):
    fake = directory(FakeDirectory(_user(name='Dana Example', given_name='Dana'), groups=('admins', 'users')))
    reader = lookup_reader('dana', 'sub-dana', FlagsTable())
    assert reader == Reader(sub='sub-dana', username='dana', name='Dana Example', is_admin=True, is_curator=True)
    assert fake.calls == [
        ('admin_get_user', {'UserPoolId': POOL, 'Username': 'dana'}),
        ('admin_list_groups_for_user', {'UserPoolId': POOL, 'Username': 'dana', 'Limit': 60}),
    ]


def test_a_memory_reviewer_who_is_not_admin_curates_under_their_given_name(directory):
    directory(FakeDirectory(_user(given_name='Dana'), groups=('users',)))
    reader = lookup_reader('dana', 'sub-dana', FlagsTable(memory_reviewers=('sub-dana',)))
    assert reader == Reader(sub='sub-dana', username='dana', name='Dana', is_admin=False, is_curator=True)


def test_a_plain_user_without_a_name_reads_unnamed_and_restricted(directory):
    directory(FakeDirectory(_user(), groups=('users',)))
    reader = lookup_reader('dana', 'sub-dana', FlagsTable(memory_reviewers=('sub-someone-else',)))
    assert reader == Reader(sub='sub-dana', username='dana', name='', is_admin=False, is_curator=False)


def test_groups_gone_between_the_two_calls_read_as_no_groups(directory):
    directory(FakeDirectory(_user(name='Dana'), groups=('admins',), groups_gone=True))
    reader = lookup_reader('dana', 'sub-dana', FlagsTable())
    assert reader == Reader(sub='sub-dana', username='dana', name='Dana', is_admin=False, is_curator=False)


@pytest.mark.parametrize('user', [
    pytest.param(None, id='deleted account'),
    pytest.param(_user(enabled=False), id='disabled account'),
    pytest.param({'Username': 'dana', 'UserAttributes': _attributes(sub='sub-dana')}, id='no Enabled flag'),
    pytest.param(_user(sub='sub-another-person'), id='username now names someone else'),
])
def test_an_account_that_is_not_the_readers_gets_no_brief(directory, user):
    fake = directory(FakeDirectory(user))
    assert lookup_reader('dana', 'sub-dana', FlagsTable()) is None
    assert [operation for operation, _ in fake.calls] == ['admin_get_user']


@pytest.mark.parametrize('error', [
    pytest.param(ClientError({'Error': {'Code': 'TooManyRequestsException', 'Message': 'Rate exceeded'}}, 'AdminGetUser'),
                 id='a refusal other than not found'),
    pytest.param(EndpointConnectionError(endpoint_url='https://cognito-idp.us-east-1.amazonaws.com/'), id='no connection'),
])
def test_a_directory_fault_is_retried_as_directory_unavailable(directory, error):
    directory(FakeDirectory(_user(), get_error=error))
    with pytest.raises(DirectoryUnavailable, match=r'^admin_get_user$') as raised:
        lookup_reader('dana', 'sub-dana', FlagsTable())
    assert raised.value.__cause__ is error


def test_no_user_pool_configured_is_directory_unavailable(directory, monkeypatch):
    fake = directory(FakeDirectory(_user()))
    monkeypatch.delenv('USER_POOL_ID')
    with pytest.raises(DirectoryUnavailable, match='USER_POOL_ID is not configured'):
        lookup_reader('dana', 'sub-dana', FlagsTable())
    assert fake.calls == []


def test_the_cognito_client_is_made_once_and_reused(monkeypatch):
    made: list[str] = []
    fake = FakeDirectory(_user(name='Dana'))

    def client(service: str) -> FakeDirectory:
        made.append(service)
        return fake

    monkeypatch.setenv('USER_POOL_ID', POOL)
    monkeypatch.setattr(identity, '_client', {})
    monkeypatch.setattr(identity.boto3, 'client', client)
    lookup_reader('dana', 'sub-dana', FlagsTable())
    lookup_reader('dana', 'sub-dana', FlagsTable())
    assert made == ['cognito-idp']
    assert len(fake.calls) == 4
