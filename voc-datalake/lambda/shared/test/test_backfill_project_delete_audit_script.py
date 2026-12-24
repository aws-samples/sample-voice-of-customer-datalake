"""scripts/projects/backfill_project_delete_audit.py: the finished project deletes with no audit row, found through the
project registry, listed in a dry run and given their one row with ``--apply --operator``.

A moto voc-projects whose registry lists: ``gone`` (a finished delete with no row), ``kept`` (one with its row),
``older`` (one with a row written before 7.199.00, ``{iso}#{uuid}``, at its finish), ``timeless`` (a finished one with
no ``deleted_at``), ``stopped`` (a delete still running), ``live``, and the persona library's container.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from moto import mock_aws

from shared.test.moto_tables import create_projects_table_with_type_index
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'projects' / 'backfill_project_delete_audit.py'
backfill = load_module_from_path('backfill_project_delete_audit', _SCRIPT)

OPERATOR = 'operator-sub-1'
FINISHED = {'status': 'deleted', 'deletion_started_at': '2026-11-20T10:00:00+00:00',
            'deleted_at': '2026-11-20T10:00:00+00:00'}


def _project(table: Any, project_id: str, meta: dict | None) -> None:
    table.put_item(Item={'pk': 'PROJECT_IDS', 'sk': project_id, 'created_at': '2026-01-01T00:00:00+00:00'})
    if meta is not None:
        table.put_item(Item={'pk': f'PROJECT#{project_id}', 'sk': 'META', 'project_id': project_id, **meta})


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        projects = create_projects_table_with_type_index('projects')
        _project(projects, 'gone', FINISHED)
        _project(projects, 'kept', FINISHED)
        projects.put_item(Item={'pk': 'AUDIT#delete', 'sk': 'project#kept', 'kind': 'project',
                                'target': {'project_id': 'kept'}, 'actor': {'sub': 'owner', 'kind': 'user'},
                                'deleted_at': FINISHED['deleted_at']})
        _project(projects, 'older', FINISHED)
        projects.put_item(Item={'pk': 'AUDIT#delete', 'sk': '2026-11-20T10:02:00+00:00#0123abcd', 'kind': 'project',
                                'target': {'project_id': 'older'}, 'actor': {'sub': 'owner', 'kind': 'user'},
                                'deleted_at': '2026-11-20T10:02:00+00:00'})
        _project(projects, 'timeless', {'status': 'deleted', 'deletion_started_at': 'x'})
        _project(projects, 'stopped', {'status': 'deleting', 'deletion_started_at': '2026-11-20T10:00:00+00:00'})
        _project(projects, 'live', {'name': 'Live'})
        _project(projects, 'company_personas', None)
        yield projects


def _audits(table: Any) -> list[dict]:
    return [row for row in table.scan(ConsistentRead=True)['Items'] if row['pk'] == 'AUDIT#delete']


def test_the_dry_run_lists_the_finished_deletes_with_no_row_and_writes_nothing(table):
    before = table.scan(ConsistentRead=True)['Items']
    missing, written = backfill.run(table, apply=False)
    assert ([project_id for project_id, _meta in missing], written) == (['gone', 'timeless'], 0)
    assert table.scan(ConsistentRead=True)['Items'] == before
    assert 'none written (dry run' in backfill.summary(missing, False, written)


def test_apply_writes_each_missing_row_marked_as_backfilled_by_the_operator(table):
    lines: list[str] = []
    _missing, written = backfill.run(table, apply=True, operator=OPERATOR, report=lines.append)
    rows = {row['sk']: row for row in _audits(table) if row['sk'] in ('project#gone', 'project#timeless')}
    assert (written, lines) == (2, ['gone: recorded', 'timeless: recorded'])
    assert [(rows[sk]['reason'], rows[sk]['actor'], 'recorded_at' in rows[sk]) for sk in sorted(rows)] == [
        (backfill.BACKFILL_REASON, {'sub': OPERATOR, 'kind': 'operator'}, True)] * 2
    # The delete's own time, or ``unknown`` for one with no usable time: never the run's.
    assert (rows['project#gone']['deleted_at'], rows['project#timeless']['deleted_at']) == (
        FINISHED['deleted_at'], 'unknown')


def test_apply_touches_no_project_and_no_other_row(table):
    before = [row for row in table.scan(ConsistentRead=True)['Items'] if row['pk'] != 'AUDIT#delete']
    backfill.run(table, apply=True, operator=OPERATOR, report=lambda _line: None)
    assert [row for row in table.scan(ConsistentRead=True)['Items'] if row['pk'] != 'AUDIT#delete'] == before
    assert sorted(row['sk'] for row in _audits(table)) == [
        '2026-11-20T10:02:00+00:00#0123abcd', 'project#gone', 'project#kept', 'project#timeless']


def test_the_persona_librarys_container_is_never_a_project_to_backfill(table):
    """Even with a ``META`` that reads as a finished delete (planted), the reserved container is never listed."""
    table.put_item(Item={'pk': 'PROJECT#company_personas', 'sk': 'META', **FINISHED})
    missing, _written = backfill.run(table, apply=False)
    assert 'company_personas' not in [project_id for project_id, _meta in missing]


def test_an_older_row_long_after_its_delete_counts_and_a_workspaces_does_not(table):
    """Any older row of the project counts, a day after its finish too (never doubled); a workspace's same id does
    not stand for the deployment's project."""
    _project(table, 'slow', FINISHED)
    table.put_item(Item={'pk': 'AUDIT#delete', 'sk': '2026-11-21T10:02:00+00:00#0123abcd', 'kind': 'project',
                         'target': {'project_id': 'slow'}, 'actor': {'sub': 'owner', 'kind': 'user'},
                         'deleted_at': '2026-11-21T10:02:00+00:00'})
    table.put_item(Item={'pk': 'AUDIT#delete', 'sk': '2026-11-20T10:03:00+00:00#4567cdef', 'kind': 'project',
                         'target': {'project_id': 'gone', 'workspace': 'ws1'}, 'actor': {'sub': 'owner', 'kind': 'user'},
                         'deleted_at': '2026-11-20T10:03:00+00:00'})
    missing, _written = backfill.run(table, apply=False)
    assert [project_id for project_id, _meta in missing] == ['gone', 'timeless']


