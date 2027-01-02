"""A workspace's delete record copied into its own audit partition (shared/delete_audit.py ``workspace_twin``, 8.00.00,
G18): the record stays in the deployment's ``AUDIT#delete`` partition, naming the workspace, and its copy is in
``AUDIT#WS#{ws}`` of voc-workspaces, which the workspace's export carries (its ``audit`` entity) and its hard delete
keeps. A retried delete writes the copy once; a copy that cannot be written never fails the delete."""
from collections.abc import Callable, Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.delete_audit import (
    AUDIT_PK,
    delete_target,
    record_before_delete,
    record_delete_first,
    record_delete_once,
    workspace_twin,
)
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
ACTOR = {'sub': 'sub-ada', 'kind': 'user'}


class World:
    """An artifact's table (voc-projects' stand-in) and voc-workspaces, both moto."""

    def __init__(self) -> None:
        self.table = create_pk_sk_table('projects')
        self.workspaces = create_pk_sk_table('workspaces')

    def records(self) -> list[dict[str, Any]]:
        return self._partition(self.table, AUDIT_PK)

    def copies(self) -> list[dict[str, Any]]:
        return self._partition(self.workspaces, f'AUDIT#WS#{WS}')

    def every_workspace_row(self) -> list[dict[str, Any]]:
        return self.workspaces.scan()['Items']

    @staticmethod
    def _partition(table: Any, pk: str) -> list[dict[str, Any]]:
        return table.query(KeyConditionExpression='pk = :p', ExpressionAttributeValues={':p': pk})['Items']


@pytest.fixture
def world() -> Iterator[World]:
    with mock_aws():
        built = World()
        with patch('shared.delete_audit.get_workspaces_table', return_value=built.workspaces):
            yield built


def _target() -> dict[str, str]:
    return delete_target(WorkspaceScope(WS), conversation_id='c1')


def test_a_workspaces_conversation_delete_is_recorded_and_copied_into_its_own_audit(world):
    record_before_delete(world.table, kind='conversation', target=_target(), actor=ACTOR)
    [record] = world.records()
    [copy] = world.copies()
    assert record['target'] == {'conversation_id': 'c1', 'workspace': WS}
    assert (copy['kind'], copy['target'], copy['actor'], copy['record'], copy['record_sk']) == (
        'conversation', record['target'], ACTOR, AUDIT_PK, record['sk'])
    assert copy['deleted_at'] == record['deleted_at'] == copy['at']
    assert copy['sk'].startswith(f"{record['deleted_at']}#")
    assert 'ttl' not in copy


def test_a_deployments_delete_has_no_copy(world):
    record_before_delete(world.table, kind='conversation', target={'conversation_id': 'c1'}, actor=ACTOR)
    assert len(world.records()) == 1
    assert world.every_workspace_row() == []


def test_a_retried_once_delete_writes_its_one_record_and_its_one_copy(world):
    target = delete_target(WorkspaceScope(WS), project_id='p1')
    first = record_delete_once(world.table, kind='project', record_id=f'{WS}#p1', target=target, actor=ACTOR)
    again = record_delete_once(world.table, kind='project', record_id=f'{WS}#p1', target=target,
                               actor={'sub': 'sub-bea', 'kind': 'admin'})
    assert (first, again) == (True, False)
    [record] = world.records()
    [copy] = world.copies()
    assert (copy['record_sk'], copy['actor']) == (record['sk'], ACTOR)


def test_a_retry_copies_the_stored_record_when_the_first_attempt_stopped_before_its_copy(world):
    target = delete_target(WorkspaceScope(WS), project_id='p1')
    with patch('shared.delete_audit.put_new_audit_row', side_effect=RuntimeError('stopped here')):
        assert record_delete_once(world.table, kind='project', record_id=f'{WS}#p1', target=target, actor=ACTOR)
    assert world.copies() == []
    assert record_delete_once(world.table, kind='project', record_id=f'{WS}#p1', target=target, actor=ACTOR) is False
    [copy] = world.copies()
    assert copy == workspace_twin(world.records()[0])


def test_a_recorded_first_delete_is_copied_with_its_count(world):
    record_delete_first(world.table, kind='feature_request', target=delete_target(WorkspaceScope(WS), request_id='r1'),
                        actor=ACTOR, count=3)
    [copy] = world.copies()
    assert (copy['kind'], copy['count']) == ('feature_request', 3)


def test_the_copy_of_a_late_record_takes_its_recorded_time():
    record = {'pk': AUDIT_PK, 'sk': 'project#x', 'kind': 'project', 'target': {'project_id': 'p1', 'workspace': WS},
              'deleted_at': 'unknown', 'recorded_at': '2026-12-01T10:00:00+00:00'}
    copy = workspace_twin(record)
    assert copy is not None
    assert (copy['pk'], copy['at']) == (f'AUDIT#WS#{WS}', '2026-12-01T10:00:00+00:00')
    assert copy['sk'].startswith('2026-12-01T10:00:00+00:00#')
    assert copy == workspace_twin(dict(record))


def test_a_target_naming_its_workspace_in_workspace_id_is_not_copied():
    # (a participant's erasure and an ask's delete: voc-retention runs the erasure, and its grants reach only the
    # participants' audit partitions)
    assert workspace_twin({'pk': AUDIT_PK, 'sk': 'participant#x', 'deleted_at': '2026-12-01T10:00:00+00:00',
                           'target': {'person_id': 'p', 'workspace_id': WS}}) is None


#: Each recorder, called for one workspace conversation's delete on ``table``.
RECORDERS: dict[str, Callable[[Any], object]] = {
    'record_before_delete': lambda table: record_before_delete(table, kind='conversation', target=_target(),
                                                               actor=ACTOR),
    'record_delete_first': lambda table: record_delete_first(table, kind='conversation', target=_target(),
                                                             actor=ACTOR, count=1),
    'record_delete_once': lambda table: record_delete_once(table, kind='conversation', record_id='c1',
                                                           target=_target(), actor=ACTOR),
}


@pytest.mark.parametrize('recorder', RECORDERS.values(), ids=list(RECORDERS))
def test_a_copy_that_cannot_be_written_never_fails_the_delete_and_is_counted(recorder):
    table = MagicMock()
    workspaces = MagicMock()
    workspaces.put_item.side_effect = ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}},
                                                  'PutItem')
    with patch('shared.delete_audit.get_workspaces_table', return_value=workspaces), \
            patch('shared.delete_audit.logger') as log, patch('shared.delete_audit.metrics') as metrics:
        recorder(table)
    assert table.put_item.call_count == 1
    log.warning.assert_called_once_with("Could not copy a delete's record into its workspace's audit",
                                        extra={'kind': 'conversation', 'error_type': 'ClientError'})
    metrics.add_metric.assert_called_once_with(name='DeleteRecordCopyFailures', unit='Count', value=1)
