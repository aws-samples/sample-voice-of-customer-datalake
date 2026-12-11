"""A retry of a stopped delete never puts a delete another run finished back to ``deleting``.

Two runs of a project's delete: A reads the project's ``META`` (a stopped delete, status ``deleting``), then B finishes
the delete (status ``deleted``) before A's fence. Before this fix A's fence (``_start_project_deletion``'s
``mark_existing``, conditioned only on the ``META`` existing) set the status back to ``deleting``, so a stop of A after
it lost the finished state: the project read as a delete still running, and its finished delete's lost audit row
could never be written (api/projects.py ``_record_a_finished_delete`` answers only a finished one). Now the fence
refuses a finished ``META`` and A takes the finished delete's path (only a missing audit row, else nothing).
"""
from __future__ import annotations

import contextlib
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws
from moto_helpers import projects_module_world
from participant_links_stub import no_participant_links  # noqa: F401 (autouse: the delete's voc-participants)

BUCKET = 'test-raw-data-bucket'
ADMIN = {'sub': 'sub-dan', 'kind': 'admin'}
STOPPED = {'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1', 'status': 'deleting',
           'deletion_started_at': '2026-11-20T10:00:00+00:00'}


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws(), projects_module_world(BUCKET) as (projects, _jobs, _s3):
        yield projects


def _meta(table: Any) -> dict:
    return table.get_item(Key={'pk': 'PROJECT#p1', 'sk': 'META'}, ConsistentRead=True)['Item']


def _b_finishes(table: Any) -> None:
    """B's finish of the delete: its META marked ``deleted``, with B's time."""
    table.update_item(Key={'pk': 'PROJECT#p1', 'sk': 'META'},
                      UpdateExpression='SET #status = :deleted, deleted_at = :at',
                      ExpressionAttributeNames={'#status': 'status'},
                      ExpressionAttributeValues={':deleted': 'deleted', ':at': '2026-11-20T10:05:00+00:00'})


def _finish_in_between(table: Any) -> Any:
    """B finishes the delete between A's read of META and A's fence (its row written at its decision)."""
    import projects

    real = projects._start_project_deletion

    def b_then_a(*args: Any, **kwargs: Any) -> Any:
        _b_finishes(table)
        table.put_item(Item={'pk': 'AUDIT#delete', 'sk': 'project#p1', 'kind': 'project',
                             'target': {'project_id': 'p1'}, 'actor': ADMIN,
                             'deleted_at': '2026-11-20T10:00:00+00:00'})
        return real(*args, **kwargs)

    return patch.object(projects, '_start_project_deletion', side_effect=b_then_a)


def test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished(table):
    """A's stop after its fence (here in its review links' sweep) leaves B's finished delete as B left it."""
    import projects

    table.put_item(Item=STOPPED)
    with _finish_in_between(table), \
            patch.object(projects, '_delete_project_review_links', side_effect=RuntimeError('A stopped')) as links, \
            contextlib.suppress(RuntimeError):
        projects.delete_project('p1', workspace=None, actor=ADMIN)
    meta = _meta(table)
    # Since the fix A never reaches its sweeps (the stop there is the old code's path).
    assert (meta['status'], meta['deleted_at'], links.call_count) == ('deleted', '2026-11-20T10:05:00+00:00', 0)


def test_b_finishing_after_as_fence_leaves_bs_time_and_one_row(table):
    """B finishes between A's fence and A's own finish: A's sweeps find only leftovers, its row is B's (one key), and
    its finish keeps B's ``deleted_at`` (``if_not_exists``)."""
    import projects

    table.put_item(Item=STOPPED)
    real = projects._delete_project_review_links

    def b_finishes_then_a_sweeps(*args: Any, **kwargs: Any) -> Any:
        _b_finishes(table)
        return real(*args, **kwargs)

    with patch.object(projects, '_delete_project_review_links', side_effect=b_finishes_then_a_sweeps):
        assert projects.delete_project('p1', workspace=None, actor=ADMIN) == {'success': True}
    rows = [row for row in table.scan(ConsistentRead=True)['Items'] if row['pk'] == 'AUDIT#delete']
    meta = _meta(table)
    assert (meta['status'], meta['deleted_at'], [row['sk'] for row in rows]) == (
        'deleted', '2026-11-20T10:05:00+00:00', ['project#p1'])


