"""scripts/mcp_tokens/delete_retired_tokens.py (8.00.00): the per-project MCP tokens 3.00.00 retired, found by key, listed
in a dry run and deleted with ``--apply``, each recorded first with ids only.

A moto voc-projects: two retired rows of the deployment (one with a ``token_id``, one of another partition of the
design with none), one in a workspace's own partition, a key that starts ``WS#`` but names no workspace, and the rows
that must stay: a global token, its creator index, a workspace's ``MCPTOKENS`` lookalike and a project.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws

from shared.test.delete_record_refusals import delete_record_rows
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'mcp_tokens' / 'delete_retired_tokens.py'
retired = load_module_from_path('delete_retired_tokens', _SCRIPT)

#: A workspace id (``ws_`` + a ULID).
DEFAULT_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OPERATOR = 'operator-sub-1'
SECRET_HASH = 'a' * 64
RETIRED_ROWS = [
    {'pk': 'MCPTOKEN', 'sk': 'TOKEN#tok_old1', 'token_id': 'tok_old1', 'secret_hash': SECRET_HASH, 'project_id': 'p1'},
    {'pk': 'MCPTOKEN#p1', 'sk': f'HASH#{SECRET_HASH}', 'project_id': 'p1'},
    {'pk': f'WS#{DEFAULT_WS}#MCPTOKEN', 'sk': 'TOKEN#tok_ws1', 'token_id': 'tok_ws1', 'secret_hash': SECRET_HASH},
]
KEPT_ROWS = [
    {'pk': 'MCPGTOKEN', 'sk': 'TOKEN#tok_global', 'token_id': 'tok_global', 'secret_hash': SECRET_HASH},
    {'pk': 'MCPGTOKEN', 'sk': 'CREATOR#sub-1#TOKEN#tok_global'},
    {'pk': f'WS#{DEFAULT_WS}#MCPTOKENS', 'sk': 'tok_x'},
    {'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1', 'name': 'Checkout'},
    {'pk': 'WS#not-a-workspace#MCPTOKEN', 'sk': 'TOKEN#tok_bad', 'token_id': 'tok_bad'},
]


@pytest.fixture
def table(request, monkeypatch) -> Iterator[Any]:
    """voc-projects with the rows, and voc-workspaces named (WORKSPACES_TABLE), where a workspace's records are
    copied (shared.tables' cached tables dropped for the test, so the copy finds this one)."""
    request.getfixturevalue('reset_table_cache')
    with mock_aws():
        projects = create_pk_sk_table('projects')
        create_pk_sk_table('workspaces')
        monkeypatch.setenv('WORKSPACES_TABLE', 'workspaces')
        for row in (*RETIRED_ROWS, *KEPT_ROWS):
            projects.put_item(Item=row)
        yield projects


def _keys(table: Any, *, audit: bool = False) -> list[tuple[str, str]]:
    rows = table.scan(ConsistentRead=True)['Items']
    return sorted((row['pk'], row['sk']) for row in rows if (row['pk'] == 'AUDIT#delete') == audit)


def test_the_dry_run_counts_the_retired_rows_by_scope_and_writes_nothing(table):
    before = table.scan(ConsistentRead=True)['Items']
    report = retired.run(table, apply=False)
    assert (report.found, report.skipped_malformed, report.deleted) == ({'deployment': 2, DEFAULT_WS: 1}, 1, 0)
    assert table.scan(ConsistentRead=True)['Items'] == before
    assert 'DRY RUN' in retired.summary(report, apply=False)


def test_apply_deletes_exactly_the_retired_rows(table):
    report = retired.run(table, apply=True, operator=OPERATOR)
    assert (report.deleted, report.records_written, report.already_recorded) == (3, 3, 0)
    assert _keys(table) == sorted((row['pk'], row['sk']) for row in KEPT_ROWS)


def test_each_delete_is_recorded_with_ids_only_never_a_hash_or_a_key(table):
    retired.run(table, apply=True, operator=OPERATOR)
    audits = delete_record_rows(table)
    targets = sorted(sorted(row['target'].items()) for row in audits)
    digest = retired._record_ids(retired.RetiredRow({'pk': 'MCPTOKEN#p1', 'sk': f'HASH#{SECRET_HASH}'}, None, None))
    assert targets == sorted([[('token_id', 'tok_old1')], [('row_digest', digest['row_digest'])],
                              [('token_id', 'tok_ws1'), ('workspace', DEFAULT_WS)]])
    assert {(row['kind'], row['reason'], row['actor']['sub'], row['actor']['kind']) for row in audits} == {
        ('mcp_token_retired', retired.RECORD_REASON, OPERATOR, 'operator')}
    assert sorted(row['sk'] for row in audits) == sorted([
        'mcp_token_retired#tok_old1', f"mcp_token_retired#{digest['row_digest']}",
        f'mcp_token_retired#{DEFAULT_WS}#tok_ws1'])
    assert SECRET_HASH not in str(audits)
    assert 'MCPTOKEN#p1' not in str(audits)


def test_a_second_run_finds_nothing_and_writes_nothing(table):
    retired.run(table, apply=True, operator=OPERATOR)
    audits = delete_record_rows(table)
    report = retired.run(table, apply=True, operator=OPERATOR)
    assert (report.found, report.deleted, report.records_written) == ({}, 0, 0)
    assert delete_record_rows(table) == audits


def test_a_run_stopped_after_a_record_writes_no_second_one(table):
    """A record written by a run that stopped before its delete: the next run deletes the row, records nothing new."""
    rows = retired.find(table, retired.Report())
    first = rows[0]
    ids = retired._record_ids(first)
    retired.record_delete_once(table, kind=retired.RECORD_KIND,
                               record_id=retired.scoped_record_id(first.scope, *ids.values()),
                               target=retired.delete_target(first.scope, **ids), actor={'sub': OPERATOR, 'kind': 'operator'},
                               reason=retired.RECORD_REASON)
    report = retired.run(table, apply=True, operator=OPERATOR)
    assert (report.deleted, report.records_written, report.already_recorded) == (3, 2, 1)
    assert len(delete_record_rows(table)) == 3


def test_a_workspaces_record_is_copied_into_its_own_audit(table):
    """(tooling-03) The workspace's row's record lands in its own ``AUDIT#WS#{ws}`` too, which its export reads."""
    retired.run(table, apply=True, operator=OPERATOR)
    workspaces = table.meta.client.query(TableName='workspaces', KeyConditionExpression='pk = :pk',
                                         ExpressionAttributeValues={':pk': f'AUDIT#WS#{DEFAULT_WS}'})['Items']
    assert [row['record_sk'] for row in workspaces] == [f'mcp_token_retired#{DEFAULT_WS}#tok_ws1']


def test_a_workspaces_row_is_not_deleted_while_no_voc_workspaces_is_named(table, monkeypatch):
    """(tooling-03) Without voc-workspaces the workspace's record would land in the deployment's audit only, its
    copy only logged as failed: the run refuses before any record or delete, and the command line names the flag."""
    monkeypatch.delenv('WORKSPACES_TABLE')
    before = table.scan(ConsistentRead=True)['Items']
    with pytest.raises(SystemExit, match='--workspaces-table'):
        retired.run(table, apply=True, operator=OPERATOR)
    assert table.scan(ConsistentRead=True)['Items'] == before
    assert retired.parse_args(['--apply', '--operator', OPERATOR, '--workspaces-table', 'w']).workspaces_table == 'w'


def test_nothing_is_deleted_when_its_record_cannot_be_written(table):
    with patch.object(retired, 'record_delete_once', side_effect=RuntimeError('throttled')), \
            pytest.raises(RuntimeError):
        retired.run(table, apply=True, operator=OPERATOR)
    assert all(table.get_item(Key={'pk': row['pk'], 'sk': row['sk']}).get('Item') for row in RETIRED_ROWS)


@pytest.mark.parametrize(('partition', 'expected'), [
    ('MCPTOKEN', (True, None)),
    ('MCPTOKEN#p1', (True, None)),
    ('MCPTOKENS', (False, None)),
    ('MCPGTOKEN', (False, None)),
    (f'WS#{DEFAULT_WS}#MCPTOKEN#x', (True, DEFAULT_WS)),
    (f'WS#{DEFAULT_WS}#MCPGTOKEN', (False, DEFAULT_WS)),
    (None, (False, None)),
])
def test_a_partition_is_retired_by_its_own_key(partition, expected):
    is_retired, scope = retired.retired_scope(partition)
    assert (is_retired, None if scope is None else scope.ws) == expected


def test_a_ws_key_naming_no_workspace_is_refused():
    with pytest.raises(ValueError, match=r'^not a workspace id$'):
        retired.retired_scope('WS#not-a-workspace#MCPTOKEN')


def test_apply_needs_an_operator_id_never_an_email():
    with pytest.raises(SystemExit):
        retired.parse_args(['--apply', '--operator', 'ops@example.com', '--projects-table', 't'])
    assert retired.parse_args(['--projects-table', 't']).apply is False
