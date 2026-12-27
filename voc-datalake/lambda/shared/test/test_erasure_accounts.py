"""The users API deletes an erased person's accounts for a running erasure job, under its own rules (8.00.00, G120 and
G79; shared/erasure_accounts.py).

voc-retention's ``accounts`` phase asks; only a running erasure by email of the deployment, of that address, stands
behind the request. The app pool's account is deleted as ``DELETE /users`` deletes one (never the last administrator,
the last platform admin or a workspace's last admin), remembered for the address first; the board pool's account of
the address is deleted. The answer names counts and reason codes, never an account.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import erasure_accounts, identity_rows
from shared.digests import sha256_hex
from shared.exceptions import ConflictError
from shared.test.moto_tables import create_pk_sk_table

APP: Final = 'us-east-1_App'
BOARD: Final = 'us-east-1_Board'
ADDRESS: Final = 'rhea@example.com'
JOB: Final = 'er_0123456789ab'
SUB: Final = '00000000-0000-4000-8000-000000000001'


class _Pools:
    """Two user pools' calls, as Cognito answers them (an email alias answers a verified address)."""

    def __init__(self) -> None:
        self.users: dict[str, dict[str, dict[str, str]]] = {APP: {}, BOARD: {}}
        self.groups: dict[str, list[str]] = {}

    def add(self, pool: str, username: str, email: str, *, sub: str = SUB, verified: bool = True,
            groups: tuple[str, ...] = ()) -> None:
        self.users[pool][username] = {'email': email, 'email_verified': str(verified).lower(), 'sub': sub}
        for group in groups:
            self.groups.setdefault(group, []).append(username)

    def admin_get_user(self, *, UserPoolId: str, Username: str) -> dict[str, Any]:
        for name, attributes in self.users[UserPoolId].items():
            alias = attributes['email'] if attributes['email_verified'] == 'true' else None
            if Username in (name, alias):
                return {'Username': name, 'UserAttributes': [{'Name': k, 'Value': v} for k, v in attributes.items()]}
        raise ClientError({'Error': {'Code': 'UserNotFoundException'}}, 'AdminGetUser')

    def admin_list_groups_for_user(self, *, UserPoolId: str, Username: str) -> dict[str, Any]:
        return {'Groups': [{'GroupName': group} for group, names in self.groups.items() if Username in names]}

    def list_users_in_group(self, *, UserPoolId: str, GroupName: str, Limit: int) -> dict[str, Any]:
        return {'Users': [{'Username': name, 'Enabled': True} for name in self.groups.get(GroupName, [])]}

    def admin_delete_user(self, *, UserPoolId: str, Username: str) -> None:
        del self.users[UserPoolId][Username]
        for names in self.groups.values():
            if Username in names:
                names.remove(Username)


@pytest.fixture
def aggregates() -> Any:
    with mock_aws():
        yield create_pk_sk_table('test-aggregates')


def _job(aggregates: Any, **row: Any) -> None:
    aggregates.put_item(Item={'pk': 'JOB#erasure', 'sk': JOB, 'job_id': JOB, 'status': 'running', 'field': 'email',
                              'value_hash': sha256_hex(ADDRESS), **row})


def _handle(pools: _Pools, aggregates: Any, workspaces: Any = None) -> dict[str, Any]:
    event = {erasure_accounts.EVENT_KEY: {'job_id': JOB, 'value': ADDRESS}}
    return erasure_accounts.handle(event, cognito=pools, user_pool=APP, board_pool=BOARD, aggregates=aggregates,
                                   workspaces=workspaces)


def test_the_persons_app_and_board_accounts_are_deleted_and_remembered_first(aggregates):
    pools = _Pools()
    pools.add(APP, 'u-rhea', ADDRESS, groups=('users',))
    pools.add(BOARD, 'b-rhea', ADDRESS)
    pools.add(APP, 'u-kai', 'kai@example.com', sub='00000000-0000-4000-8000-000000000002')
    _job(aggregates)

    answer = _handle(pools, aggregates)

    assert answer == {'status': 'done', 'app_deleted': 1, 'app_refused': 0, 'refusals': [], 'board_deleted': 1}
    assert set(pools.users[APP]) == {'u-kai'}
    assert pools.users[BOARD] == {}
    assert identity_rows.remembered(aggregates, ADDRESS) == [{'sub': SUB, 'username': 'u-rhea'}]
    assert 'u-rhea' not in str(answer)
    assert SUB not in str(answer)


def test_the_last_administrator_is_kept_and_counted(aggregates):
    pools = _Pools()
    pools.add(APP, 'u-rhea', ADDRESS, groups=('admins',))
    _job(aggregates)

    answer = _handle(pools, aggregates)

    assert (answer['app_deleted'], answer['app_refused'], answer['refusals']) == (0, 1, ['last_admin'])
    assert 'u-rhea' in pools.users[APP]


def test_another_administrator_lets_the_account_go(aggregates):
    pools = _Pools()
    pools.add(APP, 'u-rhea', ADDRESS, groups=('admins',))
    pools.add(APP, 'u-kai', 'kai@example.com', sub='00000000-0000-4000-8000-000000000002', groups=('admins',))
    _job(aggregates)

    assert _handle(pools, aggregates)['app_deleted'] == 1


def test_a_workspaces_last_admin_is_kept(aggregates):
    pools = _Pools()
    pools.add(APP, 'u-rhea', ADDRESS)
    _job(aggregates)
    with patch.object(erasure_accounts.workspace_members, 'plan_user_removal', side_effect=ConflictError('last')):
        answer = _handle(pools, aggregates, workspaces=object())
    assert answer['refusals'] == ['last_workspace_admin']
    assert 'u-rhea' in pools.users[APP]


def test_an_unverified_address_names_no_app_account(aggregates):
    pools = _Pools()
    pools.add(APP, 'u-rhea', ADDRESS, verified=False)
    _job(aggregates)

    assert _handle(pools, aggregates)['app_deleted'] == 0
    assert 'u-rhea' in pools.users[APP]


def test_a_remembered_account_whose_email_changed_is_the_persons_too(aggregates):
    pools = _Pools()
    pools.add(APP, 'u-rhea', 'rhea.new@example.com')
    identity_rows.remember(aggregates, ADDRESS, SUB, 'u-rhea')
    _job(aggregates)

    assert _handle(pools, aggregates)['app_deleted'] == 1
    assert pools.users[APP] == {}


@pytest.mark.parametrize('job', [
    None, {'status': 'completed'}, {'source': 'web'}, {'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'},
    {'field': 'author'}, {'value_hash': sha256_hex('kai@example.com')},
])
def test_no_running_job_of_the_address_deletes_nothing(aggregates, job):
    pools = _Pools()
    pools.add(APP, 'u-rhea', ADDRESS)
    pools.add(BOARD, 'b-rhea', ADDRESS)
    if job is not None:
        _job(aggregates, **job)

    assert _handle(pools, aggregates) == {'status': 'refused'}
    assert ('u-rhea' in pools.users[APP], 'b-rhea' in pools.users[BOARD]) == (True, True)


def test_only_its_own_event_is_routed():
    assert erasure_accounts.is_erasure_event({erasure_accounts.EVENT_KEY: {'job_id': JOB}})
    assert not erasure_accounts.is_erasure_event({'httpMethod': 'DELETE', erasure_accounts.EVENT_KEY: {}})
    assert not erasure_accounts.is_erasure_event({'path': '/users'})