def test_a_retry_that_finds_the_delete_finished_writes_nothing_more(table):
    """A takes the finished delete's path: B's row is there, so nothing is written and no sweep runs again."""
    import projects

    table.put_item(Item=STOPPED)
    swept: list[str] = []
    with _finish_in_between(table), \
            patch.object(projects, '_delete_project_review_links', side_effect=lambda *_a, **_k: swept.append('links')):
        answer = projects.delete_project('p1', workspace=None, actor=ADMIN)
    assert (answer, swept, _meta(table)['status']) == ({'success': True, 'recorded': False}, [], 'deleted')


# ── The same races in a workspace (3h-S4 part 2): its META, its record's own key ─────────────────────────────────

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_KEY = {'pk': f'WS#{WS}#PROJECT#p1', 'sk': 'META'}


def _scope() -> Any:
    from shared.ws_repo import WorkspaceScope

    return WorkspaceScope(WS)


def _ws_finish_in_between(table: Any, *, with_row: bool) -> Any:
    """B finishes the workspace's delete between A's read of META and A's fence, its row written at its decision
    (``with_row``) or lost."""
    import projects

    real = projects._start_project_deletion

    def b_then_a(*args: Any, **kwargs: Any) -> Any:
        table.update_item(Key=WS_KEY, UpdateExpression='SET #status = :deleted, deleted_at = :at',
                          ExpressionAttributeNames={'#status': 'status'},
                          ExpressionAttributeValues={':deleted': 'deleted', ':at': '2026-11-20T10:05:00+00:00'})
        if with_row:
            table.put_item(Item={'pk': 'AUDIT#delete', 'sk': f'project#{WS}#p1', 'kind': 'project',
                                 'target': {'project_id': 'p1', 'workspace': WS}, 'actor': ADMIN,
                                 'deleted_at': '2026-11-20T10:00:00+00:00'})
        return real(*args, **kwargs)

    return patch.object(projects, '_start_project_deletion', side_effect=b_then_a)


def _audit(table: Any) -> list[dict]:
    """Every delete's audit row (``AUDIT#delete``), the deployment's and the workspace's alike."""
    return [row for row in table.scan(ConsistentRead=True)['Items'] if row['pk'] == 'AUDIT#delete']


def test_a_workspace_retry_that_finds_the_delete_finished_writes_nothing_more(table):
    """A takes the finished delete's path in the workspace: B's row (``project#{ws}#p1``) is there, so nothing is
    written and no sweep runs again."""
    import projects

    table.put_item(Item={**STOPPED, **WS_KEY})
    swept: list[str] = []
    with _ws_finish_in_between(table, with_row=True), \
            patch.object(projects, '_delete_project_review_links', side_effect=lambda *_a, **_k: swept.append('links')):
        answer = projects.delete_project('p1', workspace=_scope(), actor=ADMIN)
    assert (answer, swept) == ({'success': True, 'recorded': False}, [])
    assert [row['sk'] for row in _audit(table)] == [f'project#{WS}#p1']


def test_a_workspace_finished_delete_without_its_row_gets_one_late_row_naming_the_workspace(table):
    """B's row was lost: A writes the one late row under the workspace's key, naming it, with B's own time; a
    deployment row of the same id is no stand-in for it."""
    import projects

    table.put_item(Item={**STOPPED, **WS_KEY})
    table.put_item(Item={'pk': 'AUDIT#delete', 'sk': 'project#p1', 'kind': 'project', 'target': {'project_id': 'p1'},
                         'actor': ADMIN, 'deleted_at': '2026-11-01T10:00:00+00:00'})
    with _ws_finish_in_between(table, with_row=False):
        answer = projects.delete_project('p1', workspace=_scope(), actor=ADMIN)
    assert answer == {'success': True, 'recorded': True}
    [late] = [row for row in _audit(table) if row['sk'] == f'project#{WS}#p1']
    assert (late['target'], late['reason'], late['deleted_at'], 'recorded_at' in late) == (
        {'project_id': 'p1', 'workspace': WS}, projects.LATE_DELETE_RECORD_REASON, '2026-11-20T10:05:00+00:00', True)


