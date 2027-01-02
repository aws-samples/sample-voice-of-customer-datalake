"""scripts/workspaces/orphan_members.py: a gone account's memberships are removed, audited, through the users API's
writer (moto for the table; a fake user pool, read through shared/workspace_members.py ``account_by_sub``)."""
from __future__ import annotations

import re
from types import SimpleNamespace
from typing import Any

import pytest
from moto import mock_aws

from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'orphan_members.py'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
LIVE = 'sub-ada'
GONE = 'sub-gone'
MALFORMED = 'sub gone!'
_FILTER = re.compile(r'sub = "(?P<sub>[^"]*)"')


def _pool(*subs: str) -> SimpleNamespace:
    """A user pool holding an account for each of ``subs`` (ListUsers filtered on the sub, as the script asks)."""
    def list_users(**request: Any) -> dict[str, list[dict[str, Any]]]:
        match = _FILTER.fullmatch(request['Filter'])
        sub = match['sub'] if match else ''
        return {'Users': [{'Attributes': [{'Name': 'sub', 'Value': sub}]}] if sub in subs else []}
    return SimpleNamespace(list_users=list_users)


def _member(table, ws: str, sub: str, role: str, *, my_row: bool = True) -> None:
    table.put_item(Item={'pk': f'WS#{ws}', 'sk': f'MEMBER#{sub}', 'role': role})
    if my_row:
        table.put_item(Item={'pk': f'USER#{sub}', 'sk': f'WS#{ws}', 'name': 'Acme', 'slug': 'acme', 'role': role})


@pytest.fixture
def table():
    with mock_aws():
        made = create_pk_sk_table('workspaces')
        for ws, slug in ((WS, 'acme'), (OTHER, 'initech')):
            made.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'name': slug, 'slug': slug, 'status': 'active'})
        _member(made, WS, LIVE, 'admin')
        _member(made, WS, GONE, 'editor')
        # The orphan was the only admin of the other workspace, and only its MEMBER# row is left there.
        _member(made, OTHER, GONE, 'admin', my_row=False)
        _member(made, OTHER, MALFORMED, 'viewer')
        yield made


def _keys(table) -> set[tuple[str, str]]:
    return {(row['pk'], row['sk']) for row in table.scan()['Items'] if not row['pk'].startswith('AUDIT#')}


def _audits(table, ws: str) -> list[dict]:
    return table.query(KeyConditionExpression='pk = :pk',
                       ExpressionAttributeValues={':pk': f'AUDIT#WS#{ws}'})['Items']


def _run(*argv: str, pool: SimpleNamespace | None = None) -> int:
    script = load_module_from_path('orphan_members', _SCRIPT)
    return script.main(['--table', 'workspaces', '--region', 'us-east-1', '--user-pool-id', 'pool', *argv],
                       cognito=pool if pool is not None else _pool(LIVE))


def test_a_dry_run_names_the_orphan_and_writes_nothing(table, capsys):
    before = table.scan()['Items']
    assert _run() == 0
    assert table.scan()['Items'] == before
    out = capsys.readouterr().out
    assert f'would remove {GONE} from 2 workspace(s): {WS}, {OTHER}' in out
    assert '1 membership sub(s) cannot be a Cognito sub' in out


def test_apply_removes_only_the_orphans_rows_each_after_its_audit_row(table, capsys):
    assert _run('--apply') == 0
    assert _keys(table) == {
        (f'WS#{WS}', 'META'), (f'WS#{OTHER}', 'META'),
        (f'WS#{WS}', f'MEMBER#{LIVE}'), (f'USER#{LIVE}', f'WS#{WS}'),
        (f'WS#{OTHER}', f'MEMBER#{MALFORMED}'), (f'USER#{MALFORMED}', f'WS#{OTHER}'),
    }
    (in_ws,) = _audits(table, WS)
    (in_other,) = _audits(table, OTHER)
    assert {key: in_ws[key] for key in ('kind', 'actor', 'target', 'role_before', 'via', 'left_without_admin')} == {
        'kind': 'member_removed', 'actor': 'script:orphan-members', 'target': GONE, 'role_before': 'editor',
        'via': 'user_deleted', 'left_without_admin': False}
    # Its only admin is gone: the workspace is left for a platform admin to name one.
    assert (in_other['role_before'], in_other['left_without_admin'], in_other['platform_admin']) == ('admin', True, True)
    assert '2 membership(s) removed' in capsys.readouterr().out


@pytest.mark.usefixtures('table')
def test_a_second_run_finds_nothing(capsys):
    _run('--apply')
    capsys.readouterr()
    assert _run('--apply') == 0
    assert '0 without an account' in capsys.readouterr().out


def test_a_pool_where_no_member_has_an_account_stops_before_any_write(table, capsys):
    """The wrong --user-pool-id would make every member an orphan: the run refuses, even with --apply."""
    before = table.scan()['Items']
    assert _run('--apply', pool=_pool()) == 2
    assert table.scan()['Items'] == before
    assert 'Nothing removed' in capsys.readouterr().out
