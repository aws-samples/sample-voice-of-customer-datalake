"""``scripts/ops/board_legacy_accounts.py``: the board accounts confirmed before the deployment took 5.45.00.

Against a stub of the Cognito client (moto sets every account's creation date to now, so it cannot hold an old
account): a dry run lists only the CONFIRMED accounts created before the cutoff, oldest first, by username, and
calls no write; ``--apply`` signs each out of every device and only those, never updates, unconfirms or deletes an
account; one account's refusal does not stop the others; the record names no address. Against moto: the real
``ListUsers`` paging and ``AdminUserGlobalSignOut`` shape. Lives under ``lambda/`` so the default ``testpaths`` runs
it; the script is loaded by path. One case per test.
"""
from __future__ import annotations

import json
import sys
from datetime import UTC, datetime, timedelta

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'ops' / 'board_legacy_accounts.py'
POOL = 'us-east-1_board'
BEFORE = datetime(2026, 10, 29, tzinfo=UTC)


def _quiet(_line: str) -> None:
    """An ``out`` that prints nothing."""


def _user(username: str, status: str, created: datetime) -> dict:
    return {'Username': username, 'UserStatus': status, 'UserCreateDate': created,
            'Attributes': [{'Name': 'email', 'Value': f'{username}@example.com'}]}


USERS = [
    _user('u-new', 'CONFIRMED', BEFORE + timedelta(days=3)),
    _user('u-old-2', 'CONFIRMED', BEFORE - timedelta(days=2)),
    _user('u-waiting', 'UNCONFIRMED', BEFORE - timedelta(days=40)),
    _user('u-admin-made', 'FORCE_CHANGE_PASSWORD', BEFORE - timedelta(days=40)),
    _user('u-old-1', 'CONFIRMED', BEFORE - timedelta(days=30)),
    _user('u-on-the-day', 'CONFIRMED', BEFORE),
]


class StubCognito:
    """ListUsers in pages of two, AdminUserGlobalSignOut recorded; every other call fails the test."""

    def __init__(self, users: list[dict], refuse: frozenset[str] = frozenset()) -> None:
        self.users = users
        self.refuse = refuse
        self.calls: list[tuple[str, str]] = []

    def list_users(self, *, UserPoolId: str, Limit: int, AttributesToGet: list[str], PaginationToken: str = '0'):
        assert (UserPoolId, AttributesToGet) == (POOL, [])
        assert Limit <= 60
        start = int(PaginationToken)
        page = {'Users': self.users[start:start + 2]}
        if start + 2 < len(self.users):
            page['PaginationToken'] = str(start + 2)
        return page

    def admin_user_global_sign_out(self, *, UserPoolId: str, Username: str):
        assert UserPoolId == POOL
        self.calls.append(('sign_out', Username))
        if Username in self.refuse:
            code = 'UserNotFoundException' if Username.endswith('gone') else 'TooManyRequestsException'
            raise ClientError({'Error': {'Code': code, 'Message': 'no'}}, 'AdminUserGlobalSignOut')
        return {}


@pytest.fixture(scope='module')
def script():
    module = load_module_from_path('board_legacy_accounts', _SCRIPT)
    try:
        yield module
    finally:
        sys.modules.pop(module.__name__, None)


def test_a_dry_run_lists_the_confirmed_accounts_made_before_the_cutoff_oldest_first_and_writes_nothing(script):
    client = StubCognito(USERS)
    lines: list[str] = []
    report = script.run(client, POOL, BEFORE, apply=False, out=lines.append)
    assert [account.username for account in report.accounts] == ['u-old-1', 'u-old-2']
    assert [line.split(' (')[0] for line in lines] == ['legacy account: u-old-1', 'legacy account: u-old-2']
    assert client.calls == []
    assert report.scanned == len(USERS)


def test_apply_signs_out_only_the_legacy_accounts(script):
    client = StubCognito(USERS)
    report = script.run(client, POOL, BEFORE, apply=True, out=_quiet)
    assert client.calls == [('sign_out', 'u-old-1'), ('sign_out', 'u-old-2')]
    assert [account.outcome for account in report.accounts] == ['signed_out', 'signed_out']


