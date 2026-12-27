"""``scripts/retention/remember_identities.py``: every account of the app pool remembered for its address
(8.00.00, G64; lambda/shared/identity_rows.py), so a later erasure by that address finds a deleted account's rows.
Against moto for voc-aggregates and a fake pool paged as ``ListUsers`` pages; the script is loaded by path."""
from __future__ import annotations

import sys
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any, Final

import pytest
from moto import mock_aws

from shared import identity_rows
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'remember_identities.py'
POOL: Final = 'us-east-1_TestPool1'
ADA: Final = '00000000-0000-4000-8000-000000000001'
BEN: Final = '00000000-0000-4000-8000-000000000002'


@pytest.fixture(scope='module')
def script():
    module = load_module_from_path('remember_identities', _SCRIPT)
    try:
        yield module
    finally:
        sys.modules.pop(module.__name__, None)


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('test-aggregates')


def _user(username: str, **attributes: str) -> dict[str, Any]:
    return {'Username': username, 'Attributes': [{'Name': name, 'Value': value} for name, value in attributes.items()]}


def _pool(*pages: list[dict[str, Any]]) -> SimpleNamespace:
    """A pool answering ``pages`` in order, each but the last with a ``PaginationToken``; it records each request."""
    requests: list[dict[str, Any]] = []

    def list_users(**request: Any) -> dict[str, Any]:
        requests.append(request)
        index = len(requests) - 1
        return {'Users': pages[index], **({'PaginationToken': f't{index}'} if index + 1 < len(pages) else {})}
    return SimpleNamespace(list_users=list_users, requests=requests)


def test_every_account_of_every_page_is_remembered_under_its_address(script, table):
    pool = _pool([_user('u-ada', email='Ada@Example.com', sub=ADA)], [_user('u-ben', email='ben@example.com', sub=BEN)])

    assert script.main(['--user-pool-id', POOL, '--apply'], cognito=pool, aggregates=table) == 0

    assert identity_rows.remembered(table, 'ada@example.com') == [{'sub': ADA, 'username': 'u-ada'}]
    assert identity_rows.remembered(table, 'ben@example.com') == [{'sub': BEN, 'username': 'u-ben'}]
    assert [request.get('PaginationToken') for request in pool.requests] == [None, 't0']
    assert all(request['AttributesToGet'] == ['email', 'sub'] for request in pool.requests)


def test_a_dry_run_writes_nothing(script, table, capsys):
    pool = _pool([_user('u-ada', email='ada@example.com', sub=ADA)])

    script.main(['--user-pool-id', POOL], cognito=pool, aggregates=table)

    assert table.scan()['Items'] == []
    assert '1 would remember' in capsys.readouterr().out


def test_an_account_with_no_address_or_sub_is_skipped_and_counted(script, table):
    pool = _pool([_user('u-none', sub=ADA), _user('u-nosub', email='ben@example.com')])

    tally = script.remember_all(pool, POOL, table, apply=True)

    assert (tally.accounts, tally.remembered, tally.skipped) == (2, 0, 2)
    assert table.scan()['Items'] == []