# ── The registry's mark (7.324.00's commit review, its follow-ups) ──────────────────────────────────────────────

#: B's start, its fence put between A's read of META and A's fence.
B_START = '2026-11-20T09:59:00+00:00'


def _live_project_with_its_registry_row(table: Any) -> dict[str, str]:
    """A's workspace project, active, and its row in the workspace's registry; the registry row's key."""
    from shared.project_keys import project_registry_key

    table.put_item(Item={**WS_KEY, 'project_id': 'p1', 'status': 'active'})
    registry = project_registry_key('p1', workspace=_scope())
    table.put_item(Item={**registry, 'created_at': '2026-11-20T09:00:00+00:00'})
    return registry


def test_two_first_workspace_runs_mark_the_registry_with_the_fence_that_landed_first(table):
    """A reads an active META, then B's first run puts its fence before A's: A's fence keeps B's start
    (``if_not_exists``), and A's registry mark is that time too, META read again after the fence, never A's clock."""
    import projects

    registry = _live_project_with_its_registry_row(table)
    real = projects._start_project_deletion

    def b_fences_first(*args: Any, **kwargs: Any) -> Any:
        table.update_item(Key=WS_KEY, UpdateExpression='SET deletion_started_at = :at, #status = :deleting',
                          ExpressionAttributeNames={'#status': 'status'},
                          ExpressionAttributeValues={':at': B_START, ':deleting': 'deleting'})
        return real(*args, **kwargs)

    with patch.object(projects, '_start_project_deletion', side_effect=b_fences_first), \
            patch.object(projects, '_delete_project_review_links', side_effect=RuntimeError('A stopped')), \
            contextlib.suppress(RuntimeError):
        projects.delete_project('p1', workspace=_scope(), actor=ADMIN)
    marked = table.get_item(Key=registry, ConsistentRead=True)['Item']
    fenced = table.get_item(Key=WS_KEY, ConsistentRead=True)['Item']
    assert (marked['deleted_at'], fenced['deletion_started_at']) == (B_START, B_START)


def test_a_workspace_delete_whose_audit_row_fails_after_the_mark_says_so_in_the_log(table):
    """The mark is down when the project's audit row cannot be written: the project is hidden from the export until a
    retry, and the log says so, naming the project and the workspace; the error still fails the delete."""
    import projects

    registry = _live_project_with_its_registry_row(table)
    with patch.object(projects, 'record_delete_once', side_effect=RuntimeError('audit down')), \
            patch.object(projects, 'logger') as log, pytest.raises(RuntimeError, match='audit down'):
        projects.delete_project('p1', workspace=_scope(), actor=ADMIN)
    log.exception.assert_called_once_with(
        'A workspace project delete marked its registry row but could not write its audit row: the project is hidden '
        'until the delete is retried', extra={'project_id': 'p1', 'workspace_id': WS})
    assert 'deleted_at' in table.get_item(Key=registry, ConsistentRead=True)['Item']


def test_a_workspace_delete_with_no_registry_row_logs_nothing_more_when_its_audit_row_fails(table):
    """No registry row, no mark (``attribute_exists``) and nothing hidden: the error alone, no line saying a mark."""
    import projects

    table.put_item(Item={**WS_KEY, 'project_id': 'p1', 'status': 'active'})
    with patch.object(projects, 'record_delete_once', side_effect=RuntimeError('audit down')), \
            patch.object(projects, 'logger') as log, pytest.raises(RuntimeError, match='audit down'):
        projects.delete_project('p1', workspace=_scope(), actor=ADMIN)
    log.exception.assert_not_called()