def test_one_refusal_does_not_stop_the_others_and_is_counted(script):
    client = StubCognito(USERS, refuse=frozenset({'u-old-1'}))
    report = script.run(client, POOL, BEFORE, apply=True, out=_quiet)
    assert [(account.username, account.outcome) for account in report.accounts] == [
        ('u-old-1', 'failed: TooManyRequestsException'), ('u-old-2', 'signed_out')]
    assert report.failed == 1


def test_an_account_deleted_meanwhile_is_gone_not_failed(script):
    users = [_user('u-gone', 'CONFIRMED', BEFORE - timedelta(days=1))]
    report = script.run(StubCognito(users, refuse=frozenset({'u-gone'})), POOL, BEFORE, apply=True, out=_quiet)
    assert [account.outcome for account in report.accounts] == ['gone']
    assert report.failed == 0


def test_the_record_names_each_username_and_outcome_and_never_an_address(script, tmp_path):
    report = script.run(StubCognito(USERS), POOL, BEFORE, apply=True, out=_quiet)
    path = tmp_path / 'run.json'
    script.record(report, POOL, BEFORE, path, now=datetime(2026, 12, 27, tzinfo=UTC))
    text = path.read_text(encoding='utf-8')
    assert json.loads(text) == {
        'run_at': '2026-12-27T00:00:00+00:00', 'user_pool_id': POOL, 'before': '2026-10-29T00:00:00+00:00',
        'scanned': len(USERS),
        'accounts': [
            {'username': 'u-old-1', 'created': (BEFORE - timedelta(days=30)).isoformat(), 'outcome': 'signed_out'},
            {'username': 'u-old-2', 'created': (BEFORE - timedelta(days=2)).isoformat(), 'outcome': 'signed_out'},
        ],
    }
    assert '@' not in text


def test_a_naive_creation_date_is_read_as_utc(script):
    # As a stub could hand it over (boto3 itself parses Cognito's dates aware): an hour before the cutoff, no zone.
    naive = datetime(2026, 10, 28, 23, 0, tzinfo=UTC).replace(tzinfo=None)
    users = [_user('u-naive', 'CONFIRMED', naive)]
    assert [account.username for account in script.run(StubCognito(users), POOL, BEFORE, apply=False,
                                                         out=_quiet).accounts] == ['u-naive']


def test_the_cutoff_must_be_a_day(script):
    assert script.cutoff('2026-10-29') == BEFORE
    with pytest.raises(SystemExit, match='YYYY-MM-DD'):
        script.cutoff('29/10/2026')


def test_the_summary_says_what_a_dry_run_and_an_applied_run_did(script):
    dry = script.run(StubCognito(USERS), POOL, BEFORE, apply=False, out=_quiet)
    applied = script.run(StubCognito(USERS, refuse=frozenset({'u-old-2'})), POOL, BEFORE, apply=True, out=_quiet)
    assert script.summary(dry, apply=False) == '6 accounts read: 2 legacy (dry run; --apply signs them out)'
    assert script.summary(applied, apply=True) == '6 accounts read: 2 legacy, 1 signed out, 1 failed'


def test_against_moto_a_confirmed_account_is_listed_and_signed_out_and_an_admins_new_one_is_not(script):
    with mock_aws():
        cognito = boto3.client('cognito-idp', region_name='us-east-1')
        pool = cognito.create_user_pool(PoolName='voc-board-user-pool')['UserPool']['Id']
        cognito.admin_create_user(UserPoolId=pool, Username='confirmed-one', MessageAction='SUPPRESS')
        cognito.admin_set_user_password(UserPoolId=pool, Username='confirmed-one', Password='Aa1!aaaaaaaa',
                                        Permanent=True)
        cognito.admin_create_user(UserPoolId=pool, Username='admin-new-one', MessageAction='SUPPRESS')
        report = script.run(cognito, pool, datetime.now(UTC) + timedelta(days=1), apply=True, out=_quiet)
        assert [(account.username, account.outcome) for account in report.accounts] == [
            ('confirmed-one', 'signed_out')]
        statuses = {user['Username']: user['UserStatus'] for user in cognito.list_users(UserPoolId=pool)['Users']}
        assert statuses == {'confirmed-one': 'CONFIRMED', 'admin-new-one': 'FORCE_CHANGE_PASSWORD'}
