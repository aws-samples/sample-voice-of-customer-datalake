"""shared/project_delete_record.py: a finished project delete's audit row looked up, and a missing one written late
(moto). The project's delete (api/projects.py) and the audit backfill (scripts/projects/backfill_project_delete_audit.py)
both use it; api/test/test_project_delete_audit_row.py drives it through the delete.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from moto import mock_aws

from shared.project_delete_record import (
    UNKNOWN_DELETE_TIME,
    finish_time,
    project_delete_recorded,
    record_missing_project_delete,
)
from shared.test.moto_tables import create_pk_sk_table

META = {'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1', 'status': 'deleted',
        'deletion_started_at': '2026-11-20T10:00:00+00:00', 'deleted_at': '2026-11-20T10:00:00+00:00'}
ADMIN = {'sub': 'admin-sub-1', 'kind': 'admin'}


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('projects')


def _rows(table: Any) -> list[dict]:
    return [row for row in table.scan(ConsistentRead=True)['Items'] if row['pk'] == 'AUDIT#delete']


def test_a_missing_row_is_written_once_with_the_deletes_own_time(table):
    assert record_missing_project_delete(table, 'p1', META, actor=ADMIN, reason='late') is True
    assert record_missing_project_delete(table, 'p1', META, actor=ADMIN, reason='late') is False
    assert [(row['sk'], row['deleted_at'], row['reason'], row['actor'], 'recorded_at' in row)
            for row in _rows(table)] == [('project#p1', META['deleted_at'], 'late', ADMIN, True)]


def test_a_row_under_its_own_key_counts_whatever_the_window(table):
    # The deterministic key sorts after every timestamped one: only its key read finds it.
    table.put_item(Item={'pk': 'AUDIT#delete', 'sk': 'project#p1', 'kind': 'project', 'target': {'project_id': 'p1'},
                         'actor': ADMIN, 'deleted_at': META['deleted_at']})
    assert project_delete_recorded(table, 'p1', META) is True


@pytest.mark.parametrize(('older_sk', 'counts'), [
    pytest.param('2026-11-20T10:03:00+00:00#0123abcd', True, id='in-the-window'),
    pytest.param('2026-11-21T10:03:00+00:00#0123abcd', False, id='a-day-after'),
])
def test_an_older_row_in_the_finish_window_counts_and_one_outside_does_not(table, older_sk, counts):
    table.put_item(Item={'pk': 'AUDIT#delete', 'sk': older_sk, 'kind': 'project', 'target': {'project_id': 'p1'},
                         'actor': ADMIN, 'deleted_at': older_sk[:25]})
    assert record_missing_project_delete(table, 'p1', META, actor=ADMIN, reason='late') is not counts


def test_a_meta_with_no_usable_time_writes_unknown_not_a_guess(table):
    meta = {key: value for key, value in META.items() if key != 'deleted_at'}
    assert record_missing_project_delete(table, 'p1', meta, actor=ADMIN, reason='late') is True
    assert [row['deleted_at'] for row in _rows(table)] == [UNKNOWN_DELETE_TIME]


WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


def _scope() -> Any:
    from shared.ws_repo import WorkspaceScope

    return WorkspaceScope(WS)


def _workspace_record(table: Any, meta: dict) -> bool:
    """``record_missing_workspace_project_delete`` (3h-S4 part 2), imported here so the module's other cases still
    import on a tree without it."""
    from shared.project_delete_record import record_missing_workspace_project_delete

    return record_missing_workspace_project_delete(table, 'p1', meta, workspace=_scope(), actor=ADMIN, reason='late')


def test_a_projects_record_id_is_its_id_for_the_deployment_and_names_the_workspace_in_one():
    from shared.project_delete_record import project_record_id

    assert (project_record_id('p1', workspace=None), project_record_id('p1', workspace=_scope())) == ('p1', f'{WS}#p1')


def test_a_workspace_projects_missing_row_is_written_once_under_its_own_key_naming_the_workspace(table):
    """3h-S4 part 2: the workspace's key alone; the deployment's row of the same id does not stand in for it."""
    table.put_item(Item={'pk': 'AUDIT#delete', 'sk': 'project#p1', 'kind': 'project', 'target': {'project_id': 'p1'},
                         'actor': ADMIN, 'deleted_at': META['deleted_at']})
    meta = {**META, 'pk': f'WS#{WS}#PROJECT#p1'}
    assert (_workspace_record(table, meta), _workspace_record(table, meta)) == (True, False)
    assert [(row['sk'], row['target'], row['deleted_at'], row['reason'], 'recorded_at' in row)
            for row in _rows(table) if row['sk'] != 'project#p1'] == [
        (f'project#{WS}#p1', {'project_id': 'p1', 'workspace': WS}, META['deleted_at'], 'late', True)]


def test_a_workspace_projects_meta_with_no_usable_time_writes_unknown(table):
    meta = {key: value for key, value in META.items() if key != 'deleted_at'}
    assert _workspace_record(table, meta) is True
    assert [row['deleted_at'] for row in _rows(table)] == [UNKNOWN_DELETE_TIME]


@pytest.mark.parametrize(('value', 'expected'), [
    pytest.param('2026-11-20T12:00:05+02:00', '2026-11-20T10:00:05+00:00', id='another-zone-in-utc'),
    pytest.param('not a time', None, id='unparsable'),
    pytest.param('9999-12-31T23:59:00+00:00', None, id='the-end-of-time'),
])
def test_the_finish_time_is_read_in_utc_or_not_at_all(value, expected):
    at = finish_time({'deleted_at': value})
    assert (at.isoformat() if at else None) == expected