def test_a_second_run_finds_nothing_and_writes_nothing(table):
    backfill.run(table, apply=True, operator=OPERATOR, report=lambda _line: None)
    after = table.scan(ConsistentRead=True)['Items']
    assert backfill.run(table, apply=True, operator=OPERATOR, report=lambda _line: None) == ([], 0)
    assert table.scan(ConsistentRead=True)['Items'] == after


@pytest.mark.parametrize('operator', [None, '', '  ', 'someone@example.com', 'Jane Doe', 'jane.doe at example.org'],
                         ids=['none', 'empty', 'blank', 'email', 'a-name', 'a-spelled-address'])
def test_apply_without_a_valid_operator_writes_nothing(table, operator):
    before = table.scan(ConsistentRead=True)['Items']
    with pytest.raises(ValueError, match='never an email'):
        backfill.run(table, apply=True, operator=operator)
    assert table.scan(ConsistentRead=True)['Items'] == before


@pytest.mark.parametrize('argv', [['--apply'], ['--apply', '--operator', 'a@b.example']], ids=['no-operator', 'email'])
def test_the_command_line_refuses_apply_without_a_valid_operator(argv, capsys):
    with pytest.raises(SystemExit):
        backfill.parse_args(argv)
    assert 'never an email' in capsys.readouterr().err


def test_the_command_line_takes_an_operator_with_apply(monkeypatch):
    monkeypatch.delenv('PROJECTS_TABLE', raising=False)
    options = backfill.parse_args(['--apply', '--operator', OPERATOR, '--projects-table', 'named'])
    assert (options.apply, options.operator, options.projects_table) == (True, OPERATOR, 'named')
